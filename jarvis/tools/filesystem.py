import logging
import os
import shutil
from pathlib import Path

from jarvis.core.config import Config
from jarvis.tools.registry import ToolResult

log = logging.getLogger(__name__)

SEARCH_DIRS = [
    Path.home() / "Downloads",
    Path.home() / "Documents",
    Path.home() / "Desktop",
    Path.home(),
]


class FilesystemTools:
    def __init__(self, config: Config):
        self.config = config

    def search_file(self, query: str, sort: str = "name") -> ToolResult:
        results = []
        for search_dir in SEARCH_DIRS:
            if not search_dir.exists():
                continue
            try:
                for match in search_dir.rglob(query if "*" in query else f"*{query}*"):
                    results.append(match)
                    if len(results) >= 20:
                        break
            except PermissionError:
                continue
            if len(results) >= 20:
                break

        if sort == "recent":
            results.sort(key=lambda p: p.stat().st_mtime, reverse=True)

        if not results:
            return ToolResult(False, f"No encontré archivos que coincidan con '{query}'.")

        top = results[:5]
        file_list = "\n".join(f"  - {p.name} ({p.parent})" for p in top)
        msg = f"Encontré {len(results)} archivo(s). Los más relevantes:\n{file_list}"
        return ToolResult(True, msg, {"files": [str(p) for p in top]})

    def move_file(self, source: str, destination: str) -> ToolResult:
        src = Path(source)
        dst = Path(destination)
        if not src.exists():
            return ToolResult(False, f"El archivo '{source}' no existe.")
        shutil.move(str(src), str(dst))
        return ToolResult(True, f"Archivo movido a {dst}.")

    def create_folder(self, path: str) -> ToolResult:
        folder = Path(path)
        folder.mkdir(parents=True, exist_ok=True)
        return ToolResult(True, f"Carpeta creada: {folder}")

    def delete_file(self, path: str) -> ToolResult:
        target = Path(path)
        if not target.exists():
            return ToolResult(False, f"No existe: {path}")
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()
        return ToolResult(True, f"Eliminado: {path}")
