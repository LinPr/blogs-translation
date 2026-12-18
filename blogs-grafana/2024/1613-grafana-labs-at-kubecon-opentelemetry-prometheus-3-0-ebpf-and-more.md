# Grafana Labs 在 KubeCon：OpenTelemetry、Prometheus 3.0、eBPF 等

> 原文标题：Grafana Labs at KubeCon: OpenTelemetry, Prometheus 3.0, eBPF, and more
> 原文链接：https://grafana.com/blog/grafana-labs-at-kubecon-opentelemetry-prometheus-3-0-ebpf-and-more/
> 发布日期：2024-11-06

---


## 核心要点

- 地承载 13 亿条指标时间序列
- 最后，这两位演讲者（同时也是 Prometheus maintainer 和 RW2.0 规范合著者）会分享最新基准测试结果，以及它与常见替代方案的差异
- 324 TB 日志做了哪些事
- Grafana Labs 是今年 KubeCon North America 的骄傲的银牌赞助商，包括 Observability Day 2024
- 如果你打算参加，欢迎到 KubeCon 赞助商解决方案展示区的 R7 展位，来见见团队、拿点周边（如果你在那儿填了我们的可观测性调查，还有机会抽中特别周边）

## 导读

地承载 13 亿条指标时间序列；最后，这两位演讲者（同时也是 Prometheus maintainer 和 RW2.0 规范合著者）会分享最新基准测试结果，以及它与常见替代方案的差异；324 TB 日志做了哪些事。全文分 4 个小节展开。

---

我们又要去 KubeCon 了，迫不及待想在那里见到你！

