import pytest
import _fence


def make_tree(edges):
    """edges: dict[child_id] -> list[parent_id]；返回 get_parents 函数。"""
    def get_parents(file_id):
        return edges.get(file_id, [])
    return get_parents


def test_file_directly_in_root():
    get_parents = make_tree({"fileA": ["ROOT"]})
    assert _fence.is_within("fileA", "ROOT", get_parents) is True


def test_file_nested_under_root():
    get_parents = make_tree({
        "fileA": ["sub1"],
        "sub1": ["sub2"],
        "sub2": ["ROOT"],
    })
    assert _fence.is_within("fileA", "ROOT", get_parents) is True


def test_file_outside_root():
    get_parents = make_tree({
        "fileX": ["other"],
        "other": [],
    })
    assert _fence.is_within("fileX", "ROOT", get_parents) is False


def test_root_itself_is_within():
    get_parents = make_tree({})
    assert _fence.is_within("ROOT", "ROOT", get_parents) is True


def test_cycle_is_safe():
    # 异常的环不应导致死循环
    get_parents = make_tree({"a": ["b"], "b": ["a"]})
    assert _fence.is_within("a", "ROOT", get_parents) is False


def test_multiple_parents_one_path_to_root():
    get_parents = make_tree({
        "fileA": ["p1", "p2"],
        "p1": [],
        "p2": ["ROOT"],
    })
    assert _fence.is_within("fileA", "ROOT", get_parents) is True


def test_require_within_raises_when_outside():
    get_parents = make_tree({"fileX": []})
    with pytest.raises(_fence.OutsideRootError):
        _fence.require_within("fileX", "ROOT", get_parents)


def test_unset_root_denies_everything():
    # root_folder_id 为 None（未配置围栏）时，任何真实文件都判定为不在围栏内（fail-closed）
    get_parents = make_tree({"fileA": ["ROOT"]})
    assert _fence.is_within("fileA", None, get_parents) is False


def test_require_within_passes_when_inside():
    # 在围栏内时 require_within 不抛异常
    get_parents = make_tree({"fileA": ["ROOT"]})
    _fence.require_within("fileA", "ROOT", get_parents)  # should not raise
