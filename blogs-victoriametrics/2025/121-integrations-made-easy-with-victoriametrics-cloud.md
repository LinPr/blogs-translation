# 用 VictoriaMetrics Cloud 轻松完成集成

> 原文标题：Integrations made easy with VictoriaMetrics Cloud
> 原文链接：https://victoriametrics.com/blog/integrations-made-easy-with-victoriametrics-cloud/
> 发布日期：2025-06-10

---


## 核心要点

- 在上一篇 Q1 更新博文中，我们分享了无缝的 OpenTelemetry 集成、新的 Organizations 支持，以及 Explore UI 与 API 的改进
- 免费注册——无需信用卡——即可获得 200 美元额度，有效期一个月
- 1. 用你的 VictoriaMetrics Cloud Access Token 创建 Secret
- 2. 用你的端点与凭据更新 values.yaml
- 3. 安装 Helm chart

## 导读

VictoriaMetrics Cloud 持续演进，致力于成为可观测性领域中最高效、最可扩展也最开放的平台。在上一篇 [Q1 更新博文](https://victoriametrics.com/blog/q1-2025-whats-new-victoriametrics-cloud/)中，我们分享了无缝的 OpenTelemetry 集成、新的 Organizations 支持，以及 Explore UI 与 API 的改进。（全文分 5 个小节展开。）

---

这一次，我们想花点时间展示我们是如何认真对待 **interoperability**（互操作性）这条路的。

![](https://victoriametrics.com/blog/integrations-made-easy-with-victoriametrics-cloud/integrations.webp)VictoriaMetrics Cloud 中的集成

还没试过 VictoriaMetrics Cloud？

[免费注册](https://console.victoriametrics.cloud/signup)——无需信用卡——即可获得 200 美元额度，有效期一个月。

## VictoriaMetrics Cloud 中的集成

VictoriaMetrics 一直专注于**开放与互操作性**。无论你是在从 Prometheus、OpenTelemetry、Graphite 采集数据，还是通过任意可观测性栈推送 metrics——我们都不会强迫你使用某一种工具。这种不做预设（unopinionated）的做法，真正帮你**避免 vendor lock-in**，并让 VictoriaMetrics 融入你现有的工作流。

新发布的[集成文档](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/)展示了集成你的系统有多么简单。只要你选定一个 deployment，所有说明——从发送 metrics 到可视化它们——都会带着正确的 URL 和 token 自动生成。

与 VictoriaMetrics Cloud 集成

上手所需的一切，只是一个 **URL 和一个 Access Token**。

> 💡 **译注**：VictoriaMetrics Cloud 的集成模型是「端点 + 令牌」。每个 deployment 都暴露一个唯一的写入/查询端点（形如 `https://<DEPLOYMENT_ENDPOINT_URL>/api/v1/write`），配合 Access Token 鉴权；因此无论上游是 Prometheus 的 `remote_write`、OTel Collector 的 exporter，还是 Telegraf、Vector，配置差异只体现在客户端一侧，服务端不需要任何改动。

下图示意集成的整体形态：左侧是各种数据源，中间是 VictoriaMetrics Cloud 的写入与查询路径，右侧是可视化与告警消费方。

```
  数据源                         VictoriaMetrics Cloud                 消费端
  ┌───────────────┐            ┌────────────────────────────┐       ┌──────────────┐
  │ CloudWatch    │            │                            │       │   Grafana    │
  │ Prometheus    │──┐         │  ┌──────────┐ ┌──────────┐ │       │   Perses     │
  │ Kubernetes    │──┤  URL    │  │ ingestion│▶│ storage  │ │ ─────▶│   CURL API   │
  │ OpenTelemetry │──┼─token──▶│  └──────────┘ └────┬─────┘ │       └──────────────┘
  │ Telegraf      │──┤         │                     ▼      │       ┌──────────────┐
  │ Vector        │──┤         │              ┌──────────┐  │ ─────▶│ AlertManager │
  │ vmagent       │──┘         │              │  query   │  │       │ 邮件 / Slack │
  └───────────────┘            │              └──────────┘  │       │ PagerDuty    │
                               └────────────────────────────┘       └──────────────┘
```

## 与一切集成

所有集成都带有**交互式、分步的引导**，可在 [VictoriaMetrics Cloud Console](https://console.victoriametrics.cloud/integrations/) 中获取，并且是针对你的真实 deployment 定制的。其中包括**可直接复制粘贴的代码片段**，所有必需设置都已填好。

你可以直接到我们改版后的[集成文档](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/)查看，体验一下在 [VictoriaMetrics Cloud Console](https://console.victoriametrics.cloud/integrations/) 中点击几下，就能拿到针对你的 deployment 定制的真实集成片段。

VictoriaMetrics Cloud 支持覆盖**整个可观测性生命周期**的集成：

### Ingestion（数据写入）

- [**CloudWatch - Agentless AWS 监控**](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/cloudwatch/) 集成允许你**把 AWS 服务的 metrics 转发**（如 EC2、RDS、Lambda 等）到 VictoriaMetrics Cloud，而无需部署额外的 collector 或 agent。
- [**CURL**](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/curl/) 可用于与 VictoriaMetrics Cloud 交互，**通过 HTTP API 端点推送 metrics**。
- [**Kubernetes**](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/kubernetes/)：采集**集群、节点和工作负载**的 metrics，并使用 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 将其转发到 VictoriaMetrics Cloud。
- [**OpenTelemetry**](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/opentelemetry/) Collector（可使用 **Helm chart 或 Operator**）从各种各样的来源采集、处理并转发可观测性数据到 VictoriaMetrics Cloud。
- [**Prometheus（remote write）**](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/prometheus/)，允许把 Prometheus 采集到的 metrics 转发到 VictoriaMetrics Cloud，用于**长期存储和更高级的查询**。
- [**Telegraf**](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/telegraf/) 集成非常适合那些已经在用 Telegraf 采集**系统、应用或自定义 metrics** 的环境。
- 如果你在用 [Vector](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/vector/)，这个集成可用于**把 metrics 路由**到 VictoriaMetrics Cloud 进行存储和分析。
- [**vmagent**](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/vmagent/) 是一个轻量级 agent，用于从各种来源采集 metrics、应用 relabeling 与过滤规则，并把数据转发到存储系统。它既支持 Prometheus `remote_write` 协议，也支持 [VictoriaMetrics `remote_write` 协议](https://docs.victoriametrics.com/victoriametrics/vmagent/#victoriametrics-remote-write-protocol)来发送数据。这使得 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/)**非常适合以资源高效的方式做集中式 metrics 采集与转发**。

### 可视化

- VictoriaMetrics Cloud 可以很容易作为 datasource 添加到 [**Grafana**](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/grafana/)，使用内置的 **Prometheus 或 VictoriaMetrics datasource**。该集成允许你构建强大、可定制的 dashboard，并以 VictoriaMetrics 为后端实时监控你的系统。
- [**Perses**](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/perses/)：VictoriaMetrics Cloud 可作为 [Perses](https://perses.dev) 的数据源（通过 Prometheus 兼容的查询 API），让你以现代、轻量的界面**创建 dashboard 并监控 time series** 数据。
- [**CURL**](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/curl/)，同样可用于通过 HTTP API 端点查询已存储的数据。这使它成为测试或**基础集成**的简单灵活选择。

### 告警与通知

- [**Cloud AlertManager**](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/cloud-alertmanager/)：VictoriaMetrics Cloud 自带一个完全托管的 AlertManager（基于 [vmalert](https://docs.victoriametrics.com/vmalert/)），可用于发送通知。该集成提供无缝的方式来**基于 Prometheus 兼容的查询触发告警**，并把它们路由到你偏好的通知渠道，例如 email、PagerDuty、Slack、MS Teams 或 webhook。
- 如果你已经有 [**自定义 AlertManager**](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/custom-alertmanager/)，VictoriaMetrics Cloud 允许你为实例定义和管理告警规则。该集成**为那些已经运行自有 AlertManager 配置、又希望把它接入 VictoriaMetrics Cloud 告警引擎的组织提供了完全的灵活性**。

## 示例：用 VictoriaMetrics Kubernetes Stack 集成 Kubernetes

如前所述，如果你好奇与 VictoriaMetrics Cloud 集成到底有多简单，我们建议你访问我们的[文档](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/)亲自体验。不过，这里给出一个最常用集成的简短示例：**通过 [VictoriaMetrics Kubernetes Stack](https://docs.victoriametrics.com/helm/victoriametrics-k8s-stack/) 监控 Kubernetes**——这是一个 Helm chart，把采集并推送 metrics 到 VictoriaMetrics Cloud 所需的所有关键组件打包在一起，适合从零开始的用户。

这个 stack 包括：

- **vmagent**，用于采集并转发 metrics。
- 预置的 **dashboard 与告警规则**，帮助你快速进入可观测性状态。
- 只需 `<DEPLOYMENT_ENDPOINT_URL>` 和 `<YOUR_ACCESS_TOKEN>` 即可轻松完成设置。

![](https://victoriametrics.com/blog/integrations-made-easy-with-victoriametrics-cloud/Kubernetes.svg)用 VictoriaMetrics Cloud 集成 Kubernetes

### 观测只需三步：

1. **用你的 VictoriaMetrics Cloud Access Token 创建 Secret**：

```
kubectl create secret generic vmauth-creds \
  --from-literal=VMAUTH_TOKEN='<YOUR_ACCESS_TOKEN>'
```

2. **用你的端点与凭据更新 `values.yaml`**：

```
vmagent:
  remoteWrite:
    - url: https://<DEPLOYMENT_ENDPOINT_URL>/api/v1/write
      headers:
        Authorization: "Bearer $VMAUTH_TOKEN"
```

3. **安装 Helm chart**：

```
helm repo add victoria-metrics https://victoriametrics.github.io/helm-charts/
helm upgrade --install vm-stack victoria-metrics/victoria-metrics-k8s-stack \
  -f values.yaml
```

如何选择端点和 Access Token？

端点和 Access Token 在 VictoriaMetrics Cloud 的[交互式 Kubernetes 集成引导](https://console.victoriametrics.cloud/integrations/kubernetes)中已经为你填好了。

此后，你的集群 metrics 就会流入 VictoriaMetrics Cloud，dashboard 和告警规则也一并就绪！

## 多种方式适配你的需求

但这并不是写入 Kubernetes metrics 的唯一方式！正如我们在 [Q1 博文](https://victoriametrics.com/blog/q1-2025-whats-new-victoriametrics-cloud/)中强调的，VictoriaMetrics 完全把 **OpenTelemetry** 当作我们可观测性栈中的一等公民。

你也可以用 OpenTelemetry 来监控 Kubernetes 集群，通过 Helm chart 或 OpenTelemetry Operator 均可。探索我们的 [OpenTelemetry 集成文档](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/opentelemetry/)，或直接在 [Cloud Console 中试用引导式设置](https://console.victoriametrics.cloud/integrations/opentelemetry)。

![](https://victoriametrics.com/blog/integrations-made-easy-with-victoriametrics-cloud/OpenTelemetryHelm.svg)使用 OpenTelemetry 经 VictoriaMetrics Cloud 集成 Kubernetes

最后再提醒一次（说好的！）：与 VictoriaMetrics Cloud 的每一次集成，你都只需要一个 URL 和一个 [Access Token](https://docs.victoriametrics.com/victoriametrics-cloud/deployments/access-tokens/)来连接你的数据源或可视化工具——无需猜测！

## 帮助我们改进

我们一直在努力让 VictoriaMetrics Cloud 变得更好。请花一点时间[填写我们的简短问卷](https://docs.google.com/forms/d/e/1FAIpQLSfNsqFiyVgWXlLsDpgfpYpeZKdsVjjXOaZnEV0HjC5lLo82Bg/viewform?usp=sharing&ouid=109672915073950352502)并分享你的反馈。

感谢你成为我们社区的一员！希望这些改进让你的集成之旅前所未有地顺畅。一如往常，[注册](https://console.victoriametrics.cloud/signup)即可用 200 美元额度免费试用全部功能——**无需信用卡**。

---

## 总结

**关键结论**

- 在上一篇 Q1 更新博文中，我们分享了无缝的 OpenTelemetry 集成、新的 Organizations 支持，以及 Explore UI 与 API 的改进
- 免费注册——无需信用卡——即可获得 200 美元额度，有效期一个月
- 1. 用你的 VictoriaMetrics Cloud Access Token 创建 Secret

**行文脉络**

- VictoriaMetrics Cloud 中的集成
- 与一切集成
- 示例：用 VictoriaMetrics Kubernetes Stack 集成 Kubernetes
- 多种方式适配你的需求
- 帮助我们改进

*（本段由正文结构与核心要点自动整理。）*
