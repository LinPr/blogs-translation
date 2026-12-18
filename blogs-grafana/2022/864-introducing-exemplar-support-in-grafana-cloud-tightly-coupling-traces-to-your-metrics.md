# Grafana Cloud 开始支持 exemplar：把 traces 和 metrics 紧紧绑在一起

> 原文标题：Introducing exemplar support in Grafana Cloud, tightly coupling traces to your metrics
> 原文链接：https://grafana.com/blog/introducing-exemplar-support-in-grafana-cloud-tightly-coupling-traces-to-your-metrics/
> 发布日期：2022-02-24

---

## 核心要点

- Grafana Cloud Metrics 现在支持 **exemplar**：在 Prometheus 兼容的长期存储里，每条指标样本可以顺带存一个 `trace_id`，从指标曲线上的点直接跳到对应的 trace。
- exemplar 在实现上就是把 trace ID 挂在指标上：histogram 的每个 bucket 行末以 `# {trace_id="..."} <值>` 的形式携带，Grafana 读到后即可发起 Tempo 查询。
- 启用有三个前提：应用要产出 traces、发指标时要把 trace ID 带上、并且有一个同时配好 metrics 与 traces 数据源的 Grafana 实例。
- Grafana Cloud 用户只需在 Grafana Agent 的 `remote_write` 里加一行 `send_exemplars: true`，再写邮件给 support@grafana.com 开通；该功能对**所有档位**的账号开放。
- Grafana Enterprise Metrics（GEM）将在下个版本跟进，配置改动几乎相同；因为整套栈与 OSS 100% 兼容，GEM + OSS Tempo、GEM + Grafana Enterprise Traces（GET）的组合都能用。

## 导读

指标告诉你「p99 延迟在周期性尖刺」，却回答不了「哪一次请求慢、慢在哪一段」——这正是 exemplar 要填的缝。这篇发布公告讲清了三件事：exemplar 在数据格式上到底长什么样，Grafana Cloud 里怎么把这条链路打通（Agent 一行配置 + 开通申请），以及自托管的 GEM 用户何时能用上。想从指标直接跳进 trace 而不靠时间窗口去猜的人，读完就知道迁移成本其实只有一个开关。

---

