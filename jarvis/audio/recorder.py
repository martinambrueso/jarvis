import asyncio
import logging
import time

import numpy as np
import sounddevice as sd

from jarvis.core.config import Config
from jarvis.core.events import Event, EventBus, EventType
from jarvis.audio.vad import VoiceActivityDetector

log = logging.getLogger(__name__)


class AudioRecorder:
    def __init__(self, config: Config, bus: EventBus):
        self.config = config
        self.bus = bus
        self._sample_rate = config.get("audio.sample_rate", 16000)
        self._chunk_size = config.get("audio.chunk_size", 1024)
        self._min_silence_ms = config.get("audio.vad.min_silence_ms", 800)
        self._max_recording_s = config.get("audio.vad.max_recording_s", 30)
        self._pre_pad_ms = config.get("audio.vad.pre_speech_pad_ms", 300)
        self._vad = VoiceActivityDetector(config)

    async def start_recording(self):
        log.info("Recording started")
        await self.bus.publish(Event(EventType.RECORDING_STARTED))

        loop = asyncio.get_event_loop()
        audio_queue = asyncio.Queue()

        def callback(indata, frames, time_info, status):
            if status:
                log.warning("Recording status: %s", status)
            audio_queue.put_nowait(indata.copy())

        stream = sd.InputStream(
            samplerate=self._sample_rate,
            channels=1,
            dtype="int16",
            blocksize=self._chunk_size,
            callback=callback,
        )

        frames = []
        silence_start = None
        speech_detected = False
        start_time = time.time()
        silence_threshold_s = self._min_silence_ms / 1000.0

        with stream:
            while True:
                elapsed = time.time() - start_time
                if elapsed > self._max_recording_s:
                    log.info("Max recording time reached")
                    break

                try:
                    chunk = await asyncio.wait_for(audio_queue.get(), timeout=0.5)
                except asyncio.TimeoutError:
                    continue

                frames.append(chunk)
                is_speech = await loop.run_in_executor(None, self._vad.is_speech, chunk)

                if is_speech:
                    speech_detected = True
                    silence_start = None
                elif speech_detected:
                    if silence_start is None:
                        silence_start = time.time()
                    elif time.time() - silence_start > silence_threshold_s:
                        log.info("End of speech detected (silence)")
                        break

                if not speech_detected and elapsed > 5.0:
                    log.info("No speech detected, aborting")
                    break

        self._vad.reset()

        if frames and speech_detected:
            audio_data = np.concatenate(frames, axis=0).flatten()
            await self.bus.publish(Event(EventType.RECORDING_FINISHED, data=audio_data))
        else:
            log.info("No audio captured")
