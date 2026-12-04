# Round 54：Windows 操作包 v6 定向复核

日期：2026-10-29（Asia/Shanghai）。范围：承接 [r48 主裁定 §3](2026-10-29-codex-r48-adjudication.md) 的两处命令修正，核对[操作包 v6 §10.1–10.2](r-p11-clean-windows-operation-pack-20261027.md)。本文件供主裁定汇总，不是干净 Windows、安装/卸载、应用列表或最终人工验收。

## 结论

**r48 §3 的两项实质缺口已修正，材料审查通过；另有一个不重开原缺口的 shell 小修。** 已认可的驱动安全、复用/端口/回退判据继续有效，不要求增加自动选端口或自动回滚功能。保持 `prepared`，实际 A 轨回执仍待外部完成。

1. **档案查询通过。** §10.1 已改为从目标合成命主的 `/api/charts` 行取得 `chart_id`，经 `[uri]::EscapeDataString` 编码后查询 `/api/archives?chart_id=...`，在 `archives` 数组读取已发布档案的 `id`。当前 `api_server.py:568` 返回行列表；`data_store.py:393` 的查询包含 `chart_id`；`api_server.py:2256` 要求 `chart_id`，默认 `status='published'`，返回 `chart_id` 和 `archives`。无参旧示例已明确作废。源码抽取探针验证必填参数绑定、特殊字符编码往返、默认 published 与响应层级。未启动 HTTP，因此不是本次 HTTP422/真实档案查询实测。
2. **ACL 保存/恢复格式与基目录通过。** §10.2 已使用 `icacls "<安装目录>" /save "<备份盘>\acl_backup.txt" /t`，保存文件位于安装树外，保存失败即停止；恢复使用安装目录父目录作为 `/restore` 基目录，与保存根目录名及后代的路径关系匹配。要求保存/恢复退出码0、文件非空、写恢复验证和显示记录对照，禁止 `/reset`、父目录权限重置及触及用户数据目录。只读 `icacls /?` 确认 `/save` 保存 DACL、`/restore` 消费该文件及 `/T` 递归语义。此处“原 ACL”按本场景改动的 DACL 范围理解，不能扩成 owner/SACL/完整性标签已保存。未执行实际 `/save`、deny 或 `/restore`，不声称实机恢复通过。

## 一个材料小修

§10.2:361 写“`Get-Content` 抽查非空”，而它继承 §9.3 的 **cmd.exe** 操作环境。CMD 不能直接运行 PowerShell 的 `Get-Content`。将此处改成 CMD 的 `type "<备份盘>\acl_backup.txt"` 并检查非空，或明确另开 PowerShell/显式调用 PowerShell。这个措辞不影响已纠正的 `/save` 格式和 `/restore` 基目录，按一次小修收口，不据此要求再跑安装循环或重开整个 Windows 审核。

鉴权前提已保留“服务启用鉴权时沿用相应配置”，满足 r48 原要求。当前中间件 `api_server.py:222–245` 在启用时接受 `Authorization: Bearer ...`，不接受 query-string key；执行人应沿用此方式，不能把 chart_id 参数示例误解为携带 key。审核未读取真实密钥、调用服务或新增鉴权功能要求。

## 证据与边界

- [probe.py](codex-review-20261029-r54-windows/probe.py) 从源码仅抽取两个 API 函数，替换 Query/data_store 后运行；未导入生产 app、未访问数据库。`python -B .../probe.py` exit 0，**13项定向检查通过**；不是13项产品测试。
- [probe-result.json](codex-review-20261029-r54-windows/probe-result.json) 留存源码/操作包 SHA256、合成调用结果、检查项及小修说明。
- [icacls-help.stdout.bin](codex-review-20261029-r54-windows/icacls-help.stdout.bin) 与 [stderr](codex-review-20261029-r54-windows/icacls-help.stderr.bin) 为只读帮助输出，exit 0。
- 没有启动产品、安装器、HTTP或监听服务，没有终止进程、修改 ACL、执行备份/恢复、读取密钥、写生产库或冻结物。只新增本分项审核及其专用证据目录，未写共享 status/decisions/index。
- 不代替干净 Windows、Add/Remove Programs、签名、真实用户流程验收；不授权付费、正式冻结、生产替换、Git提交/推送或最终接受。
