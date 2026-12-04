"""`scripts/verify_spec_closure.py` 的隔离夹具测试（e466 §3）。

反例来自裁定：把 `zeri` / `liunian_calendar` / `name_analysis` / `name_wuxing_data` /
`case_retrieval` / `bazi_kb` / `hehun` 七项从 spec 里删掉，旧检查器因为只在仓库根找
`<name>.py`、把 `knowledge-base/` 的本地模块当第三方跳过，仍报 22 个 hiddenimports PASS。
这里用 `evaluate(spec, root)` 在隔离副本上复验两个方向。
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "scripts/verify_spec_closure.py"
SEVEN = (
    "zeri",
    "liunian_calendar",
    "name_analysis",
    "name_wuxing_data",
    "case_retrieval",
    "bazi_kb",
    "hehun",
)


def load():
    spec = importlib.util.spec_from_file_location("spec_closure", MODULE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _spec_text(hidden: list[str], excludes: list[str] | None = None) -> str:
    hidden_lit = ", ".join(repr(n) for n in hidden)
    excludes_lit = ", ".join(repr(n) for n in (excludes or []))
    return (
        "a = Analysis(\n"
        "    ['api_server.py'],\n"
        f"    hiddenimports=[{hidden_lit}],\n"
        f"    excludes=[{excludes_lit}],\n"
        ")\n"
    )


def build(tmp_path: Path, hidden: list[str], excludes: list[str] | None = None,
          kb_modules: tuple[str, ...] = SEVEN, root_modules: tuple[str, ...] = (),
          api_source: str = "pass\n") -> tuple[Path, Path]:
    root = tmp_path
    (root / "knowledge-base").mkdir(parents=True, exist_ok=True)
    for name in kb_modules:
        (root / "knowledge-base" / f"{name}.py").write_text("VALUE = 1\n", encoding="utf-8")
    for name in root_modules:
        (root / f"{name}.py").write_text("VALUE = 1\n", encoding="utf-8")
    (root / "api_server.py").write_text(api_source, encoding="utf-8")
    (root / "report_to_pdf.py").write_text("pass\n", encoding="utf-8")
    (root / "prompt_engine.py").write_text("pass\n", encoding="utf-8")
    spec_path = root / "app.spec"
    spec_path.write_text(_spec_text(hidden, excludes), encoding="utf-8")
    return root, spec_path


BASE_HIDDEN = list(SEVEN) + ["report_to_pdf", "chart_to_image", "matplotlib", "matplotlib.pyplot", "numpy"]


def test_complete_spec_passes(tmp_path):
    root, spec_path = build(tmp_path, BASE_HIDDEN)
    assert load().evaluate(spec_path, root) == []


def test_without_seven_declarations_fails(tmp_path):
    hidden = [n for n in BASE_HIDDEN if n not in SEVEN]
    root, spec_path = build(tmp_path, hidden)
    problems = load().evaluate(spec_path, root)
    for name in SEVEN:
        assert any(name in p for p in problems), (name, problems)


def test_knowledge_base_module_counts_as_local(tmp_path):
    """只在 `knowledge-base/` 里存在的动态模块，删掉声明必须被抓到。"""
    api = "_import_tool('extra_kb', 'extra_kb.py')\n"
    root, spec_path = build(
        tmp_path, BASE_HIDDEN, kb_modules=SEVEN + ("extra_kb",), api_source=api
    )
    problems = load().evaluate(spec_path, root)
    assert any("extra_kb" in p and "missing from hiddenimports" in p for p in problems), problems


def test_missing_local_source_is_reported(tmp_path):
    root, spec_path = build(tmp_path, BASE_HIDDEN, kb_modules=tuple(n for n in SEVEN if n != "hehun"))
    problems = load().evaluate(spec_path, root)
    assert any("hehun" in p and "找不到" in p for p in problems), problems


def test_pdf_dependency_excluded_is_reported(tmp_path):
    root, spec_path = build(tmp_path, BASE_HIDDEN, excludes=["numpy"])
    problems = load().evaluate(spec_path, root)
    assert any("numpy" in p and "excluded" in p for p in problems), problems


def test_missing_spec_file_is_reported(tmp_path):
    root, spec_path = build(tmp_path, BASE_HIDDEN)
    spec_path.unlink()
    problems = load().evaluate(spec_path, root)
    assert len(problems) == 1 and "missing" in problems[0], problems


def test_unrelated_call_cannot_stand_in_for_analysis_declaration(tmp_path):
    """e467 §3：把 `zeri` 从 `Analysis(...)` 移出、放到无关调用的 hiddenimports 里。

    旧实现用 `ast.walk()` 收集任何同名关键字，这种替身能让门继续报 29 个模块通过。
    """
    hidden = [n for n in BASE_HIDDEN if n != "zeri"]
    root, spec_path = build(tmp_path, hidden)
    spec_path.write_text(
        _spec_text(hidden)
        + "\n\ndef _unrelated(options=None):\n"
        + "    return dict(hiddenimports=['zeri'], excludes=[])\n",
        encoding="utf-8",
    )
    problems = load().evaluate(spec_path, root)
    assert any("zeri" in p and "missing from hiddenimports" in p for p in problems), problems


def test_spec_without_analysis_call_is_unchecked(tmp_path):
    root, spec_path = build(tmp_path, BASE_HIDDEN)
    spec_path.write_text("hiddenimports = ['zeri', 'report_to_pdf']\n", encoding="utf-8")
    problems = load().evaluate(spec_path, root)
    assert any("找不到" in p and "未核" in p for p in problems), problems


def test_multiple_analysis_calls_are_unchecked(tmp_path):
    root, spec_path = build(tmp_path, BASE_HIDDEN)
    spec_path.write_text(_spec_text(BASE_HIDDEN) + "\nb = Analysis(['x.py'], hiddenimports=[])\n",
                         encoding="utf-8")
    problems = load().evaluate(spec_path, root)
    assert any("无法确定声明归属" in p for p in problems), problems


def test_non_literal_hiddenimports_is_unchecked(tmp_path):
    root, spec_path = build(tmp_path, BASE_HIDDEN)
    spec_path.write_text(
        "HIDDEN = ['zeri']\n"
        "a = Analysis(['api_server.py'], hiddenimports=HIDDEN, excludes=[])\n",
        encoding="utf-8",
    )
    problems = load().evaluate(spec_path, root)
    assert any("不是字面量列表" in p and "未核" in p for p in problems), problems
