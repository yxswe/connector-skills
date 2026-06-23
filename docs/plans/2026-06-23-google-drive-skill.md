# Google Drive Connector Skill 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个自包含的 `google-drive` skill(隶属新插件 `connector-skills`),让 Claude Code 这类 agent 能 list/search/read/download/modify 用户的 Google Drive 内容。

**Architecture:** 统一 Python CLI(`gdrive.py`)封装官方 Google Drive API,经 Bash 调用,JSON 输出到 stdout。OAuth 个人账号认证(token 自动续期)。应用层文件夹围栏(`root_folder_id`)强制所有命令只在指定子树内活动。Workspace 文件智能导出。删除分级安全。

**Tech Stack:** Python 3.14、pytest 8.3、google-api-python-client、google-auth-oauthlib、google-auth-httplib2

**仓库根目录:** `~/source/repos/connector-skills/`(已初始化 git,已有 `docs/specs/` 和 `.gitignore`)

---

## 文件结构

| 文件 | 职责 |
|------|------|
| `skills/google-drive/scripts/gdrive.py` | CLI 入口:argparse 子命令分发,调用各 handler,统一 JSON 输出 |
| `skills/google-drive/scripts/_config.py` | 路径常量 + 读写 `~/.connector-skills/google-drive/config.json` |
| `skills/google-drive/scripts/_output.py` | 统一 JSON 成功/失败输出,错误码 + hint |
| `skills/google-drive/scripts/_auth.py` | OAuth 流程、token 缓存与续期、构建 Drive service |
| `skills/google-drive/scripts/_fence.py` | 围栏:判断 file_id 是否在 root_folder_id 子树内 |
| `skills/google-drive/scripts/_export.py` | Workspace mimeType → 导出格式映射 |
| `skills/google-drive/scripts/_commands.py` | 各子命令业务逻辑(list/search/read/download/upload/...) |
| `skills/google-drive/scripts/requirements.txt` | 三个 Google 依赖 |
| `skills/google-drive/SKILL.md` | agent 面向指令(frontmatter + 用法) |
| `skills/google-drive/references/setup-oauth.md` | 一次性配置指南 |
| `skills/google-drive/references/query-syntax.md` | Drive 查询语法速查 |
| `skills/google-drive/references/smoke-test.md` | 手动冒烟测试清单 |
| `.claude-plugin/plugin.json` | 插件元数据 |
| `.claude-plugin/marketplace.json` | 本地 marketplace |
| `package.json` | npm 元数据(对齐现有插件惯例) |
| `README.md` | 插件说明 |
| `skills/google-drive/scripts/tests/*` | pytest 单元测试(mock Drive API) |

**设计原则:** `gdrive.py` 只做参数解析与分发,薄;业务逻辑在 `_commands.py`;每个 `_*.py` 模块单一职责,可独立 mock 测试。纯逻辑模块(`_config`、`_output`、`_export`、`_fence`)不依赖真实 Google 账号,全部离线可测。

---

## Task 1: 插件骨架与元数据

**Files:**
- Create: `.claude-plugin/plugin.json`
- Create: `.claude-plugin/marketplace.json`
- Create: `package.json`
- Create: `README.md`
- Create: `skills/google-drive/scripts/requirements.txt`

- [ ] **Step 1: 创建 plugin.json**

文件 `.claude-plugin/plugin.json`:

```json
{
  "name": "connector-skills",
  "description": "Connector skills for external services. First connector: Google Drive (list/search/read/download/modify).",
  "version": "0.1.0",
  "author": {
    "name": "yanxiao"
  },
  "license": "MIT",
  "keywords": ["skills", "connector", "google-drive", "claude-code"]
}
```

- [ ] **Step 2: 创建 marketplace.json**

文件 `.claude-plugin/marketplace.json`:

```json
{
  "name": "connector-skills-dev",
  "description": "本地开发 marketplace — Connector skills",
  "owner": {
    "name": "yanxiao"
  },
  "plugins": [
    {
      "name": "connector-skills",
      "description": "Connector skills for external services (Google Drive first).",
      "version": "0.1.0",
      "source": "./"
    }
  ]
}
```

- [ ] **Step 3: 创建 package.json**

文件 `package.json`:

```json
{
  "name": "connector-skills",
  "version": "0.1.0",
  "description": "Connector skills for external services (Google Drive first).",
  "license": "MIT",
  "keywords": ["claude-code", "skills", "connector", "google-drive"]
}
```

- [ ] **Step 4: 创建 requirements.txt**

文件 `skills/google-drive/scripts/requirements.txt`:

```
google-api-python-client>=2.0
google-auth-oauthlib>=1.0
google-auth-httplib2>=0.2
```

- [ ] **Step 5: 创建 README.md**

文件 `README.md`:

```markdown
# connector-skills

Connector skills for external services, callable by Claude Code agents.

## Skills

- **google-drive** — list / search / read / download / modify your Google Drive
  via a self-contained Python CLI over the official Drive API.

## Setup

See `skills/google-drive/references/setup-oauth.md` for one-time OAuth setup.

Credentials and tokens are stored in `~/.connector-skills/` and never committed.
```

- [ ] **Step 6: 验证 JSON 合法**

Run: `python -c "import json; [json.load(open(p)) for p in ['.claude-plugin/plugin.json','.claude-plugin/marketplace.json','package.json']]; print('all valid')"`
Expected: 输出 `all valid`

- [ ] **Step 7: Commit**

```bash
git add .claude-plugin package.json README.md skills/google-drive/scripts/requirements.txt
git commit -m "feat: scaffold connector-skills plugin with google-drive skill skeleton"
```

---

## Task 2: pytest 基础设施

**Files:**
- Create: `skills/google-drive/scripts/tests/__init__.py`
- Create: `skills/google-drive/scripts/tests/conftest.py`
- Create: `skills/google-drive/scripts/pytest.ini`

- [ ] **Step 1: 创建空的 tests 包**

文件 `skills/google-drive/scripts/tests/__init__.py`(空文件):

```python
```

- [ ] **Step 2: 创建 pytest.ini**

文件 `skills/google-drive/scripts/pytest.ini`:

```ini
[pytest]
testpaths = tests
python_files = test_*.py
addopts = -v
```

- [ ] **Step 3: 创建 conftest.py(让测试能 import 脚本模块)**

文件 `skills/google-drive/scripts/tests/conftest.py`:

```python
import os
import sys

# 把 scripts/ 目录加入 import 路径,使测试可 import _config、_output 等模块
SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)
```

- [ ] **Step 4: 加一个 sanity 测试确认基础设施可用**

文件 `skills/google-drive/scripts/tests/test_sanity.py`:

```python
def test_sanity():
    assert True
```

- [ ] **Step 5: 运行确认 pytest 工作**

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_sanity.py`
Expected: PASS,1 passed

- [ ] **Step 6: Commit**

```bash
git add skills/google-drive/scripts/tests skills/google-drive/scripts/pytest.ini
git commit -m "test: add pytest infrastructure for google-drive scripts"
```

---

## Task 3: 统一 JSON 输出模块（_output.py）

**Files:**
- Create: `skills/google-drive/scripts/_output.py`
- Test: `skills/google-drive/scripts/tests/test_output.py`

- [ ] **Step 1: 写失败的测试**

文件 `skills/google-drive/scripts/tests/test_output.py`:

```python
import json
import _output


def test_ok_payload_shape():
    payload = _output.ok("search", [{"id": "1AbC", "name": "Q2"}])
    assert payload["ok"] is True
    assert payload["command"] == "search"
    assert payload["data"] == [{"id": "1AbC", "name": "Q2"}]


def test_err_payload_shape():
    payload = _output.err("file_not_found", "No file with id 1AbC", "use search")
    assert payload["ok"] is False
    assert payload["error"] == "file_not_found"
    assert payload["message"] == "No file with id 1AbC"
    assert payload["hint"] == "use search"


def test_print_ok_writes_json_to_stdout(capsys):
    _output.print_result(_output.ok("list", []))
    out = capsys.readouterr().out
    parsed = json.loads(out)
    assert parsed["ok"] is True
    assert parsed["command"] == "list"
```

- [ ] **Step 2: 运行确认失败**

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_output.py`
Expected: FAIL with `ModuleNotFoundError: No module named '_output'`

- [ ] **Step 3: 实现 _output.py**

文件 `skills/google-drive/scripts/_output.py`:

