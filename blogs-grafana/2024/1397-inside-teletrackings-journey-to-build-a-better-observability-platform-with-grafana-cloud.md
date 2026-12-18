# 走进 TeleTracking 用 Grafana Cloud 打造更好可观测性平台的历程

> 原文标题：Inside TeleTracking's journey to build a better observability platform with Grafana Cloud
> 原文链接：https://grafana.com/blog/inside-teletrackings-journey-to-build-a-better-observability-platform-with-grafana-cloud/
> 发布日期：2024-01-27

---


## 核心要点

- 这把我们在 Grafana Cloud Metrics 上的支出降低了 50%！
- 这一项改动帮我们避免了潜在的超支，并在总体账单上省了 20%
- 把告警规则发布到 Grafana Cloud
- 这些工具不仅让我们对服务有更强可见性，还成为持续演进的开发者体验的关键反馈机制
- 管理工具 Adaptive Metrics 降低了开销，并让团队能把更多投入放到其他高影响力项目上

## 导读

Oren Lion（生产力工程软件工程总监）与 Tim Schruben（物流工程副总裁）都供职于 TeleTracking —— 一家集成式医疗运营平台提供商，通过帮助医疗系统优化就医可及性、简化诊疗交付、连接诊疗转衔，来「Expanding the Capacity to Care™」（扩展照护能力）。（全文分 3 个小节展开。）

---

如果说今天的分布式应用带来了大量复杂性，那么可观测性团队的圣杯就是：让开发团队能轻松把可观测性集成进自己的服务、拿到反馈，并对潜在问题做出响应。

我们 TeleTracking 的工程团队正在通过采用集中式可观测性栈把这一理念变成现实 —— 该栈把 Prometheus 与 Grafana Cloud 结合起来，用于 metrics 与 logs。这些工具不仅让我们对服务有更强可见性，还成为持续演进的开发者体验的关键反馈机制。我们还通过 Grafana Cloud 中的指标成本管理工具 Adaptive Metrics 降低了开销，并让团队能把更多投入放到其他高影响力项目上。

本文我们会展示我们是怎么走到这一步的、如何让公司里其他人接受它，以及 Grafana Cloud 如何帮我们为业务带来更多价值，同时一路省钱省时。

## 从 SaaS 到开源，再回到托管

在谈我们今天如何使用 Grafana Cloud 之前，先简单回顾一下我们是怎么走到这里的。大约六年前，我们的可观测性账单变得过于高昂，于是我们选择改变，用开源工具自建全部能力 —— Grafana、Prometheus 和 Thanos。

我们把系统设计成对服务有全局视图，而这些服务是在 AWS 与 Microsoft Azure 上自然生长起来的，运行在多种云资源上，包括 Amazon EKS 与 Azure Kubernetes Service（AKS）集群、Amazon EC2、AWS Lambda、Azure VM 与 Azure App Service。虽然我们热爱开源，但一路走来，我们偏离了最初的目标 —— 让可观测性有效、自助、低成本。随着运维规模扩大，我们走向了相反方向，于是意识到需要回到托管方案。

最终我们选择了 Grafana Cloud。我们喜欢它能让 metrics 与 logs 共享相同的 labels；喜欢 Grafana Loki（驱动 Grafana Cloud Logs 的开源日志方案）的表现；也喜欢不需要预先定义日志如何解析。我们还喜欢 Grafana Cloud Metrics 的集中式做法（采用 remote-write 模型），以及在同一个 Grafana dashboard 中并排可视化 metrics 与 logs 的能力。

## 用 Grafana Cloud 走向更好的可观测性

切换之后，我们知道要让开发者更容易配置自己的服务如何被监控。以下是我们所做的一些改动概要。

### 简化配置

我们最早的改动之一，是让开发者能把监控配置（包括告警规则）与服务源码放在同一个 repo 里。

配置告警规则被简化为 repo 构建文件中的一行 —— Bitbucket Pipe，它把告警规则发布到 Grafana Cloud。许多告警规则在所有服务间是通用的，例如 up 与 absent 告警、事件处理偏差，所以我们把标准告警存进一个集中 repo。

监控配置则通过在 repo 中添加 ServiceMonitor 来简化。为了便于部署、且不改动部署流水线，它只需要被加进 kustomization 文件。

### 目的地：2 个关键 label

软件工程团队按服务线和具体服务重新组织了，所以我们希望让团队能用同样的组织原则来做可观测性。为此，我们标准化了两个关键 label（serviceline 与 service），它们会附加到所有 metrics 与 logs 上。简单一致的 labeling 让开发者容易关联数据、在两个信号之间跳转，并得到一致的告警。

