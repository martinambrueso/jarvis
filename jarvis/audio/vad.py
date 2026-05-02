import logging

import numpy as np
import torch

log = logging.getLogger(__name__)


class VoiceActivityDetector:
    def __init__(self, config):
        self._engine = config.get("audio.vad.engine", "silero")
        self._threshold = config.get("audio.vad.threshold", 0.5)
        self._sample_rate = config.get("audio.sample_rate", 16000)
        self._model = None

    def initialize(self):
        if self._engine == "silero":
            self._model, _ = torch.hub.load(
                repo_or_dir="snakers4/silero-vad",
                model="silero_vad",
                trust_repo=True,
            )
            log.info("Silero VAD initialized")

    def is_speech(self, audio_chunk: np.ndarray) -> bool:
        if self._model is None:
            self.initialize()

        samples = audio_chunk.flatten().astype(np.float32) / 32768.0
        tensor = torch.from_numpy(samples)
        confidence = self._model(tensor, self._sample_rate).item()
        return confidence > self._threshold

    def reset(self):
        if self._model is not None:
            self._model.reset_states()
