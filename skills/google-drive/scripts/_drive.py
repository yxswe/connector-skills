"""Drive service 辅助：parents 查询 + 指数退避重试。"""
import time


class RetryableError(Exception):
    """可重试的瞬时错误（429 / 5xx）。"""
    pass


def make_get_parents(service):
    """返回 get_parents(file_id) -> list[str]，供围栏向上遍历使用。"""
    def get_parents(file_id):
        meta = service.files().get(fileId=file_id, fields="id, parents").execute()
        return meta.get("parents", []) or []
    return get_parents


def with_retry(fn, max_attempts=5, sleep=time.sleep):
    """对只读操作做指数退避重试。仅捕获 RetryableError，其他异常直接抛出。"""
    attempt = 0
    while True:
        try:
            return fn()
        except RetryableError:
            attempt += 1
            if attempt >= max_attempts:
                raise
            sleep(min(2 ** attempt, 30))


def classify_http_error(status_code):
    """把 HTTP 状态码映射为是否可重试。"""
    return status_code == 429 or 500 <= status_code < 600
