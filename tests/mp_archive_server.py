#!/usr/bin/env python3
"""跨进程单飞测试用的最小服务端：真实 uvicorn 进程 + 模型桩。

仅被 tests/test_archive_multiprocess.py 以子进程方式拉起，不参与 pytest 收集。
用法：python tests/mp_archive_server.py <port>（传 0 由服务端自选端口并在 stdout 打印 `PORT <n>`）
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location('api_server', 'api_server.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stub_text import stub_analysis_text  # noqa: E402


def _stub_stream(chart, message, system_prompt=None):
    """确定性模型桩：不触网，返回一段可被规则层接受的分析文本。"""
    yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
    yield {'type': 'message_delta', 'stop_reason': 'end_turn'}


def main() -> None:
    port = int(sys.argv[1])
    api._stream_claude = _stub_stream
    import socket

    import uvicorn

    # 端口由服务端自己绑定并回报：调用方传 0 即可，避免「先探测空闲端口再交给子进程」的竞态
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(('127.0.0.1', port))
    print(f'PORT {sock.getsockname()[1]}', flush=True)
    uvicorn.Server(uvicorn.Config(api.app, log_level='error')).run(sockets=[sock])


if __name__ == '__main__':
    main()
