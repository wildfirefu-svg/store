# 用户裁定：R-42 采用 junction 等价写法（2026-11-23，Round 202）

- 裁定方：用户（本会话直接确认）
- 记录方：执行方
- 生效范围：仅 R-42 这一条测试的链接方式

## 1. 裁定事项

e495 实测把 R-42 的卡点定位到具体判据后，给出三选一： (a) 开启开发者模式；(b) 授予 `SeCreateSymbolicLinkPrivilege`；(c) 经裁定把该用例改用 junction 等不依赖特权的等价写法。

用户选择 **(c)**：批准把 `tests/test_f_completion_matrix.py::test_resolved_outside_tests_rejected` 的链接方式改为 junction 等价注入写法，不改任何系统级配置。

## 2. 执行边界

- 只改 `tests/test_f_completion_matrix.py` 这一条用例：有符号链接特权时仍走 `os.symlink`；无特权时（本机实测 `WinError 1314`）退化为目录 junction，解析后同样落在 `tests/` 之外，命中的仍是 `scripts/check_f_completion_matrix.py:113` 那条 realpath 拒绝分支。
- 不改系统配置、不改安全设置、不申请任何权限。
- 守卫逻辑本身（`scripts/check_f_completion_matrix.py`）一行不改；本裁定只改变用例制造「逃逸路径」的手段。
- 该用例此后每轮真实执行，不允许再用 `pytest.skip` 掩盖。

## 3. 未授权

- R-27、R-28（E 类剩余两项）
- A 提交/推送、B USD 8 付费批、C 再冻结 + R-18、D Q2 范围、F r126→r128 发布身份
- 任何系统级权限或开发者模式变更

## 4. 完成判据

`pytest tests/test_f_completion_matrix.py::test_resolved_outside_tests_rejected -rs` 通过且**不跳过**；R-42 以 `resolved_by=["e496"]` 关闭；runbook 记录做法；电池 `RESULT: PASS`。整体仍 NOT_ACCEPTED。
