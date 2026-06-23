import pytest
import _auth


def test_missing_credentials_raises(tmp_path, monkeypatch):
    monkeypatch.setenv("CONNECTOR_SKILLS_HOME", str(tmp_path))
    # 既无 token 也无 credentials
    with pytest.raises(_auth.NoCredentialsError):
        _auth.get_service()


def test_auth_status_not_configured(tmp_path, monkeypatch):
    monkeypatch.setenv("CONNECTOR_SKILLS_HOME", str(tmp_path))
    status = _auth.auth_status()
    assert status["authed"] is False
    assert status["has_credentials"] is False
    assert status["has_token"] is False


def test_auth_status_has_credentials_no_token(tmp_path, monkeypatch):
    monkeypatch.setenv("CONNECTOR_SKILLS_HOME", str(tmp_path))
    import _config
    _config.base_dir().mkdir(parents=True, exist_ok=True)
    _config.credentials_path().write_text("{}", encoding="utf-8")
    status = _auth.auth_status()
    assert status["has_credentials"] is True
    assert status["has_token"] is False
    assert status["authed"] is False
