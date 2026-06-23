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
        help="preview a write without executing it (reads are unaffected)",
    )
    sub = p.add_subparsers(dest="command", required=True)

    pa = sub.add_parser("auth", help="authorize or check status")
    pa.add_argument("--status", action="store_true", help="only check status, do not trigger auth")

    ps = sub.add_parser("set-root", help="set the fence (root) folder")
    ps.add_argument("folder_id")

    pl = sub.add_parser("list", help="list folder contents")
    pl.add_argument("folder_id", nargs="?", default=None)
    pl.add_argument("--page", type=int, default=100)

    pse = sub.add_parser("search", help="search by name")
    pse.add_argument("query")
    pse.add_argument("--type", dest="type_filter", default=None)
    pse.add_argument("--limit", type=int, default=50)

    pi = sub.add_parser("info", help="show file metadata")
    pi.add_argument("file_id")

    pr = sub.add_parser("read", help="read text content to stdout")
    pr.add_argument("file_id")
    pr.add_argument("--as", dest="fmt", default=None)

    pd = sub.add_parser("download", help="download to a local path")
    pd.add_argument("file_id")
    pd.add_argument("local_path")
    pd.add_argument("--as", dest="fmt", default=None)

    pu = sub.add_parser("upload", help="upload a local file as a new file")
    pu.add_argument("local_path")
    pu.add_argument("--to", dest="parent", default=None)
    pu.add_argument("--name", default=None)

    pup = sub.add_parser("update", help="overwrite an existing file with a local file")
    pup.add_argument("file_id")
    pup.add_argument("local_path")

    pm = sub.add_parser("mkdir", help="create a folder")
    pm.add_argument("name")
    pm.add_argument("--to", dest="parent", default=None)

    prn = sub.add_parser("rename", help="rename a file")
    prn.add_argument("file_id")
    prn.add_argument("new_name")

    pmv = sub.add_parser("move", help="move to another folder")
    pmv.add_argument("file_id")
    pmv.add_argument("--to", dest="parent", required=True)

    psh = sub.add_parser("share", help="share with an email address")
    psh.add_argument("file_id")
    psh.add_argument("--email", required=True)
    psh.add_argument("--role", default="reader", choices=["reader", "writer", "commenter"])

    pdel = sub.add_parser("delete", help="delete (trash by default)")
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
    (_fence.OutsideRootError, "outside_root", "the file is not inside the allowed folder"),
    (_export.NotExportableError, "not_exportable", "try a different --as format"),
    (FileNotFoundError, "file_not_found", "confirm the local path exists"),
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

    # 写命令集合
    WRITE_COMMANDS = {"upload", "update", "mkdir", "rename", "move", "share", "delete"}

    # 安全前置：写命令（含其 dry-run）在未设 root 时必须先报 no_root_folder，
    # 不应因缺少凭据先抛 no_credentials。此校验早于 get_service()，且不削弱任何
    # 后续围栏检查（cmd_* 与 dry_run_check 仍各自做 _require_root + fence）。
    if cmd in WRITE_COMMANDS:
        _commands._require_root(root)

    service = _auth.get_service()

    # dry-run 时先过围栏校验，再返回预览而不执行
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


def _force_utf8_streams():
    """统一 stdout/stderr 为 UTF-8。

    Windows 控制台默认编码可能是 cp1252，无法编码 _output 以 ensure_ascii=False
    输出的非 ASCII（如中文文件名）JSON，会在写出时崩溃。这里只调整 IO 编码，
    不影响任何业务逻辑与安全检查。
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8")
            except (ValueError, OSError):
                pass


def main(argv=None):
    _force_utf8_streams()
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
