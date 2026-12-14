from pathlib import Path

from nemoguardrails.integrations.langchain.middleware import (
    GuardrailsMiddleware,
)

CONFIG_PATH = Path(__file__).parent / "config"

guardrails = GuardrailsMiddleware(
    config_path=str(CONFIG_PATH),
    blocked_input_message=(
        "I'm NyayaAI, an Indian legal research assistant. "
        "I can help with Indian laws, judgments, legal procedures "
        "and related legal questions. Please ask a legal question."
    ),
    raise_on_violation=False,
)