由于这些 label 已经在运行于 Kubernetes 的服务 manifest 中配置好了，把这些 label 附加进 metrics 只需要把 ServiceMonitor 文件里的 targetLabels 字段设为「service」和「serviceline」。targetLabels 会把 Kubernetes Service 上的 labels 注入进 metrics。

对 logs，我们面临一个问题：从哪取值注入 serviceline label。我们最终用 Kubernetes namespace 作为 serviceline label。不过我们的团队此前并没有把服务部署到以服务线命名的 namespace 里，所以开发者需要重新部署到这些新 namespace。

对不在 Kubernetes 集群上运行的服务还需要额外改动。范围从把 Grafana Agent 打进 AMI，到为遗留服务添加 log appender 的代码改动。所有配置都要求注入 serviceline 与 service 这两个 label。

有了这两个关键 label，团队就有了查询和告警 metrics 与 logs 的简便方法。dashboard 配置同样通过在那些 label 上过滤而简化。现在可以轻松获得整个平台 RED 指标的可见性，并逐层聚焦到服务线、再下钻到每个服务。

### 给函数修一条「铺好的路」

对运行在 AWS Lambda 上的服务，我们做了一个「铺好的路」repo 生成器，它预建一个新的代码仓库，具备以下能力：

- 用 Spinnaker 与 Terraform 把代码部署到 AWS
- 把 metrics 推送到 Prometheus Pushgateway
- 把告警规则发布到 Grafana Cloud
- 把 logs 转发到 Loki

现在使用这条 paved road Lambda repo 的开发者有更多时间专注业务功能，花在服务部署与监控这类依赖项上的时间更少。我们计划今年晚些时候把这种模式扩展到微服务。

### 2 个 label、一条 route 和一个 receiver 走进一家酒吧

由于告警同样基于服务线与服务 label，所有已定义服务线的 routes 与 receivers 都是预建的。为了区分「7×24 呼叫值班工程师」的优先告警与不那么紧急的信息性告警，每条服务线有两个 receiver —— 一个用于高严重级别，发到值班工程师；另一个用于较低严重级别，发到集中的 Slack 频道。

是的，起初有些工程师对这个想法有抵触，但一旦他们开始使用这些关键 label、把 dashboard 立起来、轻松写出告警，很快就看到了价值。再加上能在 logs 与 metrics 之间无缝切换，我们很快就看到开发者紧紧抓住了这个新框架。

## 花更少、得更多

Grafana Cloud 显著减轻了我们团队的工作量。我们不再操心管理自建栈、或排查跨网络查询的权限问题 —— 一切都有人替我们处理好了。

而那套「两个关键 label」的纪律正在带来回报。我们现在同时拥有细粒度与粗粒度视图。通过放在 dashboard 里 labels 上的变量，我们可以从业务指标下钻到服务线与服务级别的指标，再返回上层。

工具之间的这种一致性让许多任务变得容易，因为我们可以把所有内容聚合成一个 dashboard，同时让其他人出去创建自己的告警。这是用其他可观测性工具做不到的，而且我们预期这些 label 钩子会随着我们的增长、随着我们采用其他 Grafana Cloud 服务或集成第三方数据源而持续带来回报。

### 压低成本

除了更低的维护量，我们还实现了可观的成本节约 —— 但在这之前，我们先遇到了一些早期的预算约束。我们在 Grafana Cloud Logs 上的初始成本高于月度目标，不过我们预期在团队采用更好的日志管理实践过程中会有些波动。为应对这些超支，我们监控日志摄取量，并与开发团队协作，在调试工作完成后把日志级别调回去。

让我们措手不及的是 Grafana Cloud Metrics 上成本上涨能有多快。预测某个指标要花多少钱很难，但我们确实注意到，每新增一个服务或 exporter，都伴随着显著的支出增长。

我们用 Grafana Cloud 中的 [Cardinality Management](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/analyze-costs/metrics-costs/prometheus-metrics-costs/cardinality-management/?pg=blog&plcmt=body-txt) dashboard 来识别推动支出增长的指标，但这并没有立刻转化为节约，因为要等代码变更与部署完成才能实现成本下降。不过，我们确实在 [Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=blog&plcmt=body-txt) 上找到了快速、低成本的支出应对方式 —— 它把未使用或部分使用的指标聚合成基数更低的版本。这个特性的工作方式像是 metrics 的「loglevel」。当我们正在主动调试、需要提供细粒度细节的 labels 时，可以调高指标的详细程度。调试完成后，Adaptive Metrics 允许我们通过重新聚合 labels 回到不那么详细的指标。这把我们在 Grafana Cloud Metrics 上的支出降低了 50%！

