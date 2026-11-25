# 自动扩缩容简化指南：如何在 Kubernetes 中扩缩应用

> 原文标题：Autoscaling simplified: how to scale your applications in Kubernetes
> 原文链接：https://www.cncf.io/blog/2024/02/05/autoscaling-simplified-how-to-scale-your-applications-in-kubernetes/
> 发布日期：2024-02-05
> 原文作者：Kamal Acharya

---

## 核心要点

- 自动扩缩容的六项收益：资源效率、高可用、弹性、省钱、简化管理、动态负载分布——本质都是用「按需调整数量」替代「按峰值预留」。
- 触发扩缩的信号分五类：资源利用率（CPU/内存/磁盘）、请求量或吞吐、自定义指标、定时调度、延迟或响应时间。
- Kubernetes 提供三种原生机制：HPA 调 Pod 副本数（基于 CPU 等指标）、VPA 调单 Pod 的 request/limit（基于历史用量）、Cluster Autoscaler 调节点池大小（响应无法被调度的 Pod）。
- 进阶用户可以用自定义 Controller 突破原生机制的限制。
- 一份 `autoscaling/v2` 的 HPA 清单就能起步：`minReplicas: 1`、`maxReplicas: 10`、CPU 平均利用率 50%，前提是集群里装了 metrics-server。
- 多环境多应用时手写清单会失控，Devtron 的做法是把 HPA 收进 Deployment Template，用 UI 改值并随应用一起部署。

## 导读

自动扩缩容的难点不在写清单，而在选指标、定阈值，以及搞清楚三个扩缩环各自的时间常数。六项收益、五类触发信号讲完之后，落点还是 HPA、VPA、Cluster Autoscaler 这三种原生机制——它们作用范围不同，不是三选一。文中给出一份可直接套用的 `autoscaling/v2` HPA 清单，并点明它生效的前提：集群里必须有 metrics-server。后半段是 Devtron 的产品化路径，把 HPA 从手写 YAML 挪进 Deployment Template，绕开 API 版本弃用与复制粘贴的手误。刚开始配扩缩容的话前三节够用；已经在多环境维护一堆 HPA 清单的，最后两节更贴近痛点。

---

***TL;DR**：在容器化环境中，应用被拆成更小、更易管理的组件，自动扩缩容在优化性能、资源利用率以及为终端用户提供无缝体验方面起着关键作用。*

自动扩缩容是容器化环境中的关键一环。随着软件公司向这类环境迁移——无论平台是用 Kubernetes 还是 Docker Swarm 管理——高效地管理环境变得很重要，而自动扩缩容正是达成这一点的因素之一。

这一实践带来若干收益：

**1- 资源效率：** 它确保资源被高效分配。在需求低谷期，它会缩减工作负载，从而实现资源的有效利用；在负载更高时则扩大工作负载，以保证用户体验无缝。

**2- 高可用：** 通过根据需求自动调整容器数量，自动扩缩容有助于维持期望的应用可用水平。

**3- 弹性：** 在自动扩缩容的环境里，容器可以平稳承接负载，应对突发尖峰，并在之后移除不必要的容器完成缩容。这种弹性有助于高效处理工作负载。

**4- 节省成本：** 自动扩缩容通过自动调整资源来匹配需求，帮助组织省钱。这体现为基础设施与云资源层面的成本节约。

**5- 简化管理：** 手工管理容器化应用可能略显复杂，也耗时。自动扩缩容缓解了这个问题并消除了人工介入，帮助 IT 团队把精力放在其他关键任务上。

**6- 动态负载分布：** 它使工作负载能在所有资源之间高效分布，确保每一项资源都被有效使用。

在容器化环境中，应用被拆成更小、更易管理的组件，自动扩缩容在优化性能、资源利用率以及为终端用户提供无缝体验方面起着关键作用。

## 自动扩缩容的基础

我们可以从多个方面对资源做自动扩缩容，以帮助确保最优的性能、资源利用率和成本效率。自动扩缩容的基础通常包括监控某些指标，并用这些指标来驱动扩缩。

