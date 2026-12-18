# 如何用 Beyla、eBPF 和 OpenTelemetry 监控你的 homelab

> 原文标题：How to monitor your homelab with Beyla, eBPF, and OpenTelemetry
> 原文链接：https://grafana.com/blog/how-to-monitor-your-homelab-with-beyla-ebpf-and-opentelemetry/
> 发布日期：2025-08-22

---


## 核心要点

- 「如果你突然有 20 个应用，然后跟工程师说『现在你们得把每个都手动插桩』，他们大概会一起请假去度假
- 所以 Beyla 给你的就是：一条命令，你就走完了 80% 的路
- 此外，原生插桩支持用额外的业务上下文扩展 traces，并能提供模板化 SQL 查询的完整细节
- Beyla 是基于 eBPF 的开源零代码插桩工具，能为任何 Linux 应用提供应用与网络可观测性
- 因为它允许小巧、安全的程序在 Linux 内核里运行而不带来崩溃或不稳定的风险，Beyla 得以直接在内核层面观测应用与网络活动

## 导读

Goutham Veeramachaneni 把他的 homelab 当作试验场。（全文分 4 个小节展开。）

---

作为 Grafana Labs 的资深工程师兼产品经理，他搭建这个 homelab，是为了能部署生产环境里用的同一套工具、面对同样的可观测性难题，最终让监控变得更可选择、更容易上手。但他很快就发现，自托管服务的世界相当混乱——metrics 碎片化、技术栈五花八门、监控方式各行其是。

「在传统的爱好者场景里，大多数应用根本没有 metrics，」Veeramachaneni 说。「即使有些应用有 metrics，应用之间也毫无一致性。……我得为每一个不同的应用准备一套告警和 dashboard，这实在太难维护了。」