我们也很满意 Grafana Cloud 帮我们省钱的方式，包括一些意想不到的方面。首先，我们与 Grafana Labs 一起调整了合同，使我们能基于预期用量采用预付费承诺模式。这一项改动帮我们避免了潜在的超支，并在总体账单上省了 20%。它也给了我们在 Grafana Cloud 中分配资源的一些灵活性。最后，它为我们的支出提供了可预测性，这在近期经济不确定性之下非常重要。

### 更多功能，更低成本

现在，把这些节约与总体账单的下降结合起来，我们准备把更多能力对齐到这套由关键 labels 粘合起来的可观测性框架之下。我们计划把这些节约再投入到 Grafana Cloud 中。

我们将采用 [Frontend Observability](https://grafana.com/products/cloud/frontend-observability-for-real-user-monitoring/?pg=inside-teletrackings-journey-to-build-a-better-observability-platform-with-grafana-cloud&plcmt=in-text)，以获得实时前端指标，让我们能把浏览器中的用户体验与后端服务关联起来。而 [Grafana Incident](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt) 将被采用，以把值班的服务线团队成员与他们用来加速服务恢复的 logs 和 metrics 更紧密地集成。

迁移到 Frontend Observability（由开源 [Grafana Faro](https://grafana.com/oss/faro/?pg=blog&plcmt=body-txt) web SDK 驱动）与 Grafana Incident（[Grafana Incident & Response Management](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt) 服务套件的一部分），将让我们能显著减少在竞品上的支出 —— 那些竞品我们会在今年晚些时候迁走。

这与短短几年前相比已是天壤之别。我们不再只是维持灯火通明和四处救火。今天我们变得主动，寻找支持业务的新方式，帮助开发者更轻松、更快速、更出色地完成工作。

下图把这套「两个关键 label」贯穿全链路的结构画出来：

```
  ┌─ Kubernetes 侧 ────────────────────┐   ┌─ 非 K8s 侧 ──────────────────┐
  │ Service manifest 已带 label         │   │ AMI 内置 Grafana Agent       │
  │  └ service / serviceline            │   │ 遗留服务加 log appender      │
  │                                     │   │                              │
  │ ServiceMonitor                      │   │ 统一要求：注入同一组 label    │
  │  ├ targetLabels: [service,          │   └──────────────┬───────────────┘
  │  │               serviceline]       │                  │
  │  └ 加入 kustomization 即可生效       │                  │
  └──────────────┬──────────────────────┘                  │
                 │                                          │
                 ▼                                          ▼
        ┌────────────────────────────────────────────────────────┐
        │  所有 metrics 与 logs 都带 serviceline + service        │
        └───────────────┬────────────────────────┬───────────────┘
                        │                        │
                        ▼                        ▼
              ┌──────────────────┐    ┌──────────────────────┐
              │ Grafana Cloud     │    │ Grafana Cloud Logs   │
              │ Metrics           │    │ (Loki)               │
              │ remote-write      │    │ 无需预定义解析        │
              └────────┬─────────┘    └──────────┬───────────┘
                       │                         │
                       └────────────┬────────────┘
                                    ▼
                    ┌───────────────────────────────┐
                    │ Grafana：变量跑在 label 上      │
                    │ 业务指标 ⇄ 服务线 ⇄ 单服务      │
                    │ 预建 route / receiver（各 2 个）│
                    └───────────────────────────────┘
```

关键在于 label 只在采集端统一了一次，之后 dashboard 变量、告警路由、跨信号跳转全都复用这同一组 key —— 这正是作者所说的「label 钩子持续带来回报」。

> 💡 **译注**：RED 是 USE 之外另一套常用的指标范式，指 Rate（请求速率）、Errors（错误数）、Duration（耗时），面向「请求驱动的服务」；而 USE（Utilization / Saturation / Errors）更适合资源类对象。文中说「获得整个平台 RED 指标的可见性」，意思是通过统一 label 可以一次算出全平台范围的请求黄金信号，再逐层下钻。另外 `up` 与 `absent` 是 Prometheus 里两类经典告警：`up == 0` 表示目标抓取失败，`absent(metric)` 表示该指标彻底消失 —— 后者常用来发现「连抓取目标都不见了」的情况。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等能力最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 这把我们在 Grafana Cloud Metrics 上的支出降低了 50%！
- 这一项改动帮我们避免了潜在的超支，并在总体账单上省了 20%
- 把告警规则发布到 Grafana Cloud

**行文脉络**

- 从 SaaS 到开源，再回到托管
- 用 Grafana Cloud 走向更好的可观测性
- 花更少、得更多

*（本段由正文结构与核心要点自动整理。）*
