"""应用层文件夹围栏。

判断 file_id 是否落在 root_folder_id 的子树内。通过向上遍历 parents 实现。
get_parents 由调用方注入（真实实现查 Drive API；测试注入内存图）。
"""


class OutsideRootError(Exception):
    pass


def is_within(file_id, root_folder_id, get_parents):
    """从 file_id 向上 BFS 遍历祖先，命中 root_folder_id 返回 True。
    带 visited 集合防止环导致死循环。"""
    if file_id == root_folder_id:
        return True
    visited = set()
    queue = [file_id]
    while queue:
        current = queue.pop(0)
        if current in visited:
            continue
        visited.add(current)
        for parent in get_parents(current):
            if parent == root_folder_id:
                return True
            if parent not in visited:
                queue.append(parent)
    return False


def require_within(file_id, root_folder_id, get_parents):
    """不在子树内则抛 OutsideRootError。"""
    if not is_within(file_id, root_folder_id, get_parents):
        raise OutsideRootError(
            f"file {file_id} is outside the allowed root folder {root_folder_id}"
        )
