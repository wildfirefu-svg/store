# API 路由清单与覆盖状态（e462 起由门维护）

**这是什么**：`api_server.py` 当前暴露的全部 HTTP 路由，以及每条路由被「用户文档」和「快速启动流」覆盖到什么程度。这张表不是自评——`scripts/check_api_route_inventory.py` 每次都会从源码重算状态并与本表逐行比对，代码加了路由没进表、或表里写了不存在的路由、或状态写错，门立刻 FAIL。

**三个状态的含义**

- `documented`：`docs/user/*.md` 里有反引号 `` `METHOD /api/…` `` 子句，用户可以照着调。
- `exercised`：在 `scripts/verify_quickstart_flow.py` 的 `EXERCISED` 里，被真实起服务的快速启动流调用过（但用户文档没写）。
- `gap`：既没写进用户文档、也没被快速启动流调用过。**这是需要裁定的桶**——不是「已接受」，而是「当前没有任何一层证明它可用」。

**规模**：83 条路由 → documented 12 / exercised 11 / gap 60。

- documented: 12
- exercised: 11
- gap: 60

**为什么不直接把 62 条补成文档**：`gap` 里混着三类东西——面向用户的业务接口（命盘、档案、事件、导出）、诊断/管理接口（`/api/metrics`、`/api/requests`、`/api/admin/*`）、以及早期保留的兼容入口（`/api/analyze`、`/card`）。三类该不该写进用户文档、要不要扩展快速启动流去真调用，属于交付范围裁定，不是执行方单方面能定的；本表的职责是把规模摆到台面上。

| 方法 | 路径 | 状态 | 依据 |
|---|---|---|---|
| GET | / | exercised | verify_quickstart_flow.EXERCISED |
| GET | /api/admin/audit | documented | docs/user 反引号端点 |
| POST | /api/admin/backup | documented | docs/user 反引号端点 |
| POST | /api/admin/backup/download | exercised | verify_quickstart_flow.EXERCISED |
| POST | /api/admin/restore | documented | docs/user 反引号端点 |
| POST | /api/admin/restore/upload | gap | 两处都没有 |
| GET | /api/analyses/{analysis_id} | gap | 两处都没有 |
| POST | /api/analyses/{analysis_id}/feedback | gap | 两处都没有 |
| POST | /api/analyze | gap | 两处都没有 |
| POST | /api/analyze/pdf | gap | 两处都没有 |
| GET | /api/archives | gap | 两处都没有 |
| GET | /api/archives/{archive_id} | documented | docs/user 反引号端点 |
| GET | /api/archives/{archive_id}/revisions | gap | 两处都没有 |
| POST | /api/archives/{archive_id}/revisions | gap | 两处都没有 |
| POST | /api/archives/{archive_id}/revisions/{revision_id}/publish | gap | 两处都没有 |
| GET | /api/archives/{archive_id}/revisions/{revision_id}/regenerate/stream | gap | 两处都没有 |
| POST | /api/auth/login | documented | docs/user 反引号端点 |
| POST | /api/auth/logout | documented | docs/user 反引号端点 |
| GET | /api/auth/status | documented | docs/user 反引号端点 |
| GET | /api/benchmark/report/{run_id} | gap | 两处都没有 |
| GET | /api/benchmark/runs | gap | 两处都没有 |
| GET | /api/benchmark/runs/{run_id} | gap | 两处都没有 |
| GET | /api/card/{chart_id} | gap | 两处都没有 |
| POST | /api/chart | exercised | verify_quickstart_flow.EXERCISED |
| POST | /api/chart/candidates | exercised | verify_quickstart_flow.EXERCISED |
| POST | /api/chart/solar-compare | gap | 两处都没有 |
| GET | /api/chart/{chart_id} | gap | 两处都没有 |
| GET | /api/charts | exercised | verify_quickstart_flow.EXERCISED |
| POST | /api/charts/reports/save | gap | 两处都没有 |
| POST | /api/charts/save | exercised | verify_quickstart_flow.EXERCISED |
| DELETE | /api/charts/{chart_id} | documented | docs/user 反引号端点 |
| PUT | /api/charts/{chart_id} | gap | 两处都没有 |
| GET | /api/charts/{chart_id}/analyses | gap | 两处都没有 |
| GET | /api/charts/{chart_id}/conversation-summaries | gap | 两处都没有 |
| POST | /api/charts/{chart_id}/conversation-summaries | gap | 两处都没有 |
| GET | /api/charts/{chart_id}/data | exercised | verify_quickstart_flow.EXERCISED |
| GET | /api/charts/{chart_id}/export | documented | docs/user 反引号端点 |
| GET | /api/charts/{chart_id}/facts | gap | 两处都没有 |
| POST | /api/charts/{chart_id}/facts | gap | 两处都没有 |
| POST | /api/charts/{chart_id}/facts/{fact_id}/retract | gap | 两处都没有 |
| GET | /api/charts/{chart_id}/history | gap | 两处都没有 |
| POST | /api/charts/{chart_id}/history | gap | 两处都没有 |
| GET | /api/charts/{chart_id}/life-events | gap | 两处都没有 |
| POST | /api/charts/{chart_id}/life-events | gap | 两处都没有 |
| GET | /api/charts/{chart_id}/model-outputs | gap | 两处都没有 |
| GET | /api/charts/{chart_id}/reports | gap | 两处都没有 |
| GET | /api/charts/{chart_id}/reports/archives | gap | 两处都没有 |
| GET | /api/charts/{chart_id}/timeline | gap | 两处都没有 |
| GET | /api/charts/{chart_id}/versions | documented | docs/user 反引号端点 |
| GET | /api/charts/{chart_id}/versions/{version} | documented | docs/user 反引号端点 |
| GET | /api/charts/{chart_id}/visualization | gap | 两处都没有 |
| GET | /api/chat/stream | gap | 两处都没有 |
| GET | /api/clients | gap | 两处都没有 |
| POST | /api/clients | exercised | verify_quickstart_flow.EXERCISED |
| DELETE | /api/clients/{client_id} | documented | docs/user 反引号端点 |
| GET | /api/clients/{client_id} | exercised | verify_quickstart_flow.EXERCISED |
| PUT | /api/clients/{client_id} | gap | 两处都没有 |
| GET | /api/clients/{client_id}/analyses | gap | 两处都没有 |
| GET | /api/clients/{client_id}/charts | gap | 两处都没有 |
| DELETE | /api/clients/{client_id}/charts/{chart_id} | gap | 两处都没有 |
| POST | /api/clients/{client_id}/charts/{chart_id} | exercised | verify_quickstart_flow.EXERCISED |
| GET | /api/feedback/stats | gap | 两处都没有 |
| GET | /api/health | exercised | verify_quickstart_flow.EXERCISED |
| GET | /api/jobs/{job_id} | gap | 两处都没有 |
| GET | /api/jobs/{job_id}/download | gap | 两处都没有 |
| GET | /api/kb/search | gap | 两处都没有 |
| GET | /api/kb/stats | gap | 两处都没有 |
| DELETE | /api/life-events/{event_id} | gap | 两处都没有 |
| POST | /api/lunar-to-solar | gap | 两处都没有 |
| GET | /api/metrics | gap | 两处都没有 |
| GET | /api/requests | gap | 两处都没有 |
| POST | /api/solar-time | gap | 两处都没有 |
| POST | /api/tools/case/search | gap | 两处都没有 |
| POST | /api/tools/compare | gap | 两处都没有 |
| POST | /api/tools/hehun | gap | 两处都没有 |
| POST | /api/tools/liunian | gap | 两处都没有 |
| POST | /api/tools/name/eval | gap | 两处都没有 |
| POST | /api/tools/name/gen | gap | 两处都没有 |
| POST | /api/tools/zeri | gap | 两处都没有 |
| GET | /benchmark | gap | 两处都没有 |
| GET | /card | gap | 两处都没有 |
| GET | /test | gap | 两处都没有 |
| GET | /tools | gap | 两处都没有 |

