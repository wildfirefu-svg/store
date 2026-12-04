# R-27 会话鉴权：e371 裁定要求对表

> 用途：把 `2026-11-09-codex-e371-adjudication.md` 的每条要求（§2 方向、§3 覆盖清单、§4 文档）对到**当前实现、测试与实测证据**，标出哪些只是源码级满足、哪些还没做。
> 执行方自查表，不是验收结论。R-27 **仍 open**：关闭还需「最终载荷包含修复后的对应验证」，而 r126 不含本修复。
> 快照：2026-11-09（Round 101，e395）。现行身份 r126（`delivery_build=20261105r126`）。

## 1. §2 方向要求

| # | 裁定要求 | 状态 | 实现 / 证据 | 测试 |
| --- | --- | --- | --- | --- |
| 1 | 开启 REST 鉴权时，桌面与同源网页**认证后仍可工作** | 部分 | `api_server.py` 会话中间件 + `static/js/auth.js` 登录层；真实浏览器主流程 `BROWSER_SESSION_FLOW_OK`（e379） | `tests/test_auth_session_flow.py` |
| 2 | 不缩减为 API-only，首版保留 Windows 桌面主流程 | 满足 | `desktop_app.py` 未改；同源 `http://127.0.0.1:<port>` 与请求 Host 一致（e381 只读核对） | — |
| 3 | 不把长期 key 写进 HTML/JS 产物、URL、命令行、localStorage 或日志 | 满足（源码级） | 会话是随机 token，不是 key；`static/js/auth.js` 不存储 key | `test_static_assets_never_contain_the_key`；浏览器实测 `document.cookie` 读不到、storage 无 key |
| 4 | 同源登录换短期、不透明、仅会话用途的 HttpOnly cookie | 满足 | `POST /api/auth/login` → `bazi_session`；`HttpOnly`、`SameSite=Lax`、`Path=/`、`max_age=SESSION_TTL_SECONDS`（默认 8h，`BAZI_SESSION_TTL` 可调，下限 60s） | `test_login_issues_httponly_session_cookie_not_the_key`、`test_session_ttl_is_configurable_and_bounded` |
| 5 | REST 外部客户端继续支持 `Authorization: Bearer` | 满足 | 中间件分支 1（`_key_matches` + `hmac.compare_digest`） | `test_bearer_still_works_for_rest_clients` |
| 6 | 网页 fetch / 流 / 浏览器直接下载走同一已认证会话 | 满足 | 六个入口矩阵（chat/stream、analyze/pdf、backup/download、charts export、jobs download、admin/restore）| `PROTECTED_ENDPOINTS` 两组参数化（e379） |
| 7 | 失效/错误凭据有**明确登录状态**，不静默循环 401 | 部分 | `auth.js` 拦截 401 → 弹登录层 → 重放一次（`__authRetried`）；登录失败显示错误行 | `test_wrong_login_does_not_issue_cookie`；浏览器实测登录框出现/消失 |
| 8 | 会话有有效期、可退出、**重启不续** | 满足 | `_SESSIONS` 纯内存；`POST /api/auth/logout` 删除会话并清 cookie | `test_expired_session_is_rejected`、`test_logout_invalidates_session`；两进程实测 `SESSION_NOT_RESUMED_AFTER_RESTART`（e381） |
| 9 | cookie 路径/属性**按实际部署验证** | 部分 | `Path=/`、`HttpOnly`、`SameSite=Lax` 已断言；**未设 `Secure`**（本地 HTTP 合理，HTTPS 部署未验） | `test_login_issues_httponly_session_cookie_not_the_key` |
| 10 | 状态变更需同源/CSRF 防护；不得因 loopback 跳过；不得把任意 Origin 或 GET 变更视为可信 | 满足（源码级） | `_same_origin` 比较 `Origin` 的 netloc 与 `Host`；仅对 `POST/PUT/PATCH/DELETE` 生效；缺失 Origin 也拒 | `test_cookie_session_write_requires_same_origin`、真实 HTTP（缺 Origin 写 403 / 同源写 200） |
| 11 | 默认未配置鉴权的本地行为保留 | 满足 | 中间件首行 `if not _BAZI_API_KEY: 放行` | `test_auth_disabled_keeps_flow_open`、`AUTH_OFF_FLOW_OK` |
| 12 | 开启鉴权时不得把业务接口整体加入公开路径，启动器不得偷偷清空 key | 满足 | `_PUBLIC_PATHS` 仅 `health`/`auth/*`/`docs`/`openapi`/`/`/`test`/`tools`/`card`；`desktop_app.py` 不触碰 key | 只读核对（e395） |
| 13 | `.bazi_api_key` 也是启用来源，不能只看环境变量就称「鉴权已关闭」 | 满足 | `_load_auth_key(key_file=None)`：env → 文件 `.bazi_api_key`（与 `api_server.py` 同目录；e395 加显式路径参数以便测试） | `test_key_file_enables_auth_when_env_is_empty`（只有文件时：401 → 登录 200 → 列表 200） |

