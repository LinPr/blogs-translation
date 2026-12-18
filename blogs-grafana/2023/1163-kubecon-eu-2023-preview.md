# KubeCon + CloudNativeCon EU 2023 前瞻：Prometheus、OpenTelemetry、负载测试等

> 原文标题：KubeCon + CloudNativeCon EU 2023 preview: Prometheus, OpenTelemetry, load testing, and more!
> 原文链接：https://grafana.com/blog/kubecon-eu-2023-preview/
> 发布日期：2023-04-18

---

## 核心要点

- Grafana Labs 同时赞助 KubeCon EU 与同场的 Observability Day 2023，展位是 **S36**，活动 4 月 18 日（周二）在阿姆斯特丹开始，为期三天
- 共有 6 场 Grafana Labs 团队主导的分享，覆盖 Prometheus 原生直方图、OTel 指数直方图、开源可观测性圆桌、Prometheus 深度解析、k6 涌现式负载测试、Cilium 路线图
- Prometheus native histograms 当时仍处于实验阶段，Björn Rabenstein 会展示它在生产环境中的表现，以及在提高分辨率、把直方图按多维度分区时的性能结果
- OpenTelemetry 高分辨率直方图可由 Prometheus 原生翻译后直接使用，相比传统直方图在存储效率、分位数精度、桶配置灵活性上都有改进
- k6 的「涌现式负载测试」需要四个要素：大种群规模、交互机会、反馈与控制元素，脚本可在运行期根据持续到达的结果自行决定下一个请求

## 导读

2023 年 KubeCon + CloudNativeCon EU 在阿姆斯特丹举行，Grafana Labs 除了设展位，还带来了 6 场技术分享。这篇前瞻把每场分享的时间、讲者与核心内容列了出来，重点落在两件事上：Prometheus 与 OpenTelemetry 两套直方图体系如何收敛，以及 k6 这类负载测试工具怎么从「照脚本打」走向「按反馈自适应」。如果你只关心一个话题，可以直接按小标题跳到对应场次。

---

KubeCon + CloudNativeCon EU 2023 是[云原生社区最重要的聚会](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/)，本周就要开场了，Grafana 的同学会到场分享知识、回答你的问题。

