# 有效授权、设计与冲突处置 — docs/acceptance/software-delivery/r13-2026-10-22

## 授权（本轮）
- 本目标的启动请求已授权：读规格、建运行台账、在现有授权范围内继续工程（离线可完成部分）。
- **未获授权**：tracked 受保护数据修改（仅 knowledge-base/solar_terms.json 曾在 Round 11 获准重生成，已用；本轮未再改）、真实命主数据外传、付费模型调用、系统权限修改、提交/推送/合并、公开发布。均需另行明确授权。
- 旧授权沿用记录：D01–D13（2026-10-22-mvp-decisions.md 用户已采纳）；R1/R2 补充选择见同文 §6。

## 冲突处置（旧规格 vs 本目标）
1. 旧报告不因迁移即 published：保留原文并标 `legacy_unvalidated`，新校验通过才发布新档案（本目标 §3 第 1 条）。
2. failed/rejected 不得直接转 validated：重试产生新候选与新执行记录（§3 第 2 条）。
3. 基础命盘身份不得包含 `date.today()` 生成的流年字段（§3 第 3 条）。
4. 新增事实按适用集合绑定内容版本，聊天摘要只影响解释上下文（§3 第 4 条）。

## 设计选择
- 开发/集成基线 = 主工作区 G:/project/agent 当前工作树（非 HEAD）；不使用其他 worktree 作为集成基线、不自动 merge。
- 独立验收轨选 Skyfield + JPL 星历（R2），不用 sxtwl 单独充当独立证据（D09/R2）。

## 追加（2026-10-23，P08 实现口径）
- **PDF 入口**：沿用后端既有异步 job API（`POST /api/analyze/pdf` → `GET /api/jobs/{id}` → `/download`），前端改为轮询下载；修复「把 async JSON 当 PDF blob」的既有缺陷。PDF 请求携带 `archive_id`，与聊天/页面同源。
- **版本徽标**：新增独立元素 `#report-version-badge`，不复用 `.report-status`（该元素 `.done` 态在既有 CSS 中 `display:none`，会把版本信息藏掉）。流式正文标「生成中 · 未校验」，发布后标「已发布档案 <id8>」。
- **历史版读取**：`GET /api/archives/{archive_id}` 返回发布时冻结的 narrative/structured/evidence；打开旧版只读显示并允许按该版导出 PDF，不触发重新生成（无模型调用）。
- **lint 门禁**：`ruff.toml` 排除 `pytest-of-*`（pytest 在仓库根生成的临时目录，属运行产物，非项目源码）；不删除用户/其他会话的临时目录。
- **测试替换**：`tests/test_report_archive_link.py` 原先硬编码「日主庚金」桩文本，在 P07 校验器上线后被正确拒绝；改用 `tests/stub_text.stub_analysis_text(chart)` 生成与命盘一致的候选。

## 追加（2026-10-23，P11 打包与 frozen 口径）
- **构建工具**：`pyinstaller>=6.0` 写入 `requirements-dev.txt`（本轮实测 6.22.3）；产物为 onedir portable 目录 `dist/XuanJiZi/`，不是安装器；`installer` 仍记为 null。
- **frozen 动态导入**：`_import_tool()` 与 `prompt_engine._load_case_retrieval_module()` 在 `sys.frozen` 或目标文件不存在时改用 `importlib.import_module()`；依赖模块保持在 `app.spec` hiddenimports，不新增 datas 拷贝 .py。
- **服务模式**：`desktop_app.py --server-only` 只启动本地 uvicorn、不创建 webview 窗口，供安装包/CI 无头验收；默认双击流程不变。
- **P11 未达 M2**：不在开发机双开成功上宣称安装验收；干净 Windows、安装器、签名与 D05/D08 用户库/资源目录位置均为未完成项（R-P11-1/R-P11-2）。