```python
"""统一 JSON 输出：成功 / 失败两种结构，外加打印助手。"""
import json
import sys


def ok(command, data):
    return {"ok": True, "command": command, "data": data}


def err(error, message, hint=""):
    return {"ok": False, "error": error, "message": message, "hint": hint}


def print_result(payload):
    """成功与失败结果都打印 JSON 到 stdout（agent 解析）；
    失败时把 message/hint 额外写到 stderr 方便人类阅读。"""
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    if not payload.get("ok", False):
        sys.stderr.write(f"[{payload['error']}] {payload['message']}\n")
        if payload.get("hint"):
            sys.stderr.write(f"hint: {payload['hint']}\n")
```

- [ ] **Step 4: 运行确认通过**

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_output.py`
Expected: PASS，3 passed

- [ ] **Step 5: Commit**

```bash
git add skills/google-drive/scripts/_output.py skills/google-drive/scripts/tests/test_output.py
git commit -m "feat: add unified JSON output module"
```

---

## Task 4: 配置与路径模块（_config.py）

**Files:**
- Create: `skills/google-drive/scripts/_config.py`
- Test: `skills/google-drive/scripts/tests/test_config.py`

- [ ] **Step 1: 写失败的测试**

文件 `skills/google-drive/scripts/tests/test_config.py`:

```python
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
```

- [ ] **Step 2: 运行确认失败**

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_config.py`
Expected: FAIL with `ModuleNotFoundError: No module named '_config'`

- [ ] **Step 3: 实现 _config.py**

文件 `skills/google-drive/scripts/_config.py`:

```python
"""路径常量与 config.json 读写。

凭据/配置默认位于 ~/.connector-skills/google-drive/。
可用环境变量 CONNECTOR_SKILLS_HOME 覆盖（便于测试）。
"""
import json
import os
from pathlib import Path


def _home():
    override = os.environ.get("CONNECTOR_SKILLS_HOME")
    if override:
        return Path(override)
    return Path.home() / ".connector-skills"


def base_dir():
    return _home() / "google-drive"


def credentials_path():
    return base_dir() / "credentials.json"


def token_path():
    return base_dir() / "token.json"


def config_path():
    return base_dir() / "config.json"


def read_config():
    p = config_path()
    if not p.exists():
        return {}
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def write_config(cfg):
    base_dir().mkdir(parents=True, exist_ok=True)
    with open(config_path(), "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def get_root_folder_id():
    return read_config().get("root_folder_id")


def set_root_folder_id(folder_id):
    cfg = read_config()
    cfg["root_folder_id"] = folder_id
    write_config(cfg)
```

- [ ] **Step 4: 运行确认通过**

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_config.py`
Expected: PASS，4 passed

- [ ] **Step 5: Commit**

```bash
git add skills/google-drive/scripts/_config.py skills/google-drive/scripts/tests/test_config.py
git commit -m "feat: add config and path module with CONNECTOR_SKILLS_HOME override"
```

---

## Task 5: Workspace 导出映射（_export.py）

**Files:**
- Create: `skills/google-drive/scripts/_export.py`
- Test: `skills/google-drive/scripts/tests/test_export.py`

- [ ] **Step 1: 写失败的测试**

文件 `skills/google-drive/scripts/tests/test_export.py`:

```python
import pytest
import _export


def test_is_workspace_file():
    assert _export.is_workspace("application/vnd.google-apps.document") is True
    assert _export.is_workspace("application/pdf") is False
    assert _export.is_workspace("image/png") is False


def test_read_export_mime_doc_default_markdown():
    mime, ext = _export.read_export_target("application/vnd.google-apps.document")
    assert mime == "text/markdown"
    assert ext == "md"


def test_read_export_mime_sheet_default_csv():
    mime, ext = _export.read_export_target("application/vnd.google-apps.spreadsheet")
    assert mime == "text/csv"
    assert ext == "csv"


def test_download_export_mime_doc_default_docx():
    mime, ext = _export.download_export_target("application/vnd.google-apps.document")
    assert mime == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    assert ext == "docx"


def test_explicit_format_override_txt():
    mime, ext = _export.resolve_format("application/vnd.google-apps.document", "txt")
    assert mime == "text/plain"
    assert ext == "txt"


def test_invalid_format_raises():
    with pytest.raises(_export.NotExportableError):
        _export.resolve_format("application/vnd.google-apps.document", "mp3")


def test_binary_is_not_workspace():
    assert _export.is_workspace("application/zip") is False
```

- [ ] **Step 2: 运行确认失败**

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_export.py`
Expected: FAIL with `ModuleNotFoundError: No module named '_export'`

- [ ] **Step 3: 实现 _export.py**

文件 `skills/google-drive/scripts/_export.py`:

```python
"""Google Workspace 原生文件的导出 MIME 映射。

Workspace 文件（Docs/Sheets/Slides）不能直接下载，必须 export 到目标格式。
本模块维护：源 mimeType -> 各目标格式（fmt 名 -> (export mime, 扩展名)）。
"""

WORKSPACE_PREFIX = "application/vnd.google-apps."

DOC = "application/vnd.google-apps.document"
SHEET = "application/vnd.google-apps.spreadsheet"
SLIDES = "application/vnd.google-apps.presentation"

# 每种源类型支持的导出格式：fmt -> (mimeType, ext)
_FORMATS = {
    DOC: {
        "md": ("text/markdown", "md"),
        "txt": ("text/plain", "txt"),
        "docx": (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "docx",
        ),
        "pdf": ("application/pdf", "pdf"),
    },
    SHEET: {
        "csv": ("text/csv", "csv"),
        "txt": ("text/plain", "txt"),
        "xlsx": (
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "xlsx",
        ),
        "pdf": ("application/pdf", "pdf"),
    },
    SLIDES: {
        "txt": ("text/plain", "txt"),
        "pptx": (
            "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            "pptx",
        ),
        "pdf": ("application/pdf", "pdf"),
    },
}

# read（给 agent 看文本）的默认格式
_READ_DEFAULT = {DOC: "md", SHEET: "csv", SLIDES: "txt"}
# download（存盘）的默认格式
_DOWNLOAD_DEFAULT = {DOC: "docx", SHEET: "xlsx", SLIDES: "pptx"}


class NotExportableError(Exception):
    pass


def is_workspace(mime_type):
    return mime_type.startswith(WORKSPACE_PREFIX)


def resolve_format(source_mime, fmt):
    """根据源类型和显式 fmt 名，返回 (export_mime, ext)。"""
    table = _FORMATS.get(source_mime)
    if table is None:
        raise NotExportableError(f"source type {source_mime} has no export formats")
    if fmt not in table:
        raise NotExportableError(
            f"format '{fmt}' not supported for {source_mime}; valid: {sorted(table)}"
        )
    return table[fmt]


def read_export_target(source_mime):
    fmt = _READ_DEFAULT.get(source_mime)
    if fmt is None:
        raise NotExportableError(f"no read default for {source_mime}")
    return resolve_format(source_mime, fmt)


def download_export_target(source_mime):
    fmt = _DOWNLOAD_DEFAULT.get(source_mime)
    if fmt is None:
        raise NotExportableError(f"no download default for {source_mime}")
    return resolve_format(source_mime, fmt)
```

- [ ] **Step 4: 运行确认通过**

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_export.py`
Expected: PASS，7 passed

- [ ] **Step 5: Commit**

```bash
git add skills/google-drive/scripts/_export.py skills/google-drive/scripts/tests/test_export.py
git commit -m "feat: add Workspace export MIME mapping"
```

---

## Task 6: 文件夹围栏（_fence.py）— 安全核心

围栏是本 skill 的核心安全机制：判断某 file_id 的祖先链是否包含 `root_folder_id`。
通过依赖注入一个 `get_parents(file_id) -> list[str]` 函数实现，使其完全可离线 mock 测试，
不依赖真实 Drive API。

**Files:**
- Create: `skills/google-drive/scripts/_fence.py`
- Test: `skills/google-drive/scripts/tests/test_fence.py`

- [ ] **Step 1: 写失败的测试**

文件 `skills/google-drive/scripts/tests/test_fence.py`:

```python
import pytest
import _fence


def make_tree(edges):
    """edges: dict[child_id] -> list[parent_id]；返回 get_parents 函数。"""
    def get_parents(file_id):
        return edges.get(file_id, [])
    return get_parents


def test_file_directly_in_root():
    get_parents = make_tree({"fileA": ["ROOT"]})
    assert _fence.is_within("fileA", "ROOT", get_parents) is True


def test_file_nested_under_root():
    get_parents = make_tree({
        "fileA": ["sub1"],
        "sub1": ["sub2"],
        "sub2": ["ROOT"],
    })
    assert _fence.is_within("fileA", "ROOT", get_parents) is True


