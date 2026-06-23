"""统一 JSON 输出：成功 / 失败两种结构，外加打印助手。"""
import json
import sys


def ok(command, data):
    return {"ok": True, "command": command, "data": data}


def err(error, message, hint=""):
    return {"ok": False, "error": error, "message": message, "hint": hint}


def print_result(payload):
    """成功与失败结果都打印 JSON 到 stdout（agent 解析）；
    失败时把 message/hint 额外写到 stderr 方便人类阅读。"""
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    if not payload.get("ok", False):
        sys.stderr.write(f"[{payload['error']}] {payload['message']}\n")
        if payload.get("hint"):
            sys.stderr.write(f"hint: {payload['hint']}\n")
