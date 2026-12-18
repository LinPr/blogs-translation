# ComplyAdvantage 如何用 OpenTelemetry 与 Grafana Cloud 打造更灵活的可观测性策略

> 原文标题：How ComplyAdvantage built a more flexible observability strategy with OpenTelemetry and Grafana Cloud
> 原文链接：https://grafana.com/blog/how-complyadvantage-built-a-more-flexible-observability-strategy-with-opentelemetry-and-grafana-cloud/
> 发布日期：2024-04-06

---


## 核心要点

- ComplyAdvantage 每天处理 60 亿个 span，还不包括流经 Istio 的那些 —— 那是一个开源服务网格，用于在任何地方运行分布式、基于微服务的应用
- 公司约有 41 个 Kubernetes 集群、近 2,000 个节点，约 20% 的指标序列在 OpenTelemetry 里，其余在 Prometheus 里
- %3Aquality(90)%2F&w=3840&q=75)
- 为企业提供合规与风险管理工具的 ComplyAdvantage，深知揭示洗钱等犯罪的关键之一，是清晰地看见公司系统里正在发生什么
- 他说他感觉公司拥有「一套伟大的开源可观测性栈的各个组成部分」，但它并不统一，也不能满足团队的需求，尤其在面对事故时

## 导读

在金融科技（fintech）世界里，公司始终在提防欺诈者与恶意行为者。为企业提供合规与风险管理工具的 [ComplyAdvantage](https://complyadvantage.com/)，深知揭示洗钱等犯罪的关键之一，是清晰地看见公司系统里正在发生什么。（全文分 5 个小节展开。）

---

在 [ObservabilityCON 2023 的一次演讲](https://grafana.com/about/events/observabilitycon/2023/how-complyadvantage-overhauled-observability-with-grafana-opentelemetry/?pg=how-complyadvantage-built-a-more-flexible-observability-strategy-with-opentelemetry-and-grafana-cloud&plcmt=in-text)中，ComplyAdvantage 的首席 SRE Adam Wilson 讲述了 Grafana 如何成为他团队可观测性方法中的重要一环。随着时间推移，公司从自建的 [Grafana OSS](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 迁移到了 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) —— 中间还在另一家专有的云端厂商那里停留过一段时间，那段经历让团队成员对 Grafana 有了更深的欣赏。他解释说，[OpenTelemetry](https://grafana.com/oss/opentelemetry/?pg=blog&plcmt=body-txt) 让他们更容易完成这两次切换，从而能够探索各种选项、找到最适合的方案，从指标、日志、链路、[Kubernetes 监控](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)等能力里获得最大价值。

## 可观测性背景

ComplyAdvantage 每天处理 60 亿个 span，还不包括流经 [Istio](https://istio.io/) 的那些 —— 那是一个开源服务网格，用于在任何地方运行分布式、基于微服务的应用。公司约有 41 个 Kubernetes 集群、近 2,000 个节点，约 20% 的指标序列在 OpenTelemetry 里，其余在 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 里。

公司一开始用的是 Grafana OSS。Wilson 刚加入时没有 federation，因此可观测性栈里的所有东西都分别部署进了每一个集群。结果就是，想弄清两个不同集群之间发生了什么，是个复杂的过程。

他说他感觉公司拥有「一套伟大的开源可观测性栈的各个组成部分」，但它并不统一，也不能满足团队的需求，尤其在面对事故时。「说到底，我们有太多的人对生产集群拥有太大的访问权限，」他说。「而在一家专注于合规与数据安全的金融科技公司，这是撑不住的。」

还有一个问题：由于当时围绕可观测性的文化，人们想把日志永久保留，也想要越来越多的指标。这导致 ComplyAdvantage 的 Prometheus 服务器「不断挂掉」，Wilson 说。「基本上每天都有一个 SRE 因为整夜没睡、忙着让 Prometheus 服务器活着而调休。」

## 寻找解决方案

为了解决这个问题，Wilson 转向了 OpenTelemetry。他说这特别有吸引力，因为它是开源的、厂商中立的。他表示自己还从 OpenTelemetry 的「开箱即用插桩」中获得了很大价值。「你可以只写几行代码就开始，并从中获得最大收益。一旦组织里的人开始用它，」他补充道，「他们就会想要更多，因为他们开始意识到它的威力。」

Wilson 重点提到了 OpenTelemetry 生态中的两个组件，它们在 ComplyAdvantage 的可观测性策略中发挥了作用：OpenTelemetry Collector —— 一个 Go 二进制程序，能吸收许多种不同的可观测性数据类型（他用它处理 OpenCensus 与 OpenTelemetry）；以及 OTelBin —— 一个与它配合使用的可视化工具。

%3Aquality(90)%2F&w=3840&q=75)

为了提供背景，Wilson 随后分享了一张 Grafana Cloud 的截图，解释分布式链路在后端里长什么样。（对于不熟悉 tracing 的人，他指出整张图是一条 trace，而顶行下面那些小块是 span。）

%3Aquality(90)%2F&w=3840&q=75)

他解释说，上面这个例子只涉及了一个应用。

ComplyAdvantage 的 Kubernetes 集群有 Istio 网关，请求在进入应用 pod 之前会先经过它们，这些在顶行被跟踪。再往下，团队能看到用不同颜色表示的 Istio proxy，它以 sidecar 形式运行在与应用相同的 pod 里。再往下是在应用内部发生的各种操作。「它们全都通过 ID 串在一起，而这一切都只是由 OpenTelemetry schema 规定的请求头驱动的，」他解释道。

ComplyAdvantage 运行 [OpenTelemetry Operator](https://opentelemetry.io/docs/kubernetes/operator/)，并配有若干自定义资源定义（CRD）。他们有一个专门的可观测性团队，负责控制 Operator 的部署以及相关 sidecar 里的配置。「Operator 实际做的事，是把 OpenTelemetry Collector 二进制注入到应用 pod 里，与应用本身并排运行，」Wilson 解释道。他说真正「很酷」的地方在于，凡是使用 OpenTelemetry 的地方，他们都能用完全相同的 Go 二进制，只是配置略有不同。「你可以把一层的输出指向下一层，从而搭出管道，管道再喂给管道，再喂给管道。」

在 [OpenTelemetry gateway](https://opentelemetry.io/docs/collector/deployment/gateway/) 里，团队做了最后的管控，确保给数据打上正确的环境标记。为了让支持团队保持简单 —— 也为了让全公司沟通容易 —— 他们在 UI 下拉菜单里只创建了三个环境。

虽然 OpenTelemetry 处理 trace、metric 与 log，但 Wilson 指出，它把 trace 尤其「当作可观测性里的一等公民」。至于日志的发送，Wilson 说公司当时选择了专有可观测性厂商，而不是用 OpenTelemetry。

## 迁移到 Grafana Cloud

在讨论完采样方面的经验之后，Wilson 转向了 ComplyAdvantage 向 Grafana Cloud 的迁移。当 ComplyAdvantage 团队觉得他们的文化与所选的那家专有可观测性厂商不合拍时 —— 「感觉非常像我们在说不同的语言，」Wilson 说 —— 他们又开始寻找新的可观测性后端厂商。

在与 Grafana Labs 沟通之后，他说回归 Grafana「完全说得通」。Grafana 有开源背景这一点很有吸引力，双方的技术团队也聊过，「一切契合得顺畅得多得多得多，」他说。

Wilson 解释说，ComplyAdvantage 迁移到 Grafana Cloud 的周期也比第一次迁移短得多，因为他们用的是 OpenTelemetry。鉴于 Grafana Cloud 与 OpenTelemetry 的原生集成，他们不需要重新实现一遍 SDK。

%3Aquality(90)%2F&w=3840&q=75)

在 ComplyAdvantage 新的可观测性基础设施里，来自应用的数据进入他们的 gateway，而这些 gateway 现在使用 span metrics。每个流经第一层 OpenTelemetry gateway 的 trace，其元数据与指标都会被提取出来，然后直接发往 Grafana Cloud。

「第一层 OpenTelemetry gateway 随后用一个负载均衡 exporter，把同一条 trace 的所有 span 发到第二层 OpenTelemetry gateway，我们在那里做采样决策，」Wilson 解释道。这两层都以 Kubernetes deployment 形式运行，所以他说目前他们基本上是用请求头把状态硬塞进可观测性基础设施里。

「我们把原先用的专有 agent 换成了 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt)，」他解释道。「它替我们处理日志，而且实际上我们还在集群里加回了以 agent mode 运行的 Prometheus，专门处理 Prometheus endpoint 的指标。」

他们部分节点上跑着 RabbitMQ，可以抓取 RabbitMQ 指标，并和其他所有东西一起发到 Grafana Cloud。

## 巨大的回报

迁移到 Grafana Cloud 完成后，公司里人们的工作方式发生了变化。「我认为对我们来说最重要的事，是人们开始用数据讲故事的方式变了，」Wilson 解释道。

例如，他们会用 trace（下左）做出饼图（下右），这「在公司内开启了一场以前从未发生过的对话」，他说。

%3Aquality(90)%2F&w=3840&q=75)

