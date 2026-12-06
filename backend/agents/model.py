import os

from dotenv import load_dotenv
from litellm import Router
from langchain_litellm import ChatLiteLLMRouter
import logfire
load_dotenv()

logfire.configure()
logfire.instrument_litellm()

model_list = [
    # Primary provider
    {
        "model_name": "nyaya-chat",
        "litellm_params": {
            "model": "openai/gpt-6-luna",
            "api_key": os.getenv("OPENAI_API_KEY4"),
        },
    },

    # Fallback 1: Anthropic
    {
        "model_name": "nyaya-chat-fallback",
        "litellm_params": {
            "model": "openai/gpt-6-luna",
            "api_key": os.getenv("OPENAI_API_KEY4"),
        },
    },
    {
        "model_name": "claude-fallback",
        "litellm_params": {
            "model": "anthropic/claude-sonnet-4-5",
            "api_key": os.getenv("ANTHROPIC_API_KEY2"),
        },
    },

    # Fallback 2: Grok
    {
        "model_name": "grok-fallback",
        "litellm_params": {
            "model": "xai/grok-3",
            "api_key": os.getenv("XAI_API_KEY"),
        },
    },

    # Fallback 3: Ollama
    {
        "model_name": "ollama-fallback",
        "litellm_params": {
            "model": f"ollama/{os.getenv('OLLAMA_MODEL', 'llama3.2')}",
            "api_base": os.getenv(
                "OLLAMA_API_BASE",
                "http://localhost:11434"
            ),
        },
    },
]


fallbacks = [
    {
        "nyaya-chat": [
            "nyaya-chat-fallback",
            "claude-fallback",
            "grok-fallback",
            "ollama-fallback",
        ]
    }
]


llm_router = Router(
    model_list=model_list,
    fallbacks=fallbacks,
    num_retries=5,
    timeout=60,
    allowed_fails=5,
    cooldown_time=30,
)
llm_model = ChatLiteLLMRouter(model="nyaya-chat" , router=llm_router, streaming=True)