## 未覆盖端点（gap）清单

- `POST /api/admin/restore/upload`
- `GET /api/analyses/{analysis_id}`
- `POST /api/analyses/{analysis_id}/feedback`
- `POST /api/analyze`
- `POST /api/analyze/pdf`
- `GET /api/archives`
- `GET /api/archives/{archive_id}/revisions`
- `POST /api/archives/{archive_id}/revisions`
- `POST /api/archives/{archive_id}/revisions/{revision_id}/publish`
- `GET /api/archives/{archive_id}/revisions/{revision_id}/regenerate/stream`
- `GET /api/benchmark/report/{run_id}`
- `GET /api/benchmark/runs`
- `GET /api/benchmark/runs/{run_id}`
- `GET /api/card/{chart_id}`
- `GET /api/chart/{chart_id}`
- `POST /api/chart/solar-compare`
- `POST /api/charts/reports/save`
- `PUT /api/charts/{chart_id}`
- `GET /api/charts/{chart_id}/analyses`
- `GET /api/charts/{chart_id}/conversation-summaries`
- `POST /api/charts/{chart_id}/conversation-summaries`
- `GET /api/charts/{chart_id}/facts`
- `POST /api/charts/{chart_id}/facts`
- `POST /api/charts/{chart_id}/facts/{fact_id}/retract`
- `GET /api/charts/{chart_id}/history`
- `POST /api/charts/{chart_id}/history`
- `GET /api/charts/{chart_id}/life-events`
- `POST /api/charts/{chart_id}/life-events`
- `GET /api/charts/{chart_id}/model-outputs`
- `GET /api/charts/{chart_id}/reports`
- `GET /api/charts/{chart_id}/reports/archives`
- `GET /api/charts/{chart_id}/timeline`
- `GET /api/charts/{chart_id}/visualization`
- `GET /api/chat/stream`
- `GET /api/clients`
- `PUT /api/clients/{client_id}`
- `GET /api/clients/{client_id}/analyses`
- `GET /api/clients/{client_id}/charts`
- `DELETE /api/clients/{client_id}/charts/{chart_id}`
- `GET /api/feedback/stats`
- `GET /api/jobs/{job_id}`
- `GET /api/jobs/{job_id}/download`
- `GET /api/kb/search`
- `GET /api/kb/stats`
- `DELETE /api/life-events/{event_id}`
- `POST /api/lunar-to-solar`
- `GET /api/metrics`
- `GET /api/requests`
- `POST /api/solar-time`
- `POST /api/tools/case/search`
- `POST /api/tools/compare`
- `POST /api/tools/hehun`
- `POST /api/tools/liunian`
- `POST /api/tools/name/eval`
- `POST /api/tools/name/gen`
- `POST /api/tools/zeri`
- `GET /benchmark`
- `GET /card`
- `GET /test`
- `GET /tools`

## 边界

- 本表只统计 `api_server.py` 的装饰器路由与 `app.api_route`；FastAPI 自带文档页（`/docs`、`/redoc`、`/openapi.json`、`/docs/oauth2-redirect`）不算产品路由，已排除。
- `exercised` 只证明「快速启动流真的调过并断言过状态码」，不证明每个字段语义正确；`documented` 只证明文档写了这条路径，不证明文档与实现一致。
- 静态挂载（SPA 根路径）与 MCP 服务的工具面不在此表内，属另行登记的验收范围。
