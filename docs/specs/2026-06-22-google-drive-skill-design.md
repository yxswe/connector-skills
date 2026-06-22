# Google Drive Connector Skill — 设计文档

**日期:** 2026-06-22
**插件:** `connector-skills`
**Skill:** `google-drive`
**状态:** 已确认,待实现

---

## 1. 目标

让 Claude Code 这类 agent 能够对用户的 Google Drive 执行 **list、search、read、download、modify(上传/更新/重命名/移动/分享/删除)** 操作。

通过一组自包含的 Python 脚本实现,agent 经由 Bash 调用统一 CLI(`gdrive.py`),无需依赖外部 MCP server 或第三方 CLI 工具。

### 核心决策(已确认)

| 维度 | 决策 |
|------|------|
| 访问机制 | 自带 Python 脚本(官方 Google Drive API) |
| 认证方式 | OAuth 2.0 个人账号(Desktop flow) |
| Modify 范围 | 上传/更新内容、重命名/移动/元数据、创建文件夹/分享、删除 |
| Workspace 文件 | 智能导出(Doc→md/docx、Sheet→csv/xlsx、Slides→txt/pptx) |
| 安装位置 | 新插件 `connector-skills`(本地 marketplace) |
| 脚本架构 | 统一 CLI `gdrive.py`,JSON 输出到 stdout |
| 文件夹限制 | 路线 A:应用层围栏(full `drive` scope + `ROOT_FOLDER_ID` 强制约束) |

---

## 2. 架构与插件布局

新建本地 marketplace + 插件 `connector-skills`,镜像现有 `yeaft-skills-dev` 的结构。设计为可容纳一个 *connector 家族*(Drive 优先,未来可加 Slack/Notion 等),当前只实现 Google Drive。

```
~/source/repos/connector-skills/        # 插件根(一个 git 仓库)
├── .claude-plugin/
│   ├── plugin.json                      # name: connector-skills
│   └── marketplace.json                 # 本地开发 marketplace
├── package.json
├── README.md
├── .gitignore                           # 排除任何凭据/token
├── docs/
│   └── specs/
│       └── 2026-06-22-google-drive-skill-design.md
└── skills/
    └── google-drive/
        ├── SKILL.md                     # agent 面向的指令
        ├── scripts/
        │   ├── gdrive.py                # 统一 CLI 入口(所有子命令)
        │   ├── _auth.py                 # OAuth 流程 + token 缓存
        │   ├── _drive.py                # Drive API service 构建 + 围栏强制
        │   ├── _export.py               # Workspace 导出 MIME 映射
        │   └── requirements.txt         # google-api-python-client, google-auth-oauthlib, google-auth-httplib2
        └── references/
            ├── setup-oauth.md           # 一次性:如何拿到 credentials.json + 设置围栏
            ├── query-syntax.md          # Drive search 查询语法速查
            └── smoke-test.md            # 首次配置后的手动冒烟测试清单
```

### 运行时数据流

```
Claude Code 读 SKILL.md
  → 经 Bash 运行 python gdrive.py <subcommand> [args]
    → 脚本处理认证(缓存 token)
    → 脚本强制围栏校验(ROOT_FOLDER_ID 子树)
    → 调用 Google Drive API
    → JSON 结果打印到 stdout(agent 解析)
    → 人类可读错误/提示打印到 stderr
```

### 凭据与配置存储(置于 git 仓库之外)

目录:`~/.connector-skills/google-drive/`

| 文件 | 内容 | 来源 |
|------|------|------|
| `credentials.json` | OAuth Client(client_id + client_secret) | 用户从 Google Cloud Console 下载,一次性 |
| `token.json` | access_token + refresh_token | 脚本首次授权后自动生成,权限 0600 |
| `config.json` | `{ "root_folder_id": "..." }` | 用户通过 `set-root` 设置 |

> **凭据说明:** `credentials.json` 标识"应用是谁"(不含任何 Drive 访问权);`token.json` 才是真正能访问 Drive 的用户授权令牌。access_token 1 小时过期,脚本用 refresh_token 自动续期,因此只需授权一次。两者都是敏感文件,绝不进 git。

---

## 3. 认证流程与文件夹围栏

### 3.1 `_auth.py` 核心逻辑

```
get_service():
  1. 读 ~/.connector-skills/google-drive/token.json
     ├─ 存在且有效         → 直接用
     ├─ 存在但 access 过期 → 用 refresh_token 自动续期 → 回写 token.json
     └─ 不存在 / refresh 失败 → 走首次授权流程 ↓
  2. 首次授权:
     ├─ 读 credentials.json(没有则报错 no_credentials,指向 setup-oauth.md)
     ├─ 启动本地回调服务器(localhost),弹浏览器
     ├─ 用户在浏览器点"允许"
     └─ 把返回的 token 写入 token.json(0600 权限)
  3. 返回 Drive API service 对象
```

