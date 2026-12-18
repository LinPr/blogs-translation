# 介绍内置 Prometheus pipeline 的 OpenTelemetry Collector 发行版：Grafana Alloy

> 原文标题：Introducing an OpenTelemetry Collector distribution with built-in Prometheus pipelines: Grafana Alloy
> 原文链接：https://grafana.com/blog/grafana-alloy-opentelemetry-collector-with-prometheus-pipelines/
> 发布日期：2024-04-10

---


## 核心要点

- 4. 开箱即用的集成： Grafana Cloud 维护着一个超过 100 个集成的目录，借助预先构建的配置、仪表盘与告警实现即刻可监控
- 根据 Grafana Labs 的 2024 可观测性调查，绝大多数受访者表示他们正在投入 Prometheus（89%）或 OpenTelemetry（85%）
- 近 40% 的受访者在生产里两者都用，超过 50% 在过去一年里增加了对这两个项目的使用
- Prometheus 仍是核心基础设施监控用例中最成熟的生态，过去十年里开源社区在野外构建了超过 10,000 个 exporter 与集成
- 对 GitOps 友好： Alloy 引入了一个可从任何地方拉取配置的框架，例如 GitHub、Amazon S3 与 HTTP 端点

## 导读

4. 开箱即用的集成： Grafana Cloud 维护着一个超过 100 个集成的目录，借助预先构建的配置、仪表盘与告警实现即刻可监控；根据 Grafana Labs 的 2024 可观测性调查，绝大多数受访者表示他们正在投入 Prometheus（89%）或 OpenTelemetry（85%）；近 40% 的受访者在生产里两者都用，超过 50% 在过去一年里增加了对这两个项目的使用。全文分 5 个小节展开。

---

