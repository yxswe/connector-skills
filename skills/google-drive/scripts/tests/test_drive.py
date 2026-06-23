import pytest
import _drive


class FakeFilesGet:
    """模拟 service.files().get(...).execute() 链。"""
    def __init__(self, parents_by_id):
        self._parents_by_id = parents_by_id

    def files(self):
        return self

    def get(self, fileId, fields):
        self._pending = fileId
        return self

    def execute(self):
        fid = self._pending
        return {"id": fid, "parents": self._parents_by_id.get(fid, [])}


def test_make_get_parents_reads_parents_field():
    service = FakeFilesGet({"fileA": ["ROOT"]})
    get_parents = _drive.make_get_parents(service)
    assert get_parents("fileA") == ["ROOT"]


def test_make_get_parents_missing_returns_empty():
    service = FakeFilesGet({})
    get_parents = _drive.make_get_parents(service)
    assert get_parents("unknown") == []


def test_retry_succeeds_after_transient_error():
    calls = {"n": 0}

    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise _drive.RetryableError("429")
        return "ok"

    result = _drive.with_retry(flaky, max_attempts=5, sleep=lambda s: None)
    assert result == "ok"
    assert calls["n"] == 3


def test_retry_gives_up_and_raises():
    def always_fail():
        raise _drive.RetryableError("503")

    with pytest.raises(_drive.RetryableError):
        _drive.with_retry(always_fail, max_attempts=3, sleep=lambda s: None)


def test_retry_does_not_swallow_other_errors():
    def boom():
        raise ValueError("not retryable")

    with pytest.raises(ValueError):
        _drive.with_retry(boom, max_attempts=3, sleep=lambda s: None)