### 3.2 首次配置(用户只做一次)

1. **拿到 `credentials.json`**(必须用户手动,Google 不允许程序代办):
   - Google Cloud Console → 新建项目 → 启用 *Google Drive API*
   - 创建 *OAuth Client ID (Desktop app)* → 下载 JSON
   - 放到 `~/.connector-skills/google-drive/credentials.json`
2. **设置围栏文件夹**:`python gdrive.py set-root <folder_id>` 或 `set-root --by-name "项目资料"`
3. **首次授权**:运行任意命令或 `python gdrive.py auth`,浏览器弹一次,点"允许"。之后 `token.json` 自动缓存。

### 3.3 Scope 选择

申请 full `drive` scope(`https://www.googleapis.com/auth/drive`)。

**理由:** 用户核心需求包含 list/search 已有的旧文件。更克制的 `drive.file` scope 只能访问"app 自己创建或被明确打开的文件",无法 list/search 旧文件,与需求冲突。`drive.readonly` 无写权限,也不满足 modify 需求。因此 full `drive` 是唯一可行档。

### 3.4 文件夹围栏(路线 A — 应用层强制)

**事实前提:** OAuth scope 无法做到文件夹级限制(Google 设计如此)。因此用应用层围栏达成"只在指定文件夹内活动"的目标。

`config.json` 存 `root_folder_id`。`_drive.py` 对所有命令强制约束:

| 命令类别 | 围栏行为 |
|----------|----------|
| `list` / `search` | 只在 `root_folder_id` 子树内返回结果 |
| `read` / `download` / `update` / `rename` / `move` / `share` / `delete` | 操作前校验目标文件的祖先链包含 `root_folder_id`;不在子树内返回 `{"ok":false,"error":"outside_root"}` |
| `upload` / `mkdir` | 默认落在围栏文件夹内;`--to` 目标也必须在子树内 |
| `move --to` | 目标文件夹必须在子树内(防止把文件移出围栏) |

- 若未设 `root_folder_id`,脚本**拒绝所有写操作**并提示先 `set-root`(避免误操作全盘)。读操作默认也强制要求已设围栏。
- 祖先链校验:通过 Drive API 的 `parents` 字段向上遍历,或用 `files.get(fields="parents")` 递归判断目标是否在子树内。结果可做短期缓存以减少 API 调用。

> **诚实标注**(写入 SKILL.md 和 setup-oauth.md):围栏由 CLI 代码强制,只要 agent 只走这个 CLI(它确实只会走),文件夹外的内容就碰不到;但 token 本身技术上仍持有全盘权限。这不是 Google 强制的硬边界,而是应用层软边界。

### 3.5 Agent 行为约定(写入 SKILL.md)

- `auth --status` 返回未授权时,agent **不要反复重试**,而是停下来告诉用户"需要先完成首次 OAuth 配置",并指向 setup-oauth.md。
- 浏览器弹窗需要人来点;无人值守场景下 agent 要识别这点,不要傻等。
- 未设围栏时遇到 `no_root_folder` 错误,agent 提示用户运行 `set-root`。

---

## 4. CLI 子命令清单

每个子命令默认输出 JSON 到 stdout,错误/提示到 stderr。所有命令支持 `--help`。

### 读取类(只读,安全)

| 子命令 | 作用 | 关键参数 |
|--------|------|----------|
| `auth` | 触发/检查授权,打印当前账号 | `--status`(只查不触发) |
| `set-root` | 设置围栏文件夹 | `<folder_id>` 或 `--by-name <name>` |
| `list` | 列出某文件夹内容 | `[folder_id]` 默认围栏根;`--page N` |
| `search` | 按名称/类型/时间查找 | `<query>`;`--type doc/sheet/pdf...`;`--limit N` |
| `info` | 查单个文件的元数据 | `<file_id>` |
| `read` | 读取文件文本内容(给 agent 看) | `<file_id>`;`--as md/txt` |
| `download` | 下载到本地路径 | `<file_id> <local_path>`;`--as docx/pdf...` |

### 写入类(改动,需谨慎)

