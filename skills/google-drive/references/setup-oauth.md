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
