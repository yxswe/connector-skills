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
