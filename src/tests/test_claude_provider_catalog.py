from src.providers.catalog import get_preset


def test_anthropic_api_preset_has_current_static_model_fallbacks():
    preset = get_preset("anthropic", "api")

    assert preset is not None
    assert preset.models_url == "https://api.anthropic.com/v1/models?limit=1000"
    assert preset.models_auth == "anthropic-x-api-key"
    assert {
        "claude-opus-4-8",
        "claude-opus-5-5",
        "claude-opus-5-6",
        "claude-sonnet-4-6",
        "claude-sonnet-5",
        "claude-sonnet-5-5",
        "claude-sonnet-5-6",
        "claude-haiku-4-5",
        "claude-haiku-5-5",
    } <= set(preset.static_models)


def test_anthropic_api_preset_keeps_api_protocol_endpoints():
    preset = get_preset("anthropic", "api")

    assert preset is not None
    assert preset.protocols == {
        "anthropic": "https://api.anthropic.com/v1/messages",
        "openai-chat": "https://api.anthropic.com/v1/chat/completions",
    }
