"""Configuration tests."""

from app.config import Settings


def test_settings_have_safe_local_defaults() -> None:
    settings = Settings(_env_file=None)

    assert settings.mock_mode is True
    assert settings.bedrock_model_id == "us.amazon.nova-2-lite-v1:0"
    assert settings.bedrock_fallback_model_id == "us.amazon.nova-lite-v1:0"
    assert settings.aws_region == "us-east-1"
    assert settings.cors_origin_list == ["http://localhost:5173"]


def test_cors_origins_are_normalized() -> None:
    settings = Settings(
        _env_file=None,
        cors_origins="http://localhost:5173, https://example.com,",
    )

    assert settings.cors_origin_list == [
        "http://localhost:5173",
        "https://example.com",
    ]