def test_file_outside_root():
    get_parents = make_tree({
        "fileX": ["other"],
        "other": [],
    })
    assert _fence.is_within("fileX", "ROOT", get_parents) is False


def test_root_itself_is_within():
    get_parents = make_tree({})
    assert _fence.is_within("ROOT", "ROOT", get_parents) is True


def test_cycle_is_safe():
    # 异常的环不应导致死循环
    get_parents = make_tree({"a": ["b"], "b": ["a"]})
    assert _fence.is_within("a", "ROOT", get_parents) is False


def test_multiple_parents_one_path_to_root():
    get_parents = make_tree({
        "fileA": ["p1", "p2"],
        "p1": [],
        "p2": ["ROOT"],
    })
    assert _fence.is_within("fileA", "ROOT", get_parents) is True


def test_require_within_raises_when_outside():
    get_parents = make_tree({"fileX": []})
    with pytest.raises(_fence.OutsideRootError):
        _fence.require_within("fileX", "ROOT", get_parents)
```

- [ ] **Step 2: 运行确认失败**

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_fence.py`
Expected: FAIL with `ModuleNotFoundError: No module named '_fence'`

- [ ] **Step 3: 实现 _fence.py**

文件 `skills/google-drive/scripts/_fence.py`:

```python
"""应用层文件夹围栏。

判断 file_id 是否落在 root_folder_id 的子树内。通过向上遍历 parents 实现。
get_parents 由调用方注入（真实实现查 Drive API；测试注入内存图）。
"""


class OutsideRootError(Exception):
    pass


def is_within(file_id, root_folder_id, get_parents):
    """从 file_id 向上 BFS 遍历祖先，命中 root_folder_id 返回 True。
    带 visited 集合防止环导致死循环。"""
    if file_id == root_folder_id:
        return True
    visited = set()
    queue = [file_id]
    while queue:
        current = queue.pop(0)
        if current in visited:
            continue
        visited.add(current)
        for parent in get_parents(current):
            if parent == root_folder_id:
                return True
            if parent not in visited:
                queue.append(parent)
    return False


def require_within(file_id, root_folder_id, get_parents):
    """不在子树内则抛 OutsideRootError。"""
    if not is_within(file_id, root_folder_id, get_parents):
        raise OutsideRootError(
            f"file {file_id} is outside the allowed root folder {root_folder_id}"
        )
```

- [ ] **Step 4: 运行确认通过**

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_fence.py`
Expected: PASS，7 passed

- [ ] **Step 5: Commit**

```bash
git add skills/google-drive/scripts/_fence.py skills/google-drive/scripts/tests/test_fence.py
git commit -m "feat: add application-layer folder fence (security core)"
```

---

## Task 7: OAuth 认证与 Drive service（_auth.py）

OAuth 流程含浏览器交互，无法纯单测，因此只对“依赖缺失/凭据缺失”这类可离线判定的分支做测试，
真实授权放到冒烟测试。`_auth.py` 暴露 `get_service()` 和 `auth_status()`。

**Files:**
- Create: `skills/google-drive/scripts/_auth.py`
- Test: `skills/google-drive/scripts/tests/test_auth.py`

- [ ] **Step 1: 写失败的测试**

文件 `skills/google-drive/scripts/tests/test_auth.py`:

```python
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
```

- [ ] **Step 2: 运行确认失败**

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_auth.py`
Expected: FAIL with `ModuleNotFoundError: No module named '_auth'`

- [ ] **Step 3: 实现 _auth.py**

文件 `skills/google-drive/scripts/_auth.py`:

```python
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
```

- [ ] **Step 4: 运行确认通过**

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_auth.py`
Expected: PASS，3 passed
（注：`get_service` 的真实授权不在单测内，留待冒烟测试。）

- [ ] **Step 5: Commit**

```bash
git add skills/google-drive/scripts/_auth.py skills/google-drive/scripts/tests/test_auth.py
git commit -m "feat: add OAuth auth module with token refresh and lazy google import"
```

---

## Task 8: Drive 辅助层（_drive.py）— get_parents + 重试

`_drive.py` 封装与 service 对象的交互：提供供围栏使用的 `make_get_parents(service)`，
以及一个带指数退避的重试装饰器（只读重试，写操作不自动重试）。重试逻辑用注入的
`sleep`/`now` 可离线测试。

**Files:**
- Create: `skills/google-drive/scripts/_drive.py`
- Test: `skills/google-drive/scripts/tests/test_drive.py`

- [ ] **Step 1: 写失败的测试**

文件 `skills/google-drive/scripts/tests/test_drive.py`:

```python
import pytest
import _drive


class FakeFilesGet:
    """模拟 service.files().get(...).execute() 链。"""
    def __init__(self, parents_by_id):
        self._parents_by_id = parents_by_id

    def files(self):
        return self

    def get(self, fileId, fields):
        self._pending = fileId
        return self

    def execute(self):
        fid = self._pending
        return {"id": fid, "parents": self._parents_by_id.get(fid, [])}


def test_make_get_parents_reads_parents_field():
    service = FakeFilesGet({"fileA": ["ROOT"]})
    get_parents = _drive.make_get_parents(service)
    assert get_parents("fileA") == ["ROOT"]


def test_make_get_parents_missing_returns_empty():
    service = FakeFilesGet({})
    get_parents = _drive.make_get_parents(service)
    assert get_parents("unknown") == []


def test_retry_succeeds_after_transient_error():
    calls = {"n": 0}

    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise _drive.RetryableError("429")
        return "ok"

    result = _drive.with_retry(flaky, max_attempts=5, sleep=lambda s: None)
    assert result == "ok"
    assert calls["n"] == 3


def test_retry_gives_up_and_raises():
    def always_fail():
        raise _drive.RetryableError("503")

    with pytest.raises(_drive.RetryableError):
        _drive.with_retry(always_fail, max_attempts=3, sleep=lambda s: None)


def test_retry_does_not_swallow_other_errors():
    def boom():
        raise ValueError("not retryable")

    with pytest.raises(ValueError):
        _drive.with_retry(boom, max_attempts=3, sleep=lambda s: None)
```

- [ ] **Step 2: 运行确认失败**

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_drive.py`
Expected: FAIL with `ModuleNotFoundError: No module named '_drive'`

- [ ] **Step 3: 实现 _drive.py**

文件 `skills/google-drive/scripts/_drive.py`:

```python
"""Drive service 辅助：parents 查询 + 指数退避重试。"""
import time


class RetryableError(Exception):
    """可重试的瞬时错误（429 / 5xx）。"""
    pass


def make_get_parents(service):
    """返回 get_parents(file_id) -> list[str]，供围栏向上遍历使用。"""
    def get_parents(file_id):
        meta = service.files().get(fileId=file_id, fields="id, parents").execute()
        return meta.get("parents", []) or []
    return get_parents


def with_retry(fn, max_attempts=5, sleep=time.sleep):
    """对只读操作做指数退避重试。仅捕获 RetryableError，其他异常直接抛出。"""
    attempt = 0
    while True:
        try:
            return fn()
        except RetryableError:
            attempt += 1
            if attempt >= max_attempts:
                raise
            sleep(min(2 ** attempt, 30))


def classify_http_error(status_code):
    """把 HTTP 状态码映射为是否可重试。"""
    return status_code == 429 or 500 <= status_code < 600
```

- [ ] **Step 4: 运行确认通过**

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_drive.py`
Expected: PASS，5 passed

- [ ] **Step 5: Commit**

```bash
git add skills/google-drive/scripts/_drive.py skills/google-drive/scripts/tests/test_drive.py
git commit -m "feat: add Drive helper layer with get_parents and retry"
```

---

## Task 9: 命令业务逻辑（_commands.py）

每个命令接收注入的 `service`（便于用 fake 测试），返回 `_output.ok(...)` 的 data 部分或抛出
带错误码的异常。围栏强制：所有按 id 的操作先 `require_within`；list/search 在查询里加
`'<root>' in parents` 或递归限制。写操作在未设 root 时拒绝。

**Files:**
- Create: `skills/google-drive/scripts/_commands.py`
- Test: `skills/google-drive/scripts/tests/test_commands.py`

- [ ] **Step 1: 写失败的测试（用 fake service）**

文件 `skills/google-drive/scripts/tests/test_commands.py`:

```python
import pytest
import _commands
import _fence


