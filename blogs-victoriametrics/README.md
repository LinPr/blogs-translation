# VictoriaMetrics 博客中文翻译

本目录收录 [VictoriaMetrics 官方博客](https://victoriametrics.com/blog/) 全部英文文章的简体中文翻译。

**共计 200 篇**，覆盖 2022-01 至 2026-11。

> 📌 **文件编号说明**
>
> 文件名格式为 `<编号>-<slug>.md`，**编号按原始发布日期从旧到新递增**：
> `001` 是最早的文章（2022-01-06），`199` 是最新的一篇（2026-11-17）。
> 找最新文章 → 直接看该年份目录里编号最大的那个。

---

## 目录结构

```
blogs-victoriametrics/
├── README.md                 # 本文件
├── TRANSLATION_GUIDE.md      # 翻译规范
├── _manifest.json            # 权威编号表（标题 / URL / 日期 / 编号）
├── scripts/fetch.py          # 枚举 + 抓取脚本
├── .staging/                 # 抓取到的英文原文（临时，可删）
├── 2022/   (17 篇)  编号 001–017
├── 2023/   (27 篇)  编号 018–044
├── 2024/   (42 篇)  编号 045–086
├── 2025/   (58 篇)  编号 087–144
└── 2026/   (55 篇)  编号 145–199
```

---

## 年份分布

| 年份 | 篇数 | 编号区间 |
|------|------|---------|
| 2022 | 17 | 001 – 017 |
| 2023 | 27 | 018 – 044 |
| 2024 | 42 | 045 – 086 |
| 2025 | 58 | 087 – 144 |
| 2026 | 55 | 145 – 199 |
| **合计** | **199** | 001 – 199 |

---

## 专题速查

VictoriaMetrics 博客的内容大致可分为几条主线，按主题查找时可参考：

| 主题 | 说明 |
|------|------|
| 产品演进 | `momentum-*`、`features-roundup-*` 系列，年度回顾与功能盘点 |
| 性能与内部实现 | Go 语言优化、索引结构、内存布局、压缩算法 |
| 可观测性栈 | VictoriaMetrics / VictoriaLogs / VictoriaTraces 三件套的定位与选型 |
| 与 OTel 集成 | OpenTelemetry 接入、OTLP 数据写入 |
| 与 Prometheus 生态 | PromQL 兼容性、remote_write、迁移指南 |
| 运维实践 | 容量规划、高可用、监控告警、troubleshooting |
| 案例研究 | 各公司使用 VictoriaMetrics 的实践 |

---

## 相关目录

- [`../blogs-otel/`](../blogs-otel/) — OpenTelemetry 官方博客翻译
- [`../blogs-grafana/`](../blogs-grafana/) — Grafana 官方博客翻译
- [`../blogs-kubernetes/`](../blogs-kubernetes/) — Kubernetes 官方博客翻译
- [`../blogs-cncf/`](../blogs-cncf/) — CNCF 博客翻译
- [`../victoriametrics-stack.md`](../victoriametrics-stack.md) — 自研 VictoriaMetrics 技术栈长文
- [`../victorialogs-qa.md`](../victorialogs-qa.md) — VictoriaLogs 问答
- [`../victorialogs-report.md`](../victorialogs-report.md) — VictoriaLogs 调研报告

<!-- ARTICLES:BEGIN -->

## 篇目表

| # | 日期 | 中文标题 | 原文标题 |
|---:|------|---------|---------|
| 001 | 2022-01-06 | [下载量突破 3600 万，VictoriaMetrics 跃升至新高度：2021 年度回顾](2022/001-momentum-2021.md) | With 36M+ Downloads, VictoriaMetrics Skyrockets to New Heights: 2021 in Review |
| 002 | 2022-01-07 | [VictoriaMetrics 2021 年有哪些新东西？](2022/002-features-roundup-2021.md) | What's new in VictoriaMetrics 2021? |
| 003 | 2022-01-07 | [Vicky 用户社区 2021：感谢所有贡献！](2022/003-user-community-2021.md) | Vicky User Community 2021: Thank You for the Contributions! |
| 004 | 2022-01-17 | [对兼容 Prometheus 的时间序列数据库做 benchmark](2022/004-remote-write-benchmark.md) | Benchmarking Prometheus-compatible time series databases |
| 005 | 2022-02-14 | [Managed VictoriaMetrics 正式发布](2022/005-managed-victoriametrics-announcement.md) | Managed VictoriaMetrics announcement |
| 006 | 2022-02-28 | [VictoriaMetrics 关于攻击乌克兰的声明](2022/006-no-war.md) | VictoriaMetrics Statement re: Attack on Ukraine |
| 007 | 2022-03-11 | [在基于 ARM 的处理器上运行 VictoriaMetrics](2022/007-vm-on-arm.md) | Running VictoriaMetrics on ARM-based processors |
| 008 | 2022-04-04 | [Managed Prometheus 的定价对比](2022/008-managed-prometheus-pricing.md) | Pricing comparison for Managed Prometheus |
| 009 | 2022-04-08 | [2022 年 Q1 版本汇总：发布 VictoriaMetrics v1.76 及更多内容](2022/009-q1-2022-release-roundup.md) | Q1/2022 Release Roundup: Announcing VictoriaMetrics v1.76 & More |
| 010 | 2022-04-15 | [状态更新：团队安全，VictoriaMetrics 继续全速前进](2022/010-april-2022-company-status-update.md) | Status Update: Our Team Is Safe and VictoriaMetrics Continues Full Speed Ahead |
| 011 | 2022-05-10 | [vmagent 高可用示例](2022/011-vmagent-high-availability-examples.md) | vmagent High-Availability Examples |
| 012 | 2022-05-16 | [如何选择可扩展的开源时间序列数据库：扩展的代价](2022/012-the-cost-of-scale.md) | How to Choose a Scalable Open Source Time Series Database: The Cost of Scale |
| 013 | 2022-08-04 | [如何从 VictoriaMetrics 集群中下线一个 vmstorage 节点](2022/013-storage-node-decommission.md) | How to Decommission a vmstorage Node from a VictoriaMetrics Cluster |
| 014 | 2022-09-09 | [Grafana Mimir 与 VictoriaMetrics：性能测试](2022/014-mimir-benchmark.md) | Grafana Mimir and VictoriaMetrics: performance tests |
| 015 | 2022-09-22 | [VictoriaMetrics 的监控](2022/015-victoriametrics-monitoring.md) | VictoriaMetrics Monitoring |
| 016 | 2022-10-04 | [Cardinality explorer（基数分析器）](2022/016-cardinality-explorer.md) | Cardinality explorer |
| 017 | 2022-10-23 | [在 KubeCon NA、OSMC 与 OSA Con 2022 与 VictoriaMetrics 团队见面](2022/017-conferences-2022.md) | Meet the VictoriaMetrics team at KubeCon NA, OSMC & OSA Con 2022 |
| 018 | 2023-01-09 | [VictoriaMetrics 备份组件的最新进展](2023/018-latest-updates-for-backup-compnents-2023-q1.md) | Latest updates about backup components of VictoriaMetrics |
| 019 | 2023-01-16 | [监控基准测试：如何生成每秒 1 亿个 sample 的类生产数据](2023/019-benchmark-100m.md) | Monitoring benchmark: how to generate 100 million samples/s of production-like data |
| 020 | 2023-01-25 | [监控宇宙与更远处：我们的 2022 年度回顾](2023/020-momentum-2022.md) | Monitoring the Universe & Beyond: Our 2022 in Review |
| 021 | 2023-01-31 | [通过 vmalert 回填规则数据](2023/021-rules-replay.md) | Rules backfilling via vmalert |
| 022 | 2023-02-17 | [VictoriaMetrics 长期支持（LTS）：承诺、当前与下一个 LTS 版本](2023/022-lts-status-h1-2023.md) | VictoriaMetrics Long-Term Support (LTS): Commitment, Current and Next LTS Versions |
| 023 | 2023-02-24 | [2023 年 2 月 24 日——声明](2023/023-statement-feb-2023.md) | 24th of February 2023 - Statement |
| 024 | 2023-03-08 | [用 VictoriaMetrics remote write 协议节省网络成本](2023/024-victoriametrics-remote-write.md) | Save network costs with VictoriaMetrics remote write protocol |
| 025 | 2023-04-19 | [在开源版 VictoriaMetrics 中发布 Graphite 查询语言](2023/025-graphite-query-language-opensource.md) | Releasing Graphite Query Language in Open Source VictoriaMetrics |
| 026 | 2023-04-19 | [Q1 路线图回顾与 2023 Q2 展望](2023/026-q1-roadmap-review-2023.md) | Q1 Roadmap Review & Q2 2023 Look Ahead |
| 027 | 2023-05-08 | [如何用 Netdata Agent 配合 VictoriaMetrics 做监控](2023/027-using-victoriametrics-and-netdata.md) | How to use VictoriaMetrics for monitoring with Netdata Agent |
| 028 | 2023-05-19 | [永不触发的告警：它们是什么，以及如何处理](2023/028-never-firing-alerts.md) | Never-firing alerts: What they are and how to deal with them |
| 029 | 2023-06-22 | [发布 VictoriaLogs，VictoriaMetrics 从监控走向可观测性](2023/029-victorialogs-release.md) | VictoriaMetrics bolsters move from monitoring to observability with VictoriaLogs release |
| 030 | 2023-07-12 | [Q2 汇总：路线图回顾与 2023 Q3 展望](2023/030-q2-round-up-roadmap-review-q3-2023-look-ahead.md) | Q2 Round Up: Roadmap Review & Q3 2023 Look Ahead |
| 031 | 2023-08-01 | [我们为什么产生与收集日志：谈现代日志系统的易用性与成本](2023/031-about-logging.md) | Why we generate & collect logs: About the usability & cost of modern logging systems |
| 032 | 2023-09-08 | [BSL 只是短期解药：我们为什么选择开源](2023/032-bsl-is-short-term-fix-why-we-choose-open-source.md) | The BSL is a short-term fix: Why we choose open source |
| 033 | 2023-10-09 | [用 OpenCost 与 VictoriaMetrics 监控 Kubernetes 成本](2023/033-monitoring-kubernetes-costs-with-opencost-and-victoriametrics.md) | Monitoring Kubernetes costs with OpenCost and VictoriaMetrics |
| 034 | 2023-10-15 | [VictoriaMetrics 长期支持（LTS）：现状](2023/034-lts-status-h2-2023.md) | VictoriaMetrics Long-Term Support (LTS): Current State |
| 035 | 2023-10-18 | [time series 数据的异常检测：导论](2023/035-victoriametrics-anomaly-detection-handbook-chapter-1.md) | Anomaly Detection for Time Series Data: An Introduction |
| 036 | 2023-10-27 | [time series 数据的异常检测：异常类型](2023/036-victoriametrics-anomaly-detection-handbook-chapter-2.md) | Anomaly Detection for Time Series Data: Anomaly Types |
| 037 | 2023-11-03 | [势头：2023 年 2.68 亿次下载与 320% 增长](2023/037-momentum-2023.md) | Momentum: Announcing 268 Million Downloads & 320% Growth in 2023 |
| 038 | 2023-11-07 | [time series 数据库中的性能优化技巧：字符串 interning](2023/038-tsdb-performance-techniques-strings-interning.md) | Performance optimization techniques in time series databases: strings interning |
| 039 | 2023-11-17 | [time series 数据库中的性能优化技巧：函数缓存](2023/039-tsdb-performance-techniques-functions-caching.md) | Performance optimization techniques in time series databases: function caching |
| 040 | 2023-11-24 | [time series 数据库中的性能优化技巧：限制并发](2023/040-tsdb-performance-techniques-limiting-concurrency.md) | Performance optimization techniques in time series databases: Limiting concurrency |
| 041 | 2023-11-29 | [时间序列数据的异常检测：技术与模型](2023/041-victoriametrics-anomaly-detection-handbook-chapter-3.md) | Anomaly Detection for Time Series Data: Techniques and Models |
| 042 | 2023-12-06 | [VictoriaMetrics Enterprise——全球最快的开箱即用型开源监控：免费试用](2023/042-victoriametrics-enterprise-the-worlds-fastest-open-source-based-monitoring-try-it-for-free.md) | VictoriaMetrics Enterprise, the World’s Fastest Open-Source-Based Monitoring: Try It for Free |
| 043 | 2023-12-08 | [时间序列数据库的性能优化技巧：用 sync.Pool 优化 CPU 密集型操作](2023/043-tsdb-performance-techniques-sync-pool.md) | Performance optimization techniques in time series databases: sync.Pool for CPU-bound operations |
| 044 | 2023-12-21 | [五周年庆典](2023/044-5-year-anniversary-celebrations.md) | 5 Year Anniversary Celebrations |
| 045 | 2024-02-13 | [如何降低监控开销：用 VictoriaMetrics 替换 Prometheus](2024/045-reducing-costs-p1.md) | How to reduce expenses on monitoring: Swapping in VictoriaMetrics for Prometheus |
| 046 | 2024-03-19 | [VictoriaMetrics 机器学习把监控提升到新高度](2024/046-victoriametrics-machine-learning-takes-monitoring-to-the-next-level.md) | VictoriaMetrics Machine Learning takes monitoring to the next level |
| 047 | 2024-03-27 | [性能与资源占用对比：Grafana Agent vs. Prometheus Agent 模式 vs. VictoriaMetrics vmagent](2024/047-comparing-agents-for-scraping.md) | Comparing Performance and Resource Usage: Grafana Agent vs. Prometheus Agent Mode vs. VictoriaMetrics vmagent |
| 048 | 2024-05-24 | [ilert 如何通过 VictoriaMetrics 集成增强你的监控](2024/048-using-victoriametrics-and-ilert.md) | How ilert Can Help Enhance Your Monitoring With Its VictoriaMetrics Integration |
| 049 | 2024-05-30 | [VictoriaMetrics 以全球最具成本效益的监控削减 90% 数据存储账单](2024/049-victoriametrics-slashes-data-storage-bills-with-worlds-most-cost-efficient-monitoring.md) | VictoriaMetrics slashes data storage bills by 90% with world’s most cost-efficient monitoring |
| 050 | 2024-06-06 | [如何降低监控开销：更聪明地对待数据](2024/050-reducing-costs-p2.md) | How to reduce expenses on monitoring: be smarter about data |
| 051 | 2024-06-12 | [托管监控入门](2024/051-introduction-to-managed-monitoring.md) | Introduction to Managed Monitoring |
| 052 | 2024-06-19 | [通过 VictoriaMetrics Cloud 监控 Proxmox VE](2024/052-proxmox-monitoring-with-vmcloud.md) | Monitoring Proxmox VE via VictoriaMetrics Cloud |
| 053 | 2024-07-05 | [2024 Q2 回顾：VictoriaMetrics 与 VictoriaLogs 更新](2024/053-q2-2024-round-up-victoriametrics-and-victorialogs-updates.md) | Q2 2024 Round Up: VictoriaMetrics & VictoriaLogs Updates |
| 054 | 2024-07-16 | [Vendoring，或者说 go mod vendor：它到底是什么？](2024/054-vendoring-go-mod-vendor.md) | Vendoring, or go mod vendor: What Is It? |
| 055 | 2024-07-17 | [VictoriaMetrics 异常检测：2024 上半年有什么新东西？](2024/055-victoriametrics-anomaly-detection-updates-2024-q1-2.md) | VictoriaMetrics Anomaly Detection: What's New in H1 2024? |
| 056 | 2024-07-26 | [Golang Defer：从基础到陷阱](2024/056-defer-in-go.md) | Golang Defer: From Basic To Traps |
| 057 | 2024-08-02 | [Go 数组是如何工作的，以及 for-range 的坑](2024/057-go-array.md) | How Go Arrays Work and Get Tricky with For-Range |
| 058 | 2024-08-09 | [Go sync.Mutex：正常模式与饥饿模式](2024/058-go-sync-mutex.md) | Go sync.Mutex: Normal and Starvation Mode |
| 059 | 2024-08-09 | [排查时间序列数据库：我的指标去哪了？](2024/059-troubleshooting-tsdb.md) | Troubleshooting Time Series Databases: Where Did My Metrics Go? |
| 060 | 2024-08-16 | [Go Map 详解：键值对到底是如何存储的](2024/060-go-map.md) | Go Maps Explained: How Key-Value Pairs Are Actually Stored |
| 061 | 2024-08-20 | [VictoriaMetrics Cloud 将监控成本降低 5 倍](2024/061-victoriametrics-cloud-reduces-monitoring-costs-by-5x.md) | VictoriaMetrics Cloud reduces monitoring costs by 5x |
| 062 | 2024-08-23 | [Go sync.Pool 及其背后的机制](2024/062-go-sync-pool.md) | Go sync.Pool and the Mechanics Behind It |
| 063 | 2024-08-30 | [Go 中的 Slice：要么长大，要么回家](2024/063-go-slice.md) | Slices in Go: Grow Big or Go Home |
| 064 | 2024-08-30 | [开源软件许可证与营收增长率](2024/064-open-source-software-licenses-vs-revenue-growth-rates.md) | Open Source Software Licenses vs Revenue Growth Rates |
| 065 | 2024-09-05 | [社区问题：没有新 time series，为什么 churn rate 还很高？](2024/065-churn-rate-in-victoriametrics.md) | Community Question: High Churn Rate Without New Time Series? |
| 066 | 2024-09-06 | [Go sync.WaitGroup 与对齐问题](2024/066-go-sync-waitgroup.md) | Go sync.WaitGroup and The Alignment Problem |
| 067 | 2024-09-11 | [开源 Time Series 数据库的崛起](2024/067-the-rise-of-open-source-time-series-databases.md) | The Rise of Open Source Time Series Databases |
| 068 | 2024-09-13 | [Go sync.Cond：最容易被忽视的同步机制](2024/068-go-sync-cond.md) | Go sync.Cond, the Most Overlooked Sync Mechanism |
| 069 | 2024-09-20 | [Go Singleflight：融化在你的代码里，而不是在你的数据库里](2024/069-go-singleflight.md) | Go Singleflight Melts in Your Code, Not in Your DB |
| 070 | 2024-09-30 | [深入 Go 的 unique 包：简化版字符串驻留（string interning）](2024/070-go-unique-package-intern-string.md) | Inside Go's Unique Package: String Interning Simplified |
| 071 | 2024-10-04 | [Go sync.Map：用对的工具做对的事](2024/071-go-sync-map.md) | Go sync.Map: The Right Tool for the Right Job |
| 072 | 2024-10-11 | [Go I/O 的 Reader、Writer 与流动的数据](2024/072-go-io-reader-writer.md) | Go I/O Readers, Writers, and Data in Motion |
| 073 | 2024-10-18 | [Go I/O 的 Closer、Seeker、WriterTo 与 ReaderFrom](2024/073-go-io-closer-seeker-readfrom-writeto.md) | Go I/O Closer, Seeker, WriterTo, and ReaderFrom |
| 074 | 2024-10-22 | [用 VictoriaMetrics 监控 Azure AKS 与 Azure Linux](2024/074-monitoring-azure-aks-azure-linux-with-victoriametrics.md) | Monitoring Azure AKS & Azure Linux with VictoriaMetrics |
| 075 | 2024-10-28 | [在 KubeCon North America 2024 与我们的团队见面](2024/075-meet-our-team-at-kubecon-north-america-2024.md) | Meet Our Team at KubeCon North America 2024 |
| 076 | 2024-11-01 | [Go sync.Once 很简单……真的吗？](2024/076-go-sync-once.md) | Go sync.Once is Simple... Does It Really? |
| 077 | 2024-11-08 | [Go Runtime 的 Finalizer 与 KeepAlive](2024/077-go-runtime-finalizer-keepalive.md) | Go Runtime Finalizer and Keep Alive |
| 078 | 2024-11-11 | [VictoriaMetrics 异常检测：2024 Q3 有什么新东西？](2024/078-victoriametrics-anomaly-detection-updates-2024-q3.md) | VictoriaMetrics Anomaly Detection: What's New in Q3 2024? |
| 079 | 2024-11-13 | [VictoriaMetrics 用 VictoriaLogs 高效简化日志的复杂性](2024/079-victoriametrics-efficiently-simplifies-log-complexity-with-victorialogs.md) | VictoriaMetrics Efficiently Simplifies Log Complexity with VictoriaLogs |
| 080 | 2024-11-15 | [vmagent 如何通过聚合、去重等手段快速采集与发送指标](2024/080-vmagent-how-it-works.md) | How vmagent Collects and Ships Metrics Fast with Aggregation, Deduplication, and More |
| 081 | 2024-11-29 | [Go 中的弱指针：为什么现在值得关注](2024/081-go-weak-pointer.md) | Weak Pointers in Go: Why They Matter Now |
| 082 | 2024-12-18 | [VictoriaMetrics 助力 IHI Terrasun 在拉斯维加斯 12 亿美元清洁能源项目中大获成功](2024/082-victoriametrics-helps-ihi-terrasun-win-big-in-vegas-on-1.2b-clean-energy-project.md) | VictoriaMetrics helps IHI Terrasun Win Big in Vegas on $1.2B Clean Energy Project |
| 083 | 2024-12-20 | [从 net/rpc 到 Go 应用中的 gRPC](2024/083-go-net-rpc.md) | From net/rpc to gRPC in Go Applications |
| 084 | 2024-12-27 | [当 metric 遇上 vminsert：一段数据投递的故事](2024/084-vminsert-how-it-works.md) | When Metrics Meet vminsert: A Data-Delivery Story |
| 085 | 2024-12-30 | [vmstorage 如何处理来自 vminsert 的数据写入](2024/085-vmstorage-how-it-handles-data-ingestion.md) | How vmstorage Handles Data Ingestion From vminsert |
| 086 | 2024-12-31 | [vmstorage 如何处理数据：retention、merge、deduplication……](2024/086-vmstorage-retention-merging-deduplication.md) | How vmstorage Processes Data: Retention, Merging, Deduplication,... |
| 087 | 2025-01-02 | [VictoriaMetrics Cloud：2024 年 Q4 有哪些新东西？](2025/087-q4-2024-whats-new-victoriametrics-cloud.md) | VictoriaMetrics Cloud: What's New in Q4 2024? |
| 088 | 2025-01-10 | [HTTP/2 如何工作，以及如何在 Go 中启用它](2025/088-go-http2.md) | How HTTP/2 Works and How to Enable It in Go |
| 089 | 2025-01-29 | [VictoriaMetrics Tech Talk 直播：深入 blackbox 监控](2025/089-victoriametrics-tech-talk-stream-a-deep-dive-into-blackbox-monitoring.md) | VictoriaMetrics Tech Talk Stream: A Deep Dive into Blackbox Monitoring |
| 090 | 2025-02-02 | [vmstorage 的 IndexDB 是如何工作的](2025/090-vmstorage-how-indexdb-works.md) | How vmstorage's IndexDB Works |
| 091 | 2025-02-03 | [vmstorage 如何处理来自 vmselect 的查询请求](2025/091-vmstorage-how-it-handles-query-requests.md) | How vmstorage Handles Query Requests From vmselect |
| 092 | 2025-02-05 | [OpenTelemetry、Prometheus 与更多方案：哪个更适合指标采集与传输？](2025/092-opentelemetry-prometheus-and-more.md) | OpenTelemetry, Prometheus, and More: Which Is Better for Metrics Collection and Propagation? |
| 093 | 2025-02-07 | [Protobuf 如何工作——数据编码的艺术](2025/093-go-protobuf.md) | How Protobuf Works—The Art of Data Encoding |
| 094 | 2025-02-14 | [FOSDEM 2025 回顾](2025/094-fosdem-2025.md) | FOSDEM 2025 recap |
| 095 | 2025-02-20 | [2024 年增长 300%+：2025 年加入我们的团队！](2025/095-300-percent-growth-in-2024-join-our-team-in-2025.md) | 300%+ Growth in 2024: Join Our Team in 2025! |
| 096 | 2025-02-21 | [Prometheus 监控：instant 查询与 range 查询详解](2025/096-prometheus-monitoring-instant-range-query.md) | Prometheus Monitoring: Instant Queries and Range Queries Explained |
| 097 | 2025-02-21 | [Prometheus 指标详解：Counter、Gauge、Histogram 与 Summary](2025/097-prometheus-monitoring-metrics-counters-gauges-histogram-summaries.md) | Prometheus Metrics Explained: Counters, Gauges, Histograms & Summaries |
| 098 | 2025-02-24 | [2025 年 2 月 24 日声明：VictoriaMetrics 与乌克兰站在一起！](2025/098-statement-feb-2025.md) | 24th of February 2025 Statement: VictoriaMetrics Stands with Ukraine! |
| 099 | 2025-02-26 | [VictoriaLogs 状态更新：走向集群版](2025/099-victorialogs-status-update-heading-towards-the-cluster-version.md) | VictoriaLogs Status Update: Heading Towards the Cluster Version |
| 100 | 2025-02-27 | [实用的 Protobuf——从基础到最佳实践](2025/100-go-protobuf-basic.md) | Practical Protobuf - From Basic to Best Practices |
| 101 | 2025-03-06 | [在 SCaLE 22x 与我们的团队见面](2025/101-meet-our-team-at-scale-22x.md) | Meet Our Team at Scale 22x |
| 102 | 2025-03-07 | [深入 vmselect：VictoriaMetrics 的查询处理引擎](2025/102-vmselect-how-it-works.md) | Inside vmselect: The Query Processing Engine of VictoriaMetrics |
| 103 | 2025-03-11 | [前往伦敦：在 KubeCon Europe 2025 与我们的团队见面](2025/103-heading-to-london-meet-our-team-at-kubecon-europe-2025.md) | Heading to London: Meet Our Team at KubeCon Europe 2025 |
| 104 | 2025-03-18 | [Prometheus 告警入门：规则、Recording Rules 与 Alertmanager](2025/104-alerting-recording-rules-alertmanager.md) | Prometheus Alerting 101: Rules, Recording Rules, and Alertmanager |
| 105 | 2025-03-25 | [用 VictoriaLogs 从混沌到清晰](2025/105-victoriametrics-tech-talk-stream-from-chaos-to-clarity-with-victorialogs.md) | From Chaos to Clarity with VictoriaLogs |
| 106 | 2025-03-28 | [Go 中的 gRPC：流式 RPC、Interceptor 与 Metadata](2025/106-go-grpc-basic-streaming-interceptor.md) | gRPC in Go: Streaming RPCs, Interceptors, and Metadata |
| 107 | 2025-04-11 | [容器 CPU Requests 与 Limits 详解，以及 GOMAXPROCS 调优](2025/107-kubernetes-cpu-go-gomaxprocs.md) | Container CPU Requests & Limits Explained with GOMAXPROCS Tuning |
| 108 | 2025-04-18 | [不要默认上微服务：你以后会感谢我们的！](2025/108-dont-default-to-microservices-you-will-thank-us-later.md) | Don’t default to microservices: You’ll thank us later! |
| 109 | 2025-04-25 | [Prometheus 监控：函数、子查询、运算符与修饰符](2025/109-prometheus-monitoring-function-operator-modifier.md) | Prometheus Monitoring: Functions, Subqueries, Operators, and Modifiers |
| 110 | 2025-04-25 | [VictoriaMetrics Cloud：2025 年第一季度有什么新东西？](2025/110-q1-2025-whats-new-victoriametrics-cloud.md) | VictoriaMetrics Cloud: What's New in Q1 2025? |
| 111 | 2025-04-29 | [VictoriaLogs：差距、收获与成长](2025/111-victoriametrics-tech-talk-stream-victorialogs-gaps-gains-growth.md) | VictoriaLogs: Gaps, Gains & Growth |
| 112 | 2025-05-02 | [Go 中的优雅关闭：实用模式](2025/112-go-graceful-shutdown.md) | Graceful Shutdown in Go: Practical Patterns |
| 113 | 2025-05-06 | [VictoriaMetrics 在 LinuxFest Northwest 2025 与开源社区交流](2025/113-linuxfest-northwest-2025-recap.md) | VictoriaMetrics Connects with the Open Source Community at LinuxFest Northwest 2025 |
| 114 | 2025-05-09 | [VictoriaMetrics 各组件：入门指南](2025/114-victoriametrics-getting-started.md) | VictoriaMetrics Components: Getting Started |
| 115 | 2025-05-15 | [vmalert：让你的监控发挥到极致](2025/115-vmalert-maximize-your-monitoring.md) | vmalert: Maximize Your Monitoring |
| 116 | 2025-05-21 | [庆祝 GitHub 14K Star：春季更新](2025/116-celebrating-14k-stars-on-github-spring-update.md) | Celebrating 14K Stars on GitHub: Spring Update |
| 117 | 2025-05-22 | [vmalert：让你的监控发挥到极致（Tech Talk 配套文章）](2025/117-victoriametrics-tech-talk-stream-vmalert-maximize-your-monitoring.md) | vmalert: Maximize Your Monitoring (Tech Talk Companion) |
| 118 | 2025-05-23 | [Go synctest：解决不稳定的测试](2025/118-go-synctest.md) | Go synctest: Solving Flaky Tests |
| 119 | 2025-06-06 | [vmagent：15 分钟讲清核心功能](2025/119-vmagent-key-features-explained.md) | vmagent: Key Features Explained in Under 15 Minutes |
| 120 | 2025-06-09 | [开发者笔记：分布式追踪研究——与 Tempo 和 ClickHouse 的对比](2025/120-dev-note-distributed-tracing-with-victorialogs.md) | Developer's Note: Research on Distributed Tracing, Comparing With Tempo and ClickHouse |
| 121 | 2025-06-10 | [用 VictoriaMetrics Cloud 轻松完成集成](2025/121-integrations-made-easy-with-victoriametrics-cloud.md) | Integrations made easy with VictoriaMetrics Cloud |
| 122 | 2025-06-19 | [VictoriaLogs 全面释放：Cluster 版本发布，带来卓越的线性扩展能力](2025/122-victorialogs-unleashed-cluster-version-now-available-for-exceptional-linear-scaling.md) | VictoriaLogs Unleashed: Cluster Version Now Available for Exceptional, Linear Scaling |
| 123 | 2025-06-24 | [VictoriaMetrics Enterprise 组件推出 FIPS 140-3 兼容构建](2025/123-fips-140-3-compatible-builds-for-victoriametrics-enterprise-components.md) | FIPS 140-3 Compatible Builds for VictoriaMetrics Enterprise Components |
| 124 | 2025-07-02 | [MCP Server 集成与更多内容：VictoriaMetrics Cloud 2025 Q2 新特性](2025/124-q2-2025-whats-new-victoriametrics-cloud.md) | MCP Server Integration & Much More: What's New in VictoriaMetrics Cloud Q2 2025 |
| 125 | 2025-07-11 | [你好，新加坡！VictoriaMetrics Cloud 扩展到亚太地区](2025/125-cloud-new-region-ap-southeast-1.md) | Hello Singapore! VictoriaMetrics Cloud Expands to Asia Pacific |
| 126 | 2025-07-25 | [Go time 包中的单调时钟与墙上时钟](2025/126-go-time-monotonic-wall-clock.md) | Monotonic and Wall Clock Time in the Go time package |
| 127 | 2025-08-08 | [VictoriaLogs 实用写入指南：Message、Time 与 Stream](2025/127-victorialogs-concepts-message-time-stream.md) | VictoriaLogs Practical Ingestion Guide for Message, Time and Streams |
| 128 | 2025-08-20 | [vmanomaly 深入解析：用 AI 让告警更聪明（Tech Talk 配套文章）](2025/128-victoriametrics-tech-talk-stream-vm-anomaly-deep-dive.md) | vmanomaly Deep Dive: Smarter Alerting with AI (Tech Talk Companion) |
| 129 | 2025-08-22 | [告警最佳实践](2025/129-alerting-best-practices.md) | Alerting Best Practices |
| 130 | 2025-09-10 | [在 OTel Demo 中用 VictoriaMetrics 实现全栈可观测性](2025/130-victoriametrics-full-stack-observability-otel-demo.md) | Full-Stack Observability with VictoriaMetrics in the OTel Demo |
| 131 | 2025-09-24 | [打造可持续的开源商业模式——引言](2025/131-creating-a-sustainable-open-source-business-model.md) | Creating a Sustainable Open Source Business Model - Introduction |
| 132 | 2025-09-26 | [VictoriaMetrics 长期支持（LTS）：2025 下半年更新](2025/132-victoriametrics-long-term-support-h2-2025-update.md) | VictoriaMetrics Long-Term Support (LTS): H2 2025 Update |
| 133 | 2025-09-29 | [即将到来的会议与 Meetup：在哪里能见到我们的团队](2025/133-upcoming-conferences-and-meetups.md) | Upcoming Conferences & Meetups: Where to Meet Our Team |
| 134 | 2025-10-05 | [DreamHost 如何把内存占用削减 80%，并扩展到 7600 万条时间序列](2025/134-dreamhost-case-study.md) | How DreamHost Slashed Memory Usage by 80% and Scaled to 76 Million Time Series |
| 135 | 2025-10-07 | [VictoriaMetrics Cloud 2025 Q3 有什么新变化？从新增亚洲区域到主动告警](2025/135-q3-2025-whats-new-victoriametrics-cloud.md) | What's New in VictoriaMetrics Cloud Q3 2025? From new region in Asia to proactive alerts |
| 136 | 2025-10-27 | [舍弃 gRPC-Go：VictoriaTraces 支持 OTLP/gRPC 背后的故事](2025/136-opentelemetry-without-grpc-go.md) | Discarding gRPC-Go: The Story Behind OTLP/gRPC Support in VictoriaTraces |
| 137 | 2025-11-07 | [用 OpenTelemetry 与 VictoriaMetrics Stack 观测 AI Agent](2025/137-ai-agents-observability.md) | AI Agents Observability with OpenTelemetry and the VictoriaMetrics Stack |
| 138 | 2025-11-13 | [宣布下载量突破 10 亿，以及围绕 Logs、Traces、Metrics 的产品演进](2025/138-announcing-1b-downloads-and-product-development-with-logs-traces-metrics.md) | Announcing 1B+ Downloads & Product Development With Logs, Traces, Metrics |
| 139 | 2025-11-18 | [VictoriaMetrics Cloud 的新容量 Tier](2025/139-new-tiers-in-victoriametrics-cloud-2025.md) | New Capacity Tiers in VictoriaMetrics Cloud |
| 140 | 2025-12-01 | [VictoriaMetrics 可观测性生态的最新更新](2025/140-our-latest-updates-across-the-victoriametrics-observability-ecosystem.md) | Our latest updates across the VictoriaMetrics Observability ecosystem |
| 141 | 2025-12-15 | [VictoriaMetrics 通过 Red Hat OpenShift Operator 认证](2025/141-openshift-certification.md) | VictoriaMetrics Achieves Red Hat OpenShift Operator Certification |
| 142 | 2025-12-16 | [Spotify 借助 VictoriaMetrics 在大规模监控环境中获得性能与掌控力](2025/142-spotifys-performance-and-control-across-large-monitoring-environments-with-victoriametrics.md) | Spotify's performance & control across large monitoring environments with VictoriaMetrics |
| 143 | 2025-12-19 | [VictoriaMetrics 2025 开发者体验：年度回顾](2025/143-victoriametrics-2025-developer-experience-a-year-in-review.md) | VictoriaMetrics 2025 Developer Experience: A Year in Review |
| 144 | 2025-12-24 | [一家美国软件公司如何用 VictoriaMetrics 异常检测改进流量告警](2025/144-anomaly-detection-for-reliable-traffic-alerting-a-case-study.md) | How a US Software Provider Improved Traffic Alerting with VictoriaMetrics Anomaly Detection |
| 145 | 2026-01-09 | [用 VictoriaMetrics Stack 与 OpenTelemetry 观测 Vibe Coding 工具](2026/145-vibe-coding-observability.md) | Vibe coding tools observability with VictoriaMetrics Stack and OpenTelemetry |
| 146 | 2026-01-13 | [VictoriaMetrics Cloud 2025 年 Q4 有哪些新东西？新档位、更多部署选择、IaC 与告警规则](2026/146-q4-2025-whats-new-victoriametrics-cloud.md) | What's New in VictoriaMetrics Cloud Q4 2025? New tiers, more deployment options, IaC and alerting rules. |
| 147 | 2026-01-14 | [VictoriaLogs 基础：你需要知道的一切，配示例与图示](2026/147-victorialogs-architecture-basics.md) | VictoriaLogs Basics: What You Need to Know, with Examples & Visuals |
| 148 | 2026-01-26 | [VictoriaMetrics 2026 年 1 月生态更新](2026/148-victoriametrics-january-2026-ecosystem-updates.md) | VictoriaMetrics January 2026 Ecosystem Updates |
| 149 | 2026-02-03 | [VictoriaMetrics 异常检测（Anomaly Detection）2025 年有什么新东西](2026/149-victoriametrics-anomaly-detection-updates-2025.md) | What’s new in VictoriaMetrics Anomaly Detection (2025) |
| 150 | 2026-02-10 | [VictoriaMetrics Cloud 正式上线 VictoriaLogs：快速、高性价比的日志管理来了](2026/150-announcing-victorialogs-in-cloud.md) | VictoriaLogs in VictoriaMetrics Cloud: Fast, Cost-Effective Log Management is Here |
| 151 | 2026-02-11 | [VictoriaMetrics 在 FOSDEM、Cloud Native Days France 与 CfgMgmtCamp Ghent](2026/151-victoriametrics-fosdem-cloud-native-days-france-cfgmgmtcamp-ghent.md) | VictoriaMetrics at FOSDEM, Cloud Native Days France, and CfgMgmtCamp Ghent |
| 152 | 2026-02-25 | [VictoriaMetrics 2026 年 2 月生态更新](2026/152-victoriametrics-february-2026-ecosystem-updates.md) | VictoriaMetrics February 2026 Ecosystem Updates |
| 153 | 2026-03-20 | [Kubernetes 日志采集器基准测试：vlagent、Vector、Fluent Bit、OpenTelemetry Collector 等](2026/153-log-collectors-benchmark-2026.md) | Benchmarking Kubernetes Log Collectors: vlagent, Vector, Fluent Bit, OpenTelemetry Collector, and more |
| 154 | 2026-03-23 | [来自 OpenAI 的可观测性经验](2026/154-observability-lessons-from-openai.md) | Observability Lessons From OpenAI |
| 155 | 2026-04-05 | [VictoriaMetrics 2026 年 3 月生态更新](2026/155-victoriametrics-march-2026-ecosystem-updates.md) | VictoriaMetrics March 2026 Ecosystem Updates |
| 156 | 2026-04-16 | [VictoriaMetrics 在 KubeCon：用回溯采样优化 OpenTelemetry 中的尾采样](2026/156-kubecon-eu-2026-sampling.md) | VictoriaMetrics at KubeCon: Optimizing Tail Sampling in OpenTelemetry with Retroactive Sampling |
| 157 | 2026-04-21 | [VictoriaMetrics Cloud 2026 Q1 有哪些新东西？Logs、MCP Server、更好的告警，还有……一个秘密项目](2026/157-q1-2026-whats-new-victoriametrics-cloud.md) | What's New in VictoriaMetrics Cloud Q1 2026? Logs, MCP Server, Better Alerting, and... a Secret Project |
| 158 | 2026-04-23 | [VictoriaMetrics 异常检测有哪些新东西（2026 Q1）](2026/158-victoriametrics-anomaly-detection-updates-2026-q1.md) | What's new in VictoriaMetrics Anomaly Detection (Q1 2026) |
| 159 | 2026-04-23 | [VictoriaMetrics 在 KubeCon 阿姆斯特丹：社区亮点](2026/159-victoriametrics-at-kubecon-amsterdam.md) | VictoriaMetrics at KubeCon Amsterdam: Community Highlights |
| 160 | 2026-04-27 | [并非所有遥测都需要按高价付费](2026/160-not-all-telemetry-deserves-premium-pricing.md) | Not All Telemetry Requires Premium Pricing |
| 161 | 2026-05-06 | [VictoriaMetrics 2026 年 4 月生态更新](2026/161-victoriametrics-april-2026-ecosystem-updates.md) | VictoriaMetrics April 2026 Ecosystem Updates |
| 162 | 2026-05-08 | [多级可观测性：应对多样化工作负载的实用方案](2026/162-multi-tier-observability-a-practical-way-to-handle-diverse-workloads.md) | Multi-tiered Observability: A Practical Way to Handle Diverse Workloads |
| 163 | 2026-05-20 | [Airbnb 如何用 OpenTelemetry 与 vmagent 构建高吞吐 metrics pipeline](2026/163-how-airbnb-built-a-high-volume-metrics-pipeline-with-opentelemetry-and-vmagent.md) | How Airbnb Built a High-Volume Metrics Pipeline with OpenTelemetry and vmagent |
| 164 | 2026-05-26 | [Operator 现已提供长期支持（LTS）版本](2026/164-operator-lts.md) | Operator now has Long-Term Support (LTS) version |
| 165 | 2026-06-01 | [VictoriaMetrics 2026 年 5 月生态更新](2026/165-victoriametrics-may-2026-ecosystem-updates.md) | VictoriaMetrics May 2026 Ecosystem Updates |
| 166 | 2026-06-26 | [VictoriaLogs 如何以列式布局存储你的日志](2026/166-victorialogs-internals-columnar-storage-on-disk.md) | How VictoriaLogs Stores Your Logs in a Columnar Layout |
| 167 | 2026-07-03 | [LLM 应用与 Agent 的可观测性：OpenLIT SDK + VictoriaMetrics observability stack](2026/167-victoriametrics-openlit-agents-observability.md) | Observability for LLM Apps and Agents: OpenLIT SDK + VictoriaMetrics observability stack |
| 168 | 2026-07-13 | [VictoriaMetrics 2026 年中回顾](2026/168-victoriametrics-2026-mid-year-roundup.md) | VictoriaMetrics 2026 Mid Year Roundup |
| 169 | 2026-07-14 | [发布 vmestimator：为 VictoriaMetrics 与 Prometheus 提供实时 cardinality 估算](2026/169-vmestimator-announcement.md) | Announcing vmestimator: Real-time Cardinality Estimations for VictoriaMetrics and Prometheus |
| 170 | 2026-07-21 | [用 OpenLIT Collector 与 VictoriaMetrics observability stack 做 GPU 可观测性](2026/170-victoriametrics-openlit-gpu-observability.md) | GPU Observability with the OpenLIT Collector and the VictoriaMetrics observability stack |
| 171 | 2026-07-28 | [VictoriaMetrics Cloud 2026 Q2 新变化：透明的 Credits、导航改进，以及 Cluster 档位的新路径](2026/171-q2-2026-whats-new-victoriametrics-cloud.md) | What's New in VictoriaMetrics Cloud Q2 2026? Transparent Credits, Navigation Improvements, and a New Path for Cluster Tiers |
| 172 | 2026-07-31 | [Go 1.27 互动式导览](2026/172-go-1-27.md) | Go 1.27 interactive tour |
| 173 | 2026-08-10 | [VictoriaMetrics 2026 年 7 月生态更新](2026/173-victoriametrics-july-2026-ecosystem-updates.md) | VictoriaMetrics July 2026 Ecosystem Updates |
| 174 | 2026-08-11 | [VictoriaMetrics 异常检测新进展（2026 Q2）](2026/174-victoriametrics-anomaly-detection-updates-2026-q2.md) | What's new in VictoriaMetrics Anomaly Detection (Q2 2026) |
| 175 | 2026-08-12 | [可观测性的第六感：让异常检测落地到现实](2026/175-observabilitys-sixth-sense-grounding-anomaly-detection-in-reality.md) | Observability's Sixth Sense: Grounding Anomaly Detection in Reality |
| 176 | 2026-08-24 | [开源就是好营销](2026/176-open-source-is-good-marketing.md) | Open Source Is Good Marketing |
| 177 | 2026-08-26 | [从 API 到 Hash Trie：深入理解 Go 的 sync.Map](2026/177-go-sync-map-hash-trie.md) | Understanding Go's sync.Map from API to Hash Trie |
| 178 | 2026-09-03 | [Go 内置 map 如何用 Swiss Table 工作](2026/178-go-swiss-table-map.md) | How Go's Built-in Map Works with Swiss Tables |
| 179 | 2026-09-03 | [一个指标的一生](2026/179-the-life-of-a-metric.md) | The Life of a Metric |
| 180 | 2026-09-07 | [PostgreSQL 19 交互式漫游](2026/180-postgres-19.md) | PostgreSQL 19 interactive tour |
| 181 | 2026-09-07 | [两只猫、两只狗、四家厂商，以及 AI 找不到的那个模型（Tech Talk 配套文章）](2026/181-two-cats-two-dogs-four-vendors-and-the-model-ai-couldnt-find.md) | Two cats, two dogs, four vendors, and the model the AI couldn't find (Tech Talk Companion) |
| 182 | 2026-09-08 | [VictoriaMetrics 2026 年 8 月生态更新](2026/182-victoriametrics-august-2026-ecosystem-updates.md) | VictoriaMetrics August 2026 Ecosystem Updates |
| 183 | 2026-09-11 | [一次事故里最贵的半小时](2026/183-the-most-expensive-half-hour-of-an-incident.md) | The most expensive half-hour of an incident. |
| 184 | 2026-09-29 | [VictoriaTraces 登陆 VictoriaMetrics Cloud：完整可观测性已经就位](2026/184-announcing-victoriatraces-in-cloud.md) | VictoriaTraces in VictoriaMetrics Cloud: Complete Observability is Here |
| 185 | 2026-09-29 | [Linux readahead 如何工作，以及改变它的两种方式](2026/185-linux-readahead-and-fadvise.md) | How Linux readahead works, and the two ways to change it |
| 186 | 2026-10-05 | [第二年的价格悬崖：你的可观测性栈三年下来到底要花多少](2026/186-year-2-price-cliff-observability-tco.md) | The Year-2 Price Cliff: What Your Observability Stack Really Costs Over 3 Years |
| 187 | 2026-10-06 | [那个不是 bug 的数据竞争（以及那个是的）](2026/187-http-race-condition.md) | The Data Race That Wasn't a Bug (and the One That Was) |
| 188 | 2026-10-12 | [VictoriaMetrics 2026 年 9 月生态更新](2026/188-victoriametrics-september-ecosystem-updates.md) | VictoriaMetrics September 2026 Ecosystem Updates |
| 189 | 2026-10-13 | [VictoriaLogs 现在有了长期支持（LTS）版本](2026/189-announcing-victorialogs-lts-release.md) | VictoriaLogs Has Now a Long Term Support (LTS) Release |
| 190 | 2026-10-16 | [Go、日志，以及 VictoriaLogs 高性能背后的工程学](2026/190-go-logs-and-the-engineering-behind-victorialogs-performance.md) | Go, Logs and the Engineering Behind VictoriaLogs Performance |
| 191 | 2026-10-16 | [什么是可观测性？它不只是 metrics、logs 和 traces](2026/191-what-is-observability.md) | What Is Observability? It’s More Than Metrics, Logs, and Traces |
| 192 | 2026-10-19 | [从 NVIDIA 和 CoreWeave 身上学到的可观测性经验](2026/192-observability-lessons-nvidia-coreweave.md) | Observability Lessons NVIDIA and CoreWeave |
| 193 | 2026-10-27 | [用 VictoriaLogs Drilldown 找出支付为什么失败](2026/193-finding-why-payments-fail-with-victorialogs-drilldown.md) | Finding Why Payments Fail with VictoriaLogs Drilldown |
| 194 | 2026-10-29 | [VictoriaLogs vs Loki、Elasticsearch、OpenSearch、SigNoz 和 ClickStack：结构化日志写入对比](2026/194-structured-log-ingestion-benchmark.md) | VictoriaLogs vs Loki, Elasticsearch, OpenSearch, SigNoz and ClickStack on structured log ingestion |
| 195 | 2026-11-03 | [VictoriaMetrics Cloud 2026 Q3 有什么新东西？VictoriaTraces、全新 Overview 与 Monitoring、Logs 和 Traces 的告警，以及即将到来的新 Beta](2026/195-q3-2026-whats-new-victoriametrics-cloud.md) | What's New in VictoriaMetrics Cloud Q3 2026? VictoriaTraces, a Revamped Overview and Monitoring, Alerting for Logs and Traces, and a new Beta coming soon |
| 196 | 2026-11-05 | [VictoriaMetrics 正在北美扩张](2026/196-victoriametrics-is-expanding-in-north-america.md) | VictoriaMetrics Is Expanding in North America |
| 197 | 2026-11-10 | [介绍 VictoriaStack：为每种信号选择合适的数据库](2026/197-introducing-victoriastack-the-right-database-for-every-signal.md) | Introducing VictoriaStack: The Right Database for Every Signal |
| 198 | 2026-11-10 | [VictoriaMetrics 2026 年 10 月生态更新](2026/198-victoriametrics-october-ecosystem-updates.md) | VictoriaMetrics October 2026 Ecosystem Updates |
| 199 | 2026-11-17 | [VictoriaMetrics 异常检测有什么新东西（2026 Q3）](2026/199-victoriametrics-anomaly-detection-updates-2026-q3.md) | What's new in VictoriaMetrics Anomaly Detection (Q3 2026) |
| 200 | 2026-11-17 | [动手插桩才好玩：一场 OpenTelemetry 实操工作坊](2026/200-lets-have-fun-instrumenting-a-hands-on-opentelemetry-workshop.md) | Let's Have Fun Instrumenting: A Hands-On OpenTelemetry Workshop |

<!-- ARTICLES:END -->

_最后更新：2026-11-24（自动生成，勿手改篇目表）_
