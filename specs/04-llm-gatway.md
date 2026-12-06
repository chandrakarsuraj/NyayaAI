LiteLLM Router

NyayaAI uses LiteLLM Router SDK to manage LLM providers and model routing.

Providers

OpenAI – Primary model

Anthropic – Fallback 1

Grok (xAI) – Fallback 2

Ollama – Fallback 3

Features

Centralized model routing using the nyaya-chat alias.

Automatic fallback when a provider fails.

Configurable retries and timeouts.
.

Architecture

FastAPI → LangGraph Agent → LiteLLM Router → LLM Provider

LiteLLM runs as an SDK within the backend. No separate LiteLLM Proxy service is required.