class FakeService:
    """最小可用的 Drive service 替身，记录调用并返回预置数据。"""
    def __init__(self, files=None, parents=None):
        self._files = files or {}          # id -> metadata dict
        self._parents = parents or {}      # id -> [parent_ids]
        self.deleted = []
        self.created = []
        self.renamed = {}

    # ---- files() 链 ----
    def files(self):
        return _FakeFilesResource(self)


class _FakeFilesResource:
    def __init__(self, svc):
        self.svc = svc
        self._op = None
        self._args = {}

    def get(self, fileId, fields=None):
        self._op = ("get", fileId, fields)
        return self

    def list(self, q=None, fields=None, pageSize=None, pageToken=None):
        self._op = ("list", q)
        return self

    def update(self, fileId, body=None, addParents=None, removeParents=None, fields=None):
        self._op = ("update", fileId, body, addParents, removeParents)
        return self

    def delete(self, fileId):
        self._op = ("delete", fileId)
        return self

    def execute(self):
        kind = self._op[0]
        svc = self.svc
        if kind == "get":
            fid = self._op[1]
            meta = dict(svc._files.get(fid, {}))
            meta["id"] = fid  # 真实 Drive API 始终返回 id（在 FILE_FIELDS 中），fake 也应如此
            meta["parents"] = svc._parents.get(fid, [])
            return meta
        if kind == "list":
            items = [dict(id=i, name=m.get("name", i), mimeType=m.get("mimeType", ""))
                     for i, m in svc._files.items()]
            return {"files": items}
        if kind == "update":
            _, fid, body, addP, removeP = self._op
            if body and "name" in body:
                svc.renamed[fid] = body["name"]
            return {"id": fid}
        if kind == "delete":
            svc.deleted.append(self._op[1])
            return {}
        raise AssertionError("unknown op")


def parents_tree():
    # fileA 在 ROOT 下；fileX 在 OTHER 下
    return {"fileA": ["ROOT"], "fileX": ["OTHER"]}


def test_info_within_root_ok():
    svc = FakeService(
        files={"fileA": {"name": "A.txt", "mimeType": "text/plain"}},
        parents=parents_tree(),
    )
    data = _commands.cmd_info(svc, "fileA", root="ROOT")
    assert data["id"] == "fileA"
    assert data["name"] == "A.txt"


def test_info_outside_root_rejected():
    svc = FakeService(
        files={"fileX": {"name": "X.txt", "mimeType": "text/plain"}},
        parents=parents_tree(),
    )
    with pytest.raises(_fence.OutsideRootError):
        _commands.cmd_info(svc, "fileX", root="ROOT")


def test_rename_within_root():
    svc = FakeService(
        files={"fileA": {"name": "A.txt"}},
        parents=parents_tree(),
    )
    _commands.cmd_rename(svc, "fileA", "B.txt", root="ROOT")
    assert svc.renamed["fileA"] == "B.txt"


def test_delete_trash_by_default():
    svc = FakeService(
        files={"fileA": {"name": "A.txt"}},
        parents=parents_tree(),
    )
    data = _commands.cmd_delete(svc, "fileA", permanent=False, yes=False, root="ROOT")
    assert data["trashed"] is True
    assert svc.renamed.get("fileA") is None  # 没改名
    # 默认是 trash（update trashed=true），不应进 hard delete 列表
    assert "fileA" not in svc.deleted


def test_permanent_delete_requires_yes():
    svc = FakeService(
        files={"fileA": {"name": "A.txt"}},
        parents=parents_tree(),
    )
    with pytest.raises(_commands.ConfirmationRequiredError):
        _commands.cmd_delete(svc, "fileA", permanent=True, yes=False, root="ROOT")


def test_permanent_delete_with_yes():
    svc = FakeService(
        files={"fileA": {"name": "A.txt"}},
        parents=parents_tree(),
    )
    _commands.cmd_delete(svc, "fileA", permanent=True, yes=True, root="ROOT")
    assert "fileA" in svc.deleted


def test_write_without_root_rejected():
    svc = FakeService(files={"fileA": {"name": "A.txt"}}, parents=parents_tree())
    with pytest.raises(_commands.NoRootFolderError):
        _commands.cmd_rename(svc, "fileA", "B.txt", root=None)
```

- [ ] **Step 2: 运行确认失败**

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_commands.py`
Expected: FAIL with `ModuleNotFoundError: No module named '_commands'`

- [ ] **Step 3: 实现 _commands.py**

文件 `skills/google-drive/scripts/_commands.py`:

```python
"""各子命令业务逻辑。

设计：命令接收注入的 service（真实或 fake），围栏强制按 id 操作落在 root 子树内，
写操作在未设 root 时拒绝。返回值是 _output.ok 的 data 部分；错误以带类型的异常抛出，
由 gdrive.py 顶层转成统一 JSON 错误。
"""
import os

import _drive
import _export
import _fence

FILE_FIELDS = "id, name, mimeType, parents, modifiedTime, size"


class NoRootFolderError(Exception):
    pass


class ConfirmationRequiredError(Exception):
    pass


class NotReadableError(Exception):
    pass


def _require_root(root):
    if not root:
        raise NoRootFolderError(
            "no root folder configured; run: gdrive.py set-root <folder_id>"
        )


def _guard(service, file_id, root):
    """写/按 id 操作前的统一围栏校验。"""
    _require_root(root)
    get_parents = _drive.make_get_parents(service)
    _fence.require_within(file_id, root, get_parents)


# ---------- 读取类 ----------

def cmd_info(service, file_id, root):
    _require_root(root)
    get_parents = _drive.make_get_parents(service)
    _fence.require_within(file_id, root, get_parents)
    meta = service.files().get(fileId=file_id, fields=FILE_FIELDS).execute()
    return meta


def cmd_list(service, folder_id, root, page_size=100):
    _require_root(root)
    target = folder_id or root
    # 校验 target 在 root 子树内（folder_id 显式给定时）
    if folder_id:
        get_parents = _drive.make_get_parents(service)
        _fence.require_within(folder_id, root, get_parents)
    q = f"'{target}' in parents and trashed = false"
    resp = service.files().list(
        q=q, fields="files(" + FILE_FIELDS + ")", pageSize=page_size
    ).execute()
    return resp.get("files", [])


def cmd_search(service, query, root, type_filter=None, limit=50):
    _require_root(root)
    clauses = [f"name contains '{query}'", "trashed = false"]
    if type_filter:
        mime = _TYPE_TO_MIME.get(type_filter)
        if mime:
            clauses.append(f"mimeType = '{mime}'")
    q = " and ".join(clauses)
    resp = service.files().list(
        q=q, fields="files(" + FILE_FIELDS + ")", pageSize=limit
    ).execute()
    files = resp.get("files", [])
    # 应用层围栏过滤：只保留在 root 子树内的结果
    get_parents = _drive.make_get_parents(service)
    return [f for f in files if _fence.is_within(f["id"], root, get_parents)]


_TYPE_TO_MIME = {
    "doc": "application/vnd.google-apps.document",
    "sheet": "application/vnd.google-apps.spreadsheet",
    "slides": "application/vnd.google-apps.presentation",
    "folder": "application/vnd.google-apps.folder",
    "pdf": "application/pdf",
}


def cmd_read(service, file_id, root, fmt=None):
    """返回 {'mimeType':..., 'text':...}；二进制文件拒绝。"""
    _guard(service, file_id, root)
    meta = service.files().get(fileId=file_id, fields="id, name, mimeType").execute()
    source_mime = meta["mimeType"]
    if _export.is_workspace(source_mime):
        if fmt:
            export_mime, _ = _export.resolve_format(source_mime, fmt)
        else:
            export_mime, _ = _export.read_export_target(source_mime)
        data = service.files().export(fileId=file_id, mimeType=export_mime).execute()
        text = data.decode("utf-8") if isinstance(data, bytes) else data
        return {"id": file_id, "name": meta["name"], "mimeType": export_mime, "text": text}
    # 普通文本类可直接读
    if source_mime.startswith("text/") or source_mime in ("application/json",):
        data = service.files().get_media(fileId=file_id).execute()
        text = data.decode("utf-8") if isinstance(data, bytes) else data
        return {"id": file_id, "name": meta["name"], "mimeType": source_mime, "text": text}
    raise NotReadableError(
        f"{source_mime} is binary; use download instead of read"
    )


# ---------- 写入类 ----------

def cmd_rename(service, file_id, new_name, root):
    _guard(service, file_id, root)
    service.files().update(fileId=file_id, body={"name": new_name}, fields="id, name").execute()
    return {"id": file_id, "name": new_name}


def cmd_move(service, file_id, new_parent, root):
    _guard(service, file_id, root)
    # 目标父也必须在子树内，防止移出围栏
    get_parents = _drive.make_get_parents(service)
    _fence.require_within(new_parent, root, get_parents)
    old = service.files().get(fileId=file_id, fields="parents").execute()
    prev_parents = ",".join(old.get("parents", []))
    service.files().update(
        fileId=file_id, addParents=new_parent,
        removeParents=prev_parents, fields="id, parents"
    ).execute()
    return {"id": file_id, "moved_to": new_parent}


def cmd_delete(service, file_id, permanent, yes, root):
    _guard(service, file_id, root)
    if permanent:
        if not yes:
            raise ConfirmationRequiredError(
                f"permanent delete of {file_id} requires --yes"
            )
        service.files().delete(fileId=file_id).execute()
        return {"id": file_id, "trashed": False, "permanent": True}
    # 默认进回收站
    service.files().update(fileId=file_id, body={"trashed": True}, fields="id").execute()
    return {"id": file_id, "trashed": True, "permanent": False}
```

