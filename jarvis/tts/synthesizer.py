import asyncio
import io
import logging
import wave

import numpy as np
import sounddevice as sd

from jarvis.core.config import Config

log = logging.getLogger(__name__)


class Synthesizer:
    def __init__(self, config: Config):
        self.config = config
        self._engine = config.get("tts.engine", "piper")
        self._tts = None

    def _init_piper(self):
        from piper import PiperVoice
        model = self.config.get("tts.piper.model", "en_GB-alan-medium")
        log.info("Loading Piper TTS model: %s", model)
        self._tts = PiperVoice.load(model)

    def _init_elevenlabs(self):
        pass

    async def speak(self, text: str):
        if not text:
            return
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._speak_sync, text)

    def _speak_sync(self, text: str):
        if self._engine == "elevenlabs":
            self._speak_elevenlabs(text)
        else:
            self._speak_piper(text)

    def _speak_piper(self, text: str):
        try:
            if self._tts is None:
                self._init_piper()

            from piper.voice import SynthesisConfig

            speed = self.config.get("tts.piper.speed", 1.0)
            speaker_id = self.config.get("tts.piper.speaker_id", 0)

            syn_config = SynthesisConfig(
                speaker_id=speaker_id,
                length_scale=1.0 / speed,
            )

            chunks = []
            sr = 16000
            for audio_chunk in self._tts.synthesize(text, syn_config=syn_config):
                chunks.append(audio_chunk.audio_int16_array)
                sr = audio_chunk.sample_rate

            if chunks:
                audio = np.concatenate(chunks)
                sd.play(audio, sr)
                sd.wait()
        except Exception:
            log.exception("Piper TTS failed")

    def _speak_elevenlabs(self, text: str):
        try:
            from elevenlabs import ElevenLabs

            api_key = self.config.get("tts.elevenlabs.api_key") or __import__("os").environ.get("ELEVENLABS_API_KEY", "")
            voice_id = self.config.get("tts.elevenlabs.voice_id") or __import__("os").environ.get("ELEVENLABS_VOICE_ID", "")

            client = ElevenLabs(api_key=api_key)

            audio_gen = client.text_to_speech.convert(
                text=text,
                voice_id=voice_id,
                model_id=self.config.get("tts.elevenlabs.model", "eleven_multilingual_v2"),
                voice_settings={
                    "stability": self.config.get("tts.elevenlabs.stability", 0.5),
                    "similarity_boost": self.config.get("tts.elevenlabs.similarity_boost", 0.75),
                    "style": self.config.get("tts.elevenlabs.style", 0.3),
                },
                output_format="pcm_22050",
            )

            audio_bytes = b"".join(audio_gen)
            audio = np.frombuffer(audio_bytes, dtype=np.int16)
            sd.play(audio, 22050)
            sd.wait()
        except Exception:
            log.exception("ElevenLabs TTS failed")
