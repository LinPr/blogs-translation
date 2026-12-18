# Grafana Beyla 1.0 发布：用 eBPF 实现零代码的应用遥测插桩

> 原文标题：Grafana Beyla 1.0 release: zero-code instrumentation for application telemetry using eBPF
> 原文链接：https://grafana.com/blog/grafana-beyla-1-0-release-zero-code-instrumentation-for-application-telemetry-using-ebpf/
> 发布日期：2023-11-15

---


## 核心要点

- 在描述 Beyla 1.0 的新主要特性之前，我们先回顾一下 Grafana Beyla 的基础知识
- 然而，缺少用户友好的 HTTP route 会让监控价值下降，这就是为什么我们在 Beyla 1.0 中引入启发式 route 装饰器
- %3Aquality(90)%2F&w=3840&q=75)
- 在 Beyla 1.0 中，你可以配置单个 Beyla 实例来监控许多不同应用，而且事实上它们可以是差异很大的一组应用
- 比如 /users/{id} 的 http.route 可能是 URL 路径 /users/123 与 /users/456 的一种表示

## 导读

在[推出 Grafana Beyla 公开预览版](https://grafana.com/blog/2023/09/13/grafana-beyla-open-source-ebpf-auto-instrumentation/?pg=grafana-beyla-1-0-release-zero-code-instrumentation-for-application-telemetry-using-ebpf&plcmt=in-text)仅仅两个月后，我们很兴奋在今天的 [ObservabilityCON 2023](https://grafana.com/blog/2023/11/14/observabilitycon-2023-announcements/?pg=grafana-beyla-1-0-release-zero-code-instrumentation-for-application-telemetry-using-ebpf&plcmt=in-text) 上宣布，随着 [Grafana Beyla 1.0](https://github.com/grafana/beyla) 的发布，这个开源项目正式 GA。（全文分 3 个小节展开。）

---

过去两个月我们努力稳定、压测并打磨这个开源 eBPF 自动插桩工具公开预览版中的特性。但我们也新增了几项值得注意的改进，今天就想展示一下。

在描述 Beyla 1.0 的新主要特性之前，我们先回顾一下 Grafana Beyla 的基础知识。

## Grafana Beyla 是什么？

[Grafana Beyla](https://grafana.com/oss/beyla-ebpf/?pg=blog&plcmt=body-txt) 是一个厂商无关的开源 eBPF 自动插桩工具，面向 OpenTelemetry 与 Prometheus 应用，让你轻松上手应用可观测性。我们用 eBPF 自动检查应用可执行文件与操作系统网络层，从而捕获 HTTP/S 与 gRPC 服务的关键应用可观测性事件。从这些捕获到的 eBPF 事件中，我们生成 OpenTelemetry span 与 Rate-Errors-Duration（RED）指标。

与大多数 eBPF 工具一样，全部数据捕获与插桩都在不对应用做任何修改的情况下发生。这意味着你可以不改变一行代码就快速给应用插桩。也不需要添加应用技术栈的插桩 agent 或插桩 SDK。你要做的只是在环境里部署 Beyla，就能立刻得到应用的遥测数据。

你仍然需要后端数据库来存储遥测数据，虽然我们希望你会选择我们的 Grafana 工具来存储 —— 比如用 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 存 trace、用 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 存指标 —— 但 Beyla 兼容 OpenTelemetry 与 Prometheus，因此你可以自由选择最适合自己栈的数据库后端。

## Grafana Beyla 1.0 有什么新东西？

### 多进程支持

首个 GA 版本最值得注意的特性是多进程支持。发布 Grafana Beyla 公开预览版时，我们要求应用服务与 Beyla 实例之间是一对一映射。这意味着你为每个被插桩的应用都需要一个独立部署的 Beyla 实例，作为「sidecar」。这在某些场景下可行，但也可能造成不必要的资源消耗，在微服务环境里尤其如此。

%3Aquality(90)%2F&w=3840&q=75)

在 Beyla 1.0 中，你可以配置单个 Beyla 实例来监控许多不同应用，而且事实上它们可以是差异很大的一组应用。这些应用用什么编程语言编写没有限制；单个 Beyla 实例可以监控用 Go、C++、Rust、Python 等语言编写的应用。

为支持这一点，我们引入了一种强大的新方式来表述你想监控集群中的哪些应用，并提供了丰富的对可执行文件名与端口范围的模式匹配选项。配置文件中新的 `discovery` 段让你定义想要插桩的服务，例如：


```
discovery:
    services:
        - namespace: user-management
          name: signup-service
          exe_path_regexp: node
        - namespace: payment-processing
          name: card-service
          open_ports: 8080-8090
        - namespace: user-management
          exe_path_regexp: ((rust-service)|(go-service)|(python))
```

由于 Beyla 现在支持多进程，如果你在用 Kubernetes，可以轻松地把 Beyla 部署为 DaemonSet。这消除了「sidecar」部署带来的大部分资源消耗增长，也大幅简化了 Kubernetes 部署。（换言之，部署 Beyla 时不再需要重启你的服务。）

这一方向上另一个较小的补充是：Beyla 现在能检测它所插桩应用的编程语言。公开预览版能检测应用是否用 Go 编写，现在我们把语言检测扩展到 Rust、Node.js、Java、Python、.NET 与 Ruby。检测到的编程语言随后会作为 trace resource 属性的一部分设置，以便应用可观测性方案能为终端用户正确展示这一信息。

### 启发式 HTTP 路径装饰器

监控方案的一个持续顾虑始终是成本。收集/存储全部应用指标要花多少钱？检索这些信息要消耗多少计算资源？讨论成本监控时人们常提到的一个具体话题是「基数爆炸（cardinality explosion）」。某些被采集的指标信息可能具有高基数，比如 HTTP URL 路径，这会严重推高监控方案的成本，既影响存储也影响检索效率。

为对抗指标存储方案中的基数爆炸，OpenTelemetry 为某些属性定义了两个独立表示 —— 高基数版与低基数版。例如对 HTTP URL 路径，低基数版名为 `http.route`，通常是原始 URL 路径的衍生物，其中高基数的 URL 路径片段被移除。比如 `/users/{id}` 的 `http.route` 可能是 URL 路径 `/users/123` 与 `/users/456` 的一种表示。

各种 OpenTelemetry 语言专用插桩对「把 URL 路径转换为低基数 route」的处理方式不同。有些从应用中的可用元数据推断；有些在无法推断时使用星号（\*）；还有些干脆使用原始 URL 路径。

默认情况下 Beyla 会用星号（\*）作为低基数 HTTP route，这在控制成本方面是安全的选择。然而，缺少用户友好的 HTTP route 会让监控价值下降，这就是为什么我们在 Beyla 1.0 中引入启发式 route 装饰器。这个新的 route 装饰器可以自动把高基数 URL 路径转成低基数 route，无需大量用户配置。启发式 route 装饰器有一个专用分类器，能够检测某个 URL 片段是否很可能是 ID，或是具有监控意义的路由组成部分。

例如，下面这两个 Google Docs 风格的 URL 路径：

`document/d/CfMkAGbE_aivhFydEpaRafPuGWbmHfG/edit (no numbers in the ID)` `document/d/C2fMkAGb3E_aivhFyd5EpaRafP123uGWbmHfG/edit`

会被自动转换为低基数 route：

`document/d/*/edit`

你可以通过修改 URL route 装饰器段的 unmatched 模式来启用这个新的 route 装饰器。例如：


```
routes:
    patterns:
        - /users/{id}
    ignored_patterns:
        - /metrics
        - /health
    unmatched: heuristic
```

### 内建对 Grafana Cloud 的支持

虽然 Beyla 厂商无关，但我们让上手 Grafana Cloud 变得非常容易。我们加入了新的易用选项，用于把遥测数据直接推送到你的 Grafana Cloud OTLP 端点。

给定 zone、instance ID 与 API token，遥测数据就可以直接发送到 Grafana Cloud，无需 agent 或 collector 参与。这些值可通过环境变量 `GRAFANA_CLOUD_ZONE`、`GRAFANA_CLOUD_INSTANCE_ID` 与 `GRAFANA_CLOUD_API_KEY` 设置。

例如：

`export GRAFANA_CLOUD_ZONE=prod-us-east-0` `export GRAFANA_CLOUD_INSTANCE_ID=123456` `export GRAFANA_CLOUD_API_KEY=a-secret-token`

关于如何获取这些值的细节，请参考[使用 OpenTelemetry Protocol 发送数据](https://grafana.com/docs/grafana-cloud/send-data/otlp/send-data-otlp/?pg=blog&plcmt=body-txt)。

## Grafana Beyla 1.0 之后：分布式 trace

我们预计在 GA 发布后不久会带来许多新特性，从小幅可用性改进到大型工程，比如支持监控 HTTP 与 gRPC 之外的其他协议。

马上进入我们视野的一件事是分布式 trace。目前 Beyla 只能产生单 span 的 trace，与分布式 trace 相比用途有限。Beyla 产生的 span 可用于 Grafana Tempo 与 OpenTelemetry Collector 中的「span metrics processor」与「service graph processor」。

Beyla 开箱即与 [Grafana Cloud 的 Application Observability 方案](https://grafana.com/blog/2023/11/14/announcing-application-observability-in-grafana-cloud-with-native-support-for-opentelemetry-and-prometheus/?pg=grafana-beyla-1-0-release-zero-code-instrumentation-for-application-telemetry-using-ebpf&plcmt=in-text)配合，后者基于 Grafana Tempo 的 span metrics。然而，Beyla 产生的这些 trace span 还不是完整的追踪方案。我们会从入站服务调用继承 trace ID，但还不会把 trace ID 传播到出站调用，所以你在所选追踪产品里只能看到部分 trace。

我们已经有了针对 Go 应用的分布式 trace 原型，但想看看在其他编程语言上能做到什么程度。在某些语言技术中，自动把入站请求的 trace 上下文传播到出站调用可能很有挑战，在某些响应式编程框架里甚至完全不可能。不过我们愿意全都试一试，如果能解决其中一些挑战，那将是令人振奋的事。

下图对比单进程与多进程两种部署模型：

```
  Beyla 公开预览版：1 个应用 ↔ 1 个 Beyla（sidecar）
  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐
  │ Pod: signup   │  │ Pod: cart     │  │ Pod: payment  │
  │ ┌───────────┐ │  │ ┌───────────┐ │  │ ┌───────────┐ │
  │ │  应用      │ │  │ │  应用      │ │  │ │  应用      │ │
  │ ├───────────┤ │  │ ├───────────┤ │  │ ├───────────┤ │
  │ │  Beyla    │ │  │ │  Beyla    │ │  │ │  Beyla    │ │
  │ └───────────┘ │  │ └───────────┘ │  │ └───────────┘ │
  └───────────────┘  └───────────────┘  └───────────────┘
  资源开销 ×N，部署 Beyla 需重启服务

  Beyla 1.0：1 个 Beyla 监控多进程（DaemonSet）
  ┌───────────────────────────────────────────────────────┐
  │  Node                                                 │
  │  ┌───────────────┐ ┌───────────────┐ ┌─────────────┐  │
  │  │ signup (node) │ │ cart (rust)   │ │ pay (python)│  │
  │  └───────┬───────┘ └───────┬───────┘ └──────┬──────┘  │
  │          └─────────────────┼────────────────┘         │
  │                            ▼                          │
  │              ┌──────────────────────────┐             │
  │              │  Beyla（每节点一个）      │             │
  │              │  discovery 段按 namespace│             │
  │              │  / exe 正则 / 端口匹配    │             │
  │              └────────────┬─────────────┘             │
  └───────────────────────────┼───────────────────────────┘
                              │ OTLP
                              ▼
                   Tempo（trace）+ Mimir（RED 指标）
```

onboarding 的复杂度从「每个工作负载一次」变成「每个节点一次」，这是 DaemonSet 模型的核心收益。

> 💡 **译注**：eBPF 之所以能做到零代码插桩，是因为它把观测点挂在内核的网络系统调用与 socket 层（如 `tcp_sendmsg` / `tcp_recvmsg`），而非注入到应用进程的内部逻辑里。代价也正源于此：内核层能看到协议与部分负载（如 HTTP 头、gRPC method），但看不到业务语义，也无法在出站调用时把 trace 上下文写进应用头部 —— 这正是 Beyla 目前只能产出单 span trace 的根本原因。

*想了解更多，你可以在 [GitHub 上找到 Grafana Beyla](https://github.com/grafana/beyla)，并查看我们的 [Grafana Beyla 文档](https://grafana.com/docs/beyla/latest/?pg=blog&plcmt=body-txt)，其中包含[在 Kubernetes 中部署 Beyla](https://grafana.com/docs/beyla/v1.0.x/setup/kubernetes/?pg=blog&plcmt=body-txt) 的指南等等。*

---

## 总结

**关键结论**

- 在描述 Beyla 1.0 的新主要特性之前，我们先回顾一下 Grafana Beyla 的基础知识
- 然而，缺少用户友好的 HTTP route 会让监控价值下降，这就是为什么我们在 Beyla 1.0 中引入启发式 route 装饰器
- %3Aquality(90)%2F&w=3840&q=75)

**行文脉络**

- Grafana Beyla 是什么？
- Grafana Beyla 1.0 有什么新东西？
- Grafana Beyla 1.0 之后：分布式 trace

*（本段由正文结构与核心要点自动整理。）*