- [ ] **Step 4: 运行确认通过**

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_commands.py`
Expected: PASS，7 passed

- [ ] **Step 5: Commit**

```bash
git add skills/google-drive/scripts/_commands.py skills/google-drive/scripts/tests/test_commands.py
git commit -m "feat: add command logic for read/list/search/rename/move/delete with fence"
```

- [ ] **Step 6: 补充安全回归测试（围栏关键分支）**

代码审查指出三条最高风险的围栏分支无回归保护：`cmd_move` 的目标父围栏、
`cmd_search` 的结果后过滤、`cmd_list` 的显式 folder_id 围栏。追加 4 个测试覆盖它们
（复用现有 FakeService，无需改动 `_commands.py`）。追加到 `tests/test_commands.py` 末尾:

```python
def test_move_to_outside_parent_rejected():
    # 把围栏内文件移到围栏外的父 → 必须拒绝（防止移出围栏）
    svc = FakeService(files={"fileA": {"name": "A.txt"}}, parents=parents_tree())
    with pytest.raises(_fence.OutsideRootError):
        _commands.cmd_move(svc, "fileA", "OTHER", root="ROOT")


def test_move_within_fence_ok():
    svc = FakeService(
        files={"fileA": {"name": "A.txt"}},
        parents={"fileA": ["ROOT"], "SUB": ["ROOT"]},
    )
    data = _commands.cmd_move(svc, "fileA", "SUB", root="ROOT")
    assert data["moved_to"] == "SUB"


def test_search_filters_out_of_fence_results():
    # 搜索结果含围栏外文件时，应用层后过滤必须剔除它
    svc = FakeService(
        files={"fileA": {"name": "report"}, "fileX": {"name": "report"}},
        parents=parents_tree(),
    )
    results = _commands.cmd_search(svc, "report", root="ROOT")
    assert [f["id"] for f in results] == ["fileA"]


def test_list_explicit_outside_folder_rejected():
    svc = FakeService(files={"fileA": {"name": "A.txt"}}, parents=parents_tree())
    with pytest.raises(_fence.OutsideRootError):
        _commands.cmd_list(svc, "OTHER", root="ROOT")
```

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_commands.py`
Expected: PASS，11 passed

```bash
git add skills/google-drive/scripts/tests/test_commands.py
git commit -m "test: add security regression tests for command fence enforcement"
```

---

## Task 10: upload / update / mkdir / share 命令

承接 Task 9 的 `_commands.py`，补充其余写命令。这些涉及本地文件 I/O 与 MediaFileUpload，
测试用 fake service 验证围栏与参数组装（不碰真实磁盘上传链路）。

**Files:**
- Modify: `skills/google-drive/scripts/_commands.py`（追加函数）
- Modify: `skills/google-drive/scripts/tests/test_commands.py`（追加测试）

- [ ] **Step 1: 追加失败的测试**

在 `tests/test_commands.py` 末尾追加：

```python
def test_mkdir_within_root():
    svc = FakeService(parents=parents_tree())

    class _MkdirFiles(_FakeFilesResource):
        def create(self, body=None, fields=None):
            self.svc.created.append(body)
            self._op = ("create", body)
            return self

        def execute(self):
            if self._op[0] == "create":
                return {"id": "newfolder", "name": self._op[1]["name"]}
            return super().execute()

    svc.files = lambda: _MkdirFiles(svc)
    data = _commands.cmd_mkdir(svc, "subdir", parent="ROOT", root="ROOT")
    assert data["name"] == "subdir"
    assert svc.created[0]["mimeType"] == "application/vnd.google-apps.folder"


def test_mkdir_without_root_rejected():
    svc = FakeService(parents=parents_tree())
    with pytest.raises(_commands.NoRootFolderError):
        _commands.cmd_mkdir(svc, "subdir", parent=None, root=None)


def test_share_within_root():
    svc = FakeService(files={"fileA": {"name": "A"}}, parents=parents_tree())

    class _ShareFiles(_FakeFilesResource):
        pass

    class _PermResource:
        def __init__(self, svc):
            self.svc = svc

        def create(self, fileId=None, body=None, fields=None, sendNotificationEmail=None):
            self.svc.created.append({"file": fileId, "perm": body})
            self._ret = {"id": "perm1"}
            return self

        def execute(self):
            return self._ret

    svc.permissions = lambda: _PermResource(svc)
    data = _commands.cmd_share(svc, "fileA", email="a@b.com", role="reader", root="ROOT")
    assert data["shared_with"] == "a@b.com"
    assert svc.created[0]["perm"]["role"] == "reader"
```

- [ ] **Step 2: 运行确认失败**

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_commands.py -k "mkdir or share"`
Expected: FAIL with `AttributeError: module '_commands' has no attribute 'cmd_mkdir'`

- [ ] **Step 3: 追加实现到 _commands.py**

在 `_commands.py` 末尾追加：

```python
def cmd_mkdir(service, name, parent, root):
    _require_root(root)
    target_parent = parent or root
    if parent:
        get_parents = _drive.make_get_parents(service)
        _fence.require_within(parent, root, get_parents)
    body = {
        "name": name,
        "mimeType": "application/vnd.google-apps.folder",
        "parents": [target_parent],
    }
    created = service.files().create(body=body, fields="id, name, parents").execute()
    return {"id": created["id"], "name": created.get("name", name)}


def cmd_upload(service, local_path, name, parent, root):
    """上传本地文件为新文件。需要 google MediaFileUpload。"""
    _require_root(root)
    target_parent = parent or root
    if parent:
        get_parents = _drive.make_get_parents(service)
        _fence.require_within(parent, root, get_parents)
    if not os.path.exists(local_path):
        raise FileNotFoundError(local_path)
    from googleapiclient.http import MediaFileUpload
    file_name = name or os.path.basename(local_path)
    body = {"name": file_name, "parents": [target_parent]}
    media = MediaFileUpload(local_path, resumable=True)
    created = service.files().create(
        body=body, media_body=media, fields="id, name, parents"
    ).execute()
    return {"id": created["id"], "name": created.get("name", file_name)}


def cmd_update(service, file_id, local_path, root):
    """用本地文件覆盖已有文件内容。"""
    _guard(service, file_id, root)
    if not os.path.exists(local_path):
        raise FileNotFoundError(local_path)
    from googleapiclient.http import MediaFileUpload
    media = MediaFileUpload(local_path, resumable=True)
    updated = service.files().update(
        fileId=file_id, media_body=media, fields="id, name"
    ).execute()
    return {"id": file_id, "name": updated.get("name")}


def cmd_share(service, file_id, email, role, root):
    _guard(service, file_id, root)
    body = {"type": "user", "role": role, "emailAddress": email}
    service.permissions().create(
        fileId=file_id, body=body, fields="id", sendNotificationEmail=False
    ).execute()
    return {"id": file_id, "shared_with": email, "role": role}


def cmd_download(service, file_id, local_path, root, fmt=None):
    """下载到本地路径；Workspace 文件按导出格式。"""
    _guard(service, file_id, root)
    meta = service.files().get(fileId=file_id, fields="id, name, mimeType").execute()
    source_mime = meta["mimeType"]
    if _export.is_workspace(source_mime):
        if fmt:
            export_mime, ext = _export.resolve_format(source_mime, fmt)
        else:
            export_mime, ext = _export.download_export_target(source_mime)
        data = service.files().export(fileId=file_id, mimeType=export_mime).execute()
    else:
        data = service.files().get_media(fileId=file_id).execute()
    if isinstance(data, str):
        data = data.encode("utf-8")
    with open(local_path, "wb") as f:
        f.write(data)
    return {"id": file_id, "saved_to": local_path}


