"""OAuth 2.0 认证与 Drive service 构建。

- credentials.json：用户从 Google Cloud Console 下载的 OAuth Client（应用身份）。
- token.json：首次授权后自动生成的用户令牌，含 refresh_token 自动续期。

注意：google 库为可选依赖，import 延迟到真正需要时，使依赖缺失给出清晰提示，
且不影响纯逻辑模块的离线测试。
"""
import os

import _config

SCOPES = ["https://www.googleapis.com/auth/drive"]


class NoCredentialsError(Exception):
    pass


class MissingDependencyError(Exception):
    pass


def _import_google():
    try:
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build
    except ImportError as e:
        raise MissingDependencyError(
            "Google client libraries not installed. "
            "Run: pip install -r requirements.txt"
        ) from e
    return Credentials, InstalledAppFlow, Request, build


def auth_status():
    """离线可判定的授权状态摘要。"""
    has_credentials = _config.credentials_path().exists()
    has_token = _config.token_path().exists()
    return {
        "authed": has_token,
        "has_credentials": has_credentials,
        "has_token": has_token,
        "root_folder_id": _config.get_root_folder_id(),
    }


def _load_or_refresh_credentials():
    Credentials, InstalledAppFlow, Request, _ = _import_google()
    creds = None
    token_p = _config.token_path()
    if token_p.exists():
        creds = Credentials.from_authorized_user_file(str(token_p), SCOPES)
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        _save_token(creds)
        return creds
    # 需要首次授权
    cred_p = _config.credentials_path()
    if not cred_p.exists():
        raise NoCredentialsError(
            f"missing {cred_p}; see references/setup-oauth.md"
        )
    flow = InstalledAppFlow.from_client_secrets_file(str(cred_p), SCOPES)
    creds = flow.run_local_server(port=0)
    _save_token(creds)
    return creds


def _save_token(creds):
    token_p = _config.token_path()
    _config.base_dir().mkdir(parents=True, exist_ok=True)
    token_p.write_text(creds.to_json(), encoding="utf-8")
    try:
        os.chmod(token_p, 0o600)
    except OSError:
        pass  # Windows 上 chmod 可能无效，忽略


def get_service():
    """返回已认证的 Drive API service 对象。"""
    _, _, _, build = _import_google()
    creds = _load_or_refresh_credentials()
    return build("drive", "v3", credentials=creds)
