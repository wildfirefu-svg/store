# W-18 v5 执行合同（唯一一套）

本目录只有一套流程。v4 目录保留为历史与未改件的出处；v5 的探针与部署脚本直接沿用 v4 原件，不复制、不改名。

```
docs/superpowers/specs/2026-11-20-w18-probe-request/
  v4/  历史：探针、部署脚本（仍然有效且未改）、v4 源码与说明
  v5/  本次窄修：launcher 源码、observer 源码、修订说明（本目录）
```

## 角色

| 角色 | 能做什么 | 不能做什么 |
| --- | --- | --- |
| 机主 / 独立管理员 | 建 `W18-Build`、替换占位符、编译、按后续部署票部署 | 不得用 Bypass 或改执行策略；不得跳过身份门 |
| `w18runner`（Low） | 只运行 launcher，读探针与启动器区，写 `W18-Sentinel` | 读或写 `W18-Evidence`；改启动器区任何文件 |
| SYSTEM（observer） | 建管道、触发任务、写 `W18-Evidence` | 以管理员身份运行 W |
| DeepSeek Harness | 只读核对、出文本与裁定申请 | 编译、部署、建账号、注册任务、跑探针、执行 W |

## 顺序（缺一步即停）

1. **阶段 0a** 机主在 `W18-Build\load-probe-20261120-v4.ps1` 替换 `__W18_RUNNER_SID__`，回报字节数与 SHA-256。
2. **阶段 0b** 机主在 `W18-Build\w18-low-launcher.cs`（来自本目录）替换 `__W18_RUNNER_SID__`、`__W18_PROBE_SHA256__`、`__W18_PROBE_BYTES__`，回报字节数与 SHA-256；Harness 只读核对替换行之外逐字节一致。
3. **阶段 1** 编译 launcher（单次），回报退出码、输出原文、exe 字节数与 SHA、`W18-Build` 清单。
4. **阶段 2a** 机主把 launcher 产物 pin 写进 `W18-Build\w18-observer.cs`，回报字节数与 SHA；Harness 同样只读核对。
5. **阶段 2b** 编译 observer（单次），回报同上。
6. **部署票**（另裁）：把两 exe 与定稿探针、marker 放进 `W18-Launcher`，按 provision v4 的 ACL/标签/回读要求执行。
7. **探针票**（另裁）：注册两个任务后单次运行，证据落 `W18-Evidence`。

## 编译固定参数

```
C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /nologo /target:exe /platform:anycpu /optimize+ /debug- /out:"C:\ProgramData\XuanJiZi\W18-Build\<name>.exe" "C:\ProgramData\XuanJiZi\W18-Build\<name>.cs"
```

`csc.exe` 身份：2,759,232 B / `4A6D0864E19C0368A47217C129B075DDDF61A6A262388F9D21045D82F3423ED7`。
只写 `/out:` 一个文件；不使用 TEMP；`W18-Build` 之外出现任何新文件即判失败。

## 结果怎么读

- observer 退出 0：探针退出 0 且任务结果 0——这是唯一可称通过的情形。
- 73：探针跑了并失败（`probe_exit` 原值在 `run.meta.json`）。
- 72：控制通道不能证明探针跑过（未被放行、被终止、或控制行缺失/重复）。
- 74：任务结果与自己写的控制行不一致。
- 证据文件已存在时 observer 退 66，不覆盖；`W18-Evidence` 必须为空目录才开始。

## 未实测（不得靠放宽门解决）

1. S4U 令牌是否恰为 Medium；不是则改设计。
2. Medium/Low 进程能否对 SYSTEM 管道取 `PROCESS_QUERY_LIMITED_INFORMATION`；不能则改设计。
3. `STARTUPINFOEX` 的实际 `Marshal.SizeOf` 数值；编译回执应附上。