就连他自己的项目——一个[自制的好书追踪器](https://thoughts.gouthamve.dev/books)和一个私有 microblog——想用 OpenTelemetry 插桩，都需要大量且极易出错的手工工作。这正是 [Grafana Beyla](https://grafana.com/oss/beyla-ebpf/?pg=blog&plcmt=body-txt) 发挥作用的地方。

Beyla 是基于 eBPF 的开源零代码插桩工具，能为任何 Linux 应用提供应用与网络可观测性。它的部署也很简单，无论是在 homelab 还是在生产 Kubernetes 集群里。

Veeramachaneni 与 Grafana Labs 首席软件工程师 Nikola Grcevski 在近期的 [GrafanaCON 2025 演讲](https://grafana.com/events/grafanacon/2025/homelab-observability-with-ebpf-and-opentelemetry/?pg=blog&plcmt=body-txt)中，分享了 Beyla、eBPF 与 OpenTelemetry 如何结合起来，让 homelab 的可观测性变得轻松。

[![视频](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fimg.youtube.com%2Fvi%2FW6_wWrfvRIg%2Fmaxresdefault.jpg&w=1024&q=75)](https://grafana.com/events/grafanacon/2025/homelab-observability-with-ebpf-and-opentelemetry/?pg=blog&plcmt=body-txt)

> **注意**：就在 Veeramachaneni 与 Grcevski 做这场分享的同一周，Grafana Labs 宣布把 Beyla [捐赠给](https://github.com/open-telemetry/community/issues/2406) OpenTelemetry 项目，并按其提案提交了[初始代码](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/pull/15)，新项目名为 OpenTelemetry eBPF Instrumentation。Beyla 将继续作为 Grafana Labs 对上游 OpenTelemetry eBPF Instrumentation 的发行版存在。

## 为什么是 Beyla 和 eBPF？

作为 Beyla 的维护者，Grcevski 的目标是解决可观测性工具中长期存在的空白：为那些遗留服务、第三方服务，或干脆被人遗忘的服务做插桩——在这些场景下，改代码或部署传统 agent 都不现实。

eBPF 被证明是关键的一环。因为它允许小巧、安全的程序在 Linux 内核里运行而不带来崩溃或不稳定的风险，Beyla 得以直接在内核层面观测应用与网络活动。这让 Beyla 能从任何应用采集强大的可观测性数据，突破了传统插桩工具的限制。它也支撑 Beyla 开创了一类新的自动插桩——不关心框架，也不关心二进制文件。

「借助这项技术，我们可以接入应用栈的任何一个层面，抽取其中的信号，然后把它们变成遥测数据，」Grcevski 说。「我们把它们转成 OpenTelemetry 格式，也可以直接导出到 [Prometheus](https://grafana.com/docs/grafana/latest/getting-started/get-started-grafana-prometheus/?pg=blog&plcmt=body-txt)。魔法就是这样发生的。」

## 简单部署，一致的监控

对 Veeramachaneni 的 homelab 来说，Beyla 带来了变革性的改变。把它以 DaemonSet 形式跑在他的各个 Kubernetes 节点上之后，他就能采集到一致的、符合 OpenTelemetry 规范的 rate、error、duration（RED）metrics 与分布式 traces——即使是被监控的应用本身没有插桩、是现成的第三方软件。Beyla 能从 HTTP 与 Redis 协议中抽取遥测数据的能力尤其有价值，因为太多现代应用都在用它们。

这种做法还让 Beyla 能以与运行时无关的方式采集遥测数据，收集 Kubernetes labels、zone 信息等重要元数据，用于自动关联与排障。

「你能得到完整的分布式追踪，」Veeramachaneni 说。「这些全都来自 Beyla，我觉得这真的很酷。」

![一个分布式追踪界面截图，时间轴上有多条不同颜色的条形，表示不同进程及其耗时](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F2894x1452%2Ff135faac5b%2Fhomelab-distributed-tracing.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

*演讲中的分布式追踪演示截图。*

部署 Beyla 大体上直接、无痛，他说。只需执行一次简单的 Helm 安装，就能开箱获得跨多种语言所需的全部功能。（在特定硬件上可能有例外；比如 Raspberry Pi 设备在部署前需要重新编译 Linux 内核。）

## Beyla 与原生插桩的对比

虽然 Beyla 能带来快速、广谱的遥测能力，但其中也有细微差别与取舍。Beyla 几乎无需改动代码就能看到并关联协议层面的流量，但它提供的遥测数据不如源码级原生插桩那样上下文丰富。

此外，原生插桩支持用额外的业务上下文扩展 traces，并能提供模板化 SQL 查询的完整细节。而 Beyla 出于安全原因，会有意避免暴露完整的 SQL 查询以及其他可能敏感的数据。

Beyla 还需要一些协议与语言层面的适配；它对部分语言（想想 Go 的 goroutine 或 Node.js 的异步事件循环）会自动处理边界情况，但其他平台可能需要小幅调整。正因如此，Veeramachaneni 说，最好把 Beyla 看作迈向完整插桩旅程的一个「快速起步」。

「我花了几个小时才手动为一个非常简单的 Go 应用做完插桩，」他说。「如果你突然有 20 个应用，然后跟工程师说『现在你们得把每个都手动插桩』，他们大概会一起请假去度假。所以 Beyla 给你的就是：一条命令，你就走完了 80% 的路。然后你可以把工程精力用来说：『其实这两个应用才是最重要的，我们把它们好好地手动插桩吧。』」

## 人人可用的可观测性

同样的可观测性基本原则在哪里都适用——从 homelab 里几台自托管服务，到生产环境里成千上万个被编排的容器。但在这么多语言之间安装、配置与维护插桩——甚至是那些没有源码的二进制文件——一直都令人望而生畏。

通过把 eBPF 由内核对外的触达能力与 OpenTelemetry 的标准结合起来，Beyla 消除了这道门槛，让一致的、强大的洞察对每个人都可用。对 Veeramachaneni 与 Grcevski 来说，这就是可观测性的未来。

「我们是为社区构建它的，」Grcevski 说。「我们是为所有人构建它，让大家都能试试。」

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

下图示意 Beyla 从内核态采集信号、再转成标准遥测的整体路径：

```
   ┌───────────────────── 用户态 ─────────────────────┐
   │  ┌──────────┐  ┌──────────┐  ┌──────────────┐   │
   │  │Go 微服务  │  │Node.js 应用│  │现成第三方二进制│   │
   │  │(无插桩)   │  │(无插桩)   │  │(无源码)      │   │
   │  └────┬─────┘  └────┬─────┘  └──────┬───────┘   │
   │       └─────────────┴───────────────┘           │
   │                     │ HTTP / Redis 流量          │
   └─────────────────────┼───────────────────────────┘
                         ▼
   ┌─────────────────── 内核态 ───────────────────────┐
   │            eBPF 探针（socket / syscall 层）        │
   │   抓请求、抓响应、抓耗时、抓协议元数据，不改代码     │
   └─────────────────────┬───────────────────────────┘
                         ▼
              ┌──────────────────────┐
              │  Beyla（DaemonSet）  │
              │  → RED metrics       │
              │  → 分布式 traces     │
              │  → 自动补 K8s 元数据  │
              └──────────┬───────────┘
                         ▼
           OTLP / Prometheus  ──▶  Grafana（Mimir/Tempo）
```

关键点：探针在内核态，所以「无插桩」的应用也能产出 RED metrics 与 traces；但业务语义只有改代码才能拿到。

> 💡 **译注**：**"零代码插桩"这个说法要理解得精确一点，否则容易误判 Beyla 的能力边界**。Beyla 看的是**网络协议层面的进出**——它 hook 的是 socket / syscall，所以它知道"有一个 HTTP GET 打到 /api/book/1，耗时 12ms，返回 200"，也知道"这里有一次 Redis 调用"。但它**不知道**你的函数叫 `getBookFromDatabase`，不知道参数 `bookId` 是几，不知道这次请求属于哪个业务租户。**这就是文中"上下文丰富程度不如原生插桩"的实际含义**，也是它需要"自动补 Kubernetes labels / zone 信息"的原因——既然拿不到业务上下文，就退一步把**基础设施上下文**挂上去，至少能按命名空间、节点、可用区聚合。**实践含义**：Beyla 特别适合做"覆盖面"（把所有服务先纳入观测），原生插桩适合做"深度"（重点服务加上业务属性）。文中 80/20 的说法正是这个意思。

> 💡 **译注**：**"Beyla 有意不暴露完整 SQL 查询"这条安全设计，值得单独注意，因为它和很多人的直觉相反**。直觉上我们会觉得"抓到 SQL 越多越好排障"，但 eBPF 是在**内核层**抓数据的——它抓到的是**明文**。如果你的查询里带 `WHERE email = 'someone@example.com'` 或 `INSERT INTO users VALUES (...密码哈希...)`，那这条 SQL 被送进遥测后端，就等于**把 PII 复制了一份到日志系统里**。日志系统的访问控制通常比数据库宽松得多，保留期又长。所以 Beyla 的选择是：**只给模板化的语句结构，不给参数值**。这个取舍意味着，如果你的排障真的需要看具体 SQL 参数，那只能走原生插桩（你自己控制脱敏），或者配数据库层的 query log——**别指望一个内核层工具帮你做数据脱敏**。

> 💡 **译注**：**"Raspberry Pi 需要重新编译内核"这句括号里的话，是全文最容易被忽略、但实际最容易踩的坑**。原因在于 eBPF 依赖内核暴露的 **BTF（BPF Type Format）** 信息以及特定的 tracepoint/kprobe 支持。主流发行版（Ubuntu、Debian、RHEL）的内核都打包了这些，但**树莓派官方内核为了精简，默认关闭了一些 eBPF 相关选项**。所以你在 homelab 里拿一台 Pi 试 Beyla，很可能直接失败。这也提示了一个更普遍的经验：**eBPF 类工具的第一个故障原因永远是"内核不支持"，而不是工具本身有问题**。部署前先确认内核版本（≥ 5.8 比较稳）、BTF 是否可用（`ls /sys/kernel/btf/vmlinux`）、以及是否在容器/虚拟机里（嵌套环境下 eBPF 权限往往受限）。

> 💡 **译注**：**文首那个"注意"框里的捐赠消息，其实比文章主题更重要，值得读两遍**。Beyla 被捐赠给 OpenTelemetry，成为 **OpenTelemetry eBPF Instrumentation** 项目，而 Beyla 保留为 Grafana Labs 的发行版。**这对使用者的实际影响有三层**：第一，**供应商中立性**——插桩层从此不再绑定 Grafana，你可以用 OTel 的标准 pipeline 把数据发到任何后端；第二，**生态收敛**——eBPF 自动插桩这个方向原本有好几个各自为战的方案（Beyla、Pixie、Coroot、ODIGOS 等），标准化意味着不必每家都试一遍；第三，**风险转移**——项目治理从单一公司转到基金会，长期存续性更好。**所以如果你正在做技术选型，"它是 OTel 官方项目"这个理由，现在比"它功能强"更有分量**。

> 💡 **译注**：**homelab 这个场景在这篇文章里不只是情怀，它其实是个很好的"监控一致性"论证**。生产环境里你通常只有一种技术栈（公司标准化的），所以"每个应用都要单独配 dashboard 和告警"这个痛点不明显。homelab 恰恰相反——你会有 Go 写的、Python 写的、还有一堆 Docker Hub 上拉下来直接跑的现成镜像。**这种异构性是生产环境的放大版**，所以它暴露的问题更真实：**监控的成本不在采集，而在"每个新服务都要重新设计一套 dashboard 和告警"的人力**。Beyla 的价值因此不在"省了插桩的活"，而在**"让所有服务都用同一套 RED 指标，于是同一套 dashboard 模板和告警规则可以复用"**——这才是它把 homelab 从"混乱"变成"可管理"的真正机制。

---

## 总结

**关键结论**

- 「如果你突然有 20 个应用，然后跟工程师说『现在你们得把每个都手动插桩』，他们大概会一起请假去度假
- 所以 Beyla 给你的就是：一条命令，你就走完了 80% 的路
- 此外，原生插桩支持用额外的业务上下文扩展 traces，并能提供模板化 SQL 查询的完整细节

**行文脉络**

- 为什么是 Beyla 和 eBPF？
- 简单部署，一致的监控
- Beyla 与原生插桩的对比
- 人人可用的可观测性

*（本段由正文结构与核心要点自动整理。）*
