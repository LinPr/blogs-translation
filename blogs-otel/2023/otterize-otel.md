# 为 Otterize network mapper 添加 OpenTelemetry 支持

> 原文标题：Adding OpenTelemetry support to the Otterize network mapper
> 原文链接：<https://opentelemetry.io/blog/2023/otterize-otel/>
> 发布日期：2023 年

---

## 核心要点

- Otterize 是一个自动化工作负载身份和访问管理（IAM）的开源项目集合，用于实现零信任架构
- 该工具特点是零配置部署、资源占用低、所需权限最小化
- 渐进式采用：先了解架构，再决定是否深度集成
- 其他支持 OTLP 协议的可观测性后端
- 零配置部署：无需修改应用代码或配置
- 轻量级：资源占用低，适合生产环境长期运行

## 导读

<a role="button" href="/blog/2023/integrations/" class="ot-integration-badge" title="Click to learn more" data-bs-toggle="tooltip" data-bs-title="Click to learn more"> <span class="ot-integration-badge__text">OTel integration!</span> <span class="ot-integration-badge__info"> <i class="fa-solid fa-circle-info"></i> </span> </a>（全文分 1 个小节展开。）

---

<a role="button"
  href="/blog/2023/integrations/"
  class="ot-integration-badge"
  title="Click to learn more"
  data-bs-toggle="tooltip" data-bs-title="Click to learn more">
  <span class="ot-integration-badge__text">OTel integration!</span>
  <span class="ot-integration-badge__info">
    <i class="fa-solid fa-circle-info"></i>
  </span>
</a>


## 一个顺理成章的集成：为 Otterize network mapper 添加 OpenTelemetry 支持

[Otterize](https://otterize.com/) 为零信任架构自动化工作负载的身份与访问管理（IAM），通过一系列[开源项目](https://github.com/otterize)自动生成 Kubernetes 网络策略、Istio 策略、AWS IAM 策略等。为实现这种自动化，Otterize 构建了 [network mapper](https://github.com/otterize/network-mapper)。

Otterize network mapper 是一个独立的 Kubernetes 工具，能够构建基础设施的实时网络拓扑图，并可以将其可视化为图片文件、在 Otterize Cloud 上以交互式图形展示，或导出为 ClientIntents——一种自定义 Kubernetes 资源，用于描述每个工作负载所需的访问权限，即它们的"意图"。它被设计为零配置部署，开箱即用地提供网络拓扑图，同时资源占用低，所需权限尽可能最小。其核心原理是收集 DNS 流量并加以分析，从而推断出通信关系。

> 💡 **译注**：零信任（Zero Trust）是一种安全模型，默认不信任任何内部或外部实体，所有访问都需要显式授权。Otterize 通过自动生成网络策略来落地这一理念。

[ServiceNow Cloud Observability](https://www.servicenow.com/products/observability.html)（原 Lightstep）的团队[近期为 network mapper 贡献了 OpenTelemetry 导出支持](https://github.com/otterize/network-mapper/pull/141)。这意味着你现在可以使用 network mapper 生成基础设施的网络拓扑图，并将 OpenTelemetry 数据导出到 Grafana Tempo 实例，从而查看服务关系图，而无需对集群中已部署的服务做任何改动。

![A screenshot showing a Grafana Tempo service graph](<https://opentelemetry.io/blog/2023/otterize-otel/otterize-otel.png)

这个集成非常简单：OpenTelemetry SDK 易于使用，与 network mapper 现有代码完美契合。

### OpenTelemetry 如何与 network mapper 协同工作？

通过服务关系图（service graph），你可以看到哪些服务之间在通信。随后你可以将这些信息用于运维或安全需求，例如判断停机或安全事件的影响范围。你还可以利用服务关系图来确定从哪里开始推行 OpenTelemetry tracing——因为 tracing 的部署通常更为复杂，需要将 OpenTelemetry SDK 集成到源代码中。

虽然对 network mapper 来说使用 OTel SDK 很容易，但我们也理解，在接触 OpenTelemetry 时会遇到一种"先有鸡还是先有蛋"的问题：要真正看到 tracing 的显著价值，你确实需要同时看到多个服务的关联数据，而这作为第一步工作量可能相当大。

> 💡 **译注**：Tracing 的价值在于关联多个服务的调用链路，单个服务接入难以体现端到端的价值，需要一定规模的部署才能见效。

由于 network mapper 不需要你修改任何现有应用代码，入门 OpenTelemetry 的门槛大大降低。在投入更大规模的 OpenTelemetry 推行之前，这是一个绝佳的起点：你可以先为基础设施中的每个服务生成 OpenTelemetry metrics，并理解服务之间如何交互。

### 开源力量的生动体现！

我们最初从未考虑过添加这个功能，因为它根本不在我们的设想范围内，但其价值不可否认，尤其是对那些正在部署 network mapper 并使用 Grafana Tempo 的人，以及对探索 OpenTelemetry 的个人而言。

很高兴 ServiceNow Cloud Observability 团队发现了 network mapper 并慷慨地贡献了这一增强，使 network mapper 能够与 OpenTelemetry 和 Grafana 无缝集成。这正是开源协作之美！

如果你有兴趣探索或为我们的项目做贡献，请访问 [https://github.com/otterize/network-mapper](https://github.com/otterize/network-mapper)。

---

## 总结

**关键结论**

- Otterize 是一个自动化工作负载身份和访问管理（IAM）的开源项目集合，用于实现零信任架构
- 该工具特点是零配置部署、资源占用低、所需权限最小化
- 渐进式采用：先了解架构，再决定是否深度集成

**行文脉络**

- 一个顺理成章的集成：为 Otterize network mapper 添加 OpenTelemetry 支持

*（本段由正文结构与核心要点自动整理。）*
