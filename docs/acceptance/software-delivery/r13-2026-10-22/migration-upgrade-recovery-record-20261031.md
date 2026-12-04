# 迁移 / 升级 / 备份恢复记录（2026-10-31）

goal §11 要求交付「迁移/升级/备份恢复记录」。本文把**已实测**的部分与**未验证**的部分分开写，便于审核方按条核对。相关机器证据见各节引用。

---

## 1. 数据落在哪里

| 内容 | 位置 | 依据 |
|---|---|---|
| 用户库（命盘/档案/聊天/报告） | `%LOCALAPPDATA%\XuanJiZi\bazi_data.db`（其他平台 `~/.local/share/XuanJiZi/`） | `user_data.py:21-29` |
| 服务端备份 | `%LOCALAPPDATA%\XuanJiZi\backups\bazi-backup-<时间戳>.db` | `api_server.py:665-704` |
| 临时产物（PDF、图表） | `%LOCALAPPDATA%\XuanJiZi\tmp\`，**不写安装目录** | `user_data.py:35-39` |
| 打包资源释放目录 | `%LOCALAPPDATA%\XuanJiZi\<资源子目录>` | `user_data.py:11`、`RESOURCE_SUBDIRS` |
| 显式覆盖 | `BAZI_DB_PATH` 优先于默认路径 | `user_data.py` 模块 docstring |

安装目录只读：升级/卸载不影响用户库，卸载后用户库与备份保留（下节实测）。

---

## 2. 库结构演进与迁移（自动，无手工步骤）

- 新增列走启动期自动补齐：`data_store._ensure_columns` 在 `PRAGMA table_info` 判定缺失后 `ALTER TABLE`（如 `chart_version`）。
- 多进程并发启动曾出现 TOCTOU：两个进程同时判定缺列、一个 `ALTER` 成功另一个报 `duplicate column name`（e91 全量套件记录到的 setup error）。已修复为「仅容忍 `duplicate column name`，其他 `OperationalError` 原样上抛」，并加双进程回归（证据 e93；`tests/test_data_store.py::TestEnsureColumnsRace`）。
- 结论：**旧库升级不需要用户手工迁移**；同一次启动并发起两个进程也不会互相破坏 schema。

未验证：跨多个大版本（如 2026-08 之前的历史库）连续升级；库内数据量达到数万命盘时的 `ALTER` 耗时。二者都未实测，不写成结论。

---

## 3. 版本升级路径（实测）

证据 `evidence/e85-rollback-scenario.json`（16/16 检查通过，端口 51112）：

1. 旧版安装器 `XuanJiZi-Setup-0.1.0-20261023-noreg-nocomp.exe` 安装 → 健康检查通过 → 建命盘 chart1。
2. 同目录覆盖升级到 `20261027d-noreg` → 新 exe 落盘并可服务 → 读取 chart1 成功 → 再建 chart2。
3. **整目录回退到旧版 exe**（模拟升级失败回退）→ 旧 exe 可服务 → chart1、chart2 均可读回。
4. 卸载 → 安装目录清空（仅剩卸载器自拷贝临时文件，属 Inno 正常行为）→ **用户库保留**，库 sha 前后一致 `f88c341dc03bde121c01e405eaa7f4d16ace7a1dc4a219cb6ebfe03fdfddaed2`。

要点：chart2 在升级后写入、回退后仍可读 → 旧版本程序能读新版本写入的库（库结构向后兼容）；资源目录 `61983020-1792729546` 与 `61992249-1792995352` 在升级与回退后均保留。

另：`evidence/e95-r66-install-cycle.json` 记录 r66 安装器的单次「安装→健康→卸载」循环（4/4 通过，`LOCALAPPDATA` 重定向隔离）。

未验证：真实干净机上的双版本升级（R-P11-1）、安装器标准变体的 HKCU 写入（R-P11-4，需正常用户会话）。

### 3.1 r126 → r128 覆盖升级（2026-11-18，e442）

已发布 `20261105r126` 仍是交付身份；候选 `20261117r128` 的覆盖升级在**隔离目录**里实测（脚本 `scripts/verify_upgrade_r126_r128.py`，证据 `evidence/e442-raw/upgrade-r126-r128.json`）：

1. 用 r126 noreg 安装器 `XuanJiZi-Setup-0.1.0-20261105r126-noreg.exe`（89,642,987 B）静默装到隔离目录 → 660 个文件，主程序 `XuanJiZi.exe` 62,011,457 B / `491734fa99c3d858423f1712b1da914141eb851aea2f6b497512c0af5ef9febe`。
2. 起 `--server-only`，经 `/api/chart` 建一条命盘；用户库落在 `LOCALAPPDATA/XuanJiZi/bazi_data.db`（隔离的重定向目录）。
3. 用 r128 noreg 安装器 `XuanJiZi-Setup-0.1.0-20261117r128-noreg.exe`（372,717,159 B）**覆盖装到同一目录** → 5,679 个文件，主程序换成 263,230,562 B / `387544ca16e9c2210e2805ff8a7e629b5045de1979af4cd5984af7c6e4dad5a5`，`_internal` 下 torch / transformers / knowledge-base 齐备。
4. 用同一模拟用户配置再起 r128 → `/api/charts` 仍能看到第 2 步建的命盘、`/api/chart/<id>` 可读；`bazi_data.db` 仍只有**一份**（路径未分裂）。

结论：r126 写入的用户库在 r128 覆盖升级后仍可用，载荷扩容（172 MB → 847 MB）没有改变数据落点。

未验证：`default` 变体的覆盖升级（会写 HKCU 卸载键与桌面任务）、干净机上的同样流程（R-P11-1）、升级失败后的回退（本节只测前向升级；回退见上面 §3 的 20261023→20261027 记录）。

### 3.2 r126 → r131 候选 覆盖升级，default 变体（2026-12-02，e640）

e442 只测了 noreg 变体且是 r128；候选 r131 覆盖已发布 r126 的 default 路径在 e640 补齐（证据 `evidence/e640-raw/upgrade-run.txt`、`summary.json`、`after-upgrade.db`）：

1. r126 default 安装器（`XuanJiZi-Setup-0.1.0-20261105r126.exe`，89,642,996 B）静默装到 `C:\dsh_tmp\upg2\app` → rc=0，主程序 62,011,457 B / `491734fa…`（与 `release-manifest.json` 一致）。
2. 以 `BAZI_DB_PATH=C:\dsh_tmp\upg2\data\bazi.db` 起 r126 `--server-only`，经 `/api/chart` 建 1 条命盘（`16b70a77b1fe`，上海 1988-11-03 14:20），用户库 282,624 B。
3. r131 候选 default 安装器**覆盖装到同一目录** → rc=0，主程序变成 18,501,705 B / `c24cfdc5…`。
4. 起 r131 → `/api/charts` 仍返回 `16b70a77b1fe`，`/api/charts/<id>/data` 200（`birth_info` 由 JSON 字符串转为对象）；库 `integrity_check=ok`、**20 张表**（新增 `analysis_archives`、`archive_events`、`clients`、`client_charts`、`conversation_summaries`、`life_events`、`pdf_jobs` 等）。
5. 在 r131 上再建一条命盘（2001-12-22 09:05 male 乌鲁木齐）→ `calc_version=chart-core-2026.10`、起运 5.0、四柱 辛巳/庚子/己未/戊辰；`/api/charts` 计数 2。
6. `unins000.exe /VERYSILENT` → rc=0，安装目录整体清空（0 项）；用户库（在安装目录之外）保留 311,296 B、2 条命盘。

结论：候选版本可以覆盖已发布版本安装，旧命盘在新版下可读、库结构自动迁移且完整性通过、升级后使用的是修复后的引擎（`chart-core-2026.10`，见 e624/e628），卸载不误删用户库。

未验证：干净 Windows 上的同样流程（R-P11-1）、升级中途失败的回退、默认目录（`%LOCALAPPDATA%`）下的 default 变体（当前会话 Low 完整性写 HKCU 报 error 5，R-P11-6）。

---

## 4. 备份与恢复（实测）

端点：`POST /api/admin/backup`、`GET /api/admin/backup/download`（返回文件 + `X-Backup-Sha256`）、`POST /api/admin/restore`（整库替换）、`POST /api/admin/restore/upload`（上传恢复）、`GET /api/charts/{id}/export`（单命主档案包 JSON）。界面入口：右上角「数据备份」（`templates/index.html:33,179-187`，接线 `static/app.js`）。

实测覆盖（`tests/test_backup_restore.py`，10 项，见 e149 聚焦回归）：

- 备份生成后可下载，响应头给出 SHA-256；下载物通过 sqlite 完整性与行数校验。
- 上传恢复：合法备份恢复 200 且数据可读；**损坏文件 400 拒绝且原库不变**（恢复失败不破坏现场）。
- 数据库备份与「导出当前命主」是两条路径：前者整库、后者单档案包（含命盘/档案/聊天/报告）。

未验证：备份文件跨机器恢复（异地重建）、超大库（GB 级）备份耗时、恢复过程中的并发写入保护。

---

## 5. 恢复演练记录

| 场景 | 结果 | 证据 |
|---|---|---|
| 升级后回退旧 exe，读新写入数据 | 通过 | e85 |
| 卸载后用户库保留（sha 不变） | 通过 | e85 |
| 安装→健康→卸载单循环（r66） | 通过 | e95 |
| 备份下载 + 上传恢复往返 | 通过 | e149（`test_backup_restore.py`） |
| 损坏备份拒绝且原库不变 | 通过 | e149 |
| 数据库并发初始化竞争 | 已修复并回归 | e93 |

---

## 6. 已知缺口（不掩盖）

1. 干净 Windows 上的**安装形态**升级/卸载未实测（本机 `-noreg` 变体通过，标准变体因会话无 HKCU 写权限而回滚，见 e84 探针）。
2. 安装器无自动回滚事务：升级中断后需手工重装（e83 B 场景实测「中断后新 exe 可服务」，但未实现事务性回滚）。
3. 备份未做加密与异地保存提示，属用户自管范围；备份含完整个人信息。
