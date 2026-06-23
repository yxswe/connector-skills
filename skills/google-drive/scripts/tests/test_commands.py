import pytest
import _commands
import _fence


class FakeService:
    """最小可用的 Drive service 替身，记录调用并返回预置数据。"""
    def __init__(self, files=None, parents=None):
        self._files = files or {}          # id -> metadata dict
        self._parents = parents or {}      # id -> [parent_ids]
        self.deleted = []
        self.created = []
        self.renamed = {}

    # ---- files() 链 ----
    def files(self):
        return _FakeFilesResource(self)


class _FakeFilesResource:
    def __init__(self, svc):
        self.svc = svc
        self._op = None
        self._args = {}

    def get(self, fileId, fields=None):
        self._op = ("get", fileId, fields)
        return self

    def list(self, q=None, fields=None, pageSize=None, pageToken=None):
        self._op = ("list", q)
        return self

    def update(self, fileId, body=None, addParents=None, removeParents=None, fields=None):
        self._op = ("update", fileId, body, addParents, removeParents)
        return self

    def delete(self, fileId):
        self._op = ("delete", fileId)
        return self

    def execute(self):
        kind = self._op[0]
        svc = self.svc
        if kind == "get":
            fid = self._op[1]
            meta = dict(svc._files.get(fid, {}))
            meta["id"] = fid  # 真实 Drive API 始终返回 id（在 FILE_FIELDS 中），fake 也应如此
            meta["parents"] = svc._parents.get(fid, [])
            return meta
        if kind == "list":
            items = [dict(id=i, name=m.get("name", i), mimeType=m.get("mimeType", ""))
                     for i, m in svc._files.items()]
            return {"files": items}
        if kind == "update":
            _, fid, body, addP, removeP = self._op
            if body and "name" in body:
                svc.renamed[fid] = body["name"]
            return {"id": fid}
        if kind == "delete":
            svc.deleted.append(self._op[1])
            return {}
        raise AssertionError("unknown op")


def parents_tree():
    # fileA 在 ROOT 下；fileX 在 OTHER 下
    return {"fileA": ["ROOT"], "fileX": ["OTHER"]}


def test_info_within_root_ok():
    svc = FakeService(
        files={"fileA": {"name": "A.txt", "mimeType": "text/plain"}},
        parents=parents_tree(),
    )
    data = _commands.cmd_info(svc, "fileA", root="ROOT")
    assert data["id"] == "fileA"
    assert data["name"] == "A.txt"


def test_info_outside_root_rejected():
    svc = FakeService(
        files={"fileX": {"name": "X.txt", "mimeType": "text/plain"}},
        parents=parents_tree(),
    )
    with pytest.raises(_fence.OutsideRootError):
        _commands.cmd_info(svc, "fileX", root="ROOT")


def test_rename_within_root():
    svc = FakeService(
        files={"fileA": {"name": "A.txt"}},
        parents=parents_tree(),
    )
    _commands.cmd_rename(svc, "fileA", "B.txt", root="ROOT")
    assert svc.renamed["fileA"] == "B.txt"


def test_delete_trash_by_default():
    svc = FakeService(
        files={"fileA": {"name": "A.txt"}},
        parents=parents_tree(),
    )
    data = _commands.cmd_delete(svc, "fileA", permanent=False, yes=False, root="ROOT")
    assert data["trashed"] is True
    assert svc.renamed.get("fileA") is None  # 没改名
    # 默认是 trash（update trashed=true），不应进 hard delete 列表
    assert "fileA" not in svc.deleted


def test_permanent_delete_requires_yes():
    svc = FakeService(
        files={"fileA": {"name": "A.txt"}},
        parents=parents_tree(),
    )
    with pytest.raises(_commands.ConfirmationRequiredError):
        _commands.cmd_delete(svc, "fileA", permanent=True, yes=False, root="ROOT")


def test_permanent_delete_with_yes():
    svc = FakeService(
        files={"fileA": {"name": "A.txt"}},
        parents=parents_tree(),
    )
    _commands.cmd_delete(svc, "fileA", permanent=True, yes=True, root="ROOT")
    assert "fileA" in svc.deleted


