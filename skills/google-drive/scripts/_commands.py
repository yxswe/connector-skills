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
    # move 还要校验目标父（与 cmd_move 对称），否则 dry-run 会漏报移出围栏
    if cmd == "move":
        get_parents = _drive.make_get_parents(service)
        _fence.require_within(args.parent, root, get_parents)


def _config_root():
    import _config
    return _config.get_root_folder_id()