**1- 资源利用率指标**：包括监控 CPU、内存、磁盘空间等系统资源的使用情况。这类扩缩中，当资源利用率越过预设阈值时，自动扩缩容就开始起作用。

**2- 请求/吞吐指标**：自动扩缩容也可以基于应用层指标，例如每秒请求数或网络流量。当这些指标增长超过某个水平时，自动扩缩容会扩容资源以承接负载；流量下降时也会相应地缩容。

**3- 自定义指标**：根据应用的具体需求，可能需要监控一些自定义指标，以便据此扩缩。这些指标可以是应用特有的指标，也可以是其他相关指标。

**4- 定时扩缩**：不同时间段可能有特定需求，我们可以预设工作负载扩缩的时间窗口，例如在业务时段扩容、在非高峰时段缩容。

**5- 延迟或响应时间**：如果应用响应时间或延迟上升，说明应用已无法承接负载，此时就需要自动扩缩容来保证用户体验无缝。

## 自动扩缩容的类型

对节点或 Pod 这类工作负载做自动扩缩容，可以有很多种方式。

**1- 水平 Pod 自动扩缩（HPA）**：HPA 基于 CPU 利用率或其他指标自动调整 Pod 的副本数。由于 requests 与 limits 已设定，Kubernetes 会自动调整 Pod 数量并维持期望的目标。

**2- 垂直 Pod 自动扩缩（VPA）**：VPA 基于历史资源用量自动调整分配给 Pod 的资源。这有助于优化单个 Pod 的资源分配。

**3- Cluster Autoscaler**：Cluster Autoscaler 针对那些因资源约束而无法被调度的 Pod 的需求，调整节点池的规模。它向集群中添加或移除节点，以容纳工作负载。

**4- Kubernetes 自定义 Controller**：进阶用户可以开发自己的 Kubernetes Controller，用它在 Kubernetes 标准机制之外实现工作负载的自动扩缩。

{{< figure src="/images/posts/cncf/698-autoscaling-simplified-how-to-scale-your-applications-in-kubernetes/01-layers.svg"
    caption="三种原生扩缩容机制作用在不同层：HPA 改 Pod 副本数，VPA 改单个 Pod 的 request/limit，Cluster Autoscaler 改节点池大小。三者可以同时存在，但需要避免互相打架——例如 VPA 抬升 request 之后，原本「刚好装得下」的节点会变得装不下，进而触发 Cluster Autoscaler 加节点。"
>}}

## 用 Devtron 简化自动扩缩容

要实现上述任何一种自动扩缩容，你都需要部署对应的 Controller，然后创建 Kubernetes 清单。在原生的 Kubernetes 里，我们可以用 HPA 来扩缩工作负载。

设想你要为一个名为 `php-apache` 的应用做自动扩缩容，以便平稳地管理负载，那么可以套用下面的模板：

