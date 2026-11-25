# 如何把 Alloy 扩展为中央遥测网关：容量规划、负载测试与生产经验

> 原文标题：How to scale Alloy as a central telemetry gateway: capacity planning, load testing, and production lessons
> 原文链接：https://grafana.com/blog/how-to-scale-alloy-as-a-central-telemetry-gateway-capacity-planning-load-testing-and-production-lessons/
> 发布日期：2026-08-21

---


## 核心要点

- Metrics：约 187 GB / 7 个 CPU 核
- Logs：约 2.1 GB / 17.5 核
- Traces：约 4 GiB / 约 3 核
- 集中缓冲： 确保 Grafana Cloud 的短暂变慢不会立即导致源头数据丢失
- 这能带来一些按团队部署 sidecar 很难提供的东西

## 导读

把 Alloy 作为单实例 sidecar 运行很简单。把它作为一个集中式网关、吸收整个企业平台的全部遥测流——数千万活跃 series、每天数 TB 日志、每秒数万条 trace span——那完全是另一个挑战。要做好这件事，你需要刻意的容量规划、诚实的负载测试，以及一套不依赖"你正在测试的那个东西"的监控设置。（全文分 2 个小节展开。）

---

作为 Grafana Labs Professional Services 团队的一员，我们在与客户合作中亲眼见过这一点。这篇博客会带你走过我们帮助客户获得成功时遵循的最佳实践，并且我们会使用最近一次合作中真实的、已匿名的数据。

