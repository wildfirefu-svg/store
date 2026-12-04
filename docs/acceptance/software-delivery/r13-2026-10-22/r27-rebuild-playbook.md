# R-27 具名重建作业书（执行方备，未执行）

> 本文件是**执行计划**，不是裁定、不是发布许可。2026-11-17 裁定（`2026-11-17-codex-e423-adjudication.md` §4）
> 已批准**一次**具名候选构建，身份 **`20261117r127`**；正式发布、签名、安装到真实用户目录、分发均**未**授权。
>
> 授权边界：A 构建与 B 候选验证在 §4 前提全部满足后可直接执行；C 正式发布仍需另行具名复核（见 §1.5）。

## 0. 为什么需要重建

r126 载荷（`dist/XuanJiZi/XuanJiZi.exe`，62,011,457 B，`491734fa99c3d858…`）构建于 2026-11-05 14:05:07，
会话鉴权修复（e378–e382、e395、e398）落地于 2026-11-09 之后。判据 `scripts/verify_payload_auth_fix.py`（e406）
对 r126 实测**六项全缺**（`_internal/static/js/auth.js`、三条 `/api/auth/*` 路由、`_same_origin`、`BAZI_SESSION_TTL`）。
因此 C8「最终载荷包含修复后的验证」未满足，R-27 保持 open。

## 1. 前置条件

1. 具名授权（谁授权、授权范围：仅重建载荷，还是含安装器重打）。
2. 工作树状态已知：先跑 `git --no-optional-locks status --porcelain | wc -l` 记录脏文件数，与 e387 的 1,257 对照。
3. `.venv` 可用（系统 `python` 缺依赖，`check_stability_map.py --collect-only` 会全线假 FAIL）。
4. 现有载荷备份必须是**完整 onedir 载荷 + 关联清单**，不是只复制三个 exe：`dist/XuanJiZi/` 整个目录
   （含 `_internal/`、DLL、`static/`）连同 `release-manifest.json` 与两个 r126 安装器的 bytes/SHA 清单一起归档，
   否则「旧版可还原」只是口号。归档动作本身也须在授权范围内（不改名不覆盖）。
5. 新 `build-id` 是**新身份**，须由具名授权给出；本作业书不自动获得覆盖旧文件或 `--allow-rebuild` 的权限。

## 1.5 三段分离：构建 / 候选验证 / 正式发布

三段**不得合并宣称**，每段有自己的完成判据：

| 阶段 | 做什么 | 通过的含义 | 不通过的含义 |
|---|---|---|---|
| A 构建 | §2 跑 PyInstaller 得到新载荷 | 只说明「构建成功、产物在盘」 | 停在 A：保全现场并**登记失败**，但不写成功/发布声明 |
| B 候选验证 | §3/§5 跑判据与发布链、跑运行时复验（见 §10） | 说明「这个候选通过具名检查，可进入发布评审」 | 停在 B，不改用户文档的「已发布」措辞 |
| C 正式发布 | 文档同步、安装器、台账、水位线全部落地并经裁定 | 才可以说「已随 <build-id> 发布」 | 用户文档保持「修复前」措辞 |

A 段通过**不等于** B 段通过，B 段通过**不等于** C 段已发布；任何一段不得替下一段签字。

## 1.6 本次授权与一次消费规则

- 授权来源：`2026-11-17-codex-r135-build-failure-adjudication.md` §4。身份 `20261117r128`（r127 额度已按失败消费，结果 `BUILD_FAILED_AT_COLLECT`），范围 = 完整保全旧 r126 + 一次
  PyInstaller 载荷构建 + 标准与 noreg 两种新身份安装器 + 候选静态检查 + 隔离本机运行验证。
- **一次消费**：首次提交 PyInstaller 构建即消费该额度。任一步失败 → **停**、保留现场、不自动重试、不换路径续跑、
  不回滚、不删除；成功则每个变体只构建一次，后续源码变化不得借同一额度重建。
- 禁止：`--allow-rebuild`、`--clean`、同身份覆盖、范围外清理、删除其它 `dist/` 历史件。
- 保全（开工前完成）：把整个 `dist/XuanJiZi/`（含 `_internal/`）、`release-manifest.json` 的 r126 身份、
  两个 r126 安装器的 bytes/SHA 复制到一个**全新专用目录**，并生成逐文件清单核验（文件数 + SHA 全表）；
  新身份安装器目标文件名不得已存在，否则先停。
