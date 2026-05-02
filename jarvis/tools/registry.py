import logging
from dataclasses import dataclass

from jarvis.core.config import Config
from jarvis.router.intent_parser import Intent

log = logging.getLogger(__name__)


@dataclass
class ToolResult:
    success: bool
    message: str
    data: dict | None = None


DESTRUCTIVE_TOOLS = {"shutdown", "restart", "kill_process", "delete_file_confirmed", "run_terminal_command"}


class ToolRegistry:
    def __init__(self, config: Config):
        self.config = config
        self._tools: dict[str, callable] = {}
        self._confirm_destructive = config.get("general.confirm_destructive", True)
        self._register_all()

    def _register_all(self):
        from jarvis.tools.system import SystemTools
        from jarvis.tools.multimedia import MultimediaTools
        from jarvis.tools.filesystem import FilesystemTools
        from jarvis.tools.browser import BrowserTools
        from jarvis.tools.productivity import ProductivityTools
        from jarvis.tools.dev import DevTools

        system = SystemTools(self.config)
        media = MultimediaTools(self.config)
        fs = FilesystemTools(self.config)
        browser = BrowserTools(self.config)
        prod = ProductivityTools(self.config)
        dev = DevTools(self.config)

        tools_map = {
            "open_app": system.open_app,
            "close_app": system.close_app,
            "kill_process": system.kill_process,
            "lock_pc": system.lock_pc,
            "shutdown": system.shutdown,
            "restart": system.restart,
            "sleep": system.sleep_pc,
            "play_pause": media.play_pause,
            "next_track": media.next_track,
            "previous_track": media.previous_track,
            "set_volume": media.set_volume,
            "search_file": fs.search_file,
            "move_file": fs.move_file,
            "create_folder": fs.create_folder,
            "delete_file_confirmed": fs.delete_file,
            "open_url": browser.open_url,
            "google_search": browser.google_search,
            "youtube_search": browser.youtube_search,
            "reminder": prod.reminder,
            "note": prod.note,
            "timer": prod.timer,
            "calculator": prod.calculator,
            "screenshot": prod.screenshot,
            "clipboard_copy": prod.clipboard_copy,
            "clipboard_paste": prod.clipboard_paste,
            "open_vscode": dev.open_vscode,
            "run_terminal_command": dev.run_terminal_command,
            "git_status": dev.git_status,
            "docker_ps": dev.docker_ps,
        }
        self._tools.update(tools_map)
        log.info("Registered %d tools", len(self._tools))

    async def execute(self, intent: Intent) -> ToolResult:
        tool_fn = self._tools.get(intent.tool)
        if not tool_fn:
            return ToolResult(False, f"Herramienta '{intent.tool}' no encontrada.")

        if self._confirm_destructive and intent.tool in DESTRUCTIVE_TOOLS:
            log.warning("Destructive tool requested: %s — requires confirmation", intent.tool)

        try:
            result = tool_fn(**intent.args)
            return result
        except Exception as e:
            log.exception("Tool execution failed: %s", intent.tool)
            return ToolResult(False, f"Error ejecutando {intent.tool}: {e}")
