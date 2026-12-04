# P11 重建运行手册（T8 批准后执行）

- 建档：2026-11-02（Round 193，e251）。目的：把「运行时源码变了 → 交付载荷/安装器重建 → 身份重新绑定 → 门禁复跑」固定成一条可重复执行、可留证的序列，避免再次出现 Round 124 那样「建了 r124 但 manifest 四个重复字段没跟着改」（e250）或新鲜度门禁被绕过（R-16/e246）。
- 状态：**本手册是待执行流程，不是已执行记录**。当前重建未获授权（T8：A 立即重建 / B 等 T1/T2/T5 后一次重建 / C 暂不重建），执行前必须确认 T8 已批准且没有待落地的运行时修复。

## 0. 前置检查（一条不过就停）

1. T8 已批准，且裁定文件写明了本次重建对应的产品改动范围。
2. 没有已知待落的运行时修复（T1/T2/T5 若已批准先落地，再一次重建）。
3. `git status --porcelain` 已记录；本流程**不** commit / 不 push / 不 stash / 不 clean。
4. `python -c "import PyInstaller"` 可用；`iscc` 路径与 `release-manifest.json.installer.iscc` 一致。

## 1. 构建载荷

```powershell
python -m PyInstaller app.spec --noconfirm
```

记录三项并写入证据：`dist/XuanJiZi/XuanJiZi.exe` 的 sha256、bytes、mtime（mtime 是新鲜度门禁的比较基准）。

## 2. 构建安装器（标准 + noreg）

```powershell
python installer/build_installer.py --version 0.1.0 --build-id <YYYYMMDD>r<n>
```

产物：`dist/installer/XuanJiZi-Setup-<version>-<build-id>.exe` 与 `-noreg.exe`。记录两者 sha256/bytes/build_id。标准变体是否签名保持 `signed=false`。

## 3. 重新绑定 release-manifest.json

必须同步以下**全部**字段（这是 e250 的教训：漏改重复字段会让同一文件自相矛盾）：

| 位置 | 字段 |
|---|---|
| `bundle` | `exe_sha256`、`exe_bytes`、`built_at` |
| `installer` | `path`、`sha256`、`bytes`、`build_id`、`payload_exe` |
| `installer`（重复字段） | `payload_exe_sha256`、`payload_exe_bytes` |
| `installer.test_variant` | `path`、`sha256`、`bytes`、`build_id` |
| `installer`（重复字段） | `test_variant_sha256`、`test_variant_bytes` |
| `installer.noreg_variant` | 若不重建则标注 `_note` 为历史变体，不冒充当前 |
| `installer_note` | 写清本次重建触发原因与仍未验证项 |
| `revision_history` | 追加一条：round、at、reason、before/after 哈希、not_proved |

一致性自检（任一条不成立即停）：

```powershell
python -c "import json,hashlib,pathlib;m=json.load(open('docs/acceptance/software-delivery/r13-2026-10-22/release-manifest.json',encoding='utf-8'));b=hashlib.sha256(pathlib.Path('dist/XuanJiZi/XuanJiZi.exe').read_bytes()).hexdigest();print(m['bundle']['exe_sha256']==b, m['installer']['payload_exe_sha256']==b, m['installer']['test_variant_sha256']==m['installer']['test_variant']['sha256'])"
```

## 4. 门禁复跑（全部留日志）

```powershell
python scripts/verify_release_manifest.py          # 必须 0 FAIL；新鲜度项必过
python installer/frozen_battery.py                 # 冻结电池，期望 11/11
python scripts/verify_chart_acceptance.py          # 命盘验收，期望 ALL PASS
python scripts/verify_smoke.py                     # 聚焦 smoke
python -m pytest tests/ -m e2e -q -p no:cacheprovider   # 浏览器主流程 7/7
```

自 e252 起，`verify_release_manifest.py` 会校验清单内的重复声明：`installer.payload_exe_sha256/bytes` 必须等于磁盘载荷实测，`installer.test_variant_sha256/bytes` 必须等于 `installer.test_variant`，变体文件存在时还要与文件实测一致 —— 第 3 步漏改任一字段，这里就会 FAIL（e250 事故的回归护栏）。

