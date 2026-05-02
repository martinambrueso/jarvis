import asyncio
import logging

import numpy as np
import sounddevice as sd

from jarvis.core.config import Config
from jarvis.core.events import Event, EventBus, EventType

log = logging.getLogger(__name__)


class WakeWordDetector:
    def __init__(self, config: Config, bus: EventBus):
        self.config = config
        self.bus = bus
        self._running = False
        self._engine = config.get("audio.wake_word.engine", "openwakeword")
        self._sensitivity = config.get("audio.wake_word.sensitivity", 0.5)
        self._sample_rate = config.get("audio.sample_rate", 16000)
        self._chunk_size = config.get("audio.chunk_size", 1024)
        self._detector = None
        self._paused = False

    def pause(self):
        self._paused = True

    def resume(self):
        self._paused = False
        if self._detector and self._engine != "porcupine":
            self._detector.reset()

    def _init_openwakeword(self):
        from openwakeword.model import Model
        self._wake_words = self.config.get("audio.wake_word.words", ["hey_jarvis"])
        self._detector = Model(inference_framework="onnx")
        available = list(self._detector.models.keys())
        log.info("OpenWakeWord initialized, available models: %s", available)

    def _init_porcupine(self):
        import pvporcupine
        access_key = self.config.get("audio.wake_word.porcupine_access_key", "")
        keywords = self.config.get("audio.wake_word.words", ["jarvis"])
        porcupine_keywords = [kw for kw in keywords if kw in pvporcupine.KEYWORDS]
        self._detector = pvporcupine.create(
            access_key=access_key,
            keywords=porcupine_keywords or ["jarvis"],
            sensitivities=[self._sensitivity] * len(porcupine_keywords or ["jarvis"]),
        )
        self._chunk_size = self._detector.frame_length
        self._sample_rate = self._detector.sample_rate
        log.info("Porcupine initialized")

    async def listen(self):
        if self._engine == "porcupine":
            self._init_porcupine()
        else:
            self._init_openwakeword()

        self._running = True
        loop = asyncio.get_event_loop()

        audio_queue = asyncio.Queue()

        def audio_callback(indata, frames, time_info, status):
            if status:
                log.warning("Audio status: %s", status)
            audio_queue.put_nowait(indata.copy())

        stream = sd.InputStream(
            samplerate=self._sample_rate,
            channels=1,
            dtype="int16",
            blocksize=self._chunk_size,
            callback=audio_callback,
        )

        with stream:
            log.info("Wake word listener active (engine=%s)", self._engine)
            while self._running:
                try:
                    chunk = await asyncio.wait_for(audio_queue.get(), timeout=0.5)
                except asyncio.TimeoutError:
                    continue

                if self._paused:
                    continue

                detected = await loop.run_in_executor(None, self._detect, chunk)
                if detected:
                    log.info("Wake word detected!")
                    await self.bus.publish(Event(EventType.WAKE_WORD_DETECTED))
                    await asyncio.sleep(1.5)

    def _detect(self, audio_chunk: np.ndarray) -> bool:
        samples = audio_chunk.flatten()

        if self._engine == "porcupine":
            result = self._detector.process(samples)
            return result >= 0

        self._detector.predict(samples)
        for name, scores in self._detector.prediction_buffer.items():
            if len(scores) > 0 and scores[-1] > self._sensitivity:
                if any(w in name for w in self._wake_words):
                    self._detector.reset()
                    return True
        return False

    def stop(self):
        self._running = False
        if self._engine == "porcupine" and self._detector:
            self._detector.delete()
