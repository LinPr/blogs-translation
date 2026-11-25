# 如何用 OpenTelemetry Operator 快速配置 Grafana Cloud Application Observability

> 原文标题：How to quickly configure Grafana Cloud Application Observability with OpenTelemetry Operator
> 原文链接：https://grafana.com/blog/how-to-quickly-configure-grafana-cloud-application-observability-with-opentelemetry-operator/
> 发布日期：2024-10-18

---


## 核心要点

- 只需 20 分钟，你就能以完全「免动手」的方式，自动注入、配置并打包自动埋点组件到你的应用中
- 如何毫不费力地在 20 分钟内，在你的 Kubernetes 集群里快速启用这套自动化
- K9S，便于浏览 Kubernetes
- 这正是 trace 能提供的、指标与日志都无法提供的宝贵细节
- 这种方式自动处理埋点，让你不必编写和维护额外的代码行，从而大幅提升生产力

## 导读

只需 20 分钟，你就能以完全「免动手」的方式，自动注入、配置并打包自动埋点组件到你的应用中；如何毫不费力地在 20 分钟内，在你的 Kubernetes 集群里快速启用这套自动化；K9S，便于浏览 Kubernetes。全文分 3 个小节展开。

---

> 说明：自 2025 年 2 月 20 日起，*Explore apps*（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）现已更名为 *Drilldown apps*（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。

监控应用健康很像监控你个人的健康。心率、血压、整体状态这些生命体征，能在问题恶化之前发现它们，帮我们维持良好的健康状态。

类似地，应用健康需要持续监控 CPU 使用率、内存消耗以及应用响应时间这类性能指标。与个人健康一样，当我们感到不适的症状时，会采取纠正措施——休息、改变生活方式或就医。同样，当应用发生故障时，开发者和 SRE 需要快速评估根因、影响范围以及需要做的改动，以防服务再次中断。

