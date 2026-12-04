"""R-33 离线复现：Windows 目录改名偶发 WinError 5 的有界重试与失败留现场。

真实事故形态：`build_and_publish_snapshot` 里 `os.replace(staging, target)` 在
目录成员仍被别的进程持有句柄时抛 `PermissionError`/WinError 5，单次调用即失败，
但紧接着单独重跑同一文件 14 passed —— 说明是瞬态锁，不是数据问题。
"""
from __future__ import annotations

import hashlib
import os

import pytest

from scripts import fetch_sanming_chapters as mod
from scripts.fetch_sanming_chapters import ChapterEntry, build_and_publish_snapshot

# 打桩前的真实替换函数：替身若不走 raise 分支，必须落回真实行为，
# 否则「未命中暂存目录」的调用会被静默短路（e487 修 F821 时补上）。
real_replace = mod.os.replace


def _records_for(entries):
    text, body = "T", b"B"
    return [
        {
            "chapter_index": e.index,
            "title": e.title,
            "url": e.url,
            "response_body_sha256": hashlib.sha256(body).hexdigest(),
            "extracted_text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "extractor_sha256": "x" * 64,
            "normalized_page_title": e.title,
            "response_body_status": "archived",
            "provenance_level": "full",
            "encoding": "utf-8",
            "extracted_text": text,
            "response_body": body,
            "ok": True,
        }
        for e in entries
    ]


ENTRIES = [ChapterEntry(81, "卷六·论命", "u1")]


def _publish(tmp_path):
    return build_and_publish_snapshot(
        ENTRIES,
        tmp_path / "formal",
        records_factory=_records_for,
        archive_root=tmp_path / "store",
    )


def test_transient_permission_error_is_retried(tmp_path, monkeypatch):
    real_replace = os.replace
    calls = {"dir": 0}

    def flaky(src, dst):
        src_s, dst_s = str(src), str(dst)
        if src_s.endswith(".staging") and os.sep + "source_snapshots" + os.sep in dst_s:
            calls["dir"] += 1
            if calls["dir"] <= 2:
                raise PermissionError(13, "Access is denied", src_s)
        return real_replace(src, dst)

    monkeypatch.setattr(mod.os, "replace", flaky)

    assert _publish(tmp_path) is True
    assert calls["dir"] == 3, "前两次瞬态失败后必须重试成功"
    assert (tmp_path / "formal" / "active_source_snapshot.json").exists()
    assert not (tmp_path / "formal" / ".staging").exists(), "成功后不得残留 staging"


def test_exhausted_retries_preserve_failure_site_and_raise(tmp_path, monkeypatch):
    def always_locked(src, dst):
        if str(src).endswith(".staging"):
            raise PermissionError(13, "Access is denied", str(src))
        return real_replace(src, dst)

    monkeypatch.setattr(mod.os, "replace", always_locked)
    with pytest.raises(PermissionError, match="failure site preserved"):
        _publish(tmp_path)

    staging = tmp_path / "formal" / ".staging"
    assert staging.is_dir(), "重试耗尽不得清理现场（否则无法事后判断卡在哪个成员）"
    assert (staging / "extracted").is_dir()
    snapshots = tmp_path / "formal" / "source_snapshots"
    assert list(snapshots.iterdir()) == [], "未发布成功就不得出现快照目录"


def test_attempts_and_delay_are_bounded(tmp_path, monkeypatch):
    sleeps = []
    monkeypatch.setattr(mod.time, "sleep", lambda s: sleeps.append(s))

    def always_locked(src, dst):
        raise PermissionError(13, "Access is denied", str(src))

    monkeypatch.setattr(mod.os, "replace", always_locked)
    with pytest.raises(PermissionError):
        mod._publish_dir(tmp_path / "a", tmp_path / "b", attempts=4, delay=0.01)

    assert len(sleeps) == 3, "attempts 次尝试之间只睡 attempts-1 次"
    assert sleeps == [0.01, 0.02, 0.03], "退避必须递增，不能用固定间隔空转"