> *注意：Grafana Agent Flow 的现有用户会很快在 Alloy 里找到家的感觉，因为 Alloy 使用的组件、代码与概念，正是最早在 Grafana Agent Flow 中引入的那一套。更多内容见我们的* *[Agent 到 Alloy 博客文章](https://grafana.com/blog/2024/04/09/grafana-agent-to-grafana-alloy-opentelemetry-collector-faq/?pg=grafana-alloy-opentelemetry-collector-with-prometheus-pipelines&plcmt=in-text)**。*

在 GrafanaCON 2024 的开场主题演讲里，我们宣布了最新的 OSS 项目：[Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt)，它是我们的开源 OpenTelemetry Collector 发行版。Alloy 是一个 100% 兼容 OTLP 的遥测采集器，为 OpenTelemetry 与 Prometheus 两种遥测格式提供原生 pipeline，支持 metric、log、trace 与 profile。

有些人可能在想：等等，*又*一个 collector？

听我们说完：在日益壮大的 collector 生态里，Alloy 的独特之处在于，它是一个开源工具，把规模化运行「基础设施 + 应用」混合监控工作负载所需的全部可观测性信号合到了一起。

Alloy 把 Grafana Agent 十年积累的业界领先可观测性代码库，与我们从这些年最难的一些用例中学到的经验结合到了一起。结果是：Alloy 既是一个「有立场」的 OpenTelemetry Collector 发行版，也是做 Prometheus 兼容指标最高效、最具性价比的方式。此外，它还开箱即带企业级能力 —— 例如面向规模化生产的原生 clustering，以及内置的 Vault 支持以增强安全性。

总的来说，Alloy 是我们在 Grafana Labs「大帐篷（big tent）」理念的延伸 —— 在这个理念下，来自不同软件厂商、不同行业、为不同用例打造的各种数据源，能汇聚到一个可组合的可观测性平台里。我们相信，组织应当拥有自己的可观测性策略、自己选择工具，并有自由把所有数据汇到同一个视图里。Grafana Alloy 正是帮你做到这一点的遥测采集器 —— 它兼容一整套不同信号，能满足各种各样的需求。

让我们更深入地看 Grafana Alloy 提供的功能，以及你可以期待从这个最新 OSS 项目得到的持续创新。

> ## 从 Agent 到 Alloy
>
> Grafana Agent —— 我们现有的 OSS 遥测 agent —— 以及 Grafana Agent Operator 现已弃用，并从今天（2024 年 4 月 9 日）起进入长期支持（Long-Term Support，LTS）阶段。这意味着 Grafana Agent 与 Grafana Agent Operator 都不再接收任何新功能更新，但仍会接收关键 bug 修复与安全修复。商业支持将在 LTS 阶段结束后终止，我们预计该阶段持续约 18 个月，直到 **2025 年 10 月 31 日**。Grafana Agent 与 Grafana Agent Operator 的生命周期终止（End-of-Life，EOL）阶段将在 LTS 结束后开始。Grafana Agent 与 Grafana Agent Operator 预计在 **2025 年 11 月 1 日**到达 EOL。
>
> 我们建议你开始规划向新的 Grafana Alloy collector 的过渡。想了解更多，请阅读我们的 [Agent 到 Alloy FAQ 博客文章](https://grafana.com/blog/2024/04/09/grafana-agent-to-grafana-alloy-opentelemetry-collector-faq/?pg=grafana-alloy-opentelemetry-collector-with-prometheus-pipelines&plcmt=in-text)。

## 用 Alloy 处理 OpenTelemetry 与 Prometheus 遥测

根据 Grafana Labs 的 [2024 可观测性调查](https://grafana.com/observability-survey/?pg=blog&plcmt=body-txt)，绝大多数受访者表示他们正在投入 Prometheus（89%）或 OpenTelemetry（85%）。近 40% 的受访者在生产里两者都用，超过 50% 在过去一年里增加了对这两个项目的使用。

这也说得通。Prometheus 仍是核心基础设施监控用例中最成熟的生态，过去十年里开源社区在野外构建了超过 10,000 个 exporter 与集成。然后是 OpenTelemetry —— 过去一年里它无处不在，尤其在去年 11 月 KubeCon 上[项目宣布 GA](https://www.youtube.com/watch?v=OEGgmTNfYsU&t=295s) 之后，以及最近[把 profiling 加入 OpenTelemetry 信号](https://www.cncf.io/blog/2024/03/19/opentelemetry-announces-support-for-profiling/)之后。

我们相信，在运维上最合理的可观测性系统，看起像是这两大领先开源技术的混合。Alloy 同时兼容 OpenTelemetry Collector 与 Prometheus Agent —— 这意味着它既可作为这两者的替代，也可以组合成一个包含多个 collector 与 agent 的混合系统。Alloy 还能原生接受现有的原版 OpenTelemetry Collector 与 Prometheus Agent 配置文件，或为进阶用例把它们自动转换成 Alloy 配置语法。

%3Aquality(90)%2F&w=3840&q=75)

Alloy 也能与 Grafana Cloud 或任何其他厂商的兼容后端配合使用。你可以用你的可观测性方案来配置 Alloy，适配自建、纯云或两者混合。它也足够灵活，能照顾到规模大小不同、处于可观测性旅程不同阶段的各种用户。

## Alloy：不止是可观测性信号

不过，Alloy 不只是关于遥测数据。我们做 Alloy 是为了做更多事：

- **生产就绪的 pipeline：** Alloy module 能把一个臃肿的大配置文件浓缩成只有几行的单个 module，让 SRE 可以立刻上手。
- **对 GitOps 友好：** Alloy 引入了一个可从任何地方拉取配置的框架，例如 GitHub、Amazon S3 与 HTTP 端点。
- **[为规模而构建：](https://grafana.com/docs/alloy/latest/concepts/clustering/?pg=blog&plcmt=body-txt)** 借助内置的原生 clustering，成群的 collector 可以协同工作，对基于拉取（pull-based）的工作负载实现更好的负载分布与高可用。你能以极少的资源与运维开销构建水平可扩展的部署。
- **[安全](https://grafana.com/docs/alloy/latest/reference/components/remote.vault/?pg=blog&plcmt=body-txt)****：** 用户可以连接 HashiCorp Vault server 来获取 secret，从而避免在本地管理认证凭证与 token。
- **调试工具：** Alloy 让用户在配置阶段就能轻松排查问题 —— 它有一个内嵌 UI，可从 Alloy 的 HTTP server 访问。

## Alloy + Grafana Cloud

Alloy 可用于任何自管理场景，但它也是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 天然的伙伴。

把 Alloy 与 Grafana Cloud 搭配，用户就能用上一套「有立场」的可观测性方案 —— 它构建在最好的开源可观测性项目之上。Alloy 让把你所有遥测数据接到 Grafana Cloud 来驱动这些方案变得更简单：

1. **Grafana Cloud Collector UI：** Alloy 的全新主页，用来轻松管理你接入的 collector，并快速查看它们的健康度与性能。
2. **Application Observability：** 我们用于观测和监控组织应用性能的方案。由 Grafana Cloud、OpenTelemetry 语义约定与 Prometheus 数据模型驱动，[Application Observability](https://grafana.com/products/cloud/application-observability/?pg=blog&plcmt=body-txt) 让你发现异常、定位根因、更快修复问题，从而降低 MTTR。我们还通过直接内嵌 [Grafana Beyla](https://grafana.com/oss/beyla-ebpf/?pg=blog&plcmt=body-txt) 让应用插桩更简单 —— Beyla 是我们基于 eBPF 的开源自动插桩工具，兼容 OpenTelemetry 与 Prometheus。
3. **Kubernetes Monitoring：** 我们[首屈一指的基础设施监控方案](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)，让你更容易从集群层级一路分析到单个 pod。你可以用一个简单的 Helm chart 起步，它包含可直接执行的 Alloy 指引。
4. **开箱即用的集成：** Grafana Cloud 维护着一个[超过 100 个集成](https://grafana.com/solutions/?pg=blog&plcmt=body-txt)的目录，借助预先构建的配置、仪表盘与告警实现即刻可监控。Alloy 用户既可以混搭 OpenTelemetry 与 Prometheus 两种信号做自定义遥测插桩，也可以结合 Linux、AWS、Docker 等流行服务的集成。预计这些 Grafana Cloud 方案对 Alloy 的完整兼容会在接下来几周内铺开。

## Grafana Alloy 的下一步

我们还没做完！在 v1.0 发布之后，我们已经在规划下一波令人兴奋的功能。

### 改进与 Helm、Ansible 的集成

Grafana Alloy 引入了一套新的配置语法，让编排 pipeline 更容易。我们正在积极探索对基于 YAML 的语法的可选支持，好让 Alloy 更好地与 Helm、Ansible 等现有工具链集成。接下来几周内会有相关消息！

### 集群管理（fleet management）

对 Grafana Cloud 用户来说，可以期待一个 fleet management 方案，简化所有 collector 的安装与配置管理。这个托管方案可以通过 API 调用，也可以直接在 GUI 里操作。届时用户能集中地创建、更新和管理自己的 collector 配置，而不必逐个实例手动编辑文件。

### 健康元监控

Grafana Cloud 的现有用户可能已经熟悉 [Grafana Agent 健康集成](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-grafana-agent/?pg=blog&plcmt=body-txt) —— 它让监控众多已接入 agent 的健康度与性能变得容易。我们正把同样的开箱即用体验带给 Grafana Cloud 里的 Alloy，并把体验提升到仪表盘之上。可以期待一个经过精心编排的体验，帮你更好地理解 collector 的健康与状态。

下图把 Alloy 在整体架构里的位置与它的两类输入画出来：

```
  ┌─────────────── 两种遥测格式（Alloy 都能原生处理）───────────────┐
  │                                                              │
  │   OpenTelemetry                 Prometheus                    │
  │   OTLP push                     pull（scrape）                │
  │   metric/log/trace/profile      metric + 万级 exporter        │
  │        │                              │                      │
  └────────┼──────────────────────────────┼──────────────────────┘
           │                              │
           ▼                              ▼
   ┌───────────────────────────────────────────────────────────────┐
   │                      Grafana Alloy                             │
   │  ┌─────────────────────────────────────────────────────────┐  │
   │  │ 组件（component）→ 组成 pipeline                          │  │
   │  │  otelcol.receiver / prometheus.scrape / discovery.* ...  │  │
   │  └─────────────────────────────────────────────────────────┘  │
   │  module：把大配置压成几行                                       │
   │  clustering：多实例协同，分摊 pull 负载                         │
   │  remote.vault：从 HashiCorp Vault 取 secret                    │
   │  内嵌 UI：看 pipeline 状态、排查配置                             │
   └───────────────┬───────────────────────────┬───────────────────┘
                   │                           │
                   ▼                           ▼
        ┌────────────────────┐      ┌──────────────────────┐
        │ Grafana Cloud      │      │ 自建 / 其他厂商后端     │
        │  Collector UI      │      │  LGTM / Prometheus    │
        │  App Observability │      └──────────────────────┘
        │  K8s Monitoring    │
        │  100+ 集成          │
        └────────────────────┘
```

关键点在于**同一个 collector 同时覆盖 push（OTLP）与 pull（Prometheus scrape）两种模式** —— 这正是过去必须同时部署 OTel Collector 和 Prometheus Agent 才能达到的效果。

> 💡 **译注**：几个要点。第一，**「发行版（distribution）」这个词很关键**。OpenTelemetry Collector 本身是上游项目，各家可以基于它打包自己的发行版（Grafana Alloy、Splunk 的、AWS 的都属于这一类）。Alloy 的差异在于它还额外实现了 Prometheus 侧的组件 —— 上游 OTel Collector 里的 `prometheusreceiver` 只负责接收，抓取能力有限，而 Alloy 的 `prometheus.scrape` 是完整的 pull 采集器。第二，**clustering 解决的是 pull 模式的痛点**：如果三个 Alloy 实例都去抓同一批 target，指标就会重复；原生 clustering 让它们自动分片（hash 分配 target），并提供高可用。这是 Prometheus 本身做不到的。第三，**「有立场（opinionated）」在这里是褒义**：意味着默认配置已经为你做好了取舍（用哪些组件、怎么组织 pipeline），而不是给你一堆需要自己拼装的零件。第四，**Beyla 内嵌进 Alloy 的意义**：eBPF 自动插桩以前要单独部署一个 DaemonSet，现在可以作为 Alloy 的一个组件跑在同一条 pipeline 里，采集与处理统一了。第五，**调查数据 89% / 85% / 近 40% 双用**这组数字是 Alloy 立项的核心依据：既然大多数组织两种格式都要，那就没必要维护两套采集器。

## 今天就开始用 Grafana Alloy

我们有一系列迁移指南与工具，帮你轻松上手 Grafana Alloy。

- [迁移工具与转换器](https://grafana.com/docs/alloy/latest/reference/cli/?pg=blog&plcmt=body-txt)
- [按用例分类的迁移指南](https://grafana.com/docs/alloy/latest/tasks/migrate/?pg=blog&plcmt=body-txt)

一如既往，欢迎并感谢社区的反馈！请在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=grafana-alloy-opentelemetry-collector-with-prometheus-pipelines&plcmt=in-text) 的 #alloy 频道找我们，或者看看 [GitHub 上的 Grafana Alloy](https://github.com/grafana/alloy/)。

---

## 总结

**关键结论**

- 4. 开箱即用的集成： Grafana Cloud 维护着一个超过 100 个集成的目录，借助预先构建的配置、仪表盘与告警实现即刻可监控
- 根据 Grafana Labs 的 2024 可观测性调查，绝大多数受访者表示他们正在投入 Prometheus（89%）或 OpenTelemetry（85%）
- 近 40% 的受访者在生产里两者都用，超过 50% 在过去一年里增加了对这两个项目的使用

**行文脉络**

- 用 Alloy 处理 OpenTelemetry 与 Prometheus 遥测
- Alloy：不止是可观测性信号
- Alloy + Grafana Cloud
- Grafana Alloy 的下一步
- 今天就开始用 Grafana Alloy

*（本段由正文结构与核心要点自动整理。）*