- 构建输出目录：本授权只允许在完整保全后把 `dist/XuanJiZi/`（构建输出）更新为候选；不得删除其它历史件。

## 1.7 前置检查（任一不满足就停，不进入构建）

```powershell
.venv\Scripts\python.exe -X utf8 scripts/check_rebuild_readiness.py          # 必须 RESULT: PASS
.venv\Scripts\python.exe -X utf8 scripts/run_gate_battery.py                 # 12 pass / 2 known-fail(R-30、开工前置门)
.venv\Scripts\python.exe -X utf8 scripts/check_build_preflight.py --build-id 20261117r127   # 输出目录须已授权
git --no-optional-locks status --porcelain | wc -l                             # 记录脏文件数
```

- ledger/state 必须一致（`check_ledger_consistency.py` PASS、`check_doc_state_claims.py` PASS）。
- **`check_build_preflight.py` 必须 PASS 才允许提交构建**：`dist/XuanJiZi/` 非空时 PyInstaller 会在 COLLECT
  阶段直接拒绝，额度被白烧（2026-11-17 已发生，见 §1.8）。给 `--authorization-ref` 时必须指向 root 内一份
  写明本次 build-id 的裁定/授权文件；**不得**用改脚本预期、加 `-y`、换输出路径等方式绕过。
- R-30 的链检查 FAIL **保持原样**，不因此阻塞构建，也不得为让电池转绿而改预期。
- 开工前置门还会核两件与额度直接相关的事：**被覆盖的载荷必须有一份自查通过的可复原保全副本**
  （`dist/preserved/*/preservation-inventory.json`，清单与实际字节一致、副本载荷与当前载荷同哈希），
  以及**目标安装器身份不得已存在**（`XuanJiZi-Setup-0.1.0-<build-id>{,-noreg}.exe`）、build-id 不等于
  现行交付身份 `20261105r126`。
- 源码/测试不得处于并发编辑状态（构建前记录 `git status` 哈希与时间）。

## 1.8 2026-11-17 的失败事实（本次额度已消费）

- 提交 `python -m PyInstaller app.spec`，64 秒后退出码 1：`The output directory "dist\XuanJiZi" is not empty`。
  PKG/EXE 均生成，**COLLECT 未执行**；旧 r126 onedir 原封未动（`dist/XuanJiZi/XuanJiZi.exe` 仍
  62,011,457 B / `491734fa…`）。
- 副作用：顶层单文件 `dist/XuanJiZi.exe` 被新构建覆盖（62,016,857 B / `5c73f6bd…`）。该路径不在任何台账、
  清单或 p11 表格里（登记身份是 `dist/XuanJiZi/XuanJiZi.exe`），但它确实被改了。
- 按 §1.6 一次消费与 §1.5 A 段规则处置：**停**——未改用户文档、未重试、未清理、未删除；
  失败本身按新裁定 §3.1 **必须登记**（记命令、退出码、消费状态、日志、warn、顶层 exe 副作用、未知的覆盖前身份），
  已登记为 **e428**，失败现场另保全到 `dist/preserved/r127-failed-20261117/`。
- 再次开工的前置：①`check_build_preflight.py` PASS（即输出目录的处置方式已具名授权）；
  ②**新的具名构建授权**（本次额度已消费，不因失败而返还）。


## 2. 构建载荷（阶段 A）

```powershell
.venv\Scripts\python.exe -m PyInstaller -y --workpath build/r128 app.spec   # exit 0 是唯一可接受的退出码；-y ≠ --clean
```

记录新 `dist/XuanJiZi/XuanJiZi.exe` 的字节数与 SHA-256。

## 3. 立即跑判据（阶段 B 第一步；不通过就停，不要往下走）

```powershell
.venv\Scripts\python.exe -X utf8 scripts/verify_payload_auth_fix.py
```

预期由 `RESULT: FAIL (6 issue(s))` 变为 `RESULT: PASS`。若仍缺项，说明 `app.spec` 没把 `static/js/auth.js`
或新模块打进归档——先查 `app.spec` 的 `datas`/`hiddenimports`，不要改判据去迁就载荷。

