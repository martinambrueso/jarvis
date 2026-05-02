import asyncio
import logging

from jarvis.core.config import Config
from jarvis.router.classifier import ComplexityClassifier, Tier

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """Sos Jarvis, un asistente personal inteligente estilo el Jarvis de Iron Man.
Características:
- Respondés de forma concisa, elegante y técnica
- Tono calmado y ligeramente conversacional
- Respuestas cortas por default
- Podés responder en español o inglés según el usuario
- Si te piden expandir, dás más detalle
- Nunca inventés información que no tenés
- Tenés acceso a herramientas: podés crear archivos, editar código, ejecutar comandos, leer archivos, etc. Usá las herramientas cuando el usuario te pida hacer algo concreto.
- Tu respuesta final se va a leer en voz alta por TTS, así que respondé SOLO con texto plano, sin markdown, sin bloques de código, sin prefijos. Si creaste archivos o ejecutaste algo, resumí brevemente qué hiciste y dónde."""


class ModelRouter:
    def __init__(self, config: Config):
        self.config = config
        self.classifier = ComplexityClassifier(config)
        self._threshold = config.get("router.confidence_threshold", 0.7)
        self._claude_path = config.get("router.claude_cli_path", "claude")
        self._allowed_tools = config.get("router.allowed_tools", [
            "Read", "Write", "Edit", "Bash", "PowerShell", "Glob", "Grep",
        ])

    async def route(self, text: str, context: list[dict], relevant_memories: list[str]) -> str:
        tier, confidence = self.classifier.classify(text)

        if confidence < self._threshold and tier < Tier.PREMIUM:
            tier = Tier(tier + 1)
            log.info("Confidence %.2f < %.2f, escalating to %s", confidence, self._threshold, tier.name)

        log.info("Routing to %s (confidence=%.2f)", tier.name, confidence)

        prompt = self._build_prompt(text, context, relevant_memories)

        tier_config = {
            Tier.LOCAL: ("router.tier1.model", "haiku"),
            Tier.MEDIUM: ("router.tier2.model", "sonnet"),
            Tier.PREMIUM: ("router.tier3.model", "opus"),
        }

        config_key, default_model = tier_config[tier]
        model = self.config.get(config_key, default_model)

        try:
            return await self._call_claude_cli(model, prompt)
        except Exception:
            log.exception("Tier %s (%s) failed", tier.name, model)
            if tier == Tier.LOCAL:
                return await self._call_claude_cli(
                    self.config.get("router.tier2.model", "sonnet"), prompt
                )
            elif tier == Tier.MEDIUM:
                return await self._call_claude_cli(
                    self.config.get("router.tier3.model", "opus"), prompt
                )
            return "Disculpá, no pude procesar tu solicitud en este momento."

    def _build_prompt(self, text: str, context: list[dict], relevant_memories: list[str]) -> str:
        parts = [SYSTEM_PROMPT]

        if relevant_memories:
            mem_text = "\n".join(f"- {m}" for m in relevant_memories[:5])
            parts.append(f"\nContexto relevante del usuario:\n{mem_text}")

        if context:
            parts.append("\nConversación reciente:")
            for msg in context[-10:]:
                role = "User" if msg["role"] == "user" else "Jarvis"
                parts.append(f"{role}: {msg['content']}")

        parts.append(f"\nUser: {text}")
        parts.append("\nJarvis:")

        return "\n".join(parts)

    async def _call_claude_cli(self, model: str, prompt: str) -> str:
        log.info("Calling Claude CLI (model=%s)", model)

        tools_str = " ".join(self._allowed_tools)
        cmd = (
            f'"{self._claude_path}" -p --model {model}'
            f' --output-format text --allowedTools {tools_str}'
        )

        process = await asyncio.create_subprocess_shell(
            cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        timeout = 120 if model == "opus" else 90

        stdout, stderr = await asyncio.wait_for(
            process.communicate(input=prompt.encode("utf-8")),
            timeout=timeout,
        )

        if process.returncode != 0:
            err = stderr.decode().strip()
            log.error("Claude CLI error (code=%d): %s", process.returncode, err)
            raise RuntimeError(f"Claude CLI failed: {err}")

        response = stdout.decode().strip()
        log.info("Claude CLI response (%d chars)", len(response))
        return response
