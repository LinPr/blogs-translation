# VictoriaMetrics Cloud：2025 年第一季度有什么新东西？

> 原文标题：VictoriaMetrics Cloud: What's New in Q1 2025?
> 原文链接：https://victoriametrics.com/blog/q1-2025-whats-new-victoriametrics-cloud/
> 发布日期：2025-04-25

---


## 核心要点

- 2025 年第一季度 VictoriaMetrics Cloud 带来了许多令人兴奋的更新
- 用户现在可以通过 IPv6 发送或访问 VictoriaMetrics 数据，包括 UI
- PrivateLink 自动化： 目前作为按需附加功能提供（见 FAQ），很快会完整集成到 UI 中
- 更多关于未使用指标的洞察： 帮用户优化存储并降低成本
- 为了提升易用性，我们还重新设计了界面，把组织相关设置与部署管理清晰分开

## 导读

时间过得真快，转眼已是四月！2025 年第一季度 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 带来了许多令人兴奋的更新。如果你参加了我们最近的[季度线上见面会](https://www.youtube.com/watch?v=33z8e6ZEeWk)，可能已经看到这些公告，以及 VictoriaMetrics 全家桶的其他改进。（全文分 6 个小节展开。）

---

本文我们来细看 VictoriaMetrics Cloud 的新东西：为更好协作而重构的 **Organizations** 功能、无缝的 [**OpenTelemetry**](https://opentelemetry.io/) 集成、强大的新 **Explore** 标签页、用于增强自动化与控制的新 **API 端点**，以及大量基于你们宝贵反馈的改进。开始吧！

别忘了今天就[注册 VictoriaMetrics Cloud](https://console.victoriametrics.cloud/signUp) 免费试用。

## Organizations：高效协作

呼声最高的功能之一来了！用户现在可以在 VictoriaMetrics Cloud 中创建和管理 **Organizations**。这意味着你可以邀请协作者、分配特定角色与权限，并以结构化的访问模型组织部署。这让团队协作、访问控制和可观测性协作的扩展都更容易。

[](https://victoriametrics.com/blog/q1-2025-whats-new-victoriametrics-cloud/organizations.webp)新的 Organizations 布局

为了提升易用性，我们还重新设计了界面，把**组织相关设置**与**部署管理**清晰分开。新布局让你在监控环境中导航更直观。

## OpenTelemetry 集成：前所未有地简单

VictoriaMetrics 长期支持 [OpenTelemetry](https://docs.victoriametrics.com/victoriametrics/#sending-data-via-opentelemetry)，现在我们让它更容易集成！与所有 VictoriaMetrics Cloud 用例一样，你只需选一个 **endpoint** 和一个 **Bearer Token**（用于授权），就可以开始发送 OpenTelemetry 指标了。

不过，我们这些靠从 Stack Overflow 复制粘贴长大的人（而不是靠 *ChatGPT*），真的很喜欢拿到能直接上手的代码片段，然后（也许某天）再去读文档。所以在 VictoriaMetrics Cloud 里打开[集成页面](https://console.victoriametrics.cloud/integrations/opentelemetry)，我们会一步步引导你。只要选好 `deployment` 和 `Access Token`，剩下的活儿我们全包。

[](https://victoriametrics.com/blog/q1-2025-whats-new-victoriametrics-cloud/OpenTelemetryHelm.svg)基础的 OpenTelemetry Helm Chart 集成

下面是一个以 deployment 模式运行、通过 Helm Chart 安装的 OpenTelemetry Collector 基础配置示例。它会抓取 Kubernetes 指标（用上了强大的 [Cluster Metrics Preset](https://opentelemetry.io/docs/platforms/kubernetes/helm/collector/#cluster-metrics-preset)），并发送到 VictoriaMetrics Cloud 实例。这个片段里 Bearer Token 与 endpoint 都只是示例（原因显而易见）。

Tip！

VictoriaMetrics Cloud 还通过 OpenTelemetry Operator 提供无缝的集成示例与指导。

### 从 OpenTelemetry Collector 推送指标（Helm Chart）

```
mode: deployment
presets:
  # Enables K8s cluster receiver
  clusterMetrics:
    enabled: true

config:
  extensions:
    # We are using the token directly, but a filename may
    # also be provided.
    # Used to authenticate with VictoriaMetrics Cloud,
    # and needs to be included in the otlp exporter
    bearertokenauth:
      scheme: "Bearer"
      token: v3ry-c0mpl1c4t3D-4nd-s3cure-t0k3n
    # ...other extensions go here.

  receivers:
    otlp:
      protocols:
        grpc:
          endpoint: 0.0.0.0:4317
        http:
          endpoint: 0.0.0.0:4318
    # ...other receivers go here.

  exporters:
    debug: {}
    # Here we define the VictoriaMetrics Cloud endpoint
    # with auth included.
    otlphttp/cloud:
      compression: gzip
      encoding: proto
      endpoint: https://example.com/opentelemetry
      auth:
        authenticator: bearertokenauth
    # ...other exporters go here

  service:
    extensions: [bearertokenauth, health_check]
    pipelines:
      # Basic pipeline to collect metrics and send
      # them to VictoriaMetrics Cloud.
      metrics:
        receivers: [otlp]
        processors: []
        exporters: [otlphttp/cloud]
      # ...more pipelines go here.

image:
  repository: "otel/opentelemetry-collector-contrib"
```

## 扩展的 VictoriaMetrics Cloud API

对于想**自动化工作流**的用户，我们引入了若干新 API 端点，让你可以用程序管理云资源。完整文档见 [Swagger 格式](https://console.victoriametrics.cloud/api-docs)，或查看[这里的详细指南](https://docs.victoriametrics.com/victoriametrics-cloud/api/)。

[](https://victoriametrics.com/blog/q1-2025-whats-new-victoriametrics-cloud/api.webp)VictoriaMetrics Cloud 新增的 API

新端点包括访问通用基础设施数据，例如支持的云厂商、区域和实例类型。你还可以执行部署操作（列出、创建、更新、删除部署），并完整管理访问令牌，包括按需显示密钥和吊销令牌。

## Explore 标签页：可视化并分析你的指标

我们引入了由 VictoriaMetrics UI 驱动的全新 **Explore** 标签页！该功能帮用户轻松查看数据、构建查询并获得洞察。借此我们把部署管理活动与观察自己的数据完全分开。

你知道吗……

VictoriaMetrics UI 可以在 <https://play.victoriametrics.com/> 用示例数据试用。

如果你好奇在 **Explore** 表里能做什么，下面列出包含的功能：

### **查询你自己的指标**

`Query` 区块让你以多种形式可视化指标：图、表或 JSON。你可以**同时运行多个查询**、**美化（prettify）**查询以提高可读性、用**自动补全**加速工作流，并**追踪查询**以更深入理解执行行为。

### **探索有价值的洞察**

在 `Insights` 区块，你会找到**按 job 与 instance** 探索 Prometheus 指标的工具。你也可以查看 time series 的**基数（cardinality）**，帮助**优化资源使用与成本**。此外，你还能发现**最常使用和最重的查询**。

即将推出！

我们正在把 **Unused Metrics** 功能带到 VictoriaMetrics Cloud。它会识别从未被查询过的指标，让你缩减存储占用与成本。敬请期待！

### **分析、调试与学习**

对进阶用户，`Tools` 区块提供了用于分析查询性能的内置工具。**query analyzer** 会拆解执行细节，而我们在 MetricsQL 中的 **WITH** 模板功能让构建复杂查询更简单。你还能找到逐步讲解的**调试指标 relabeling** 示例，让可观测性里最吓人的部分也变得平易近人（甚至有趣！）。

[](https://victoriametrics.com/blog/q1-2025-whats-new-victoriametrics-cloud/get_started_preview.webp)在 VictoriaMetrics Cloud 中探索指标

## 其他改进

### **终止部署的体验改进**

我们改进了对已终止部署的处理，并始终在用户的第三方计费账户出问题时通知他们。请放心，我们会在删除任何安装前做备份，并在计费问题解决后让你能轻松重新部署。

### **IPv6 支持**

用户现在可以通过 IPv6 发送或访问 VictoriaMetrics 数据，包括 UI。

### **文档增强**

我们持续增强文档！在全面重构进行中，先看看这些更新：

- [Cloud 入门指南](https://docs.victoriametrics.com/victoriametrics-cloud/get-started/overview/)
- [账户管理文档](https://docs.victoriametrics.com/victoriametrics-cloud/account-management/)
- [全新 Cloud FAQ](https://docs.victoriametrics.com/victoriametrics-cloud/cloud-faq/)

## 接下来是什么？

我们持续增强 VictoriaMetrics Cloud，这里剧透一些即将到来的内容：

- **VictoriaLogs 即将登陆 VictoriaMetrics Cloud：** 那个大家都在讨论的、全新且快速的日志管理方案。别忘了用 <https://play-vmlogs.victoriametrics.com/> 的示例数据试用它！读读它[如何超越其他方案](https://jsonbench.com/)，或[它与其他日志数据库](https://itnext.io/why-victorialogs-is-a-better-alternative-to-grafana-loki-7e941567c4d5)（如 Loki 或 ElasticSearch）的对比。
- **PrivateLink 自动化：** 目前作为按需附加功能提供（[见 FAQ](https://docs.victoriametrics.com/victoriametrics-cloud/cloud-faq/#does-victoriametrics-cloud-support-vpc-endpoints-for-secure-communication)），很快会完整集成到 UI 中。
- **更多关于未使用指标的洞察：** 帮用户优化存储并降低成本。
- **多租户与访问控制：** 在今年年底之前，我们还会增强基于租户的过滤与访问控制。这会带来 UI 与 API 的双重改进，让不同租户能安全地读写特定数据子集，从而扩展多租户可观测性的用例范围与访问边界。

感谢阅读，感谢你成为 VictoriaMetrics 社区的一员。一如既往，你的意见塑造着我们产品的未来。

想亲自体验这些最新改进？[注册 VictoriaMetrics Cloud](https://console.victoriametrics.cloud/signUp)，今天就试试！

下图概括本季度更新在产品中的位置：

```
                       VictoriaMetrics Cloud
  ┌──────────────────────────────────────────────────────────────────┐
  │  协作层                                                          │
  │  ┌────────────────────┐   Organizations / 角色 / 权限           │
  │  │ 组织设置            │   邀请成员、结构化访问模型                │
  │  └────────────────────┘                                          │
  │                                                                  │
  │  数据接入层                                                      │
  │  ┌────────────────────┐   OTLP (gRPC 4317 / HTTP 4318)          │
  │  │ endpoint + Token   │◀── Helm Chart / OpenTelemetry Operator    │
  │  └────────────────────┘    Cluster Metrics Preset → 抓 K8s 指标  │
  │                                                                  │
  │  数据观察层                                                      │
  │  ┌────────────────────┐   Query：多查询 / prettify / 追踪        │
  │  │ Explore 标签页      │   Insights：按 job/instance、基数      │
  │  │ (VictoriaMetrics UI)│   Tools：query analyzer、WITH 模板      │
  │  └────────────────────┘                                          │
  │                                                                  │
  │  自动化层                                                        │
  │  ┌────────────────────┐   云厂商/区域/实例类型、部署 CRUD、      │
  │  │ Cloud API (Swagger)│   access token 管理（显示/吊销）          │
  │  └────────────────────┘                                          │
  └──────────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：文中提到的 `bearertokenauth` 是 OpenTelemetry Collector 的认证扩展（extension），它把 token 注入到 exporter 的请求头里；`otlphttp/cloud` 则是 OTLP over HTTP 的 exporter，`encoding: proto` 表示用 protobuf 而非 JSON 编码，`compression: gzip` 减少带宽。整套链路是：receiver 收 OTLP → pipeline 处理 → exporter 带着 Bearer Token 发到 VictoriaMetrics Cloud 的 `/opentelemetry` 端点。这正是 OTel Collector「receiver → processor → exporter」三段式 pipeline 的典型形态。

- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [cloud](https://victoriametrics.com/blog/tags/cloud/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [observability](https://victoriametrics.com/blog/tags/observability/)
- [opentelemetry](https://victoriametrics.com/blog/tags/opentelemetry/)
- [roadmap](https://victoriametrics.com/blog/tags/roadmap/)

---

## 总结

**关键结论**

- 2025 年第一季度 VictoriaMetrics Cloud 带来了许多令人兴奋的更新
- 用户现在可以通过 IPv6 发送或访问 VictoriaMetrics 数据，包括 UI
- PrivateLink 自动化： 目前作为按需附加功能提供（见 FAQ），很快会完整集成到 UI 中

**行文脉络**

- Organizations：高效协作
- OpenTelemetry 集成：前所未有地简单
- 扩展的 VictoriaMetrics Cloud API
- Explore 标签页：可视化并分析你的指标
- 其他改进
- 接下来是什么？

*（本段由正文结构与核心要点自动整理。）*
