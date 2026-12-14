"""载荷冒烟探针：冻结版的知识库检索必须返回 200 与非空结果（R-51 的回归断言）。

用法：
    python scripts/probe_frozen_kb_search.py --payload dist/r130/XuanJiZi
    python scripts/probe_frozen_kb_search.py --payload dist/r129/XuanJiZi   # 修复前的构建，应判 FAIL

为什么需要它：R-51 的结案条件要求「候选载荷里 /api/kb/search 返回 200 与非空结果，且该断言进入载荷冒烟探针」。
源码级测试用的是假 db，证明不了打包后的 datas 落点；只有真启一次载荷才看得见 `no such table` 这类失败。

探针只读：使用隔离的 TEMP 与临时 BAZI_DB_PATH，不改安装目录，不读模型凭据，发现问题用退出码报告。
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

KEYS = (
    "DEEPSEEK_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_API_KEY",
    "MOONSHOT_API_KEY", "DASHSCOPE_API_KEY", "ZHIPU_API_KEY", "BAZI_API_KEY",
)

TOPIC_PROBES = (
    ("五运六气", "wuyun_liuqi"),
    ("阳宅", "yangzhai"),
    ("紫微斗数", "ziwei_patterns"),
)


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _get(port: int, path: str, timeout: float = 20) -> tuple[int | None, bytes]:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()
    except Exception:  # noqa: BLE001 - 连接失败等同于「没就绪/不可用」
        return None, b""


def _verdict(status: int | None, count: object) -> bool:
    """判定：必须 200 且结果数 > 0。count 非整数（500 的纯文本响应）一律不算通过。"""
    return status == 200 and isinstance(count, int) and count > 0


def _topic_verdict(status: int | None, count: object, matched_source: bool) -> bool:
    """R-67 三表主题探针判定：必须 200、结果数 > 0 且命中对应 _source。"""
    return _verdict(status, count) and bool(matched_source)


def probe(payload: pathlib.Path) -> dict:
    exe = payload / "XuanJiZi.exe"
    if not exe.is_file():
        return {"ok": False, "reason": f"找不到载荷可执行文件：{exe}"}
    port = _free_port()
    # 不使用系统 TEMP：受限令牌下 %TEMP% 可能不可写（WinError 5），默认落在仓库 .tmp/ 下。
    root = pathlib.Path(os.environ.get("KB_PROBE_ROOT") or ".tmp")
    root.mkdir(parents=True, exist_ok=True)
    work = pathlib.Path(tempfile.mkdtemp(prefix="kb-probe-", dir=str(root)))
    (work / "data").mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["TEMP"] = str(work)
    env["TMP"] = str(work)
    env["BAZI_DB_PATH"] = str(work / "data" / "probe.db")
    env["BAZI_API_PORT"] = str(port)
    for key in KEYS:
        env.pop(key, None)
    log_path = work / "server.log"
    log = log_path.open("wb")
    proc = subprocess.Popen([str(exe), "--server-only"], cwd=str(payload), env=env,
                            stdout=log, stderr=subprocess.STDOUT)
    try:
        t0 = time.time()
        while time.time() - t0 < 180:
            if _get(port, "/api/health", timeout=2)[0] == 200:
                break
            if proc.poll() is not None:
                break
            time.sleep(0.4)
        ready = round(time.time() - t0, 2)
        status, body = _get(port, "/api/kb/search?q=%E6%AD%A3%E5%AE%98")
        try:
            data = json.loads(body.decode("utf-8"))
            count = data.get("count")
        except Exception:  # noqa: BLE001 - 非 JSON 响应就是要报告的症状
            count = None
        topics: dict[str, dict] = {}
        for query, expected_source in TOPIC_PROBES:
            encoded = urllib.parse.quote(query)
            t_status, t_body = _get(port, f"/api/kb/search?q={encoded}")
            t_count = None
            matched_source = False
            try:
                t_data = json.loads(t_body.decode("utf-8"))
                t_count = t_data.get("count")
                rows = t_data.get("results") or []
                matched_source = any(
                    isinstance(r, dict)
                    and r.get("_source") == expected_source
                    and str(r.get("text") or "").strip()
                    for r in rows
                )
            except Exception:  # noqa: BLE001
                pass
            topics[query] = {
                "expected_source": expected_source,
                "status": t_status,
                "count": t_count,
                "matched_source": matched_source,
            }
        text = log_path.read_bytes().decode("utf-8", "replace")
        symptom = [ln for ln in text.splitlines() if "no such table" in ln or "Traceback" in ln][-3:]
        ok = _verdict(status, count) and all(
            _topic_verdict(v["status"], v["count"], v["matched_source"]) for v in topics.values()
        )
        return {"ok": ok, "payload": str(payload), "ready_s": ready, "status": status,
                "count": count, "bytes": len(body), "topics": topics, "symptom": symptom}
    finally:
        proc.kill()
        proc.wait(timeout=30)
        log.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="冻结载荷知识库检索冒烟探针（R-51 回归）")
    parser.add_argument("--payload", default="dist/r130/XuanJiZi", help="载荷目录（含 XuanJiZi.exe）")
    args = parser.parse_args()
    result = probe(pathlib.Path(args.payload))
    print(json.dumps(result, ensure_ascii=False, indent=1))
    print("RESULT: PASS" if result["ok"] else "RESULT: FAIL")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