## 追加（2026-10-23，D05/D08 用户目录落地）
- **用户数据位置**：Windows 默认 `%LOCALAPPDATA%\XuanJiZi\`（外部 `BAZI_DB_PATH` 永远优先）；非 Windows 保持源码目录，避免 CI 失败。
- **资源释放**：frozen 按 `exe 大小-mtime` 分目录释放到用户目录，`.complete` 标记表示完整；中断重建、升级保留旧目录（回滚可用），安装目录不再写入。
- **临时产物**：frozen 下 TEMP/TMPDIR/TMP、`tempfile.tempdir`、`MPLCONFIGDIR` 指向用户目录，PDF 与字体缓存不落安装目录。
- **旧库迁移**：`migrate_legacy_default_db` 在 `init_db()` 建表前执行，候选为 exe 同目录（frozen 升级）与仓库目录（开发）；sqlite backup 一致性复制，源库保留、目标存在则跳过。
- **测试隔离**：`scripts/verify_runtime.py` 使用临时 `BAZI_DB_PATH`，不连接真实用户库（目标 §9）。

## 追加（2026-10-23，S7 命盘版本化）
- **不可变命盘版本**：`chart_versions` 以内容哈希判定是否变化；内容相同只刷新名称/时间，内容变化写入 `version+1`，旧版本行不修改。
- **档案绑定版本**：`analysis_archives.chart_version` 在发布时冻结；页面/PDF 以档案版本取盘，`chart_id` 的当前版本变化不影响旧档案。
- **渲染选择**：`archive_id` 模式优先 `archive.chart_version`；无档案或版本缺失时回落到当前盘（旧数据兼容）。
- **迁移**：`init_db()` 对既有 `charts` 行回填第 1 版（幂等、不改内容），旧档案沿用 `chart_version` 默认 1。
- **未做**：前端未展示/切换 chart_version。

## 追加（2026-10-23，S6 修订发布）
- **修订发布**：`POST /api/archives/{id}/revisions/{rid}/publish` 接受候选正文（可选结论），事实集合重算 `H_facts` 生成新条件，经 `analysis_validator` 校验后发布新版；旧版 `published → superseded`（原因 `superseded_by:<new>`），正文/结构化结论不变。修订记录 `new_archive_id/decided_by/published_at`。
- **旧版可读**：渲染入口允许 `published/superseded/retired`，拒绝未校验/失败版本；S10「旧版始终导出旧内容」由此成立。
- **候选来源**：当前由调用方提供正文；聊天/UI 自动重生成与真实 provider 调用仍待预算（R-P06-7/R-P08-1）。

## 追加（2026-10-23，Windows 安装器）
- **安装器形态**：Inno Setup 7.1，per-user（`PrivilegesRequired=lowest`），默认目录 `%LOCALAPPDATA%\Programs\XuanJiZi`；卸载只删安装目录，保留 `%LOCALAPPDATA%\XuanJiZi` 用户资料。
- **构建方式**：先复制 `dist/XuanJiZi` 到 `build/installer-stage` 再编译（避免直接压缩被占用文件导致“句柄无效”），失败自动重新暂存重试；产物与 SHA-256 写入 `manifest.json`。
- **受控环境变体**：本机禁止写 `HKCU\...\Uninstall`，提供 `--no-uninstall-regkey`；压缩偶发失败时提供 `--no-compression`。两者仅用于验收，发布产物保持默认（卸载键 + lzma2）。
- **未验证**：标准安装器在正常 Windows 的“应用和功能”卸载入口、干净 Windows 全流程、代码签名（R-P11-1/R-P11-4）。

## 追加（2026-10-23，F1/F7/F11）
- **F1**：命盘输出 `calc_version`（算法/口径版本常量）与 `lunar_backend`（钉定 `iztro_py==0.3.5`）随命盘持久化；不在每次请求动态探测。
- **F11**：反馈可绑定 `archive_id`（校验存在）；未绑定仍允许（兼容旧客户端）。
- **F7**：PDF 封面只加元数据行（档案 id 后 8 位、命盘版本、档案状态、资料降级原因），正文仍由档案结构化结论渲染；空/失败检索标注为“资料降级”，不当作无反证。

## 追加（2026-10-23，F9/F2 展示口径）
- **F9 降级传播**：`knowledge_retrieval.state=failed/empty` 在 analyze 响应、聊天 done 事件与档案证据中保持一致语义（「知识检索失败/为空」）；前端聊天徽标、历史版本弹窗与 PDF 封面统一显示「⚠️ 资料降级」。
- **F2 版本展示**：版本列表显示 `vN`；打开历史版本按 `archive.chart_version` 标注；未实现独立的命盘版本切换/对比 UI。
- 不使用客户端猜测的降级状态：一律以服务端档案证据为准。


## 追加（2026-10-23，R2 独立轨口径）
- **独立轨证明范围**：太阳黄经本体计算与 JPL DE440s 在全时段秒级一致；表与独立轨之差完全来自时基转换层（表分钟截断 0-60s + 寿星 ΔT 模型 vs Skyfield ΔT 模型），2077 年前两者差 ≤±2 分钟。
- **±2 分钟门**：沿用官方锚点口径（48/48 PASS）；2077-2101 的 323 项不作豁免，登记 R-P03-1 待范围裁定（钉定 ΔT 模型并经授权重生成表，或对远期年份降精度宣称），不得自动缩小支持域宣称完成。
- **工具与星历身份固定**：de440s.bsp sha256 c1c7feea…；skyfield 1.55 / jplephem 2.24；脚本 sha256 36460580…；证据 e49（报告 0be4d7e9…，日志 1b301ba4…）。


## 追加（2026-10-23，R1 退役批次准备）
- R1 为机械变更但触及 tracked 文件（含 5 个快照 json），按目标 §5 先备齐批次材料再提请，不在未批准下执行。
- D1 处置拟口径：RETIRED 登记——保留 e50 的 2315 fail 历史分母与报告，不删除、不改判 PASS；2315 例的当前正确性由 D2 full（e51，0 fail）承接。
- 门禁探针 gate_conftest_plugin.py 对缺失 builtin 符号已有 not callable 容错；删除后同步精简 wrap spec，不改变探针「检测静默回退」的目的（退役后唯一后端为 iztro，回退类违规随之不可能）。


## 追加（2026-10-23，R-P05-1/R-P05-2 口径）
- 主题规则清单是**可追溯性索引**而非判断裁剪：三分支共用同一基集，冲突对在所有主题下完整保留（测试强制），避免「单一 UI 口径靠删证据掩盖争议」。
- 页面/PDF 的冲突提示一律读**档案发布时冻结的 rule_set 证据**，不读活注册表——旧档案不因登记表后续变化被改写（与 F2/S10 同源原则一致）。
- PDF 封面元数据行纯文本、不带 emoji（KaiTi 缺字形）；该约束与 F7 既有封面行一致。


## 追加（2026-10-23，P11 边缘场景口径）
- 安装器 rc=1 属会话环境条件（R-07 同类『DSH 会话特有』先例），不据此对产品安装器质量下结论；M2 验收以干净 Windows 实测为准（R-P11-1）。
- 升级中断行为在本机不可测：相关断言不得写入任何验收结论；此前误判已在 status Round 38 更正。


## 追加（2026-10-23，审计日志口径）
- 审计只记动作元数据（谁/何时/对哪个主体/做了什么动作/最小 detail），出生资料、命盘内容与分析正文一律不入审计——与隐私最小化一致，也避免审计文件本身成为敏感数据副本。
- audit_log 不取 _conn_lock：调用点多在已持锁的写函数内，Lock 不可重入；并发由 WAL + busy_timeout 承担（与既有多进程方案一致）。
- restore_from 对旧备份（无 audit_log 表）的 restore_done 记录失败可容忍（sqlite3.Error 吞掉），不阻塞恢复；新版本备份恢复后审计链自动延续。


## 追加（2026-10-23，R-P07-1 口径）
- 一致性比对对象是**派生视图**（_archive_conclusions 的返回），不是冻结 structured_json blob；比对用递归子集语义，防止以档案名义渲染被改字段的结论，同时不破坏既有调用方（UI 不传 conclusions）。
- 该护栏是确定性比对，不做模型调用，也不重复 P07 校验器语义——校验层职责仍是发布前拦截，渲染层职责是『渲染内容=所绑档案内容』。


## 追加（2026-10-23，F2 与死锁修复口径）
- F2 只读查看语义：历史命盘查看不动 MingzhuManager 当前态、不触模型；「切回当前」通过重进版本弹窗点当前版本实现（同一渲染通道），不做额外状态机。
- get_chart_version 缺失版本返回 None 是语义等价的死锁修复：唯一内部调用方 _chart_for_archive 对 None 已回落当前盘；公开 404 由新端点显式给出。


## 追加（2026-10-23，R1 实施口径）
- 按裁定 1.3 更正批次材料：快照实际 9 份；test_bazi_snapshots.py 不存在、改为实测三消费者；门禁探针与伪后端保护测试保留；`git diff` 仅展示，撤回需按本批增量手工处理。
- smoke 首跑 FAIL 定性为会话环境假阳性（PYTHONIOENCODING 泄漏 → phase6_6b1 CLI 子进程 GBK 解码失败），对照实验（去变量 115 passed）留痕 e58；非产品回归。
- D1 RETIRED 措辞按裁定 1.4：「适用生产检查通过；D1 退役，历史 2315 FAIL 保留」，不外推 P03/全量/软件交付完成。


## Round 44（2026-10-26）口径：dev_TT 分钟量化归因成立；天文差门语义待裁定

- e60/e61 证据链：验收器 v2 正确产出 FAIL；dev_TT 均匀分布 [0,60s] 证明已发布表为分钟截断（floor），两套独立计算的纯天文差 ≤2.2s（TT 尺度）。
- **天文差门语义问题登记（非自行放宽）**：门定义为「对照已发布表 |dev_TT|≤2s」，而表只有分钟精度（量化 0-60s）——该门在任何实现下均不可能通过；是否改为「对照未截断重推导时刻」或「量化修正后 ≤2.5s」须由裁定方决定，本轮不放宽任何门。
- 民用 ±2min 门（裁定 §2.1⑤）维持不放宽；323 项超差（2077-2101）归因 ΔT 外推分歧+截断，属预测假设段已标注。
- 6 条官方日期冲突（1912小雪/1913秋分/1917大雪/1927白露/1928夏至/1979大寒）维持 PENDING_ADJUDICATION，两套计算同侧不构成对官方日期否定（裁定 §2.1④）。
- R-02/R-03 resolution 改写为「轨建成（resolved）与表正确性验收（R-P03-1 open）分离」，原 e49 归因作废留痕。


## Round 44（2026-10-26）口径：evidence-index 缺口回填（e49-e59）

- 发现：evidence-index 此前停在 e48，Round 33-42 期间产生的 e49-e59 产物（均于 2026-10-23 落盘 evidence/）未入索引——轮次级 status/residue 有记但 evidence-index 更新步骤漏跑。
- 修复：本轮按磁盘产物逐一回填 11 条；exit_code 与 stdout_tail 以日志文件实际内容为准（e50/e51 EXIT=1 系 D1 红色分母段所致，非 D2 失败；e57 EXIT=1 的 1 failed 为 Round 33 遗留 schema 断言，e58 电池内修复复跑）。每条带 backfill 标记与 recorded_at 取产物 mtime。
- 流程教训：每轮回填台账时必须核验 evidence-index 条目数随产物递增，防止再次漏记。


## Round 45（2026-10-26）口径：R-P03-1 裁定请求与 e62 第三源交叉

- astronomy_pass（|dev_TT|≤2s）在分钟截断表口径下恒不可通过：e61 已证截断贡献均匀 [0,60s] 量化误差。本轮不改门，交付三选项裁定请求（A 对齐比较对象 / B 分层门 / C 维持现状）；裁定前台账维持 e60 FAIL 口径。
- 6 条官方冲突经第三源（PyEphem/VSOP87，独立于 JPL 文件与寿星算法）交叉：全部距 UTC+8 午夜 ≤22min，且第三源与 de440s 在其中 3 条上分属两侧——民用日期归属在边界日对分钟级模型差敏感，本质是口径问题；不因任何单一计算源同侧而改判（对齐裁定 §2.1④）。
- 教训：PyEphem `Ecliptic(body)` 默认 J2000 纪元，历史年份 of-date 黄经必须 `epoch=ephem.Date(t)` 显式指定（否则 1912 年差 ≈1.2°≈1.2 天）；跨源天象对照前先验证纪元一致性。


## Round 46（2026-10-26）口径：R-P06-7 修订重生成的链路复用与失败语义

- 修订重生成必须复用既有模型流式链路（prompt_engine.assemble→_stream_claude→_guard_model_stream→账本 start/finish），不新开生成路径；发布动作与人工 publish 端点共享同一 `_publish_revision_archive`（同一校验、同一 H_facts 条件计算、同一状态机转移），保证「确认修订」与「手动发布」产物等价。
- 失败语义：上游失败/校验拒绝/条件冲突时修订一律保持 proposed，不做静默回退到调用方提供正文；仅 completed 且文本非空才发布——与聊天发布门禁一致（后端不可用不得格式化为 PASS 的裁定原则同理适用）。
- S7' 教训：`started_at` 秒级精度 + 随机 uuid id 作排序决胜 → 同秒行序非确定（审计/账本类查询顺序不稳定）；排序决胜一律用插入序（rowid）而非随机主键。测试教训：位置性断言（reqs[-1]）对同秒时间戳是隐式赌运气，断言应绑业务标识或按状态过滤。

## Round 47（2026-10-26）口径：全量套件残余失败定性（e64-e66）与陈旧测试隔离

- A 簇（tests/test_solar_terms_independent.py，untracked）：期望已被裁定 §2.2 移除的 v1 符号 delta_t_espenak_meeus，属于裁定前的中间态 API 测试，覆盖意图已被 tests/test_solar_terms_verifier.py（8 项绿测）取代 → **可逆隔离**至 evidence/r47-stale-test-quarantine/（未删除，README 记录原因/恢复方式，凭 sha256 认领可恢复）。
- B 簇 5 failed + 12 errors（phase8 marriage/manifests/rail_dbg）：冻结 manifest 记录 blob_sha（dc10d574…）与当前 HEAD blob（7325c350…）失配等四书基建线**预存问题**；相关数据文件工作树干净且 mtime（2026-08-15）早于本会话 → 非 r13 回归，不处置仅登记，修复属四书基建线责任面。
- sanming 2 failed 定性为**全量跑顺序/环境敏感 flake**：单跑/合跑全过（0.18s/11.92s），e65（6）与 e66（7）名单漂移互证，e66 warnings 留有 _readerthread UnicodeDecodeError 0xb2（GBK 子进程输出按 UTF-8 解码失败）。非 r13 回归，不处置仅登记。
- 流程教训：①管道后取退出码必须用 ${PIPESTATUS[0]}，`cmd | tail` 的 $? 是 tail 的；②全量跑必须完整落盘 + `-rf` 名单（e65 仅 tail 截断导致第 6 个 failed 无法归簇，被迫 e66 复跑）；③flake 定性须有单跑对照证据，不得凭全量单次红测定性。

### 2026-10-26 Round 48 口径：交付物重建与构建环境限制
1. RELEASE_MANIFEST.txt 是打包闭包门禁（非快照）：新增运行时模块必须同步，verify_release_manifest.py 为独立门
   （pytest 全量不含它），每轮加模块后须复跑。
2. 本会话 Inno 标准压缩确定性失败（invalid handle 3/3，中止文件随机）→ 受管会话可复现构建路径=
   --no-uninstall-regkey --no-compression（noreg-nocomp）；压缩版安装器以 10-23 产物为最近有效样本，标准压缩
   成功率留待干净 Windows 验证（并入 R-P11-1）。
3. frozen 产物验证正统方式=exe --server-only 无头冒烟（e27 先例）；GUI/webview 直启崩溃在无交互桌面会话属
   预期环境行为，不构成产物缺陷。
4. 台账 release-manifest.json 保持时点快照不覆写；重建产物身份以新 evidence 条目（e68）记录，不覆盖历史。
5. 台账审计修正：evidence-index 存在早期 id 冲突（Round 17 全量回归 e13 与 P06 单飞回归 e13 同号异实）——后者更名 e13b 并加 renumber_note 留痕，工件 sha256 复核一致；全索引 64 条/59 哈希 mismatch NONE/dups NONE（2026-10-26 Round 48）。

## 2026-10-26 Round 49 — evidence-index 哈希复核器语义口径
- sha256 为 dict 时，**键即路径**（仓库根或台账根相对，二者择一存在即有效）；sha256 为 str 时为期望值，工件路径取 artifact（str 或 list）或 legacy 的 path 字段，同样双根解析。
- 用此口径全量复核：65 条 / mismatch NONE / 重复 NONE。复核器自身曾两度假报（只按 artifact 求哈希、未把 dict 键当路径；legacy str 期望值误当 basename），已修正口径并留档。

## Round 51（2026-10-26）—— 收尾裁定落地口径

1. 比较对象对齐（裁定 §2 批准）：分钟表 M 的量化区间为民用 [M−0.5s, M+59.5s)，经生产链逐事件逆变换为 TT 区间后测独立 TT 事件距离，≤2s 数值容差，结论措辞为「与分钟表兼容」，不冒充纯算法误差声明；e61「纯算法差 ∈[−1.5,+2.2]s」结论撤回。
2. e60 时代 323 项民用超差系对照 ΔT 模型错配（对照 NASA 分段而非生产链逐事件 dtT）；生产链对齐后 4872/4872 在 ±120s 内（max 60.6s）——非门放宽。
3. 第三源坐标契约（裁定 §3）：g_ra/g_dec（apparent）≠ a_ra/a_dec（astrometric）；e71 用 apparent + 完整契约落盘；6/6 表侧 + 午夜 ±12min 仅作证据，冲突不改判。
4. Windows datetime.fromtimestamp 对 1970 前负 Unix 时间戳抛 OSError[Errno 22]；JD↔钟面必须纯算术（epoch 偏移 + timedelta）。


## Round 54（2026-10-26）口径：收尾裁定③「被隔离测试有效覆盖须恢复」审计留痕闭环

- 收尾裁定（2026-10-26-codex-closeout-adjudication.md §验收器）要求恢复被隔离测试（tests/test_solar_terms_independent.py，Round 47 隔离至 evidence/r47-stale-test-quarantine/）的有效覆盖。Round 50 已按隔离测试期望的 v3 契约 API（table_tt_interval/calendar_jd/jd_calendar/compare_moment/compare_anchors/anchor_coverage_errors/table_coverage_errors/build_conclusions/acceptance_passes）重写验收器并以 tests/test_solar_terms_verifier.py + tests/test_solar_terms_contract.py 承载全部 13 项覆盖意图；本轮实测 50 passed（0.49s）。
- 隔离目录转为档案保留（原文件 v1 符号 delta_t_espenak_meeus 已被裁定废止，原样恢复会重新引入 import 失败）；覆盖映射已写入隔离目录 README「覆盖恢复记录」节，原文件仍可凭 sha256 认领。
- 本轮为全外部依赖状态第 2 轮：residue open 9 条不变，全部 clear_when 指向外部条件（裁定人终核 6 官方冲突 / 真实 provider 预算 / 干净 Windows 安装器四场景 / 真人试用 P12）。


## 2026-10-27 审核裁定归档与 Harness 交接（用户明确要求）

- 来源：用户要求「所有审核或裁定后的结果写入裁定文件，以便DeepSeek Harness读取和交接」。即日起审核/裁定先落盘，再回复文件路径；不能只留聊天。
- 统一入口：[adjudication-index.md](adjudication-index.md)。已登记2026-10-22首版裁定、2026-10-23 R1/时基裁定、2026-10-26收尾裁定、2026-10-27 e72/v3裁定；全文、证据和明确修订关系均可从入口读取。
- 最新技术执行依据：[2026-10-27-codex-e72-adjudication.md](2026-10-27-codex-e72-adjudication.md)。e72已选C；六冲突/R2保持OPEN。v3把UTC比较换为生产模型钟面，不能据323→0认定原UTC精度通过；仍有本地时间链/容差/测试意图/证据身份修正。此前Round 51/54及就绪材料的「仅剩外部」「有效覆盖全部恢复」「mismatch NONE」不能覆盖该审核结论。
- 续接顺序：本文件 → adjudication-index.md → 对应裁定全文与证据；同事项按明确替代条款确定有效结论，不按实施方摘要自行关闭审核项。每次新审核同时更新本文件及索引，原件不覆写。
- 文件必填：日期、来源/角色、事项、明确结论、依据、允许/禁止范围、未决项、下一步、替代条款。工程实施、工程验收、用户最终接受分别记录。
- 已同步AGENTS.md §12及软件交付goal §6。本次只落地归档与读取约定，未恢复goal、改变预算/生产数据/Git权限或代签人工验收。


## Round 55（goal R21，2026-10-27）——2026-10-27 裁定 §4 五项本地修正执行口径

- **来源**：`2026-10-27-codex-e72-adjudication.md`（当前 R-P03-1 执行裁定，全文见 adjudication-index.md 最新条目）。裁定允许直接推进本地验收器/测试/证据修正，无需新生产数据写入授权、付费额度或外部 Windows；不操作 goal 状态、不代签验收。
- **口径决定**：
  1. 民用指标恢复为真实 UTC 投影（skyfield `utc_datetime()+8h`），生产模型钟面另列；两者连同 UT1 投影三者并列，任一不得静默替代另两者。
  2. TT−UTC 以「32.184 + TAI−UTC(闰秒表)」闭合、TT−UT1 以 `delta_t_table` 插值闭合；1972 前 UTC≈UT1 与 2027 后无新增闰秒标注为假设来源，不冒充事实。
  3. 分解恒等式以 `dev_civil = 量化位置 + 带符号区间距离 + (dtT_生产 − (TT−UTC))` 定义并设 1e-3s 门；v3 的「生产往返=0」仅内部自洽。
  4. 正式容差固定 ±120s；NaN/inf/异值拒绝（exit 2）；非正式实验须 `--experimental-tolerance` 且报告 `tolerance_formal=false`、ok=False。
  5. 预测期（2027–2101）单列且 `dt_source` 严格校验；预测期数值不构成已验证精度。
  6. 修订以**追加勘误**落地（e75），原始运行件（e70–e73）与 e64 旧哈希均不覆写；e64 README 追加漂移以 revisions 登记新版本。
- **实测**：68 passed（聚焦）、ruff 全过、e74 exit 1（仅六冲突 PENDING）。
- **未决**：R-P03-1 六冲突（C 路径）、R-P08-1 真实 provider 预算、P11 干净 Windows、P12 真人+最终审核。工程执行记录，非工程验收或用户接受记录。

## Round 55 补充（2026-10-27）——交付必读文档与 C 路径检索口径

- **已知限制文档为交付必读**：`docs/user/known-limitations.md` 落地并在 README「文档」节挂链；内容必须与 e74/e75/e76 数值一致，不得只写「一切正常」。后续任何精度/预测期/安装形态变化都要同步改该文件并登记新证据（e78）。
- **证据哈希核对以实算为准**：evidence-index 全部 sha256 引用逐一如实计算（76/76 匹配）；文件被追加修改时更新顶层 sha256 并把旧值保留在 `revisions`，不得只改一处留另一处陷阱（e73 曾出现顶层未同步）。
- **C 路径补核不改判**：e79 只登记「官方口径来源（HMNAO/USNO）」「时标基线（1904 GMT+8 / 1972 UTC）」两条事实与缺口；六条冲突仍 PENDING_SOURCE_REVIEW。缺少官方勘误与可机读第二权威，任何「表正确/官方错误」的结论都不成立（延续 e75 §4 撤回口径）。
- **外部请求最小化**：向裁定人只提可执行的三种裁决路径（原始底稿/历史历表/授权第三方历书），不请求新授权范围之外的资源。

## Round 56（2026-10-27）——官方在线历书日期级核对口径

- **日期级官方核对不替代天文复核**：e80 只回答「表内日期与 HKO 在线历书日期是否一致」；时刻精度仍以 e74（真实 UTC）为准，两者不得互相替代或拼成单一「已通过」。
- **报告必须带分母**：写「官方日期一致性」时一律带 4800 行/200 年分母与 72 行未覆盖（1899/1900/2101），不得写成「全部一致」。
- **六冲突维持 PENDING**：官方在线历书在六条上与表各差一天，且表侧时刻距子夜 ≤12 分钟；在缺少 HKO 原始底稿或 HMNAO/USNO 历史历表前，既不判表错也不判官方错；不改表、不关冲突。
- **外部抓取物不入库**：200 份 PDF（22 MB）只在 `.tmp/hko_cal/`，报告以 sha256 逐文件固定身份；复跑须重新抓取；若 HKO 修订历书，e80 报告即过期，须新证据而非改旧报告。

## Round 56 补充（2026-10-27）——C 路径结论边界

- **量化但不改判**：e81 只把六条冲突换算成「所需时间偏移 ≤712.6s」这一事实，用于说明冲突形态（历史历表/取整口径差异）；不得把它写成「官方错误」或「已解决」。
- **归因停在上限**：官方计算基线（HMNAO/USNO 历史值、1912/1913 观测口径）不可得，任何具体环节归因都是越界（延续 e72 §3 / e75 §4 的撤回口径）。
- **外部三路径不变**：A 原始底稿、B HMNAO/USNO 历史历表、C 授权第三方历书；在任一路径落地前 PENDING_SOURCE_REVIEW 与「官方符合性未验证」表述保持。

## Round 56 执行口径（2026-10-27，P11 安装器本地实测）

1. 标准压缩变体此前的「句柄无效」归因为本机偶发环境干扰（残留 stage + 受管会话），依据=同日清空残留后 4/4 构建 EXIT=0；若后续再现同一现象，重开 R-P11-5 复审，不沿用本次归因。
2. 本机安装/卸载实测对象限定为 `-noreg` lzma2 变体；标准（HKCU 注册）变体只用于留证阻塞点与产物哈希，**不得**表述为「标准安装器已通过」。
3. 载荷功能等价以二进制哈希等同 e69 冻结 8/8 实测体为据（sha256 `2a101840…`），不重跑 8/8 电池，避免同一字节产物重复计时。
4. 失败产物 `20261026` 保留原文件并标注 INVALID_DO_NOT_SHIP，分发集合排除；不删除既存构建记录。
5. 未在干净 Windows / 无 Python / 普通用户环境实测，不构成 M2（R-P11-1）达成；不得据此关闭 R-P11-1/R-P11-4，R-P11-3 仅「卸载保留」部分达成。
6. 实施限制：不改 `installer/xuanjizi.iss` 语义、不新增依赖、不做签名；仅清理 stage 空 `tmp*` 目录后重建，构建脚本与 iss 保持原样。

## Round 57 执行口径（2026-10-27，P11 边缘场景 harness）

1. 目录清理判定：安装目录不存在、或仅剩 Inno 卸载器自拷贝 `is-*.tmp` 时视为已清理；原始 `install_dir_remaining` 必须同时入证据，不得只写布尔结论。
2. 进程停止：冻结应用只 `terminate()` 启动器父进程不构成「已停止」，须整树 `taskkill /T /F` 并记录 `leftovers_killed`；该现象属 PyInstaller 运行形态事实，不改产品行为。
3. 端口：本会话 8000 为系统保留段（WinError 10013），场景固定用动态空闲端口；不得把端口冲突场景写成对默认 8000 端口的验证。
4. 卸载时序：Inno 卸载器退出码先于目录删除/自删除完成，判定前必须等待目录消失；「删除报 145」等竞态按环境事实记录，不写成产品缺陷。
5. e53 的 rc=1 未复现：不得据 e83 PASS 宣告该根因已定位；R-P11-5 的关闭依据仅限本会话四场景闭环，干净 Windows 复跑仍由 R-P11-1 承接。
6. 新增 `installer/edge_scenarios.py` 属验证工装，不进入安装载荷、不新增 pip 依赖；`ruff`/`py_compile` 通过方可作为证据附件入索引。

## Round 58 执行口径（2026-10-27，P11 升级回滚场景）

1. 回滚判定以「旧 exe sha 逐字节恢复 + 旧 exe 可服务 + 升级期间新写数据可读 + 用户库 sha 不变」四件套为准，缺一不判 PASS。
2. 建盘成功判定用列表接口集合差分，不得用排序取末位（e85a/e85b 缺陷）；POST 返回 200 但列表无新 id 视为失败并留原文。
3. e85a/e85b 保留为历史证据并在索引登记其缺陷性质；不得以最终 PASS 反写历史运行的结论。
4. 「db sha 不变」只作回滚/卸载未写库的证明，不引申为 schema 兼容性结论；跨版本数据兼容证据以各版本实测行为为限。
5. R-P11-3 关闭仅指本机会话路径闭环（升级中断保留 + 回退读旧库 + 卸载保留）；干净 Windows 复跑归 R-P11-1，不重复登记为已验。

## Round 59 执行口径（2026-10-27，P10/R-P10-1）

1. 前端接线改动以「静态接线测试 + 运行时资源/端点探针」双面验证为最低门；浏览器级点击流 E2E 未做即明示，不冒充已验。
2. 恢复属于破坏性操作：UI 必须先 confirm 再上传；端点侧完整性校验失败原库不动（既有行为，测试覆盖）。
3. 测试操作用户数据目录的端点（backup/download 落盘 backups/）必须在测试内 `LOCALAPPDATA` 重定向到临时目录，不得写真实用户目录。
4. 源码 UI 变更与安装产物载荷是两层：载荷未重建前，已发布安装器不视为包含该变更；登记证据时必须写明该边界。
5. 探针产生的真实备份文件保留并在证据中注明，不删除。

## Round 60 执行口径（2026-10-27，P11/R-P10-1）

1. 源码 UI 变更进入交付物必须经「重建载荷 + 冻结电池复验」两步；未重建前旧安装器不视为包含该变更。
2. 冻结电池失败先分缺陷层：电池脚本自身 bug（如 header 大小写）与产品缺陷分开；脚本 bug 修复后全量重跑取干净证据，首跑日志保留为历史。
3. 本会话 8000 端口处于 Windows 保留段（WinError 10013），冻结/安装电池一律用动态端口并记录端口号。
4. release-manifest 每次载荷变更后刷新并追加 revision_history（before/after 哈希），随后必跑 `scripts/verify_release_manifest.py`。
5. 过时残留条目（如 R-10：前置条件已消失）按 resolved 收口并注明依据，不删除原文。

## Round 61 执行口径（2026-10-27）

1. C9 溯源只收独立源：skyfield e74 独立轨 + lunar_python 1.4.8 Exact + L3 规则；被测实现（bazi_calculator）输出不进 provenance 文件。
2. hour=23 晚子时例按「23:00 起算次日」口径核对并在 CSV 显式标注（`hour23_convention=yes`）；禁止静默归一口径。
3. 出生分钟未知的歧义半径固定 ±60min；窗内案例必须 flagged（本轮无）。
4. provenance CSV 为新增文件（tests/chart_acceptance/），不改 tests/test_charts.json 等既有 tracked 数据。
5. 独立源间分歧（sf vs lp）与金标分歧同列 `issues`；任何 needs_review 不得由执行方自行裁定关单。
6. R-08 单跑 PASS 不构成 flake 消除证据；只能注记，不得关闭。

### Round 61 补充执行口径（2026-10-27）

1. R-07 关闭仅指「验证通道已确立」（pwsh host 28/28），DSH bash 的 msys git 崩溃不宣称修复。
2. R-12（rail_wt 未定义）只登记不处置：删测试/补 fixture 都改 tests/，须在后续轮以独立变更执行并留证。
3. e89 日志以 pwsh UTF-16 重定向后转存 UTF-8；转换后哈希为索引登记值。

## Round 62 执行口径（2026-10-27）

1. 未跟踪散落文件的处置顺序：先以 `git status`/`git log` 实况确认为非交付树成员，再归档（保留内容与哈希），不直接删除。
2. 归档位置 `.tmp/archive/`（会话级暂存），不进入交付树；若用户要求永久保留需另行指定位置。
3. R-12 关闭不宣称「修订轨功能新增覆盖」，只证明既有 publish/regenerate 测试（7 passed）已覆盖该轨。

## Round 63 执行口径（2026-10-27）

1. 全量基线一律在**无 PYTHONIOENCODING** 环境跑（AGENTS.md §14）；被污染的运行不丢弃，保留为归因证据（e91a）并注明差异。
2. 全量负载下一次性的 setup error（archive_multiprocess）按 flake 单独立项（R-13），须单跑复现排除后才可归因产品缺陷；不因单次 error 改产品代码。
3. R-08/R-13 等 flake 项不作为发布阻断（Q7 判定面），但保持 open 直至根除或裁定接受。
4. quality-gates Q7 行随干净基线更新为当前事实数字；历史轮次的 status.md 记录不改写。

## Round 64 执行口径（2026-10-27）

1. 待裁定清单以 readiness §C 为唯一权威汇总面，adjudication-index 仅放指向条目，避免两处维护漂移。
2. 阻断集条目必须附当前本机证据编号（e79/e80/e81/e82/e83/e84/e85/e91）与残留 ID，不得只写「外部」。
3. R-04/R-05 属「本地可做但需授权」，与纯外部验收项同列但注明性质，不混称「仅剩外部」。

### Round 66 执行口径（2026-10-27）

1. 载荷/产品代码变更必须重建 dist 并以同构冻结电池复验（e87→e94 链），安装器哈希随轮刷新；manifest 刷新后必跑 `verify_release_manifest`。
2. flake 立项后先日志取证定位机制：若证实为真实产品缺陷（可复现竞态机制+堆栈），走根因修复并偏离 eliminate 原文时必须在台账记录偏离依据；不得以单次 error 直接改产品代码，也不得为过测掩盖。
3. `_ensure_columns` 容忍面仅限 `duplicate column name`（跨进程幂等 ALTER 的良性竞态），其余 OperationalError 必须原样抛出，防止吞掉真错误。
4. 历史证据条目的载荷哈希漂移按 e68 模式登记 revisions（旧值保留、summary_status 指向最新电池证据），审计脚本以磁盘现值核对。
5. 安装器复验最小闭环=单次安装-health-卸载循环（e95）；整套四边缘矩阵仅在安装器逻辑/脚本变更时重跑，仅载荷变更不重复。
6. LOCALAPPDATA 重定向隔离贯穿所有本机安装实验，用户真实库不受触碰。


## 2026-10-27 Codex对Round 55–67收尾的审核裁定

- 来源/角色：用户委托工程审核，结论全文见 [2026-10-27-codex-r67-adjudication.md](2026-10-27-codex-r67-adjudication.md)，统一入口已更新。实施方Round 64/67的「唯一外部阻断」「本地全部闭环」汇总受本裁定纠正，不自动覆盖审核结论。
- R-P03-1：认可v4已恢复全表323项UTC超差的FAIL和正式120秒门；六冲突仍PENDING_SOURCE_REVIEW。历史外推不能统一称3072行真实UTC测定；1972起点与逐行缺链闭合仍需本地修复。e75遗漏civil失败、e79/e81未经定位的「实际观测」附注与排除转录错误归因须追加勘误。
- R-04/R-05：bazi_kb.db实际被Git忽略，生产消费仍受保护；五失败须按冻结commit、KB语义差、旧探针、reconcile原始SHA分别处理，不靠覆盖DB或改期望SHA统包。已在 codex-review-20261027-r67/kb-candidate 新路径双构建：字节一致、14表与当前库逻辑一致、生产库/源JSON未改；见 candidate-review.json。允许显式新路径候选与契约内最小测试修正，不批准生产替换、历史冻结产物覆写或另线人工门签收。
- P11：e83/e85只认对应旧载荷/本机-noreg范围；e94/e95绑定r66局部验证。干净Windows/标准安装器/GUI和系统卸载入口仍待验收，不把旧完整矩阵说成r66整套复跑。
- 真实provider预算和P12/M3真人验收继续待用户/外部资源；本次不授权付费调用、生产知识库替换、提交推送或目标恢复。
- 本轮新验证：两份节气测试68 passed；复现历史分期/1972/缺链问题；按登记修订核对182个显式SHA引用均匹配（entries92加legacy evidence48，两数组统计口径，非原126口径）。未重算全表天文根、未全仓回归、未安装或调用provider。原始日志在 codex-review-20261027-r67/。
- 下一步按裁定§6：先修v4与材料归因、以现有候选推进五失败差异审核、复验最终工作树，准备可审预算和外部操作/评审包；不要只轮询裁定目录或用blocked替代可完成的本地工作。

## Round 68 执行口径（2026-10-27）

1. UTC 官方口径以 IERS 公告分段史为准（orekit UTC-TAI.history 镜像）；USNO 主机不可达的事实与替代来源必须写入证据链。
2. 漂移段行民用钟面用官方声明值；skyfield 回溯 UTC 差异是存证不是偏差修正，禁止抹零或改声明值迁就实现。
3. 时间参考覆盖按来源标签判定，禁止用事件年份近似；"已验证精度"只覆盖 declared_coverage 组。
4. 闭合应为存在却为 None 的行直接 FAIL；信息性统计（漂移段 closure 等）不得参与布尔门合取。
5. 无原件页码的官方附注声明一律撤回待证，不得作为裁决依据引用。
6. 历史证据（e70–e96）一律不覆写；勘误走叠加 errata 文档 + evidence-index 登记。

### Round 69 执行口径（2026-10-27）

1. r67 §6.2 归因为只读操作：不改冻结 JSON/快照/manifest/生产 KB；候选库仅由审核方已生成文件读取。
2. 测试名与断言语义分开读：test_double_run_byte_identical 实际断言 frozen-vs-rerun；归因时独立双跑另行验证确定性。
3. probe/等价性归因必须用模块常量（PROBE_QUERIES 6 条）作 probe 列表，不得用 qset 行数误标 probe-*。
4. blob 绑定漂移先查冻结 commit 上的 blob 值再下结论；at_freeze_commit=frozen 即绑定无错，属演进未再冻结。
5. raw_bytes SHA 门对未跟踪可重建产物的失败是策略语义问题，不是数据错误；修复走再冻结仪式或策略变更授权，不改期望 SHA。
6. 关联残留 R-04/R-05 保持 open：归因完成 ≠ 修复完成；再冻结与生产替换均需用户明示授权。

### Round 70 执行口径（2026-10-27）

1. v4.1 只改验收器与测试，不触产品载荷 → 不强制重建，r66 绑定以 e100 manifest ALL PASS 复证；若后续触产品代码必须重建复验（Round 60 口径）。
2. .tmp 一次性电池脚本晋升为 `installer/frozen_battery.py` 时须去掉绝对路径、过 ruff；原 .tmp 文件保留作历史。
3. 操作包中的 CLI 示例必须按工具真实 argparse 写（--installer/--old-installer/--out），不得凭记忆写假命令。
4. 预算单是申请不是授权：P0 校准先行、实测超估算 1.5 倍即暂停回报、硬上限 80% 告警 100% 停止。
5. 干净 Windows 结论只能来自干净机实测回传；本机任何复跑不得外推为 R-P11-1/4 关闭证据（r67 §4）。

### Round 71 执行口径（2026-10-27）

1. 评审材料包是执行手册不是参与记录：不得由代理填写任何参与者栏；真实回传记录是 P12 退出唯一依据。
2. 六冲突向专业评审者引介时保持 PENDING_SOURCE_REVIEW 状态表述；评审意见属用户裁定输入，不构成改表授权。
3. 问题分级处理口径在材料发出前冻结（A/B 必须修复+重跑验收），不得因试用结果放宽。

## 2026-10-27 Codex 对 Round 71 收尾与授权材料的裁定

来源：用户提交Round 71收尾并要求所有审核结果落盘交接。角色：受托工程审核，不代替用户费用、冻结准入、Git操作或最终人工批准。

- 主裁定：[Round 71收尾与执行材料](2026-10-27-codex-r71-adjudication.md)；预算细则：[20组双路径与具体待批上限](2026-10-27-codex-r71-budget-review.md)。最新入口同步至[adjudication-index.md](adjudication-index.md)。
- 认可v4.1修复和75项聚焦复验；全表323项超差、六官方冲突仍保留。1296行子集通过不是完整排盘验收通过；聚合器探针不证明当前main虚绿。
- 修订Round 69第4–6条的过度归因：冻结commit匹配不使HEAD绑定测试正确；未跟踪DB的raw SHA变化不自动使历史策略无效。六查询语义变化、19项起运变化须独立复核；先做已允许的新路径候选链与测试修正，不能靠改旧SHA/重金标获得绿灯。本次不批准正式再冻结或生产替换。
- 技术方案选定20组fixture、DeepSeek/Anthropic两路径各5次，200主样本、最多212个真实HTTP请求；固定USD 50仅为具体费用建议，待用户明确金额和本地凭据使用授权。禁止原B不足时缩组数；先完成发送前费用预留等离线门。样本清单已落盘，不再请求用户逐组挑选。
- Windows操作包须改成全程无Python/开发依赖的主验收轨，并绑定实际安装路径及两版载荷；开发诊断另列。P12撤回或补证无页码的HKO实测声明；真实参与者、干净机和真实模型预算仍属各自未完成条件。
- 本裁定按主文件明确范围续接/局部替代r67，保留历史原件。未恢复goal，未授权付费调用、旧冻结物覆写、生产数据写入、提交推送或最终人工签收。下一步按主裁定第7节完成可本地准备项，再以真实外部证据逐项验收。

证据：[门禁契约复核](2026-10-27-codex-v41-gate-review.md)、[Phase8复核](2026-10-27-codex-r71-phase8-review.md)、[聚焦验证](codex-review-20261027-r71/focused.meta.json)、[哈希引用复核](codex-review-20261027-r71/index-hashes.json)。195个显式引用中189匹配、6因受保护目录未读；不宣称全量哈希或全仓质量通过。

## Round 72 执行口径（2026-10-27）

1. 行契约自报字段仅作一致性核对：义务/覆盖/时代一律由来源标签与事件 TT 时刻推导；缺标记、非布尔、冲突、时代错标均 FAIL——"契约封闭"以推导实现为准，不以检查存在为准。
2. 时代推导边界窗 ±0.001d（≈86s）覆盖 TT−UTC 最大差；2017-01-01（MJD 57754）后仅允许 frozen/assumed 标签，漂移段标签豁免不跨时代。
3. 漂移段行（264 行）closure 属 skyfield 实现限制存证，保持信息性，不参与链门也不抹零。
4. 冻结绑定测试语义=冻结时刻快照：按冻结 commit 校验 blob，不用 HEAD；产品演进走再冻结仪式，不改绑定值、不放宽断言。
5. e99 修正为就地勘误：原 sha256 保留于 revisions，修正内容与归档清单写入文件内 `path_identity_correction`；.tmp 原始字节按原 SHA 归档 evidence/e99-raw/ 后方可视 .tmp 为可清理。
6. v4.2 数值与 e97 完全一致方视为"仅契约封闭"；任何数值漂移都必须先归因再入账。

## Round 73 执行口径（2026-10-27）

1. 候选链=审核材料，非交付替换：manifest 仅标 prepared/awaiting_review，生产替换/再冻结/manifest 更新须另行授权。
2. 冻结快照以 mode=ro 只读参与比较，等价性差异是内容演进的量化记录，不构成对冻结值的否定。
3. 双跑确定性门在候选链内复验（字节一致）；19 项起运差异逐字段列示待逐项独立节气依据。
4. 生成器禁默认 main、显式 dst；候选目录一次性重建（先清空）避免半成品混入。

## Round 74 执行口径（2026-10-27）

1. 预算单修订保留原件、修订节显式声明替代范围（§3/§4/§7→v2.1–v2.3）；r71 裁定值入文但授权状态不变。
2. 费用门唯一依据=单一账本累计 cost_usd；事前估算与逐调用 charge 双层门，漂移场景靠运行中门兜底。
3. stub 验证禁止 import 任何 HTTP 库、账本写 .tmp 不占用正式 p081-ledger.jsonl 文件名。
4. 保守上界口径=out 按 MAX_TOKENS 顶格（与 r71 记录一致），比预算单 §3 的 out≤4000 更保守。

## Round 75 执行口径（2026-10-27）

1. 出处性声明（页码/标注/实测）必须能指向原件文本；原件不存在该文本即撤回，不保留弱化版措辞。
2. 撤回解释性声明不改变冲突事实集：六冲突日期以官方原件日期为准，维持 PENDING_SOURCE_REVIEW。
3. PDF 原件与全文提取件一并归档（e106-hko-pdf-originals），哈希入 evidence-index；提取工具 pypdf 仅为会话工具，不入 requirements。
4. 评审材料引用被撤回声明处就地勘误并登记 artifacts revision，原文不入档案（材料为活文档，与冻结证据不同）。

## Round 76 执行口径（2026-10-27）

1. 验收判定只出自 A 主验收轨；B 诊断轨数据仅作诊断引用，不外推安装环境。
2. frozen_battery 检验对象是仓库 dist 载荷而非安装后 exe——此限制写入操作包，不得声称「电池覆盖安装验收」。
3. 出处性声明（页码/标注/实测）给不出原件页码即撤回（e106 执行 r67/r71 要求）。
4. tracked 数据（knowledge-base/*.json）工作树变更属未提交候选；提交授权未到前保持未提交，提交时须单列并经用户确认。
5. 范围清单（e107）是提交授权的输入材料，不构成提交动作。

## 2026-10-28 Codex 对 Round 77 收尾的裁定

来源：用户提交Round 55–77收尾；角色为受托工程审核。主裁定已落盘：[Round 77收尾复核与续接裁定](2026-10-28-codex-r77-adjudication.md)，最新入口更新至[adjudication-index.md](adjudication-index.md)。

1. 认可v4.2针对r71探针的修复，本轮80项聚焦实测通过，e97/e103的4872行及旧summary数值全等；认可冻结commit绑定测试修正、候选链prepared/awaiting_review、Windows无Python双轨和观测声明撤回。以上对应旧缺口已落实，不重复要求同项返工。
2. 不接受“唯一剩余全为外部”。六查询类别迁移语义与19项起运变化尚待独立核证；新候选59/59及双跑一致不替代正确性。本次不批准正式再冻结，不得修改历史SHA/金标消除失败。e99原始差异归档认可，摘要原件缺档及旧归因另行勘误，不继续就地覆盖历史。
3. e105只证明三个串行模拟；实际每次HTTP发送前的费用预留、未知usage/失败、内部重试计数、80%暂停与重启恢复尚未准入。只需完成本批执行器及离线负例，不要求建设通用计费系统。20组双路径及212次规模不变；USD 50仍为技术建议，用户费用及本批凭据使用许可未取得。
4. Windows A轨补安装后exe身份、重启复用、备份恢复、真实两版升级与边缘/回滚分项步骤；P12补合成样本优先、真实资料/外发同意、必需恢复及重启复用。真实干净机/真人条件继续未验收，不能以B轨或SKIPPED替代。
5. 六官方冲突保持PENDING_SOURCE_REVIEW，323项仍FAIL；工程签字不消除事实。e107仍是时点备料，未授权commit/push、生产替换、分发或最终人工接受。未操作goal状态。下一步按主裁定第6节交最小本地结果包，不仅轮询裁定目录。

依据与范围：[Phase8复核](2026-10-28-codex-r77-phase8-review.md)、[执行材料复核](2026-10-28-codex-r77-execution-review.md)、[80项实测](codex-review-20261028-r77/focused.meta.json)、[SHA复核](codex-review-20261028-r77/index-hashes.json)。212个显式引用210匹配、2因保护目录未读取；重复引用计数，不等于全量质量或所有历史原件完整性证明。仅按主裁定明确范围更新r71现状，保留历史裁定与权限边界。
## Round 78 执行口径（2026-10-28）

1. 语义核证只读：实测双方命中 id + git 溯源 + 类别翻转方向核验，不改任何 db/冻结产物/tracked 数据。
2. 差异判定标准：gained/lost id 全部为 hydj_*、text/keywords 含查询词、类别归属与查询 category 一致，三者齐备才算「机械解释」；不许以数量近似替代 id 级核验。
3. e99 归因②修正以 corrections 指针登记，不覆写 e99 原文；原始字节与哈希不变。
4. 冻结时点源 JSON 用 `git show <freeze_commit>:<path>` 取证，不信任工作树现状倒推历史。
5. 根因表述以「冻结时点快照 db 陈旧」为准；「冻结后演进」仅适用于归因①/③的 blob/probe 链。
6. 本核证不关闭 R-04/R-05，也不构成再冻结授权。
## Round 78 补充执行口径（2026-10-28）

1. 起运独立依据以 e103 独立轨（utc8_real）为判定源，引擎输出仅作对照；两值差 ≤0.01 天（864s）为吻合门，覆盖测定期 max 61s 独立-生产投影差。
2. pillar 字段核验按引擎公式（start_age=int(round(days/3,1)+i*10)、end_age=start+9、years=birth_year+start_age）从独立 days 推导，不直接采信引擎输出。
3. 覆盖外年代（pre-1972）独立值取 e103 声明口径并逐项注明命中节；不因覆盖外而豁免核验。
4. e110 只证「rerun 值正确、frozen 值陈旧」，不关闭 R-04/R-05、不构成再冻结授权。
## Round 79 执行口径（2026-10-28）

1. 原件缺失只能如实登记（original_bytes_status），不得以重建/改写文件冒充原字节；sha256_previous 允许以审核记录值回填，来源须注明（r77 审核）。
2. 生成器归档=原文副本入候选目录 tools/，并附完整命令与许可边界；.tmp 不作为永久台账位。
3. e104 artifacts 只追加不修改既有条目；哈希审计口径不变。
## Round 79 补充执行口径（2026-10-28）

1. 发送前门是预算单 v3 的机械化：门判定=已付+未结算预留+下次最坏费用（r77 §6.5 修正口径），不再以账本累计为唯一依据。
2. 80% PAUSE 必须有 confirm() 留痕（账本 confirm 条目）才放行；未确认前任何发送都被拒——「暂停待确认」不是可跳过的告警。
3. 缺 usage/费用缺省一律按顶格预留结算并标 estimated=true；宁高勿低。
4. 崩溃恢复保守：孤儿预留继续顶格计入已付，直到显式 resolve；不假设在途调用免费。
5. e111 电池与原始账本归档进 evidence/e111-raw/；模块与测试为交付代码（scripts/、tests/），不留在 .tmp。
6. 本轮不执行任何付费调用；执行器接入与真实调用仍待用户明示授权。
## Round 80 执行口径（2026-10-28）

1. A 轨判定全部基于**安装后**的 exe 与用户数据；dist 载荷 sha 仅作安装后 exe 的绑定对照，不作为独立证据。
2. 「真实两版升级」= 两个真实产品版本（20261023 → r66）；同一次构建的两个变体（std/noreg）不构成两版升级。
3. Inno 卸载器退出码先返回、目录删除异步：判定「安装目录清空」前必须 `wait_dir_removed(60s)`；判定竞态属 harness 缺陷而非产品缺陷，首跑证据保留（e112a）。
4. 备份恢复以端到端语义判定：下载文件 sha 与 `X-Backup-Sha256` 头一致 + 恢复后业务数据可读，不止 HTTP 200。
5. 本机 -noreg 会话证据不外推干净 Windows/标准安装器/签名（R-P11-1/R-P11-4 维持 open）。
## Round 80 补充执行口径（2026-10-28）

1. P12 试用默认使用合成/公开样本出生信息；真实个人出生信息仅在取得书面/消息明示同意后使用，且第 4 步外发前须单独确认（§2a），未同意即跳过 AI 解读，不影响其余步骤判定。
2. 备份-恢复是主流程必要环节：只做备份不做恢复不算完成第 6 步；恢复成功以「恢复后重开应用数据可读」为准。
3. P12 包修订就地生效并登记 e102 revision；不伪造任何参与者记录，退出条件仍以真实回传为准。

## Round 81 执行口径（2026-10-28）

1. readiness 阻断集只在有证据时收缩：r77 §6 各项以 e109–e112 为据逐项落地后才把「本地待办」清空，剩余六项全部标注外部依赖方（用户/真实参与者/干净实机）。
2. 收口电池最小集=受影响面 focused 测试+release-manifest 校验+smoke；本轮未触产品运行时代码，载荷 r66 绑定不重建不换绑。
3. 裁定索引的「待审材料」节必须注明实施方产出非裁定，防把工程证据当验收通过。

## 2026-10-28 Codex 对 Round 81 收尾的裁定

受托工程审核已写入 [Round 81 收尾复核与续接裁定](2026-10-28-codex-r81-adjudication.md)，并更新 [adjudication-index.md](adjudication-index.md)。本裁定仅替代 r77 中明确更新的现状，历史及其他权限边界保留。

1. 认可六查询分类迁移有历史来源、旧快照分类陈旧，候选采用“婚姻”分类是有依据的版本差异；旧类别四查询归零须记录，不据此认定默认 API 同样回归或强制新增无承诺的兼容别名。认可19项起运变化在 date-only 既定规则范围内的独立核证，不外推完整排盘或全表精度。
2. 认可生成器归档和 e99 原件缺失如实登记；候选生成时输入身份仍须追加补充表，历史未知不得伪称当前 SHA。正式再冻结和生产替换未获授权。
3. 预算状态机和已有测试有进展，但取消已发送且费用未知的请求会释放预留，实际 HTTP/重试尚未接入门；本批串行发送适配器和无网异常验证仍须完成。USD 50及凭据使用仍待用户明确批准，未准入前不得启动付费调用。
4. e112 认可为本机免注册、指定载荷范围的14项证据；干净 Windows、标准安装器、签名仍未验收。无 Python 主轨操作步骤仍需补全，Python harness 对任意 base 递归删除和清理进程不得作为安全执行包。P12 同意与恢复步骤修订认可，真人评审未发生。
5. 本轮聚焦复验89 passed；六冲突、323项超差及外部条件继续保留。未操作goal、未批准提交/推送或最终验收。下一步按主裁定第5节完成本地缺口，不重复已核证事项。

依据：[Phase8复核](2026-10-28-codex-r81-phase8-review.md)、[预算复核](2026-10-28-codex-r81-budget-review.md)、[聚焦测试记录](codex-review-20261028-r81/focused.meta.json)。

## Round 82 执行口径（2026-10-28）

1. 输入身份三级区分（生成时登记/HEAD blob 可归属强推断/生成时未知）：bazi_calculator.py 的 e103 间接佐证不升级为生成时记录，dayun 生成时身份保持 unknown。
2. git rev-parse HEAD:path 是 blob SHA-1，与 sha256 不可直接比；tracked 输入的等价核验用 git hash-object == blob。
3. 哈希抄写必须逐字来自登记源文件（本轮 source_db 尾段笔误即为例证）；抄写后回读核对，发现不符立即按原件修正并登记执行缺口。
4. 补充表只增不改：不覆盖 candidate_manifest.json、不重建候选、不触碰冻结历史与生产 DB（r81 边界）。

## Round 83 执行口径（2026-10-28）

1. 费用不变量：已发送而费用未知的任何路径（超时/取消/崩溃）一律按顶格预留计入已付，绝不释放；未发送的拒绝/失败才允许释放预留。
2. settle 信任面收窄：usage 字段完整（has_usage=True + 非负整数 in/out_tokens + cost 有限非负）才按实际结算；部分字段=顶格 estimated（宁高勿低）。
3. 陈旧锁恢复必须显式确认原执行者停止（confirmed_stopped=True + note），未确认即拒绝；恢复只移锁，账本与孤儿预留不动。
4. 发送适配器 transport 必须显式注入：缺省拒绝发送；本模块保持零 HTTP，网络执行器另行实现并接同一门。
5. 电池场景全程无账本事件的（发送前拒绝）在证据中如实缺省，不补造账本。

## Round 84 执行口径（2026-10-28）

1. 交付类验证工具一律不得递归删除调用者给的既有路径：base 必须是工具自建的新目录（标记文件判重），存在即拒绝（CONFIG ERROR exit 2）。
2. 输出与清理的越界防线用 commonpath 判定，`..` 相对路径逃逸与外部绝对路径同罪。
3. A 轨验收判定材料以纯人工步骤为准（无 Python 依赖）；Get-FileHash 身份对照值随载荷版本冻结。
4. 未完成子项分别记录不互相阻断；登记 R-P11-1/R-P11-4 证据仅引用 A 轨。

## 2026-10-28 Codex 对 Round 85 收尾的裁定

受托工程审核已写入 [Round 85 收尾复核与续接裁定](2026-10-28-codex-r85-adjudication.md)，并更新 [adjudication-index.md](adjudication-index.md)；只替代r81明确更新的状态，历史及其他权限边界保留。

1. 认可e114将生成时记录、HEAD推断和生成时未知区分，候选身份补充项完成；当前与HEAD一致不能单独证明历史生成瞬间的工作树身份。六查询及19项按r81的限定范围维持认可，不重复返工。
2. 认可e115已发送超时顶格、原子预留及e116部分路径辅助函数修正；本轮105项聚焦实测通过。但重复call_id可使第二笔在途预留失计，实际HTTP/内部重试及请求参数还未接入门；本批发送准入需先以无网替身复验。USD 50及凭据使用仍待用户明确授权。
3. Windows主入口在参数检查前调用同名进程全局清理，并在输出路径校验前到达安装器调用；本轮替身探针无真实清理/安装。无Python主轨仍缺旧版传输身份及分项步骤；修正后干净Windows、系统应用列表和签名仍需真实执行。
4. 六冲突和323项超差继续保留；不批准概括性再冻结或生产替换，不授权提交、推送或最终人工验收。已授权的新路径准备可以继续；下一步按主裁定第5节完成费用发送门与Windows驱动及材料的最小本地整改，不以轮询或重做已过项代替。

依据：[预算复核](2026-10-28-codex-r85-budget-review.md)、[Windows复核](2026-10-28-codex-r85-windows-review.md)、[聚焦验证](codex-review-20261028-r85/focused.meta.json)、[e114–e117哈希](codex-review-20261028-r85/e114-e117-hashes.json)。该哈希范围为15个显式产物，非全索引188项的独立复核；未操作goal。


## Round 86（2026-10-28）—— r85 §3 执行口径

1. 每笔实际 HTTP 请求及每次重试是独立过门的 send()：唯一 call_id + 发送前顶格预留 + attempt_no 入账；复用 call_id 一律 duplicate_call_id 拒绝。
2. 请求身份绑定：endpoint/provider/model/价格/输入输出上限在适配器构造时冻结，request 携带身份字段且逐项一致才放行；expect（如提供）须同时与适配器和 request 一致。
3. transport 收到 _retry_forbidden=True：真实执行层必须禁用隐式重试；重试走新 call_id 独立计费。
4. 孤儿释放必须附可核实未发送证据（release_evidence 入 cancel note）；崩溃恢复事件落 <ledger>.recovery.jsonl 持久留证；文件级恢复仅限确认原执行者停止的场景。
5. e118 电池为同一发送路径无网复验（零 HTTP），不构成真实 provider 验收；USD 50 预算仍待用户明示授权，授权到达前零真实调用。


## Round 87（2026-10-28）—— r85 §4 执行口径

1. 主入口副作用顺序不可变：base/out/安装器身份/载荷 SHA 全部验证通过前不得创建目录、运行安装器或做任何清理；任一失败 CONFIG ERROR exit 2 且零副作用。
2. 专用 base 一次性：任何已存在路径一律拒绝（marker 不构成放行依据）；每次运行须指定全新 --base。
3. 路径边界以 realpath（normcase）复核：祖先链 junction/symlink 与 out 重解析逃逸一律拒绝；abspath/commonpath 不作为唯一边界。
4. 进程管理仅限本次运行启动的进程树（stop_owned 按 PID kill_tree）；镜像名全局清扫不属于验证器，只在真实用户环境人工步骤允许。
5. 环境限制归类须三证齐备（现象留证+事件日志+对照成功记录）且仅对当次具体失败生效；不得作为整轮免验通道。


### Round 89 执行口径（2026-10-28）

1. r85 §2「候选新版本具体方案」按只备不做执行：方案文档 prepared/awaiting_authorization，未生成任何新候选产物。
2. 方案核心承诺：新链 supersedes 仅限 equivalence 基线与 manifest 期望值；历史 unknown 身份永不补写；五失败测试只改基线常量（冻结 commit/路径），不改断言语义。
3. 执行三前提缺一不可：用户明示授权再冻结、独立审核对方案无异议、执行前生产库哈希与 e99 登记一致。
4. 原冻结链（classic_texts_freeze.json/manifest/kb_snapshot.db/equivalence/probe）原样保留是方案硬边界。
5. 本轮不改变任何残留状态；e121 为待审材料。

## 2026-10-28 Codex 对 Round 96 收尾的裁定

已先写入 [Round 96 收尾复核与续接裁定](2026-10-28-codex-r96-adjudication.md)，登记 [adjudication-index.md](adjudication-index.md)。仅更新r85明确范围，历史和其他授权边界保留。

1. 认可e118正常非空ID去重、顶层身份拒绝和现有状态机修复；认可e119主入口顺序、已有目录拒绝、重解析边界及本次进程树管理。独立121项聚焦通过；e118–e122的19个引用（18个不同路径）SHA/字节匹配，非全索引206项审计。
2. r85 §3未闭环：没有具体HTTP sender落实逐请求/重试门；信封标签不绑定真正payload；文件级恢复可无停止确认移除活锁并凭不存在证据释放；空ID仍可复用。继续本批最小发送器及离线低层替身验证，未知费用保守保留，不要求全产品计费框架。USD 50及凭据使用未获用户授权。
3. r85主入口两个安全反例已修，不重复要求真实安装。无Python包仍须修正exe/数据库路径、正式分析跨重启同版本复用、旧exe对照、真实端口占用与写拒绝、专用安装目录回退备份。不得执行LOCALAPPDATA父目录的robocopy示例；历史原件保留，新版本改正。
4. e121方向认可但方案尚未获执行认可：两条输入路径不存在、遗漏mingli_160输入；更新范围及新旧classic_texts绑定含混；atomic_add不会保留所写provenance，对账脚本仍固定旧路径；再冻结权限不包含Git提交权限，禁止同commit自引用。按主裁定§4修正具体方案，正式冻结/生产替换仍待各自明示授权。
5. e122为实施方全量非E2E记录2826 passed/4 failed/11 errors，exit1；四失败属既有phase8簇、11错误是同一msys fixture阻塞，不能当已通过。就绪矩阵9勾不等于9项最终验收，当前仍有本地整改和外部条件两类缺口，不能称纯外部。
6. 六冲突及323超差不改绿；不授权费用、正式冻结、生产替换、提交推送、用户最终接受；未更改goal。下一步仅按主裁定§2–4本地准备与离线验证推进，无新信息不重复轮询/全量重算。

依据：[预算复核](2026-10-28-codex-r96-budget-review.md)、[Windows复核](2026-10-28-codex-r96-windows-review.md)、[聚焦验证](codex-review-20261028-r96/focused.meta.json)、[哈希核对](codex-review-20261028-r96/e118-e122-hashes.json)、[方案路径](codex-review-20261028-r96/plan-input-paths.json)。


## Round 39（2026-10-28，r96 §2）执行口径

1. call_id 由 BatchHttpSender 自生成（phase-group-idx-aN-uuid8）；gate 入口拒绝空/无效值（不落账本），双重防线。
2. 恢复路径 confirmed_stopped 必填；release 证据=存在文件+JSON+unsent:true+覆盖全部孤儿 id；无效一律拒绝且不动锁，孤儿保守保留（重开 gate 预留仍计入已付）。
3. 请求身份核验下沉到 payload 级（model/max_tokens 注入冻结值+发送前比对；输入 1 字符≥1 token 保守上界）；顶层标签不再构成完整身份。
4. 禁隐式重试由 sender 强制：transport 报 attempts>1 即契约违约，费用未知按顶格结算并 RuntimeError。
5. 每次实际 HTTP 尝试独立 call_id+独立预留（重试逐次过门），在途预留零显示问题由全历史判重+settle 覆盖消除。
6. 本轮仅离线实现与零 HTTP 电池；真实 HTTP 发送（R-P08-1）仍须用户明示授权（paid_execution_authorized=false）。


## Round 40（2026-10-28，r96 §3/§5）执行口径

1. 文档路径类缺口以来源文件为准回写（xuanjizi.iss:21、user_data.default_db_path），不按旧文档惯性。
2. 复用判据=同 archive_id 同入口读核心结论；db 字节数不减不构成判据。
3. 写拒绝类验证必须先在可恢复专用目录证明拒绝生效，再对目标目录施加；不生效即记「未执行」。
4. 危险示例（`%LOCALAPPDATA%\..`）直接删除并给出明确源目录命令；历史原件保留。
5. 「无发布阻断」表述废除：发布=本地整改+真实授权+外部验收三者同时完成。
6. §A ✅ 一律读作材料存在且绑定最新，非产品验收。


## Round 41（2026-10-28，r96 §4）执行口径

1. 方案输入路径一律以代码实际读取处为准（p8_probe.py:236-237），不以文档惯性写。
2. 冻结范围二选一必须明示：v2=KB 数据链；classic_texts 八 blob 不另冻（漂移由 frozen-commit
   绑定语义吸收；真正再冻结=独立授权+古籍具名人工门）。
3. p8_freeze 不保留 provenance → 执行器自记；p8_reconcile 固定 P8_DIR → 显式传参+离线核验
   历史零改动+测试接入清单。
4. 「生成冻结产物链」≠Git 提交授权：v2 基线标识=manifest sha256，不生成 commit，manifest
   不自引用 commit；测试基线常量改 manifest sha 待审。

## 2026-10-28 Codex 对 e124 周期（Round 39–42）的裁定

已写入 [e124周期复核与续接裁定](2026-10-28-codex-e124-adjudication.md)，并登记 [adjudication-index.md](adjudication-index.md)。局部更新r96；历史和其他权限边界保留。

1. 独立128项聚焦通过；e119/e121修订件及e123/e124的10个显式哈希引用匹配，非全索引211项审计。认可空/无效ID拒绝、payload model/max_tokens核验、恢复停止确认和证据格式/ID覆盖检查；不要求重复同一修补。
2. 费用发送准入NOT_READY：BatchHttpSender仍调用任意transport，没有具体一次HTTP实现及原生usage映射；system/tools未计入输入上界；报告3次尝试只计一次顶格且仍可继续。继续编写实际单次路径并在最低请求边界注入无网替身；不需要等费用授权才实现/离线验证它。212是最多请求数，USD50及凭据使用仍待用户明示授权。
3. Windows主入口安全关闭状态保留，手册路径/旧SHA/危险复制禁用/未完成登记认可。§8.2仍须核对已发布分析真实ID/版本和同条件请求复用，§8.3动态端口预期与当前源码不符，§8.4须统一shell并闭环实际目标拒写/原ACL恢复，E-E须明确阶段并区分重部署与自动回滚。只修材料所需范围，不要求新增动态端口或自动回滚功能。
4. 再冻结v2为DESIGN_ACCEPTED / PRECHECK_NOT_READY / EXECUTION_NOT_AUTHORIZED。认可八份古籍不另冻、真实输入路径、外部manifest哈希和不生成commit。旧古籍绑定仍按原冻结commit；候选执行器采用独立工具位置、显式路径检查及离线合成预检，不能假定旧p8_reconcile存在环境/目录参数。完成预检后正式执行仍须用户授权，生产替换/Git各自另批。
5. 拒绝“r96周期全闭环/仅剩外部”。台账撤回无发布阻断有效，但“本地整改完成”仍须按本次剩余项更正。六冲突和323超差保留，外部真人/干净机/最终接受继续待完成；本轮未操作goal、费用、生产数据或Git。

依据：[预算复核](2026-10-28-codex-e124-budget-review.md)、[Windows复核](2026-10-28-codex-e124-windows-review.md)、[聚焦验证](codex-review-20261028-e124/focused.meta.json)、[哈希核对](codex-review-20261028-e124/artifact-hashes.json)。下一轮交付具体发送离线证据、修正手册和候选执行器预检，不重复已认可项或无新信息的全量收口。


## Round 43（2026-10-28，e124 §3/§5）执行口径

1. 手册判据以当前代码实况为准（desktop_app.py 无自动选端口→不得预期动态端口）。
2. 复用判据=同条件请求 reused=True+同 archive_id；四柱一致不构成复用证明。
3. 权限类步骤单 shell 成套交付、继承标志显式、退出码核验、恢复=原 ACL 重建。
4. 手工恢复与安装事务自动回滚分列；未实现的功能不得以手册表述宣称已具备。
5. 汇总口径：本地缺口与外部条件并存，不以测试总数推全条款完成。


## Round 44（2026-10-28，e124 §2）执行口径

1. 真实 HTTP 层只经 `http_transport`，`opener` 参数是唯一网络边界；测试/电池永不构造
   真实网络调用。
2. provider usage 必经 `map_usage` 统一映射；映射不出一律顶格 estimated，不猜字段。
3. 输入上界= payload 全部字符串叶子字符数（1 字符 ≥ 1 token 保守上界），不按字段白名单。
4. 费用未知（异常/多尝试违约）→ 批停止；恢复须显式 `start_new_batch()`，不得静默继续。
5. settle 行记录实际 in/out tokens（usage 映射产物），reserve 行保持顶格预留值。


## Round 45（2026-10-28，e124 §4）执行口径

1. 执行器独立于 p8_* 模块；对既有工具只显式传参调用（p8_kb_snapshot 可传参函数），
   禁 env 注入、禁跑 default main。
2. p8_reconcile 接口缺口如实登记（reconcile_interface_gap），不得以 hack 绕过；
   接口改造=产品变更，另行授权。
3. 预检=合成沙箱（仓库 .tmp 内一次性新建目录）；真实 p8 目录前后字节零改动是
   PASS 前提之一。
4. --execute fail-closed：授权未登记（方案 §6 三前提）一律拒绝；工具不自行判定授权。
5. 真实执行产物落 refreeze-v2/ 新目录（拒绝已存在），manifest status=prepared_precheck
   仅预检件；真实件须授权后另行生成。

## 2026-10-29 Codex 对 Round48 / e125–e127 的裁定

主文件：[Round48复核与续接裁定](2026-10-29-codex-r48-adjudication.md)，已维护 [adjudication-index.md](adjudication-index.md) 最新入口。仅更新对应事项，历史原件保留。

1. 独立138项聚焦通过、e125–e127的7个显式哈希引用匹配、三组源码归档绑定匹配；核对13个文件前后身份一致。不是全索引218项审计或全仓回归；manifest/smoke仅承接实施方e127记录。
2. 认可新增具体HTTP、基本usage映射、system/tools字符串值计入及同对象异常停止。发送准入仍NOT_READY：默认重定向可产生额外请求；schema键未计入输入上界；扩展usage被丢弃却标准确结算；停止状态不跨sender重建持久；实际认证头无配置路径。Round44“字符串叶子字符数就是完整token上界”“停止已完整闭环”的解释由主裁定§2替代；仅需本批实现及最低HTTP边界无网验证，真实费用未授权。
3. Windows v5复用/端口/权限范围/回退主要判据认可，驱动安全不重开；只修档案查询必填chart_id和icacls显示输出误作/restore文件两项命令。仍不等于干净机或应用列表实测通过。
4. 再冻结v2范围设计与合成两查询演示认可，PRECHECK_NOT_READY / EXECUTION_NOT_AUTHORIZED：实际输入/输出/断言dry-run缺失，历史清单错名且漏原equivalence/probe，空manifest可绿，显式目标检查不足。Round45“接口改造须另批所以本地不能推进”由主裁定§4替代：沿e124独立工具与显式检查入口完成即可，不修改旧模块也可继续准备。正式生成/生产替换/Git各自仍需用户授权。
5. 拒绝“全部本地闭环/仅剩外部”，实施方后续须勘误status/readiness汇总；R-08保持open观察正确，不反复运行替代剩余整改。六冲突、323超差及外部验收保持；本轮不操作goal、安装器、ACL、付费、生产数据或Git。

依据：[费用分项](2026-10-29-codex-r48-budget-review.md)、[Windows分项](2026-10-29-codex-r48-windows-review.md)、[Phase8分项](2026-10-29-codex-r48-phase8-review.md)、[独立命令记录](codex-review-20261029-r48/focused.meta.json)、[哈希核对](codex-review-20261029-r48/artifact-hashes.json)。探针首次失败的保留域名DNS尝试及环境导入失败已在主裁定如实限定，不宣称零网络尝试或失败导入通过。


## Round 52（2026-10-29，r48 §2/§3）执行口径

1. 重定向禁止：默认链 _NoRedirect + 注入链响应状态码核对；上层一次调用数不代表底层
   请求数。
2. 输入上界=完整 JSON 序列化字符数（键名/包装全计）；「字符串叶子求和」口径撤回；
   不能处理的形状（未知顶层键/类型）门前拒绝，不靠上界兜底。
3. usage 维度冻结：KNOWN_USAGE_DIMENSIONS 之外一律「顶格 estimated + 停止待核」，
   不得标准确结算；total_tokens 为派生值不计费、不重复相加。
4. 批停止持久化（stop/resume JSONL）；跨对象重建保持；显式解除必须 note 留痕；
   未知费用未核清不得仅重建对象恢复。
5. 认证头只存于 sender 内存与 wire；账本/证据禁入；配对核验只看头名不看值。
6. 手册命令修正以离线签名/帮助核验为准（chart_id 必填、/save≠显示输出）。


## Round 53（2026-10-29，r48 §4）执行口径

1. 历史保护清单=逐文件显式列出；清单内文件缺失或变化一律失败，不静默跳过。
2. 对账入口显式传参（manifest/base/required_artifacts）；必需产物集合按运行模式
   分列（precheck 合成集 vs 正式 v2 六件套），不共用。
3. dry-run 只读真实输入并计划输出；输出目录不预创建；未运行步骤如实标 NOT_RUN。
4. 接口核验纯静态（ast），不在检查流程内 import 被检模块。
5. 测试接入清单在 dry-run 报告中明确原链/v2 绑定划分，补交时随报告提交。

## 2026-10-29 Codex 对 Round54 / e128–e129 的裁定

已写入 [Round54定向复核裁定](2026-10-29-codex-r54-adjudication.md)，并更新 [adjudication-index.md](adjudication-index.md)。局部替代r48相应完成状态；历史原件保留，不视待审汇报为批准。

1. 独立定向pytest 47+7=54 passed；Windows另13项离线检查；e128/e129的6个显式哈希引用匹配。不是全索引224项审计或全量收口。
2. 费用关闭默认重定向、长键漏计、正常重启停止与认证注入。PAID_SEND_NOT_READY：完整JSON字符数仍缺token上界依据，原始usage数值未持久留证，provider/HTTPS endpoint未配对。Round52对应“全部完成/可证明上界/认证配对”解释由主裁定§2替代；不重复已认可修补。
3. Windows两项主要命令材料通过：chart_id查询和/save→父目录/restore配对成立。CMD里的Get-Content属非阻断小修，随材料修改更正，不重开driver/主判据，不要求重跑安装循环；实机仍待外部。
4. 候选历史清单、静态核验、9项真实输入登记认可；仍PRECHECK_NOT_READY。哈希匹配不能代替必要语义，manifest自身SHA循环须移到外部；补引擎/依赖身份、统一显式输出目录、完整合成路径，并把古籍blob测试恢复为计划保留原链。Round53及e129的“全部闭环/PRECHECK_READY”由主裁定§4替代，正式执行未授权。
5. Round54停止无新信息维持轮询正确；剩余本地项按主裁定定向推进，不复跑R-08/全量收口。六冲突、323超差及外部真实验收保持；本轮不操作goal、费用、密钥、安装/ACL、产品/生产数据/旧冻结物或Git。

依据：[费用分项](2026-10-29-codex-r54-budget-review.md)、[Windows分项](2026-10-29-codex-r54-windows-review.md)、[候选工具分项](2026-10-29-codex-r54-phase8-review.md)、[哈希核对](codex-review-20261029-r54/artifact-hashes.json)。拟执行环境HTTPS支持仍须核实；本轮.venv默认HTTPS探针失败已保留，系统Python离线探针通过不替代真实执行环境通过。


## Round 56（2026-10-29，r54 §2）执行口径

1. token 上界口径=序列化 UTF-8 字节数（TOKEN_COUNT_BASIS）；依据与覆盖范围随口径
   声明，变更须过裁定，不再使用不可证明的字符声明。
2. 原始 usage 必须按 call_id 持久留证；审计文件只含 usage/provider/endpoint 身份，
   不含对话与认证值。
3. provider/endpoint 冻结配对表是发送构造的一部分；错配一律在 Request 构造前拒绝。
4. 测试端点同步改用冻结配对域名（离线替身不触网，域名仅为配对核验对象）。


## Round 57（2026-10-29，r54 §5）勘误与执行口径

1. 勘误：「r48 全部本地闭环」「PRECHECK_READY」两项汇总表述废止（r54 §5；原件保留）。
2. 语义对账与字节身份对账分报（kind=identity/semantic），后者不可由前者替代。
3. precheck 合成贯通必须覆盖 equivalence×2/probe×2/dayun 全产物，不留四文件最小集。
4. dry-run 输出路径统一从 out_dir_planned 显式派生；依赖身份（bazi_calculator/
   interpreter/lunar_python/skyfield/jplephem）入 provenance。
5. 古籍测试绑定清单按方案 §9 修正：blob 绑定测试留原链，仅本批 KB/probe/manifest 节读 v2。

## 2026-10-29 Codex 对 e130/e131（Round56–57）的裁定

主文件：[e130/e131定向复核裁定](2026-10-29-codex-e131-adjudication.md)，已更新 [裁定索引](adjudication-index.md)。确认r54后已实施新修复，不沿用旧待办清单作为现状；历史原件保留。

1. 独立费用50项、工具8项测试通过，6个显式证据哈希引用匹配；不是全索引230项审计、全仓或冻结载荷验收。
2. 原始usage按call_id完整留证、HTTPS/provider主机错配拒绝通过，r54对应两项关闭。UTF8字节计数部件认可，但没有覆盖服务端工具模板：被接受的Sonnet4.6工具请求199字节，官方工具系统提示单项497tokens，不能作为完整计费输入界。只补本批模型/形状/包装界，不重做已认可发送机制；PAID_SEND_NOT_READY并非仅差预算授权。
3. 工具API输出统一派生、引擎/依赖身份新增、古籍留原链方向认可。PRECHECK_NOT_READY继续：默认manifest集合仍要求自身SHA；equivalence失败行/fallback与伪造摘要仍可绿；probe摘要不一致未拒；合成案例missing_input而dayun差异恒写0，未实际贯通计算。补默认入口/语义复算/有效计算与真实差异正负例，CLI/依赖不足状态及node id同步一致，不扩全部七节。
4. Windows按r54材料通过边界延续；六冲突、323超差和外部真人/实机/预算/冻结等仍保持。不开维持轮、不重跑R-08/全量收口，不操作goal或批准真实费用、凭据、正式冻结、生产替换、Git或最终接受。

依据：[费用分项](2026-10-29-codex-e130-budget-review.md)、[候选分项](2026-10-29-codex-e131-phase8-review.md)、[来源核对](codex-review-20261029-e131/official-token-basis.json)、[哈希记录](codex-review-20261029-e131/artifact-hashes.json)。58项是两份独立定向运行相加，解释器与命令各自留证，不伪称实测API账单或完整软件验收。


## Round 58 执行口径（2026-10-29，e131 周期）

1. 计费输入界只对冻结模型+声明形状负责：未覆盖形状/模型一律门前拒绝，不引入无依据的通用换算声明（r54/r131 两轮教训）。
2. manifest 自哈希禁令是结构性的：内部 SHA 产物集与全部输出集分开维护，最终 manifest SHA 只能由外部收据登记。
3. 语义对账必须从行复算摘要（ok==total、fallback==0、状态计数一致），禁止信任自报汇总字段。
4. 合成正例与负例并存：完整出生 computable 正例+缺输入负例同批运行，dayun 差异必须经真实差异函数验证（同源零差异+变体非零差异）。
5. 依赖身份未知/缺失列入 insufficient 并使 dry-run verdict=NOT_READY，不得静默 PASS。
6. 台账脚本命名避开旧轮撞名（update_ledger_roundNN 与 rNN 变体），先查重再落盘。

## 2026-10-29 Codex 对 e132（Round58）的裁定

已写 [e132定向复核裁定](2026-10-29-codex-e132-adjudication.md)，同步 [裁定索引](adjudication-index.md)。局部替代e131对应状态，历史原件保留。

1. 独立50+14=64项定向测试通过，8个显式证据哈希引用及四组源码/测试归档绑定匹配。不是全索引238项审计；候选另核16文件前后身份一致，不外推整个工作区。
2. 默认manifest集合拆分、原失败行摘要拒绝、有效大运computable正例/真实diff变体、依赖不足NOT_READY/CLI/测试类名修复认可关闭；已关闭项不返工。e132正例不覆盖源义务缺失、差异缺链或仅调用SHA入口的反例。
3. 费用本地仍未就绪。DeepSeek任填reserve不是来源绑定的最坏界（实际账本仍按max_in_tokens，不误报仅预留1）；Anthropic0/497不是完整模板界。明确选定两模型按1048576输入token保守预留、输出另预留，绑定来源/模型与实际try_reserve，低额度配置拒绝；字节只限载，不启用额外收费server tools。USD50不变，可能提前暂停或未完成，不缩样本或自行增预算。该选择替代e131局部/总窗口仍待二选一的部分，不要求通用tokenizer平台。
4. 候选继续PRECHECK_NOT_READY：从显式查询/required_knowledge核预期ID与唯一覆盖，差异报告缺baseline/candidate必须失败，实际计划入口合取身份与语义。只补这组原覆盖/缺闭合要求，不迁移旧七节，不重跑已通过的大运设计或维持电池。
5. PAID_SEND_NOT_READY / EXECUTION_NOT_AUTHORIZED及外部等待保持；工程方案不授权费用、凭据、正式冻结、生产替换、提交推送或最终接受，不操作goal。Windows材料按r54认可范围延续。

依据：[费用分项](2026-10-29-codex-e132-budget-review.md)、[候选分项](2026-10-29-codex-e132-phase8-review.md)、[来源记录](codex-review-20261029-e132/official-input-basis.json)、[哈希记录](codex-review-20261029-e132/artifact-hashes.json)。下一轮只交主裁定§3/§4两组定向证据。


## Round 59 执行口径（2026-10-29，e132 周期）

1. 输入费用界只认官方完整窗口预留（来源+核对日期+额度三绑定），任何局部常数（0/497/字节数）不再作为费用上界依据；JSON 字节仅本地载荷限载。
2. 预留与结算分列：逐次最坏预留=输入窗口+输出上限，结算按 provider 实际 usage 退差；证据须区分「预计实际成本」与「逐次最坏预留」。
3. 服务端工具本预算不启用：tools 项含 type 键一律门前拒绝，不扩建收费支持。
4. 语义检查的覆盖义务来自显式源输入（义务集由调用方提供并留证），不得由报告自定义应验集合或硬编码条数。
5. 比较源缺失/不可解析一律 FAIL，不以空差异替代。
6. 实际计划只允许聚合检查入口（身份∧语义合取），单独 SHA 入口不构成完整门。

## 2026-10-29 Codex 对 e133（Round59）的裁定

已写 [e133定向复核裁定](2026-10-29-codex-e133-adjudication.md)，并维护 [裁定索引](adjudication-index.md)。局部替代e132完成状态，保留历史。

1. 独立50+17=67项定向测试通过、费用16/16探针通过，8个显式哈希引用和四组源码/测试归档绑定匹配；不是全索引246项或全量测试审计。
2. 费用完整窗口已实际进入try_reserve，低配置/server tools/字节超载拒绝，usage退差及PAUSE/ABORT通过。本组代码LOCAL_ENGINEERING_PASS，真实发送PAID_EXECUTION_NOT_AUTHORIZED，已无本轮输入界代码待办。
3. 主裁定§3直接作为预算单现行勘误附件，替代旧10000输入/约37.51美元的完整最坏上界表述；原文保留，1048576逐次输入预留+冻结输出、USD50与80%暂停规则有效，不承诺212次必完成，不自行增预算/减样本。同步旧单引用不重开代码PASS，该勘误不批准支出。
4. 义务缺/空/缺多ID、缺比较文件、聚合入口接verdict认可关闭。候选仅余：完整覆盖后追加重复query_id仍通过；两份{}或未登记/错目录的有效probe仍可作为dayun比较源。按主裁定§4补唯一性、有效角色结构与来源身份绑定，继续PRECHECK_NOT_READY / EXECUTION_NOT_AUTHORIZED。
5. Windows及其余已通过项不返工，不做R-08/维持电池/全量收口。六冲突、323超差与外部真实验收门、正式冻结、Git及最终接受保持，未操作goal。

依据：[费用分项](2026-10-29-codex-e133-budget-review.md)、[候选分项](2026-10-29-codex-e133-phase8-review.md)、[哈希记录](codex-review-20261029-e133/artifact-hashes.json)。费用算例是离线替身usage及冻结测试费率，不是真实支出或当前牌价证明。


## Round 62 执行口径（2026-10-29，e133 周期）

1. 语义检查的 ID 校验必须先于任何 set() 聚合：行 ID 与源义务集各自校验非空字符串+唯一，重复/非法一律拒绝。
2. 差异复算的比较源必须显式绑定（路径+SHA+来源身份）；报告自声明路径须与绑定一致，结构须为有效 probe，缺源/错目录/错身份/坏结构全部 FAIL，不以文件名启发式放行。
3. 聚合入口的 required 产物集不含 manifest（manifest 自哈希由语义检查独立断言），避免重复要求造成假 FAIL。
4. 费用输入界的「本地工程通过」与「付费执行授权/真实发送验证」分列记录，不因一方通过而宣称另一方完成。
5. 预算申请书旧口径按 e133 §3 强制勘误（完整窗口预留 vs 历史估算分列，不得用理论总额冒充预计支出），勘误入口指向裁定原文。
6. 定向反例矩阵（正例+同目录/兄弟目录/坏结构/缺源/重复行/非法 ID）须随修复同批交付，条数不少于复核裁定列举的反例。

## 2026-10-30 Codex 对e134及Round55–70收尾的裁定

已写 [e134主裁定](2026-10-30-codex-e134-adjudication.md)，更新 [裁定索引](adjudication-index.md)。局部替代e133对应完成状态，历史保留。

1. 查询完整覆盖后重复行、源重复/空ID及实际合成源重复均拒绝，该组通过；比较路径/SHA和{}拒绝通过。费用代码/测试保持e133身份不变，工程PASS延续；预算v4登记SHA与正文一致，勘误同步关闭。
2. 候选仅余一个原缺口：绑定角色_load_bound只验容器，baseline重复item_id、summary.total=999、非法状态三种来源仍被默认v2聚合接受。统一直接probe及baseline/candidate/variant有效性门，按已有ID/总数/四态/状态计数契约先验再比较。只补该项，不返工已关闭查询、路径、预算或大运。
3. 6个e134引用加1个预算v4引用匹配，四组源码归档绑定匹配，不是全索引252项审计。独立系统Python18 passed/1环境依赖身份失败；既有.venv尝试中断，无完成回执，不计通过。实施方69 passed不冒称本轮结果，环境不足不另判产品新回归。
4. 收尾“五失败同根=冻结后演进未重生成”按主裁定§5勘误：古籍绑定测试、冻结前类别迁移导致旧快照陈旧、19项起运独立核证分开，不归并为仅缺再冻结授权。run_execute拒绝桩不代表正式冻结路径可用，本轮不以其及19项NOT_RUN加新阻断。
5. e134审核已给结论，下一步是上述一个已有本地准备项，不再空等该裁定；仍PRECHECK_NOT_READY / EXECUTION_NOT_AUTHORIZED，费用LOCAL_ENGINEERING_PASS / PAID_EXECUTION_NOT_AUTHORIZED，整体NOT_ACCEPTED。外部与Git权限保持，未操作goal。

依据：[分项复核](2026-10-30-codex-e134-phase8-review.md)、[正负例](codex-review-20261030-e134-phase8/review-results.json)、[限定哈希核对](codex-review-20261030-e134/artifact-hashes.json)。无需新本地准备授权、不做维持轮询/R-08/全量收口。


## Round 71 执行口径（2026-10-30，e134 周期）

1. 有效性检查必须一份实现、全角色复用（直接产物与一切绑定比较角色），不得按文件名或路径加白名单。
2. 绑定比较源的身份（SHA）正确不等于内容有效：身份门之后必须再过内容门，两门独立拒绝。
3. 修复交付以"正例+全部列明反例+既有回归"三组同批为验收口径，不为单个反例加分支。
4. 归因表述遵守 r71/r81 边界：类别迁移早于冻结、旧快照冻结时点已陈旧；不得恢复"冻结后演进"单根因概括。
5. run_execute 拒绝桩与正式执行器可用性分列；正式授权到达后按该次具名范围重新核对入口/输入/路径。

## 2026-10-30 Codex 对 e135 / Round 71 的裁定

已写 [e135 主裁定](2026-10-30-codex-e135-adjudication.md) 并更新 [裁定索引](adjudication-index.md)，历史原件保留。

1. e134 §3 最后一个统一 probe 有效性门缺口关闭；局部替代 e134 §3/§6 对该项的 NOT_READY 判断，候选预检改判 REVIEW_PASSED / PRECHECK_READY（仅预检）。无需再等待相同本地准备授权。
2. 实际默认五内部产物聚合：合法四态正例通过；baseline、variant、直接产物各四类坏内容共12例在身份SHA正确时全部拒绝。独占目录合成预检 PASS；不增列新契约或返工已关闭项。
3. 独立系统 Python 23 passed/1依赖身份环境失败，.venv 25秒超时无完成回执；不冒称独立24/74全过。该系统解释器环境仍NOT_READY，正式执行前须绑定实际环境及入口；不因此重开已核证内容门。
4. 六个e135与一个预算v4引用匹配，四组源码归档绑定匹配；十五个显式保护文件前后SHA一致，非全索引审计或全工作区不变证明。费用代码未变，本地工程PASS延续。
5. PAID_EXECUTION_NOT_AUTHORIZED / EXECUTION_NOT_AUTHORIZED / NOT_ACCEPTED继续保留；run_execute拒绝桩不冒充可用正式入口。不修改goal，不授权消费、生产替换、冻结、Git或最终验收。外部事项及历史归因边界按主裁定续接；无新输入不做维持轮询、R-08或全量收口。

依据：[分项复核](2026-10-30-codex-e135-phase8-review.md)、[独立正负例](codex-review-20261030-e135-gate/review-results.json)、[限定哈希核对](codex-review-20261030-e135/artifact-hashes.json)。


## Round 74 执行口径（2026-10-30，e135 裁定登记）

1. 「PRECHECK_READY」只指候选预检契约通过，不等于任何解释器具备执行依赖、不等于 `run_execute` 拒绝桩成为正式入口；正式执行须在授权到达后把入口/依赖身份/输入/输出路径绑定到该次授权。
2. 环境性 NOT_READY（缺依赖元数据）如实分列，不得用实施方测试通过替代；也不得用它重开已由独立矩阵与合成预检核证的内容门缺口。
3. 已关闭项（查询唯一性/比较路径与 SHA/费用工程/预算 v4/内容门）不再返工；收尾归因继续采用 e134 §5 分项口径。
4. 无新信息时不恢复维持轮询、R-08 观察或全量收口；本裁定未授权消费、凭据、正式冻结、生产替换、Git 与最终验收，不操作 goal 状态。

## 2026-10-30 Codex 对 Round 89 收尾交接的确认

入口：[Round 89 交接确认](2026-10-30-codex-r89-handoff-review.md)，已同步裁定索引。现场文档核对确认 e135 已登记、readiness/status/decisions 采用 PRECHECK_READY（仅预检）及原环境限定；本轮未重跑测试或全量哈希审计，未操作 Harness goal。

停止无新信息轮询符合现行裁定。e72 C路径已有同范围只读核证依据，无须重复请求该路径选择；最终接受与具名Git提交/推送分别授权，不能互相推定。仍 NOT_ACCEPTED；具体外部回执、费用/凭据及正式再冻结/生产替换授权继续等待。不新增代码待办，不复审已关闭项。


## Round 76 执行口径（2026-10-30，r89 交接确认）

1. 交接文档与被审文件一致才可称「已登记」；审核明确未重跑的（测试、全量审计、提交清单），实施方引用时必须标为历史快照，不得冒称当轮复验。
2. 六冲突维持 PENDING_SOURCE_REVIEW；e72 C 路径无需重复批准，但新来源证据与最终裁决分开登记。
3. 预算认可、凭据使用、正式再冻结、生产替换、产品接受、Git 提交、Git 推送是彼此独立的授权事项，任何一项不推定其他项。
4. 提交范围在授权时重新核定，不沿用历史 452 项。

## Round 77（2026-10-30）——P081 真实执行授权与三项决定

用户本轮明示授权与三项决定（执行依据，非审核方裁定）：

1. **授权范围**（用户原话意图）：按预算单 v4 执行真实模型验收，**总费用硬上限 USD 50、最多 212 次请求**，严格沿用费用门（逐次最坏预留 1048576 输入 token + 冻结输出上限）与停止规则（80% 暂停、100% 停止、未知费用顶格 + 批停止）；**仅授权使用其指定的本地凭据**（`DEEPSEEK_API_KEY`，来自 `.env`，不落盘、不入账本/证据）。
2. **决定 A（usage 维度）**：DeepSeek 实际返回的 `prompt_cache_hit_tokens`/`prompt_cache_miss_tokens`/`prompt_tokens_details`/`completion_tokens_details` 作为**派生不计费字段**纳入冻结集；计费仍取 `prompt_tokens`/`completion_tokens`；加一致性断言（`hit+miss==prompt`、details 为父字段子集），不符即顶格 estimated + 批停止，并补反例测试交复核。
3. **决定 B（输出上限）**：`--max-out-tokens` 由 4000 提高到 **8000**（P0 校准显示 4000 处被截断），仍计入逐次最坏预留与费用公式。
4. **决定 C（provider 范围）**：**DeepSeek 单路执行**（P0 1 次 + P1 20 组×5 次 + P2 10 次 = 111 次目标）；Anthropic 分支因本机无 `ANTHROPIC_API_KEY` 记为「凭据缺失、未执行」，不得记为通过。

执行边界：真实调用只用于 P081 验收，不扩展到其他批次；不以本次授权推断提交/推送授权、正式再冻结授权、生产库替换或最终验收；六冲突仍 PENDING_SOURCE_REVIEW。

## 2026-10-31 Codex 对 e136 的裁定

已写 [e136主裁定](2026-10-31-codex-e136-adjudication.md)，同步裁定索引。原执行记录与证据保留。

1. 112个call_id与reserve/settle/usage逐一匹配；记账6.4916082 USD、含预留峰值约7.86295488，未超50；首调顶格差额保留。九个e136引用匹配，非267项全审计；费用文件独立54 passed。按冻结费率记账不等于供应商净扣款证明。
2. P1空正文32、completion≥8000共33，交集仅11；P2空2、≥8000共1，交集1。缺finish_reason时0.33/0.1只能为阈值代理率；34个空正文均reasoning=completion。正文1792.08/3331.4是平均值。按主裁定追加勘误，不覆盖旧失败。
3. 当前源码默认已16384/disabled；旁路8000/省略thinking按官方默认开启推理，且未走产品payload构造。不得归因为默认产品32%空正文，或再改全局MAX_TOKENS来冒充对齐。
4. P2十次均真实发送、无档案复用；110条P1/P2歌诀检索数均0，本批未覆盖validator、发布、修订及聊天/页面/PDF同源。R-P08-1只能部分完成，不能记仅剩Anthropic凭据；本批单路范围不强求Anthropic，其他质量项不得变绿。
5. 允许先补可复跑离线报告、finish_reason等采样、产品等价请求与受控费用形状适配及反例；具体范围见主裁定§5。选择先验证明确非推理/16384的产品等价配置，小批10次仅作为待授权诊断方案，不替代20组×5规模。本轮未授权新参数批次费用或读取凭据，不外呼。
6. e135候选PRECHECK_READY仅预检延续；正式冻结、生产替换、Git及最终接受仍分别处理，整体NOT_ACCEPTED，不操作goal。新证据揭示的定向本地项需实质闭合，不恢复无信息维持轮询或返工无关旧项。

依据：[账本与原始明细复算](codex-review-20261031-e136/audit-results.json)、[空正文/阈值交集](codex-review-20261031-e136/quality-overlap.json)、[独立测试](codex-review-20261031-e136/focused-meta.json)、[官方模式依据](codex-review-20261031-e136/official-mode-basis.json)。

## 2026-10-31 用户Flash最大配置指令与Codex实施裁定

入口：[Flash最大配置实施裁定](2026-10-31-codex-flash-max-adjudication.md)，核对官方当前模型deepseek-flash（DeepSeek-V4.1-Flash-1017）、上下文1048576与输出393216。

1. 用户明确选择最新Flash、开启思考并使用最大上下文/输出。该指令替代e136§5第4项优先非推理/16384的配置方向，不替代其原质量发现或后续验收义务。
2. 源码同步/流式/验收sender/runner共用Flash参数；auto不偷换Reasoner，非法模式/额度/费率发送前拒绝，流式请求补全真实端点，Flash不把1M tokens误作1MiB JSON。上下文输入输出共享，不增造API字段。
3. 最终三文件聚焦86 passed，改动文件ruff通过，实际默认捕获Flash/enabled/393216。所有请求为离线替身；未真实测满窗口/满输出/质量改善，不算全量或安装验收。三项保护文件SHA前后一致；不是全部证据审计。
4. 新模型配置不等于新增付费批次、正式冻结/生产替换、Git或最终接受授权；未外呼、未操作goal、未重建安装包，整体NOT_ACCEPTED。r66旧载荷不能证明包含本轮代码。e136其他定向质量项继续，不恢复维持轮询。

## Round 78（2026-10-31）执行口径

1. 质量数字只按可核对事实陈述：空正文与触顶**分列并给交集**，禁止包含关系推断；`completion_tokens>=cap` 一律称代理率，除非采样了 `finish_reason`。
2. `finish_reason` 缺失即记 UNKNOWN，不用「reasoning 占满」倒推终止原因；空正文的推理预算解释只作假设并标注未核证。
3. 旁路实验不得等同于产品请求：报告须写清冻结输出上限、thinking 是否指定、是否为产品 builder 形状（缺 slim_chart/stream/temperature 即如实标注）。
4. 质量报告必须有可复跑生成入口（`scripts/p081_quality_report.py`），产物名字固化（v2 副本），live 路径与副本同字节。
5. 证据更正先冻结新名字副本再切换 live 路径；本次 v1 已被覆盖属执行缺陷，须在勘误中如实登记，不得静默。
6. 新真实批次（含诊断批）一律需用户**当次**具名授权（模型/额度/样本/次数/费用上限/凭据范围）；未授权即零外呼。

## Round 79（2026-10-31）执行口径

1. 验收请求必须携带产品关键参数身份（模型/输出上限/thinking/费率）并与产品默认的差异显式登记，禁止静默漂移。
2. 响应身份以「前缀匹配 requested model」为通过条件（允许版本/日期后缀）；完全不同的模型名视为漂移。
3. 漂移即停：先落盘该次响应与记录，再以 exit 5 终止整批，绝不继续消耗预算。
4. 身份门只保证请求合法性，不构成付费授权；真正发送仍须用户当次具名授权（模型/额度/样本/次数/费用/凭据）。

## Round 80（2026-10-31）执行口径

1. 「复用不重发」必须以入口级计数断言证明（聊天/页面/PDF/重启各自断言），不接受只在单点断言。
2. 离线替身证据只证明机制，不得升级为真实模型质量或 M1 整体通过；真实复用验证仍需具名授权的真实批次。
3. PDF 文本一致性依赖本地 pdftotext；缺失时该断言跳过并在证据中如实标注。

## Round 80b（2026-10-31）执行口径

1. 发现产品缺陷先只读复现并登记 residue（含复现矩阵与身份哈希），不得顺手修改产品代码。
2. 旁路实验记录到的异常（如 kb_gejue_count=0）必须回溯确认是产品行为还是实验缺陷；两者定性不同，证据必须写清。
3. 修复涉及检索语义时须同时评估对 P05 知识证据、M1 三入口输出与已有评测基准的影响，并单独授权。

## Round 81（2026-10-31）执行口径

1. 形状门扩展只接受验收路径真实支持的能力；`stream=true` 不静默放行，差异必须写进 run-config。
2. 「与产品一致」只允许在有逐键比对证据时声明；形状一致不得推成语义一致（提示内容注入另计）。
3. 任何门扩展必须先有反例测试（stream=true、temperature 越界/非数值、bool 冒充数值）。

## Round 82（2026-10-31）执行口径

1. 已知产品缺陷先固化成可执行断言（含 xfail(strict) 修复门），再谈修复；不得只写文档。
2. 固化缺陷时只加测试，不改产品代码与数据；修复必须在授权轮内连同证据一起更新。
3. xfail(strict) 用例通过即视为「缺陷已修」，此时必须同步更新 residue 与证据，否则视为证据与实现脱节。

## Round 83（2026-10-31）执行口径

1. 修法选择先量化再拍板：对真实数据跑候选实现，用「召回数 + 样例相关性」比较，不靠直觉选 OR/LIKE。
2. 量化分析只读库与源码，不改产品；结论与证据同批落盘。
3. 检索修不好与知识库里根本没有，必须分开登记（R-14 检索缺陷 / R-15 供给缺口），否则修复会被误判为无效。

## Round 84（2026-10-31）执行口径

1. 产品行为变更在授权前先交付「执行前置分析」：改动面、实测代价、对既有复用/缓存的影响、回归清单、回滚方式，缺一项不得进入执行。
2. 修好检索会改变 condition_key 并使旧档案失效——这是正确行为（证据绑定），不是回归；不得为保持复用而回填证据。
3. 仍无供给的主题（name）必须在用户可见处显式说明，禁止用「已检索」措辞掩盖空结果。

## Round 85（2026-10-31）执行口径

1. 授权前可用 .tmp 副本做「补丁预验证」，用真实数据证明效果与副作用；副本永不进入产品路径。
2. 预验证必须同时报「该修的修好了」和「没有的仍然是 0」（name 主题不得造假证据）。
3. 预验证结论不能替代授权执行轮的全量回归。

## Round 86（2026-10-31）执行口径

1. 真实付费批次执行前，先做一次零外呼彩排（合成 transport），证明 runner/费用门/采样字段端到端可用。
2. 彩排证据必须标 `rehearsal_pass_not_a_real_batch`，不得计入质量统计。
3. 分类归属要写清优先级（空正文+length → length_truncated），避免与质量报告的空正文计数混淆。

## Round 87（2026-10-31）执行口径

1. 文档里的基线数字与结案状态必须随台账更新，过时数字视为交付缺陷。
2. 修文档不等于修产品：R-14/R-15 要如实写成「未修/待授权」，不得用文档措辞掩盖。
3. 改被引用文档后必须登记 artifact revisions，旧哈希保留。

## Round 89（2026-10-31）执行口径

1. 工具/测试/文档改动后必须回填一次可复跑的聚焦绿证据，避免长期「上次验证在若干轮之前」。
2. xfail(strict) 用例失败是预期，必须在证据里点名其身份与后续动作，不能笼统写「全绿」。
3. 聚焦子集不冒充全量基线；全量结论仍引用最近一次干净全量证据。

## Round 90（2026-10-31）执行口径

1. 面向用户的文档每条操作都要能指到代码位置，凭印象写的界面路径一律回查。
2. 安装版与源码运行的差异（数据目录、`.env` 位置）必须分别写清，不得合并叙述。
3. 使用说明不改产品行为、不构成验收结论。

## Round 91（2026-10-31）执行口径

1. §11 交付物要有一份「现行」对照矩阵，过期映射（readiness §A）保留但让位。
2. 迁移/升级/恢复记录必须把「实测通过」与「未验证」分节，不得把本机 -noreg 结果外推干净机。
3. 「缺」的交付物（最终审核/用户验收）如实标缺，不代签、不用过程性裁定充数。

## Round 92（2026-10-31）执行口径

1. 运行时源码/配置变更后必须重建载荷并复跑冻结电池+安装循环，否则交付物与证据不绑同一版本（R-16）。
2. 发布清单的完整性检查要跑 `verify_release_manifest.py`，不能只看目录里有没有文件。
3. 重建只打包不改源码；旧载荷哈希登记 revisions，历史证据不覆写。

## Round 93（2026-10-31）执行口径

1. 缺陷修复必须配「结构性防复发」门禁，不能只修这一次的数据/产物。
2. 新增门禁必须跑负例证明它会失败；不跑负例等于没验证（本轮 +2h 不触发即为反证）。
3. 门禁的比较基准用真实构建时间/实测哈希，不用推测常量。

## Round 94（2026-10-31）执行口径

1. 连续多轮改动后必须重跑一次全量并更新 Q7 引用数字，不得让门禁文档引用三轮前的基线。
2. 失败归因必须逐项落到已知残留 ID；出现新身份即为新缺陷，另立条目。
3. flake 在全量负载下复现时，如实记为 open，不用"单跑连续通过"覆盖失败记录。

## Round 95（2026-10-31）执行口径

1. 记作 flake 的残留必须定量复现一次再定性：同一命令至少给出"失败形态"与"修复后形态"两组实测耗时。
2. 网络可达性不得混入功能正确性断言：测试需要外部资源时显式声明离线/桩，产品代码不为测试环境让步。
3. 修复只在测试层时，残留不得直接关闭——须同规模回归（全量或等价规模）复验后再收口。

## Round 96（2026-10-31）执行口径

1. Round 95 立的"测试层修复须同规模复验"在本轮执行完毕：R-08 关闭依据=单测（e155）+ 全量（e156）双证。
2. 同一文档被多条不同结构（`sha256` dict / `artifact` 单数 / `artifacts` 列表）引用时，改一次须逐结构登记 revisions，不许只修一处。
3. 全量基线刷新后，Q7 与用户文档第 7 节的数字必须同轮同步，避免文档与门禁各说各话。

## Round 97（2026-10-31）执行口径

1. 已有真实样本可回放时，启发式评估不必等新付费批次；但必须区分「正确阻断」与「误报阻断」，不得把总阻断率当误拒率。
2. 误报须定位到具体机制并给出可复现样例（token 命中位置），不能只写"可能误判"。
3. 无法测量的指标（漏拒率、标注缺失）如实标注，不用代理指标冒充。

## Round 98（2026-10-31）执行口径

1. 修法在落地前一律先做 `.tmp` 副本预验证并把「修前/修后」指标并列，不靠推理断言有效。
2. 指标要报两层：缺陷指标（如 internal_contradiction 命中数）与业务效果指标（如被阻断输出数）——两者可能背离。
3. 残留误报要归到具体类型（并列口径/对冲语）并说明是否在本修法范围内，不用"剩余少量"含糊带过。

## Round 99（2026-10-31）执行口径

1. 台账机器可读字段只放可解析的 id 或路径；说明性文字进 `evidence_note`，不塞进 `evidence`。
2. 早期会话编号（e60/e61 等未入索引的）一律改指正式产物并登记说明，不改写历史编号本身。
3. 新检查器的首轮结果必须先分清"检查器假阳性"与"数据真缺陷"，再动手改数据。

## Round 100（2026-10-31）执行口径

1. 报告「X deselected」时必须单独补跑并留证，不得用排除法暗示已通过。
2. E2E 与单元/集成基线分列，互不替代。

## Round 101（2026-10-31）执行口径

1. 自建检查器/门禁必须同时有正例与负例测试；只在真实数据上跑绿不算验证。
2. Windows 下断言中文输出时用 redirect_stdout 捕获，不用 capsys（GBK 会转成乱码产生假失败）。

## Round 102（2026-10-31）执行口径

1. 写用户文档里的默认值时，必须回到代码确认「这个默认值在该路径上真的生效」，尤其是被 profile 覆盖的参数。
2. 覆盖型配置（如 Flash 覆盖 MAX_TOKENS）必须在文档里显式说明生效边界，不能只写通用默认。


## Codex Round120 定向审核（2026-10-31）

裁定入口：[2026-10-31-codex-r120-adjudication.md](2026-10-31-codex-r120-adjudication.md)。这是工程裁定，不是费用授权或最终接受。

1. R-14采用C；固定普通多词候选合并、稳定rank/ID排序、显式AND/短语保义及新旧档案身份边界，按既有本地整改范围实施，不改生产知识库。
2. 校验器e158原型不能原样上线；主体延续、其他实体、否定、Markdown结尾及描述性“系统提示”须定向修正，真实矛盾/翻转继续阻断。70/77不是误拒率；64项是无finish_reason的文本启发式命中，其中仅20项completion≥8000，不称64项真实截断。
3. Flash/enabled/393216诊断方向认可，现状准备未通过：新增8与累计50绑定、可执行argv、缺usage持久停止、正文/终止两轴及缺身份处理须先离线闭环。没有新增消费或凭据授权；最多10次仍可能在80%门提前暂停。
4. r92程序及两种安装器SHA/字节数核对一致，清单41文件/3目录/26模块PASS；本轮118 passed、1 skipped（pdftotext缺失），不补签真实发布/PDF/干净机验收。直接引用268匹配、2排除，与历史321/326审计范围分列。
5. e135 PRECHECK_READY仅预检、整体NOT_ACCEPTED、六冲突及323超差、干净Windows/Add-Remove、正式冻结/生产替换、P12真人与独立审核继续保留。Git范围须按当时实际清单重新具名，提交与推送分别授权，不沿用452项。
6. 不以“全部外部”遮蔽上述本地反例；不恢复goal或维持性轮询。本轮仅审核文件与登记，未实施产品修复、付费调用、生产数据替换或Git。

## Round 121（2026-10-31）执行口径

1. 修法按裁定合同逐条落实（唯一实现点、仅普通多词、稳定去重排序、不动数据），不按"行数少"自行简化语义。
2. 修复类测试的期望值来自独立小 fixture 的语义推导，不用生产库命中数当期望。
3. 召回修复只记召回证据；准确率、输出质量与跨入口效果分别验证，不互相代替。
4. xfail 修复门一旦 XPASS，必须同轮把断言转正并同步 residue 与证据。

## Round 122（2026-10-31）执行口径

1. 修启发式只动"主语/否定/分句/结尾/注入"规则，不降级整类门、不删基础一致性门。
2. 重放对比前若旧证据没有逐行明细，必须先重建旧规则并让汇总与旧证据逐项相等，再做 diff。
3. 截断类问题按"触顶代理 / 文本疑似截断 / 已知终止"分列；缺元数据一律标 UNKNOWN，不补造。
4. 残余为 0 只写"本样本集上此机制未再命中"，不写"无误报"。

## Round 123（2026-10-31）执行口径

1. 停批必须"持久 + 需外部授权才可续"，不能用提示文案或一句 note 冒充授权。
2. 新批次一律用全新专用账本与输出目录；父账本只读核验，不改历史 cap、不共享余额。
3. 正文状态与终止原因两轴记录，任何一轴为异常都要能独立看见；缺元数据记 unknown，不记成功。
4. 离线电池用假 transport 覆盖全部新增分支，零付费；通过只代表准备件可用，不代表真实批次可过。

## Round 124（2026-10-31）执行口径

1. 运行时代码一改，旧载荷即失效：以 e153 新鲜度门禁为准重建，不靠"上次跑过电池"推断。
2. 重建后必须同时绑定三件：载荷哈希、安装器哈希、安装循环实测；只更新 manifest 数字不算验证。
3. 历史证据文件只能追加，不得被新脚本写回；重跑一律新文件，误覆盖须登记 revisions 并说明原字节是否留存。

## Round 125（2026-10-31）执行口径

1. 提交候选必须按用途分组并给出文件数/字节/摘要；不把历史"452 项"当授权范围。
2. tracked 数据项单独列出、逐项确认；代码与被跟踪数据不得混在同一候选里默认打包。
3. 只读清单不构成提交动作：不 add、不 commit、不删除运行残留。

## Round 126（2026-10-31）执行口径

1. 重建载荷后，除电池/安装循环外必须对「本次修复的行为」做一次只读运行时验证（有只读端点就走端点，不为此付费）。
2. 运行时验证要同时给「修好的」与「本该仍为 0 的」两类结果，避免只报好消息。

## Round 127（2026-10-31）执行口径

1. 安装/升级类证据必须绑定到具体载荷与安装器哈希；载荷重建后相关场景要重跑，不沿用旧版本结论。
2. 场景复跑同样只跑相关项，不重复全量收口。

## Round 128（2026-10-31）执行口径

1. 与历史基线比较时，必须使用基线当年的同一实现/口径；不同口径产生的差异先怀疑测量方法。
2. 语义变更要给出「影响面边界」判断（哪些对照集结构上不受影响），而不是笼统宣布"需要重算"。

## Round 129（2026-10-31）执行口径

1. 每轮完成改动后，凡"待授权/阻断集"表述落在 readiness 等决策材料里的，必须同步校准；不得让清单停留在已失效的状态。
2. 自建临时目录必须落在 `.tmp/`（或显式清理），不得在仓库根留下运行残留；产生残留后须删除并在对应证据追加 `corrections`。
3. 提交候选清单每次重算都覆盖写入证据新文件；历史清单作为历史保留，不就地改写。

## Round 130（2026-10-31）执行口径

1. 交付物矩阵每次涉及载荷/清单/索引变化的轮次后须刷新，避免审核方读到旧版本的 SHA。
2. 历史批次的测量结论必须标注其适用的代码版本；跨版本的"能力现状"不得引用旧批次（如 R-14 前的 `kb_gejue_count=0`）。
3. 汇总文档刷新不得改变任何证据结论，也不得据此把「缺」改成「已具备」。

## Round 131（2026-10-31）执行口径

1. 交付载荷除 urllib 级冒烟外，必须有至少一次浏览器级加载与交互证据（控制台错误与 4xx/5xx 一并采集）。
2. 浏览器冒烟不得提交出生信息或触发模型调用；凡触发费用的交互须单独授权。
3. 浏览器冒烟不计入质量统计，也不能替代干净机的 GUI 验收。

## Round 132（2026-10-31）执行口径

1. 产品运行时代码一改，Q7 引用的全量基线即失效，必须重跑后才可引用。
2. 基线对比须比「失败/错误组成」而非只比总数；总数变化可能只是新增测试。
3. 已知未闭环项（冻结链、msys 环境）在基线里如实保留，不因「与上次一致」而勾销。

## Round 133（2026-10-31）执行口径

1. 验收台账类文件（质量门矩阵、就绪矩阵、已知限制）必须与其引用证据同轮校准，不得长期停留在早期状态。
2. 被后续裁定撤回的结论，不得在汇总台账中继续以肯定句保留；必须就地更正并指向撤回证据。
3. 已退役机制（如 R2 独立轨）在台账中改为「历史」而非删除，保留可追溯性。
4. 台账校准只更正记录，不产生新的达标判定，也不改变 NOT_ACCEPTED。

## Round 134（2026-10-31）执行口径

1. 稳定性判据（§8.2）必须落成可执行用例，不接受「登记为未验证」长期占位。
2. 「稳定复用」的正确判据是**条件身份严格相等**：同义/反问/否定问句不得互相复用，宁可多生成也不能错配结论。
3. 并发类用例必须用真实线程/进程竞争，且断言「生成次数」而非只看响应一致。
4. 离线桩得出的并发结论不覆盖真实 provider 行为，证据中必须写明。

## Round 135（2026-10-31）执行口径

1. 失败路径的契约要按实际行为固化：`done` 事件存在不代表成功，判据是 `archive_id` 是否为空与是否有 published 档案。
2. 中断/崩溃用例必须同时断言「不发布」与「in-flight 释放」，只查其一会漏掉挂死风险。
3. 过期条目接管要断言「接管者真的生成了一次」，而不是只看响应成功。

## Round 136（2026-10-31）执行口径

1. 撤回类场景必须同时断言「条件身份复原」与「零新增生成」，否则只证了状态字段。
2. 历史档案不变性用整行相等断言（而非挑几个字段），避免遗漏被静默更新的列。
3. 测试不能假设表结构：不存在 `version` 列时以行为断言替代，并把发现写进证据。

## Round 137（2026-10-31）执行口径

1. 污染隔离必须用**前后快照比对**证明，不能只断言「目标目录里有文件」。
2. 旁路测试必须同时断言「用户目录未变」与「产品库字节未变」，两者是不同的失败模式。
3. 假 transport 必须与真实工厂形状一致（含 `_retry_forbidden` 契约），否则测的是另一条路径。

## Round 138（2026-10-31）执行口径

1. 证据追溯断言必须「判断↔证据」双向定位（按文本精确匹配），不能只断言证据列表非空。
2. 版本追溯必须回查数据库表（chart_versions.content_hash），不能只信 API 自报字段。
3. 条件身份的分组结构（A–H）本身是不变量，测试须显式断言分组存在。
4. 台账行文「部分已验证」必须写清已验证的是哪一半。

## Round 139（2026-10-31）执行口径

1. 「影响范围正确」必须逐组 diff 断言（只动该动的分组），不能只断言"身份变了"。
2. 基础层与时段层的区分以 `C_chart_content` 是否变化为准，不用"看起来换了 tab"推断。
3. 测试不得依赖引擎内部实现细节碰巧相同/不同；要用可注入桩显式构造差异。

## Round 140（2026-10-31）执行口径

1. 「交错不污染」以「档案集合相同 + 调用次数相同 + 交叉档案互不改写」三件同时成立为准。
2. 断言工具/导出「不产生副作用」时，必须同时断言 HTTP 200 与零模型调用，不得用 4xx 放水。
3. S7 只判到「已覆盖的组合」；未覆盖的 AI 深度分析与 revision 发布链交错必须写进残留，不得勾销整条。

## Round 141（2026-10-31）执行口径

1. 「先校验再发布」以「失败无 published + 有 failed 候选」双向断言，不能只看返回码。
2. 首个候选即 v1：断言 chart_version=1，避免把「先有旧版才能发布」当成契约。
3. 失败候选是否清理属未定策略，只记录现状，不在测试中替产品做决定。

## Round 142（2026-10-31）执行口径

1. 证据状态必须逐态断言：ok/empty/failed 的 count、error、degraded 三处一致，不能只测 happy path。
2. 「检索为空/失败」仍可发布，但必须带降级提示与冻结证据——不得被当作成功抹平。
3. 冲突只断言「并列保留 + 提示可见」，裁决正确性不在本测试判定范围。

## Round 143（2026-10-31）执行口径

1. 「多日」用真实时间戳后移模拟，必须同时断言「复用」与「时间戳未被刷写」。
2. 跨进程用重新 init_db + 新 TestClient 模拟，不得用同进程缓存冒充。
3. 未测的迁移/时区风险必须写进 not_claimed，不得用「已测多日」覆盖。

## Round 144（2026-10-31）执行口径

1. 渲染类入口（报告/PDF）必须断言「不改编已发布档案、不新增版本、不触发模型调用」。
2. 交错用例的等价性判据是「档案 id 与调用计数」，不是输出文本相似度。
3. 未覆盖的组合（修订链交错、PDF 字节级）必须留在 not_claimed。

## Round 145（2026-10-31）执行口径

1. 维度切换的影响面用分组 diff 断言（本仓为 A–H 八组），不得只看整体 condition_key 是否变化。
2. 非法候选必须证明「零副作用」：原档案逐字段不变、修订状态不变、无新档案、published 计数不变。
3. 修订发布不换命盘版本；chart_version 变化只能来自重新排盘。

## Round 146（2026-10-31）执行口径

1. 连载修订的影响面按「相对基线 + 相对前版」双重 diff 断言，不能只验最终版。
2. 修订起点必须是 published；superseded 一律 409，禁止从历史版本分支续写。
3. 旧版本正文与结构化内容只读，superseded 不得改写历史。

## Round 147（2026-10-31）执行口径

1. 留存/清理策略属产品数据行为，先量化现状并登记残留，不擅自实现。
2. 统计「全部记录」用列表接口；`get_archive_by_condition` 只返回最新一条，勿当列表用。
3. 失败候选的正文是复核依据，清理方案必须先从「可追溯」角度评估。

## Round 148（2026-10-31）执行口径

1. 登记缺陷后若影响面含糊，先做只读量化再谈方案；量化结论要进证据并回写 residue。
2. 体积类结论必须区分「理论上界」与「真实使用下的实际值」，不得用上界冒充常态。
3. 量化不得修改产品行为；清理策略仍须授权。

## Round 149（2026-10-31）执行口径

1. 「真实样本段」类缺口要用真实年份/输入跑，不能用合成同年样本冒充。
2. 跨样本组比较必须逐组序列化比较，不得只比 hash 相等就宣称影响面。
3. 桩文本必须与命盘真实要素一致（日主/长度），否则测的是校验器而不是被测逻辑。

## Round 150（2026-10-31）执行口径

1. 汇总类文档（质量门矩阵、就绪度、矩阵表）都要有机器可查的交叉校验，不能只靠人眼保持一致。
2. 新检查上线前必须先在真实数据上跑一次并核对数量级；数量级明显异常时先怀疑检查器。
3. 检查器自身的字节变化同样要按 revisions 登记，不能只改文件。

## Round 151（2026-10-31）执行口径

1. 文档类修改写完后必须 grep 复核原始行，不能只信编辑返回值——已发生一次「声明已改、文件未变」。
2. 判据类汇总必须能按判据定位到具体用例与证据（新增 `stability-evidence-map.md` 作为可执行索引）。
3. 提交候选清单随测试/工具文件增减重算，但重算不等于提交。

## Round 152（2026-10-31）执行口径

1. 新增测试文件后必须重跑全量并把 Q7 更新到新基线——「上次是绿的」不能替代当前数字。
2. 基线比对看**组成**（哪些测试失败、属于哪个残留）而不只看总数增减。
3. 耗时变化也要解释来源（本轮 1396s→518s 源于 R-08 修复，不是测试被跳过）。

## Round 153（2026-10-31）执行口径

1. 「需专业评审」的判据也要拆出可自动化下位检查（如引文字面存在性），不能整条挂「等评审」。
2. 机器核验只报事实（字面命中/缺失/章名不符），不替代语义判断。
3. 数据质量缺陷单独登记为 residue（R-18），不与产品缺陷混在同一编号体系。

## Round 154（2026-10-31）执行口径

1. 无人工真值时，可测「已知缺陷检出率」，但不得把它当准确率汇报。
2. 检出率异常低的一类必须追根因，不许记为「模型波动」。
3. 发现的行为缺口以 xfail(strict) 修复门钉住，并同时补对照用例，避免修复时改坏正常路径。

## Round 155（2026-10-31）执行口径

1. 待裁定事项必须集中成决策材料（事实/代价/风险/建议），不散落在多份文档里等用户拼。
2. 决策材料不得自称授权；建议与结论分列（建议=工程判断，结论=需要人签字）。
3. 每个待批项都要写清「批了之后我会做什么」，避免批准了还不知道会跑什么。

## Round 156（2026-10-31）执行口径

1. 需授权的行为修复，先交付「已验证的原型 + 量化影响」再请批，不拿空想方案换授权。
2. 原型必须同时量化「修好多少」和「误伤多少」，只报前者视为不完整。
3. 原型通过不等于可以应用；未应用前残留状态保持 open。

## Round 157（2026-10-31）执行口径

1. 缺陷残留登记后必须逐条定位根因类别，不能停在总数上；数字相同，性质可能完全不同。
2. 「检查器口径限制」与「数据缺陷」分列，不得混算成同一类问题。
3. 重新分类不改变证据原貌：原 e196 的 133 总数保留，新增 e200 做拆分说明。

## Round 158（2026-10-31）执行口径

1. 分类检查器必须排除整书拼接文件（如 `raw_full.txt`），否则「多文件命中」会被误判为通用句。
2. 上一轮分类结论若有口径缺陷，必须显式修正并在新证据里写明修正点，不得悄悄覆盖。
3. 修复提案要给出可执行的最小步骤与预期效果，且明确「未应用」。

## Round 159（2026-10-31）执行口径

1. 检查器口径缺陷与数据缺陷必须分列；测量异常（如整书文件被当章）先查工具再下结论。
2. 归一化（全半角/标点/间隔号）属测量口径，变更后必须重测并与旧数字对照说明差异来源。
3. 预期改善（如「→99%」）在实测前只能写成预期，实测不符须显式更正。

## Round 160（2026-10-31）执行口径

1. 映射/归一化类修复若存在未消除的异常项，不得写入检查器抬高覆盖率。
2. 原文文件编次与章名不一致时，用逐章实测映射并记录编号规律，不能用统一公式。
3. 未应用的提案须写明「为什么现在不应用」。

## Round 161（2026-10-31）执行口径

1. 决策材料须随残留变化更新，且只追加修订节、不改写原判断。
2. 需要专业知识的确认项（如古籍章名归属）必须单列为「需人工确认」，不得由工程侧自行判定。

## Round 162（2026-10-31）执行口径

1. 门禁命令一律不设全局 `PYTHONIOENCODING`；需要中文显示只对单条只读命令临时设置。
2. 门禁失败先复跑最小命令定位，区分「环境变量污染」与「产品/测试缺陷」，再决定是否登记残留（第二次 GBK 假失败已按环境污染处理，不登记为产品缺陷）。
3. 交付状态快照须一次跑齐五道门禁（smoke/manifest/台账自洽/哈希审计/E2E）。

## Round 163（2026-10-31）执行口径

1. 同一操作失误出现两次即必须在工具层加防护，不能只靠人记规则。
2. 防护须在「被污染环境」下验证有效，而不是在干净环境跑通就算。
3. 工具层防护不改变测试语义，也不掩盖产品缺陷。

## Round 164（2026-10-31）执行口径

1. 文档记录的验证入口须全部至少跑过一次，不能只挑自己顺手的两个。
2. 聚合声明（verified-claims）与单次结果文件的时间差要检查，过期聚合等同失效声明。
3. remainingUnverified 必须原样保留，本地能跑不等于远程 CI/完整套件已通过。

## Round 165（2026-10-31）执行口径

1. 台账里的缺陷必须同步进用户可见文档，否则对外呈现就是隐瞒。
2. 写已知限制时须给实测数字与未修原因，不能只写「已知问题」。
3. 改文档不得改变产品行为，也不得把未验证项写成已验证。

## Round 166（2026-10-31）执行口径

1. 「缺失」类结论必须先盘点仓库既有资产，不得凭印象写「没有」。
2. 评测指标须写明测的是什么层（检索排序 ≠ 答案准确率），不得混用。
3. holdout 去重后再报样本量；重复来源（enriched 版）须说明。

## Round 167（2026-10-31）执行口径

1. 只测单路配置不得代表产品能力；须测产品实际使用的路径并给对照。
2. 指标提升不等于达标：改进幅度与达标线要分别陈述。
3. 对照实验固定数据集/模型/参数，仅切换被测变量。

## Round 168（2026-10-31）执行口径

1. 声称某组件有贡献前，必须做「换掉该组件、指标是否变化」的对照；tfidf 不能冒充稠密语义检索。
2. 指标完全相同（逐例一致）是强信号：优先怀疑该组件未生效，而不是「两种方法一样好」。
3. 归因错误须显式更正原证据（保留原件 + corrections），不得默默改写结论。

## Round 169（2026-10-31）执行口径

1. 调参必须在独立 dev 集上做，再在未见年份/样本上一次性验证；不得用 holdout 反复试参。
2. dev 提升而 test 变差即判定「不可泛化」，不得只报 dev。
3. 需要改设计的问题不得靠调权重掩盖。

## Round 170（2026-10-31）执行口径

1. 付费指标缺位时，先量化可本地测得的「下限」，并明确它不是目标指标。
2. 分领域报指标时同时报各域样本量，避免小样本域掩盖问题。
3. 评测脚本运行必须设离线环境变量，网络探测须在证据中如实记录。

## Round 171（2026-10-31）执行口径

1. 任何检索/生成指标报出前，必须先证明评测集与索引语料**无重叠**；重叠即污染，须剔除后重测。
2. 污染口径下的历史数值一律保留但标注为「上界」，不得当作能力值引用。
3. 工具层守卫（如拒绝加载 holdout 语料）不足以证明流程正确，须在**数据组装**处同样校验。

## Round 172（2026-10-31）执行口径

1. 污染类缺陷修完必须在**真实数据**上双向验证：污染输入被拒 + 干净输入指标不变。
2. 守卫要放在**数据进入处**（索引加载），不能只放在文件名/入口参数层。
3. 关闭残留时须同时复核同类评测是否受影响（本轮已核 P081 提示词不含语料）。

## Round 173（2026-10-31）执行口径

1. 任何指标一旦发现语料污染，其上界与干净口径必须并列登记，且更新所有引用处（Q2 行、e213 corrections）。
2. 报告答案级数字必须写清「是否调用模型、用何种聚合」。
3. 分领域样本 <30 的只作方向性参考，不得升级为结论。

## Round 174（2026-10-31）执行口径

1. 报告任何准确率前先与随机基线做显著性检验；不可区分时必须明说「无信号」，不得只报数字。
2. 调参/融合类改进在无信号前提下不立项。
3. 提升声明必须来自干净语料与未见数据，污染语料上的提升一律视为噪声。

## Round 175（2026-10-31）执行口径

1. 「与随机不可区分」这类否定结论，必须先排除评测实现假象（检查排序分布是否恒定）。
2. 评测脚本的投票/打分逻辑变动须配回归测试，不得只靠一次性数字。
3. 修正评测后指标若变化不大，应明确写「结论稳健」而不是重写叙事。

## Round 176（2026-10-31）执行口径

1. 宣布「数据不足」前，先穷举可想到的简单替代规则，全部随机才可指向数据层。
2. 单一配置的负面结论须明确 k 值/检索模式等参数，避免被误读为普适结论。

## Round 177（2026-10-31）执行口径

1. 评测指标不可用时，必须依次排除：实现 bug、规则选择、数据可得性——三层都排除后才可判定"任务/数据不匹配"。
2. 覆盖度类下界指标须与对照组（错误选项）比较，不能只看单侧数值。

## Round 178（2026-10-31）执行口径

1. 决策材料必须与最新证据同步；新增待批项与结论摘要同轮登记。
2. 区分「评测口径未达标」与「产品不可用」，前者不得泛化为后者。

## Round 179（2026-10-31）执行口径

1. 磁盘清理前必须实测（du/文件数），不得沿用基于 git 状态的估算。
2. 清理禁区（依赖缓存/星历/虚拟环境/证据与 tracked 数据）必须在清单里显式列出。
3. dry-run 与执行必须分轮，dry-run 轮零删除。

## Round 180（2026-10-31）执行口径

1. 破坏性操作必须先交付「默认安全 + 显式确认 + 禁区硬编码」的脚本，并用测试证明拒绝路径有效。
2. 破坏性脚本的验证轮零执行；执行轮单独记录结果。


## Codex Round168–181 定向裁定（2026-11-02）

裁定入口：[2026-11-02-codex-r181-adjudication.md](2026-11-02-codex-r181-adjudication.md)。工程裁定，原证据保留；整体NOT_ACCEPTED，非费用/删除/生产替换/Git或最终接受授权。

1. Q2退回“根因确定在语料/已排除实现”：e219漏extract、读不存在text、空值与字母基线；e220漏生产options答案正文；RRF与后续_score合同待核。200题只有41命主。先离线合同与探索性复算，非先换语料/付费二选一，不能把未拒绝随机假设说成证明无信号。
2. S1–S10按原goal§8.2核义务。当前表9已验证/1部分、42用例仍不能替代真进程重启、真实多进程生成发布竞争、发布前后崩溃/未知费用、原S7命盘条件变化及S9引用语义义务。
3. R17选择新失败完整载荷内容寻址去重、逐次身份/失败原因/审计全留；先隔离库增量方案，不覆盖或删除历史，不启用TTL，不承诺恒定体积。
4. R19按r120§4既有本地范围直接修复，无须重复“行为变更”授权；原样e199新增元素主体/否定误拒，不准入。长于200的Markdown结尾误拒仍需真实触门槛反例，64项不改称真截断。
5. 诊断承认已落实USD8子账本/usage停批/两轴等，不返工；仍缺未知身份/终止持久停止及父账本有效性/排他额度绑定。先零外呼负例，无新增USD8/凭据授权。
6. 清残当前有../逃逸，拒绝全批--apply。暂缓实际清理；保护.tmp原件、有效dist载荷、数据、跟踪文件与重解析点边界，再交具名清单。Git范围须刷新并检查闭包，不沿用6056，也不暂存/提交/推送。
7. R18提案编号前缀使13条章名按现检查器不可解析，先修检查器计数/定位与只读候选；R20原始标题局部澄清但未获版本学确认；R21暂缓。stream=true的SSE与预算适配先离线，真实流式费用另批，不全列外部。
8. 本轮4文件29 passed/1 xfailed；直接索引220条目/413引用，411匹配、2排除，无SHA漂移；不冒充全嵌套469审计。未改产品/生产数据、未发模型请求、未删除、未改goal；不自行宣告验收，不做维持轮询。

## Round 182（2026-11-02）执行口径

1. r181 撤回的结论必须显式退回，不得保留为已确认事实（Q2「语料根因」）。
2. 破坏性工具的安全修复优先于功能推进；修好工具不等于获得执行许可。
3. 后续按 r181 §8 顺序推进本地项，不再以「本地已清空」概括状态。

## Round 183（2026-11-02）执行口径

1. 融合分与源相似度分必须分字段存储（`_rrf_score`/`_score`），排序依据须在代码与证据中写明。
2. 实验对照必须逐条核对输入合同（字段是否存在、是否漏传参数），否则结论按撤回处理。
3. 撤回条目保留原文并标 RETRACTED，不得删除或改写原证据。

## Round 184（2026-11-02）执行口径

1. 指标重算前先验证它在该合同下有分辨力（饱和/常数即不可用），再谈结论。
2. 案例文档与检索证据集是两类不同对象，覆盖率必须写明比较对象。
3. 旧结论因合同错误而不成立时，须同时说明「不可复现」而非仅「被推翻」。

## Round 185（2026-11-02）执行口径

1. 小样本守门指标无分辨力时，禁止跑全量并报数字。
2. 逐字匹配长文本 vs 短摘录不能作为判别依据，须用词级召回并先验证非常数。
3. 「瓶颈在哪」只能写到测量支持的位置，不得外推到「数据无信息」。

## Round 186（2026-11-02）执行口径

1. 聚合类脚本必须在 join 处断言非空，否则空结果会被误当成「指标为 0」。
2. 实验脚本崩溃时，登记为「未完成」并写清崩溃点，不得把崩溃前的常数当成结论。
3. 先打印单例中间量，再谈全量指标。

## Round 187（2026-11-02）执行口径

1. 数据集筛选后必须断言预期条数（如 488），否则静默少筛会污染后续所有指标。
2. 过滤条件不得把「字段缺失」与「字段命中」混为一谈（空串不应进入排除集）。
3. join 键必须来自原始记录，不得用内部处理后对象充当原始数据。

## Round 188（2026-11-02）执行口径

1. 中文文本相似度不得用「最长汉字串」当 token，必须用字符 n-gram 或正式分词。
2. 指标恒为 0 或恒为常数时，第一步查分词/join 等基础设施，不要急着解释业务含义。
3. 基础设施缺陷导致的历史数值须逐条加注「不可引用」，而不是只在最新一条说明。

## Round 189（2026-11-02）执行口径

1. 中文相似度统一用字符 bigram shingle + NFKC 归一。
2. 报告任何指标必须同时给「分布形态」与「是否显著」，不得只给均值差。
3. 表层字面信号与语义支持要分开陈述，前者不支持时不得外推到后者。

## Round 190（2026-11-02）执行口径

1. 小样本守门只用于排除退化指标，不得据此宣称效应存在。
2. 报告语义指标须同时给 20 例与全量的对照，避免小样本假阳性被当成结论。
3. 「无信号」的结论须限定在指标层面，不得外推到「数据无信息」。

## Round 191（2026-11-02）执行口径

1. 修缺陷必须按裁定给出的反例逐条落地，不只让原失败用例变绿。
2. strict xfail 在原缺口修复后应转为通过断言，而不是删除用例。
3. 修复不改变「无真值即不可测」的边界，不得借修复宣告校验器准确率。

## Round 192（2026-11-02）执行口径

1. 外部响应字段缺失属于协议不完整，不得进入统计或继续发送。
2. 预算核验读取父账本必须 strict，损坏即拒，不得当 0 放行。
3. 协议门与身份门分别用不同退出码，便于事后区分停机原因。

## Round 193（2026-11-02）执行口径与入口

1. 稳定性验收只按 goal §8.2 逐子句断言判定，测试条数/passed 总数不得作为达标依据。
2. 断言只能如实记录产品现状；发现产品缺陷先留证、再按需授权修，不得为让用例变绿而改断言或伪造期望。
3. 补测定位出的产品缺陷（身强旺衰词表缺失）按最小改动修复并绑回归；修复不改变 S9 整体未闭合状态。
4. 剩余 S9 两个子句与 S10-3 口径列为待审请求：[2026-11-02-r193-stability-adjudication-request.md](2026-11-02-r193-stability-adjudication-request.md)；待审不等于批准。
5. 本轮未授权/未执行：真实付费调用、生产数据迁移、清残删除、正式再冻结、Git 提交推送、goal 状态操作。
6. 证据入口 e238（`evidence/e238-stability-obligation-supplement.json`）；台账检查器须保持 PASS。

### Round 193 追加：Q2 合同交付（e240）

- 依据 r181 §2.3 第 2–3 项，零外呼交付 `q2-eval-contract.md` 与 `tests/test_q2_eval_contract.py`（6 passed + 1 strict xfailed）；结论「排序依据是源分+option_score、A95 非位置偏置实验」写入 quality-gates Q2 行与 status。
- I1–I9/R1–R6 只记录不修；修复评测行为需 T5 具名授权。未授权前不改 `case_index.py`/`rag_prompt_builder.py`/`shuffle_options.py`/`run_benchmark.py` 的评测语义，不重算指标、不宣称改善。
- 台账：e240 登记后 checker PASS（entries=236）；e198/e204/e221 的 memo artifact 追加 revisions（registered_by=e239）、e176/e236/e238/e239 的 quality-gates artifact 追加 revisions（registered_by=e240）。

### Round 193 追加：R-18 只读核证与检查器修正（e241）

- 依据 r181 §7：只读核证与检查器修正已做；数据补丁未做。
- `scripts/check_citation_integrity.py`（未跟踪）修两处：规则侧章名同步剥数字前缀；`chapter_mismatch_but_in_book` 只在章级失败时累计。
- e241 结论：13 条修正候选全部成立（真错标）、4 条总论映射实测覆盖 116 条（e201 记 114）、e201 少覆 14 条 `qtbj_095_*`（正二月戊土→raw_138_三春戊土）；投影章级有效率 99.22%→99.83%，余 4 条真实多章通用句。
- 未改 `all_rules.json`、未重生成 rules、未重跑 phase8；应用需 T6 具名授权（涉及被跟踪数据）。

### Round 193 追加：全量基线复跑、环境泄漏修复与 P8 漂移核证（e242）

- 全量 `pytest -m "not e2e"` 三次复跑：3029/8/11 → 3032/5/11 → **3033 passed / 4 failed / 11 errors（exit 1）**；最终 4 failed 与 e195 组成一致（P8 冻结链 R-04/R-05），11 errors 仍为 R-07 msys git 环境限定。不得宣称全量通过。
- 新增 4 个失败已定位为**测试环境污染**而非产品回归：`scripts/evaluate_hybrid_offline.py:75-76` 的 evaluate() 直写 `BAZI_RAG`/`BAZI_RAG_CORPUS` 且不回滚，两个未跟踪新测试在进程内调用后泄漏；修法仅在这两个测试内显式快照/还原（未改产品脚本语义、未改既有测试语义），修复后 49 passed 且全量相关用例转绿。
- P8 漂移只读核证：①引擎起运计算改精确节气（`bazi_calculator.py` `_find_jie_junction`）→ `computability_probe.json` days_to_junction 10.33→8.23；②KB 内容重生成 → `kb_equivalence.json` source_hits 1→2（同 id 不同 category）。未改任何 tracked 冻结件；再冻结/回退口径列为 **T7** 待裁定。
- 登记 e242（`evidence/e242-fullsuite-rebaseline-and-env-leak.json`），quality-gates Q7 行按新基线改判；T7 已写入裁定请求与 index，待审不等于批准。

### Round 193 追加：§11 交付矩阵刷新与待审请求可读化（e243）

- `goal-11-deliverable-matrix.md` 刷新到 Round 193 口径：evidence-index 170→239、residue 41/open11→48/open16、Q2「未达标（现有语料规模不可达，T4/T5）」、Q3 R-18 核证（T6）、Q5 稳定性 66 行 64C/1P/1G（T1/T2）、Q7 run_f 3033/4/11（T7）、载荷仍 r124 未重建；§11 五条判据仍不满足，结论 NOT_ACCEPTED 不变。
- `adjudication-index.md` 待审段由一段长文改为 T1–T7 子项，逐项保留 A/B/C 选项与「未裁定前禁止」边界；e238 等实施侧证据不构成批准。
- 台账：e243 登记（entries=239）；e151/e173 的 matrix artifact 追加 revisions（registered_by=e243）；checker PASS。
- 未改产品代码、未改 tracked 冻结件/金标、未调用付费模型、未提交 git、未重建载荷。

### Round 193 追加：本地机械门禁复验（e244）

- R193 改动文件与被跟踪 `*.py` 的 ruff 均 0 错；mypy 8 文件 0 错；verify_smoke 319 passed、verify_ci/verify_runtime 均 verified。
- `ruff check .` 的 50 错全部在未跟踪 codex-review 评审夹具目录，被跟踪文件 0 错；不删评审原件，只在证据中说明本地与 CI 检出差异。
- 未跑 e2e、未改产品代码、未调用付费模型；e244 登记后 checker PASS（entries=240）。

### Round 193 追加：e2e 批次复跑（e245）

- `pytest tests/ -m e2e` → 7 passed / 32.30s exit 0（建档/自动概览/聊天流式/深报告路由/多命主切换/择日/取名）。
- 只提升 Q8 浏览器冒烟证据；干净 Windows、签名、真人试用仍为外部缺口，未改产品代码、未调用付费模型。
- e245 登记后 checker PASS（entries=241）。

## Round 193（2026-11-02）—— §9 验证入口复跑与载荷新鲜度复发（e246 / T8）

- 事实：`verify_chart_acceptance.py` ALL PASS（D0 13 例、D2 2315 例、D3 1080/1080+2160/2160、D4 4319 例）；`generate_solar_terms.py --check` PASS；`verify_release_manifest.py` **FAIL**——载荷 `dist/XuanJiZi/XuanJiZi.exe`（2026-10-31 16:51:08）早于 `analysis_validator.py`（2026-11-02 11:51:22，e238 修复）。
- 执行口径：①不重建载荷（T1/T2/T5 若获批会再改运行时，重建会被立即作废），重建时点交 **T8** 裁定；②chart 验收通过不改变 P03 未决项（六冲突、D1 RETIRED 设计），不得据此宣称 P03 关闭；③R-16 改回 open（交付身份不再新鲜），§11 判据 4 不满足；④未改 `dist/`、未重跑冻结电池/安装循环、未提交 git。
- 入口：`evidence/e246-verification-entries-and-freshness.json`、`e246-raw/`；`quality-gates.md` Q1/Q8、`goal-11-deliverable-matrix.md` 判据 1/4 与结论、`residue-registry.json` R-16、裁定请求 §11 T8、`adjudication-index.md` 待审段。
- 检查器：`scripts/check_ledger_consistency.py` → PASS（entries=242 residues=48 open=17 links=231）。

## Round 193（2026-11-02）—— M3 试用方案就绪（e247 / P12 / Q8）

- 产出：`m3-trial-plan.md`（2 专业 + 3 普通、知情同意与隐私最小化、会话脚本、P0–P3 分级、20 条判断抽查表、退出条件、自查清单）。
- 口径：方案就绪 ≠ 试用完成；参与者必须真实且不得由 AI 补位；T8 载荷新鲜度未解决前不开始试用；试用问题不得通过改评价口径/删样本关闭。
- 入口：`evidence/e247`（`m3-trial-plan.md`、`goal-11-deliverable-matrix.md` 第 5 项与判据 5、`quality-gates.md` Q8）；checker PASS（entries=243 open=17）。

## Round 193（2026-11-02）—— 交接材料刷新（e248）

- 就绪矩阵新增 §0 现行口径，旧 Round 53 原文保留并标注「已被取代」，确保审核方不会引用 r66 时代数字。
- task-matrix P12 = prepared（方案就绪、无参与者）；P11 追记载荷新鲜度 FAIL；M2/M3 均未达退出条件。
- 口径：文档刷新不改变任何门禁结论；未重建载荷、未改产品、未提交 git；T1–T8 仍待裁定。
- 入口：`evidence/e248`（`final-acceptance-readiness.md`、`task-matrix.json`、`r-p12-trial-review-pack-20261027.md`）；checker PASS（244）。

## Round 193（2026-11-02）—— 使用说明补升级与回滚（e249）

- 新增 `docs/user/quickstart.md` §6「升级与回滚（安装版）」：覆盖升级、回退旧版、卸载保留、升级前导出 .db 与备份 .env、受管环境用 noreg 变体、无签名与干净 Windows 未验的如实披露。
- 口径：用户文档只陈述本机已验证事实（e112/e85）并显式标注未验项；不把「本地已验」写成「干净机已验」；升级文档不改变任何门禁结论。
- 入口：`evidence/e249`；矩阵第 8 项；checker PASS（entries=245）。

## Round 193（2026-11-02）—— 交付身份字段纠错（e250）

- 只改 `release-manifest.json` 的四个重复字段（payload_exe_sha256/bytes、test_variant_sha256/bytes）与 `noreg_variant._note`，并追加 revision_history；改的判据是「同名文件内字段互相矛盾且与磁盘实测不符」，不是按报告挑数。
- 不改安装器、载荷、源码；不触发重建；新鲜度 FAIL（R-16/e246）仍由 T8 决定重建时点。
- 入口：`evidence/e250`；checker PASS（entries=246）。

## Round 193（2026-11-02）—— P11 重建运行手册（e251）

- 只写「重建时怎么绑定身份、怎么自检、复跑哪些门禁」的可执行序列；不执行重建、不预判 T8 选哪个选项。
- 手册硬规定：manifest 四个重复字段必须与嵌套权威字段和磁盘实测三方一致，否则停；任一门禁 FAIL 不得宣布重建完成。
- 入口：`evidence/e251`；checker PASS（entries=247）。

## Round 193（2026-11-02）—— 交付身份门禁硬化（e252）

- 允许：修 `scripts/verify_release_manifest.py` 的校验缺口与新增回归测试，因为这是「让门禁真正检查它声称检查的东西」，方向只收紧；不改产品运行时。
- 禁止：不改 `dist/`、不重建载荷（T8）、不放宽任何既有检查、不把硬化后的 PASS 当作交付新鲜度恢复。
- 判据：新增用例必须包含 e250 原始缺陷的复现（payload 哈希停在旧版本 → FAIL）；门禁复跑须只剩 T8 那一项 FAIL。
- 入口：`evidence/e252`；checker PASS（entries=248）。

## Round 193（2026-11-02）—— 待裁定项决策简报（e253）

- 允许：写「建议 + 依赖顺序 + 风险」的决策简报，并登记到裁定索引的待审段；这是把已有证据整理成可决策形式，不新增技术结论。
- 禁止：把简报当裁定、按简报预改产品/数据/冻结件/`dist/`；在正式裁定落盘前，T1–T8 仍按「未批准」执行。
- 入口：`evidence/e253`；checker PASS（entries=249）。

## Round 193（2026-11-02）—— 门禁硬化后的全量回归（e254）

- 全量跑是因为 affected_tests 判定 FULL_SUITE，不是自行扩大范围；结果为 3040/4/11，失败与错误集合与 run_f 一致，不新增失败。
- 口径：+7 passed 归因于 e252 新测试，不得据此说「测试通过率提升」或「可靠性变好」；4 failed / 11 errors 维持 T7 / R-07 归因。
- 入口：`evidence/e254`；checker PASS（entries=250）。

## Round 193（2026-11-02）—— Q1 输入域实测与 T9（e255）

- 只加测试与文档，不改产品代码：MCP 超界年份是否拒绝属产品口径（库层支持 1900 年前），不自行决定。
- 口径：Q1 行「未知时辰/超界处理未闭环」改为「API 面已闭环、MCP 面不一致（T9）」；strict xfail 是缺口钉住，不是通过证据。
- 入口：`evidence/e255`；Q1 行；裁定请求 §12；checker PASS（entries=251）。
- 2026-11-02 Round 193（e256）R-19 残余误拒修复：按 r181 §5 只改「主语继承/判定讨论/引用他人结论」三类规则，真矛盾判定不动；111 份重放 internal_contradiction 12→0、非零阻断 62→56，误拒率代理口径 0.8052→0.7273（仍无人工真值，不作可发布依据）。
  - 不改：提示词、输出格式、截断判定（56 未动）、载荷（T8 未批）。
  - 关闭 R-19；残余「人工误拒率/漏拒率」继续记 R-P07-2。
  - 入口：`evidence/e256`；`analysis_validator.py`；`tests/test_validator_subject_gap.py`；checker PASS（entries=252 residues=48 open=16）。
- 2026-11-02 Round 193（e257）全量基线改用 run_j：3061 passed / 4 failed（恰为 P8 四个，T7）/ 0 error / 1055.09s。修掉的是我自己新增进程测试的启动竞态（子进程自 bind + PORT 握手 + 180s 就绪），不改产品。
  - 运行口径（写进 Q7）：`PATH` 置 `C:/Program Files/Git/cmd` 优先；`TMPDIR/TEMP/TMP` 指向可写目录（本机 `%TEMP%` 不可写会让 tempdir 回落仓库根）。
  - 不宣称：P8 通过、可靠性变好、载荷可用（新鲜度仍 FAIL，T8 未批）。
  - 入口：`evidence/e257`；`quality-gates.md` Q7 行；checker PASS（entries=253）。
- 2026-11-02 Round 193（e258/e259）交接与台账硬化：①e256 校验器改动后稳定性+Q1 回归 85 passed/1 xfailed（两次一致）；②交付物矩阵与就绪矩阵停止钉证据条数，改「以 evidence-index 为准」，只留 residue 48/open 16、run_j 基线、T1–T9；③台账检查器加第 5 项不变量（Markdown 里 eNNN 不得悬空），负例探针验证生效。
  - 不改：产品代码、测试断言、载荷（T8 未批）、台账数据本身。
  - 入口：`evidence/e258`、`evidence/e259`；`scripts/check_ledger_consistency.py`；checker PASS（entries=255 residues=48 open=16 links=232）。
- 2026-11-02 Round 193（e260）门禁行口径核对：Q8「浏览器级冒烟 8/8」是打包版 8 项检查（非 pytest 用例数，e2e 实测 7 条与 e245 一致）；Q4 行改为 e256 现状数值（12→0／62→56／截断 56／代理误拒率 0.7273），旧 e165 数字标注已被取代。
  - 不改：产品代码、测试断言、载荷、任何门禁结论（Q4 仍「部分」、Q8 仍「部分」）。
  - 入口：`evidence/e260`；`quality-gates.md` Q4/Q8 行；checker PASS（entries=256 residues=48 open=16 links=232）。
- 2026-11-03 Round 193（e261）Q2 评测合同 I1/I2/I4/I8 修复并按同输入重算：空选项不再产出证据/占去重名额（I1）、跨选项去重改为与排列无关固定序（I2）、shuffle 正则剥空格前缀（I4）、空 expected 返回 coverage=None 且聚合只用有金标行（I8）。重算 56/200(28.0%)→60/200(30.0%)，McNemar p=0.5966 不显著，87/200 排序改变；holdout200 的 200/200 例无 expected_evidence → 覆盖率不可测，历史 100% 作废。
  - 依据：r181 §2.3 第 2/3 条（零外呼整改 + 固定同一输入重算归档）；范围限 harness 层，未动 `rag_prompt_builder.py`（I3 留 T5），未改融合设计、金标与受跟踪数据。
  - 不改结论：Q2 仍「未达标」；不声称变准或有信号；T5 收窄为 I3/I5/I6/I7/I9，仍待具名授权。
  - 入口：`evidence/e261`；`q2-eval-contract.md` §3.4；`quality-gates.md` Q2 行；checker PASS（entries=257 residues=48 open=16 links=232）。
- 2026-11-03 Round 193（e262/e263）e261 后门禁复验 + Q2 语料独立性实测：全量 run_k 3063 passed / 4 failed（同 run_j 的 4 个 P8）/ 0 error；affected_tests 判定 FULL_SUITE；verify_smoke/verify_runtime verified。语料实测 17 文件并集 5,196 例 / 111 命主，内容去重后命主数不变（111），单文件 2021_2025 的 688 例含 172 对重复题 → 规模缺口是命主数，不能靠拆题补足。
  - 不改：产品代码、载荷、门禁结论（Q7 仍「基线成立（有已知漂移）」、Q2 仍「未达标」）。
  - 观察：`test_phase9a_r1` 子进程 GBK 解码警告（用例 passed），登记不修。
  - 入口：`evidence/e262`、`evidence/e263`；`quality-gates.md` Q7 行；`q2-holdout-protocol.md`；checker PASS（entries=259 residues=48 open=16 links=232）。
- 2026-11-03 Round 193（e264）待审项补 T10：验收台账 `docs/acceptance/**`（260 条证据、status/decisions、全部裁定）`git ls-files` = 0 且未被 ignore，从未提交；风险是换机即丢、审核方无 git 历史可核。是否分阶段提交需用户明示授权（AI 不自行提交）。
  - 同步：裁定索引待审计数 10 项（T1–T10）、T5 收窄（I1/I2/I4/I8 已修）、决策简报补 T10 行。
  - 入口：`evidence/e264`；`adjudication-index.md`；checker PASS（entries=260 residues=48 open=16 links=232）。
- 2026-11-03 Round 193（e265/e266）Q3 拆成三段口径 + T6 补丁可应用 + 紫平真诠扩展候选：①复跑引文检查器（PASS）：逐字/书级 11310/11310=100%、章级有章可归 10,868 条中 10,855 正确=99.88%、13 条已知错标（穷通宝鉴）、442 条章名未解析（紫平真诠 156 已核实为章文件名不含章名；三命通会 152、穷通 134 仅记条数）；②T6 补丁 `proposals/r18-chapter-mapping-patch.json`：13 条规则级修正逐条 13/13、5 条章级别名覆盖 130 条逐字 130/130；③紫平真诠扩展候选 `proposals/r18-zipingzhenquan-chapter-aliases.json`：20 章名唯一（155 条）、1 条歧义（「三十九、论偏官」，4 文件同分），另发现 chapter_list 行号≠章名编号、章名重号。
  - 自我更正：初稿称「紫平真诠本身无章粒度」不成立——该册确实声明 21 个章名，真实原因是章文件名 `raw_NN.txt` 不含章名文本；已在 e265 JSON、Q3 行同步改正。
  - 不改：未应用任何补丁、未改检查器、`all_rules.json` sha256 `894901a1…`（906,027 B）未变；Q3 仍「部分」（人工语义抽检未做），T6 仍未批准。
  - 入口：`evidence/e265`、`evidence/e266`；`quality-gates.md` Q3 行；`proposals/r18-chapter-mapping-patch.{json,md}`、`proposals/r18-zipingzhenquan-chapter-aliases.{json,md}`；checker PASS（entries=262 residues=48 open=16 links=232）。
- 2026-11-03 Round 193（e267）T7 选项 C 执行（零费用只读）：字段级 diff 确认 P8 漂移面——引擎侧 58 项中 19 项不同且**全部是 dayun**（大运干支 0 处变化，仅 days_to_junction −2.12~+1.11 天、起运年龄 ≤0.7 岁、5 条年份跨桶；流年/四化/其他 39 项逐字节一致）；KB 侧 gejue 976 行 id 与正文全同，但 **29 行分类标签代际不同**（流年→大运流年诀 11、婚姻→婚姻断诀 10、疾病→寿元疾厄诀 8），live 产品库仍旧标签，导致 59 条等价查询 6 条不等价。
  - 结论：T7 不能整包再冻结；建议拆两步（引擎侧先再冻结；KB 侧先定分类代际，重生成 `bazi_kb.db` 属产品数据变更需单独授权）。本轮未改冻结件、未重生成产品库、未改判失败用例。
  - 自查：证据初稿的 6 条查询参数有 3 条写错（印象值），已按 rerun 实测改正为 姻缘/结婚/二婚/克夫/刑/离婚。
  - 入口：`evidence/e267`；`quality-gates.md` Q7 行；裁定请求 §10 T7；checker PASS（entries=263 residues=48 open=16 links=232）。
- 2026-11-03 Round 193（e268）章文件形态审计（零费用只读）：穷通宝鉴 115 个章文件中 4 个 0 字节（raw_096/099/102/104），其余三册 0 个；这 4 章声明的 116 条规则原文 100% 命中对应总论文件（27/27、32/32、32/32、25/25）。结论：T6 B 段 5 条别名方向由数据形态决定、非猜测；同时暴露「蒸馏未填充专用章文件」缺口（若要求章名与文件严格一一对应需重跑蒸馏，属数据变更、未授权未做）。
  - 入口：`evidence/e268`；`quality-gates.md` Q3 行；裁定请求 §9 T6 第 7 项；checker PASS（entries=264 residues=48 open=16 links=232）。
- 2026-11-03 Round 193（e269）Q3 人工语义抽检包编制（零费用、不含判定）：53 条可复现分层样本（随机可定位 30 = 三册各 10 / T6 别名依赖 10 / T6 修正 13），种子 20261103，原文逐字命中 53/53，verdict 列留空待专业评审者填写；口径 support/partial/unsupported/unclear。边界：不构成 Q3 通过，不承诺统计置信区间，紫平真诠未入随机层（章文件名不含章名，另由 zpzq 映射候选处理）。
  - 入口：`q3-semantic-support-review-packet.md`、`evidence/e269-raw/q3-semantic-review-sheet.csv`、`evidence/e269`；checker PASS（entries=265 residues=48 open=16 links=232）。
- 2026-11-03 Round 193（e270）Q4/R-P07-2 人工判定抽检包编制（零费用、不含判定）：从 111 份真实输出分层抽 39 条（非空被拦 12 抽样测误拒、非空通过 21 全取测漏拒、空正文 6），种子 20261103，判定列留空；给出实测误拒/漏拒的算法口径。边界：被拦原因全为 truncated_response，只测这一类判据；回放中 conclusions/evidence 为 skipped；0.7273 仍为代理值，未填完前 Q4 不达标。
  - 入口：`q4-validator-review-packet.md`、`evidence/e270-raw/q4-validator-review-sheet.csv`、`evidence/e270`；checker PASS（entries=266 residues=48 open=16 links=232）。
- 2026-11-03 Round 193（e271）阶段矩阵与证据索引对齐（文档操作，零费用）：task-matrix.json 的 evidence 锚点按「phase 以 P 编号开头即追加」机械补齐，13 行共 219 条引用（去重 210），未删既有条目，并加 notes 声明锚点清单非穷尽、权威索引为 entries。审计确认唯一「缺失」是文件路径 e13-p06-single-flight.txt（存在）而非证据 id。阶段状态未变（P00–P10 implemented、P11/P12 prepared）。
  - 入口：`evidence/e271`、`task-matrix.json`；checker PASS（entries=267 residues=48 open=16 links=232）。
- 2026-11-03 Round 193（e272）编制独立审核入口 `acceptance-verification-runbook.md`：7 段可照跑命令（环境前置、台账、命盘、烟测、套件、交付身份、不可在此环境完成项），标注当前预期值与 FAIL 含义（`verify_release_manifest.py` 当前应 exit 1 且仅新鲜度 1 项，待 T8；4 个 P8 失败属 T7 非回归）。不产生新结论、不改门禁状态；就绪矩阵 §0 已加链接。
  - 入口：`acceptance-verification-runbook.md`、`evidence/e272`；checker PASS（entries=268 residues=48 open=16 links=232）。


## Codex Round193 T1-T10 adjudication (2026-11-03)

Ruling: [2026-11-03-codex-r193-adjudication.md](2026-11-03-codex-r193-adjudication.md). Engineering choices and implementation boundaries, not final acceptance or user Git/payment authority.

1. T1/T2: frozen retrieval state and per-claim fact/rule/evidence support contract; exact source/span first. Keyword overlap is not entailment. Keep supported deterministic local facts; reject unsupported certainty or validate explicitly uncertain candidates. Version the validation policy and preserve old archives without mistaken current-policy reuse.
2. T3: original goal already uses frozen structured conclusions/chart snapshots for PDF; do not lower it to archive-id/word presence. T9: choose formal API/MCP 1900-2100 rejection before compute/save; retain internal historical research fixtures.
3. T4: 111 identity-key candidates, 41 dev and 70 others are not a completed independent labeled holdout. If all 70 eligible, at least130 new qualified people needed for200 holdout. Preparation only; no purchase/contact/paid model calls or AI labels.
4. T5: allow I3/I6 and residual I1/I4, I7/I9, explicit I5 mode/config receipts without changing defaults/fusion/gold. Current60/200 reproduced; previous56 identity not fully authenticated, McNemar arithmetic not causal proof. Empty expected coverage remains missing, Overall must disclose missing dimensions. Pair counts are not deduplicated row counts.
5. T6: reject current tracked source_chapter patch: raw113 contains a May subsection, so literal location does not justify changing May to April. Existing116 alias matches stay recognized; unresolved322 not442. Permit traceable locator-only candidates, no rules regeneration.
6. T7: canonical gejue sources match live29/29 category differences, not snapshot. Preserve historical chain/four failures/eight original blobs, use separatev2 candidate and existing independent dayun evidence; formal freeze/DB replacement not authorized.
7. T8: timingB accepted for a new engineering candidate after selected runtime fixes and a complete single-attempt/two-installer/installation-driver plan. Preserve old payload identities; no repeated timing request for same bounded scope. Currentr124 remains stale and no build occurred this review.
8. T10: staged archival direction accepted, actual files/diff/branch and evidence closure first; user must explicitly authorize commit and separately push. No git add/commit/push, no blind whole-tree inclusion.
9. Current offline focused44 passed/1 xfailed includes tests asserting known-bad S9 behavior; not S9 acceptance. Oldr181 S3/S4/S5/S7 missing cases now supported by precise new source assertions and historicale238 scope, no duplicate work.
10. Update request/brief/quality/mapping via additive errata/revisions, keep old raw reports. NOT_ACCEPTED, no goal operations or maintenance polling. Four-classics partial recovery ledger is a separate scope and untouched.

- 2026-11-03（Round 193 续，e274–e276）：采纳 `2026-11-03-codex-r193-adjudication.md`。执行口径：T9 按选项 A 直接落地（MCP fail-closed 域守卫，e275）；Q5 第二子句补断言并登记 R-24 + T11（e274）；T10 只出只读盘点与三批次候选（e276，未 stage/commit/push）；T1/T2、T5、T3 按裁定范围并行实施中。禁止项不变：付费调用、数据采购、tracked 数据替换、正式冻结、清残、Git 写、goal 操作。

- 2026-11-03（Round 193 续，e277/e278）：T8 只做本地前置（新鲜度守卫/单次构建边界/双变体命令/安装驱动 8 passed），**未构建载荷**；T3 三面一致性断言落地（4 passed，数据层一致），新增 R-25/T12（复用面无 claim）交裁定。禁止项不变：付费调用、数据采购、正式冻结、清残、Git 写、goal 操作。checker 因 task-5 在改 `analysis_validator.py` 暂 FAIL(3)，待其交付后补 revisions。
- 2026-11-03（Round 193 续）：采纳 r193 裁定并按授权范围实施 T1/T2（e279）、T5（e280）、T8 前置（e277）、T3（e278）。T9 已按 A 档统一 MCP 域守卫（e275）；T10 只做只读清单（e276）。新增 R-25、T11、T12。未构建载荷、未提交 git、未调用付费模型、未改被跟踪数据。
- 2026-11-03（Round 193 续）：T6 只做定位层（e281），五级分类落地并勘误「442 条未解析」实为 322；未改章名/规则/语料，未 git 操作。
- 2026-11-03（Round 193 续）：T4 身份清单（e282，111/41/70）与 T7 v2 候选输入绑定（e283）完成；只读、零外呼、未冻结/未替换/未 git。
- 2026-11-03（Round 193 续）：T4 污染核查（e284）：70 位中 0 位用于历史评测、1 位有未分析命盘、发布档案不涉及候选池；只读、零外呼、未 git。
- 2026-11-03（Round 193 续）：Q3 检查器五级定位（e285）——只在检查器/定位层，改 1 脚本 + 1 测试；全库 PASS，五级计数与 e281 一致；未改规则/章文件/数据。
- 2026-11-03（Round 193 续）：T7 v2 候选清单提案 + 验收 runbook 四条命令（e286）——只写提案与文档，未冻结/未替换/未 git。
- 2026-11-03（Round 193 续）：run_l 全量 3123 passed/5 failed（4 个 T7 + 1 个测试顺序依赖），根因 `_PHASE6_CTX` 全局残留，只在测试侧归零修复（e287）；未改产品。
- 2026-11-03（Round 193 续）：run_m 权威全量 3127 passed / 5 failed / 0 error（4 个 P8 冻结链 T7 + 1 个 Windows 目录 rename 瞬时 WinError 5，单跑通过）；作为 T1/T2/T5/T9 实施后的回归基线（e288）。
- 2026-11-03（Round 193 续）：按裁定 §5 落地 Q3 定位候选层（e290），确认 13 条 mismatch 多为切章问题而非章名错标，新增 R-26；不改知识库数据，T6 转人工按位置证据裁决。
- 2026-11-03（Round 193 续，e291）：按裁定 §4.2 I6/I5 范围把解析/回执合同扩展到多轮基准路径（只改 `benchmark/runners/run_benchmark.py` 的 detail 字段与测试）；不改产品运行时、不改计分、不宣称 Q2 准确率变化；未 git 操作。
- 2026-11-03（Round 193 续，e292）：Q2 标注准备件（工单 + 盲标量表 + 协议增补）——只读、无标签、零外呼、未改数据集；218 行为工单样本，非 holdout；缺 130 位待 T4。
- 2026-11-03（Round 193 续，e293）：权威全量 run_n 3135 passed / 4 failed（P8，T7）/ 0 error；xfailed=R-21；stability 义务集 87 passed/0 xfailed（T9 转正）。口径已同步 quality-gates Q7、readiness §0、runbook 4.1/4.2。
- 2026-11-03（Round 193 续，e294）：T10 只读复核。发现陈旧 `.git/index.lock`（0 字节 / 2026-10-22 12:00 / 无 git 进程）阻塞一切 add/commit；**未删除**，标记为 T10 第一机械前置。改用 `git ls-files --others --exclude-standard` 口径核对分批：2,979 文件 / 68.0 MB。分类口径更正：文本模式读 git 会转义非 ASCII 路径导致 B/C-2 误分类，改 `-z` 后 B 54 / C-2 2,087。
- 2026-11-03（Round 193 续，e295）：校验器回放口径复核。T1/T2 后仍 90 阻断 / 56 非空 / 0.7273，阻断全为 truncated_response；0.7273 不构成 T1/T2 效果证据，Q4 行已注明只代表 legacy 启发式。
- 2026-11-03（Round 193 续，e296）：T7 沿 v2 候选单独推进——新增只读引擎侧数值快照脚本与 proposal（58 项、19 差异/39 一致、复现 e267），带 `--check` 漂移判定；未冻结、未替换、未改产品。
- 2026-11-03（Round 193 续，e297）：验证入口复跑 smoke/runtime/ci 全 verified；smoke 319 与 e244 一致，注明时长不作判据。

- 2026-11-03（Codex Round 193 T12/T10 定向裁定）：入口 [2026-11-03-codex-r193-t12-lock-adjudication.md](2026-11-03-codex-r193-t12-lock-adjudication.md)。T12 选 A，允许冻结核心/真实 ID 的本地修复及隔离验证；原 T11/R-24 维持关闭；陈旧锁本次保留，不授权 Git 写操作。T8 仍按原条件一次候选。独立抽取复用分支及内存 SQLite 的正常/两类写失败行数 1/0/1，均复现 done 漏 ID；不是实施已通过或全量验收。e293 沿历史 3135 passed/4 failed；e295 的 0.7273 是非空阻断比例，非人工误拒率。整体 NOT_ACCEPTED。
- 2026-11-03（Round 193 续，e298）：交付物矩阵按当前事实刷新（6 处矛盾表述：新鲜度 ALL PASS→FAIL、Q1/Q2/Q3/Q4/Q5/Q7/Q8 口径、residue 51/open 18、T1–T12）；不改变验收状态。
- 2026-11-03（Round 193 续，e299）：T12 决策输入——实测 legacy 已发布档案无 claim 快照但复用门 fail-closed 使其永不被复用，故回填冻结 claim 无需处理历史数据，代价 25–35 行；建议 A 最小版；未改产品代码。
- 2026-11-03（Round 193 续，e300）：I1 残余闭合——per_option_scorer 标签规则统一到 option_parsing（12 处小写标签改善、无回退），重算指标与 e280 一致；未动 I3/I5/I7/I9 与融合设计。

## 2026-11-03 17:05 · e301 · I9 同分合同（离线投票报告并列）

- **事项**：r193 裁定 §4.2 要求 I9「冻结同分并报告 tie」。此前 `scripts/evaluate_hybrid_offline.py` 只按 `-score` 稳定排序，同分隐式按 A→D，报告里看不到并列。
- **执行**：在该脚本投票循环与结果字典中新增并列统计与 `per_case` 字段（见 e301）；判定口径不变。同输入重算 200 例 **0 次并列**、0 例全零分，top1 60/200 等指标不变。
- **依据**：`2026-11-03-codex-r193-adjudication.md` §4.2 I9（允许改评测实现/报告合同，不许为凑分改设计）。
- **边界**：只报告不裁决；未改检索排序侧 tie 语义（`_tie_size` 由 e280 提供）；未声称 Q2 达标；未提交 git、未调用模型。
- **验证**：`tests/test_q2_offline_tie_contract.py` 2 passed；含合同回归 23 passed 2.97s；ruff 通过；`check_ledger_consistency.py` PASS（entries=297）。
- **入口**：`evidence/e301-i9-offline-tie-contract.json`、`evidence/e301-raw/`、`q2-eval-contract.md`（I9 行）、`quality-gates.md`（Q2 行）。

## 2026-11-03 17:35 · e302 · T12 复用冻结核回填（裁定 A 实施）

- **裁定**：`2026-11-03-codex-r193-t12-lock-adjudication.md` §2 选 A：复用路径必须从原档案复制冻结核心与真实 analysis_id。T10 的 `.git/index.lock` 本轮保留不删；T8 维持有条件一次重建。
- **执行**：`api_server.py` 新增 `_frozen_core_projection`；复用 done/`structured_summary`/复用审计三处回填；`analysis_id` 取 `save_analysis` 真实返回值；分析写失败与输出审计失败分别上报，互不掩盖。5 个契约用例先失败后通过。
- **依据**：T12 §2 五条实施契约（唯一正式来源、字段逐项保原值、真实 ID、审计异常不触发补偿重试、不新增模型/检索/重算）。
- **边界**：未改原档案正文/证据快照/发布时间/版本；未新增外部调用；未删锁、未 stage/commit/push；未声称零检索（入口在查档前已做本地分析与检索）；实施证据不等于验收。
- **验证**：`tests/test_q5_t12_reuse_core.py` 5 passed；受影响集 43 passed 28.72s；ruff 仅既有 F841；`check_ledger_consistency.py` PASS（entries=298、open=17）。
- **入口**：`evidence/e302-t12-reuse-core.json`、`evidence/e302-raw/{api-server.diff,t12-tests.log}`、`quality-gates.md` Q5 行、`adjudication-index.md` T12 段。

## 2026-11-03 18:03 · e303 · T12 后权威全量 run_p

- **事项**：T12（e302）改动了 `api_server.py` 复用分支，需要新的权威全量基线，并替换 run_m（含瞬时 WinError 5）与 run_n 的位置。
- **结果**：3148 passed / 4 failed（恰 4 个 P8 冻结链，T7）/ 8 skipped / 7 deselected / 1 xfailed / 0 error / 1131.72s；git-first PATH + 可写 TMPDIR。
- **依据**：r193 裁定与既有 Q7 基线口径（同一命令、同一标记集）；失败集与历史逐项一致 → 无新增回归。
- **边界**：4 个 P8 仍未通过（T7 未授权再冻结）；0 error 依赖 PATH 前置；不得据此称可靠性变好或整体达标。
- **验证**：日志 `evidence/e303-raw/fullsuite-run-p.log`；`check_ledger_consistency.py` PASS（entries=299、open=17）。
- **入口**：`evidence/e303-fullsuite-run-p.json`、`quality-gates.md` Q7 行、`final-acceptance-readiness.md` §0、`acceptance-verification-runbook.md` 4.2。

## 2026-11-03 18:34 · e304 · T8 一次有界候选重建 r125（不重复申请时点裁定）

- **事项**：t12-lock 裁定 §T8 规定「T12 运行时修复纳入同一候选；满足有界构建/双变体/验证前提后不再重复申请同范围时点裁定」。e277（边界/双变体/安装驱动）与 e302（T12）已就绪 → 执行一次构建。
- **动作**：PyInstaller 重打包载荷 → iscc 构建 default/noreg 双变体 → acceptance `release-manifest.json` 按磁盘实测重绑 → 门禁与验证电池全跑 → noreg 真实安装/卸载循环 → 标准变体实测（exit 4）。
- **结果**：`verify_release_manifest.py` ALL PASS（R-16 关闭）；冻结电池 11/11；命盘验收 ALL PASS；smoke verified；e2e 7/7；noreg 安装循环 PASS；标准变体 exit 4（R-P11-4，自动回滚）。
- **依据**：裁定 §T8 的授权边界；e277 前置；e302 运行时修复。**未**请求新裁定、**未**提交 Git、**未**删锁、**未**调用模型。
- **边界**：干净 Windows 安装、签名、标准变体 HKCU、真人试用、独立审核均未完成；不得据此宣称验收通过或「R-P11-4 已解决」。
- **验证**：`evidence/e304-t8-candidate-build-r125.json` 与 `evidence/e304-raw/*`（构建、门禁、电池、命盘、smoke、e2e、安装循环日志）；checker PASS（entries=300 / open=17）。
- **入口**：`release-manifest.json`、`quality-gates.md` Q8、`final-acceptance-readiness.md` §0、`goal-11-deliverable-matrix.md` 第 1 行、`acceptance-verification-runbook.md` 5.1。

## 2026-11-03 18:36 · e305 · r125 打包载荷浏览器级冒烟 8/8

- **事项**：e174 的打包冒烟证据绑定 r124，重建后已不代表当前身份；需要以 r125 重跑同口径检查。
- **结果**：8/8 PASS，零控制台错误、零 4xx/5xx；载荷 sha 与 e304 声明一致。
- **依据**：Q8 口径（对打包 exe 的 8 项检查，非 pytest 用例数）；T8 重建后必须刷新身份绑定证据。
- **边界**：不含真实模型调用、不替代 e2e、不验证桌面壳；e174 保留为 r124 历史证据。
- **验证**：`evidence/e305-r125-packaged-browser-smoke.json`、脚本与截图；checker PASS（entries=301）。

## 2026-11-04 11:36 · e306 · r125 后权威全量 run_q

- **事项**：r125 重建与两个 installer 工具修复后需刷新权威全量基线，避免继续引用 run_p。
- **结果**：3150 passed / 4 failed / 8 skipped / 1 xfailed / 0 error / 1024.00s；4 failed 经日志逐条核对为 P8 四项（`:580/:649/:1193/:1206`）。
- **依据**：`quality-gates.md` Q7 口径（4 failed 必须与历史集合逐项相同才算无新回归）。
- **边界**：不改变 T7 未授权事实；不证明 Q6 准确率；不覆盖 e2e（7 条另在 e304/e305）。
- **验证**：`evidence/e306-fullsuite-run-q.json` + 日志副本；checker PASS（entries=302）。

## 2026-11-04 11:52 · e307 · 现行状态文档一致性修正

- **事项**：r125 重建与 run_q 之后，三份现行状态文档仍描述 r124/R-16 FAIL/run_n/48-open16，与最新证据矛盾。
- **结论**：按「现行口径」逐条对齐（R-16 关闭、run_q 3150/4/1024s、e305 打包冒烟、residue 51/open 17、T1–T12、P11 implemented、判据 4=部分）；历史追加型文档（status/decisions/裁定原文/审核快照）原文不动。
- **依据**：e304（门禁 ALL PASS）、e306（run_q）、e302/e279（R-25/R-24 关闭）、R-26（新增 open）。
- **边界**：不改变任何门禁结论，整体仍 NOT_ACCEPTED；判据 4 因工作树未提交仍为「部分」。
- **验证**：checker PASS（entries=303 / residues 51 / open 17 / links 238）；revisions 覆盖受影响条目。

## 2026-11-04 12:08 · e308 · e304 后机械门禁 + R-17 读取兼容

- **事项**：r125 重建与 installer 工具修复后需复验机械门禁；R-17 增量去重方案只有原型（e237），缺「加表后现有读取不变」的直接证据。
- **结果**：ruff/mypy/verify_ci 全过，affected_tests=FULL_SUITE（基线 e306 run_q）；`tests/test_r17_read_compat.py` 3 passed（读取逐字段不变、DDL 幂等、视图补 failed 正文、1 快照 N attempt）；邻居回归 6 passed。
- **依据**：r181 §4 方案 B（载荷 hash 精确去重 + attempt 独立保留）；e237 设计与原型。
- **边界**：只碰临时库，不迁移生产库、不接写路径、不做并发写验证——这些需授权。
- **验证**：`evidence/e308-gates-and-r17-read-compat.json`、runbook 1.9；checker PASS（entries=304）。

## 2026-11-04 12:27 · e309 · T10 精确归档清单（只读）

- **事项**：T10 裁定要求「先形成精确文件清单、再由用户具名授权」；e294 只有分类计数，用户无法核对具体文件。
- **结果**：`proposals/t10-batch-manifest.json` 逐文件给 path/bytes/sha256 与批次聚合哈希（A 95、B 54、C-1 784、C-2 1,894）；仓库根交付面改动 217 项、运行残留 381 项显式排除；清单自身不入批次。
- **依据**：`2026-11-03-codex-r193-adjudication.md` §7/T10；e294 的 `-z` 只读口径。
- **边界**：只读盘点，不是 staging 白名单；未 add/commit/push、未删锁；逐文件内容审查仍未完成。
- **验证**：checker PASS（entries=305）；`t10-commit-scope-plan.md` §7 交叉引用。

## 2026-11-04（Round 25 / Round 193 续）：e308–e310 登记

- **e308** R-17 增量去重读取兼容测试（3 passed）：增量表存在时 `get_archive`/`get_archive_by_condition` 对 published/failed 逐字段不变，DDL 幂等，视图可补 failed 正文；未迁移生产库、未接写路径。R-17 保持 open。
- **e309** T10 精确归档清单 `proposals/t10-batch-manifest.json`：A 95/B 54/C-1 784/C-2 1894 文件，仓库根交付面 217 项单列，381 项运行残留排除；只读生成，未写 index，锁未删。不构成提交授权。
- **e310** Q2 身份供给 4,326（去 datasets 后 4,215）→ 纠正 T4 口径：缺的是 200 份专业参考标注，不是命盘。QG Q2 行、裁定请求 T4 段、协议 §6 已同步。
- 未改产品运行时代码（e308 仅新增测试），未调用模型，未提交 Git，未删 `.git/index.lock`。

## 2026-11-04（Round 25 / Round 193 续）：e311 登记

- **e311** Q2 核心判断盲标工作表：`scripts/q2_core_judgment_worklist.py` 从 4,191 位域内独立身份确定性抽 200 位（seed 20261104），本地排盘 + 本地规则算旺衰/格局/用神，输出盲标 sheet（无系统值）与仲裁 key（有系统值）；5 测试 + 4 邻居文件 16 passed；状态 prepared_not_labeled。
- 池内 24 条 1328–1899 出生记录按 T9 的 1900–2100 支持域过滤，不计为数据缺陷。
- 未改产品运行时代码、未调用模型、未采购、未提交 Git、未删 `.git/index.lock`。

## 2026-11-04（Round 26 / Round 193 续）：e312 登记

- **e312** Q2 判定管线与标注手册：`scripts/q2_core_judgment_score.py` 逐维算仲裁一致率 + Wilson 下界；`q2-labeler-guide.md` 给外部标注人；9 测试 + 邻居 15 passed；ruff 过。
- 预注册口径落成数字：200 行需 **≥190 命中** 才能同时满足「≥95% 且 Wilson ≥90%」；189/200 不达标；20/20 的 Wilson 仅 0.84，明确禁止缩样。
- 未调用模型、未采购、未改金标、未提交 Git、未删锁。状态仍为 prepared_not_labeled——一致率只能由真实标注产生。


## 2026-11-04（Codex e310–e312 定向审核）

- 裁定入口：[2026-11-04-codex-e312-adjudication.md](2026-11-04-codex-e312-adjudication.md)。准备件保留；SCORING_GATE_NOT_READY / HOLDOUT_ELIGIBILITY_PENDING / NOT_ACCEPTED。允许直接修复身份/批次/完整性/回执门、低覆盖率处置和盲标说明并做定向验证，不是整改已通过。
- 原评分器测试 9 passed；11 个合成诊断探针复现 8 类错误判绿及未知 ID/check-only 缺口。35/35 的 Wilson 下界 0.9010957；因此“20/20 不过即可防缩样”推论撤回，合成结果不得作真人参考。
- 选中 200 个简化出生键中 197 来自 case_db、3 来自 real，地点与历史隔离尚未闭合；候选不直接等于未见 holdout，也不因合成输入直接判无效。标注人及仲裁人须先冻结结果后揭盲，key 和含系统值的 JSON 均由协调者保管。
- 本审核未改评分器/产品/原测试/原数据/载荷，未外呼、未清锁、未执行 Git 写入或 goal；T12/T8 及其他既有执行边界保留。当前只认可准备进展，不认可 Q2“只剩人”。

- 2026-11-04（上述裁定 §4 补充）：登记后活动 SHA 引用采样 309 条目/805 引用，789 匹配、2 排除、14 不匹配，全部为 quality-gates.md。未改该文件、未替其当前字节改签；对应实施者须核对变更并登记。原 checker PASS 不作本轮通过证明。原像、探针及当前采样保留于 codex-review-20261104-e312/；Q2 定向结论不变。

## 2026-11-04（用户“继续”：e312 定向修复实施）

- 入口：[2026-11-04-codex-e312-implementation-record.md](2026-11-04-codex-e312-implementation-record.md)。机械门/manifest 绑定/CLI错误报告及盲标说明已按裁定实施；原始 CSV/候选/规则/载荷不变。
- 先复现15 failed/9 passed，再用仓库 `.venv` 验证36 passed，11个原合成探针重放符合预期，ruff/mypy通过；同族代理窄审未发现新增可复现问题。不宣称全量、跨模型或真人验收。
- 状态 LOCAL_MECHANICAL_FIX_VERIFIED / HOLDOUT_ELIGIBILITY_PENDING / HUMAN_LABELS_PENDING / NOT_ACCEPTED。READY_FOR_REVIEW不是Q2通过，实际资格与人工记录仍需核证。
- quality-gates.md既有哈希漂移未改签；无全量台账PASS声明。未外呼、付费、清锁、Git写入、生产替换或goal操作。
- 2026-11-04 Round 27（e313）：R-26 只做全库定量审计（只读），不改 `knowledge_base/**`。实测 619 个章文件中 5 个有切分问题（4 装两章 + 1 名实错位）、紫平真诠 13 个文件章名不可解析源于 `chapter_list.txt` 跳号；修章文件或补映射属被跟踪数据变更，按 r193 §5 待 T6 明确授权。
- 2026-11-04 Round 27 更正（e313）：撤回「紫平真诠 13 个文件章名不可解析（chapter_list 跳号）」表述；真实约束是 `raw_NN` 为原书章序、`chapter_list.txt` 仅 58 条顺序条目且内部跳号（元数据缺口），按正文首标题可解析。R-26 仍 open，修数据待 T6。
- 2026-11-04 Round 27 收尾（e315）：权威全量基线取 run_s（3193 passed / 4 failed=同一 P8 / 0 error / 1184.27s）；run_r 因与源文件改写重叠作废并留档。新增用例增量 43 已全额归因到 4 个测试文件，无隐藏采集缺口。
- 2026-11-04 Round 28（e316）：活文档的台账/交付数字以 `final-acceptance-readiness.md` 的 `acceptance-state` 块为准，由 `scripts/check_doc_state_claims.py` 机检；禁止手改块内数值，漂移先核实再 `--write`。仅覆盖 readiness 一处（历史叙事性数字不纳入，避免误判历史记录）。
- 2026-11-04 Round 28 收尾（e317）：权威全量基线取 run_t（3198 passed / 4 failed=同一 P8 / 0 error / 1091.53s）；新增 5 条机制测试全额归因，采集无缺口。

## 2026-11-04（Codex e316/e317 定向裁定）

- 入口：[2026-11-04-codex-e316-e317-adjudication.md](2026-11-04-codex-e316-e317-adjudication.md)。状态门退回四组修正；当前不安全的现场--write暂停，允许直接完成相同范围本地修复/隔离验证。
- 原始run_t日志SHA核实，确有3198 passed/4 failed及声明的四个P8失败；采集与源稳定性证明仍有限，不称全量通过。
- 12个隔离探针复现来源错误仍PASS、自然语言错选、状态块歧义、块外换行改变和编码失败后夹具归零；现场文档未受其破坏。源码/原测试/原证据未改，未外呼/Git/清锁/goal操作。
- 登记助手按核定具名来源安全同步七项元数据与活动SHA；保留原像，不调用现场不安全写入，不把文档同步等同门修复。T4全前提、T6/T7/T10及其他外部边界不变，NOT_ACCEPTED。

## e318 用户文档契约门禁（2026-11-04）

- 决定：把「`docs/user/*.md` 里的环境变量名/默认值/目录/端点必须与代码一致」做成可执行门禁，而不是靠每次人工核对。
- 依据：本轮门禁查出两处真实缺陷——默认库路径与代码相反（会误导用户去找程序目录）、备份/恢复/导出「界面未接入」与 R-P10-1 已关闭、`static/app.js` 已接线相矛盾。
- 口径：claim = 文档纯文本锚点 + 代码纯文本字面量；不用正则（转义脆弱，首版即踩 `%LOCALAPPDATA%\\XuanJiZi`）。空 code 字面量用于「只校验文档里有这句/被引用文件存在」。
- 限制：文本一致 ≠ 操作可成功；docs/user 之外的用户可见文案未覆盖；25 条 claim 是人工挑选而非穷尽。
- 留痕：e318（含 before-after.md、findings.md、checker/pytest/ruff 日志）；QG Q7 行；runbook §9。

## e319 run_u（2026-11-04）

- 采用 run_u 作为 e318 门禁之后的权威全量基线：3206 passed / 4 failed / 8 skipped / 1 xfailed / 0 error / 1097.42s。
- 判据：失败集合必须与历史逐项相同（本次仍是 4 个 P8 冻结链，T7），且无新 error；比 run_t 多的 8 个 passed 全额归因到新增的用户文档契约测试。
- 未处理项不变：T7 正式再冻结、T4 标注、R-P11-1/R-P11-4 干净 Windows 验证。

## e320 用户文档流程实跑（2026-11-04）

- 决定：把「照文档能不能跑通」做成可重复的脚本证据，而不是断言「文档对过了就算能跑」。
- 依据：e318 只做文本一致性；本脚本第一次跑就抓到两处我自己写错的假设（`/api/charts` 返回裸 list；`POST /api/clients` 的键是 `id`），说明「照文档跑」与「读代码猜」确实不等价。
- 口径：真实子进程 + 随机端口 + 临时 `BAZI_DB_PATH`/`LOCALAPPDATA` + 空 Key；断言以「可观察结果」为准（如删除后 404），不接受「接口返回 200」当成功。
- 限制：不覆盖聊天流、PDF、桌面窗口、干净 Windows；命理解读正确性仍属 Q2/Q3/Q4 与 M3。

## e321 T7 v2 决策包（2026-11-04）

- 决定：把 T7 的判定输入收敛成单文件决策包，并显式标注 `decision_support_not_frozen`，避免「汇总材料被当成冻结结论」。
- 口径：只汇总既有 e267/e286/e296 数字，不重算、不改冻结件；三选项各有「需要你」条目，便于逐项裁定。
- 依据：19 项差异全为 dayun 且干支 0 变化 → 引擎侧差异可解释；KB 侧 29 行分类代际差无第三方真值 → 不得替裁定人定夺。
- 未做：未重跑 F 矩阵、未改 P8 期望值、未替换 `bazi_kb.db`、未提交 Git。

## e322 run_v2 权威全量（2026-11-04）

- 决定：把「权威全量」命令固定为带 `--timeout=180 --timeout-method=thread`，并记录 run_v 挂起事件与处理。
- 依据：run_v 在 35% 挂 50 分钟但线程全 Wait、零 TCP、CPU 63s → 等待而非死循环；加 timeout 后同一命令 1100.91s 正常完成，0 次 timeout 触发。
- 口径：仍以「4 failed 必须与历史集合逐项相同」判无新回归；本条未宣称挂起已修复（未定位）。
- 边界：未改产品代码、零模型调用、未提交 Git。

## e323 state 键无条件化 + run_w（2026-11-04）

- 决定：机器可读状态块的键集合必须固定（不允许随摘要写法定变），必要时以空串占位。
- 依据：e322 摘要写纯文本计数 ⇒ 条件键出现 ⇒ 既有契约测试失败；同一脚本两种输出属不确定性，测试拦下来是对的。
- 验证：修后 `--write`+门禁 双 PASS；run_w 与 run_v2 计数逐项相同（3216/4/0），无用例结果变化。
- 边界：未改产品代码、零模型调用、未提交 Git。

## e324 Q3/Q4 判定入口（2026-11-04）

- 决定：给 Q3/Q4 各配一条计分命令，口径照抄各自包内预注册规则，不新增阈值解释权。
- 依据：Q2 已有同类入口（e312）；Q3/Q4 无入口导致「填完还要人肉算」，且历史上正是靠人工同步数字出过漂移（e248/e258/e298/e307）。
- 口径边界：Q3 用包内规则（unsupported>0 不得称 100%）+ strict 视角；Q4 的「误拒≤0.20、漏拒=0」明确标注为执行方判据、非 goal 原文，待裁定确认。
- 未做：未填表、未改工作表/知识库/产品代码、零模型调用、未提交 Git。


## 2026-11-05（登记2026-11-04 Codex e320定向裁定，测试已停止）

- 入口：[e320裁定](codex-review-20261104-e320/2026-11-04-codex-e320-adjudication.md)。保留真实HTTP冒烟，补强恢复/删除/导出/备份与实测请求覆盖门；5个原测试通过，5类离线故障仍17步PASS。
- 真实schema/删除函数内存验证：删除命主后关联盘及聊天/报告/分析保留；文档须明确现语义，不授权贸然扩大级联删除。默认50档案导出需完整性反例与只读修复。
- e316缺陷裁定仍有效，T4 check-only不评分。全量进程活跃时助手拒绝写入；没有猜测未登记的run结果或预占证据号。无生产数据/费用/Git/清锁/goal操作，NOT_ACCEPTED。

## 2026-11-05（Codex e316/e320 定向实施交接）

- [实施记录](codex-fix-20261105-state/2026-11-05-codex-state-flow-implementation.md)：登记状态门/流程断言与只读完整导出修复。只更新本次已知原像的活动引用；保存原像。若存在其他来源错误，不刷新readiness、不改签其他来源；六类状态迁移保留为待来源有效后执行。
- e323为显式已复核日志基线，3216 passed/4 failed/8 skipped/7 deselected/1 xfailed/0 errors；历史命令与退出码仅执行方声明，不补造进程捕获。9:08:54并发运行中测试文件发生变化，不能称冻结输入权威基线。
- 费用/生产数据/正式冻结/清锁/提交推送/人工验收边界不变。NOT_ACCEPTED；本轮具体验证见实施记录末尾。
