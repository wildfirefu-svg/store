# Round 48：Windows 操作包 v5 分项复核

日期：2026-10-29（Asia/Shanghai）。范围：承接 [e124 主裁定 §3](2026-10-28-codex-e124-adjudication.md)，核对[操作包 v5](r-p11-clean-windows-operation-pack-20261027.md)、当前 API/桌面/前端入口。本文件是工程审核材料，供主裁定汇总；不构成实际 Windows 验收或执行授权。

## 结论

**认可判据和步骤的实质修正，手册仍有两处可本地修正的命令缺口。** 不能据此宣称 Windows 材料全部闭环。已经认可的驱动安全、安装/用户库路径、旧载荷身份不重开；本轮不提出自动选端口或自动回滚的新功能要求。

## 已关闭的原缺口

- §9.1 已把旧版本读取与原入口同条件复用分列，要求已发布合成档案、主题/年份、版本、结论和同 archive_id；缺前置条件明确保留未完成。与 `static/app.js:242` 旧版本读取、`api_server.py:2407` 复用分支及 `static/js/stream.js:106` 界面标记相符。该判据设计认可。
- §9.2 明确无自动选端口，要求 GUI 冲突实际表现、无反馈登记产品缺口、释放测试监听后验证恢复；`desktop_app.py:53–58` 直接使用配置端口。材料修正认可，不等于干净机端口冲突已实测。
- §9.3 明确 cmd.exe、继承/既有文件覆盖需按实测范围声明、禁止触碰父目录/用户库权限，并撤回仅 `/remove:d` 等同原 ACL 恢复。方向认可，但恢复命令仍有下述错误。
- §9.4 已分列中断后重装恢复与旧载荷重部署兼容性，撤回安装事务自动回滚称谓，不再引用不存在的 A5。此项材料整改认可；执行时仍需按 E-B/A4 的实际步骤分别留证。

## 两项剩余修正

### W1：完整 archive_id 的示例缺少必填 chart_id

操作包第264行示例为 `Invoke-RestMethod http://127.0.0.1:<port>/api/archives`。当前 `api_server.py:2256` 的接口签名为 `api_list_archives(chart_id: str, ...)`，chart_id 必填；实际前端 `static/app.js:303` 使用 `/archives?chart_id=...`。

[离线探针](codex-review-20261029-r48-windows/probe.py)从当前源码仅提取该函数，移除装饰器并替换 Query/data_store，执行参数绑定：无 chart_id 报 `missing a required argument: 'chart_id'`；提供合成 chart_id 可绑定。未导入生产 app、未访问 HTTP，因此不把 HTTP 422 当作本轮实测。

最小修正：示例带上目标命主的真实 chart_id，例如使用系统 PowerShell 对 chart_id 做 URL 编码并请求 `/api/archives?chart_id=...`；说明返回 `archives` 数组中读取目标已发布档案的 `id`。UI 后缀作为替代观察路径的已有认可保留，不必扩展产品功能。

### W2：icacls 显示输出不是 /restore 的保存格式

第303行用 `icacls "<安装目录>" > <备份盘>\acl_before.txt` 保存人类可读显示输出，第310行再把该文件交给 `/restore`。本轮仅执行只读 `icacls /?`，其帮助明确：`/save aclfile` 保存 DACL 供 `/restore` 使用；显示输出重定向没有这个保证。§9.3 未出现 `/save`。

因此不能把该成套命令作为已可恢复的权限测试交给干净机执行。备选“按原输出逐条重建 ACE”也没有交付完整可执行步骤，不能抵消主命令错误；`/deny` 还可能移除该账户原显式授予中的相同权限，简单撤回 deny 不保证恢复原状态。

最小修正：选定一种完整方式。优先在本次专用测试树上明确 `/save`、实际覆盖范围、保存文件位置及与保存相对路径匹配的 `/restore` 基目录；应用任何 deny 前先验证保存成功且可读取。保存文件置于受测树外，仅针对本次安装目录恢复。材料附逐次退出码及恢复核对步骤；不得将 `/reset` 或父目录权限重置作为替代。原 ACL 显示输出可另留作人工对照。真 ACL 改动仍由已授权 A 轨执行人按修正步骤执行，本审核没有进行此动作。

## 证据和边界

- [probe-result.json](codex-review-20261029-r48-windows/probe-result.json)：源码签名绑定、§9.3 命令形态及 API/操作包 SHA；探针最终 exit 0。
- [icacls-help.stdout.bin](codex-review-20261029-r48-windows/icacls-help.stdout.bin)：只读帮助原始字节；exit 0。没有对任何路径执行 `/deny`、`/save`、`/restore`。
- 首次探针尝试用系统 Python 导入 FastAPI 失败（ModuleNotFoundError）；仓库 .venv 再试在导入 ssl 时失败（DLL load failed while importing _ssl）。随后缩减为独立源码签名探针完成；无安装依赖、改环境或把失败宣称通过。
- 本轮未启动安装器、桌面产品、监听服务、真实 HTTP/provider 请求；未变更 ACL、终止进程、执行备份/恢复、修改产品或台账共享注册文件。
- 干净 Windows、Add/Remove Programs、签名及真实用户流程仍需 A 轨实际回执。材料审核不代替其验收，也不授权费用、正式冻结、生产替换、Git 提交/推送或最终人工接受。
