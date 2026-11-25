# 看见你的 Serverless：Headlamp 的 Knative 插件

> 原文标题：See your serverless: introducing the Headlamp plugin for Knative
> 原文链接：https://kubernetes.io/blog/2026/06/25/headlamp-knative-plugin/
> 发布日期：2026-06-25
> 原文作者：Mudit Maheshwari（independent）、Kahiro Okina（Craftsman Software, Inc.）

---

## 核心要点

- 新发布的 Headlamp Knative 插件（当前版本 `0.3.0-beta`）把 KService、Revision、DomainMapping、ClusterDomainClaim 的列表与详情视图直接装进 Headlamp，日常排障不必在 `kn`、`kubectl` 和 UI 之间来回切换。
- KService 详情页带 **Edit Mode**，可就地改流量切分比例与 autoscaling annotation；保存前会校验流量合计为 100%、tag 不重复。
- 插件同时读取 `config-autoscaler` 与 `config-defaults` 两个 ConfigMap，把「KService 上显式配置」与「回落集群默认」的 autoscaling 生效值并排展示。
- 搭配 Headlamp 的 Prometheus 插件后，KService 与 Revision 详情页会渲染请求速率、延迟、资源利用率曲线；per-revision 的请求速率拆解可用于验证一次正在进行的流量切分。
- 安装只需三步：集群中已装 Knative → 在 Headlamp Desktop 的 Plugin Catalog 搜索 Knative 并安装 → 重载 Headlamp。

## 导读

Knative 把 serverless 能力带进 Kubernetes，代管流量路由、自动伸缩与 Revision 生命周期，代价是运维视角被拆散在多个工具里。Headlamp 是 Kubernetes SIG 的 UI 项目，强项恰是把集群资源画成一张关系图，于是两者被接了起来：Knative 的 CRD 现在也能进 map view。这篇短文是插件作者在 LFX mentorship 期间的成果巡览，从资源关系图、流量切分、自动伸缩配置一路讲到 Prometheus 指标与三步安装。读完你能判断：这套 UI 是否值得替换掉你手上那几个 `kubectl` 别名。

---

