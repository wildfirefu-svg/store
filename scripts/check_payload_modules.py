"""载荷模块义务检查（只读，不执行构建、不启动应用）。

背景（e430）：r126 的交付载荷用 `--workpath` 之外的旧 spec 构建，`app.spec`
里七条 `Hidden import ... not found` 不是排版噪音——那些模块根本没进 PYZ，
案例检索/姓名/合婚/知识库路径在运行期必然 ModuleNotFoundError。只看 exe 的
哈希与前端资源发现不了这种缺失，所以这里直接读 PyInstaller 归档中的模块表。

用法：
    python scripts/check_payload_modules.py --exe dist/XuanJiZi/XuanJiZi.exe
    python scripts/check_payload_modules.py --exe <exe> --json-out evidence/x.json

退出码：0=PASS（必需模块齐全），1=FAIL，2=无法读取载荷（不可采信，非通过）。
"""

from __future__ import annotations

import argparse
import io
import json
import os
import sys
import tempfile
from pathlib import Path

# app.spec 的 hiddenimports 中曾经“未找到”的七项：它们的缺失等于对应功能不可用。
REQUIRED_MODULES = (
    "zeri",
    "liunian_calendar",
    "name_analysis",
    "name_wuxing_data",
    "case_retrieval",
    "bazi_kb",
    "hehun",
)

# 依赖链证据：这些第三方包被七项之一拉进来，缺失时相关功能同样跑不起来。
# 2026-11-28（e599）：清空。r131 是第一个**干净** onedir 构建，按 R-48 的
# app.spec excludes，torch/transformers/sklearn 不随包；这三个包只被
# case_dense_index.py:42 与 case_index.py:818 在函数内延迟导入，而这两个模块
# 不被 api_server/mcp_server 引用、也不在载荷 PYZ 里。此前它们“存在”是因为
# dist/XuanJiZi 是 onefile 时代与 onedir 混在一起的残留树（5,679 文件 / 874 MB）。
EXPECTED_DEPENDENCIES: tuple[str, ...] = ()

# 按 R-48 明确排除、因此“缺失属预期”的栈；仅作信息输出，不计入失败。
EXCLUDED_BY_DESIGN = ("torch", "transformers", "sklearn")

# 自检：这些模块在任何正常构建里都存在，读不到说明扫描器本身失效（结果不可采信）。
SENTINEL_MODULES = ("api_server", "config")


def load_module_names(exe: Path) -> list[str]:
    """返回载荷 PYZ 归档中的顶层模块名；读取失败抛 RuntimeError。"""
    try:
        from PyInstaller.archive.readers import CArchiveReader, ZlibArchiveReader
    except Exception as exc:  # pragma: no cover - 环境缺 PyInstaller 时直接失败
        raise RuntimeError(f"无法导入 PyInstaller 归档读取器：{exc}") from exc

    exe = Path(exe)
    if not exe.exists():
        raise RuntimeError(f"载荷不存在：{exe}")
    try:
        archive = CArchiveReader(str(exe))
        payload = archive.extract("PYZ.pyz")
    except Exception as exc:
        raise RuntimeError(f"无法从 {exe.name} 取出 PYZ.pyz：{exc}") from exc
    if not payload:
        raise RuntimeError(f"{exe.name} 归档中没有 PYZ.pyz")

    fd, tmp_path = tempfile.mkstemp(prefix="payload_pyz_", suffix=".pyz")
    os.close(fd)
    try:
        Path(tmp_path).write_bytes(payload)
        reader = ZlibArchiveReader(tmp_path)
        return sorted(reader.toc)
    except Exception as exc:
        raise RuntimeError(f"无法解析 PYZ 模块表：{exc}") from exc
    finally:
        try:
            Path(tmp_path).unlink()
        except OSError:
            pass


def _present(prefix: str, names: list[str]) -> list[str]:
    return [n for n in names if n == prefix or n.startswith(prefix + ".")]


def evaluate(names: list[str]) -> dict:
    """把模块表折算成结论；纯函数，便于测试。"""
    required = {m: len(_present(m, names)) for m in REQUIRED_MODULES}
    deps = {m: len(_present(m, names)) for m in EXPECTED_DEPENDENCIES}
    excluded = {m: len(_present(m, names)) for m in EXCLUDED_BY_DESIGN}
    sentinels = {m: len(_present(m, names)) for m in SENTINEL_MODULES}
    missing_required = [m for m, c in required.items() if c == 0]
    missing_deps = [m for m, c in deps.items() if c == 0]
    missing_sentinels = [m for m, c in sentinels.items() if c == 0]
    return {
        "module_count": len(names),
        "required": required,
        "dependencies": deps,
        "excluded_by_design": excluded,
        "sentinels": sentinels,
        "missing_required": missing_required,
        "missing_dependencies": missing_deps,
        "missing_sentinels": missing_sentinels,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="检查载荷内必需模块是否存在")
    parser.add_argument(
        "--exe",
        type=Path,
        default=Path("dist/XuanJiZi/XuanJiZi.exe"),
        help="待检查的载荷 exe（默认当前工作区载荷）",
    )
    parser.add_argument("--json-out", type=Path)
    args = parser.parse_args(argv)

    try:
        names = load_module_names(args.exe)
    except RuntimeError as exc:
        print(f"[FAIL] {exc}")
        print("RESULT: FAIL（载荷不可读，本次结论不可采信）")
        return 2

    facts = evaluate(names)
    facts["exe"] = str(args.exe)
    facts["exe_bytes"] = args.exe.stat().st_size
    import hashlib

    digest = hashlib.sha256()
    with args.exe.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    facts["exe_sha256"] = digest.hexdigest()

    print(f"exe={facts['exe']} bytes={facts['exe_bytes']} sha256={facts['exe_sha256'][:16]}…")
    print(f"modules={facts['module_count']}")
    for name in REQUIRED_MODULES:
        print(f"  required {name:20s} {'present' if facts['required'][name] else 'MISSING'}")
    for name in EXPECTED_DEPENDENCIES:
        print(f"  depends  {name:20s} {'present' if facts['dependencies'][name] else 'MISSING'}")
    for name in EXCLUDED_BY_DESIGN:
        print(
            f"  excluded {name:20s} "
            f"{'present' if facts['excluded_by_design'][name] else 'absent (R-48)'}"
        )

    if facts["missing_sentinels"]:
        print(f"[FAIL] 扫描器自检失败：连 {facts['missing_sentinels']} 都读不到，本次不采信")
        print("RESULT: FAIL（扫描器自检失败）")
        return 2

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(
            json.dumps(facts, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    problems = facts["missing_required"] + facts["missing_dependencies"]
    if problems:
        print(f"[FAIL] 载荷缺少模块：{', '.join(problems)}")
        print(f"RESULT: FAIL（{len(problems)} 个必需模块缺失）")
        return 1

    excluded_note = (
        f"；{len(EXCLUDED_BY_DESIGN)} 个按 R-48 排除的栈不计入失败"
        if EXCLUDED_BY_DESIGN
        else ""
    )
    print(f"RESULT: PASS（七项功能模块均在 PYZ 中{excluded_note}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