以前，当 ComplyAdvantage 的 CEO 想知道系统里跑了多少次搜索时，找答案需要在不同地方翻找并拼接数字。而有了 trace，有人只要看一眼仪表盘就能得到答案。

更重要的是，CEO 能用饼图里来自基础设施数据的信息，去塑造与客户、合作伙伴关于他们如何使用 ComplyAdvantage 的对话。

「能对产品、销售、业务那一侧产生那样的影响 —— 而这一切只来自于把一些请求头放进我们的应用里 —— 真的是一场革命，」Wilson 说。

他提到，关于 OpenTelemetry 与厂商中立，有一点要记住：「技术可能可以与多个厂商配合，但你能吗？」他说，如果你喜欢某个特定厂商的「魔法」，并且越来越依赖他们的特有功能，那也没有理由为不再厂商中立而恐慌。「你可以迁移，」他向 ObsCON 的听众保证。

下图把 ComplyAdvantage 的两次迁移与最终架构串起来：

```
  ── 第一次迁移 ─────────────────────────────────────────────

   Grafana OSS（自建）             专有云厂商
   无 federation                   技术可行，但「说不同的语言」
   每个集群一套栈         ──▶      文化不合 → 再次寻找
   Prometheus 天天空挂
        │
        │ 插桩用 OpenTelemetry → SDK 不必重写
        ▼
  ── 第二次迁移（周期短得多）────────────────────────────────

       应用 pod（含 Istio sidecar）
            │  requests 经 Istio gateway
            ▼
   ┌──────────────────────────────────────┐
   │ 第一层 OTel gateway                   │
   │  span metrics：提取元数据 + 指标       │
   │  load balancing exporter             │
   └────────────────┬─────────────────────┘
                    │ 同一条 trace 的全部 span
                    ▼
   ┌──────────────────────────────────────┐
   │ 第二层 OTel gateway                   │
   │  采样决策（sampling）                  │
   └────────────────┬─────────────────────┘
                    │
        ┌───────────┴────────────┐
        │                        │
        ▼                        ▼
  Grafana Agent            Prometheus（agent mode）
  （日志）                  （Prometheus endpoint 指标）
        │                        │
        └───────────┬────────────┘
                    ▼
            ┌───────────────┐
            │ Grafana Cloud │  ← 仪表盘 / 饼图 / SLO
            └───────────────┘
```

