import os
import sys

# 把 scripts/ 目录加入 import 路径，使测试可 import _config、_output 等模块
SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)
