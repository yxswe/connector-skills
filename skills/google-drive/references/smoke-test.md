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
