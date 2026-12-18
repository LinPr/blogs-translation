# 到底需要多少指标？估算你在 Grafana Cloud 中系统规模的指南

> 原文标题：How many metrics? A guide to estimating the size of your system in Grafana Cloud
> 原文链接：https://grafana.com/blog/how-many-metrics-a-guide-to-estimating-the-size-of-your-system-in-grafana-cloud/
> 发布日期：2023-06-21

---


## 核心要点

- 」嗯，近期扩容后的 Grafana Cloud Free 档最多包含 10,000 个活跃序列（active series）
- 那么，如果你的服务器数量超过了 Grafana Cloud Free 所含 10,000 条时间序列能观测的规模呢？
- 下图并排对比两种技术栈在同样 10,000 条活跃序列下的容量差异
- 两种手段都会让账单下降，但只有「减少序列数」能真正解决基数爆炸问题——而基数爆炸通常才是成本失控的根因
- 与默认的 collectd 配置相比，Prometheus 每台服务器需要更多序列，因为它使用了更细粒度的指标（按 CPU、所有 CPU 状态等）

## 导读

[Grafana Cloud](https://grafana.com/cloud?pg=blog&plcmt=body-txt) 是我们可组合的可观测性平台，按[用量](https://grafana.com/docs/grafana-cloud/billing-and-usage/active-series-and-dpm/?pg=blog&plcmt=body-txt)计费。我们经常被问到的一个问题是：「监控 N 台服务器要花多少钱？」嗯，[近期扩容后](https://grafana.com/blog/2023/06/13/grafanacon-2023-a-guide-to-all-the-big-announcements-from-grafana-labs/?pg=blog&plcmt=body-txt#more-features-added-to-grafana-clouds-free-tier)的 Grafana Cloud Free 档最多包含 10,000 个活跃序列（active series）。（全文分 2 个小节展开。）

---

为了帮你理解这换算成时间序列需求大概是多少，下面给出一份粗略的估算指南。

> 💡 **译注**：Grafana Cloud 的指标计费有两个**互相独立**的维度，混淆它们是估算成本时最常见的错误：
> - **Active series（活跃序列）**：一段时间内「有新数据点写入」的时间序列条数。它衡量的是**基数（cardinality）**，也就是 `指标名 + 全部标签组合` 的唯一取值数量。一条序列只要还有新点进来就算活跃；停止上报后过一段时间就不再计入。
> - **DPM（Data Points per Minute，每分钟数据点数）**：`活跃序列数 × 每分钟采样次数`。它衡量的是**写入速率**。
>
> 换句话说：序列数取决于「你有多少种不同的标签组合」，DPM 取决于「你多久采一次」。把采集间隔从 60 秒改成 15 秒，**序列数不变、DPM 变 4 倍**；而给指标多打一个高基数标签（比如 `user_id`），**DPM 不变、序列数暴涨**。这两种情况在账单上的表现完全不同，优化手段也不同。本文后面的换算全是围绕「序列数」这一个维度，所以文中的 DPM 数字只作为背景信息，不应被当作反推序列数的依据。

下图示意这两个维度的关系，以及它们各自对应的优化手段：

```
                       写入速率（DPM）
                            ▲
                            │
        调大采集间隔  ──────┼──────  降低 DPM
        （60s → 300s）      │        序列数不变
                            │
   ─────────────────────────┼─────────────────────────▶
                            │              序列数（active series）
                            │
        删除高基数标签  ────┼──────  降低序列数
        （user_id、       │        DPM 随之下降
          request_id）      │
                            │
```

两种手段都会让账单下降，但只有「减少序列数」能真正解决**基数爆炸**问题——而基数爆炸通常才是成本失控的根因。

## Graphite 与 Prometheus 的对比

在深入数字之前，先交代一下这场讨论核心技术的背景。[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 是一个水平可扩展、高可用、多租户的 TSDB，是 Grafana Cloud 中指标摄取的后端。它兼容多种数据源，其中包括本节要重点讨论的两个：Graphite 与 Prometheus。

用 Grafana Cloud Free 档能监控多少台服务器，取决于你选择这两种技术中的哪一种。

以 Hosted-Graphite 为例，每 10,000 个活跃序列足以观测约 33 台服务器——假设每台服务器有 300 条序列、每分钟 1 个数据点（DPM），且只看 Linux 层面的性能指标（CPU、内存、磁盘与网络）。这些假设基于 [Collectd](https://collectd.org) 的用量，它是 Linux 系统监控与 Graphite 事实上的标准 agent。

每 10,000 个活跃序列的 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 数据，则可支撑约 13 台服务器；[node_exporter](https://github.com/prometheus/node_exporter) 可配置为每台服务器导出约 700 条活跃序列，按 60 秒的抓取间隔计算，相当于 2,800 DPM。

与默认的 collectd 配置相比，Prometheus 每台服务器需要更多序列，因为它使用了更细粒度的指标（按 CPU、所有 CPU 状态等）。不过，这可以由用户自行调整。

那么，如果你的服务器数量超过了 Grafana Cloud Free 所含 10,000 条时间序列能观测的规模呢？你随时可以升级到我们的 [Cloud Pro 或 Cloud Advanced 方案](https://grafana.com/pricing/?pg=blog&plcmt=body-txt)，它们面向成长中的团队与大型企业。

下图并排对比两种技术栈在同样 10,000 条活跃序列下的容量差异：

```
         Hosted-Graphite                    Prometheus
       （collectd，默认配置）            （node_exporter，默认配置）
   ┌──────────────────────────┐    ┌──────────────────────────┐
   │ 10,000 active series     │    │ 10,000 active series     │
   │        ÷ 300 / 台        │    │        ÷ 700 / 台        │
   │           ↓              │    │           ↓              │
   │     约 33 台服务器       │    │     约 13 台服务器       │
   └──────────────────────────┘    └──────────────────────────┘
              ▲                                 ▲
              │                                 │
     粒度较粗：整机 CPU/内存            粒度较细：按核、按状态
     磁盘/网络汇总                      等细分维度
              │                                 │
              └──────── 序列数差异主要来自这里 ─┘
```

差异的关键不在采集器本身的能力，而在**默认导出的指标粒度**：把 node_exporter 的 per-CPU、per-state 指标裁剪掉，每台服务器的序列数就会大幅下降，可监控的服务器数量随之上升。

## 今天就开始使用 Grafana Cloud

[Roblox](https://grafana.com/blog/2023/04/25/multiple-players-one-stack-inside-robloxs-centralized-observability-stack/?pg=blog&plcmt=body-txt)、[Exabeam](https://grafana.com/success/exabeam/?pg=blog&plcmt=body-txt) 与 [Wells Fargo](https://grafana.com/go/observabilitycon/2022/wells-fargo-observability-transformation-powered-by-grafana-enterprise-and-grafana-cloud/?pg=blog&plcmt=body-txt) 等公司已经在利用 Grafana Cloud 上全托管 Grafana LGTM Stack 的各项能力（Grafana Loki 用于日志、Grafana 用于可视化、Grafana Tempo 用于追踪、Grafana Mimir 用于指标）。Grafana Cloud 用户既能获得可观测性的收益，又不必承担自行构建、安装、维护与扩展整套栈的开销。而且由于它是可组合的，他们可以用它托管全部指标、日志与 trace，也可以与其他工具混搭。此外，Grafana Cloud 客户还能把方案扩展到用 Grafana Cloud k6 做性能与负载测试、用 [Grafana Incident & Response Management](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt) 做事件响应与管理，以及基础设施监控，例如 [Kubernetes 监控](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)。

想了解更多，请看我们即将举办的一些 Grafana Cloud 相关网络研讨会，包括[仪表盘设计](https://grafana.com/go/webinar/getting-started-with-grafana-dashboard-design-amer/?pg=blog&plcmt=body-txt)、识别[高基数指标](https://grafana.com/go/webinar/prometheus-cost-optimization-with-grafana-cloud-adaptive-metrics/?pg=blog&plcmt=body-txt)以潜在降低成本，以及[了解 Mimir 基础知识](https://grafana.com/go/webinar/intro-to-grafana-mimir/?pg=blog&plcmt=body-txt)。

*Grafana Cloud 是上手指标、日志、trace 与仪表盘的最简单方式。我们有慷慨的永久免费额度，以及适合各种使用场景的方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 」嗯，近期扩容后的 Grafana Cloud Free 档最多包含 10,000 个活跃序列（active series）
- 那么，如果你的服务器数量超过了 Grafana Cloud Free 所含 10,000 条时间序列能观测的规模呢？
- 下图并排对比两种技术栈在同样 10,000 条活跃序列下的容量差异

**行文脉络**

- Graphite 与 Prometheus 的对比
- 今天就开始使用 Grafana Cloud

*（本段由正文结构与核心要点自动整理。）*
