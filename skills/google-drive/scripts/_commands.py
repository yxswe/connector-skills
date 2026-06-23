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
