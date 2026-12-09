# 2026-12-09 R-90 / R-27 C8 实机安装验证裁定

- **日期**：2026-12-09（执行），对象构建 `20261208r136`（2026-12-08 构建）
- **事项**：按用户具名授权，在本机对 r136 双变体安装器做真实安装 → 起窗 → 冒烟 → 鉴权登录（R-27 C8）→ 静默卸载的完整闭环，并核对用户数据目录零污染。
- **结论**：**R-90 结案（本机范围）**、**R-27 C8 结案**；新登记两条残留 R-95、R-96，均为本轮机外发现、不阻断本次交付。

## 1. 被验证的物件（字节身份）

| 物件 | SHA-256 | 字节 |
|---|---|---|
| `dist/XuanJiZi/XuanJiZi.exe` | `490f8ad181dcebb99c3b58d81634ec708039ad4d100c2bc1af2254f66182e071` | 17,157,535 |
| `dist/installer/XuanJiZi-Setup-0.1.0-20261208r136.exe` | `92296bfb4ab29fc2c248c4fe9ad775119b1737b5e2214b0d8336273f85778271` | 44,952,408 |
| `dist/installer/XuanJiZi-Setup-0.1.0-20261208r136-noreg.exe` | `2da1392627df8e336ed93765498d9af7875ecbbb4031c2088a6918ab942b82cb` | 44,952,414 |

安装前先复核两件安装器哈希与 `release-manifest.json` 一致；安装后复核 `XuanJiZi.exe` 哈希与载荷一致。

## 2. 用户数据保护（全程只读）

- 被保护文件：`%LOCALAPPDATA%\XuanJiZi\bazi_data.db`，4,911,104 B，
  SHA-256 `6104F1BEB37B018F5269EAACB1580F39F3E29085A251C60F1FA3606566F11533`。
- 安装前在仓库外同盘另存只读备份 `C:\dsh_tmp\r90-backup\bazi_data.db.bak`，哈希一致。
- 用户目录整体基线：安装前 1,836 个文件 / 141,571,020 B（`.tmp/r90/userdir-before.tsv`）。
- 卸载后逐一复核：`bazi_data.db` 字节与 SHA-256 **完全一致**；用户目录 `changed=0`、`bazi_data.db` 未进入变更集。

## 3. noreg 变体完整链（显式目录 `C:\dsh_tmp\r136-noreg\app`）

