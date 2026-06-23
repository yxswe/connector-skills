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
