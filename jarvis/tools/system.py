import logging
import subprocess

import psutil

from jarvis.core.config import Config
from jarvis.tools.registry import ToolResult

log = logging.getLogger(__name__)

APP_ALIASES = {
    "spotify": "spotify",
    "chrome": "chrome",
    "google chrome": "chrome",
    "firefox": "firefox",
    "edge": "msedge",
    "microsoft edge": "msedge",
    "notepad": "notepad",
    "bloc de notas": "notepad",
    "calculadora": "calc",
    "calculator": "calc",
    "explorador": "explorer",
    "explorer": "explorer",
    "terminal": "wt",
    "cmd": "cmd",
    "powershell": "powershell",
    "visual studio code": "code",
    "vscode": "code",
    "vs code": "code",
    "slack": "slack",
    "discord": "discord",
    "teams": "teams",
    "outlook": "outlook",
    "word": "winword",
    "excel": "excel",
    "powerpoint": "powerpnt",
    "docker desktop": "Docker Desktop",
    "docker": "Docker Desktop",
    "postman": "postman",
    "obs": "obs64",
    "telegram": "telegram",
    "whatsapp": "whatsapp",
}


class SystemTools:
    def __init__(self, config: Config):
        self.config = config

    def open_app(self, app: str) -> ToolResult:
        app_lower = app.lower().strip()
        exe = APP_ALIASES.get(app_lower, app_lower)

        try:
            subprocess.Popen(
                f'start "" "{exe}"',
                shell=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return ToolResult(True, f"Abriendo {app}.")
        except Exception as e:
            return ToolResult(False, f"No pude abrir {app}: {e}")

    def close_app(self, app: str) -> ToolResult:
        app_lower = app.lower().strip()
        exe = APP_ALIASES.get(app_lower, app_lower)

        killed = False
        for proc in psutil.process_iter(["name"]):
            try:
                if exe.lower() in proc.info["name"].lower():
                    proc.terminate()
                    killed = True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        if killed:
            return ToolResult(True, f"Cerrando {app}.")
        return ToolResult(False, f"No encontré {app} en ejecución.")

    def kill_process(self, name: str) -> ToolResult:
        killed = 0
        for proc in psutil.process_iter(["name", "pid"]):
            try:
                if name.lower() in proc.info["name"].lower():
                    proc.kill()
                    killed += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        if killed:
            return ToolResult(True, f"Terminé {killed} proceso(s) de {name}.")
        return ToolResult(False, f"No encontré procesos de {name}.")

    def lock_pc(self) -> ToolResult:
        import ctypes
        ctypes.windll.user32.LockWorkStation()
        return ToolResult(True, "PC bloqueada.")

    def shutdown(self) -> ToolResult:
        subprocess.run(["shutdown", "/s", "/t", "30"], check=True)
        return ToolResult(True, "La PC se apagará en 30 segundos. Ejecutá 'shutdown /a' para cancelar.")

    def restart(self) -> ToolResult:
        subprocess.run(["shutdown", "/r", "/t", "30"], check=True)
        return ToolResult(True, "La PC se reiniciará en 30 segundos.")

    def sleep_pc(self) -> ToolResult:
        subprocess.run(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"], check=True)
        return ToolResult(True, "Suspendiendo PC.")
