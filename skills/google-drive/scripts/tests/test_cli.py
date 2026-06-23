import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GDRIVE = os.path.join(HERE, "gdrive.py")


def run(args, env_home):
    env = dict(os.environ)
    env["CONNECTOR_SKILLS_HOME"] = env_home
    proc = subprocess.run(
        [sys.executable, GDRIVE, *args],
        capture_output=True, text=True, env=env,
    )
    return proc


def test_help_exits_zero():
    proc = subprocess.run(
        [sys.executable, GDRIVE, "--help"], capture_output=True, text=True
    )
    assert proc.returncode == 0
    assert "set-root" in proc.stdout


def test_auth_status_json_when_unconfigured(tmp_path):
    proc = run(["auth", "--status"], str(tmp_path))
    payload = json.loads(proc.stdout)
    assert payload["ok"] is True
    assert payload["data"]["authed"] is False


def test_set_root_persists(tmp_path):
    proc = run(["set-root", "FOLDER123"], str(tmp_path))
    payload = json.loads(proc.stdout)
    assert payload["ok"] is True
    assert payload["data"]["root_folder_id"] == "FOLDER123"
    # 再查 status 应带上 root
    proc2 = run(["auth", "--status"], str(tmp_path))
    assert json.loads(proc2.stdout)["data"]["root_folder_id"] == "FOLDER123"


def test_write_without_root_returns_error_json(tmp_path):
    # 未设 root，rename 应返回 no_root_folder 错误且退出码 1
    proc = run(["rename", "someid", "newname"], str(tmp_path))
    payload = json.loads(proc.stdout)
    assert payload["ok"] is False
    assert payload["error"] == "no_root_folder"
    assert proc.returncode == 1


def test_dry_run_write_without_root_still_rejected(tmp_path):
    # dry-run 也要先过围栏校验：未设 root 时仍报 no_root_folder
    proc = run(["--dry-run", "rename", "someid", "newname"], str(tmp_path))
    payload = json.loads(proc.stdout)
    assert payload["ok"] is False
    assert payload["error"] == "no_root_folder"
    assert proc.returncode == 1
