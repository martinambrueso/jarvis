# Jarvis - Asistente Personal por Voz

## Qué es

Asistente de voz para Windows con arquitectura modular: wake word -> VAD -> STT -> router de modelos por tiers -> TTS. Usa Claude CLI como backend LLM (no API directa).

## Stack

- **Audio**: sounddevice, openwakeword (wake word), silero-vad (VAD)
- **STT**: faster-whisper (tiny/base según duración)
- **TTS**: piper-tts (local) o ElevenLabs (cloud)
- **LLM**: Claude CLI (`claude` command) - ruteado por tiers (haiku/sonnet/opus)
- **Memory**: ChromaDB + sentence-transformers para long-term, ventana deslizante para short-term
- **UI**: PySide6 overlay
- **Tools**: 29 tools de automatización Windows (system, multimedia, filesystem, browser, productivity, dev)

## Arquitectura clave

- `main.py` arranca el orchestrator + UI en thread separado
- `jarvis/core/orchestrator.py` es el cerebro: conecta todos los módulos via EventBus
- `jarvis/core/events.py` define el EventBus async
- `jarvis/router/model_router.py` clasifica complejidad y rutea a haiku/sonnet/opus
- `jarvis/router/intent_parser.py` intercepta tier 0 (comandos regex directos)
- Config en `config.yaml`, secrets en `.env`

## Convenciones

- Todo async con asyncio
- EventBus para comunicación entre módulos (publish/subscribe)
- Config accesible con dot notation: `config.get("audio.sample_rate")`
- Logs con `logging` estándar
- El usuario habla español (Argentina)

## Setup rápido

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -c "from openwakeword.utils import download_models; download_models()"
mkdir assets\sounds data
# Generar activate.wav (ver README.md)
.venv\Scripts\python main.py
```

## Estado actual

- Código completo y funcional
- Primera ejecución exitosa (2026-05-02)
- Wake word: funciona con micrófono real, NO funciona por RDP (audio comprimido)
- Torch es CPU-only (instalar versión CUDA para mejor performance de Whisper)
- Piper TTS configurado con voz inglesa, pendiente cambiar a español

## Pendientes

- Testear flujo completo con micrófono real (no RDP)
- Considerar agregar hotkey (Ctrl+Shift+J) como activación alternativa al wake word
- Cambiar modelo Piper TTS a voz en español
- Instalar torch con CUDA si hay GPU NVIDIA disponible
