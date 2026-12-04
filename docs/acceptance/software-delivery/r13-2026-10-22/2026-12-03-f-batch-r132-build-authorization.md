# F 批构建授权：20261203r132（按工作树引擎交付）

- **日期**：2026-12-03
- **事项**：用户就「整体交付面」快照给出 F 批裁定，授权按工作树引擎重建载荷并补齐 `dist/`。
- **用户原话（m06371）**：「F 批：按工作树引擎交付，授权重建并补齐 dist」
- **来源**：对话记录 m06371；本文件是该次授权的可引用载体（`check_build_preflight.py --authorization-ref` 需要 root 内一份写明 build-id 的文件）。

## 1. 结论

1. 交付身份从 **r126（20261105r126）** 迁移到本次构建 **20261203r132**：载荷 = 当前工作树源码（含节气修复），不再以 HEAD 或 r126 字节为交付对象。
2. 授权范围：重建 `dist/XuanJiZi/` 载荷、构建 default 与 noreg 两个 r132 安装器、按新字节重登身份（`release-manifest.json`、`source-identity.json`、相关门禁的现行身份常量）。
3. 一次性构建额度：`20261203r132` 这一 build-id 只消费一次；失败即停、保留现场、不自动重试、不换名续跑。

## 2. 依据

- 用户此前明确否决「按 HEAD 交付」的前提：HEAD 的节气近似公式实测平均偏差 22.1 h，工作树已有修复。
- R-86：`dist/` 在 2026-12 初被清空，r126 两安装器与 r131 `_internal` 已不可复原；仅 3 件原字节被找回（r126 载荷 exe、r131-noreg 安装器、r131 载荷 exe）。继续按 r126 身份交付已无物可交付。
- 用户本次指令即「按工作树引擎交付，授权重建并补齐 dist」，是 `r27-rebuild-playbook.md` 所要求的新具名构建授权。

## 3. 执行范围（允许）

- 保全现存 `dist/XuanJiZi/XuanJiZi.exe` 到 `dist/preserved/r131-20261203/`（逐文件清单 + 哈希）。
- `python -m PyInstaller -y --workpath build/r132 app.spec`，build-id `20261203r132`。
- `python installer/build_installer.py --version 0.1.0 --build-id 20261203r132 --variant default` 与 `--variant noreg`。
- 构建后判据：`verify_payload_auth_fix.py`、`verify_release_candidate.py`、`check_installer_identity.py`。
- 重登身份：`release-manifest.json` 的 `installer` / `bundle` 块追加 r132 修订并保留 r126 历史块；`source-identity.json` 按现工作树重算。
- 同步「重建后要改」的文档锚点（playbook §6 列表），并登记 e690 证据。

## 4. 禁止范围

- 不 `--allow-rebuild`、不 `--clean`、不覆盖同名 build-id。
- 不提交、不推送、不打 tag、不发布（提交授权须另有一次明示）。
- 不删除 `dist/` 其它历史件；不修改受保护数据产物；不写用户文档中与本次无关的内容。
- 不把「构建成功」表述为「发布完成」或「验收通过」。

## 5. 已知缺口（构建不消除，须在证据中如实登记）

- r126 两安装器与 r131 `_internal/` 永久缺失（R-86）；保全只能覆盖现存字节。
- 干净 Windows 未验证（R-P11-1）；本机标准变体仍受 HKCU 卸载键限制（R-P11-4）。
- 未签名；`data-and-privacy.md` 的 3 条台账差异不在本授权内。

## 6. 下一步

构建 → 四条判据 → 重登身份 → 整电池 → e690 证据 → 回报用户；之后按用户决定是否进入提交（A 项）与再冻结（C 项）。