今年 Grafana Labs 是 [KubeCon EU](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 以及 [Observability Day 2023](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/observability-day/) 的赞助商。后者是一个厂商中立的活动，供社区讨论与分享可观测性最佳实践。两场活动都在阿姆斯特丹举办，为期三天的议程从 4 月 18 日（周二）开始。随时可以到 KubeCon 赞助商解决方案展示区的 **S36 展位**来找团队聊聊、顺手拿点 Grafana 周边，或者[联系我们安排一次会面](https://grafana-labs.typeform.com/to/KMxzDWS4?typeform-source=blog)。期待在现场见到你！

也别忘了看看下面这几场由 Grafana Labs 团队主导的分享。[线上通行证](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/)目前仍然有售。

## [Prometheus native histograms in production](https://colocatedeventseu2023.sched.com/event/1Jo82/prometheus-native-histograms-in-production-bjorn-rabenstein-grafana-labs)

**4 月 18 日（周二）| 9:50 CET**

Grafana Labs 首席软件工程师 Björn “Beorn” Rabenstein 对直方图一点也不陌生。作为 Prometheus maintainer，他[多次演讲和撰文](https://grafana.com/blog/2020/08/24/kubecon--cloudnativecon-eu-recap-better-histograms-for-prometheus/?pg=kubecon-eu-2023-preview&plcmt=in-text)谈过直方图，这一次他把使用新的 native histograms 特性的经验推到聚光灯下。虽然该特性当时仍是实验性的，Beorn 会展示这些直方图「在真实环境里」如何工作，同时分享当你提高分辨率、或把直方图切分到多个维度时的性能结果。

> 💡 **译注**：Prometheus 传统的直方图是「预定义桶 + `_bucket` 计数器」的模型，桶边界一旦写死就无法事后调整，分位数只能靠桶插值估算。native histograms 把桶结构内置到样本里（采用指数分桶），因此能以远低于传统模型的序列基数换到高得多的分辨率，也让「提高精度」这件事不再意味着改写 instrumentation。这也是为什么它值得单独开一场生产实践分享：能力上去了，代价（存储、查询、兼容性）必须实测。

## [Using OpenTelemetry’s exponential histograms in Prometheus](https://colocatedeventseu2023.sched.com/event/1Jo8N/using-opentelemetrys-exponential-histograms-in-prometheus-ruslan-kovalov-ganesh-vernekar-grafana-labs)

**4 月 18 日（周二）| 10:50 CET**

Grafana Labs 高级软件工程师 Ruslan Kovalov（同时也是 OpenTelemetry maintainer）与 Ganesh Vernekar（同时也是 Prometheus maintainer）将联手展示 [OpenTelemetry](https://grafana.com/oss/opentelemetry/?pg=blog&plcmt=body-txt) 与 Prometheus 中新的高分辨率直方图的能力与设计。

你会学到如何在 Prometheus 里使用 OpenTelemetry 的高分辨率直方图 —— 借助 Prometheus 对其原生支持的翻译能力 —— 以及它们相较 Prometheus 中传统直方图带来的一整套新能力，包括但不限于：更好的存储效率、更高的分位数估算精度、更灵活的直方图桶，以及更简单的配置。

## [Panel discussion: The present and future of open source observability](https://colocatedeventseu2023.sched.com/event/1Jo8f/panel-discussion-the-present-and-future-of-open-source-observability-alex-boten-lightstep-lili-cosic-juraci-paixao-krohling-grafana-labs-anthony-mirabella-aws-alolita-sharma-intel)

**4 月 18 日（周二）| 13:35 CET**

Grafana Labs 软件工程师 Juraci Paixão Kröhling —— OpenTelemetry 项目的 maintainer，也是该项目管理委员会成员 —— 将与来自 AWS、Apple、Lightstep 等公司的代表一起，讨论可观测性的当下状态，以及未来值得期待的新进展。

## [Prometheus updates and deep dive](https://sched.co/1HzcT)

**4 月 19 日（周三）| 11:55 CET**

两位 Prometheus maintainer 走进 KubeCon 的讲台……Grafana Labs 软件工程师 Josue Abreu 与 Polar Signals 软件工程师 Kemal Akkoyun 会分享他们使用 Prometheus 的所有技巧，以及已经引入的最新特性。你还能了解这个热门开源项目后续的路线图，以及你可以如何参与贡献。

## [Emergent load testing: Rules for organized chaos](https://sched.co/1HyYH)

**4 月 19 日（周三）| 14:30 CET**

[涌现](https://en.wikipedia.org/wiki/Emergence)是一种现象：整体的各个部分会各自发展出原本并不存在的属性。Grafana Labs 高级开发者布道师 Nicole van der Hoeven 会讨论不断壮大的涌现式软件领域，以及要写出成功的涌现式负载测试脚本需要的关键要素：足够大的种群规模、交互的机会、反馈，以及一点控制成分。你会学到如何在 Grafana k6 中把这些要素组合起来 —— 脚本能够在运行期根据持续到达的结果，自行决定下一个请求是什么、修改 Kubernetes 应用 pod、乃至中断服务，全程无需人工介入。

> 💡 **译注**：传统 k6 脚本是「写死的剧本」：每个 VU 按同一份 `default` 函数循环，请求序列在运行前就确定。涌现式负载测试反过来把控制权交给运行期反馈——比如把历史错误率、延迟分布回灌给脚本，让不同 VU 走不同分支。这样能逼近真实用户群体的分化行为，代价是测试结果的可复现性变差，需要更仔细地记录 seed 与反馈信号。

## [Cilium updates, news, roadmap, and in the wild](https://sched.co/1HyTU)

**4 月 19 日（周三）| 17:25 CET**

去年秋天，Grafana Labs [宣布与 Cilium 的创建者 Isovalent 达成战略合作](https://grafana.com/about/press/2022/10/24/grafana-labs-partners-with-isovalent-to-bring-best-in-class-grafana-observability-to-ciliums-service-connectivity-on-kubernetes/?pg=blog&plcmt=body-txt)，目标是让平台团队与应用团队都能轻松深入地了解跑在 Kubernetes 上的应用在连通性、安全与性能方面的表现 —— 靠的正是开源 Grafana LGTM Stack（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责指标）。在这场分享中，Isovalent 首席开源官 Liz Rice 会介绍 Cilium 作为项目是如何演进的，并带来最新进展与未来路线图；Grafana Labs 社区总监 Richard “RichiH” Hartmann 则会讲讲 Grafana Labs 如何利用这个项目、又如何回馈它。

*想找更多与 Grafana Labs 互动的机会？看看我们的* *[活动页面](https://grafana.com/about/events/?pg=blog&plcmt=body-txt)* *，那里列了即将到来的线下与线上活动。*

---

## 总结

- **两套直方图正在收敛**：Prometheus 的 native histograms 与 OpenTelemetry 的 exponential histograms 共享指数分桶的思路，Prometheus 侧已能原生翻译 OTel 直方图，因此「换 instrumentation 就要重做指标」的顾虑大幅降低。
- **实验性不等于不能用**：native histograms 在 2023 年仍是 experimental，这场分享的价值恰在于给出「提高分辨率 / 多维切分」时的真实性能数字，而不是停留在特性介绍。
- **负载测试在从脚本走向系统**：涌现式负载测试的四个要素（种群、交互、反馈、控制）本质上是把「测试脚本」当成一个受控的复杂系统来设计，可复现性需要用 seed 与反馈日志来换回。
- **CNCF 项目间的协同是主线**：Grafana LGTM Stack 与 Cilium 的合作说明可观测性不再只是「采集端 + 后端」，网络层的连通性与安全数据同样进入同一条可视化链路。
- 一句话概括：这是一篇活动前瞻，真正值得带走的是「直方图精度」与「测试自适应」这两个当年的技术风向。