1. **安装器直跑失败先行记录**：从 `G:` 盘直接 `Start-Process` 静默安装 → `EXIT=1`，未建目录、未写日志；该安装器无 `Zone.Identifier` 标记，`G:` 是本地固定 NTFS 卷。把安装器复制到 `C:\dsh_tmp\r136-noreg\`（哈希一致）并 `Unblock-File` 后，同一命令行 → `EXIT=0`。这与 `status.md:5178` 记载的 r131 现象一致（同卷直跑 rc=1、复制到本地卷后 rc=0），属环境/标记问题，不是安装器内容缺陷；已在此留证，供安装文档补一句「安装包请先解到本地盘并解除锁定」。
2. **安装结果**：710 个文件 / 117 个目录 / 132,328,903 B；`XuanJiZi.exe` 哈希与载荷一致；`unins000.exe` 存在；**HKCU/HKLM 均无「玄机子」卸载键**（`NoUninstallRegKey` 设计符合）；开始菜单组 `…\Start Menu\Programs\玄机子\` 生成 `玄机子.lnk` 与 `卸载 玄机子.lnk`。
3. **GUI 起窗**：`XuanJiZi.exe` 启动 → 进程 PID 12740、窗口 HWND 21891038、标题 `玄机子 · 八字命理分析`、矩形 (130,130,1530,1030)、`IsWindowVisible=True`；截图 `gui-noreg.png`。
4. **服务接口**：`/api/health` → 200 `{"status":"ok","version":"1.0.0"}`；`/api/kb/search?q=财运` → 200、3,111 B、10 条结果。
5. **卸载**：`unins000.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART` → 目录消失、开始菜单组消失、进程 0、注册表键 0、桌面/启动项 0。`C:\dsh_tmp\r136-noreg\` 只剩我们复制的安装器与安装日志（非应用残留）。

## 4. 浏览器级冒烟（Playwright / 真实 Chromium）

用 `LOCALAPPDATA` 指向仓库内空目录启动**同一个已安装载荷**，得到「干净安装」的等价状态（`user_data.py:19-33` 从 `LOCALAPPDATA` 派生数据目录，无专用环境变量），真实用户库未被触碰。

| 检查项 | 结果 |
|---|---|
| 首页 200 / 标题 | 200；`玄机子 · 八字命理分析` |
| `/static/app.js`、`css/*.css`、`js/auth.js`、`/api/auth/status` | 全部 200 |
| 八字表初始态 | `等待输入…` |
| 添加命主弹窗 | `#add-mingzhu-btn` → `#add-mingzhu-modal` 显示；背景点击关闭正常 |
| 控制台错误 / 页面异常 / 4xx-5xx / 请求失败 | **0 / 0 / 0 / 0** |

截图：`pw-fresh-index.png`、`pw-fresh-modal.png`。

**条件必须写明**：同一套冒烟脚本在**本机真实用户库**（含 119 条命盘）上运行，得到 5 条控制台错误：4 条 `429 Too Many Requests`（登录/接口频率限制的真实表现）+ 1 条渲染异常（见 §6 R-95）。因此「零控制台错误」只在干净数据目录下成立，不能无条件写成结论。

## 5. R-27 C8：服务鉴权 + 桌面登录层（30/30 PASS）

以临时 `BAZI_API_KEY` 启动已安装载荷，结果文件 `auth-test.txt`（30 项）：

- **未认证**：`/api/charts`、`/api/kb/search` 一律 401，带 `WWW-Authenticate: Bearer` 与中文提示；query 串传 key 无效；错误 Bearer 无效；正确 Bearer 200。
- **公开路径**：`/api/health`、`/api/auth/status`、`/api/auth/login`、`/api/auth/logout`、`/`、`/static/*` 不要求凭证。
- **会话**：正确 key `POST /api/auth/login` → 200，下发 `bazi_session=…; HttpOnly; Max-Age=28800; Path=/; SameSite=lax`（http 下无 `Secure`），响应体不含 token；带会话后只读接口 200；会话写操作无 `Origin` → 403；`POST /api/auth/logout` 后旧 cookie → 401。
- **浏览器级**：未认证显示登录浮层（`pw-auth-overlay.png`：白卡「需要登录 / 输入服务鉴权 Key（BAZI_API_KEY）」+ 输入框 + 登录按钮，命盘列表 0 条）；错误 key 提示「Key 无效」；正确 key 后浮层消失并正常渲染（`pw-auth-loggedin.png`）；刷新后会话保留、免重复登录。

结论：r136 载荷已包含 e378 的登录层实现，R-27 中「桌面端在启用鉴权后不可用」的缺陷**在现行发布件上不再成立**，C8 通过。

## 6. 新发现的两条缺陷（登记为残留）

### R-95 空 `four_pillars` 命盘让八字表整块渲染失败

- 现象：选中 `chart_id=a8ed778f1875`（created 2026-11-26 16:07:17 / updated 2026-12-04 21:02:42）时，八字表显示 `八字渲染错误: Cannot read properties of undefined (reading 'cang_gan')`；叠加 4 条 429。
- 根因：`static/js/render-bazi.js:6` 的守卫只判 `!chart || !chart.four_pillars`，而 `{}` 是真值；第 23 行 `const p = fp[k]` 取到 `undefined` 后第 24 行 `p.cang_gan` 抛错。`static/app.js:814-830` 的自动选中逻辑同样只看 `four_pillars` 是否存在，故一进入应用就崩。
- 触发数据来源：该命盘的 `chart_data` 是 `{"four_pillars": {}, "test_field": …}` —— **测试用假数据**。`tests/test_rate_limit.py:165` 以 `importlib` 载入 `api_server.py` 时未覆盖数据目录，`test_save_then_read_returns_updated` 用 `POST /api/chart` + `POST /api/charts/save` 写进了真实 `%LOCALAPPDATA%\XuanJiZi\bazi_data.db`（命主名与时间戳逐字吻合）。
- 影响边界：干净数据目录不触发；对已装过、且库里有此类记录的机器，启动即报错。仓库内没有 `renderBazi` 的任何回归用例。
- 处置：本轮**不**重建 r137（用户未授权重建，且修复需改前端 + 重新打包）。登记 R-95（severity medium，`blocks_delivery: false`，理由：默认新装路径不可达，污染源见 R-96）。

### R-96 限流用例把测试数据写进真实用户库

- `tests/test_rate_limit.py` 直接 `importlib` 加载 `api_server.py`，未设置数据目录环境变量，导致用例写入/更新真实用户库。
- 影响：一是污染用户库（R-95 的触发源），二是让测试结果依赖本机用户数据。
- 处置：登记 R-96（severity medium，`blocks_delivery: false`）；修复方向是让该用例走临时数据目录（与既有 `BAZI_DATA_DIR`/`LOCALAPPDATA` 夹具一致），不在本轮实施。

## 7. default 变体完整链（默认目录）

1. 复制到 `C:\dsh_tmp\r136-default\` + `Unblock-File`，哈希复核 `92296bfb…` → 静默安装 `EXIT=0`。
2. 落位 `%LOCALAPPDATA%\Programs\XuanJiZi\`（`XuanJiZi.exe` + `unins000.exe`）。
3. 注册表：`HKCU\…\Uninstall\{8F3D2A1B-7C4E-4B59-9A20-6E1C5D2B7A44}_is1`，`DisplayName=玄机子 0.1.0-20261208r136`、`DisplayVersion=0.1.0-20261208r136`、`InstallLocation=…\Programs\XuanJiZi\`、`UninstallString="C:\…\unins000.exe"`（含外层引号）、`QuietUninstallString="…" /SILENT`、`EstimatedSize=129063` KB、`NoModify=1`。
4. 开始菜单两个 1,298 B 快捷方式。
5. 卸载：按 `UninstallString` **去引号**后执行 → `EXIT=0`；目录、注册表键、开始菜单快捷方式全部消失，进程 0。

## 8. 最终零残留复核（`final-residue.txt`）

- 两个安装目录：不存在；开始菜单组：不存在；桌面/启动脚本：0；卸载键：0；相关进程：0；8000/8001/8010/8011 无监听。
- `bazi_data.db` 4,911,104 B，SHA-256 `6104F1BE…1533` —— 与安装前**逐字节一致**。
- 用户目录对比：`changed=0`；新增 204 个文件全部是 `%LOCALAPPDATA%\XuanJiZi\resources\<指纹>\…`（载荷首次运行把知识库物化到用户数据目录，**设计行为**，README 未明说，建议后续补一句）；移除 5 个是 `tmp\msedgeedge_BITS_*\BIT*.tmp` 零字节系统临时文件，与产品无关。

## 9. 执行与禁止范围

- 本裁定只确认：**r136 在本机（Windows，管理员交互会话）完成安装→起窗→冒烟→鉴权→卸载闭环，且用户库零改动**。
- 不构成：干净 Windows 虚拟机验收（R-P11-1 仍 open）、代码签名、多用户/升级路径验收、真实模型调用验收。
- 禁止据此声明「r136 已可公开发布」；用户仍未做最终验收。

## 10. 未决项与下一步

1. R-95 / R-96 修复排在下一个构建窗口（改前端守卫 + 限流用例隔离 → 重建）。
2. 安装文档补「安装包请先放到本地盘并解除锁定」一句（本轮实测 G: 直跑 rc=1）。
3. 用户目录新增 `resources/` 需在 README「数据与隐私」补一句。
4. 待办（用户已提醒）：把 `dist/installer/` 两个安装器与 `dist/installer/manifest-*.json`、`release-manifest.json` 备份到仓库外——`dist/` 只在本机，一旦丢失无法从仓库复原（R-86 的教训）。
5. `C:\r74` 半成品目录（173 MB，上轮克隆失败残留）仍需人工删除；`C:\dsh_tmp\r90-backup\` 备份可在用户确认后删除。