我们会讲清楚我们如何在 Kubernetes 上为一个生产环境的 [Alloy](https://grafana.com/docs/alloy/latest/?pg=how-to-scale-alloy-as-a-central-telemetry-gateway-capacity-planning-load-testing-and-production-lessons&plcmt=in-text) 中央 collector 部署做容量规划与负载测试、真实压力下数字是什么样、以及今天这个集群在处理一个大型企业平台的全部生产遥测负载时表现如何。读完你应该能更好地把握如何为在 Grafana Cloud 中采集遥测构建自己的中央网关。

## 为什么需要中央网关？

在深入数字之前，值得先解释这个模式。在中央网关架构中，来自各应用团队的全部遥测——metrics、logs、traces——通过 OTLP 或原生 Prometheus/Loki 写入协议流到一个共享的 Alloy 集群。Alloy 缓冲、处理、批处理并转发所有内容到 Grafana Cloud。

这能带来一些按团队部署 sidecar 很难提供的东西：

- **单一控制面：** 认证、限流与路由集中在一处，应用团队不必自己管理 Grafana Cloud 凭据
- **集中缓冲：** 确保 Grafana Cloud 的短暂变慢不会立即导致源头数据丢失
- **成本可见性：** 配置网关只接受那些包含成本归因所必需标签或属性的遥测数据
- **协议归一化：** 可发送 OTLP、Prometheus Remote Write 或 Loki 原生写入；网关会正确地把它们分发出去

代价是它变成了一块关键基础设施。当它吃力时，所有人都能感受到。这就是为什么你必须像对待任何其它生产服务一样对待它：先做容量规划，然后在上线前做负载测试。

## 知道你的数字：容量规划

第一步是理解预期的流量规模。在我们最近合作的那家客户的生产环境中，预期摄入量是这样的：

| **信号** | **预期量级** |
| --- | --- |
| Metrics | 约 17M 活跃 series（通过 OTLP 与 RW） |
| Logs | 1 TB/天，峰值 17.5 MB/s（通过 OTLP 与 LW） |
| Traces | 约 1 TB/天，峰值约 23 MB/s（通过 OTLP） |

"预期"这一列反映的是接下来几周内还将有几批应用团队陆续接入。我们需要按这个余量来做容量规划，而不仅是当前基线。多数大型企业都倾向于遵循类似的逐步加团队模式，但重要的是要提前准备好那个完整基线，因为 Kubernetes 的自动扩缩不够快，无法应对一次性涌向你的 Alloy collector 的巨大非计划数据量。

### 资源经验法则

Grafana 在 [Alloy 文档](https://grafana.com/docs/alloy/latest/set-up/estimate-resource-usage/?pg=how-to-scale-alloy-as-a-central-telemetry-gateway-capacity-planning-load-testing-and-production-lessons&plcmt=in-text)中发布了容量规划指引。我们建议在为你自己的 Alloy 部署做容量规划时把它作为基线。在我们的案例中，考虑到预期的遥测数据量，我们规划了以下资源预算：

- **Metrics**：约 187 GB / 7 个 CPU 核
- **Logs**：约 2.1 GB / 17.5 核
- **Traces**：约 4 GiB / 约 3 核

**合计：** 约 195 GB 内存 / 约 28 个 CPU 核

相比于运行少量大 pod，我们建议把负载分散到多个较小的 pod 上。找到正确的切分方式取决于你的基础设施，但更小的 pod 也让水平扩缩更容易、更灵敏。

以下是我们为这家客户配置每个 pod 的方式：

下图示意中央网关的整体架构与资源分配：

```
   各应用团队                   中央 Alloy 集群              Grafana Cloud
   ┌──────────┐  OTLP          ┌──────────────────┐
   │ app A    │───────────────▶│                  │
   ├──────────┤  Prom RW       │  Alloy fleet     │  OTLP / RW / LW
   │ app B    │───────────────▶│  ┌────────────┐  │──────────────▶
   ├──────────┤  Loki native   │  │ buffer     │  │
   │ app C    │───────────────▶│  │ process    │  │
   └──────────┘                │  │ batch      │  │
                               │  │ forward    │  │
                               │  └────────────┘  │
                               └──────────────────┘
                                 单控制面：认证 / 限流 / 路由
                                 集中缓冲：抗后端短暂抖动
                                 成本可见性：强制成本归因标签
                                 协议归一化：OTLP + RW + LW

   预期摄入量（含后续接入余量）
   ┌──────────┬───────────────────────────┬───────────────┐
   │ 信号     │ 量级                      │ 资源预算      │
   ├──────────┼───────────────────────────┼───────────────┤
   │ Metrics  │ ~17M active series        │ ~187 GB / 7C  │
   │ Logs     │ 1 TB/day，峰值 17.5 MB/s  │ ~2.1 GB/17.5C │
   │ Traces   │ ~1 TB/day，峰值 ~23 MB/s  │ ~4 GiB / ~3C  │
   ├──────────┼───────────────────────────┼───────────────┤
   │ 合计     │                           │ ~195GB/ ~28C  │
   └──────────┴───────────────────────────┴───────────────┘
   建议：多个小 pod 而非少量大 pod（扩缩更灵敏）
```

> 💡 **译注**：这篇是 Grafana Professional Services 的一线经验文，含金量在"踩过的坑"上。几个要点值得先记住：① **"诚实的负载测试"和"不依赖被测对象的监控"是全文的两条主线**——用 Alloy 自带的 metrics 去监控 Alloy 自身在压力下的表现，往往是循环论证：它可能已经被压垮了，所以你看到的"一切正常"其实只是它没能力报告异常。② **Kubernetes 自动扩缩不是万能兜底**。文中明确这一点：HPA 的响应周期（采集 metrics → 决策 → 拉 pod → pod ready）通常是分钟级，而流量突增可能是秒级的。所以"按含未来接入量的完整基线做容量规划"不是保守，而是唯一可行策略——否则你会先丢数据再扩容。③ 注意 metrics 的资源预算和其它两类差了一个数量级：**187 GB 内存换 7 核，而 logs 是 2.1 GB 换 17.5 核**。这反映了工作负载性质的根本差异：metrics 的活跃 series 需要大量常驻内存维护 series 状态与哈希表（内存密集），而 logs/traces 的处理主要是解析、转换、压缩（CPU 密集）。做容量估算时搞混这两类会差得很离谱。④ "**多个小 pod 而非少量大 pod**"这条建议看起来反直觉（很多人喜欢大 pod 减少调度开销），但对 Alloy 这类无状态转发组件是对的：小 pod 让 HPA 的扩容粒度更细、灰度更安全、单点故障影响面更小。⑤ 中央网关的四条收益里，**"成本可见性"** 这一条最容易被忽略——在网关层强制要求成本归因标签，比事后在各团队 dashboard 里追溯要有效得多，因为不合格的数据根本进不来。

---

## 总结

**关键结论**

- Metrics：约 187 GB / 7 个 CPU 核
- Logs：约 2.1 GB / 17.5 核
- Traces：约 4 GiB / 约 3 核

**行文脉络**

- 为什么需要中央网关？
- 知道你的数字：容量规划

*（本段由正文结构与核心要点自动整理。）*