| 子命令 | 作用 | 关键参数 |
|--------|------|----------|
| `upload` | 上传本地文件为新文件 | `<local_path>`;`--to <folder_id>`;`--name` |
| `update` | 用本地文件覆盖已有文件内容 | `<file_id> <local_path>` |
| `mkdir` | 新建文件夹 | `<name>`;`--to <folder_id>` |
| `rename` | 重命名 | `<file_id> <new_name>` |
| `move` | 移动到另一文件夹 | `<file_id> --to <folder_id>` |
| `share` | 分享/设权限 | `<file_id> --email <addr> --role reader/writer` |
| `delete` | 删除 | `<file_id>`;默认 `--trash`,`--permanent --yes` 永久删除 |

### `read` vs `download` 的区别(关键设计)

- `read` → 内容打印到 stdout,让 agent 直接"看到"文本。Workspace 文件自动导出成 Markdown/纯文本。二进制文件(图片/zip)拒绝并提示用 `download`。
- `download` → 文件存成本地文件,返回路径。适合后续处理或保存。

### 统一 JSON 输出格式

成功:
```json
{"ok": true, "command": "search", "data": [{"id":"1AbC","name":"Q2报告","mimeType":"...","type":"document"}]}
```

失败:
```json
{"ok": false, "error": "file_not_found", "message": "No file with id 1AbC", "hint": "用 search 确认 id"}
```

agent 既能机器解析(`ok` 字段判断成败),又能在出错时读到人类可懂的 `hint`。

---

## 5. Workspace 文件智能导出(`_export.py`)

| 源类型 | `read` 默认导出 | `download` 默认导出 |
|--------|----------------|---------------------|
| Google Doc | Markdown / 纯文本 | `.docx` |
| Google Sheet | CSV(首个 sheet)/ 纯文本 | `.xlsx` |
| Google Slides | 纯文本大纲 | `.pptx` |
| 普通二进制(图片/PDF/zip) | `read` 拒绝→提示用 download | 原样下载 |

- `--as <fmt>` 可覆盖默认(如 `read <id> --as txt`、`download <id> out.pdf --as pdf`)。
- `_export.py` 维护一张 MIME 映射表(源 mimeType → 导出 mimeType),非法组合给清晰的 `not_exportable` 报错。

---

## 6. 错误处理与删除安全

### 删除分级(最危险的操作)

- `delete <id>` → 默认移到回收站(`trashed=true`,可恢复)。
- `delete <id> --permanent` → 永久删除,要求显式 `--yes`,否则拒绝。
- SKILL.md 指示 agent 永久删除前必须向用户复述文件名并等确认。

### 统一错误码(JSON `error` 字段)

`not_authed` / `no_credentials` / `no_root_folder` / `outside_root` / `file_not_found` / `not_exportable` / `quota_exceeded` / `api_error`。每个都带人类可读 `hint`。

### 幂等与重试

- API 调用包一层指数退避重试(429/5xx)。
- **写操作不自动重试**(避免重复上传),只读可重试。

---

## 7. 测试策略

- **离线单元测试**:mock Drive API,验证围栏逻辑(子树内/外判定)、导出 MIME 映射、参数解析、JSON 输出格式。不需要真实 Google 账号,可在 CI 跑。
- **`--dry-run` 标志**:写操作支持 dry-run,打印"将要做什么"而不真执行,方便 agent 和用户预演。
- **手动冒烟测试清单**(`references/smoke-test.md`):首次配置后跑一遍 list→search→read→upload→delete 验证真实链路。

---

## 8. 依赖

`requirements.txt`:
- `google-api-python-client`
- `google-auth-oauthlib`
- `google-auth-httplib2`

> 当前环境只有 `googleapis-common-protos`,需要在首次运行时引导安装(或在 SKILL.md 说明 `pip install -r requirements.txt`)。脚本启动时检测缺失依赖,给出明确安装提示。

---

## 9. 安全清单

- [ ] `credentials.json` / `token.json` / `config.json` 全部置于 `~/.connector-skills/`,不进 git。
- [ ] `.gitignore` 排除任何 `*.json` 凭据模式与 `~/.connector-skills` 引用。
- [ ] `token.json` 写入时设 0600 权限。
- [ ] 围栏未设置时拒绝写操作。
- [ ] 永久删除要求 `--yes` 二次确认。
- [ ] SKILL.md 诚实标注围栏为应用层软边界(token 技术上仍持全盘权限)。

---

## 10. 未来扩展(YAGNI — 当前不做)

- 其他 connector(Slack、Notion、Dropbox)复用同样的插件结构与凭据布局约定。
- 批量操作、文件夹递归下载/上传。
- Service Account 模式(用于无人值守 / Workspace 共享云端硬盘的硬边界场景)。
