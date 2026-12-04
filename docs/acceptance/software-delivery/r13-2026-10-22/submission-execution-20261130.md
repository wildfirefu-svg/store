# A 项执行方案（四组、可复核、不含提交动作）

生成：2026-11-30，e604（Round 308）。上游：`submission-plan-20261128.md`（四组划分，151/169 条口径）。
**本文件不含任何 `git add` / `commit` / `push` 动作**；每一次真实动作都要用户就该次动作明示授权。

## 0. 现场实况（本次重新解析，不是沿用旧数字）

- 已跟踪修改 `M`：**71**；未跟踪 `??`：**1567**；`git status` 合计 **1638** 行。
- 四组声明的路径全部在位（缺失 0）：①34 ②66 ③18 ④28 条显式路径 + 目录聚合。
- 分支 `main`，远程 `origin` = `https://github.com/wildfirefu-svg/store.git`。
- `.git/hooks/pre-commit` 已安装：`ruff` + `scripts/verify_smoke.py`，失败阻塞提交。

## 1. 先看这个：④ 的 `docs/acceptance/` 不是 151 条

`git add --dry-run --pathspec-from-file` 实测，④ 的 28 条显式路径展开后是 **5,909 条**：

| 口径 | 文件数 | 体积 |
|---|---|---|
| `docs/acceptance/` 全树 | 5,914 | **545.4 MiB** |
| 其中 `*.before` 备份 | 130 | 352.8 MiB |
| 其中 `evidence/` 目录 | 2,577 | 99.4 MiB |
| 其中 `evidence-index.json`（含各次评审副本） | 51 | 39.4 MiB |
| 其中 r13 头部 `*.md` 文档 | 338 | 5.6 MiB |

两条硬事实：

1. **`git add docs/acceptance/` 会直接失败**：该树下有 **81 个**路径因 `icacls /deny` 不可读（`codex-fix-20261105-flow/*-tmp`、`final-http-runs/*`、`candidate-scratch/temp/_MEI*` 等），`git add` 报 `Permission denied` 并中止。
2. **照现状提交会把 352.8 MiB 的 `*.before` 备份也带进去**——那是台账历史副本，不该当交付物。

所以在动任何 `git add` 之前，④ 必须先定范围。三个可选口径（选哪个是交付决定，我不代选）：

| 口径 | 内容 | 体积 | 代价 |
|---|---|---|---|
| A 只交文档 + 台账 | r13 `*.md` + `evidence-index.json` | ≈ 45 MiB | 证据目录不进仓库，验收依赖本地证据 |
| B 文档 + 证据 | A + `evidence/`（排除 `*.before`、`*-tmp`、`candidate-scratch`） | ≈ 145 MiB | 仓库变重，但验收可离线复核 |
| C 全树 | 全部 5,914 条 | 545 MiB | 且必须先解决 81 个不可读路径，否则加不进去 |

## 2. 提交顺序（跨组依赖决定，不是偏好）

1. **①** 引擎 / 历法 / 节气表（34 条）——必须含 `knowledge-base/solar_terms.json`：引擎「表优先」起运依赖它，代码与数据是一件事的两半。
2. **②** API / 存储 / 桌面 / 检索（66 条）——依赖 ① 的行为（起运、真太阳时回执）。
3. **③** 构建定义 / 安装器 / 载荷资源（18 条）——`app.spec` 与 R-72 的基准盘；必须在 ①② 之后，否则按 HEAD spec 重建会缺 `knowledge-base/` 的 7 个 hiddenimports。
4. **④** 台账与文档（范围见 §1）——最后；台账引用前三组的证据编号。

## 3. 逐组命令（显式路径，禁止 `git add -A`）

路径清单已物化（四组各一份，可直接用 `--pathspec-from-file`）：

```
git add --pathspec-from-file .tmp/e604/paths-g1.txt
git commit -F .tmp/e604/msg-g1.txt
```

每组建议的提交信息（正文说明「为什么」）：

- ① `fix(engine): 节气表改为带钟点并让起运按表优先`——附「HEAD 复算 3.4 岁 vs 载荷 2.5 岁」的对照，说明两者必须同批。
- ② `feat(api): 输入契约收紧、任务身份持久化、检索只读与三表接入`——附 R-56/R-59/R-61/R-63/R-64/R-67/R-68 的编号。
- ③ `build: spec 补齐 knowledge-base 的 hiddenimports 与案例基准盘`——附 r131 构建与两次安装器产物的哈希。
- ④ `docs: 验收台账与用户文档更新`——附 entries/残留数与被更新的门禁清单。

## 4. 每步之后必须验证（不是提交完就算完）

1. `git show --stat --oneline HEAD` —— 确认文件数与本组声明一致，没有夹带。
2. `python -m pytest <本组相关测试> -q` —— ①跑 `tests/test_bazi_calculator_*.py`、②跑 `tests/test_api.py tests/test_data_store.py`、③跑 `scripts/verify_spec_closure.py`。
3. `python scripts/run_gate_battery.py` —— 提交不改文件字节，因此证据哈希应保持有效；若电池转红，说明有文件被 hook 改动（ruff 自动修格式属于此类），必须当批重登记。
4. ④ 提交后再跑一次电池 + `check_ledger_consistency`。

## 5. 回滚点

- 未推送前：`git reset --soft HEAD~1` 撤回提交、保留暂存；`git restore --staged <path>` 只撤暂存。
- 已推送后：不改写历史（AGENTS.md 禁止 `push --force`），用新提交修正并记录。
- 任一组验证失败：停在该组，不继续下一组。

## 6. 推送

`git push origin main` 是**独立动作**，与提交分别授权。当前远程为公开仓库 `wildfirefu-svg/store`——推送即公开，需确认这批源码与证据可以公开（含用户文档、架构文档、验收台账）。

## 7. 边界

- 本文件只做规划与测量；未 `add`、未 `commit`、未 `push`、未改 `.gitignore`、未删任何文件。
- 169 条「未归类」变更不在本方案范围内（按 r289 裁定排除）。
- 81 个不可读路径的清理需单独授权（`icacls /remove:d` 后删除）。
