# r144 具名重建（应用图标入载荷）（2026-12-16，e721）

- **日期**：2026-12-16（Asia/Shanghai）
- **事项**：按用户 m12604「交推送 r143 + 本轮图标并重建 r144」，重建 `20261216r144` 载荷与双变体安装器，把应用图标纳入交付，并登记验证结果。
- **状态**：工程裁定（非最终人工验收）。

## 1. 触发与授权

- 2026-12-16 提交 `6ef1790b`（feat(ui) 应用图标：`static/icons/xuanjizi.ico` 98,477 B、`static/icons/icon-192.png` 41,022 B，并接入 `app.spec`、`desktop_app.py`、`installer/xuanjizi.iss`、`templates/card.html`、`templates/index.html`、`static/clients.html`、`tests/test_frontend_assets.py`）后，r143 载荷（710 文件）不含图标；`check_source_identity` 报 5 issue、`check_payload_freshness` 报 1 issue（`desktop_app.py` 晚于载荷）。
- 授权文件：`docs/acceptance/software-delivery/r13-2026-10-22/2026-12-16-build-authorization-20261216r144.md`，写明重建授权（用户 m12604）、执行范围、禁止范围与未决项。

## 2. 保全与构建

- 先整套保全 r143 至 `dist/preserved/r143-20261216/`（710 文件 / 149,043,995 B，逐件 sha256 校验 `ok=true`，副本 exe `30697e5e…` 与当前 dist 逐字节一致，RELEASE_MANIFEST.txt 4,656 B / `acea0101…`）。
- `check_build_preflight.py --build-id 20261216r144` PASS（0 issue），在 HEAD `f793b482`、工作树 0 脏下构建；`--verify-after` 源码指纹 PASS（HEAD 未变）。
- 新载荷：**712 文件 / 149,221,542 B**；`dist/XuanJiZi/XuanJiZi.exe` = `32310571faec3cba13700a2f3421080a151a87d4817e44a251794ae2b59defec` / 17,229,204 B；载荷内 `*.db-shm`/`*.db-wal`/`*.db-journal` 计数 0。相对 r143 保全副本新增 2 个文件：`_internal/static/icons/xuanjizi.ico`、`_internal/static/icons/icon-192.png`（无其他增删）。
- 双安装器（每变体一次 iscc，freshness_ok=true）：
  - `dist/installer/XuanJiZi-Setup-0.1.0-20261216r144.exe` = `59f051a77d5de060f76e4910019bca87c515c3e9fe94d463923d187decb15d13` / 54,701,567 B；
  - `dist/installer/XuanJiZi-Setup-0.1.0-20261216r144-noreg.exe` = `1e7c1dddcb3752906ddcb0edc98a0f23d1b6ea10cfc51abaa3f97a975ecd651f` / 54,701,565 B。

## 3. 身份重绑与门禁

- `dist/payload-inventory.json`：712 文件 / `7a08e5d232f177b2a9cd742482f6314d52ead7653133c6061dfd908a8c41875a`。
- `release-manifest.json`：61,441 B / `81630686…`，`revision_history` 追加 `e721-r144`。
- `source-identity.json`：53 文件（不变），`d56e42fb2cf6d142d7fa4ae7be494c2d80f822693dcaaddcc2643109c7218020`（图标提交后重录）。
- 身份清单切 v15：`evidence/e721-raw/identity-manifest-v15.json`（8,025 文件、deps 155、prompts 7、installers 2、lock 2994、tree `1181df04341d9bc0e4e9bb76679900a582d304ede22ceed1483f4c37316c3bde`、HEAD `f793b482`）；`scripts/check_identity_manifest.py` MANIFEST 切 v15。
- 单门：`verify_release_manifest.py` ALL PASS（0 failure / 0 warning）、`check_payload_freshness`、`check_source_identity`、`check_payload_modules`、`check_installer_identity`、`check_identity_manifest`、`check_preserved_payloads` 均 PASS。

## 4. 外备、边界与未决项

- 外备：`D:\XuanJiZi-Releases\20261216r144\` 7 件与 `SHA256SUMS.txt`（684 B / `20479ccc59f918bee155da81b96ec750226ae5cdac2ca6131e86f16c8080914a`）逐件复算 7/7 一致，**不含 onedir 载荷**。
- 未做：r144 实机安装验证（r143 的实机链见 e720，只证明 r143 身份）；代码签名；干净 Windows（R-P11-1）；HKCU 卸载入口（R-P11-4）；W-18 受信渠道二选一。R-77 字体沿用 r143 的两份 OFL 字体与许可（e719 结案）。
- 本批**未提交未推送**（提交与推送须用户明示）。
