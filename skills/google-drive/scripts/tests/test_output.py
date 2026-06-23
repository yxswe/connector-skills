import json
import _output


def test_ok_payload_shape():
    payload = _output.ok("search", [{"id": "1AbC", "name": "Q2"}])
    assert payload["ok"] is True
    assert payload["command"] == "search"
    assert payload["data"] == [{"id": "1AbC", "name": "Q2"}]


def test_err_payload_shape():
    payload = _output.err("file_not_found", "No file with id 1AbC", "use search")
    assert payload["ok"] is False
    assert payload["error"] == "file_not_found"
    assert payload["message"] == "No file with id 1AbC"
    assert payload["hint"] == "use search"


def test_print_ok_writes_json_to_stdout(capsys):
    _output.print_result(_output.ok("list", []))
    out = capsys.readouterr().out
    parsed = json.loads(out)
    assert parsed["ok"] is True
    assert parsed["command"] == "list"
