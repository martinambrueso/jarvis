import logging
import urllib.parse
import webbrowser

from jarvis.core.config import Config
from jarvis.tools.registry import ToolResult

log = logging.getLogger(__name__)


class BrowserTools:
    def __init__(self, config: Config):
        self.config = config

    def open_url(self, url: str) -> ToolResult:
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        webbrowser.open(url)
        return ToolResult(True, f"Abriendo {url}.")

    def google_search(self, query: str) -> ToolResult:
        encoded = urllib.parse.quote_plus(query)
        url = f"https://www.google.com/search?q={encoded}"
        webbrowser.open(url)
        return ToolResult(True, f"Buscando '{query}' en Google.")

    def youtube_search(self, query: str) -> ToolResult:
        encoded = urllib.parse.quote_plus(query)
        url = f"https://www.youtube.com/results?search_query={encoded}"
        webbrowser.open(url)
        return ToolResult(True, f"Buscando '{query}' en YouTube.")