## 4. 重打安装器（阶段 B 第二步；若授权范围包含）

```powershell
.venv\Scripts\python.exe installer/build_installer.py --version 0.1.0 --build-id <新 build-id> --variant default
.venv\Scripts\python.exe installer/build_installer.py --version 0.1.0 --build-id <新 build-id> --variant noreg
```

`--allow-rebuild` 只在**具名授权明确允许覆盖同名文件**时使用；新 build-id 默认写新文件名，不得借旧名覆盖。
每条命令后立即检查 `$LASTEXITCODE`，非 0 即停并保存输出。

## 5. 发布链（阶段 B 收口；任一步 FAIL 就停）

```powershell
.venv\Scripts\python.exe -X utf8 scripts/verify_release_candidate.py
```

它依次跑：`verify_release_manifest.py`（R-16 时效：载荷必须晚于源码改动）、`verify_payload_auth_fix.py`、
`check_secret_leaks.py --payload-only`，再算载荷身份。三步全绿才算候选成立。

## 5.5 候选运行验证（阶段 B 收口；离线 stub 可，付费模型不可）

在**这个候选 exe** 上逐项跑，结果写进候选报告（未覆盖的项明确写 `NOT_VERIFIED`，不得省略）：

| 项 | 判据 | 备注 |
|---|---|---|
| 登录→业务 | 设 `BAZI_API_KEY` 启动候选，网页登录后重放原请求拿到业务结果 | 不能只看 401 变 200 |
| 会话失效 | 超过 `BAZI_SESSION_TTL` 或重启进程后旧会话不可用 | 记录 TTL 设置值 |
| 跨源拒绝 | 带外部 `Origin` 的写入请求被 `_same_origin` 拒绝 | Bearer 客户端不受影响 |
| 登出 | `POST /api/auth/logout` 后旧 cookie 不可用 | — |
| 流式 / PDF | `/api/chat/stream`、PDF 导出在鉴权开启后仍可用 | 用离线 stub 生成内容 |

**六个静态标记 PASS 不等于 C8 满足**；r126 的旧运行电池不能替代本表。

## 6. 必须同步改的文档（漏一处就会被门禁抓；阶段 C 才允许改）

机器必核锚点由下面这行声明，`scripts/check_rebuild_readiness.py` 逐条核对：声明了却解析不出来、
表格里有却未声明、行号越界、引文没有 ≥6 字有效片段，一律 FAIL（「剩下一条能解析」不算全表可核）。

<!-- machine-anchors: README.md:115, docs/user/known-limitations.md:75 -->

| 位置 | 现在写的是 | 重建后要改成 |
|---|---|---|
| `README.md:115` | 「**已发布的 r126 载荷尚未包含该修复**」 | 说明新载荷已包含；`BAZI_API_KEY` 行不再以「桌面端会 401」为前提 |
| `docs/user/known-limitations.md:75` | 「修复状态（2026-11-09，e378）：源码已实现…（修复前）」 | 改为「已随 <新 build-id> 发布」，并去掉「修复前」限定 |

以下三处是**人工待核项**（无行号，不机械核，也不得计入「已核」）：

| 位置 | 现在写的是 | 重建后要改成 |
|---|---|---|
| `acceptance-verification-runbook.md` §13 标题 | 「（e378–e382，源码级；r126 载荷尚未包含）」 | 去掉载荷限定，改为现场复验入口 |
| `docs/user/p11-packaging-checklist.md` 表格内三行 | r126 三件字节/SHA | 新载荷与新安装器的字节/SHA |
| `final-acceptance-readiness.md` 与 `delivery-package-checklist.md` | 载荷身份字段 | 新身份 |
| `status.md` 的**新批次节**（无行号） | e420 起「当前口径」段只指向机器状态块，不再写 C8 断言 | 在新批次里写新载荷身份与 C8 结论；不改历史批次正文 |

**不要改历史记录**：`decisions.md` 里 e378/e395 的边界段、`adjudication-index.md` 的 Round 84/101 段、
`2026-11-07-pending-decisions-memo.md` 的状态更新——它们记录“当时载荷不含修复”这一事实，改了就是伪造历史。