> - **注意：** 请确保你的集群中已部署 metrics-server

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: php-apache
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: php-apache
  minReplicas: 1
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 50
```

如果你在多个环境里部署了多个应用，手工管理这些清单会相当折腾。

### 看看 Devtron 如何帮助自动扩缩容

每当我们通过 Devtron 部署应用时，都会用到 **[Deployment Template](https://docs.devtron.ai/usage/applications/creating-application/deployment-template?ref=devtron.ai)**，在这里配置所有值以及我们想要的资源，例如 Service、Endpoints、Ingress 和其他自定义资源。HPA 就是其中之一。

要用 Devtron 部署 HPA，你需要在 Deployment Template 中启用 autoscaling 对象，然后在 UI 里调整取值即可。使用 Devtron 的 Deployment Template 带来不少优势，其中一些是：

- 无需人工介入创建 K8s 清单文件
- 不必担心资源的 API 弃用
- 与 K8s 最新版本的功能和兼容性保持同步
- 更不容易出现人为错误
- 如果你想在不同的应用里复制同样的资源，Devtron 提供了应用克隆功能

下面深入看实际操作路径。

第 1 步：在 **Deployment template** 中启用 autoscaling 对象并保存改动。你可以配置应用的扩缩方式，以及副本数的 min、max 取值。

第 2 步：为对应环境改好配置后，部署这些改动。

第 3 步：部署成功后，进入 App Details 页面查看资源树。对每个微服务，Devtron 都会生成一个按资源分组的视图，你可以在其中看到与该应用关联的所有已部署资源。如下图所示，你可以在 Custom Resource 下看到 HPA。

一旦工作负载达到阈值，就会自动触发 HPA，新的 Pod 随之被创建，你可以在 HPA 的事件里看到。

借助 Devtron 仪表盘，你可以查看事件、实时日志、进入容器执行命令，以及更多操作。下图展示的是：一旦 Pod 达到阈值，它会自动拉起新的节点，并在 UI 中可见。

至此，自动扩缩容已经成功跑起来了。

> 💡 **译注**：这里「Pod 达到阈值后自动拉起新节点」需要区分两个动作：HPA 只负责把 Pod 副本数调上去，它并不创建节点。新 Pod 若因节点资源不足而进入 `Pending`，才会由 Cluster Autoscaler 介入扩节点池。换句话说，**HPA 管副本、Cluster Autoscaler 管节点**，中间靠调度器的 `Pending` 状态传递信号。文中把两者合成一句话描述，读的时候要清楚它们其实是两个独立组件、各自的响应时间也不同：HPA 通常十几秒到一分钟内反应，扩节点则常常要几分钟（云厂商创建实例 + 节点加入集群 + 拉取镜像）。

在这类环境里，自动扩缩容还可以从许多其他方面实现，例如基于 AWS CloudWatch 指标、Prometheus 指标这类自定义指标，以及基于时间的扩缩。Devtron 全都支持，用户只需要在 Deployment Template 里配置取值，其余交给 Devtron 处理。

关于 Devtron 支持的自动扩缩容的更多细节，请参考这些博客：[基于时间的自动扩缩容](https://devtron.ai/blog/time-based-scaling-for-kubernetes-deployments/)、[基于 KEDA 的自动扩缩容](https://devtron.ai/blog/autoscaling-using-keda-based-on-kafka-lag/)。

## 结语

用 Devtron 做自动扩缩容，为管理应用动态的资源需求提供了一条简洁高效的路径。通过 Devtron，你可以在 **Deployment Template** 中完成这一切，只需要配置自动扩缩容的取值，就能获得无缝的扩缩容能力，从而优化性能与资源利用率。

如有任何问题，欢迎随时联系我们。我们活跃的 [Discord 社区](https://rebrand.ly/Devtron-Discord?ref=devtron.ai) 就在一次点击之外。

---

## 总结

- **先想清楚扩什么层**：副本数（HPA）、单 Pod 资源规格（VPA）、节点数（Cluster Autoscaler）是三个独立的环，各自有独立的指标来源与响应延迟，不能把它们当成一个「自动扩缩容」按钮。
- **指标决定这套机制的上限**：资源利用率是最容易起步的，但它只是负载的代理指标；对有明显波峰或对延迟敏感的服务，请求量/吞吐、自定义指标、响应时间更能反映真实压力。
- **定时扩缩常被低估**：对业务时段明确的系统，按时间窗口预先扩缩比等指标越线再反应更稳，也避免冷启动把第一批请求打挂。
- **HPA 的前提条件容易被漏掉**：`autoscaling/v2` 的清单能 apply，但没有 metrics-server 就拿不到 CPU 数据，HPA 会一直显示 `<unknown>` 而不扩缩。
- **产品化只在规模上来之后才有意义**：单应用单环境时手写 YAML 更透明；一旦是多应用 × 多环境，把 HPA 收进模板、由平台统一渲染，主要收益是避免 API 版本弃用与复制粘贴带来的手误。
- **一句话**：自动扩缩容的难点不在写清单，而在选指标、定阈值，以及理解三个扩缩环各自的时间常数。