[Headlamp](https://headlamp.dev/) 是一个开源、可扩展的 Kubernetes SIG UI 项目，设计目标是让你浏览、管理和调试集群资源。

[Knative](https://knative.dev/) 把 serverless 工作负载带进 Kubernetes，负责流量路由、自动伸缩和 Revision 管理，让团队可以部署与迭代，而不必跟基础设施缠斗。但日常运维 Knative 工作负载并不轻松：为了拼出一张完整的运行图景，你还得在 `kn` CLI、`kubectl` 和 Kubernetes UI 之间来回跳。

我们做了 [Headlamp Knative 插件](https://github.com/headlamp-k8s/plugins/tree/main/knative)来补上这道缝：让运维人员在一个地方完成对工作负载的查看、理解与操作。这个插件是 LFX mentorship 的产出。下面是我们交付内容的巡览。

下面是 Knative 插件在 Headlamp 中的一段简短演示：

## 把 Knative 资源接入 Headlamp 的 map view

Headlamp 的资源映射同样适用于 Knative CRD。你能在一张图里看清 KService、Revision、DomainMapping 彼此之间的关联。

## KService 管理：编辑流量切分、重启 Pod、查看日志

KService 是 Knative 的顶层资源：它管理 Route、Configuration、Revision 的生命周期，以及运行并暴露一个应用所需的全部东西。

插件为 KService 提供完整的详情视图，并带一个 **Edit Mode** 开关，用来在线修改流量切分、autoscaling annotation 等。常见动作——查看 YAML、打开日志、触发重新部署、重启后端 Pod——都放在页头，并按你当前的 RBAC 权限决定是否出现。

{{< figure src="/images/posts/kubernetes/743-headlamp-knative-plugin/01-kservice-model.svg" caption="KService 与它管辖的三类子资源：Route 承担对外入口并把流量分给 Revision，Configuration 记录期望模板且每次变更生成新的 Revision，Revision 是不可变快照、也是流量切分的实际单位。" >}}

## 流量切分：跨 Revision 路由，支撑灰度和测试

Knative 支持把流量路由到同一服务的多个 Revision。这对金丝雀发布、灰度上线、带 tag 的预览 URL 以及 A/B 测试都很有用。

插件会显示每个 Revision 分到的流量、最新的 ready Revision、就绪状态、age 以及已配置的 tag。在编辑模式下，你可以就地调整百分比和 tag。保存前插件会校验流量合计为 100%、tag 不重复。带 tag 的路由如果报告了 URL，会渲染成可点击的链接。

## 自动伸缩配置：查看生效值与集群默认值

Knative 的 autoscaler 支持一系列设置：并发目标、target utilization、RPS 目标、min/max scale、initial scale、stable window、scale-down delay 等。任一工作负载的生效值，都是 KService 级 annotation 与集群级 ConfigMap 共同作用的结果。

插件读取 `config-autoscaler` 与 `config-defaults`，按 KService 就地展示生效配置，让你一眼看出某项设置是显式配置的，还是回落到了集群默认值。

> 💡 **译注**：为什么必须把「生效值」单独拆出来看？Knative 的 autoscaling 参数分两层生效：集群级 ConfigMap（`config-autoscaler`、`config-defaults`）提供全局默认，KService 上的 annotation 做单服务覆盖。线上实际行为来自两层叠加后的结果，只看其中一层很容易误判——比如觉得某个并发目标「没生效」，其实是被 KService annotation 覆盖掉了，或者反过来，以为改的是全局其实只改了一个服务。

## Prometheus 指标：监控请求速率、延迟与资源利用率

配合 [Headlamp 的 Prometheus 插件](https://github.com/headlamp-k8s/plugins/tree/main/plugins/prometheus)使用时，插件会在 KService 与 Revision 详情页渲染请求速率、延迟和资源利用率曲线。per-revision 的请求速率拆解，在验证一次进行中的流量切分时尤其有用。

## 其他 CRD 的仪表盘

插件还包含 Revision、DomainMapping、ClusterDomainClaim 的列表与详情视图，以及一个集群级的 Networking 概览（读取 `config-network` 与 `config-gateway`，展示生效的 ingress class、网关设置与后端服务）。这些视图让运维人员不必离开 Headlamp，就能掌握 Knative 的整体状态。

## 如何在 Headlamp 中安装 Knative 插件

1. 确认集群中[已安装 Knative](https://knative.dev/docs/install/)。
2. 在 Headlamp Desktop 中打开 **Plugin Catalog**，搜索 Knative，点击 Install。
3. 重载 Headlamp，侧边栏会出现一个新的 Knative 入口。

开发或源码级安装，见 [Knative 插件 README](https://github.com/headlamp-k8s/plugins/tree/main/plugins/knative)。当前版本是 [**0.3.0-beta**](https://github.com/headlamp-k8s/plugins/releases/tag/knative-0.3.0-beta)。

## 分享你的反馈

我们很希望听到 Knative 运维者和用户的反馈。遇到 bug，或者希望支持某个我们还没覆盖的工作流，[请开 issue](https://github.com/headlamp-k8s/plugins/issues)。也可以在 [Kubernetes Slack 的 #headlamp 频道](https://kubernetes.slack.com/archives/headlamp)找到我们。

## 总结

- **它解决的是「视角割裂」，不是「功能缺失」**：Knative 的资源模型本身没变，插件把 KService、Revision、DomainMapping 之间的关系、生效配置和指标收进一页，省掉的是在 `kn`、`kubectl`、UI 之间反复重建上下文的时间。
- **写操作有护栏**：Edit Mode 允许直接改流量切分，但保存前会校验流量合计 100% 与 tag 唯一，且页头动作随 RBAC 权限收敛，不会绕过集群的授权模型。
- **autoscaling 的坑在「两层叠加」**：排障时先分清某个值来自 KService annotation 还是集群 ConfigMap，否则容易把默认值当成失效。
- **搭配 Prometheus 插件才完整**：没有指标时，per-revision 流量切分只能看「配了多少」，看不出「实际走过去多少」。
- **当前版本 `0.3.0-beta`**：适合先在测试集群试用，再决定是否纳入日常运维入口。
