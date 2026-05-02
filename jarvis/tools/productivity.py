import json
import logging
import threading
import time
from datetime import datetime
from pathlib import Path

import pyperclip

from jarvis.core.config import Config
from jarvis.tools.registry import ToolResult

log = logging.getLogger(__name__)


class ProductivityTools:
    def __init__(self, config: Config):
        self.config = config
        self._notes_dir = Path(config.project_root) / "data" / "notes"
        self._notes_dir.mkdir(parents=True, exist_ok=True)
        self._reminders_file = Path(config.project_root) / "data" / "reminders.json"

    def reminder(self, text: str) -> ToolResult:
        reminders = []
        if self._reminders_file.exists():
            reminders = json.loads(self._reminders_file.read_text(encoding="utf-8"))

        reminders.append({
            "text": text,
            "created_at": datetime.now().isoformat(),
            "done": False,
        })
        self._reminders_file.write_text(json.dumps(reminders, indent=2, ensure_ascii=False), encoding="utf-8")
        return ToolResult(True, f"Recordatorio guardado: {text}")

    def note(self, text: str) -> ToolResult:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        note_file = self._notes_dir / f"note_{timestamp}.txt"
        note_file.write_text(text, encoding="utf-8")
        return ToolResult(True, f"Nota guardada.")

    def timer(self, duration: str, unit: str = "s") -> ToolResult:
        seconds = int(duration)
        if unit in ("min", "minutos", "minuto", "m"):
            seconds *= 60

        def _timer_thread():
            time.sleep(seconds)
            try:
                import winsound
                winsound.Beep(1000, 500)
                winsound.Beep(1000, 500)
                winsound.Beep(1000, 500)
            except Exception:
                pass

        t = threading.Thread(target=_timer_thread, daemon=True)
        t.start()

        if seconds >= 60:
            return ToolResult(True, f"Timer de {seconds // 60} minuto(s) iniciado.")
        return ToolResult(True, f"Timer de {seconds} segundo(s) iniciado.")

    def calculator(self, expression: str) -> ToolResult:
        allowed = set("0123456789+-*/.() ")
        if not all(c in allowed for c in expression):
            return ToolResult(False, "Expresión inválida.")

        try:
            result = eval(expression)  # noqa: S307 — input is sanitized to digits and operators only
            return ToolResult(True, f"Resultado: {result}")
        except Exception as e:
            return ToolResult(False, f"Error en cálculo: {e}")

    def screenshot(self) -> ToolResult:
        try:
            import pyautogui
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            path = Path.home() / "Pictures" / f"screenshot_{timestamp}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            pyautogui.screenshot(str(path))
            return ToolResult(True, f"Captura guardada en {path}.")
        except Exception as e:
            return ToolResult(False, f"Error al capturar pantalla: {e}")

    def clipboard_copy(self) -> ToolResult:
        content = pyperclip.paste()
        return ToolResult(True, f"Contenido del clipboard: {content[:100]}...")

    def clipboard_paste(self) -> ToolResult:
        content = pyperclip.paste()
        return ToolResult(True, f"Clipboard: {content[:200]}")