def dry_run_check(service, cmd, args):
    """dry-run 预览前的安全校验：复用各写命令的围栏前置检查，
    不执行真正的写。校验失败会抛出 NoRootFolderError / OutsideRootError 等，
    由顶层映射为统一错误 —— 确保 dry-run 不绕过安全边界。"""
    root = _config_root()
    if cmd in ("upload", "mkdir"):
        _require_root(root)
        parent = getattr(args, "parent", None)
        if parent:
            get_parents = _drive.make_get_parents(service)
            _fence.require_within(parent, root, get_parents)
        return
    # 其余写命令都带 file_id，统一走 _guard
    _guard(service, args.file_id, root)


def _config_root():
    import _config
    return _config.get_root_folder_id()
```

> 说明：`dry_run_check` 把 `_config` 延迟导入，避免 `_commands` 顶层与 `_config` 的循环依赖风险；
> 它只调用既有的 `_require_root` / `_guard` / 围栏校验，不新增安全逻辑（DRY）。

- [ ] **Step 4: 运行确认通过**

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_commands.py`
Expected: PASS，所有测试通过（含新增 mkdir/share）

- [ ] **Step 5: Commit**

```bash
git add skills/google-drive/scripts/_commands.py skills/google-drive/scripts/tests/test_commands.py
git commit -m "feat: add upload/update/mkdir/share/download commands"
```

- [ ] **Step 6: 修复 dry-run move 目标父校验缺口（code review 发现）**

代码质量审查发现：`dry_run_check` 把 `move` 走通用 else 分支，只 `_guard` 了源 `file_id`，
却没有像真正的 `cmd_move` 那样校验**目标父** `args.parent`。后果：
`--dry-run move <围栏内文件> --to <围栏外文件夹>` 会错误地预览"将执行"，
而真正的 `move` 会正确拒绝。这违反了 `dry_run_check` 自己"dry-run 不绕过围栏"的承诺
（`move` 是唯一能把文件移出围栏的命令，必须对称校验）。

先追加回归测试到 `tests/test_commands.py` 末尾：

```python
def test_dry_run_move_to_outside_parent_rejected(monkeypatch):
    # dry-run 的 move 也必须校验目标父（与 cmd_move 对称），否则会漏报移出围栏
    svc = FakeService(files={"fileA": {"name": "A.txt"}}, parents=parents_tree())
    monkeypatch.setattr(_commands, "_config_root", lambda: "ROOT")

    class _Args:
        file_id = "fileA"
        parent = "OTHER"  # 围栏外

    with pytest.raises(_fence.OutsideRootError):
        _commands.dry_run_check(svc, "move", _Args())


def test_dry_run_move_within_fence_ok(monkeypatch):
    svc = FakeService(
        files={"fileA": {"name": "A.txt"}},
        parents={"fileA": ["ROOT"], "SUB": ["ROOT"]},
    )
    monkeypatch.setattr(_commands, "_config_root", lambda: "ROOT")

    class _Args:
        file_id = "fileA"
        parent = "SUB"  # 围栏内

    # 不应抛异常
    _commands.dry_run_check(svc, "move", _Args())
```

运行确认第一个测试失败：
Run: `cd skills/google-drive/scripts && python -m pytest tests/test_commands.py -k dry_run_move`
Expected: `test_dry_run_move_to_outside_parent_rejected` FAIL（当前 dry_run_check 不校验目标父，
不抛 OutsideRootError）；`test_dry_run_move_within_fence_ok` PASS。

然后在 `_commands.py` 的 `dry_run_check` 末尾补上 move 目标父校验，使其与 `cmd_move` 对称。
把原来的:

```python
    # 其余写命令都带 file_id，统一走 _guard
    _guard(service, args.file_id, root)
```

改为:

```python
    # 其余写命令都带 file_id，统一走 _guard
    _guard(service, args.file_id, root)
    # move 还要校验目标父（与 cmd_move 对称），否则 dry-run 会漏报移出围栏
    if cmd == "move":
        get_parents = _drive.make_get_parents(service)
        _fence.require_within(args.parent, root, get_parents)
```

运行确认全部通过：
Run: `cd skills/google-drive/scripts && python -m pytest tests/test_commands.py`
Expected: PASS，16 passed

Commit:

```bash
git add skills/google-drive/scripts/_commands.py skills/google-drive/scripts/tests/test_commands.py
git commit -m "fix: dry-run move must fence destination parent like cmd_move"
```

---

## Task 11: CLI 入口（gdrive.py）

`gdrive.py` 只做：argparse 子命令解析 → 取 root → 构建 service →（对 auth/set-root 等元命令特殊处理）
→ 调对应 `cmd_*` → 用 `_output` 打印。顶层捕获所有已知异常，映射为统一 JSON 错误码。
退出码：成功 0，失败 1。

**Files:**
- Create: `skills/google-drive/scripts/gdrive.py`
- Test: `skills/google-drive/scripts/tests/test_cli.py`

- [ ] **Step 1: 写失败的测试（子进程级，验证 JSON 输出与错误码）**

文件 `skills/google-drive/scripts/tests/test_cli.py`:

```python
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
```

> 注：dry-run “通过围栏后返回预览”的正向路径需要真实/伪造的 service，放在冒烟测试覆盖；
> 此处只验证 dry-run 不会绕过 root 校验这一关键安全属性（可离线判定）。

- [ ] **Step 2: 运行确认失败**

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_cli.py`
Expected: FAIL（gdrive.py 不存在 / 无法解析）

- [ ] **Step 3: 实现 gdrive.py**

文件 `skills/google-drive/scripts/gdrive.py`:

```python
#!/usr/bin/env python3
"""Google Drive 连接器 CLI。

用法： python gdrive.py <subcommand> [args]
所有命令输出统一 JSON 到 stdout；失败时附带错误码与 hint，退出码非 0。
"""
import argparse
import sys

import _auth
import _commands
import _config
import _export
import _fence
import _output


def _build_parser():
    p = argparse.ArgumentParser(prog="gdrive.py", description="Google Drive connector CLI")
    p.add_argument(
        "--dry-run", action="store_true",
        help="写操作只预览将要做什么，不真正执行（读操作不受影响）",
    )
    sub = p.add_subparsers(dest="command", required=True)

    pa = sub.add_parser("auth", help="授权或检查状态")
    pa.add_argument("--status", action="store_true", help="只查状态，不触发授权")

    ps = sub.add_parser("set-root", help="设置围栏文件夹")
    ps.add_argument("folder_id")

    pl = sub.add_parser("list", help="列出文件夹内容")
    pl.add_argument("folder_id", nargs="?", default=None)
    pl.add_argument("--page", type=int, default=100)

    pse = sub.add_parser("search", help="按名称搜索")
    pse.add_argument("query")
    pse.add_argument("--type", dest="type_filter", default=None)
    pse.add_argument("--limit", type=int, default=50)

    pi = sub.add_parser("info", help="查看文件元数据")
    pi.add_argument("file_id")

    pr = sub.add_parser("read", help="读取文本内容到 stdout")
    pr.add_argument("file_id")
    pr.add_argument("--as", dest="fmt", default=None)

    pd = sub.add_parser("download", help="下载到本地路径")
    pd.add_argument("file_id")
    pd.add_argument("local_path")
    pd.add_argument("--as", dest="fmt", default=None)

    pu = sub.add_parser("upload", help="上传本地文件为新文件")
    pu.add_argument("local_path")
    pu.add_argument("--to", dest="parent", default=None)
    pu.add_argument("--name", default=None)

    pup = sub.add_parser("update", help="用本地文件覆盖已有文件内容")
    pup.add_argument("file_id")
    pup.add_argument("local_path")

    pm = sub.add_parser("mkdir", help="新建文件夹")
    pm.add_argument("name")
    pm.add_argument("--to", dest="parent", default=None)

    prn = sub.add_parser("rename", help="重命名")
    prn.add_argument("file_id")
    prn.add_argument("new_name")

    pmv = sub.add_parser("move", help="移动到另一文件夹")
    pmv.add_argument("file_id")
    pmv.add_argument("--to", dest="parent", required=True)

    psh = sub.add_parser("share", help="分享给某邮箱")
    psh.add_argument("file_id")
    psh.add_argument("--email", required=True)
    psh.add_argument("--role", default="reader", choices=["reader", "writer", "commenter"])

    pdel = sub.add_parser("delete", help="删除（默认回收站）")
    pdel.add_argument("file_id")
    pdel.add_argument("--permanent", action="store_true")
    pdel.add_argument("--yes", action="store_true")

    return p


