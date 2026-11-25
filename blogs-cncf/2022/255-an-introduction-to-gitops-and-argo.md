# GitOps 与 Argo 入门

> 原文标题：An introduction to GitOps and Argo
> 原文链接：https://www.cncf.io/blog/2022/09/30/an-introduction-to-gitops-and-argo/
> 发布日期：2022-09-30

---

## 核心要点

- GitOps 的核心不是「用 Git」，而是把配置当作**关于目标状态的事实**（declarative）而非**创建环境的步骤**（imperative）——这一步心智转变决定了后续所有工具设计。
- Argo 由四个可独立使用的组件构成：Workflows（2018 年首个开源组件）、CD、Events、Rollouts，2020 年被 CNCF 接纳为孵化项目。
- Argo CD 是常驻的 Kubernetes controller，拿集群实际状态与 Git 中的期望状态比对，发现偏移就自动纠偏或告警，支持 push 与 pull 两种部署模式。
- Argo Rollouts 用成功条件驱动流量放量：指标正常就逐步增加流量，超过阈值（示例中 `result[0] <= 0.01`）即自动回滚。
- Argo Events 把事件源（GitHub、Kafka、NATS、MQTT、Webhook 等 20+ 种）转成 CloudEvent，再交给 Sensor 判断是否触发 Trigger。
- 原文写作时（2022 年 9 月）Argo 是 CNCF 第 6 活跃的项目，各组件在 GitHub 上累计获得超过 25,000 星。

## 导读

这篇文章要回答的是「GitOps 到底比传统 CI/CD 多了什么，以及 Argo 那四个组件各自该在什么场景出场」。作者从概念层起手，说明 GitOps 把 Git 当作单一事实来源、用自动化把环境拉回声明状态，再逐个拆解 Argo Workflows、CD、Rollouts、Events 的定位与关键能力。读完你能分清「CD 负责对齐状态」和「Rollouts 负责安全放量」这两件常被混为一谈的事，也知道 Argo Events 是把外部事件接进这套体系的入口。

---

在理想世界里，开发者应该能把新产品和新功能从开发环境极快地发布到生产，同时又不必担心把生产搞坏。要在开发速度与软件可靠性之间取得这种平衡，需要合适的工具链和自动化就位。

