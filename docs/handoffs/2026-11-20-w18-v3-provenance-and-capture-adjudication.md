# ADJ-20261120-005 — W-18 v3 静态复核：不定稿，不部署，不运行探针

日期：2026-11-20（Asia/Shanghai）。事项：第 24 轮送审的 provision v3、load-probe v3、C 链修订 3 及 README/MANIFEST。替代 [ADJ-20261120-004](2026-11-20-w18-v2-provision-and-probe-adjudication.md) 的下一步送审要求；其历史结论、禁止范围及已消费票据不改。状态：W 阻塞。不是执行票、技术验收或四书总目标验收。

## 1. 裁定

继续采用 **C：机主或独立授权管理员人工部署，独立非管理员 `w18runner` 以 Low 运行** 的设计方向，不接受 Medium 代替或提权 Harness 自律隔离。静态接受 v3 取消 `Bypass`、采用固定路径和正常 `-File`、以最终 DACL 原子创建目录，以及探针首异即停、不自动清理的修订方向；不将其当作已部署或已实测。

**本版源码不定稿，不批准编译或复制；不批准执行 provision 建四目录、建账号/任务、改 ACL/MIC，也不预批一次探针。** `W18-Evidence` 可以保留为设计上的第四目录，但必须由独立观察方控制，不能按 v3 的运行者可修改方式承担权威证据。正控写入只用单独的 `W18-Sentinel`，不与权威捕获共用写面。

## 2. 独立核对及阻断

| 对象 | 字节 | 独立复算 SHA-256 |
|---|---:|---|
| provision v3 | 20,064 | `090D2AC3726102BE1FF30B5174B18EB97A7D2B6831139206D55B1EDFB3A71E84` |
| load-probe v3 | 8,588 | `88C2BE8AED641739186B41231C04839924051D493CDFECB453DE5209AAD76001` |
| C 链修订 3 | 24,182 | `1BE960B176314620F00A173FD311A0C8DDD3A37CC6A1D3CF3DF623DB2A32868C` |
| README | 11,762 | `3C0EEFC142F4EE8A6DFE6669E33AD7014CF1320B05FA374205BFE98F80D28644` |
| MANIFEST | 10,849 | `76D21979110E3C0FA95D686A05D4D6335146CC7C5BDFFF7A3B1336689C4FD7C5` |