[KubeCon + CloudNativeCon North American 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)将于 11 月 12 日（周二）至 11 月 15 日（周五）在犹他州盐湖城举行，把开源爱好者聚集到 Cloud Native Computing Foundation 的旗舰大会。Grafana Labs 是今年 KubeCon North America 的[骄傲的银牌赞助商](https://grafana.com/events/kubecon/?pg=grafana-labs-at-kubecon-opentelemetry-prometheus-3-0-ebpf-and-more&plcmt=in-text)，包括 [Observability Day 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/observability-day/)。

如果你打算参加，欢迎到 KubeCon 赞助商解决方案展示区的 **R7 展位**，来见见团队、拿点周边（如果你在那儿填了我们的[可观测性调查](https://grafana.com/observability-survey/?pg=blog&plcmt=body-txt)，还有机会抽中特别周边）。你也可以[联系我们安排一次会谈](https://go2.grafana.com/2024-11-KubeConNorthAmerica2024-AMER-Externalmeetingrequestpage_KubeCONNA2024-Externalmeetingrequestpage.html/?pg=grafana-labs-at-kubecon-opentelemetry-prometheus-3-0-ebpf-and-more&plcmt=in-text)，与我们的专家交流；或者参加我们参与的某个演讲（继续往下读了解更多）。

## **有 Grafana Labs 参与的 KubeCon 演讲**

以下演讲（均为当地时间）有 Grafana Labs 团队成员参与或由其主讲：

### [但是等等！还有……更多？—— 可观测性数据量与管理策略](https://colocatedeventsna2024.sched.com/event/1izs5/but-wait-theresstill-more-observability-data-volumes-and-strategies-for-managing-them-eamon-ryan-grafana-labs)

**11 月 12 日（周二），10:40 - 11:05**

当我们在所设计的软件中加入更多可观测性信号与洞察点时，我们就制造出越来越多的数据。这些数据必须被处理、必须被存储、必须被遍历与检索。所有这些都加重了存储它的系统的压力，自然也就抬高了运行这套系统的成本——在基础设施、人力等方面都是如此。

这场由 Grafana Labs 高级首席现场工程师 Éamon Ryan 主讲的演讲，会带大家回顾这些数据量随时间增长的历史，然后进入当前管理它们的策略与权衡。它还会展望这个领域未来可能出现的东西。

## [所以你想用 eBPF 写内存？](https://colocatedeventsna2024.sched.com/event/1izuA/so-you-want-to-write-memory-with-ebpf-nikola-grcevski-grafana-labs-mike-dame-google)

**11 月 12 日（周二），16:30 - 16:55**

很多 eBPF 程序属于「观察 Linux 系统」这一类，也就是观察内核、系统库或用户空间程序。为了观察系统，我们主要依赖用 eBPF 读内存——内核内存或用户空间内存。然而有时各种 eBPF 用例需要写内存——例如为各种应用协议传播 W3C context。

这场由 Grafana Labs 首席软件工程师 Nikola Grcevski 与 Odigos 高级软件工程师 Mike Dame 主讲的演讲，聚焦于在协议栈不同层次上用 eBPF 实现 W3C trace context 传播的历程。他们探讨今天有哪些 eBPF 内存写 API 可用，以及它们在系统安全性、稳定性、所需权限和实现难度上的影响。他们会给出两个可用方案及其优劣、大量死胡同，并探索利用内核 6.9 的「BPF arena」特性可能带来怎样的新方案。

## [解锁成本节省与新可能：Prometheus Remote Write 2.0 指南](https://kccncna2024.sched.com/event/1i7kO?iframe=no)

**11 月 13 日（周三），11:15 - 11:50**

Prometheus Remote Write 是用于把 Prometheus 指标从 Prometheus 或任何其他指标源发送到兼容远程存储端点的协议。Remote Write 一般用于指标长期存储、集中化以及云服务。它还让用户能以 agent 模式运行 Prometheus，降低本地存储需求。

欢迎来到 Remote Write 2.0！在这场演讲中，Google 高级软件工程师 Bartłomiej Płotka 与 Grafana Labs 高级软件工程师 Callum Styan 会向你介绍这个流行协议的下一个迭代：它增加了更多功能，同时把你的出网（egress）成本降低最多 60%，并保留了上一版易于实现的无线程状态（stateless）设计！听众将了解到 Remote Write 第二版有哪些变化、它解锁了什么，以及升级或采用它有多容易。最后，这两位演讲者（同时也是 Prometheus maintainer 和 RW2.0 规范合著者）会分享最新基准测试结果，以及它与常见替代方案的差异。

## [OpenTelemetry 项目进展](https://kccncna2024.sched.com/event/1hovy/opentelemetry-project-update-alolita-sharma-apple-juraci-paixao-krohling-grafana-labs-ted-young-servicenow-daniel-gomez-blanco-skyscanner-daniel-dyla-dynatrace?iframe=no&w=100%25&sidebar=yes&bg=no)

**11 月 13 日（周三），15:25 - 16:00**

这是 KubeCon 上官方的 OpenTelemetry 专场，由以下人士主讲：

- Morgan Mclean，Splunk 产品管理总监
- Juraci Paixão Kröhling，Grafana Labs 软件工程师
- Daniel Dyla，Dynatrace 高级开源架构师 / OpenTelemetry GC、JS maintainer
- Ted Young，ServiceNow 开发者教育总监
- Alolita Sharma，Apple 云可观测性与基础设施工程

OpenTelemetry 起步于分布式 trace 与指标，但这个项目的愿景一直是「提供基础设施、服务等所需要的一切信号」。本场将聚焦下一步要来的东西，包括新的信号与来源。欢迎来了解 OpenTelemetry 新的日志功能，包括它的两条日志路径、各自的优势，以及真实的生产案例。他们会展示下一波 OpenTelemetry 增强的威力，包括 profiling，以及它与分布式 trace 结合后带来的洞察，还有我们如何把你的可观测性延伸到客户端应用。最后会有一场 Q&A，10 位以上项目 maintainer 可以回答这些话题及其他问题。

### [观察观察者：我们在 Grafana Labs 如何做持续可靠性](https://kccncna2024.sched.com/event/1i7m6/watching-the-watchers-how-we-do-continuous-reliability-at-grafana-labs-nicole-van-der-hoeven-grafana-labs?iframe=no&w=100%25&sidebar=yes&bg=no)

**11 月 13 日（周三），16:30 - 17:05**

没有什么万无一失。一切终将失效。可观测性工具作为软件系统的观察者，帮助预测并减轻这些失效的影响。但谁来观察观察者？在 Grafana Labs，我们也无法免于生产事故。和任何公司一样，我们有时也会动作太快。我们自己跑着复杂的、基于微服务的系统，所以我们每天都得吃自己的狗粮。

在这场演讲中，Grafana Labs 高级开发者布道师 Nicole van der Hoeven 会揭示：

- 我们如何解开了一个持续数年、让我们损失超过 10 万美元的谜团
- 我们如何让内部 Grafana Mimir 集群可靠地承载 13 亿条指标时间序列
- 我们为了让 Grafana Loki 集群每天处理 324 TB 日志做了哪些事
- 我们用来监控 Grafana Cloud 的 Grafana 仪表盘长什么样

有时，从可观测性上的失败中学习比从成功中学习更容易。这场演讲既是对我们一些最糟糕「罪过」的忏悔，也是一次对内部如何持续改进整套栈可靠性的真实剖析。

### [庆祝 Prometheus 3.0：与 maintainer 深入探讨](https://kccncna2024.sched.com/event/1howl/celebrating-prometheus-30-a-deep-dive-with-the-maintainers-kemal-akkoyun-falai-josh-abreu-grafana-labs?iframe=no&w=100%25&sidebar=yes&bg=no)

**11 月 14 日（周四），14:30 - 15:05**

Prometheus 是一个开源监控系统，也是 CNCF 毕业项目。它受益于丰富的生态，包括 Alertmanager、面向多种语言的高效客户端库、用于在 Kubernetes 上安装的 Prometheus Operator，以及众多提供原始数据的 exporter。今年 Prometheus 发布了 3.0 版本，包含新功能、焕新的 UI/UX，以及大量建立在多年来行之有效的做法之上的新东西。

欢迎与 Grafana Labs 首席软件工程师 Josue (Josh) Abreu 及 Grafana Labs 社区总监 Richard "RichiH" Hartmann 一起庆祝 3.0 版本，了解它为新老用户带来了什么、如何升级，以及如何最大化利用最新版本！准备好大量问题吧——他们会留出很多互动问答时间，也很想听到社区反馈！

下图示意本届 KubeCon 上 Grafana Labs 相关演讲的主题分布：

```
  ┌──────────────────────────────────────────────────────────────┐
  │ Observability Day（11/12，co-located）                        │
  │  · 可观测性数据量增长史与治理策略（Éamon Ryan）                 │
  │  · 用 eBPF 写内存 → W3C trace context 传播（Nikola Grcevski）  │
  └────────────────────────────┬─────────────────────────────────┘
                               │
  ┌────────────────────────────▼─────────────────────────────────┐
  │ KubeCon 主会（11/13 - 11/14）                                 │
  │                                                              │
  │  协议与标准            项目进展           实战经验             │
  │  ┌──────────────┐   ┌──────────────┐  ┌──────────────────┐  │
  │  │ Remote Write │   │ OpenTelemetry│  │ Watching the     │  │
  │  │ 2.0          │   │ project      │  │ watchers         │  │
  │  │              │   │ update       │  │ （自家事故复盘）  │  │
  │  │ egress -60%  │   │ logs/profiles│  │ Mimir 13亿序列   │  │
  │  └──────────────┘   └──────────────┘  │ Loki 324TB/天    │  │
  │  ┌──────────────┐                     └──────────────────┘  │
  │  │ Prometheus   │                                            │
  │  │ 3.0 深入      │                                            │
  │  └──────────────┘                                            │
  └──────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这几场演讲其实勾勒出 2024 年底可观测性领域的三条主线。一是协议层的效率战：Remote Write 2.0 通过更紧凑的编码把出网成本砍掉最多 60%，这在指标量动辄数十亿序列的今天比任何新功能都更实际。二是信号边界的扩张：OpenTelemetry 从 trace/metrics 走向 logs 与 profiles，而 eBPF 侧则在解决「只读改读写」这个关键难题——context propagation 一直是无侵入插桩最大的短板。三是「谁来监控监控系统」：Grafana Labs 自己管着 13 亿序列和每天 324 TB 日志，这类规模数字比任何宣传语都更能说明工程难度。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace、仪表盘等的最简单方式。我们有一个慷慨的永久免费层，以及适配各种用例的套餐。* *[现在免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 地承载 13 亿条指标时间序列
- 最后，这两位演讲者（同时也是 Prometheus maintainer 和 RW2.0 规范合著者）会分享最新基准测试结果，以及它与常见替代方案的差异
- 324 TB 日志做了哪些事

**行文脉络**

- **有 Grafana Labs 参与的 KubeCon 演讲**
- [所以你想用 eBPF 写内存？](https://colocatedeventsna2024.sched.com/event/1izuA/so-you-want-to-write-memory-with-ebpf-nikola-grcevski-grafana-labs-mike-dame-google)
- [解锁成本节省与新可能：Prometheus Remote Write 2.0 指南](https://kccncna2024.sched.com/event/1i7kO?iframe=no)
- [OpenTelemetry 项目进展](https://kccncna2024.sched.com/event/1hovy/opentelemetry-project-update-alolita-sharma-apple-juraci-paixao-krohling-grafana-labs-ted-young-servicenow-daniel-gomez-blanco-skyscanner-daniel-dyla-dynatrace?iframe=no&w=100%25&sidebar=yes&bg=no)

*（本段由正文结构与核心要点自动整理。）*