当应用表现出不稳定或退化的症状，例如异常的请求速率、错误飙升、响应时间变慢时，SRE 与开发者需要解决的是底层问题，而不是症状本身。[Grafana Cloud Application Observability](https://grafana.com/products/cloud/application-observability/?pg=blog&plcmt=body-txt) 让 SRE、开发者与运维人员能快速定位大型分布式系统中的问题。

本指南提供一个简单的分步教程，讲解如何借助 OpenTelemetry Operator 和你的 Kubernetes 集群，点亮 Application Observability 与 [Explore apps](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/?pg=blog&plcmt=body-txt)。只需 20 分钟，你就能以完全「免动手」的方式，自动注入、配置并打包自动埋点组件到你的应用中。

## 应用健康监控中常用的信号有哪些？

你应该用哪些信号来监控应用健康？可选的很多，我们来梳理一下。

- **Metrics** 让你高效、快速地洞察*什么*与*何时*（例如，*哪个服务坏了，几点坏的？*）。
- **Logs** 能帮助解读应用*为什么*出现问题（例如，*这个服务为什么在报错？*）。
- **Traces** 告诉我们问题*发生在哪里*（例如，*在这个分布式系统的哪一段出了故障？*）。

在分布式系统中，知道哪个服务处于退化状态可能并不够。要做精确的根因分析，你需要理解问题发生在分布式系统的*哪个位置*。这正是 trace 能提供的、指标与日志都无法提供的宝贵细节。

通常，trace 需要在代码中手动配置，这个过程既繁琐又容易出错。解决这一挑战的方案是 **zero-code**/**auto-instrumentation**（零代码/自动埋点），它免去了在应用中插入自定义代码来发出这些信号的需要。这种方式自动处理埋点，让你不必编写和维护额外的代码行，从而大幅提升生产力。

尽管自动埋点好处明显，许多用户仍因前期投入而犹豫。高速交付的 DevOps 团队重视自动化，但为应用配置自动埋点通常涉及多个费力步骤——例如添加 SDK、agent 或 package——这些都会引入风险、错误与配置错误。结果就是，开发者天然倾向于干脆不做埋点，因为实现的繁琐超过了潜在收益。

**OpenTelemetry Operator** 通过 Kubernetes 工具链来简化这些复杂任务，从而解决这个问题。开发者可以专注于交付代码，而不用花几个小时把代码和镜像与专用 SDK、agent 连接起来。

下图示意自动埋点的注入链路：

```
   ┌──────────────────────────────────────────────┐
   │ Kubernetes API                               │
   │  └─ Instrumentation CR（声明用哪个语言 agent、 │
   │      数据发往哪个 OTLP endpoint）              │
   └───────────────────┬──────────────────────────┘
                       │ OpenTelemetry Operator 监听
                       ▼
   ┌──────────────────────────────────────────────┐
   │ Operator 通过 mutating webhook 改写 Pod spec  │
   │  · 注入 init container 拷贝 agent 到共享卷    │
   │  · 注入 JAVA_TOOL_OPTIONS / NODE_OPTIONS 等   │
   │    环境变量，指向 agent                       │
   └───────────────────┬──────────────────────────┘
                       ▼
   ┌──────────────────────────────────────────────┐
   │ 业务 Pod（代码零改动）                        │
   │  应用 ——OTLP——▶ Alloy ——▶ Grafana Cloud       │
   │                          （Tempo / Mimir）    │
   └──────────────────────────────────────────────┘
```

## 开始上手

现在你可能会想，OpenTelemetry Operator 本身是否容易安装和配置——这是个合理的问题！接下来我们会展示，如何毫不费力地在 20 分钟内，在你的 Kubernetes 集群里快速启用这套自动化。开始吧！

### 背景

在讲如何配置自动埋点之前，先澄清我们在说什么、以及这为什么能帮到你。

**什么是 zero-code instrumentation？**

[Zero-code instrumentation](https://opentelemetry.io/docs/zero-code/) 是一种无需写代码就为应用埋点 trace 信号的方式。

**为什么要为 OpenTelemetry 使用 auto-instrumentation？**

你会得到一条把零代码埋点[自动注入应用](https://opentelemetry.io/docs/kubernetes/operator/automatic/)的路径。

**什么是 OpenTelemetry Operator？**

[OpenTelemetry Operator](https://opentelemetry.io/docs/kubernetes/helm/operator/) 是一个 Helm chart，你可以用它把所需资源部署进 Kubernetes 集群，从而启用自动埋点。

## 如何配置自动埋点

为正确执行本指南中的步骤，我们基于以下假设与前置条件：

- 一个 Grafana Cloud 账号（如果你还没有，可以[今天就注册一个永久免费账号](https://grafana.com/pricing/?pg=how-to-quickly-configure-grafana-cloud-application-observability-with-opentelemetry-operator&plcmt=in-text)！）
- 一个 Kubernetes 集群，控制台上可用 [kubectl](https://kubernetes.io/docs/reference/kubectl/) 或 [Helm](https://helm.sh/)
- 已把 [Alloy Kubernetes Monitoring Helm chart](https://www.youtube.com/watch?v=x-7DYgDs9Kw) 部署到你的 Kubernetes 集群

  - 验证指标、日志与 trace 信号在 Grafana Cloud 中可见
  - 用 [Explore apps](https://grafana.com/blog/2024/09/24/queryless-metrics-logs-traces-profiles/?pg=how-to-quickly-configure-grafana-cloud-application-observability-with-opentelemetry-operator&plcmt=in-text) 判断这些信号是否在正常流入
- 对所有 Kubernetes 资源/对象有管理员权限
- 熟悉 Kubernetes 部署与排障
- [K9S](https://k9scli.io/)，便于浏览 Kubernetes
- 为简化测试，Kubernetes 集群中只用 `default` namespace

### 1. 部署 OpenTelemetry Operator Helm chart

[OpenTelemetry Helm chart](https://github.com/open-telemetry/opentelemetry-helm-charts/tree/main/charts/opentelemetry-operator)会在你的集群里安装 OpenTelemetry Operator，好让你把 Kubernetes API 扩展到默认安装之外。

```
helm repo add open-telemetry https://open-telemetry.github.io/opentelemetry-helm-charts
helm repo update

helm install opentelemetry-operator open-telemetry/opentelemetry-operator \
--set "manager.collectorImage.repository=OpenTelemetry/opentelemetry-collector-k8s" \
--set admissionWebhooks.certManager.enabled=false \
--set admissionWebhooks.autoGenerateCert.enabled=true
```

### 2. 部署 Kubernetes Instrumentation 自定义资源

这是 Kubernetes 中的一个特殊对象，它向 OpenTelemetry Operator 描述如何配置你的应用、把数据发往合适的 endpoint。在这个例子里，我们发往 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt)——我们厂商中立的 OpenTelemetry Collector 发行版。

> **\*注意：** 请等 OpenTelemetry Operator 完全安装完成后再执行这条命令，否则会出现「webhook」错误。\*

你必须把 `endpoint` 参数替换为合适的 Alloy OpenTelemetry 协议（[OTLP](https://opentelemetry.io/docs/specs/otel/protocol/)）服务 endpoint。下面提供的这个可与标准的 [Kubernetes Monitoring Alloy Helm](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/configuration/helm-chart/?pg=blog&plcmt=body-txt) chart 配合使用：

```
kubectl apply -f - <<EOF
# 此处为 Instrumentation 资源清单（抓取到的原文该代码块被截断）
EOF
```

> **\*注意：** 见 YAML 中的 `spec.template.metadata.annotations` 部分。想查看可用语言注解的列表，[点击这里](https://opentelemetry.io/docs/kubernetes/operator/automatic/#add-annotations-to-existing-deployments)。\*

执行以下命令把示例应用加载进 Kubernetes：

```
kubectl apply -f - <<EOF
# 此处为示例应用的 Deployment 清单（抓取到的原文该代码块被截断）
EOF
```

> *注意：如果该 namespace 中的应用使用不同的运行时，这可能不是你想要的；这种情况下，请在各应用自己的 deployment YAML 中为 deployment manifest 加注解，而不要用这种方式。*

为此，按顺序执行这些命令：

```
    kubectl create namespace helloworld-nodejs-app
    kubectl create annotation instrumentation.opentelemetry.io/inject-nodejs="default/demo-instrumentation" -n helloworld-nodejs-app
```

> 💡 **译注**：`Instrumentation` 是 Operator 引入的 CRD，它的作用是把「用哪个语言的 agent、采样率多少、数据发往哪里」这类决策从每个应用的 manifest 里抽出，集中成一个集群级对象。业务 Pod 只需要一个 `instrumentation.opentelemetry.io/inject-nodejs` 注解，就能被 mutating webhook 自动改写成「带 agent 启动」。所以真正的价值不是省了几行配置，而是把埋点变成了平台团队可统一治理的策略。

如果你已经走完这些步骤，想进一步了解自动埋点，请务必看看 [Grafana Beyla](https://grafana.com/docs/beyla/latest/?pg=blog&plcmt=body-txt)——我们下一代基于 eBPF 的应用自动埋点工具，让你轻松开始使用 Application Observability。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace、仪表盘等的最简单方式。我们有一个慷慨的永久免费层，以及适配各种用例的套餐。* *[现在免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 只需 20 分钟，你就能以完全「免动手」的方式，自动注入、配置并打包自动埋点组件到你的应用中
- 如何毫不费力地在 20 分钟内，在你的 Kubernetes 集群里快速启用这套自动化
- K9S，便于浏览 Kubernetes

**行文脉络**

- 应用健康监控中常用的信号有哪些？
- 开始上手
- 如何配置自动埋点

*（本段由正文结构与核心要点自动整理。）*
