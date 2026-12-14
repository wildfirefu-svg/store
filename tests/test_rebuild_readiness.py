"""重建准备度检查的解析/锚点/拒绝门测试（纯离线；真实仓库另有一条冒烟）。"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "check_rebuild_readiness.py"

spec = importlib.util.spec_from_file_location("check_rebuild_readiness", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


PLAYBOOK = """| 位置 | 现在写的是 | 重建后要改成 |
|---|---|---|
| `a.md:2` | 「第二行文本片段」 | 改掉 |
| `b.md:9` | 「前段甲乙丙丁…后段丁戊己庚」 | 改掉 |
| `c.md` §3 标题 | 「人工项」 | 手工改 |
"""

DECLARED = "<!-- machine-anchors: a.md:2, b.md:9 -->\n"


def _playbook(tmp_path: Path, extra: str = DECLARED, body: str = PLAYBOOK) -> Path:
    path = tmp_path / "playbook.md"
    path.write_text(extra + body, encoding="utf-8")
    return path


def _call(monkeypatch, rc: int = 0, help_text: str = "--variant {default,noreg,both} --build-id"):
    monkeypatch.setattr(mod.subprocess, "run",
                        lambda *a, **k: SimpleNamespace(returncode=rc, stdout=help_text, stderr=""))
    monkeypatch.setattr(mod.shutil, "which", lambda name: "C:/fake/iscc.exe")


def test_anchor_rows_only_parses_path_line_and_quote(tmp_path):
    rows = mod.anchor_rows(_playbook(tmp_path))
    assert [r["path"] for r in rows] == ["a.md", "b.md"]
    assert rows[0]["line"] == 2 and rows[0]["quote"] == "第二行文本片段"


def test_anchor_uses_passed_root_not_module_root(tmp_path):
    (tmp_path / "a.md").write_text("第一行\n真实仓库里存在这句\n", encoding="utf-8")
    synthetic = tmp_path / "syn"
    synthetic.mkdir()
    (synthetic / "a.md").write_text("第一行\n合成目录里内容不同\n", encoding="utf-8")
    row = {"path": "a.md", "line": 2, "quote": "真实仓库里存在这句"}
    assert mod.check_anchor(row, tmp_path) is None
    issue = mod.check_anchor(row, synthetic)
    assert issue and "不含" in issue


def test_anchor_rejects_absolute_and_parent_escape(tmp_path):
    (tmp_path / "a.md").write_text("x\n文本片段在这里\n", encoding="utf-8")
    for bad in ("C:/Windows/win.ini", "/etc/passwd", "../a.md", "docs/../../a.md"):
        issue = mod.check_anchor({"path": bad, "line": 2, "quote": "文本片段在这里"}, tmp_path)
        assert issue and "越界" in issue


def test_anchor_rejects_line_zero_and_negative(tmp_path):
    (tmp_path / "a.md").write_text("第一行文本\n第二行文本\n", encoding="utf-8")
    for line in (0, -1):
        issue = mod.check_anchor({"path": "a.md", "line": line, "quote": "第一行文本"}, tmp_path)
        assert issue and "非法行号" in issue


def test_anchor_reports_drift_text(tmp_path):
    (tmp_path / "a.md").write_text("第一行\n文案已经改了\n", encoding="utf-8")
    issue = mod.check_anchor({"path": "a.md", "line": 2, "quote": "第二行文本片段"}, tmp_path)
    assert issue and "不含" in issue


def test_anchor_reports_line_overflow(tmp_path):
    (tmp_path / "a.md").write_text("只有一行\n", encoding="utf-8")
    issue = mod.check_anchor({"path": "a.md", "line": 9, "quote": "随便什么文本"}, tmp_path)
    assert issue and "非法行号" in issue


def test_anchor_reports_missing_file(tmp_path):
    issue = mod.check_anchor({"path": "gone.md", "line": 1, "quote": "文本片段"}, tmp_path)
    assert issue and "不存在" in issue


def test_ellipsis_quote_requires_every_long_segment_in_order(tmp_path):
    (tmp_path / "b.md").write_text("\n" * 8 + "前段甲乙丙丁 中段 后段丁戊己庚\n", encoding="utf-8")
    assert mod.check_anchor({"path": "b.md", "line": 9, "quote": "前段甲乙丙丁…后段丁戊己庚"}, tmp_path) is None
    assert mod.check_anchor({"path": "b.md", "line": 9, "quote": "前段甲乙丙丁…完全没出现的尾巴"}, tmp_path)
    out_of_order = mod.check_anchor({"path": "b.md", "line": 9, "quote": "后段丁戊己庚…前段甲乙丙丁"}, tmp_path)
    assert out_of_order and "不含" in out_of_order


def test_short_only_quote_is_insufficient_not_pass(tmp_path):
    (tmp_path / "a.md").write_text("任意内容\n", encoding="utf-8")
    issue = mod.check_anchor({"path": "a.md", "line": 1, "quote": "甲乙…丙丁"}, tmp_path)
    assert issue and "证据不足" in issue


def test_candidate_rows_separate_manual_and_unparsed(tmp_path):
    body = ("| 位置 | 说明 |\n|---|---|\n"
            "| `a.md:2` | 「引文」 |\n"
            "| `d.md:7` | 没有引文的锚点 |\n"
            "| `e.md` §5 标题 | 「人工项」 |\n")
    rows = mod.candidate_rows(_playbook(tmp_path, extra="", body=body))
    assert {(r["path"], r["kind"]) for r in rows} == {("d.md", "unparsed_quote"),
                                                      ("e.md", "manual_no_line")}


def _skeleton(root: Path, with_entry: bool = True, spec_text: str | None = None) -> None:
    (root / "installer").mkdir(parents=True, exist_ok=True)
    (root / "dist/XuanJiZi").mkdir(parents=True, exist_ok=True)
    (root / "dist/installer").mkdir(parents=True, exist_ok=True)
    (root / "api_server.py").write_text("app = 1\n", encoding="utf-8")
    (root / "installer/build_installer.py").write_text("", encoding="utf-8")
    (root / "app.spec").write_text(
        spec_text if spec_text is not None else
        "a = Analysis(['desktop_app.py'], datas=[])\n", encoding="utf-8")
    if with_entry:
        (root / "desktop_app.py").write_text("from api_server import app\n", encoding="utf-8")
    # e690 起现行安装器跟随 release-manifest 具名声明（不再有 mod.INSTALLER_RELS）
    inst_default = Path("dist/installer/Setup-default.exe")
    inst_noreg = Path("dist/installer/Setup-noreg.exe")
    for rel in (mod.PAYLOAD_REL, inst_default, inst_noreg):
        (root / rel).write_bytes(b"x")
    acc = root / mod.ACC_REL
    acc.mkdir(parents=True, exist_ok=True)
    (acc / "release-manifest.json").write_text(json.dumps(
        {"installer": {"path": inst_default.as_posix()},
         "test_variant": {"path": inst_noreg.as_posix()}}, ensure_ascii=False), encoding="utf-8")
    (root / "a.md").write_text("第一行\n这里含第二行文本片段\n", encoding="utf-8")
    (root / "b.md").write_text("\n" * 8 + "前段甲乙丙丁 中段 后段丁戊己庚\n", encoding="utf-8")


def test_check_flags_missing_desktop_entry(tmp_path, monkeypatch):
    _call(monkeypatch)
    _skeleton(tmp_path, with_entry=False)
    problems, _ = mod.check(tmp_path, _playbook(tmp_path))
    assert any("desktop_app.py" in p for p in problems)


def test_spec_entry_in_comment_does_not_count(tmp_path, monkeypatch):
    _call(monkeypatch)
    _skeleton(tmp_path, spec_text="# 入口曾经是 desktop_app.py\na = Analysis(['x.py'])\n")
    problems, _ = mod.check(tmp_path, _playbook(tmp_path))
    assert any("Analysis" in p for p in problems)


def test_entry_import_in_comment_does_not_count(tmp_path, monkeypatch):
    _call(monkeypatch)
    _skeleton(tmp_path)
    (tmp_path / "desktop_app.py").write_text("# from api_server import app\napp = 1\n", encoding="utf-8")
    problems, _ = mod.check(tmp_path, _playbook(tmp_path))
    assert any("api_server" in p for p in problems)


def test_help_nonzero_exit_fails_even_with_keywords(tmp_path, monkeypatch):
    _call(monkeypatch, rc=7, help_text="--variant {default,noreg,both} --build-id")
    _skeleton(tmp_path)
    problems, facts = mod.check(tmp_path, _playbook(tmp_path))
    assert facts["help_returncode"] == 7
    assert any("退出码 7" in p for p in problems)


def test_help_missing_named_choice_fails(tmp_path, monkeypatch):
    _call(monkeypatch, rc=0, help_text="--variant {default,noreg} --build-id")
    _skeleton(tmp_path)
    problems, _ = mod.check(tmp_path, _playbook(tmp_path))
    assert any("choices 缺 both" in p for p in problems)


def test_missing_declaration_is_a_problem(tmp_path, monkeypatch):
    _call(monkeypatch)
    _skeleton(tmp_path)
    problems, _ = mod.check(tmp_path, _playbook(tmp_path, extra=""))
    assert any("没有声明机器必核锚点清单" in p for p in problems)


def test_declared_anchor_that_is_not_parsed_fails(tmp_path, monkeypatch):
    _call(monkeypatch)
    _skeleton(tmp_path)
    extra = "<!-- machine-anchors: a.md:2, b.md:9, z.md:1 -->\n"
    problems, _ = mod.check(tmp_path, _playbook(tmp_path, extra=extra))
    assert any("z.md:1" in p and "未在表格里解析出来" in p for p in problems)


def test_undeclared_anchor_in_table_fails(tmp_path, monkeypatch):
    _call(monkeypatch)
    _skeleton(tmp_path)
    problems, _ = mod.check(tmp_path, _playbook(tmp_path, extra="<!-- machine-anchors: a.md:2 -->\n"))
    assert any("未声明" in p and "b.md:9" in p for p in problems)


def test_manual_item_is_reported_but_not_counted_as_checked(tmp_path, monkeypatch):
    _call(monkeypatch)
    _skeleton(tmp_path)
    problems, facts = mod.check(tmp_path, _playbook(tmp_path))
    assert problems == []
    assert facts["manual_items"] == ["c.md"]


def test_unparsed_candidate_row_fails(tmp_path, monkeypatch):
    _call(monkeypatch)
    _skeleton(tmp_path)
    body = ("| `a.md:2` | 「第二行文本片段」 |\n"
            "| `b.md:9` | 「前段甲乙丙丁…后段丁戊己庚」 |\n"
            "| `d.md:7` | 有行号但没引文 |\n")
    problems, _ = mod.check(tmp_path, _playbook(tmp_path, body=body))
    assert any("d.md:7" in p and "解析失败" in p for p in problems)


def test_real_repository_is_ready():
    playbook = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/r27-rebuild-playbook.md"
    problems, facts = mod.check(ROOT, playbook)
    assert problems == []
    assert facts["anchor_count"] == 2  # e420 撤销 status.md 机器锚点（运行台账改为指针）
    assert len(facts["declared_anchors"]) == 2
    assert facts["pyinstaller"]
    assert len(facts["artifacts"]) == 3
    assert facts["manual_items"]
