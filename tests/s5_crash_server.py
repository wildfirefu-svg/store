#!/usr/bin/env python3
"""S5 崩溃测试用最小服务端：真实 uvicorn 进程 + 可在指定边界 os._exit(9) 的模型桩。

仅被 tests/test_stability_s5_crash.py 以子进程方式拉起，不参与 pytest 收集。
用法：S5_CRASH_MODE=before_publish|after_publish python tests/s5_crash_server.py <port>
  - before_publish：流式生成中途进程崩溃（半成品不发布、请求账本留 pending）
  - after_publish ：发布提交后、响应/结算前进程崩溃（已发布结果必须留存）
  - 未设置（或空）：正常桩，用于崩溃后的重启与复用断言
零外呼：模型输出用 tests/stub_text.py 的确定性桩。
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

MODE = os.environ.get('S5_CRASH_MODE', '')
SLOW_MS = int(os.environ.get('S5_SLOW_MS', '0') or 0)


def _stub_stream(chart, message, system_prompt=None):
    text = stub_analysis_text(chart)
    if MODE == 'before_publish':
        # 生成中途崩溃：已写出的前半段不得成为发布内容
        yield {'type': 'text_delta', 'text': text[:40]}
        os._exit(9)
    if MODE == 'slow':
        # 慢速分块输出：给客户端「流式读到一半主动断开」留出真实 socket 时间窗
        import time
        for i in range(0, len(text), 20):
            yield {'type': 'text_delta', 'text': text[i:i + 20]}
            time.sleep(SLOW_MS / 1000.0)
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}
        return
    yield {'type': 'text_delta', 'text': text}
    yield {'type': 'message_delta', 'stop_reason': 'end_turn'}


def _install_after_publish_crash() -> None:
    original = api._publish_archive

    def _crash_after_publish(*args, **kwargs):
        archive = original(*args, **kwargs)
        # 发布已提交、响应未写回、请求账本未结算 → 模拟发布后崩溃
        os._exit(9)
        return archive

    api._publish_archive = _crash_after_publish


def main() -> None:
    if MODE == 'after_publish':
        _install_after_publish_crash()
    api._stream_claude = _stub_stream
    import socket

    import uvicorn

    # 同 mp_archive_server：端口由服务端绑定后回报，避免端口竞态
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(('127.0.0.1', int(sys.argv[1])))
    print(f'PORT {sock.getsockname()[1]}', flush=True)
    uvicorn.Server(uvicorn.Config(api.app, log_level='error')).run(sockets=[sock])


if __name__ == '__main__':
    main()
