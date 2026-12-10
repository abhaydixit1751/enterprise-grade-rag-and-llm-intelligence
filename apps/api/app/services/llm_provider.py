"""LLM provider abstraction layer supporting OpenAI, Anthropic, Gemini, and Ollama."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, AsyncGenerator, Dict, List, Optional

from app.core.config import settings


class LLMProvider(ABC):
    @abstractmethod
    async def generate(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.1,
        max_tokens: Optional[int] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """Return dict with keys: content, tokens_input, tokens_output, cost_usd."""
        ...

    @abstractmethod
    async def stream(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.1,
        max_tokens: Optional[int] = None,
    ) -> AsyncGenerator[str, None]:
        ...

    @property
    @abstractmethod
    def provider_name(self) -> str:
        ...

    @property
    @abstractmethod
    def model_name(self) -> str:
        ...


class OpenAIProvider(LLMProvider):
    # Pricing per 1M tokens (as of late 2024)
    _PRICING = {
        "gpt-4o": (2.50, 10.00),
        "gpt-4o-mini": (0.15, 0.60),
        "gpt-4-turbo": (10.00, 30.00),
        "gpt-3.5-turbo": (0.50, 1.50),
    }

    def __init__(self, model: Optional[str] = None):
        from openai import AsyncOpenAI
        self._model = model or settings.OPENAI_DEFAULT_MODEL
        self._client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    @property
    def provider_name(self) -> str:
        return "openai"

    @property
    def model_name(self) -> str:
        return self._model

    def _estimate_cost(self, model: str, tokens_in: int, tokens_out: int) -> float:
        in_price, out_price = self._PRICING.get(model, (1.0, 3.0))
        return (tokens_in * in_price + tokens_out * out_price) / 1_000_000

    async def generate(self, messages, temperature=0.1, max_tokens=None, **kwargs) -> Dict[str, Any]:
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )
        choice = response.choices[0]
        usage = response.usage
        return {
            "content": choice.message.content,
            "tokens_input": usage.prompt_tokens,
            "tokens_output": usage.completion_tokens,
            "cost_usd": self._estimate_cost(self._model, usage.prompt_tokens, usage.completion_tokens),
        }

    async def stream(self, messages, temperature=0.1, max_tokens=None):
        stream = await self._client.chat.completions.create(
            model=self._model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta
            if delta and delta.content:
                yield delta.content


class AnthropicProvider(LLMProvider):
    _PRICING = {
        "claude-3-5-sonnet-20241022": (3.00, 15.00),
        "claude-3-5-haiku-20241022": (0.80, 4.00),
        "claude-3-opus-20240229": (15.00, 75.00),
    }

    def __init__(self, model: Optional[str] = None):
        import anthropic
        self._model = model or settings.ANTHROPIC_DEFAULT_MODEL
        self._client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    @property
    def provider_name(self) -> str:
        return "anthropic"

    @property
    def model_name(self) -> str:
        return self._model

    def _estimate_cost(self, model: str, tokens_in: int, tokens_out: int) -> float:
        in_price, out_price = self._PRICING.get(model, (3.0, 15.0))
        return (tokens_in * in_price + tokens_out * out_price) / 1_000_000

    async def generate(self, messages, temperature=0.1, max_tokens=None, **kwargs) -> Dict[str, Any]:
        system_msg = next((m["content"] for m in messages if m["role"] == "system"), None)
        human_msgs = [m for m in messages if m["role"] != "system"]
        response = await self._client.messages.create(
            model=self._model,
            max_tokens=max_tokens or 4096,
            temperature=temperature,
            system=system_msg or "You are a helpful AI assistant.",
            messages=human_msgs,
        )
        content = response.content[0].text
        return {
            "content": content,
            "tokens_input": response.usage.input_tokens,
            "tokens_output": response.usage.output_tokens,
            "cost_usd": self._estimate_cost(
                self._model, response.usage.input_tokens, response.usage.output_tokens
            ),
        }

    async def stream(self, messages, temperature=0.1, max_tokens=None):
        system_msg = next((m["content"] for m in messages if m["role"] == "system"), None)
        human_msgs = [m for m in messages if m["role"] != "system"]
        async with self._client.messages.stream(
            model=self._model,
            max_tokens=max_tokens or 4096,
            temperature=temperature,
            system=system_msg or "You are a helpful AI assistant.",
            messages=human_msgs,
        ) as s:
            async for text in s.text_stream:
                yield text


class OllamaProvider(LLMProvider):
    def __init__(self, model: Optional[str] = None):
        from langchain_ollama import ChatOllama
        self._model = model or settings.OLLAMA_DEFAULT_MODEL

    @property
    def provider_name(self) -> str:
        return "ollama"

    @property
    def model_name(self) -> str:
        return self._model

    async def generate(self, messages, temperature=0.1, max_tokens=None, **kwargs) -> Dict[str, Any]:
        import httpx
        payload = {
            "model": self._model,
            "messages": messages,
            "options": {"temperature": temperature},
            "stream": False,
        }
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(f"{settings.OLLAMA_BASE_URL}/api/chat", json=payload)
            resp.raise_for_status()
            data = resp.json()
        content = data["message"]["content"]
        return {"content": content, "tokens_input": 0, "tokens_output": 0, "cost_usd": 0.0}

    async def stream(self, messages, temperature=0.1, max_tokens=None):
        import httpx, json
        payload = {"model": self._model, "messages": messages, "stream": True}
        async with httpx.AsyncClient(timeout=120) as client:
            async with client.stream("POST", f"{settings.OLLAMA_BASE_URL}/api/chat", json=payload) as resp:
                async for line in resp.aiter_lines():
                    if line:
                        data = json.loads(line)
                        if not data.get("done"):
                            yield data["message"]["content"]


class MockProvider(LLMProvider):
    """Deterministic mock for tests and demos — no API key required."""

    @property
    def provider_name(self) -> str:
        return "mock"

    @property
    def model_name(self) -> str:
        return "mock-model"

    async def generate(self, messages, temperature=0.1, max_tokens=None, **kwargs) -> Dict[str, Any]:
        query = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        return {
            "content": f"[Mock response] I found relevant information about: {query[:100]}",
            "tokens_input": 100,
            "tokens_output": 50,
            "cost_usd": 0.0,
        }

    async def stream(self, messages, temperature=0.1, max_tokens=None):
        for word in "[Mock] Streaming response about your query.".split():
            yield word + " "


def get_llm_provider(provider: Optional[str] = None, model: Optional[str] = None) -> LLMProvider:
    """Factory — returns the appropriate provider, with mock fallback."""
    resolved = provider or "mock"

    if resolved == "openai" and settings.OPENAI_API_KEY:
        return OpenAIProvider(model)
    if resolved == "anthropic" and settings.ANTHROPIC_API_KEY:
        return AnthropicProvider(model)
    if resolved == "ollama":
        return OllamaProvider(model)
    # Default: mock (safe for dev/CI without keys)
    return MockProvider()
