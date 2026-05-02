import ctypes
import logging

from jarvis.core.config import Config
from jarvis.tools.registry import ToolResult

log = logging.getLogger(__name__)

VK_MEDIA_PLAY_PAUSE = 0xB3
VK_MEDIA_NEXT_TRACK = 0xB0
VK_MEDIA_PREV_TRACK = 0xB1

KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002


def _press_media_key(vk_code: int):
    ctypes.windll.user32.keybd_event(vk_code, 0, KEYEVENTF_EXTENDEDKEY, 0)
    ctypes.windll.user32.keybd_event(vk_code, 0, KEYEVENTF_EXTENDEDKEY | KEYEVENTF_KEYUP, 0)


class MultimediaTools:
    def __init__(self, config: Config):
        self.config = config

    def play_pause(self) -> ToolResult:
        _press_media_key(VK_MEDIA_PLAY_PAUSE)
        return ToolResult(True, "Play/Pause.")

    def next_track(self) -> ToolResult:
        _press_media_key(VK_MEDIA_NEXT_TRACK)
        return ToolResult(True, "Siguiente track.")

    def previous_track(self) -> ToolResult:
        _press_media_key(VK_MEDIA_PREV_TRACK)
        return ToolResult(True, "Track anterior.")

    def set_volume(self, level) -> ToolResult:
        try:
            from comtypes import CLSCTX_ALL
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume = interface.QueryInterface(IAudioEndpointVolume)

            if level == "up":
                current = volume.GetMasterVolumeLevelScalar()
                new_level = min(current + 0.1, 1.0)
                volume.SetMasterVolumeLevelScalar(new_level, None)
                return ToolResult(True, f"Volumen al {int(new_level * 100)}%.")

            if level == "down":
                current = volume.GetMasterVolumeLevelScalar()
                new_level = max(current - 0.1, 0.0)
                volume.SetMasterVolumeLevelScalar(new_level, None)
                return ToolResult(True, f"Volumen al {int(new_level * 100)}%.")

            target = max(0, min(100, int(level))) / 100.0
            volume.SetMasterVolumeLevelScalar(target, None)
            return ToolResult(True, f"Volumen al {int(target * 100)}%.")

        except ImportError:
            log.warning("pycaw not available, using nircmd fallback")
            import subprocess
            if level == "up":
                subprocess.run(["nircmd", "changesysvolume", "6553"], shell=True)
                return ToolResult(True, "Volumen subido.")
            elif level == "down":
                subprocess.run(["nircmd", "changesysvolume", "-6553"], shell=True)
                return ToolResult(True, "Volumen bajado.")
            else:
                target = max(0, min(65535, int(int(level) / 100 * 65535)))
                subprocess.run(["nircmd", "setsysvolume", str(target)], shell=True)
                return ToolResult(True, f"Volumen al {level}%.")
