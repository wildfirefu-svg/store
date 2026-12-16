# r143 具名重建与 R-77 结案（2026-12-16，e719）

- **日期**：2026-12-16（Asia/Shanghai）
- **事项**：按用户 m12017「以具名授权重建 r143 载荷并纳入两份字体，关闭 R-77」，重建 `20261216r143` 载荷与双变体安装器，登记验证结果并关闭 R-77。
- **状态**：工程裁定（非最终人工验收）。

## 1. 触发与授权

- 2026-12-15（e718）已把两份 OFL 字体（`assets/fonts/xuanjizi-body.ttf`、`xuanjizi-header.ttf`，由 `C:\Windows\Fonts\NotoSansSC-VF.ttf` 实例化 wght 400/700、改名 XuanJiZi Sans）与 `LICENSE-NotoSansSC.txt`、README 置入源码并验证 `tests/test_report_to_pdf_v11.py` 18 passed；r142 载荷不含字体，R-77 保持 open。
- 授权文件：`docs/acceptance/software-delivery/r13-2026-10-22/2026-12-16-build-authorization-20261216r143.md`（5,252 B / `d65f3b2f…`），写明重建授权、执行范围、禁止范围与未决项。

## 2. 保全与构建

- 先整套保全 r142 至 `dist/preserved/r142-20261215/`（707 文件 / 127,856,640 B，逐件 sha256 校验 `ok=true`，副本 exe 与现行 dist 逐字节一致）。
- `check_build_preflight.py --build-id 20261216r143` PASS（0 issue），在 HEAD `300715d2`、工作树 0 脏下构建；`--verify-after` 源码指纹 PASS（HEAD 未变）。
- 新载荷：**710 文件 / 149,043,995 B**；`dist/XuanJiZi/XuanJiZi.exe` = `30697e5e1d6c4204c343161476daf2d3db4b8d1cacb3643e828dfe7fa9075a92` / 17,191,699 B；载荷内 `*.db-shm`/`*.db-wal`/`*.db-journal` 计数 0。相对 r142 保全副本新增 3 个文件：`_internal/assets/fonts/xuanjizi-body.ttf`、`_internal/assets/fonts/xuanjizi-header.ttf`、`_internal/assets/fonts/LICENSE-NotoSansSC.txt`（无其他增删）。
- 双安装器（每变体一次 iscc，freshness_ok=true）：
  - `dist/installer/XuanJiZi-Setup-0.1.0-20261216r143.exe` = `c2c60332ebf1971c9b92ba9ca8da65fda8cfa17b1250749f57c04d5997589a40` / 54,378,956 B；
  - `dist/installer/XuanJiZi-Setup-0.1.0-20261216r143-noreg.exe` = `6271dd506bc819474508f9f2ebbb6fd662e793bc6a806d618092cb80c206830f` / 54,378,957 B。

## 3. 身份重绑与门禁

- `dist/payload-inventory.json`：710 文件 / `b2047dd147c1edc461a5600cd9c97c4a0ee091857f84430d18bee91de84f48a2`。
- `release-manifest.json`：57,831 B / `d7f6d89b…`，`revision_history` 追加 `e719-r143`。
- `source-identity.json`：53 文件，`e4c733a1f9ec588e97ce7a75032e005e4c7a864a687221324a85554f9dd10efc`（源码未变，身份集文件数不变）。
- 身份清单切 v14：`evidence/e719-raw/identity-manifest-v14.json`（8,017 文件、deps 155、prompts 7、installers 2、lock 2994、tree `21e2fd5f271252d0658ff6a6176ad1c1a31501b65e3942ed0d30788136c09e07`、HEAD `300715d2`）；`scripts/check_identity_manifest.py` MANIFEST 切 v14。
- 单门：`verify_release_manifest.py` ALL PASS（0 failure / 0 warning）、`check_payload_freshness`、`check_source_identity`、`check_payload_modules`、`check_installer_identity`、`check_identity_manifest`、SSE 收据（`evidence/e719-raw/sse-stream.json`）均 PASS。

## 4. R-77 结案依据

- `clear_when`：确认 KaiTi/SimHei 子集嵌入在交付场景下的许可边界（或改用有明确再分发许可的字体），并把结论写进交付说明。
- 满足路径（后一支）：r143 载荷内已发布两份 OFL 1.1 随包字体 XuanJiZi Sans（正文/标题）与 `LICENSE-NotoSansSC.txt`（含上游版权与修改声明），`assets/fonts/README.md` 记录了来源与生成方法；`report_to_pdf.py` 在存在随包字体时优先使用并只嵌入 `XuanJiZiSans`/`XuanJiZiSansBold`；2026-12-15 回归 `tests/test_report_to_pdf_v11.py` 18 passed（含嵌入断言与 PDF 内无 SimHei/SimKai）。本结论写入 `delivery-package-checklist.md`、`docs/user/p11-packaging-checklist.md` 与 `quality-gates.md` Q8。R-77 由 e719 置 resolved。

## 5. 外备、边界与未决项

- 外备：`D:\XuanJiZi-Releases\20261216r143\` 7 件与 `SHA256SUMS.txt`（684 B / `74ed2c4d8a69ffd7cceabd67fc9d1fdc1188459ffa98b7c0c7eef48ce797d3cc`）逐件复算 7/7 一致，**不含 onedir 载荷**。
- 未做：r143 实机安装验证（r142 的实机链见 e717，只证明 r142 身份）；代码签名；干净 Windows（R-P11-1）；HKCU 卸载入口（R-P11-4）；W-18 受信渠道二选一。均未在本批宣称完成。
- 本批**未提交未推送**（提交与推送须用户明示）。