注：原先的 `status.md:3265` 锚点已撤——e420 把「当前口径」段改为机器派生指针，运行台账不再维护第二份手写现状（含 C8/载荷身份），故它从机器锚点降为人工项。

## 7. 契约门会连带失败，必须同一次改完

`check_user_docs_contract.py` 的 `known_limitations.session_fix_status` 用锚点
「修复状态（2026-11-09，e378）：源码已实现」绑 `api_server.py` 的 `httponly=True`。
上面改了那句文案而不同步更新 `scripts/check_user_docs_contract.py` 里的锚点，契约门立刻 FAIL——这是**预期行为**，不是误报。

## 8. 全套门禁（十道，阶段 C 前置）

**FAIL 即停要靠代码实现，不能靠「循环依次跑一遍」**。下面这段每跑一道就检查 `$LASTEXITCODE`，
非 0 记现场（门名 + 退出码落 `evidence/rebuild-failures/`）并 `break`，后面的门不再跑——
避免「最后一道 PASS」把前面失败掩盖过去：

```powershell
$gates = "check_ledger_consistency","check_doc_state_claims","check_user_docs_contract",
         "check_quality_gates_numbers","check_doc_citations","check_stability_map",
         "check_task_matrix","check_residues","check_env_docs","check_doc_identity"
New-Item -ItemType Directory -Force evidence/rebuild-failures | Out-Null
$failed = $null
foreach ($s in $gates) {
  .venv\Scripts\python.exe -X utf8 "scripts/$s.py"
  if ($LASTEXITCODE -ne 0) {
    $failed = "$s (exit $LASTEXITCODE)"
    "gate=$s exit=$LASTEXITCODE" | Set-Content "evidence/rebuild-failures/$s.txt"
    break
  }
}
if ($failed) { throw "门禁失败，已停在 $failed；修好后再从头跑，不要跳过" }
```

`check_doc_identity.py` 会先把 p11 表格里的旧哈希标红，改完再跑应回到 `RESULT: PASS (5 行…)`。

## 9. 台账登记

1. `evidence-index.json` 新增 `eNNN`，artifacts 含新载荷身份、`release-candidate-*.json`、秘密扫描输出、
   门禁输出；`result` 写明新字节/SHA 与 6/6 判据通过。
2. `decisions.md` 记「R-27 具名重建」：授权来源、构建命令与退出码、判据前后对比、改了哪些文档行。
3. `adjudication-index.md` 增「Round NN 实施进展」。
4. 水位线推进 + `e341` 具名修订（`.tmp_rev_applier.py`）。
5. R-27 的 progress 追加一条指向新证据；C8 才可置为满足。

## 10. C8 的运行时义务（六个静态标记不够）

`scripts/verify_payload_auth_fix.py`（e406）只证明**相应代码与资源被收进归档**，它不能证明修复在运行时成立。
C8 要在**具名新载荷**上另做运行复验，至少覆盖：

1. 设 `BAZI_API_KEY` 启动该载荷，网页端登录→重放原请求→拿到业务结果（不是只看 401 变 200）。
2. 会话失效：超过 `BAZI_SESSION_TTL` 或重启进程后，旧会话不再可用。
3. 写入类接口的 `_same_origin` 拒绝跨源；无 `Origin` 的 Bearer 客户端仍按原方式可用。
4. 流式接口（`/api/chat/stream`）与 PDF 下载在鉴权开启后仍可用（不因 cookie 缺失被拦）。
5. 登出后会话确实失效。

接线层可以用离线 stub 验证（不调用付费模型）；但「修复在最终载荷上成立」只能靠该载荷自身的运行证据。
不得拿 r126 的旧运行电池替代，也不得用「6/6 静态标记通过」单独把 C8 置为满足。

## 11. 仍然不因重建而自动完成的事

- 干净 Windows 机器上的安装与运行验收（R-P11-1/R-15），需要一台干净机或虚拟机。
- 安装器签名（R-17），需要证书与外部工具。
- 用户最终验收与独立审核——执行方不自签。
- 重建不改变 Q2/Q3/Q4/Q6 的人工判定缺口。