def test_write_without_root_rejected():
    svc = FakeService(files={"fileA": {"name": "A.txt"}}, parents=parents_tree())
    with pytest.raises(_commands.NoRootFolderError):
        _commands.cmd_rename(svc, "fileA", "B.txt", root=None)


def test_move_to_outside_parent_rejected():
    # 把围栏内文件移到围栏外的父 → 必须拒绝（防止移出围栏）
    svc = FakeService(files={"fileA": {"name": "A.txt"}}, parents=parents_tree())
    with pytest.raises(_fence.OutsideRootError):
        _commands.cmd_move(svc, "fileA", "OTHER", root="ROOT")


def test_move_within_fence_ok():
    svc = FakeService(
        files={"fileA": {"name": "A.txt"}},
        parents={"fileA": ["ROOT"], "SUB": ["ROOT"]},
    )
    data = _commands.cmd_move(svc, "fileA", "SUB", root="ROOT")
    assert data["moved_to"] == "SUB"


def test_search_filters_out_of_fence_results():
    # 搜索结果含围栏外文件时，应用层后过滤必须剔除它
    svc = FakeService(
        files={"fileA": {"name": "report"}, "fileX": {"name": "report"}},
        parents=parents_tree(),
    )
    results = _commands.cmd_search(svc, "report", root="ROOT")
    assert [f["id"] for f in results] == ["fileA"]


def test_list_explicit_outside_folder_rejected():
    svc = FakeService(files={"fileA": {"name": "A.txt"}}, parents=parents_tree())
    with pytest.raises(_fence.OutsideRootError):
        _commands.cmd_list(svc, "OTHER", root="ROOT")


def test_mkdir_within_root():
    svc = FakeService(parents=parents_tree())

    class _MkdirFiles(_FakeFilesResource):
        def create(self, body=None, fields=None):
            self.svc.created.append(body)
            self._op = ("create", body)
            return self

        def execute(self):
            if self._op[0] == "create":
                return {"id": "newfolder", "name": self._op[1]["name"]}
            return super().execute()

    svc.files = lambda: _MkdirFiles(svc)
    data = _commands.cmd_mkdir(svc, "subdir", parent="ROOT", root="ROOT")
    assert data["name"] == "subdir"
    assert svc.created[0]["mimeType"] == "application/vnd.google-apps.folder"


def test_mkdir_without_root_rejected():
    svc = FakeService(parents=parents_tree())
    with pytest.raises(_commands.NoRootFolderError):
        _commands.cmd_mkdir(svc, "subdir", parent=None, root=None)


def test_share_within_root():
    svc = FakeService(files={"fileA": {"name": "A"}}, parents=parents_tree())

    class _ShareFiles(_FakeFilesResource):
        pass

    class _PermResource:
        def __init__(self, svc):
            self.svc = svc

        def create(self, fileId=None, body=None, fields=None, sendNotificationEmail=None):
            self.svc.created.append({"file": fileId, "perm": body})
            self._ret = {"id": "perm1"}
            return self

        def execute(self):
            return self._ret

    svc.permissions = lambda: _PermResource(svc)
    data = _commands.cmd_share(svc, "fileA", email="a@b.com", role="reader", root="ROOT")
    assert data["shared_with"] == "a@b.com"
    assert svc.created[0]["perm"]["role"] == "reader"


def test_dry_run_move_to_outside_parent_rejected(monkeypatch):
    # dry-run 的 move 也必须校验目标父（与 cmd_move 对称），否则会漏报移出围栏
    svc = FakeService(files={"fileA": {"name": "A.txt"}}, parents=parents_tree())
    monkeypatch.setattr(_commands, "_config_root", lambda: "ROOT")

    class _Args:
        file_id = "fileA"
        parent = "OTHER"  # 围栏外

    with pytest.raises(_fence.OutsideRootError):
        _commands.dry_run_check(svc, "move", _Args())


def test_dry_run_move_within_fence_ok(monkeypatch):
    svc = FakeService(
        files={"fileA": {"name": "A.txt"}},
        parents={"fileA": ["ROOT"], "SUB": ["ROOT"]},
    )
    monkeypatch.setattr(_commands, "_config_root", lambda: "ROOT")

    class _Args:
        file_id = "fileA"
        parent = "SUB"  # 围栏内

    # 不应抛异常
    _commands.dry_run_check(svc, "move", _Args())
