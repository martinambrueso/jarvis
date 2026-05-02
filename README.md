# Jarvis - Asistente Personal por Voz

Asistente de voz para Windows que escucha un wake word ("Hey Jarvis"), transcribe lo que decís, rutea la consulta al modelo Claude apropiado según complejidad, y responde por voz.

## Arquitectura

```
Mic -> Wake Word (openwakeword) -> VAD (silero) -> STT (faster-whisper)
    -> Intent Parser (tier 0: comandos directos)
    -> Model Router (tier 1: haiku, tier 2: sonnet, tier 3: opus)
    -> TTS (piper / elevenlabs) -> Speaker
```

### Tiers del Router

| Tier | Modelo | Uso |
|------|--------|-----|
| 0 | Regex/reglas | Comandos directos: abrir app, volumen, timer |
| 1 | Haiku | Queries simples, clasificación, reformulación |
| 2 | Sonnet | Resúmenes, emails, debugging, scripting |
| 3 | Opus | Reasoning complejo, arquitectura, análisis largo |

### Estructura de Carpetas

```
jarvis/
  core/           # Config, EventBus, Orchestrator
  audio/          # Wake word, VAD, recorder, player
  stt/            # Transcriber (faster-whisper)
  tts/            # Synthesizer (piper, elevenlabs)
  router/         # Intent parser, classifier, model router
  memory/         # Short-term (ventana) + long-term (ChromaDB)
  tools/          # Registry + tools: system, multimedia, filesystem, browser, productivity, dev
  ui/             # Overlay PySide6 (subtítulos + estado)
main.py           # Entry point
config.yaml       # Configuración principal
```

## Setup

### Requisitos

- Python 3.12+ (testeado con 3.14.4)
- Claude Code CLI instalado y autenticado (`claude` debe estar en PATH)
- Windows 10/11
- Micrófono funcionando

### Instalación

```powershell
# 1. Clonar/copiar el proyecto
cd jarvis

# 2. Crear venv e instalar deps
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt

# 3. Descargar modelos onnx de openwakeword (IMPORTANTE - sin esto no arranca)
.venv\Scripts\python -c "from openwakeword.utils import download_models; download_models()"

# 4. Copiar .env.example a .env y configurar si usás ElevenLabs/Porcupine
copy .env.example .env

# 5. Crear directorios necesarios
mkdir assets\sounds data

# 6. Generar sonido de activación
.venv\Scripts\python -c "import numpy as np; from scipy.io import wavfile; sr=16000; t=np.linspace(0,0.3,int(sr*0.3),endpoint=False); wavfile.write('assets/sounds/activate.wav',sr,(np.sin(2*np.pi*880*t)*np.linspace(1,0,len(t))*0.5*32767).astype(np.int16))"

# 7. Correr
.venv\Scripts\python main.py
```

### Primera ejecución

- La primera vez que hables, faster-whisper descarga el modelo STT (~75MB para "tiny")
- Decí **"Hey Jarvis"** para activar (no solo "Jarvis")
- El overlay de PySide6 muestra el estado: idle, listening, processing, speaking

## Configuración

Todo en `config.yaml`:

- **Wake word**: `audio.wake_word.words` - default `["hey_jarvis"]`
- **Sensibilidad wake word**: `audio.wake_word.sensitivity` - default 0.5 (bajar para más detecciones)
- **STT**: `stt.device` - `cpu` o `cuda` (si tenés GPU NVIDIA con CUDA)
- **TTS**: `tts.engine` - `piper` (local, gratis) o `elevenlabs` (cloud, mejor calidad)
- **UI**: `ui.enabled` - true/false para el overlay

## Notas

- Torch instalado como CPU-only. Para GPU: `pip install torch --index-url https://download.pytorch.org/whl/cu121`
- Piper TTS viene con voz inglesa (`en_GB-alan-medium`). Para español hay que descargar otro modelo
- Wake word no funciona bien por RDP (audio comprimido). Usar físicamente en la PC
- 29 tools registradas para automatización de Windows (abrir apps, filesystem, clipboard, etc.)
