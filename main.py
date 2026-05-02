import asyncio
import logging
import signal
import sys
import threading
from pathlib import Path

from jarvis.core.config import Config
from jarvis.core.orchestrator import Orchestrator


def setup_logging(level: str = "INFO"):
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def run_with_ui(config: Config):
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QTimer
    from jarvis.ui.overlay import OverlayWindow

    app = QApplication(sys.argv)
    app.setApplicationName("Jarvis")

    overlay = OverlayWindow(config)
    overlay.show()

    orchestrator = Orchestrator(config)
    orchestrator.set_ui_callback(overlay.handle_event)

    loop = asyncio.new_event_loop()

    def run_async():
        asyncio.set_event_loop(loop)
        loop.run_until_complete(orchestrator.run())

    thread = threading.Thread(target=run_async, daemon=True)
    thread.start()

    def cleanup():
        loop.call_soon_threadsafe(lambda: asyncio.ensure_future(orchestrator.shutdown()))

    app.aboutToQuit.connect(cleanup)

    sys.exit(app.exec())


def run_headless(config: Config):
    orchestrator = Orchestrator(config)

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    def handle_signal():
        loop.create_task(orchestrator.shutdown())

    try:
        loop.add_signal_handler(signal.SIGINT, handle_signal)
        loop.add_signal_handler(signal.SIGTERM, handle_signal)
    except NotImplementedError:
        pass

    try:
        loop.run_until_complete(orchestrator.run())
    except KeyboardInterrupt:
        loop.run_until_complete(orchestrator.shutdown())
    finally:
        loop.close()


def main():
    config_path = sys.argv[1] if len(sys.argv) > 1 else None
    config = Config.load(config_path)

    setup_logging(config.get("general.log_level", "INFO"))
    log = logging.getLogger("jarvis")
    log.info("=== Jarvis Assistant v0.1.0 ===")

    ui_enabled = config.get("ui.enabled", True)

    if ui_enabled:
        try:
            run_with_ui(config)
        except ImportError:
            log.warning("PySide6 not available, running headless")
            run_headless(config)
    else:
        run_headless(config)


if __name__ == "__main__":
    main()
