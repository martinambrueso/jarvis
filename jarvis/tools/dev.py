import logging
import subprocess

from jarvis.core.config import Config
from jarvis.tools.registry import ToolResult

log = logging.getLogger(__name__)


class DevTools:
    def __init__(self, config: Config):
        self.config = config
        self._timeout = config.get("tools.shell_timeout_s", 30)
        self._whitelist = config.get("tools.whitelisted_commands", [])

    def open_vscode(self, path: str = ".") -> ToolResult:
        try:
            subprocess.Popen(["code", path], shell=True)
            return ToolResult(True, "Abriendo Visual Studio Code.")
        except Exception as e:
            return ToolResult(False, f"No pude abrir VS Code: {e}")

    def run_terminal_command(self, command: str) -> ToolResult:
        is_allowed = any(command.strip().startswith(cmd) for cmd in self._whitelist)
        if not is_allowed:
            return ToolResult(
                False,
                f"El comando '{command}' no está en la whitelist. "
                "Agregalo a tools.whitelisted_commands en config.yaml si querés habilitarlo.",
            )

        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=self._timeout,
            )
            output = result.stdout.strip() or result.stderr.strip()
            if result.returncode == 0:
                return ToolResult(True, output or "Comando ejecutado exitosamente.")
            return ToolResult(False, f"Comando falló (code {result.returncode}): {output}")
        except subprocess.TimeoutExpired:
            return ToolResult(False, f"El comando excedió el timeout de {self._timeout}s.")
        except Exception as e:
            return ToolResult(False, f"Error ejecutando comando: {e}")

    def git_status(self) -> ToolResult:
        return self.run_terminal_command("git status")

    def docker_ps(self) -> ToolResult:
        return self.run_terminal_command("docker ps")
