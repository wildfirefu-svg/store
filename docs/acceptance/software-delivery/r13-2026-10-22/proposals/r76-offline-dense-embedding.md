# R-76 草案：稠密嵌入只允许本地缓存，避免检索请求联网空等（未应用，待 C 类裁定）

## 问题

案例检索的稠密分支在 `knowledge-base/case_retrieval.py` 四处构造
`SentenceTransformerEmbeddingFunction(model_name='paraphrase-multilingual-MiniLM-L12-v2')`（513/551/700/734 行附近）。
该构造在模型未缓存时会访问 `huggingface.co`：每文件 10 s 连接超时、5 次重试。
e637 实测单个检索请求 **90 s 不返回**、整文件跑测试时挂起 **>600 s**；本机 `~/.cache/huggingface/hub`
有该模型时仍先联网校验，弱网/离线环境下用户点一次检索就是长时间卡死。

## 补丁（`evidence/e663-raw/r76.patch`，3,659 B，仅 case_retrieval.py）

新增 `_dense_embedding_fn()`，四处构造统一改为调用它：

1. 先在本地 HF 缓存目录里找 `models--*MiniLM-L12-v2*`（尊重 `HF_HOME`，缺省 `~/.cache/huggingface`）；
2. 找不到 → `raise RuntimeError(...)`，由调用方既有 `except` 分支退回简单匹配（离线可用、时间有界）；
3. 找到了 → `HF_HUB_OFFLINE=1` / `TRANSFORMERS_OFFLINE=1`（`setdefault`，不覆盖用户显式设置）后再构造，
   保证一个网络包都不发。

## 隔离验证（e663）

| 场景 | 未补丁 | 补丁 |
|---|---|---|
| 冷缓存（`HF_HOME` 指向空目录） | **60 s 内不返回**（日志仍是 `Retrying in 8s [Retry 4/5]`） | **0.84 s 抛 RuntimeError**，明确说明未缓存、跳过下载 |
| 热缓存（默认 HF_HOME） | 可用 | **7.63 s 构造成功**（行为不变） |
| 冷缓存下的端到端检索 | 未跑（会挂） | **0.93 s 返回 3 条结果**（退回简单匹配，命中 REAL0007 等） |

## 一条失败的尝试（留档）

第一版补丁用 `SentenceTransformerEmbeddingFunction(..., local_files_only=True)`。本仓库 `sentence_transformers==2.7.0`
不接受该参数：`TypeError: SentenceTransformer.__init__() got an unexpected keyword argument 'local_files_only'`
（chromadb 会把多余 kwargs 原样转给 SentenceTransformer）。所以第二版改为「缓存探测 + 环境变量离线」。

## 代价与边界

- 行为变化：无缓存环境下不再尝试下载，改用简单匹配（`similarity` 数值与稠密检索不可直接比较）。
- 需要稠密检索的用户要先预下载模型（`huggingface-cli download ...`），这需要在文档里写明。
- 只影响案例检索；知识库检索（`search_vector.py`）与 MCP 工具面未改。
