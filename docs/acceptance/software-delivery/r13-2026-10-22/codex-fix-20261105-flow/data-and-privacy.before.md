# 玄机子数据与隐私说明（P10 交付，首版）

> 本文描述当前代码的真实行为；与代码不一致时以代码为准，并应修正本文。

## 1. 数据存放在哪里

- 默认数据库（Windows，含安装版）：`%LOCALAPPDATA%\XuanJiZi\bazi_data.db`（用户数据目录；安装目录只读也能用）；非 Windows 源码运行时回落到仓库目录下的 `bazi_data.db`。
- 可用环境变量 `BAZI_DB_PATH` 指定其他路径（显式值始终优先）。
- 数据库含：命主/命盘、聊天记录、报告缓存、分析档案与事件、咨询事实、外部模型请求账本、对话摘要。
- 密钥只从环境变量或 `.env` 读取，不写入数据库、日志或前端产物。

## 2. 什么会被发送到外部模型

只有在真正调用外部模型服务（DeepSeek/Anthropic 等，取决于配置的 provider）时，以下内容会**整体发送**：

1. 当前命盘 JSON（含出生日期时间、性别、地点、四柱、十神、藏干等；命盘里如带姓名等字段，也随 JSON 一并发送）；
2. 本地预分析 JSON（旺衰/格局/用神等规则结论）；
3. 用户本次问题文本；
4. 相似案例参考文本（来自本地案例库的检索结果）；
5. 长期咨询摘要（最多 1200 字，来自历史对话摘要）；
6. 本地知识库检索到的歌诀片段。

**不发送**：数据库文件本身、其他命主资料、聊天全量历史（只发送摘要）、密钥。

未配置密钥或模型不可用时，只要命中已发布档案或走本地规则降级，就不会发生外呼——此时界面应显示降级状态（见 P04/P06 档案与 P07 校验层的既有约定）。

## 3. 删除

- `DELETE /api/charts/{chart_id}`：删除该命盘的命盘、聊天、报告、分析档案与事件、咨询事实、模型请求账本（P10 起级联清理，不留孤儿行）。
- `DELETE /api/clients/{client_id}`：删除命主及其关联命盘。

## 4. 导出

- `GET /api/charts/{chart_id}/export`：返回 JSON（`export_version`、`exported_at`、`chart`、`archives`、`chat_history`、`reports`），用于迁移或留档。

## 5. 备份与恢复

- `POST /api/admin/backup`（body: `{"path": "..."}`）：用 SQLite 在线备份 API 生成一致性快照，返回字节数与 SHA-256。
- `POST /api/admin/restore`（body: `{"path": "..."}`）：先做 `PRAGMA integrity_check` 与必需表校验；非法文件拒收且不动原库；恢复前自动把当前库备份为 `<DB_PATH>.pre-restore-<时间戳>`。
- 已验证：备份可恢复到**另一台机器/另一个全新数据库路径**，图表、分析档案、事件链均可读。

## 6. 保留与日志

- 没有自动过期删除；数据保留由用户通过删除/导出控制。
- 服务日志仅记录状态与错误；日志中不得出现 API Key。发布前应执行 `grep -rE "sk-[A-Za-z0-9]{16,}"` 对日志与证据目录自查。

## 7. 已知边界（未处理项）

- 备份/恢复/导出已有桌面界面入口（右上角「数据备份」弹窗，走 `/api/admin/backup/download`、`/api/admin/restore/upload`、`/api/charts/{chart_id}/export`），同时也保留 HTTP 接口（`/api/admin/backup`、`/api/admin/restore`）；R-P10-1 已由界面接入关闭。
- 数据库为明文 SQLite，未做落盘加密与密钥轮换（登记为 R-P10-2）。
- 尚无统一审计日志（当前可依赖 archive_events 与 model_requests），登记为 R-P10-4。