## 2. §3 「应先覆盖」清单

| # | 要求 | 状态 | 证据 |
| --- | --- | --- | --- |
| C1 | 鉴权关闭主流程不变 | 满足 | `test_auth_disabled_keeps_flow_open` |
| C2 | 开启后无/错凭据被拒；合法登录可列表与排盘 | 满足 | e378 单测 + 真实 HTTP 探针 |
| C3 | 原 REST Bearer 保持 | 满足 | `test_bearer_still_works_for_rest_clients` |
| C4 | 流式入口与 PDF/备份/导出下载不漏认证 | 满足 | e379：23 passed + 六入口真实矩阵 |
| C5 | 会话失效/退出及跨站写操作拒绝 | 满足 | e378/e381 + `SESSION_NOT_RESUMED_AFTER_RESTART` |
| C6 | 长期 key 不出现在静态响应、URL、存储或日志 | 部分 | 静态与浏览器存储已证；**日志未系统检查** |
| C7 | 浏览器主流程证据 | 满足 | `BROWSER_SESSION_FLOW_OK`（e379，真 Chromium） |
| C8 | **最终载荷包含修复后的对应验证** | **未满足（已机械化核验）** | r126（`491734fa…`）构建于修复之前。`python scripts/verify_payload_auth_fix.py` 实测：缺 `static/js/auth.js`、三个 `/api/auth/*` 路由、`_same_origin`、`BAZI_SESSION_TTL`，共 6 项（e406，原始输出见 `evidence/e406-raw/`）；扫描器自检通过（能读到 `/api/charts`）。重建后同一命令应 PASS |

## 3. §4 文档要求

| 要求 | 状态 | 证据 |
| --- | --- | --- |
| README 写明：当前 REST 鉴权会阻断未认证网页业务、修复尚未发布 | 满足 | e375 改 README 与 `.env.example`；契约门 `readme.*` |
| 撤回「API/MCP-only 鉴权」措辞 | 满足 | e375 裁定已撤；memo §5.5 更新 |
| R-27 状态改为「功能修复候选待实现/验证、发布未完成」，保持 open | 满足 | `residue-registry.json` R-27 progress 含 e378/e379；status=open |

## 4. 结论

- 源码级合同：13 条中 10 条满足、3 条部分（#7 登录态错误处理、#9 部署属性、#13 `.bazi_api_key` 来源测试）。
- 覆盖清单：8 条中 7 条满足，**C8 未满足**（发布载荷未含修复）。
- 因此 R-27 **不能关闭**；下一步若要关闭，顺序是：补 #13 测试 → 具名发布更新（新构建）→ 在新载荷上重跑 §13 runbook 与浏览器主流程。

## 5. 本表未覆盖

- 未做日志脱敏系统检查（C6 剩余部分）；
- 未在 HTTPS/反代部署下验证 cookie 属性与同源判断；
- 未做多用户/远程账户（裁定明确不做）；
- MCP 鉴权属独立事项（R-28）。

## 追加（e398，2026-11-09）：#9 部署 cookie 属性

- 源码改动：`api_server._request_is_https(request)`（`request.url.scheme == "https"` 或 `X-Forwarded-Proto` 首段为 https），登录时 `set_cookie(..., secure=...)`。
- 真实 TLS 实测（自签证书 + uvicorn ssl）：`https` 登录 → `bazi_session=…; HttpOnly; Max-Age=28800; Path=/; SameSite=lax; Secure`；同一代码 `http` → **无 `Secure`**（本地明文仍可用）。
- 测试：`test_session_cookie_is_secure_over_https_and_behind_proxy`（TestClient 的 https / http / X-Forwarded-Proto 三种情形）；auth 文件 29 passed。
- 结论：#9 从「部分」改为「源码级满足」；**已发布 r126 仍不含该改动**，C8 不变。