关键设计是**把「提取指标」和「采样」拆成两层 gateway**：第一层只做无状态的元数据提取与负载均衡，第二层才做有状态的采样决策 —— 因为采样需要看到同一条 trace 的全部 span。

> 💡 **译注**：几个要点。第一，**federation** 在 Prometheus 语境里指把多个 Prometheus server 的指标汇总到一层统一查询，没有 federation 就意味着每个集群一套独立栈，跨集群查询只能手工拼接。第二，**OTel Operator 的注入模式**有两种：sidecar 注入（每个 pod 一份 Collector）与 gateway 部署（独立 Deployment）；文中用的正是这个组合 —— Operator 注入 sidecar 采集，再汇入独立的 gateway 层。第三，**span metrics** 是把 trace 转成指标的手段（就是第 1451 篇里的 spanmetrics connector 那套思路）：从 span 里提取服务名、状态码、耗时，生成 `calls`、`duration` 这类指标，代价是丢失单个请求的细节，这正是它放在第一层（无状态、量大）的原因。第四，「Proprietary vendor 的 magic」那段话值得注意：厂商中立的真正价值不是「永远不迁移」，而是**保留迁移的可能性**，让你可以在产品力与自由度之间按阶段重新权衡。

## 展望

迁移到 Grafana Cloud 之后，ComplyAdvantage 成为 [Grafana SLO](https://grafana.com/products/cloud/slo/?pg=blog&plcmt=body-txt) 的早期采用者 —— 那是 Grafana Cloud 里的一个方案，让创建、管理与扩展服务等级目标、SLO 仪表盘和错误预算告警变得容易。「作为我们与 Grafana Labs 关系的一部分，能对他们正在开发的新项目与新产品提供反馈，这相当酷，」他说。

Wilson 说，公司也很高兴能与一家文化与自己组织相符的可观测性厂商合作。「看到我们现在处在一个真的很开心的位置，能以更接近伙伴关系的方式一起工作，这也很棒。」

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- ComplyAdvantage 每天处理 60 亿个 span，还不包括流经 Istio 的那些 —— 那是一个开源服务网格，用于在任何地方运行分布式、基于微服务的应用
- 公司约有 41 个 Kubernetes 集群、近 2,000 个节点，约 20% 的指标序列在 OpenTelemetry 里，其余在 Prometheus 里
- %3Aquality(90)%2F&w=3840&q=75)

**行文脉络**

- 可观测性背景
- 寻找解决方案
- 迁移到 Grafana Cloud
- 巨大的回报
- 展望

*（本段由正文结构与核心要点自动整理。）*