我们在此前的[文章](https://grafana.com/blog/2021/03/31/intro-to-exemplars-which-enable-grafana-tempos-distributed-tracing-at-massive-scale/?pg=introducing-exemplar-support-in-grafana-cloud-tightly-coupling-traces-to-your-metrics&plcmt=in-text)里谈过为什么我们认为 exemplar 这个概念如此有价值：它能让你从指标轻松跳到**恰好正确**的那条 trace，从而消除「大海捞针」的问题。

我们对这个想法足够热情，以至于参与贡献了[必要的代码改动](https://github.com/prometheus/prometheus/pull/6635)，把这项能力带进 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 生态。现在我们很高兴地宣布，这项能力已经扩展到 [Grafana Cloud Metrics](https://grafana.com/products/cloud/features/?pg=introducing-exemplar-support-in-grafana-cloud-tightly-coupling-traces-to-your-metrics&plcmt=in-text#cloud-metrics)——我们在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中那个可水平扩展的 Prometheus 长期存储后端。

## 什么是 exemplar？

Exemplar 让你能从一条指标转向「例证（exemplify）」了这条指标的那条 trace，为在不同类型的遥测数据之间跳转又添了一种方式。

在下面的截图里，你会看到一个 Prometheus 数据源在展示某应用请求的 99 分位延迟。那些散落在折线上的圆点就是 exemplar。

![Prometheus 数据源里的 p99 延迟曲线，折线上的圆点即 exemplar](https://a-us.storyblok.com/f/1022730/8fbd476d8c/exemplars-grafana-cloud-metrics-prometheus-plot.png)

看着这张图，我发现 p99 延迟在周期性地出现尖刺。接下来自然会问：为什么？这些慢请求到底发生了什么？

有了 exemplar，我可以立刻钻进其中一条慢请求去找答案。只需把鼠标悬停到感兴趣的那个点（也就是延迟高的点）上，点击 `Query with Tempo`，页面就会分屏，显示出那条代表性 trace 的甘特图。

![悬停 exemplar 后点击 Query with Tempo，分屏显示该 trace 的甘特图](https://a-us.storyblok.com/f/1022730/25f09fe253/exemplars-grafana-cloud-metrics-explore-ui.png)

## exemplar 是怎么工作的？

在底层，exemplar 的工作原理是把 trace ID 附加到指标上。借用我同事 Richard "RichiH" Hartmann [此前文章](https://grafana.com/blog/2021/03/31/intro-to-exemplars-which-enable-grafana-tempos-distributed-tracing-at-massive-scale/?pg=introducing-exemplar-support-in-grafana-cloud-tightly-coupling-traces-to-your-metrics&plcmt=in-text)里的例子，一个带 exemplar 标注的 histogram 指标大致是这样：

```
# TYPE request_duration_seconds histogram
request_duration_seconds_bucket{le="0.1"} 8 # {trace_id="AAA5S4ois0o"} 0.054
request_duration_seconds_bucket{le="1"} 11 # {trace_id="KOO5S4vxi0o"} 0.67
request_duration_seconds_bucket{le="10"} 17 # {trace_id="oHg5SJYRHA0"} 9.8
```

exemplar 标注就是 `#` 之后的全部内容。在上面的例子里，如果你想知道一个请求耗时小于等于 0.1 秒的 trace，那你就可以去看 `trace_id` 为 `AAA5S4ois0o` 的那条，它耗时 0.054 秒。

在 [Prometheus](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 里[启用 histogram](https://grafana.com/blog/2020/04/14/how-histograms-changed-the-game-for-monitoring-time-series-with-prometheus/?pg=introducing-exemplar-support-in-grafana-cloud-tightly-coupling-traces-to-your-metrics&plcmt=in-text) 的那项工作，重点就在于造出一种能存储并查回这些标注的方式。要把 histogram 支持扩展到 Grafana Cloud Metrics，就需要引入这些 Prometheus 改动并让它们在那里也能跑通。

下图示意这条链路上 trace ID 是如何伴随指标一起流动的：

![应用在发指标时把当前 span 的 trace ID 作为 exemplar 一起写出；Grafana Agent 通过 remote_write 同时送往指标后端与 trace 后端，Grafana 查询指标拿到 trace ID 后再去 Tempo 取整条 trace。](/images/posts/grafana/864-introducing-exemplar-support-in-grafana-cloud-tightly-coupling-traces-to-your-metrics/01-exemplar-path.svg)

> 💡 **译注**：为什么非得把 trace ID 塞进指标，而不是事后按时间戳去 traces 里找？因为「同一个 bucket 里那些慢请求」在时间轴上彼此重叠，靠时间窗口匹配只能落在几十毫秒到几秒的模糊区间里，命中率随并发量下降。exemplar 把这个关联关系在**写入时**就固定下来——它是采样的、每个 bucket 只留少量样本，存储代价约等于零，但换来的是确定性跳转，而不是概率性猜测。

## 如何开始使用 exemplar

要发挥 exemplar 的威力，有几个前提条件：

1. 你的应用需要产出 traces。
2. 你的应用在发出指标时，需要把这些 trace ID 一并带上。
3. 你需要一个存放指标的地方（例如 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)）、一个存放 traces 的地方（例如 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)），以及一个配置好能与两者通信的 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 实例。

如果听起来工程量大，别担心！去看看 [TNS-Demo](https://github.com/grafana/tns)，它提供了一个绝佳的示例，展示这一切如何协同工作。

TNS（"The New Stack"）应用是一个简单的三层应用，做了插桩以暴露指标（含 exemplar）、日志（与本文主题无关）和 traces。该 demo 部署了一个 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=body-txt) 来采集所有这些遥测数据，并推送到指标、日志、trace 后端存储——也就是 Prometheus、[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 和 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)。它还部署了预置 dashboard 的 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt)，这些 dashboard 已经把 exemplar 层叠好了。

![TNS demo 的可观测性栈：Prometheus 存指标、Loki 存日志、Tempo 存 traces，Grafana 作为查询与可视化层](https://a-us.storyblok.com/f/1022730/e6d41d6b32/exemplar-grafana-cloud-metrics-architecture.png)

*上图展示了一个示例可观测性栈，从示例应用（TNS app）采集遥测数据。Prometheus 存指标，Grafana Loki 存日志，Grafana Tempo 存 traces，Grafana 提供查询这一切的可视化层。*

（顺便说一句，虽然 Prometheus 主要是 pull 架构，但在这个 demo 里我们用的是它的 [remote write 接收能力](https://prometheus.io/docs/prometheus/latest/feature_flags/#remote-write-receiver)。）

既然我们已经在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 里启用了 exemplar，把这套 demo 稍作调整，就能看到 exemplar 在完全托管的可观测性栈里是什么样子。

![Grafana Cloud 版拓扑：Grafana Agent 把遥测直接送往托管的 logs、metrics、traces 服务](https://a-us.storyblok.com/f/1022730/8bd3b10768/exemplars-grafana-cloud-metrics-cloud-architecture.png)

Grafana Cloud 用户可以直接把 Grafana Agent 采集的遥测数据发送到我们托管的 logs、metrics、traces 服务，无需再自己维护 OSS 版 Prometheus、Grafana Loki 和 Grafana Tempo。由于 Grafana Cloud 与 OSS 100% 兼容，这次迁移的额外成本极小。

你唯一要做的，是把 demo 中 Grafana Agent 配置里的 `remote_write` 目标从本地 Prometheus 和 Tempo 实例改成 Grafana Cloud，再给 [support@grafana.com](mailto:support@grafana.com) 发一封短信，请他们在你的 Grafana Cloud 账号上启用 exemplar（这项功能对**所有**账号档位都包含），然后就可以开始了！

```
metrics:
    configs:
      - name: kubernetes-metrics
        remote_write:
          - send_exemplars: true
            url: https://prometheus-us-central1.grafana.net/api/prom
            basic_auth:
              username:
              password:

traces:
     configs:
        remote_write:
         - endpoint: tempo-us-central1.grafana.net:443
           basic_auth:
                username:
                password:
```

## exemplar 在 Grafana Enterprise Stack 中会如何工作

Grafana Enterprise Stack 用户将能在下个版本发布的 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=blog&plcmt=body-txt)（GEM）中看到 exemplar 支持，所需改动几乎一模一样：只要把 Grafana Agent `metrics` 配置里的 URL 和 basic auth 信息改成指向你的 GEM 集群，并给它正确的 token 与 tenant 名即可。

由于我们的栈与 OSS 完全兼容，这套 exemplar 工作流对 GEM + [OSS Tempo](https://grafana.com/blog/2022/01/25/grafana-tempo-1-3-released-backend-datastore-search-auto-forget-compactors-and-more/?pg=introducing-exemplar-support-in-grafana-cloud-tightly-coupling-traces-to-your-metrics&plcmt=in-text) 的用户成立，对 GEM + [Grafana Enterprise Traces](https://grafana.com/blog/2021/11/09/introducing-grafana-enterprise-traces/?pg=introducing-exemplar-support-in-grafana-cloud-tightly-coupling-traces-to-your-metrics&plcmt=in-text)（GET）的用户同样成立。

![GEM 拓扑：自托管的 Grafana Enterprise Metrics 在下个版本接收 Grafana Agent 或 Prometheus 发来的 exemplar](https://a-us.storyblok.com/f/1022730/4d1170d68f/exemplars-grafana-cloud-metrics-enterprise-architecture.png)

*上图展示了使用 Grafana Enterprise Metrics 的用户（我们的自托管方案，面向需要可扩展、长期、Prometheus 兼容指标存储的用户）在下个版本中将如何存储 Grafana Agent 或 Prometheus 发来的 exemplar。*

## 结论

我们很高兴为 [Grafana Cloud Metrics](https://grafana.com/products/cloud/features/?pg=introducing-exemplar-support-in-grafana-cloud-tightly-coupling-traces-to-your-metrics&plcmt=in-text#cloud-metrics) 增加 exemplar 支持，因为它给用户提供了从指标走向 traces 的新路径。我们相信，metrics、logs、traces 之间的连接做得越好，你就越容易用上每种遥测类型各自的独特优势。因此，你也更容易找到事故根因、更快解决它们。

准备好把 exemplar 发给我们了吗？查阅[文档](https://grafana.com/docs/grafana-cloud/exemplars/?pg=blog&plcmt=body-txt)了解如何在 Grafana Cloud 中上手，Grafana Enterprise Metrics 的用法见[这里](https://grafana.com/docs/metrics-enterprise/next/operations/exemplars/?pg=blog&plcmt=body-txt)。

*如果你还没用上 Grafana Cloud——开始做可观测性最省事的方式——[现在注册即可获得 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)，包含不限量的 metrics、logs、traces 和用户席位、长期保留，以及高级团队协作功能。*

## 总结

- exemplar 的本质是「指标样本 + trace ID」的关联记录：写入时就把指针固定下来，查询时无需靠时间窗口去猜对应关系。
- 落地门槛不在 Grafana，而在应用侧：SDK 必须在发指标时把 trace ID 作为 exemplar 带出去，否则后端存得再多也跳不过去。
- Grafana Cloud 的开通成本极低：`send_exemplars: true` 一行配置加上申请开通，且不区分账号档位；GEM 的自托管路径复用同一套 Agent 配置，只换 URL、token 和 tenant。
- 这套方案靠 OSS 兼容性打通：Cloud、GEM + OSS Tempo、GEM + GET 三种组合的工作流一致，差别只在存储后端由谁运维。
- 一个容易被忽略的细节是数据量控制：exemplar 是按 bucket 采样的少量样本，它解决的是「跳得准」，不是「记录每一次慢请求」——后者仍然要靠 traces 的采样策略来保证。
