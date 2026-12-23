from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from tools.nl2sql import models as module


async def test_official_async_model_adapter_selected_deployments(settings, monkeypatch):
    client = AsyncMock()
    client.embeddings.create.return_value = SimpleNamespace(
        data=[SimpleNamespace(embedding=[0, 0, 1])]
    )
    client.chat.completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="SELECT 1"))]
    )
    factory = Mock(return_value=client)
    monkeypatch.setattr(module, "AsyncOpenAI", factory)
    monkeypatch.setattr(module, "get_bearer_token_provider", Mock(return_value="mock-provider"))
    models = module.Models(settings, object())
    assert factory.call_args.kwargs["base_url"] == "https://example.openai.azure.com/openai/v1/"
    assert factory.call_args.kwargs["api_key"] == "mock-provider"
    assert await models.embed("approved schema") == [0, 0, 1]
    assert client.embeddings.create.call_args.kwargs["model"] == "embedding"
    assert client.embeddings.create.call_args.kwargs["dimensions"] == 3
    assert await models.generate("question", None, [], {"dbo.Products"}) == "SELECT 1"
    assert client.chat.completions.create.call_args.kwargs["model"] == "generation"
    await models.close()
    client.close.assert_awaited_once()


# --- Native Azure AI Gateway route (Agent LZ #1023) -------------------------

import pytest
from pydantic import ValidationError

from tools.nl2sql.config import Settings, load_settings

GATEWAY = "https://gw.eastus2-01.ai.gateway.azure.com"


def _gateway_settings(settings, **overrides):
    return Settings(
        **(
            settings.model_dump()
            | {"AI_GATEWAY_ENABLED": True, "AI_GATEWAY_ENDPOINT": GATEWAY}
            | overrides
        )
    )


def _route(monkeypatch, settings):
    client = AsyncMock()
    factory = Mock(return_value=client)
    provider = Mock(return_value="token-provider")
    monkeypatch.setattr(module, "AsyncOpenAI", factory)
    monkeypatch.setattr(module, "get_bearer_token_provider", provider)
    module.Models(settings, "credential")
    return factory.call_args.kwargs["base_url"], provider.call_args.args


def test_direct_route_is_the_default(settings, monkeypatch):
    assert settings.AI_GATEWAY_ENABLED is False
    assert _route(monkeypatch, settings) == (
        "https://example.openai.azure.com/openai/v1/",
        ("credential", "https://cognitiveservices.azure.com/.default"),
    )


def test_gateway_route_uses_gateway_path_and_audience(settings, monkeypatch):
    assert _route(monkeypatch, _gateway_settings(settings)) == (
        f"{GATEWAY}/default/models/openai/v1/",
        ("credential", "https://ai.gateway.azure.com/.default"),
    )


async def test_gateway_chat_and_embedding_use_alias_names_without_fallback(settings, monkeypatch):
    client = AsyncMock()
    client.embeddings.create.side_effect = RuntimeError("gateway rejected the request")
    factory = Mock(return_value=client)
    monkeypatch.setattr(module, "AsyncOpenAI", factory)
    monkeypatch.setattr(module, "get_bearer_token_provider", Mock(return_value="token-provider"))
    models = module.Models(_gateway_settings(settings), object())

    with pytest.raises(RuntimeError, match="gateway rejected"):
        await models.embed("schema")
    client.chat.completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="SELECT 1"))]
    )
    assert await models.generate("question", None, [], {"dbo.Products"}) == "SELECT 1"

    assert factory.call_count == 1
    assert client.embeddings.create.call_args.kwargs["model"] == "embedding"
    assert client.chat.completions.create.call_args.kwargs["model"] == "generation"


@pytest.mark.parametrize("endpoint", [None, "", "http://gw.example.invalid", f"{GATEWAY}/openai"])
def test_enabled_gateway_requires_a_hostname_endpoint(settings, endpoint):
    with pytest.raises(ValidationError, match="AI_GATEWAY_ENDPOINT"):
        _gateway_settings(settings, AI_GATEWAY_ENDPOINT=endpoint)


def test_published_disabled_route_parses_from_app_configuration(configuration):
    from shared.config import ConfigurationValue

    loaded = load_settings(
        {
            **configuration,
            "AI_GATEWAY_ENABLED": ConfigurationValue("false"),
            "AI_GATEWAY_ENDPOINT": ConfigurationValue(""),
        }
    )
    enabled = load_settings(
        {
            **configuration,
            "AI_GATEWAY_ENABLED": ConfigurationValue("true"),
            "AI_GATEWAY_ENDPOINT": ConfigurationValue(GATEWAY),
        }
    )

    assert loaded.AI_GATEWAY_ENABLED is False and loaded.AI_GATEWAY_ENDPOINT is None
    assert enabled.AI_GATEWAY_ENABLED is True
