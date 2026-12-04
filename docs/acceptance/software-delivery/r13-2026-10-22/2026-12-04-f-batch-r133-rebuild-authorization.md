# F 批重建授权：20261203r133（树静默后重建）

- **日期**：2026-12-04
- **事项**：r132 构建（2026-12-03 20:24–20:28）之后工作树被外部会话继续改写，r132 载荷早于运行时源码；用户裁定「等树静默再重建」。
- **用户原话（m06793）**：「等树静默再重建」
- **来源**：对话记录 m06793（承接 m06371「F 批：按工作树引擎交付，授权重建并补齐 dist」）。本文件是该次授权的可引用载体（`check_build_preflight.py --authorization-ref` 需要 root 内一份写明 build-id 的文件）。

## 1. 结论

1. 交付身份从 **20261203r132** 迁移到本次构建 **20261203r133**：r132 的载荷、安装器、清单身份降为历史，不作为交付对象。
2. 授权范围：重建 `dist/XuanJiZi/` 载荷、构建 default 与 noreg 两个 r133 安装器、按新字节重登身份（`release-manifest.json`、身份清单、相关门禁的现行身份常量）。
3. 一次性构建额度：`20261203r133` 这一 build-id 只消费一次；失败即停、保留现场、不自动重试、不换名续跑。

## 2. 依据

- 树静默事实（2026-12-04 12:09 实测，`git status` 与逐文件 mtime 全盘扫描 16,157 个文件）：最新改动为 2026-12-03 22:10:30（本会话自己的证据文件），外部写入止于 22:04；此后 **50,278 秒（≈13.96 h）无任何文件改动**。
- r132 载荷构建于 20:24:25，而 `knowledge-base/classic_supply_identity.py`（v4 重写，未跟踪）改于 21:55:54、`tests/test_classic_supply_identity.py` 改于 22:04:24，且 `api_server.py:2079` / `api_server.py:2105` 直接 `import classic_supply_identity` → `verify_release_manifest.py` 的 R-16 载荷新鲜度判据失败。
- 同 build-id 重建被 `check_build_preflight.py` 的「禁止同身份覆盖」拦住（r132 身份已被清单登记），故必须新取 build-id。

## 3. 执行范围（允许）

- 保全现存 r132 载荷到 `dist/preserved/r132-20261203/`（733 文件全量副本 + 逐文件清单 + 哈希），使其满足 `check_build_preflight.py` 的「可复原完整保全」判据。
- `python -m PyInstaller -y --workpath build/r133 app.spec`，build-id `20261203r133`。
- `python installer/build_installer.py --version 0.1.0 --build-id 20261203r133 --variant both`。
- 构建后判据：`check_build_preflight.py`、`verify_release_manifest.py`、`check_installer_identity.py`、`check_rebuild_readiness.py`、`check_doc_identity.py`、`check_identity_manifest.py`、`frozen_battery.py`（对 r133 载荷）。
- 重登身份：`release-manifest.json` 的 `installer` / `bundle` 块追加 r133 修订并保留 r132 历史块；`scripts/check_build_preflight.py` 的 `CURRENT_BUILD_ID` 同步为 `20261203r132`。
- 同步「重建后要改」的文档锚点与 e691 证据登记。

## 4. 禁止范围

- 不 `--allow-rebuild`、不 `--clean`、不覆盖同名 build-id。
- 不提交、不推送、不打 tag、不发布（提交授权须另有一次明示）。
- 不删除 `dist/` 其它历史件；不修改受保护数据产物；不写用户文档中与本次无关的内容。
- 不把「构建成功」表述为「发布完成」或「验收通过」。

## 5. 已知缺口（构建不消除，须在证据中如实登记）

- r126 两安装器与 r131 `_internal/` 永久缺失（R-86）；保全只能覆盖现存字节。
- 干净 Windows 未验证（R-P11-1）；本机标准变体仍受 HKCU 卸载键限制（R-P11-4）。
- 未签名；`docs/user/data-and-privacy.md` 的 3 条台账差异不在本授权内。
- 外部写入来源未查明（R-89 resolution 只登记结果）。

## 6. 下一步

保全 → 预检 → 构建 → 双安装器 → 四条判据 → 重登身份 → 整电池 → e691 证据 → 回报用户。
