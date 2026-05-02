import logging
import re
from dataclasses import dataclass, field

from jarvis.core.config import Config

log = logging.getLogger(__name__)


@dataclass
class Intent:
    name: str
    tool: str
    args: dict = field(default_factory=dict)
    raw_text: str = ""


_PATTERNS = [
    # --- System ---
    (r"(?:abr[ií]|open|lanz[aá]|inici[aá])\s+(.+)", "open_app", lambda m: {"app": m.group(1).strip()}),
    (r"(?:cerr[aá]|close)\s+(.+)", "close_app", lambda m: {"app": m.group(1).strip()}),
    (r"(?:mat[aá]|kill)\s+(?:el\s+)?(?:proceso\s+)?(.+)", "kill_process", lambda m: {"name": m.group(1).strip()}),
    (r"(?:bloque[aá]|lock)\s+(?:la\s+)?(?:pc|compu|pantalla|screen)", "lock_pc", lambda m: {}),
    (r"(?:apag[aá]|shutdown)\s+(?:la\s+)?(?:pc|compu)", "shutdown", lambda m: {}),
    (r"(?:reinici[aá]|restart)\s+(?:la\s+)?(?:pc|compu)", "restart", lambda m: {}),
    (r"(?:suspend[eé]|sleep|dormi)\s+(?:la\s+)?(?:pc|compu)", "sleep", lambda m: {}),

    # --- Volume ---
    (r"(?:sub[ií]|raise|up)\s+(?:el\s+)?volumen?\s*(?:a[l]?\s*)?(\d+)?", "set_volume",
     lambda m: {"level": int(m.group(1)) if m.group(1) else "up"}),
    (r"(?:baj[aá]|lower|down)\s+(?:el\s+)?volumen?\s*(?:a[l]?\s*)?(\d+)?", "set_volume",
     lambda m: {"level": int(m.group(1)) if m.group(1) else "down"}),
    (r"(?:pon[eé]|set)\s+(?:el\s+)?volumen?\s*(?:a[l]?\s*)?(\d+)", "set_volume",
     lambda m: {"level": int(m.group(1))}),
    (r"(?:mute|silenci[aá]|mutea)", "set_volume", lambda m: {"level": 0}),

    # --- Multimedia ---
    (r"(?:play|pause|paus[aá]|reproduc[ií])", "play_pause", lambda m: {}),
    (r"(?:next|siguiente|skip)\s*(?:track|canción|cancion)?", "next_track", lambda m: {}),
    (r"(?:prev|anterior|previous|atr[aá]s)\s*(?:track|canción|cancion)?", "previous_track", lambda m: {}),

    # --- Filesystem ---
    (r"(?:busc[aá]|search|encontr[aá])\s+(?:el\s+)?(?:archivo|file)\s+(.+)", "search_file",
     lambda m: {"query": m.group(1).strip()}),
    (r"(?:busc[aá]|search|encontr[aá])\s+(?:el\s+)?(?:[uú]ltimo|last)\s+(?:archivo\s+)?(?:pdf|PDF)", "search_file",
     lambda m: {"query": "*.pdf", "sort": "recent"}),

    # --- Browser ---
    (r"(?:busc[aá]|search|google[aá])\s+(?:en\s+(?:google|internet)\s+)?(.+)", "google_search",
     lambda m: {"query": m.group(1).strip()}),
    (r"(?:abr[ií]|open)\s+(?:la\s+)?(?:url|p[aá]gina|page)\s+(\S+)", "open_url",
     lambda m: {"url": m.group(1).strip()}),
    (r"(?:busc[aá]|search)\s+en\s+youtube\s+(.+)", "youtube_search",
     lambda m: {"query": m.group(1).strip()}),

    # --- Dev ---
    (r"(?:abr[ií]|open)\s+(?:visual\s+studio\s+code|vscode|vs\s*code)", "open_vscode", lambda m: {}),
    (r"(?:corr[eé]|run|ejecut[aá])\s+(.+)", "run_terminal_command", lambda m: {"command": m.group(1).strip()}),
    (r"git\s+status", "git_status", lambda m: {}),
    (r"docker\s+ps", "docker_ps", lambda m: {}),

    # --- Productivity ---
    (r"(?:record[aá]me|remind|reminder)\s+(.+)", "reminder", lambda m: {"text": m.group(1).strip()}),
    (r"(?:not[aá]|note|anot[aá])\s+(.+)", "note", lambda m: {"text": m.group(1).strip()}),

    # --- Calculator ---
    (r"(?:cu[aá]nto\s+es|calcul[aá]|compute)\s+([\d\s\+\-\*\/\.\(\)]+)", "calculator",
     lambda m: {"expression": m.group(1).strip()}),

    # --- Screenshot ---
    (r"(?:screenshot|captura|captur[aá]\s+pantalla)", "screenshot", lambda m: {}),

    # --- Clipboard ---
    (r"(?:copi[aá]|copy)\s+(?:eso|that|esto|this)", "clipboard_copy", lambda m: {}),
    (r"(?:peg[aá]|paste)", "clipboard_paste", lambda m: {}),

    # --- Timer ---
    (r"(?:timer|temporizador)\s+(?:de\s+)?(\d+)\s*(?:min|minutos?|seg|segundos?|s)", "timer",
     lambda m: {"duration": m.group(1), "unit": "min" if "min" in m.group(0) else "s"}),
]


class IntentParser:
    def __init__(self, config: Config):
        self.config = config
        self._compiled = [(re.compile(p, re.IGNORECASE), tool, extract) for p, tool, extract in _PATTERNS]

    def parse(self, text: str) -> Intent | None:
        cleaned = text.strip().lower()
        # Remove common prefixes
        for prefix in ["jarvis", "hey jarvis", "oye jarvis", "por favor", "please"]:
            if cleaned.startswith(prefix):
                cleaned = cleaned[len(prefix):].strip().lstrip(",").strip()

        for pattern, tool, extract in self._compiled:
            match = pattern.search(cleaned)
            if match:
                args = extract(match)
                intent = Intent(name=tool, tool=tool, args=args, raw_text=text)
                log.info("Intent matched: %s (args=%s)", tool, args)
                return intent

        return None
