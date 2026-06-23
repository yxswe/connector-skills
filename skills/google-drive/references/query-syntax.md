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