安装循环（noreg 变体，隔离端口、临时安装目录）：

```powershell
# 静默安装 → health ok → 静默卸载 → rc0 且目录清空；%LOCALAPPDATA%\XuanJiZi\bazi_data.db sha256 前后一致
```

标准变体在本机受管会话会因 HKCU 拒绝（`RegCreateKeyEx` 5）回滚，属 R-P11-4，不是缺陷；不要为了让标准变体过而改安全设置。

## 5. 留证与登记

1. 新证据 JSON：构建命令、三项哈希、门禁逐项结果、安装循环四项检查、not_proved。
2. 日志原件放 `evidence/eNNN-raw/`。
3. `evidence-index.json` 追加条目；本次改动的 `release-manifest.json`、`quality-gates.md`、`goal-11-deliverable-matrix.md` 若已被旧证据引用，按约定追加 `revisions`（`sha256_previous/current`、`registered_by`、`round`、`at`、`reason`）。
4. `python scripts/check_ledger_consistency.py` 必须 `RESULT: PASS`。
5. `status.md` / `decisions.md` 各追加一段，写清「本次重建绑定的版本、复跑了什么、跳过了什么、为什么」。

## 6. 不得宣称

- 干净 Windows 安装形态（R-P11-1）——本机重建不等于干净机验证。
- 代码签名——`signed=false` 时必须在矩阵里继续写「无签名」。
- 标准变体 HKCU 卸载入口（R-P11-4）——本机受限环境不构成通过证据。
- 「全部完成」——重建只恢复交付身份的新鲜度，不改变 T1–T8 未裁定的其它阻断。

## 7. 执行记录（2026-11-03，r125，e304）—— 本手册已被实际执行一次

授权依据：`2026-11-03-codex-r193-t12-lock-adjudication.md` §T8（T12 运行时修复纳入同一候选；满足有界构建/双变体/验证前提后不再重复申请同范围时点裁定）。前置：e277（边界/双变体/安装驱动）、e302（T12）。

| 步骤 | 实际命令/事实 | 结果 |
|---|---|---|
| 1 载荷 | `./.venv/Scripts/python.exe -m PyInstaller app.spec --noconfirm` | exit 0，74s，`dist/XuanJiZi` 重建 |
| 2 安装器 | `PATH=<scoop shims> python installer/build_installer.py --version 0.1.0 --build-id 20261103r125 --variant both` | exit 0；default `686577c9…`/89,652,374 B；noreg `0bfede46…`/89,652,376 B；iscc = scoop shim Inno Setup 7.1.0 |
| 3 重绑 | 磁盘实测：载荷 `1dd9cdd2…`/62,013,149 B（17:55:33） | acceptance `release-manifest.json` 全字段重绑 + revision_history 追加 |
| 4 门禁 | `verify_release_manifest.py` | **ALL PASS（0 warning）**，R-16 关闭 |
| 4 电池 | `installer/frozen_battery.py` | **11/11 PASS**（两次一致） |
| 4 命盘/烟测/e2e | chart_acceptance / verify_smoke / `pytest -m e2e` | ALL PASS / verified / 7 passed |
| 4 安装循环 | `install_driver.py --setup …-noreg.exe --expect-regkey no` | **install 0 → 校验 → 无卸载键 → uninstall 0 → 回滚干净** |
| 4 标准变体 | `install_driver.py --setup …r125.exe --expect-regkey yes` | **exit 4**（HKCU 拒绝，R-P11-4 复现；自动回滚、无残留） |
| 5 留证 | e304 + `e304-raw/*`（构建/门禁/电池/命盘/smoke/e2e/安装日志） | entries=300、checker PASS |

过程中修掉两个环境/工具根因（都不改产品行为）：①`install_driver.py` 的系统 `%TEMP%` 不可写 → Inno 解包失败并以 exit 1 静默中止，现回落到仓库 `.tmp/installer_tmp`（+2 用例）；②`frozen_battery.py` 残留载荷进程污染后续安装循环，现 `wait` 后按 `ExecutablePath` 精确清理。

未做/未证明（与 §6 一致）：干净 Windows、签名、标准变体 Add/Remove、真人试用、独立审核。
