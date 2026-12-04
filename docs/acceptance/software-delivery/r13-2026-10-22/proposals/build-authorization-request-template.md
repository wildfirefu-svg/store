# 构建授权申请书（模板，未生效）

> 本文件是**模板**，不是授权。它故意不含任何具体 build-id，因此
> `scripts/check_build_preflight.py --authorization-ref` 指向它时必须 FAIL。
> 只有由有权人（项目所有人 / Codex 裁定）填写并签署的副本，才可作授权使用。

## 1. 申请内容

- 构建对象：`dist/XuanJiZi` 将被 PyInstaller 覆盖重建
- 拟用 build-id：`<BUILD_ID>`（示例形式：`YYYYMMDD rNNN`，与 `installer/build_installer.py --build-id` 一致）
- 拟用版本号：`<APP_VERSION>`（与 `.iss` 的 `AppVersion` 一致）
- 源码口径：`<工作树未提交改动 / 指定提交>`；对照 `submission-plan-20261128.md` 的分组
- 输出目录处理：覆盖 `dist/XuanJiZi`（已有可复原保全副本 `dist/preserved/r128-current-20261128/`，5679 文件 / 874,528,108 B，`verification.ok=true`）
- workpath：`build/<BUILD_ID>`（须事前不存在）

## 2. 授权成立需要写明的三件事

1. **build-id 原文**（preflight 逐字检查该字符串）
2. **授权人身份**与日期（谁批准的这次覆盖）
3. **授权范围**：只允许这一次构建；不含提交、推送、签名、发布身份切换

## 3. 使用的后果

- 构建成功 → 得到新载荷；其身份（exe sha256）须与实际产物核对后写入回执
- 构建失败 → 按 `dist/preserved/r127-failed-20261117/` 的先例保全失败现场，不改写历史
- 构建不可重复：`dist/` 里被覆盖的字节只能从保全副本恢复（e593 已实测副本可启动）

## 4. 落盘位置

`docs/acceptance/software-delivery/r13-2026-10-22/authorizations/<BUILD_ID>.md`

填写后调用：

```
.venv\Scripts\python.exe scripts/check_build_preflight.py \
  --build-id <BUILD_ID> --workpath build/<BUILD_ID> \
  --authorization-ref docs/acceptance/software-delivery/r13-2026-10-22/authorizations/<BUILD_ID>.md
```
