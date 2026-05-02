import asyncio
import logging

from jarvis.core.config import Config
from jarvis.core.events import Event, EventBus, EventType
from jarvis.audio.wake_word import WakeWordDetector
from jarvis.audio.recorder import AudioRecorder
from jarvis.audio.player import AudioPlayer
from jarvis.stt.transcriber import Transcriber
from jarvis.tts.synthesizer import Synthesizer
from jarvis.router.model_router import ModelRouter
from jarvis.router.intent_parser import IntentParser
from jarvis.memory.short_term import ShortTermMemory
from jarvis.memory.long_term import LongTermMemory
from jarvis.tools.registry import ToolRegistry

log = logging.getLogger(__name__)


class Orchestrator:
    def __init__(self, config: Config):
        self.config = config
        self.bus = EventBus()
        self._running = False

        self.player = AudioPlayer(config)
        self.wake = WakeWordDetector(config, self.bus)
        self.recorder = AudioRecorder(config, self.bus)
        self.transcriber = Transcriber(config)
        self.synthesizer = Synthesizer(config)
        self.intent_parser = IntentParser(config)
        self.model_router = ModelRouter(config)
        self.short_memory = ShortTermMemory(config)
        self.long_memory = LongTermMemory(config)
        self.tools = ToolRegistry(config)

        self._ui_callback = None

        self._register_handlers()

    def set_ui_callback(self, callback):
        self._ui_callback = callback

    def _register_handlers(self):
        self.bus.subscribe(EventType.WAKE_WORD_DETECTED, self._on_wake_word)
        self.bus.subscribe(EventType.RECORDING_FINISHED, self._on_recording_finished)
        self.bus.subscribe(EventType.TRANSCRIPTION_READY, self._on_transcription)
        self.bus.subscribe(EventType.SHUTDOWN, self._on_shutdown)

    async def _on_wake_word(self, event: Event):
        log.info("Wake word detected!")
        self.wake.pause()
        self._notify_ui("status", "listening")
        self.player.play_activation()
        await self.recorder.start_recording()

    async def _on_recording_finished(self, event: Event):
        audio_data = event.data
        self._notify_ui("status", "processing")

        duration = len(audio_data) / self.config.get("audio.sample_rate", 16000)
        text = self.transcriber.transcribe(audio_data, duration)

        if text and text.strip():
            log.info("Transcribed: %s", text)
            self._notify_ui("subtitle", f"Vos: {text}")
            await self.bus.publish(Event(EventType.TRANSCRIPTION_READY, data=text))
        else:
            log.info("No follow-up detected, returning to wake word mode")
            self._notify_ui("status", "idle")
            self.wake.resume()

    async def _on_transcription(self, event: Event):
        user_text = event.data

        try:
            intent = self.intent_parser.parse(user_text)

            if intent:
                log.info("Tier 0 intent matched: %s", intent.name)
                result = await self.tools.execute(intent)
                response_text = result.message
            else:
                context = self.short_memory.get_context()
                relevant = self.long_memory.search(user_text)
                response_text = await self.model_router.route(user_text, context, relevant)

            self.short_memory.add("user", user_text)
            self.short_memory.add("assistant", response_text)
            self.long_memory.store_interaction(user_text, response_text)

            log.info("Response: %s", response_text)
            self._notify_ui("subtitle", f"Jarvis: {response_text}")
            self._notify_ui("status", "speaking")

            await self.synthesizer.speak(response_text)
            await self.bus.publish(Event(EventType.TTS_FINISHED))

            log.info("Listening for follow-up (no wake word needed)...")
            self._notify_ui("status", "listening")
            await self.recorder.start_recording()
        except Exception:
            log.exception("Error processing transcription")
            self._notify_ui("status", "idle")
            self.wake.resume()

    async def _on_shutdown(self, event: Event):
        log.info("Shutting down orchestrator")
        self._running = False

    def _notify_ui(self, event_type: str, data):
        if self._ui_callback:
            self._ui_callback(event_type, data)

    async def run(self):
        self._running = True
        log.info("Jarvis starting up...")

        self.long_memory.initialize()

        event_task = asyncio.create_task(self.bus.process_events())
        wake_task = asyncio.create_task(self.wake.listen())

        self._notify_ui("status", "idle")
        log.info("Jarvis is ready. Listening for wake word...")

        try:
            await asyncio.gather(event_task, wake_task)
        except asyncio.CancelledError:
            log.info("Orchestrator tasks cancelled")

    async def shutdown(self):
        await self.bus.publish(Event(EventType.SHUTDOWN))
        self.wake.stop()
