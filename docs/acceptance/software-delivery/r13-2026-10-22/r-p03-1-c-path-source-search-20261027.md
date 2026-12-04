# R-P03-1 C 路径：六条官方冲突的权威资料补核检索日志

- 日期：2026-10-27
- 执行：交付代理（DeepSeek Harness 会话），受 `adjudication-index.md` → `2026-10-27-codex-e72-adjudication.md` §1「选 C：继续执行并补核六冲突」约束
- 边界：**本日志只登记检索到的事实与缺口，不构成对六条冲突的改判，不关闭 R-P03-1，不构成最终验收**。外部裁定人仍须依据本日志与 e71/e72 作出裁定。
- 已核对象（此前证据）：e71（VSOP87/PyEphem 第三源复算）、e72（HKO 官方 PDF 逐条比对）。

## 1. 检索结果总表

| # | 来源 | URL | 状态 | 要点 |
| --- | --- | --- | --- | --- |
| S1 | 香港天文台「二十四節氣的日期及時間資料」页（中文） | https://www.hko.gov.hk/tc/gts/astronomy/Solar_Term.htm | FOUND | 页面注 1：「二十四節氣的天文資料是根據**英國皇家航海曆書局**及**美國海軍天文氣象台**提供的天文數據計算。」注 2：「以上的時間是香港時間，即協調世界時加 8小時。」 |
| S2 | 同上页面源码（年份数据接口） | https://www.hko.gov.hk/tc/gts/astronomy/data/files/24SolarTerms_<年>.xml | PARTIAL | 页面 JS 仅生成「当前年 + 2 年」选项（2026–2028）；对 1912/1913/1917/1927/1928/1979 请求该 XML 均返回 HTTP 404（错误页 180,902 B）。**HKO 网站不提供这六个年份的机读数据**，历史值只能取官方 PDF（e72 已用）。 |
| S3 | 香港天文台「History of Hong Kong Time Service」 | https://www.hko.gov.hk/en/gts/time/History_of_HK_Time_Service.htm | FOUND | 「In 1904, Greenwich Mean Time was adopted as the basis for Hong Kong Time (8 hours in advance of Greenwich Mean Time).」「On 1 January 1972, Hong Kong adopted UTC as official time standard.」→ 六条中 1912/1913/1917/1927/1928 的官方时刻基准是 **GMT+8（≈UT1 钟面）**，1979 的基准是 **UTC+8（IERS 闰秒制）**，与 e74 的 `utc_offset_source` 标签一致。 |
| S4 | 国立天文台（日本）暦要項 PDF 版一覧 | https://eco.mtk.nao.ac.jp/koyomi/yoko/archives.html | PARTIAL | 机读 PDF 覆盖 1946 年（昭和21年抜粋）以后；1912/1913/1917/1927/1928 仅有图书馆扫描件（`library.nao.ac.jp/kichou/archive/...kmview.html`），非机读、且为日本标准时（UTC+9）。1979 年 PDF 存在于列表中，但本次未做 OCR 取数（扫描件，工作量与本轮边界不匹配）。 |
| S5 | HKO 对节气的勘误/修订通告 | （在 hko.gov.hk 站内检索「勘誤/更正/solar term revision」） | NOT_FOUND | 未发现 HKO 就历史节气日期发布过勘误、修订或「以网站数据为准」的声明；S2 显示网站也不承载这些年份，故不存在「PDF 旧值 vs 网站新值」可作裁决的替代口径。 |
| S6 | 中央研究院「兩千年中西曆轉換」 | https://sinocal.sinica.edu.tw/ | NOT_APPLICABLE | 仅做中历⇄西历日期换算（`/luso.php`、`batch.php`），不提供节气时刻或节气日期查询。 |

## 2. 由 S1/S3 得到的两条新事实（写入裁定材料）

1. **官方口径来源已明示**：HKO 的节气数据来源为 HMNAO（英国皇家航海历书局）+ USNO（美国海军天文气象台）的历史天文数据。六条冲突因此不是「两套现代理论之争」，而是**二十世纪上半叶历书计算基线与现代历表（JPL DE440s + IERS 时标）之间的差异**。
2. **时标基线已明示**：1912–1971 年香港官方时间为 GMT+8（即 UT1 近似钟面），1972 年起才改用 UTC。e74 对这六条采用的偏移来源标签（`pre1972_utc_tracks_ut1_within_0.1s` 与 `iers_leap_seconds`）与 HKO 自述一致，不存在「用错时标」这一怀疑方向。

## 3. 六条冲突的当前判定（不变）

六条仍为 **PENDING_SOURCE_REVIEW**。理由：

- 现代独立复算（e71：PyEphem/VSOP87；e74：Skyfield/DE440s）与本地表同侧；但两次复算共用「现代历表 + 现代 ΔT」这一前提，不能反过来证明官方旧值错误。
- 官方 PDF 是权威发布物，且其计算基线（HMNAO/USNO 当年数据、1912/1913 更标注「根据实际观测」）不可得，无法把差异归到某一具体环节。
- 未发现官方勘误，也没有可机读的第三方东亚历书对同六条给出独立日期（S4/S6），缺少裁决所需的第二权威。

## 4. 交给外部裁定人的最小请求

若要关闭 R-P03-1，请裁定人给出以下任一项：

1. HKO 当年计算底稿或年报中的节气观测/计算记录（1912/1913 标注「实际观测」的原始值）；或
2. HMNAO/USNO 对应年份的历史历表数据（用于判定差异是否落在其计算基线内）；或
3. 授权以「双方都接受的第三方权威历书（如日本暦要項扫描件 OCR、紫金山天文台历史年历）」作为裁决依据，并说明日期归属规则。

在获得上述任一项之前，本条维持 open，本地表不改、六条不关。

## 5. 检索留痕

命令与原始抓取物保存在 `.tmp/`（`hko_st.html`、`st_1912.xml`…`st_1979.xml`），HTTP 状态见 S2；页面引文以本文件正文为准。检索工具：`web_search` + `web_fetch` + `curl`，环境见 `release-manifest.json` 依赖段。
