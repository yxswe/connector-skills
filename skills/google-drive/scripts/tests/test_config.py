import _config


def test_paths_under_home(tmp_path, monkeypatch):
    monkeypatch.setenv("CONNECTOR_SKILLS_HOME", str(tmp_path))
    assert _config.base_dir() == tmp_path / "google-drive"
    assert _config.credentials_path() == tmp_path / "google-drive" / "credentials.json"
    assert _config.token_path() == tmp_path / "google-drive" / "token.json"
    assert _config.config_path() == tmp_path / "google-drive" / "config.json"


def test_read_config_missing_returns_empty(tmp_path, monkeypatch):
    monkeypatch.setenv("CONNECTOR_SKILLS_HOME", str(tmp_path))
    assert _config.read_config() == {}


def test_write_then_read_root_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("CONNECTOR_SKILLS_HOME", str(tmp_path))
    _config.set_root_folder_id("FOLDER123")
    assert _config.get_root_folder_id() == "FOLDER123"
    assert _config.read_config()["root_folder_id"] == "FOLDER123"


def test_get_root_folder_missing_returns_none(tmp_path, monkeypatch):
    monkeypatch.setenv("CONNECTOR_SKILLS_HOME", str(tmp_path))
    assert _config.get_root_folder_id() is None