# 异常 -> 错误码 映射
_ERROR_MAP = [
    (_auth.NoCredentialsError, "no_credentials", "see references/setup-oauth.md"),
    (_auth.MissingDependencyError, "missing_dependency", "pip install -r requirements.txt"),
    (_commands.NoRootFolderError, "no_root_folder", "run: gdrive.py set-root <folder_id>"),
    (_commands.ConfirmationRequiredError, "confirmation_required", "re-run with --yes"),
    (_commands.NotReadableError, "not_readable", "use download instead of read"),
    (_fence.OutsideRootError, "outside_root", "该文件不在允许的文件夹内"),
    (_export.NotExportableError, "not_exportable", "尝试其他 --as 格式"),
    (FileNotFoundError, "file_not_found", "确认本地路径存在"),
]


def _safe_args(args):
    """把 argparse Namespace 转成可 JSON 序列化的 dict（用于 dry-run 预览）。"""
    out = {}
    for k, v in vars(args).items():
        if k in ("command", "dry_run"):
            continue
        out[k] = v
    return out


def _dispatch(args):
    """执行命令，返回 _output payload（dict）。"""
    cmd = args.command

    # 元命令：不需要 service
    if cmd == "set-root":
        _config.set_root_folder_id(args.folder_id)
        return _output.ok("set-root", {"root_folder_id": args.folder_id})
    if cmd == "auth" and args.status:
        return _output.ok("auth", _auth.auth_status())

    root = _config.get_root_folder_id()

    if cmd == "auth":
        _auth.get_service()  # 触发授权
        return _output.ok("auth", _auth.auth_status())

    service = _auth.get_service()

    # 写命令集合：dry-run 时先过围栏校验，再返回预览而不执行
    WRITE_COMMANDS = {"upload", "update", "mkdir", "rename", "move", "share", "delete"}
    if getattr(args, "dry_run", False) and cmd in WRITE_COMMANDS:
        # 复用各命令的围栏前置校验：对有 file_id 的命令做 require_within，
        # 对 mkdir/upload 做 _require_root + 父校验。校验失败会抛出对应异常，
        # 被 main() 映射为统一错误（即 dry-run 不会绕过安全检查）。
        _commands.dry_run_check(service, cmd, args)
        return _output.ok(cmd, {"dry_run": True, "would_execute": cmd, "args": _safe_args(args)})

    if cmd == "list":
        return _output.ok("list", _commands.cmd_list(service, args.folder_id, root, args.page))
    if cmd == "search":
        return _output.ok("search", _commands.cmd_search(service, args.query, root, args.type_filter, args.limit))
    if cmd == "info":
        return _output.ok("info", _commands.cmd_info(service, args.file_id, root))
    if cmd == "read":
        return _output.ok("read", _commands.cmd_read(service, args.file_id, root, args.fmt))
    if cmd == "download":
        return _output.ok("download", _commands.cmd_download(service, args.file_id, args.local_path, root, args.fmt))
    if cmd == "upload":
        return _output.ok("upload", _commands.cmd_upload(service, args.local_path, args.name, args.parent, root))
    if cmd == "update":
        return _output.ok("update", _commands.cmd_update(service, args.file_id, args.local_path, root))
    if cmd == "mkdir":
        return _output.ok("mkdir", _commands.cmd_mkdir(service, args.name, args.parent, root))
    if cmd == "rename":
        return _output.ok("rename", _commands.cmd_rename(service, args.file_id, args.new_name, root))
    if cmd == "move":
        return _output.ok("move", _commands.cmd_move(service, args.file_id, args.parent, root))
    if cmd == "share":
        return _output.ok("share", _commands.cmd_share(service, args.file_id, args.email, args.role, root))
    if cmd == "delete":
        return _output.ok("delete", _commands.cmd_delete(service, args.file_id, args.permanent, args.yes, root))

    return _output.err("unknown_command", f"no handler for {cmd}", "see --help")


def main(argv=None):
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        payload = _dispatch(args)
    except tuple(t for t, _, _ in _ERROR_MAP) as e:
        for typ, code, hint in _ERROR_MAP:
            if isinstance(e, typ):
                payload = _output.err(code, str(e), hint)
                break
    except Exception as e:  # 兜底
        payload = _output.err("api_error", str(e), "")
    _output.print_result(payload)
    return 0 if payload.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: 运行确认通过**

Run: `cd skills/google-drive/scripts && python -m pytest tests/test_cli.py`
Expected: PASS，5 passed

- [ ] **Step 5: 跑全部单测确认无回归**

Run: `cd skills/google-drive/scripts && python -m pytest`
Expected: PASS，所有测试通过

- [ ] **Step 6: Commit**

```bash
git add skills/google-drive/scripts/gdrive.py skills/google-drive/scripts/tests/test_cli.py
git commit -m "feat: add gdrive.py CLI entrypoint with unified error mapping"
```

---

## Task 12: SKILL.md 与 references 文档

让 agent 知道何时、如何使用本 skill；让用户能完成一次性配置。

**Files:**
- Create: `skills/google-drive/SKILL.md`
- Create: `skills/google-drive/references/setup-oauth.md`
- Create: `skills/google-drive/references/query-syntax.md`
- Create: `skills/google-drive/references/smoke-test.md`

- [ ] **Step 1: 写 SKILL.md**

文件 `skills/google-drive/SKILL.md`:

````markdown
---
name: google-drive
description: "Use when the user wants to list, search, read, download, or modify (upload/update/rename/move/share/delete) files in their Google Drive. Keywords: Google Drive, gdrive, 云端硬盘, list files, search drive, download from drive, upload to drive, 我的 Drive."
---

# Google Drive Connector

通过自包含的 Python CLI（`scripts/gdrive.py`）操作用户的 Google Drive。基于官方 Drive API，
OAuth 个人账号认证，所有操作被限制在一个“围栏文件夹”（root folder）子树内。

## 前置条件（一次性，用户完成）

1. 安装依赖：`pip install -r scripts/requirements.txt`
2. 拿到 OAuth 凭据并放到 `~/.connector-skills/google-drive/credentials.json` —— 见 `references/setup-oauth.md`
3. 设置围栏文件夹：`python scripts/gdrive.py set-root <folder_id>`
4. 首次授权：`python scripts/gdrive.py auth`（浏览器弹一次，点“允许”）

## 调用方式

所有命令输出 JSON 到 stdout，`ok` 字段判断成败，失败时 `error`+`hint` 说明原因。

```bash
python scripts/gdrive.py auth --status          # 查授权与围栏状态
python scripts/gdrive.py list [folder_id]       # 列出（默认围栏根）
python scripts/gdrive.py search "季度报告" --type doc
python scripts/gdrive.py info <file_id>
python scripts/gdrive.py read <file_id> --as md     # 读文本（Workspace 智能导出）
python scripts/gdrive.py download <file_id> ./out.docx
python scripts/gdrive.py upload ./local.pdf --to <folder_id>
python scripts/gdrive.py update <file_id> ./local.docx
python scripts/gdrive.py mkdir "新文件夹" --to <folder_id>
python scripts/gdrive.py rename <file_id> "新名字"
python scripts/gdrive.py move <file_id> --to <folder_id>
python scripts/gdrive.py share <file_id> --email a@b.com --role reader
python scripts/gdrive.py delete <file_id>               # 默认回收站
python scripts/gdrive.py delete <file_id> --permanent --yes   # 永久删除

# 任何写命令前加 --dry-run 预览将要做什么（先过围栏校验，但不真正执行）
# 注意：--dry-run 是全局开关，必须放在子命令【之前】
python scripts/gdrive.py --dry-run delete <file_id>
```

> **CLI 调用约定（避免踩坑）：**
> - `--dry-run` 必须在子命令前（`gdrive.py --dry-run rename A B`）。放在子命令后会被 argparse
>   拒绝并以退出码 2 报错——这是 fail-closed（绝不会静默执行写操作），但 agent 不要因此改成
>   去掉 `--dry-run` 重试。
> - `--dry-run` 只对 Drive 写命令生效；对 `auth` / `set-root` 无效（`set-root` 仍会真正写配置）。
> - 退出码：成功 0；已知错误（带 JSON `error`）1；argparse 用法错误（如缺少 `move --to`、
>   `share --email`）2 且输出非 JSON 的用法文本到 stderr。agent 应把退出码 2 与 1 区别对待。

## Agent 行为约定（重要）

