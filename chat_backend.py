"""Multi-provider CLI chat backend. Live providers are optional; tests use fixtures."""
from __future__ import annotations
import asyncio
import os
from dataclasses import dataclass, field
from typing import AsyncIterator, Protocol

class ConfigurationError(RuntimeError):
    """Raised locally when provider configuration is incomplete."""

class ProviderError(RuntimeError):
    """Raised for unsupported providers or provider failures."""

@dataclass
class ChatResult:
    text: str
    provider: str
    status: str = "ok"

def normalize_response(text: str | None, provider: str) -> ChatResult:
    clean = (text or "").strip()
    if not clean:
        return ChatResult("The model returned an empty response.", provider, "empty")
    return ChatResult(clean, provider, "ok")

@dataclass
class Conversation:
    conversation_id: str
    messages: list[dict[str, str]] = field(default_factory=list)

    def add(self, role: str, content: str) -> None:
        if role not in {"user", "assistant", "system"}:
            raise ValueError(f"Unsupported role: {role}")
        self.messages.append({"role": role, "content": content})

class Provider(Protocol):
    name: str
    def reply(self, prompt: str) -> str: ...

class FixtureProvider:
    """Offline provider used for demos and deterministic tests."""
    name = "demo"
    def __init__(self, response: str = "Demo response") -> None:
        self.response = response
    def reply(self, prompt: str) -> str:
        if prompt == "__raise__":
            raise ProviderError("Simulated provider exception.")
        return self.response

def validate_provider_name(name: str) -> str:
    normalized = name.strip().lower()
    if normalized not in {"demo", "openai", "gemini"}:
        raise ProviderError(
            f"Unknown provider '{name}'. Choose: demo, openai, gemini."
        )
    return normalized

def inspect_configuration(provider: str, environ=None) -> dict[str, str]:
    """Check credentials locally; this function makes no network calls."""
    provider = validate_provider_name(provider)
    env = os.environ if environ is None else environ
    if provider == "openai":
        key = env.get("OPENAI_API_KEY", "").strip()
        if not key:
            raise ConfigurationError(
                "OPENAI_API_KEY is missing. Set it before selecting OpenAI."
            )
        return {"api_key": key, "model": env.get("OPENAI_MODEL", "gpt-4o-mini")}
    if provider == "gemini":
        key = env.get("GEMINI_API_KEY", "").strip()
        if not key:
            raise ConfigurationError(
                "GEMINI_API_KEY is missing. Set it before selecting Gemini."
            )
        return {"api_key": key, "model": env.get("GEMINI_MODEL", "gemini-2.0-flash")}
    return {}

class OpenAIProvider:
    name = "openai"
    def __init__(self, config: dict[str, str]) -> None:
        self.config = config
    def reply(self, prompt: str) -> str:
        # Configuration is inspected before importing/calling the network SDK.
        from openai import OpenAI
        client = OpenAI(api_key=self.config["api_key"])
        response = client.chat.completions.create(
            model=self.config["model"],
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content or ""

class GeminiProvider:
    name = "gemini"
    def __init__(self, config: dict[str, str]) -> None:
        self.config = config
    def reply(self, prompt: str) -> str:
        from google import genai
        client = genai.Client(api_key=self.config["api_key"])
        response = client.models.generate_content(
            model=self.config["model"], contents=prompt
        )
        return response.text or ""

def create_provider(name: str, environ=None) -> Provider:
    name = validate_provider_name(name)
    if name == "demo":
        return FixtureProvider()
    config = inspect_configuration(name, environ)
    if name == "openai":
        return OpenAIProvider(config)
    return GeminiProvider(config)

def safe_reply(provider: Provider, prompt: str) -> ChatResult:
    try:
        return normalize_response(provider.reply(prompt), provider.name)
    except Exception as exc:
        return ChatResult(f"Error: {exc}", provider.name, "error")

async def simulated_stream(chunks: list[str], interrupt_after: int | None = None) -> AsyncIterator[str]:
    """Async stream fixture; interrupt_after simulates a dropped stream."""
    for index, chunk in enumerate(chunks):
        if interrupt_after is not None and index >= interrupt_after:
            raise ConnectionError("Stream interrupted.")
        await asyncio.sleep(0)
        yield chunk

async def collect_stream(chunks: list[str], interrupt_after: int | None = None) -> str:
    collected = []
    async for chunk in simulated_stream(chunks, interrupt_after):
        collected.append(chunk)
    return "".join(collected)

def run_cli() -> None:
    print("Multi-Model AI Chat")
    print("Providers: demo, openai, gemini")
    try:
        selected = input("Choose provider: ").strip()
        provider = create_provider(selected)  # validates name/config before requests
        print(f"Using {provider.name}. Type 'exit' to quit.")
        while True:
            try:
                prompt = input("You: ").strip()
            except EOFError:
                print("\nGoodbye!")
                return
            if prompt.lower() in {"exit", "quit"}:
                print("Goodbye!")
                return
            if not prompt:
                print("Assistant: Please enter a non-empty message.")
                continue
            result = safe_reply(provider, prompt)
            print(f"Assistant: {result.text}")
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")
    except (ConfigurationError, ProviderError) as exc:
        print(f"Local setup error: {exc}")

if __name__ == "__main__":
    run_cli()
