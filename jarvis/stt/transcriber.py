import logging

import numpy as np

from jarvis.core.config import Config

log = logging.getLogger(__name__)


class Transcriber:
    def __init__(self, config: Config):
        self.config = config
        self._model_short_name = config.get("stt.model_short", "tiny")
        self._model_long_name = config.get("stt.model_long", "base")
        self._short_threshold = config.get("stt.short_threshold_s", 5)
        self._device = config.get("stt.device", "cpu")
        self._compute_type = config.get("stt.compute_type", "int8")
        self._language = config.get("stt.language")
        self._beam_size = config.get("stt.beam_size", 5)
        self._models = {}

    def _get_model(self, name: str):
        if name not in self._models:
            from faster_whisper import WhisperModel
            log.info("Loading Whisper model: %s (device=%s, compute=%s)",
                     name, self._device, self._compute_type)
            self._models[name] = WhisperModel(
                name,
                device=self._device,
                compute_type=self._compute_type,
            )
        return self._models[name]

    def transcribe(self, audio_data: np.ndarray, duration_s: float = 0) -> str:
        model_name = (
            self._model_short_name if duration_s <= self._short_threshold
            else self._model_long_name
        )
        model = self._get_model(model_name)

        audio_float = audio_data.astype(np.float32) / 32768.0

        kwargs = {"beam_size": self._beam_size}
        if self._language:
            kwargs["language"] = self._language

        segments, info = model.transcribe(audio_float, **kwargs)
        log.info("STT language detected: %s (prob=%.2f)", info.language, info.language_probability)

        text = " ".join(seg.text.strip() for seg in segments)
        return text.strip()