1. **未授权时不要反复重试。** 若 `auth --status` 返回 `authed: false`，停下来告诉用户需要先完成
   一次性 OAuth 配置，指向 `references/setup-oauth.md`。浏览器授权需要人来点。
2. **未设围栏时写操作会被拒绝**（`no_root_folder`）。提示用户运行 `set-root`。
   （细节：未设围栏时，**写**命令即使没有凭据也会先报 `no_root_folder`；而**读**命令会先构建
   service，若同时缺凭据则先报 `no_credentials`——两者都是 fail-closed，读命令一样受围栏约束。）
3. **永久删除前必须确认。** 收到删除请求时，先向用户复述文件名并等明确同意，再加 `--permanent --yes`。
   默认 `delete`（回收站）是安全的、可恢复的。
4. **read vs download：** 要“看内容”用 `read`（文本进 stdout）；要“存文件”用 `download`。
   二进制文件 `read` 会返回 `not_readable`，改用 `download`。
5. **围栏是应用层软边界。** CLI 强制所有操作落在围栏文件夹内；只要只用本 CLI，就碰不到文件夹外内容。
   （诚实说明：OAuth token 技术上仍持有全盘权限，边界由本 CLI 代码强制，非 Google 硬边界。
   另外，围栏只保护 Drive 内的对象——`download` 写本地路径、`upload`/`update` 读本地文件
   都在围栏之外，按调用者的文件系统权限执行，`local_path` 应视为可信的显式输入。）

## 错误码速查

`no_credentials` / `missing_dependency` / `no_root_folder` / `outside_root` /
`file_not_found` / `not_readable` / `not_exportable` / `confirmation_required` / `api_error`
````

- [ ] **Step 2: 写 setup-oauth.md**

文件 `skills/google-drive/references/setup-oauth.md`:

````markdown
# 一次性 OAuth 配置

## 1. 创建 OAuth 凭据（credentials.json）

1. 打开 https://console.cloud.google.com
2. 新建项目（或选已有项目）
3. 「API 和服务」→「启用 API 和服务」→ 搜索并启用 **Google Drive API**
4. 「API 和服务」→「凭据」→「创建凭据」→「OAuth 客户端 ID」
   - 应用类型选 **桌面应用 (Desktop app)**
   - 创建后点「下载 JSON」
5. 把下载的文件保存为：
   `~/.connector-skills/google-drive/credentials.json`

> **credentials.json 是什么：** 它标识“调用 Drive API 的这个程序”（client_id + client_secret），
> 本身不含任何对你 Drive 的访问权。

## 2. 设置围栏文件夹

agent 的所有操作都被限制在一个文件夹子树内。先拿到该文件夹的 ID：
浏览器打开该文件夹，URL 形如 `https://drive.google.com/drive/folders/<这串就是ID>`。

```bash
python scripts/gdrive.py set-root <folder_id>
```

## 3. 首次授权（生成 token.json）

```bash
python scripts/gdrive.py auth
```

浏览器会弹出 Google 授权页，点「允许」。成功后令牌自动存到
`~/.connector-skills/google-drive/token.json`，之后自动续期，无需再弹浏览器。

> **token.json 是什么：** 它才是真正能访问你 Drive 的用户授权令牌（含 refresh_token）。
> 与 credentials.json 一样是敏感文件，绝不要提交到 git。

## 安全说明

- 申请的是 full `drive` scope —— 这是“能 list/search 你已有旧文件”的唯一可行权限档。
- 文件夹围栏由本 CLI 代码强制（应用层软边界）；token 技术上仍持有全盘权限。
  只要 agent 只通过本 CLI 操作，就不会触碰围栏文件夹之外的内容。
````

- [ ] **Step 3: 写 query-syntax.md**

文件 `skills/google-drive/references/query-syntax.md`:

````markdown
# Drive 搜索语法速查

`search` 命令默认按文件名包含匹配。`--type` 支持的别名：

| 别名 | mimeType |
|------|----------|
| doc | application/vnd.google-apps.document |
| sheet | application/vnd.google-apps.spreadsheet |
| slides | application/vnd.google-apps.presentation |
| folder | application/vnd.google-apps.folder |
| pdf | application/pdf |

示例：

```bash
python scripts/gdrive.py search "预算" --type sheet --limit 20
```

> 注意：结果会经应用层围栏过滤，只返回围栏文件夹子树内的文件。
````

- [ ] **Step 4: 写 smoke-test.md**

文件 `skills/google-drive/references/smoke-test.md`:

````markdown
# 手动冒烟测试清单

首次配置完成后，按顺序验证真实链路（需要真实 Google 账号与已设围栏）：

```bash
cd skills/google-drive/scripts

# 0. 状态
python gdrive.py auth --status        # authed:true, root_folder_id 非空

# 1. 列出围栏根
python gdrive.py list

# 2. 搜索
python gdrive.py search "test"

# 3. 上传一个本地文件
echo "hello" > /tmp/smoke.txt
python gdrive.py upload /tmp/smoke.txt --name smoke.txt   # 记下返回的 id

# 4. 读取刚上传的
python gdrive.py read <id>            # 应看到 hello

# 5. 重命名
python gdrive.py rename <id> smoke2.txt

# 6. 下载
python gdrive.py download <id> /tmp/smoke_dl.txt

# 7. 回收站删除（可恢复）
python gdrive.py delete <id>

# 8. 围栏验证：拿一个围栏外的 file_id，应被拒绝
python gdrive.py info <outside_id>    # 期望 error: outside_root
```

全部通过即表示真实链路正常。
````

- [ ] **Step 5: Commit**

```bash
git add skills/google-drive/SKILL.md skills/google-drive/references
git commit -m "docs: add SKILL.md and reference guides for google-drive skill"
```

---

## Task 13: 全量验证与本地安装

**Files:**
- 无新文件；运行全套测试 + 安装插件

- [ ] **Step 1: 安装依赖并跑全部单测**

Run:
```bash
pip install -r skills/google-drive/scripts/requirements.txt
cd skills/google-drive/scripts && python -m pytest
```
Expected: 所有测试 PASS（test_output / test_config / test_export / test_fence / test_auth / test_drive / test_commands / test_cli）

- [ ] **Step 2: CLI 自检 —— --help 与 set-root 端到端**

Run:
```bash
cd skills/google-drive/scripts
python gdrive.py --help
CONNECTOR_SKILLS_HOME=/tmp/cs-test python gdrive.py set-root TESTFOLDER
CONNECTOR_SKILLS_HOME=/tmp/cs-test python gdrive.py auth --status
```
Expected: `--help` 列出全部子命令；set-root 返回 `ok:true`；auth --status 显示 `root_folder_id: TESTFOLDER`、`authed:false`

- [ ] **Step 3: 确认敏感文件不会被提交**

Run: `git status --porcelain && git check-ignore -v credentials.json token.json 2>/dev/null || echo "patterns in .gitignore"`
Expected: 工作区干净；`credentials.json`/`token.json` 命中 `.gitignore`

- [ ] **Step 4: 在 Claude Code 注册本地 marketplace 并安装插件**

通过 Claude Code 的 plugin/marketplace 机制,把 `~/source/repos/connector-skills` 作为本地 marketplace 添加并安装 `connector-skills` 插件。参照现有 `yeaft-skills-dev` 的注册方式(本地路径 marketplace)。

安装后用 `/help` 或技能列表确认 `google-drive` skill 出现。

- [ ] **Step 5: 真实链路冒烟测试**

按 `skills/google-drive/references/smoke-test.md` 跑一遍(需要用户已完成 OAuth 配置与 set-root)。

- [ ] **Step 6: 最终提交**

```bash
git add -A
git commit -m "chore: finalize google-drive skill (all tests green, installed)"
```

---

## 完成标准

- [ ] 8 个测试文件全部 PASS,无真实 Google 账号即可跑通(除冒烟测试外)
- [ ] `gdrive.py` 15 个子命令均可用,统一 JSON 输出
- [ ] 围栏对所有按 id 操作生效,围栏外返回 `outside_root`
- [ ] 未设 root 时写操作返回 `no_root_folder`
- [ ] 永久删除需 `--permanent --yes`
- [ ] 写命令支持 `--dry-run` 预览，且 dry-run 不绕过围栏/root 校验
- [ ] Workspace 文件智能导出(read→md/csv/txt,download→docx/xlsx/pptx)
- [ ] credentials/token 不入 git
- [ ] SKILL.md 含 agent 行为约定与诚实的围栏边界说明
- [ ] 插件在 Claude Code 中安装并可见
