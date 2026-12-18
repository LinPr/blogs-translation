# VictoriaMetrics 2026 年 7 月生态更新

> 原文标题：VictoriaMetrics July 2026 Ecosystem Updates
> 原文链接：https://victoriametrics.com/blog/victoriametrics-july-2026-ecosystem-updates/
> 发布日期：2026-08-10

---


## 核心要点

- 七月为 VictoriaMetrics 带来了新的长期支持线，为企业版用户提供一致的发布流，以及未来 12 个月的 bug 与安全补丁
- 这意味着 对 v1.122.27 的支持已结束，它不再接收修复或 安全回移补丁
- 与此同时，v1.136.14 按惯常的 LTS 发布节奏继续获得支持
- 本版本包含 7 处 bug 修复与 14 项功能改进
- 新 LTS 版本：v1.148.0

## 导读

七月为 VictoriaMetrics 带来了新的长期支持线，为企业版用户提供一致的发布流，以及未来 12 个月的 bug 与安全补丁。（全文分 5 个小节展开。）

---

我们还[发布了 vmestimator](https://victoriametrics.com/blog/vmestimator-announcement/)，这是一个新的开源组件，用于实时估算 metric
cardinality。它持续跟踪各 label 组合上的 cardinality，让你能在增长与 churn 导致查询变慢、存储用量上升
或意外成本飙升之前，就尽早发现它们。

## VictoriaMetrics v1.148.0 发布：新的 LTS 版本

VictoriaMetrics v1.148.0 是我们最新的 LTS 版本。这意味着 **对
[v1.122.27](https://docs.victoriametrics.com/victoriametrics/changelog/#v112227) 的支持已结束**，它不再接收修复或
安全回移补丁。与此同时，[v1.136.14](https://docs.victoriametrics.com/victoriametrics/changelog/#v113614)
按惯常的 LTS 发布节奏继续获得支持。

- 新 LTS 版本：[v1.148.0](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11480)
  是新的长期支持线，为企业版用户提供稳定的发布流，并在未来 12 个月内提供 bug 与安全修复。
- [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 的持久队列更健壮：非优雅关闭现在
  极不可能导致整个持久队列文件丢失，因此多数情况下只会丢失最后写入的那个 block，而不是全部排队的 metric。
- 修复了 [vmauth](https://docs.victoriametrics.com/victoriametrics/vmauth/) 中 Prometheus Remote Write 协议
  降级的问题：请求超时时 vmauth 现在返回 408 Request Timeout 而不是 400 Bad Request，从而避免 vmagent 永久
  降级 Prometheus Remote-Write 协议并丢弃后续慢请求。
- 更可靠的 S3 备份：[vmbackup](https://docs.victoriametrics.com/victoriametrics/vmbackup/) 与
  [vmbackupmanager](https://docs.victoriametrics.com/victoriametrics/vmbackupmanager/) 现在会自动重试
  HTTP 429 Too Many Requests 响应，使备份对临时的 S3 限流更有韧性。
- vmagent 的客户端侧最小负载均衡：基于 DNS 的服务发现现在可以把流量路由到负载最低的后端，这简化了 Kubernetes
  部署，并在很多情况下让 vmagent 与 vminsert 之间不再需要 vmauth。
- Fill 函数修饰符：MetricsQL 现在在二元运算中支持
  [fill 修饰符](https://prometheus.io/docs/prometheus/latest/querying/operators/#filling-in-missing-matches)，
  提升了 Prometheus 兼容性，也让 series 之间的缺口更容易处理。
- 通过 Unix domain socket 抓取 metrics：vmagent 与 vmsingle 现在通过 **unix\_socket** target label 支持
  [通过 Unix domain socket 抓取](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/11156)。
- 更好的 relabeling 调试 UI：vmagent 中的 relabeling 调试 UI 现在会自动从 `-promscrape.config`、
  `-remoteWrite.relabelConfig` 与 `-remoteWrite.urlRelabelConfig` 加载规则，并为调试 relabeling 流程增加了
  [易用性改进](https://github.com/VictoriaMetrics/VictoriaMetrics/pull/10607#issuecomment-4956698085)。
- *VMUI 中新 relabel UI 的截图*
- 本版本还包括：vmagent 与 vmsingle 现在可以通过 **max\_scrape\_size** label 按 target 覆盖 max\_scrape\_size，
  http\_sd 的后台发现性能得到改进，新增 `-maxBackfillAge` 参数用来限制带旧时间戳样本的摄入（在存储层之间搬数据时
  很有用）。完整清单见 changelog。

[阅读 changelog](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11480)。

## VictoriaMetrics 1.147.0 发布：更容易迁移到 cluster

**重要**：vmagent 存在一个 bug，在使用 `-remoteWrite.urlRelabelConfig` 或 `-remoteWrite.streamAggr.config`
参数时会导致 CPU 与内存用量增加。该 bug 由
[#11250](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/11250) 引入。我们建议升级到 v1.148.0
或回退到 v1.146.0。

- 从单节点迁移到 cluster 更容易：vmsingle 现在支持 vmselect 的 clusternative RPC 协议，并可以充当 vmstorage 节点，
  因此你可以用更平滑的路径[从单节点迁移到 cluster](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#from-single-node-to-cluster)
  （该迁移不再需要 vmctl）。这也使得由 vmagent、vmsingle 与 vmselect 组成的轻量 cluster 部署成为可能，
  并具备有限的[多租户](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#multi-tenancy)支持。
- vmagent MDX 路由：vmagent 现在支持
  [Monitoring Data eXchange（MDX）](https://docs.victoriametrics.com/victoriametrics/vmagent/#monitoring-data-exchange)，
  让你可以把 VictoriaMetrics 自身的遥测单独路由到某个 `-remoteWrite.url`，从而简化自托管模式与我们的托管
  MoM/MaaS 服务中的 monitoring-of-monitoring 部署。
- vmauth 中更灵活的 JWT 认证：新增的 `default_vm_access_claim` 选项让 `vm_access` JWT claim 变为可选，
  因此现有 token 可以继续工作，同时访问控制仍然使用
  [claim 匹配](https://docs.victoriametrics.com/victoriametrics/vmauth/#jwt-claim-matching)与已配置的后端。
- 改进 stream aggregation 的正确性：stream aggregation 现在返回更准确的 `rate_avg` 与 `rate_sum` 结果。
- 本版本还包括：对[远程存储之间的分片](https://docs.victoriametrics.com/victoriametrics/vmagent/#sharding-among-remote-storages)
  约有 10% 的 CPU 用量下降、metric metadata 字段 64KiB 大小限制、用于 metaindex 内存跟踪的新
  `vm_data_size_bytes` metric、用于在二元运算子表达式之间复用 rollup cache 的
  `optimize_repeated_binary_op_subexprs` 查询参数、对失败的 vmauth 登录施加 2 到 3 秒的人为延迟以减缓暴力破解，
  以及针对无效认证 token 与接近结果上限的规则的新告警规则。

本版本包含 7 处 bug 修复与 14 项功能改进。更多细节见
[changelog](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11470)。

下图示意 v1.147.0 里「单节点 → cluster」迁移路径的变化：

```
  迁移前（旧路径）                        迁移后（v1.147.0）
┌──────────────────┐                  ┌──────────────────┐
│ vmsingle         │                  │ vmsingle         │
│ （独立存储）      │                  │  · 支持           │
└────────┬─────────┘                  │    clusternative │
         │ vmctl export/import        │    RPC 协议       │
         ▼                            │  · 可充当         │
┌──────────────────┐                  │    vmstorage 节点 │
│ vmstorage ×N     │                  └────────┬─────────┘
│ vminsert         │                           │ 直接加入
│ vmselect         │                           ▼
└──────────────────┘                  ┌──────────────────┐
  需要停机 + 拷贝全量数据              │ vmstorage ×N     │
                                      │ vminsert         │
                                      │ vmselect         │
                                      └──────────────────┘
                                       平滑迁移，无需 vmctl
```

> 💡 **译注**：LTS（Long-Term Support）线的意义在于**版本承诺**：Enterprise 用户可以在 12 个月内只接收 bug 与
> 安全修复，而不被新特性带来的行为变更打扰。注意它通常是「滚动带 patch」而不是「冻结代码」——文中提到
> v1.122.27 支持结束、v1.136.14 继续支持、v1.148.0 新开一条线，说明同一时刻有多条 LTS 线并存，每条都有 12 个月
> 的生命周期。

## 博客与教程

- [VictoriaMetrics 2026 年中回顾](https://victoriametrics.com/blog/victoriametrics-2026-mid-year-roundup/)：快速回顾 2026 上半年我们交付的
  最重要变更。
- [LLM 应用与 Agent 的可观测性：OpenLIT SDK + VictoriaMetrics observability stack](https://victoriametrics.com/blog/victoriametrics-openlit-agents-observability/)：
  一份实用指南，讲如何用 OpenLIT 给 LLM 应用与 agent 插桩，然后把 metrics、logs 与 traces 送入
  VictoriaMetrics 栈实现自托管可观测性。
- [用 OpenLIT Collector 与 VictoriaMetrics observability stack 做 GPU 可观测性](https://victoriametrics.com/blog/victoriametrics-openlit-gpu-observability/)：
  一步步讲解如何用 OpenLIT 与 VictoriaMetrics 监控 GPU，从而把应用行为与底层硬件上正在发生的事关联起来。

## 社区动态

VictoriaMetrics 团队以铜牌赞助商身份参加了
[WeAreDevelopers World Congress](https://www.wearedevelopers.com/world-congress)。Aliaksandr Valialkin
（创始人兼 CTO）关于
[大规模 Kubernetes 集群中高效日志管理策略](https://www.wearedevelopers.com/world-congress/agenda/sessions/strategies-for-efficient-log-management-in-large-scale-kubernetes-clusters-1121797)
的演讲座无虚席。团队在活动期间做了精彩分享，展台前也人流不断。期待 9 月 23 至 25 日的下一场 WeAreDevelopers
San Jose！

DevEx Talks 第 6 集聚焦[科技行业中的神经多样性](https://www.youtube.com/watch?v=x6YHeuv4fHc)，Diana Todea 与
Carl Alexander、Zach Stepek 聊了他们作为神经多样性专业人士的经历。这场对话强调了哪些因素帮助他们取得成功、
哪些没有，以及为什么社区对长期成长与支持至关重要。

VictoriaMetrics 最近一次 Virtual Meetup 于 7 月 16 日举行，
[现已可在 YouTube 上观看](https://www.youtube.com/watch?v=E9DauzMUSO8&list=PLXT8DSiuv5yl47-tv4Tl1Uty6nLNX6ar1)。
在这一集里，工程团队分享了产品更新、路线图要点、新特性、cloud 更新与社区新闻。

## 小结

本月的更新聚焦于 VictoriaMetrics 栈的稳定性、可见性与更易运维。从新的 LTS 版本到 vmestimator 以及其他改进，
目标都是让日常监控更简单、更可预测。

请继续关注 VictoriaMetrics 团队更多的生态更新。感谢阅读！

- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [vmestimator](https://victoriametrics.com/blog/tags/vmestimator/)
- [observability](https://victoriametrics.com/blog/tags/observability/)
- [new features](https://victoriametrics.com/blog/tags/new-features/)
- [vmauth](https://victoriametrics.com/blog/tags/vmauth/)
- [vmagent](https://victoriametrics.com/blog/tags/vmagent/)
- [release notes](https://victoriametrics.com/blog/tags/release-notes/)
- [vmsingle](https://victoriametrics.com/blog/tags/vmsingle/)
- [vmbackup](https://victoriametrics.com/blog/tags/vmbackup/)

---

## 总结

**关键结论**

- 七月为 VictoriaMetrics 带来了新的长期支持线，为企业版用户提供一致的发布流，以及未来 12 个月的 bug 与安全补丁
- 这意味着 对 v1.122.27 的支持已结束，它不再接收修复或 安全回移补丁
- 与此同时，v1.136.14 按惯常的 LTS 发布节奏继续获得支持

**行文脉络**

- VictoriaMetrics v1.148.0 发布：新的 LTS 版本
- VictoriaMetrics 1.147.0 发布：更容易迁移到 cluster
- 博客与教程
- 社区动态
- 小结

*（本段由正文结构与核心要点自动整理。）*
