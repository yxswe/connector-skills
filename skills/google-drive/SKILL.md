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