1. **探针自哈希没有可执行的钉定顺序。** [探针:20](../superpowers/specs/2026-11-20-w18-probe-request/load-probe-20261120-v3.ps1#L20) 要求替换 SID 后取整文件 SHA，再把 SHA 写回同一正文的占位符。写回会改变被核字节，而 [探针:73](../superpowers/specs/2026-11-20-w18-probe-request/load-probe-20261120-v3.ps1#L73) 核的是最终文件。选择**外部钉定**：探针正文不得嵌入自己的预期整文件 SHA；启动器及独立复核回执核最终确切字节，探针自报值至多是观测。
2. **证据目录既不可能按文档为空，也不与被测身份隔离。** [provision:56](../superpowers/specs/2026-11-20-w18-probe-request/provision-20261120-v3.ps1#L56) 与 [:377](../superpowers/specs/2026-11-20-w18-probe-request/provision-20261120-v3.ps1#L377) 在 `W18-Evidence` 创建部署回执；[C 链:273](../superpowers/specs/2026-11-20-w18-c-launch-chain.md#L273) 又要求部署后该目录为空。目录授予 runner Modify 且标记 Low（[C 链:44](../superpowers/specs/2026-11-20-w18-c-launch-chain.md#L44)）；`CreateNew` 只约束初次创建，不能保护后续文件，尤其不能以关闭句柄后按同一路径重开求哈希证明捕获未被替换。修订须区分部署回执和运行捕获，明确部署后允许项与必须缺席的固定运行落点。原始双流、退出与元数据由不受 runner 写权限支配的观察端保存；只能把所需流通道交给被测进程，不能交证据目录或文件的任意写权。观察端不以管理员令牌执行探针或 W。
3. **当前的子进程身份检查发生在放行之后。** [C 链:209](../superpowers/specs/2026-11-20-w18-c-launch-chain.md#L209) 普通创建子进程，随后才在 [:216](../superpowers/specs/2026-11-20-w18-c-launch-chain.md#L216) 至 [:225](../superpowers/specs/2026-11-20-w18-c-launch-chain.md#L225) 检查令牌，事后终止不能否定已经执行的动作。下版必须保证**第一条探针指令前**完成实际子令牌放行，拒绝路径不能运行探针、二次启动或遗留可继续执行的未受控进程。明确所继承句柄的白名单、环境和 cwd，检查等待结果及退出码取得状态。Windows 普通启动与挂起启动、以及默认句柄继承的区别以微软的 [Process Creation Flags](https://learn.microsoft.com/en-us/windows/win32/procthread/process-creation-flags) 与 [CreateProcessW](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-createprocessw) 为准。本裁定不批准实跑或终止任何进程。
4. **部署核验需失败即停。** [provision:196](../superpowers/specs/2026-11-20-w18-probe-request/provision-20261120-v3.ps1#L196) 的标签读取可返回错误，而父目录/启动区分支只排除 Low；读取错误不可当成已验证无显式标签。把缺席、符合、异常区分，保留标签 SID、继承标志和策略位证据，并明确原子 DACL 与后续 Low 标签设置之间禁止投放执行件及启动任务。[C 链:272](../superpowers/specs/2026-11-20-w18-c-launch-chain.md#L272) 的 `Copy-Item` 不加 `-Force` 不构成排他创建；下版须用真正的排他落盘，并对读回原始字节核验。

## 3. 下一份送审件与部署后复核清单

DeepSeek Harness 仅可交**一份具名的 v4 修订文本**，保留 v3 原件；允许对已有文件做只读静态核对。无需重复报告根不存在或旧钉值不变。新稿须一次给齐：最终探针外部 pin 的求值次序、受保护的观察与捕获写面、实际令牌的放行顺序、编译和部署的独立申请。编译申请须列最终源字节、编译器绝对路径/身份/参数、固定输出与临时写面、产物核对及无自动部署。机主本人或机主指定的独立授权管理员才是未来部署人；高权 Harness 不是执行人。

未来部署获准后，由部署者先做独立只读验收，再提交一张探针票申请：

- 核物理路径和祖先无重解析、目录集合、所有者、DACL 与 MIC 实际回读；确认 runner 或其组不能替换启动件或改权威证据，确认 Sentinel 对 Low 的正控写面单独存在。
- 核宿主、最终 launcher、probe 的实际路径/长度/整文件 SHA、实际部署脚本的区域分类与有效执行策略；路径前缀 zone 0 不能代替部署文件实测。
- 核运行账号 SID、非管理员身份、任务 XML 的 principal、动作、argv、cwd 及授权面。任务配置不证明实际运行令牌；那是探针必须记录的证据。
- 核部署回执已存在且可证身份、运行捕获槽尚未创建、旧 G: 暂存未改、两处新 W 根仍未创建；任何异常保留现场并交回，不用清理使门通过。

只有新的独立裁定才能允许一次**无业务加载探针**：用实际 `w18runner` Low、指定凭据来源与受保护落点，交回任务 XML、实际令牌与进程身份、权限正反控、原始双流和分层退出证据。探针即便通过，也不批准 W、数据写入、生产接入或 D1–D7。未获新票前禁止编译、脚本自测或运行、账号/任务/目录/权限修改、签名、移除区域标记、改变/绕过策略、复制启动件、旧现场清理以及自动恢复 goal。前次提交许可不恢复。

## 4. 本轮边界

本轮只读审核正文及身份并登记裁定；未编译，未执行 provision、probe、W、Git 或 pytest，未实测令牌或部署区。裁定前只读检查 `C:\ProgramData\XuanJiZi` 与两处 `20261119b` 根均不存在；旧 feeder 为 16,326 B / `BD17FAADBE9AD46A0EA81D0FD219E4AEC5BDAED75DD9DC542984FB388851C4FE`。
