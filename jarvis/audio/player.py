import logging
from pathlib import Path

import numpy as np
import sounddevice as sd
from scipy.io import wavfile

from jarvis.core.config import Config

log = logging.getLogger(__name__)


class AudioPlayer:
    def __init__(self, config: Config):
        self.config = config
        self._activation_sound = config.get("audio.activation_sound")
        self._activation_data = None
        self._activation_sr = None
        self._load_sounds()

    def _load_sounds(self):
        if self._activation_sound:
            path = Path(self.config.project_root) / self._activation_sound
            if path.exists():
                self._activation_sr, self._activation_data = wavfile.read(str(path))
                log.info("Activation sound loaded: %s", path)
            else:
                log.warning("Activation sound not found: %s — generating default", path)
                self._generate_default_sound()
        else:
            self._generate_default_sound()

    def _generate_default_sound(self):
        sr = 44100
        duration = 0.15
        t = np.linspace(0, duration, int(sr * duration), dtype=np.float32)
        freq1, freq2 = 880, 1320
        tone = 0.3 * (np.sin(2 * np.pi * freq1 * t) + 0.5 * np.sin(2 * np.pi * freq2 * t))
        fade = np.linspace(1, 0, len(t)) ** 2
        self._activation_data = (tone * fade * 32767).astype(np.int16)
        self._activation_sr = sr

    def play_activation(self):
        if self._activation_data is not None:
            try:
                sd.play(self._activation_data, self._activation_sr)
                sd.wait()
            except Exception:
                log.exception("Failed to play activation sound")

    def play_audio(self, audio_data: np.ndarray, sample_rate: int = 22050):
        try:
            sd.play(audio_data, sample_rate)
            sd.wait()
        except Exception:
            log.exception("Failed to play audio")
