# AWS 与 Grafana Labs 携手推进云原生可观测性

> 原文标题：AWS and Grafana Labs are working together on cloud native observability
> 原文链接：https://grafana.com/blog/aws-and-grafana-labs-are-working-together-on-cloud-native-observability/
> 发布日期：2020-12-16

---

## 核心要点

- Grafana Labs 与 AWS 建立合作，落点是「开源云原生可观测性战略」，与 AWS Distro for OpenTelemetry 等产品配套。
- 合作的技术抓手是 Grafana Agent：它起于 Prometheus + Cortex 的技术底座，目标是把指标负载写入 Prometheus 风格后端的最佳方式。
- Grafana Agent 是单一二进制，同时具备云原生指标监控与日志能力，并完整内嵌 OpenTelemetry tracing，可直接发往 OTel 兼容后端。
- 内置多种 Prometheus exporter 的原生集成，让它成为「一个二进制覆盖指标 + 日志 + 追踪」的采集端。
- 双方约定把 Grafana Agent 代码库的相关部分捐赠给 Prometheus 项目，把协作放回上游而不是各自维护分支。

## 导读

这篇是 2020 年 12 月 AWS re:Invent 期间的一份合作公告，回答的是「AWS 和 Grafana Labs 到底在哪一层合作、用什么组件落地」。结论是双方不在托管服务层面竞争，而是共同把 Grafana Agent 做成云原生信号的统一出口：指标进 Prometheus 风格后端，日志走 Loki 路线，追踪走 OpenTelemetry。读完你能看清 Grafana Agent 在 2020 年底的能力边界——一个二进制、三种信号、原生兼容 AWS 的云原生指标服务，也能理解最后那句「把代码捐给 Prometheus 上游」为什么是这份公告里最有分量的承诺。

---

云原生可观测性正处在一个转折点。微服务的爆发制造出前所未有体量的监控数据，上一代工具已经难以让人类和计算机系统从中提取意义。调试往往是一个先发现相关性、再把相关性转化为因果联系的过程。现代云原生工具正是为此而生。

作为更广泛的开源云原生可观测性战略的一部分——该战略围绕 [AWS Distro for OpenTelemetry](https://aws.amazon.com/blogs/aws/public-preview-aws-distro-open-telemetry/) 这类产品展开——Grafana Labs 与 AWS 正在联手，进一步推进云原生可观测性。

这次合作意在为 AWS 与 Grafana 双方的客户和用户创造最好的体验。我们正在积极协作，让 [Grafana Agent](https://grafana.com/blog/2020/03/18/introducing-grafana-cloud-agent-a-remote_write-focused-prometheus-agent-that-can-save-40-on-memory-usage/?pg=aws-and-grafana-labs-are-working-together-on-cloud-native-observability&plcmt=in-text) 成为把指标负载写入 Prometheus 风格后端的最佳方式。Grafana Agent 最初是围绕 [Prometheus](https://grafana.com/oss/prometheus/?pg=aws-and-grafana-labs-are-working-together-on-cloud-native-observability&plcmt=in-text) 与 [Cortex](https://grafana.com/oss/cortex/?pg=aws-and-grafana-labs-are-working-together-on-cloud-native-observability&plcmt=in-text) 背后的技术起步的。这保证了它与 AWS 在云原生指标领域各项服务的原生兼容性。凭借我们对多种 Prometheus exporter 的原生集成，它是云原生指标监控、同时也是云原生日志功能所需的那个单一二进制。Grafana Agent 完整内嵌了 OpenTelemetry tracing，因此也是把数据发往 OpenTelemetry 兼容后端的理想选择。这正是 AWS 与 Grafana Labs 的共同意图：让高度相关的可观测性信号能以超大规模体量被发出并采集。

![Grafana Agent 的定位：从 Prometheus 风格的抓取与 remote_write 出发，把指标、日志、OTel tracing 三类信号统一到一个二进制里发往各自的后端。](/images/posts/grafana/560-aws-and-grafana-labs-are-working-together-on-cloud-native-observability/01-agent-flow.svg)

我们并不止步于现有成果，还在云原生生态内打造更多、更好的集成。

我们都相信最好的协作场所是上游，因此我们打算把 Grafana Agent 代码库中的相关部分捐赠给 Prometheus 项目，让我们自己以及其他社区都能更容易地协作。

> 💡 **译注**：为什么是「捐给 Prometheus」而不是留在 Grafana Labs 自己手里？因为 Grafana Agent 的核心机制是 `remote_write`——协议、服务发现、relabel 规则全部由 Prometheus 定义，agent 本质上只是把 Prometheus 的抓取管线剥出来、去掉本地 TSDB 存储。这类「只抓不发、远端存储」的形态如果由单家厂商维护，很容易与上游的配置语义、exemplar、metadata 等演进脱节；把代码放进 Prometheus 项目，等于让协议定义方和维护方合一。这批代码后来也确实成了 Prometheus 自身 agent mode 的基础。

---

## 总结

- **合作落在采集端，不在托管服务**：Grafana Labs 与 AWS 的分工是「Agent 负责把信号送出去，后端各家的 Prometheus 兼容服务负责存」，因此与 AWS 的云原生指标托管服务是互补而非替代。
- **「单一二进制」是这篇公告真正的卖点**：指标、日志、追踪三条链路由一个 agent 覆盖，运维上少一个要部署、要升级、要排障的组件。
- **OTel 内嵌决定了它的兼容面**：Agent 完整内嵌 OpenTelemetry tracing，意味着它同时能对接 OTLP 风格后端和 Prometheus 风格后端，不必为两种生态各跑一套采集器。
- **上游化是长期赌注**：把 agent 代码捐给 Prometheus 项目，短期牺牲了差异化，长期换取协议演进的一致性与社区维护。
- 一句话：这份公告的重点不是「又多了一个 AWS 集成」，而是 Grafana Agent 被明确定位为云原生可观测性的统一采集层。
