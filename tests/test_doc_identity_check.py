from __future__ import annotations

import hashlib
import json
from pathlib import Path

from scripts.check_doc_identity import check, load_required, main


def _exe(root: Path, rel: str, payload: bytes) -> tuple[int, str]:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    return len(payload), hashlib.sha256(payload).hexdigest()


def _manifest(root: Path, products: list[tuple[str, int, str]]) -> Path:
    bundle_path, bundle_bytes, bundle_sha = products[0]
    inst_path, inst_bytes, inst_sha = products[1]
    variant_path, variant_bytes, variant_sha = products[2]
    data = {
        "bundle": {"exe": bundle_path, "exe_bytes": bundle_bytes, "exe_sha256": bundle_sha},
        "installer": {
            "path": inst_path, "bytes": inst_bytes, "sha256": inst_sha,
            "test_variant": {"path": variant_path, "bytes": variant_bytes, "sha256": variant_sha},
        },
    }
    path = root / "release-manifest.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def _doc(root: Path, body: str) -> Path:
    doc = root / "doc.md"
    doc.write_text(body, encoding="utf-8")
    return doc


def _fixture(root: Path) -> tuple[Path, Path, list[tuple[str, int, str]]]:
    products = [
        ("dist/App.exe", *_exe(root, "dist/App.exe", b"payload")),
        ("dist/installer/Setup.exe", *_exe(root, "dist/installer/Setup.exe", b"installer")),
        ("dist/installer/Setup-noreg.exe", *_exe(root, "dist/installer/Setup-noreg.exe", b"noreg")),
    ]
    return _manifest(root, products), root, products


def _current_body(products: list[tuple[str, int, str]], extra: str = "") -> str:
    rows = "\n".join(f"| `{p}` | {n:,} | `{s}` | ok |" for p, n, s in products)
    return f"## 1. 现行产物\n\n| 产物 | 大小 (B) | sha256 | 说明 |\n|---|---|---|---|\n{rows}{extra}\n"


def test_current_table_covering_all_required_passes(tmp_path: Path) -> None:
    manifest, root, products = _fixture(tmp_path)
    doc = _doc(root, _current_body(products))
    assert main(["--manifest", str(manifest), "--docs", str(doc), "--root", str(root)]) == 0


def test_malformed_hash_on_second_row_fails(tmp_path: Path) -> None:
    manifest, root, products = _fixture(tmp_path)
    good = _current_body(products)
    broken = good + f"| `dist/App.exe` | 7 | `{'a' * 63}` | 63 位 |\n"
    doc = _doc(root, broken)
    report = check([doc], root, load_required(manifest))
    assert any("哈希格式无效" in p for p in report["problems"])
    assert main(["--manifest", str(manifest), "--docs", str(doc), "--root", str(root)]) == 1


def test_current_excerpt_hash_fails_even_with_history_ok(tmp_path: Path) -> None:
    manifest, root, products = _fixture(tmp_path)
    body = "## 历史产物（仅存档）\n\n| 产物 | 大小 (B) | sha256 |\n|---|---|---|\n"
    body += f"| `dist/App.exe` | {products[0][1]} | `{products[0][2]}` |\n"
    body += "## 2. 现行产物\n\n| 产物 | 大小 (B) | sha256 |\n|---|---|---|\n"
    body += f"| `dist/App.exe` | 62,011,457 | `491734fa…` |\n"
    doc = _doc(root, body)
    report = check([doc], root, load_required(manifest))
    assert any("只能用完整 SHA-256" in p for p in report["problems"])


def test_declared_path_missing_is_not_replaced_by_same_basename(tmp_path: Path) -> None:
    manifest, root, products = _fixture(tmp_path)
    size, digest = _exe(root, "dist/archive/App.exe", b"payload")
    body = "## 现行产物\n\n| 产物 | 大小 (B) | sha256 |\n|---|---|---|\n"
    body += f"| `dist/missing/App.exe` | {size} | `{digest}` |\n"
    doc = _doc(root, body)
    report = check([doc], root, load_required(manifest))
    assert any("声明路径不存在" in p for p in report["problems"])
    assert main(["--manifest", str(manifest), "--docs", str(doc), "--root", str(root)]) == 1


def test_ambiguous_bare_name_is_rejected(tmp_path: Path) -> None:
    manifest, root, products = _fixture(tmp_path)
    size, digest = _exe(root, "dist/other/Setup.exe", b"different")
    body = "## 现行产物\n\n| 产物 | 大小 (B) | sha256 |\n|---|---|---|\n"
    body += f"| `Setup.exe` | {size} | `{digest}` |\n"
    doc = _doc(root, body)
    report = check([doc], root, load_required(manifest))
    assert any("多义" in p for p in report["problems"])
    assert main(["--manifest", str(manifest), "--docs", str(doc), "--root", str(root)]) == 1


def test_current_table_missing_required_product_fails(tmp_path: Path) -> None:
    manifest, root, products = _fixture(tmp_path)
    doc = _doc(root, _current_body(products[:2]))
    report = check([doc], root, load_required(manifest))
    assert any("现行产物表缺 1 项" in p for p in report["problems"])


def test_historical_excerpt_is_counted_not_verified(tmp_path: Path) -> None:
    manifest, root, products = _fixture(tmp_path)
    body = "## 历史产物（仅存档，不得分发）\n\n| 产物 | 大小 (B) | sha256 |\n|---|---|---|\n"
    body += f"| `dist/App.exe` | {products[0][1]} | `{products[0][2]}` |\n"
    body += "| `dist/old/Old.exe` | 68,917,252 | `9d0300e2…` | INVALID_DO_NOT_SHIP |\n"
    doc = _doc(root, body)
    report = check([doc], root, load_required(manifest))
    assert report["problems"] == []
    assert len(report["verified"]) == 1 and len(report["skipped"]) == 1


def test_invalid_size_format_fails(tmp_path: Path) -> None:
    manifest, root, products = _fixture(tmp_path)
    body = _current_body(products) + "| `dist/App.exe` | 89 MB | `9d0300e2…` | 单位写法 |\n"
    doc = _doc(root, body)
    report = check([doc], root, load_required(manifest))
    assert any("大小格式无效" in p for p in report["problems"])


def test_uppercase_hash_is_accepted(tmp_path: Path) -> None:
    manifest, root, products = _fixture(tmp_path)
    rows = "\n".join(f"| `{p}` | {n:,} | `{s.upper()}` | ok |" for p, n, s in products)
    doc = _doc(root, f"## 现行产物\n\n| 产物 | 大小 (B) | sha256 |\n|---|---|---|\n{rows}\n")
    report = check([doc], root, load_required(manifest))
    assert report["problems"] == []


def test_missing_manifest_fails(tmp_path: Path) -> None:
    doc = _doc(tmp_path, "## 现行产物\n")
    assert main(["--manifest", str(tmp_path / "nope.json"), "--docs", str(doc),
                 "--root", str(tmp_path)]) == 1


def test_no_rows_is_a_failure(tmp_path: Path) -> None:
    manifest, root, _ = _fixture(tmp_path)
    doc = _doc(root, "## 现行产物\n\n没有表格。\n")
    assert main(["--manifest", str(manifest), "--docs", str(doc), "--root", str(root)]) == 1