有不少理念和工具试图解决这些问题，而本文将专门介绍 GitOps 与 Argo，以及它们如何改进你的软件发布方式。大大小小的公司都遇到过许多同样的难题，只要看看那些已经把 Argo [纳入](https://github.com/argoproj/argo-workflows/blob/master/USERS.md)开发[流程](https://github.com/argoproj/argo-cd/blob/master/USERS.md)的公司，就能明白 Argo 的价值：

- Adobe
- Alibaba
- ByteDance(TikTok)
- Datadog
- GitHub
- NVIDIA
- Red Hat
- IBM

[来源](https://www.intuit.com/blog/innovation/cloud-native-computing-foundation-accepts-argo-as-an-incubator-project/)

## 什么是 GitOps？

先从概念层讲清楚 [GitOps](https://www.influxdata.com/blog/use-influxdb-with-github-actions-for-gitops-ci-cd-and-data-transformation/) 到底是什么，这样你才能理解 Argo 为什么被创造出来，以及它想解决的具体是哪几类问题。

GitOps 本质上是一套管理云上基础设施的框架或最佳实践集合。GitOps 从 DevOps 和现代应用开发方法论中吸取了很多经验，并把它们应用到基础设施管理上。这包括持续部署（Continuous Deployment）和基础设施即代码（Infrastructure as Code）等概念/工具，用来弥合开发团队与运维团队之间的鸿沟。

顾名思义，Git 在 GitOps 中扮演关键角色。Git 被用作单一事实来源（single source of truth），据此描述基础设施和应用基于声明式配置应该长什么样。这里的关键转变是心态：配置应当是一组关于「你的基础设施应该是什么样」的事实，而不是一组「按步骤执行以创建一个环境」的指令。

之后用自动化流程来拿这份配置，确保生产或开发环境与仓库中描述的状态一致。使用 Git 还能给你应用的历史版本，让新提交进来时可以轻松部署，或者在需要时回滚到之前的提交。

GitOps 实施得当的话，有以下好处：

- **更快、更频繁的部署**——自动化加速了推送新功能的整个过程，让开发者过得更轻松、压力更小。
- **更快的错误解决**——有 Argo 这样的工具来处理部署，如果根据已定义的指标检测到任何问题，部署可以自动回滚到上一个可用的部署。用 Argo Rollouts 做渐进式部署，能在问题到达生产之前更容易地发现它们。
- **内建审计**——使用 Git 让你享有随时间完整追踪软件历史的好处。

> 💡 **译注**：为什么强调「事实」而不是「指令」？因为指令式脚本只描述「怎么做」，跑完之后谁也不知道当前状态该是什么样，也就无法判断是否发生了漂移。声明式配置描述的是「最终应该是什么样」，于是任何时刻都能做一次 diff——这也是 GitOps 能自动纠偏的前提。Argo CD 的全部价值实际上就建立在「随时可 diff」这一条上。

## 什么是 Argo？

Argo 项目是一组工具，可以一起用也可以单独用，目的是让基于 Kubernetes 的应用更容易落实和运用 GitOps 最佳实践。项目最初由 Applatix 创建，用来帮助管理他们自己的云原生软件架构。Applatix 被 Intuit 收购，2018 年 1 月 Argo 项目的第一个组件以 Argo Workflows 之名开源。Argo CD 和 Argo Events 在 2018 年稍晚跟进，Argo Rollouts 则在 2019 年。2020 年，Argo 被 CNCF 接纳为孵化项目。

Argo 目前是 CNCF 第 6 活跃的项目，构成 Argo 项目的各工具在 GitHub 上累计获得了超过 25,000 星。

CNCF 仓库活跃度——[来源](https://all.devstats.cncf.io/d/1/activity-repository-groups?orgId=1&var-period=d7&var-repogroups=All&from=now%2Fy&to=now)

{{< figure src="/images/posts/cncf/255-an-introduction-to-gitops-and-argo/01-argo-landscape.svg"
    caption="Argo 的四个组件各管一段：CD 负责让集群状态收敛到 Git，Rollouts 负责把新版本安全放量，Workflows 跑一次性任务，Events 把外部事件接进整条链路。" >}}

## Argo 特性

现在深入看看构成 Argo 项目的每个不同工具，以及它们提供的一些特性。

### Argo workflows

[Argo Workflows](https://argoproj.github.io/workflows/) 是一个为在 Kubernetes 上原生工作而设计的 workflow 引擎。Workflow 以 Kubernetes 自定义资源定义的形式实现，让你可以创建多步骤 workflow，其中每个步骤都作为一个独立容器运行。这些 workflow 可以是任务序列，也可以是带依赖关系的有向无环图（DAG）。

Argo Workflows 的主要优势是它能跑在任何 Kubernetes 集群上，与厂商无关。由于用容器而不是虚拟机或专用服务器，它轻量且高效；得益于 Kubernetes，任务可以根据负载轻松扩缩容。

Argo Workflows 的一些常见用例是标准 CI/CD 流水线，其中 workflow 可用来把不同工具粘合起来。另一个正在兴起的用例是作为数据处理流水线或 MLOps 工具，此时 Kubernetes 的可扩展性是巨大优势，而所有复杂性都被 Argo 抽象掉了。根据任务的具体硬件需求，Argo 可以配置成启动 CPU 或内存优化的 pod，从而在硬件成本上更高效。

Argo Workflows 提供的其他有用特性：

- 用于可视化 workflow 的全功能 UI
- 原生支持 HTTP、Git 和主流云服务等常见 artifact
- 用于审计的 workflow 归档
- 模板
- REST API

### Argo CD

[Argo CD](https://argoproj.github.io/cd/) 的推出是为了给持续部署流水线提供一个专用工具，而这正是社区成员使用 Argo Workflows 的一种常见方式。作为专为持续部署设计、而非像 Argo Workflows 那样作为通用 workflow 引擎的工具，Argo CD 为构建 CD 流水线提供了更多开箱即用的特性。

Argo CD 以一个 Kubernetes controller 的形式部署，它持续观察 Kubernetes 集群的状态，并与 Git 仓库配置中定义的期望状态比对。如果 Argo CD 检测到应用与期望配置已经不同步，它可以被设置为自动执行所需变更来修复 Kubernetes 集群，或者创建告警通知开发者手动处理。

这条「比对—纠偏」的循环，和「新版本怎么放量」是两件不同的事，下图把两者分开画：

{{< figure src="/images/posts/cncf/255-an-introduction-to-gitops-and-argo/02-reconcile-loop.svg"
    caption="内环是 Argo CD 的持续对账：Git 是期望状态，集群是实际状态，diff 不为空就同步。外环是 Argo Rollouts 的放量：判据来自监控指标，越界则回滚。" >}}

Argo CD 的其他特性：

- 支持 push 和 pull 两种部署模式
- 支持多种 Kubernetes manifest 格式——helm chart、jsonnet、YAML、customize 应用
- 用于管理的 UI 和 CLI
- 可管理[多个 Kubernetes 集群](https://www.influxdata.com/blog/deleting-production-steps-how-fix-it/)，并支持基于角色的访问控制
- Resource hook，可在 Argo CD 同步操作的不同阶段触发自定义脚本或与外部服务交互——PreSync、Sync、PostSync，以及同步失败时

### Argo rollouts

[Argo Rollouts](https://argoproj.github.io/rollouts/) 是一个把新部署安全推入生产的工具。Rollouts 的工作方式是让开发者有能力实施蓝绿部署和金丝雀部署之类的方式，把一小部分流量路由到最新版本的应用。如果监控指标正常、没有错误迹象，Argo Rollouts 会逐步增加流量，直到新版本应用完全部署到生产。

Argo Rollouts 与 ingress 和服务网格工具集成，以管理流经 Kubernetes 集群的流量。Rollouts 还与 Prometheus、Datadog、New Relic 和 InfluxDB 等监控工具集成。你可以定义一个要观察的指标，当 Argo Rollouts 发现响应时间或错误率等指标超过已定义的阈值时，就会回滚部署。

下面是一个配置示例，演示如何监控 Istio 报告并存储在 [InfluxDB](https://www.influxdata.com/products/influxdb/) 中的请求错误百分比；如果错误率超过 `successCondition` 字段中定义的值，部署就会失败：

```
apiVersion: argoproj.io/v1alpha1
kind: AnalysisTemplate
metadata:
  name: error-rate
spec:
  args:
  - name: application-name
  metrics:
  - name: error-rate
    successCondition: result[0] <= 0.01
    provider:
      influxdb:
        profile: my-influxdb-secret  # optional, defaults to 'influxdb'
        query: |
          from(bucket: "app_istio")
            |> range(start: -15m)
            |> filter(fn: (r) => r["destination_workload"] == "{{ args.application-name }}")
            |> filter(fn: (r) => r["_measurement"] == "istio:istio_requests_errors_percentage:rate1m:5xx")
```

### Argo events

[Argo Events](https://argoproj.github.io/events/) 是一个在 Kubernetes 上处理事件并针对这些事件采取自动化动作的框架。Argo Events 通过从事件源（Event Source）接收事件来工作，开箱支持 20 多种事件源，其中最流行的几种是：

- GitHub
- Kafka
- NATS
- MQTT
- Webhooks

也可以配置自定义事件源。一旦 Argo Events 收到事件，就会把它转换成符合 CloudEvent 规范的格式。这些事件由 Sensor 处理，Sensor 可以带自定义逻辑，用来判断是否要为该事件执行已定义的 Trigger。Trigger 就是 Sensor 通过该事件后实际会被执行的资源或工作负载。

一些常见的 Trigger：

- Serverless 函数（AWS Lambda）
- Argo Rollouts
- Argo Workflows
- Kafka 消息
- Slack 通知
- 自定义 HTTP 请求

Argo Events 在设计上非常灵活，目标是提供一个平台，让你能用自己偏好的工具轻松实现流程自动化。

## 收尾

希望这能帮你对 Argo 项目的各个组成部分建立起扎实的理解。虽然它以用于 CI/CD 和 GitOps 场景而闻名，但 Workflows 和 Events 这类工具也能用于各种其他任务。最大的好处之一是上手 Argo 相当容易，因为大多数开发者已经熟悉用于配置和定制 Argo 的那些工具。

---

## 总结

- **GitOps ≠ CI/CD 换个名字**：CI 负责构建产物，GitOps 负责让运行环境持续与仓库中的声明对齐。两者的判据不同——前者看「产物是否生成」，后者看「状态是否收敛」。原文强调的「配置是事实而非指令」，说的就是这个差别。
- **四个组件解决四类问题**：CD 解决「集群和 Git 不一致」，Rollouts 解决「新版本怎么安全放量」，Workflows 解决「一堆一次性任务怎么编排」，Events 解决「外部事件怎么进来触发动作」。它们可以组合，也可以单独用。
- **自动回滚依赖可观测数据**：Argo Rollouts 的判断完全建立在指标上（示例里是 Istio 的错误率写入 InfluxDB，再由分析模板查询），指标本身不准或延迟，回滚就不可信。这是这套方案最脆弱的环节。
- **Resource hook 是 CD 的逃生舱**：PreSync/Sync/PostSync 三个阶段加上同步失败时的钩子，让「迁移数据库」「刷新缓存」这类 Git 描述不了的动作有了插入点。
- **上手门槛低是真实优势**：各组件都用 Kubernetes CRD 表达，配置方式与团队已有的 YAML/Helm 技能重合，这是 Argo 能在 25,000+ 星的生态里快速铺开的重要原因。
