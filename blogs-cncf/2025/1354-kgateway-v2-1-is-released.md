# kgateway v2.1 发布！

> 原文标题：Kgateway v2.1 is released!
> 原文链接：https://www.cncf.io/blog/2025/11/18/kgateway-v2-1-is-released/
> 发布日期：2025-11-18

---

## 核心要点

- kgateway v2.1 首次集成开源项目 **agentgateway**，作为面向 LLM、MCP 工具、AI Agent 与推理工作负载的数据面；该支持在本版本中处于 **beta**。
- 随之而来的是方向性调整：**基于 Envoy 的 AI Gateway 与 Inference Extension 已进入弃用流程**，计划在 **v2.2** 移除；Envoy-based Gateway 继续服务 API 网关场景。
- 一致性与兼容性：kgateway 现已完全符合 **Kubernetes Gateway API 1.3.0** 与 **Inference Extension 1.0.0**，一致性测试报告可查。
- 策略能力增强：**全局策略挂载**（用 label selector 跨命名空间挂载）、extAuth / extProc 策略的**深度合并**并可用 `kgateway.dev/policy-weight` 注解控制优先级。
- 流量与韧性补齐了一整批能力：HPA、Dynamic Forward Proxy（DFP）、三种会话亲和（切换默认负载均衡算法、一致性哈希、会话保持）、重试与超时（含 per-try / idle / idle-stream）、outlier detection 被动健康检查。
- 新增 Grafana 运维看板（需安装 OTel stack），可查看翻译与 reconcile 耗时、操作总数、集群资源数量与延迟；本版本包含 **42 位贡献者的 602 次贡献**。

## 导读

网关这个品类正在被 AI 流量重新切分。传统 API 网关处理的是 HTTP 路由、鉴权、限流；而一个 LLM 请求要面对的是模型端点、token 流式返回、MCP 工具调用、A2A 代理之间的握手——语义完全不同。kgateway v2.1 的选择很直接：另造一个数据面（agentgateway）专职干这件事，让 Envoy 退回它擅长的 API 网关本职，并明确给出弃用时间表（v2.2 移除 AI 相关能力）。这篇文章是发布公告，除了这条主线，还塞进了一长串 day-2 运维能力的补齐——全局策略、深度合并、HPA、DFP、会话亲和、outlier detection。如果你正在选型或已经在跑 kgateway，重点看「弃用」那一节和 1.3.0 一致性这两个信号。

---

[kgateway](https://kgateway.dev/) 是 Kubernetes Gateway API 的一个开源实现，它把 ingress、API 网关、服务网格和 AI 网关能力统一在一个模块化的控制面中。它面向性能与灵活性而构建，可在任意环境中为传统、云原生以及 AI 驱动的工作负载提供安全防护与流量管理。

我们很高兴地宣布 kgateway v2.1 发布——这个版本带来了大量新特性与改进。以下是 kgateway 团队想重点介绍的若干更新！

## 🌟 kgateway 2.1 有哪些新东西？

### agentgateway 集成

这个版本标志着一个重要里程碑——它是首个集成开源项目 [agentgateway](https://agentgateway.dev/) 的版本！agentgateway 是一个高可用、高可扩展的数据面，为 LLM、MCP 工具、AI Agent 和推理工作负载提供 AI 连接能力。作为这次演进的一部分，我们开始弃用基于 Envoy 的 AI Gateway 与基于 Envoy 的 Inference Extension，因为所有相关功能现在都已通过 agentgateway 原生实现。你仍然可以继续把 Envoy-based Gateway 用于 API 网关场景。

在此版本中，agentgateway 支持处于 **beta** 阶段。如果你要试用 `agentgateway` `GatewayClass`，我们建议关注 beta 发布渠道，以便在实现不断完善的过程中及时了解改进、缺陷修复和破坏性变更。

要开始使用 agentgateway，只需用以下 Helm values 安装 kgateway：

```
agentgateway:
  enabled: true
```

然后创建一个使用 `agentgateway` `GatewayClass` 的 Gateway，如下所示：

```
kubectl apply -f- <<EOF
kind: Gateway
apiVersion: gateway.networking.k8s.io/v1
metadata:
  name: agentgateway
  namespace: kgateway-system
  labels:
    app: agentgateway
spec:
  gatewayClassName: agentgateway
  listeners:
  - protocol: HTTP
    port: 8080
    name: http
    allowedRoutes:
      namespaces:
        from: All
EOF
```

现在你就可以试用 agentgateway 了。请查阅 [agentgateway 指南](https://kgateway.dev/docs/latest/agentgateway/)，了解如何把流量路由到 LLM 提供商、MCP 工具服务器或 AI Agent。

下图是 kgateway 控制面与数据面的关系：

{{< figure src="/images/posts/cncf/1354-kgateway-v2-1-is-released/01-plane.svg"
    caption="控制面把 Gateway API 资源翻译成数据面配置；v2.1 起数据面多了一种选择——AI 流量走 agentgateway，传统 API 网关流量仍走 Envoy。" >}}

查看随附的示例，其中演示了 agentgateway 如何连接 MCP 服务器与 A2A agent（原文此处为内嵌视频）。

### K8s GW API 1.3.0 与 Inference Extension 1.0.0

kgateway 现已完全符合 Kubernetes Gateway API 1.3.0 版本与 Inference Extension 1.0.0 版本。详情请查阅一致性测试报告：

- [Kubernetes Gateway API](https://github.com/kubernetes-sigs/gateway-api/tree/main/conformance/reports/v1.3.0/kgateway)
- [Inference Extension](https://github.com/kubernetes-sigs/gateway-api-inference-extension/tree/main/conformance/reports/v1.0.2/gateway/kgateway)

> 💡 **译注**：一致性（conformance）报告不只是一张「合格证」。Gateway API 的一致性测试会逐条跑规范里定义的用例——支持的协议、header 匹配语义、路由优先级、跨命名空间引用等——所以「通过 v1.3.0」实际意味着你可以放心地把上游文档里的 YAML 直接拿过来用，而不用先猜这个实现到底实现了规范的哪一半。选型时这张报告比功能列表更值得看。

### 全局策略挂载

默认情况下，策略必须挂载到同命名空间内的资源上。现在你可以启用一个特性，为策略创建一个全局命名空间。这些全局策略可以通过 label selector 挂载到集群中任意命名空间的资源上。更多信息见[全局策略挂载](https://kgateway.dev/docs/latest/about/policies/global-attachment/)文档。

### extAuth 与 extProc 策略的深度合并

现在你可以对 extAuth 和 extProc 策略应用深度合并。此外，你可以使用 `kgateway.dev/policy-weight` 注解来确定多条 extAuth 与 extProc 策略合并时的优先级。更多信息见[策略合并期间的优先级](https://kgateway.dev/docs/latest/about/policies/merging/#policy-priority-during-merging)。

### 更多代理 Pod 模板定制项

kgateway 现在提供了更多用于定制网关代理默认 Pod 模板的选项，包括 `nodeSelectors`、`affinity`、`tolerations`、`topologySpreadConstraints` 和 `externalTrafficPolicy` 的配置。

更多信息见[定制网关](https://kgateway.dev/docs/latest/setup/customize/)。要查看所有可改的字段值，请参阅 GatewayParameters API 中的 [PodTemplate 参考](https://kgateway.dev/docs/latest/reference/api/#pod)。

### 水平 Pod 自动扩缩

你可以为 kgateway 接入自己的 Horizontal Pod Autoscaler（HPA）插件。这样，你就能根据 CPU 或内存占用等阈值，自动扩缩 kgateway 控制面与数据面的 Pod。详见[水平 Pod 自动扩缩（HPA）](https://kgateway.dev/docs/latest/setup/hpa/)。

### 动态正向代理

现在你可以把网关代理配置为使用 Dynamic Forward Proxy（DFP）过滤器。该过滤器让代理可以充当通用的 HTTP(S) 正向代理，而无需预先配置所有可能的上游主机。DFP 会在请求时通过 DNS 动态解析上游主机。详见[动态正向代理（DFP）](https://kgateway.dev/docs/latest/traffic-management/dfp/)。

### 会话亲和

现在你可以为基于 Envoy 的网关代理配置不同类型的会话亲和：

- [修改默认负载均衡算法](https://kgateway.dev/docs/latest/traffic-management/session-affinity/loadbalancing/)：默认情况下，进来的请求会被转发到请求数最少的实例。你可以改变这一行为，改用轮询或随机算法把请求转发到后端服务。
- [一致性哈希](https://kgateway.dev/docs/latest/traffic-management/session-affinity/consistent-hashing/)：通过一致性哈希算法，在客户端与后端服务之间建立软会话亲和。
- [会话保持](https://kgateway.dev/docs/latest/traffic-management/session-affinity/session-persistence/)：建立「强」会话亲和或粘性会话，确保某客户端在一个会话周期内的流量始终被路由到同一个后端实例。

### 增强的重试与超时能力

基于 Envoy 的网关代理的重试与超时能力得到了增强。更多信息请查阅以下指南：

- [请求重试](https://kgateway.dev/docs/latest/resiliency/retry/)
- [请求超时](https://kgateway.dev/docs/latest/resiliency/timeouts/)
- [每次尝试的超时](https://kgateway.dev/docs/latest/resiliency/timeouts/per-try-timeout/)
- [空闲超时](https://kgateway.dev/docs/latest/resiliency/timeouts/idle/)
- [空闲流超时](https://kgateway.dev/docs/latest/resiliency/timeouts/idle-stream/)

### 借助 outlier detection 实现被动健康检查

现在你可以配置被动健康检查，并通过 outlier detection 策略把不健康的主机从负载均衡池中移除。outlier detection 策略会设定若干条件——例如重试次数和驱逐比例——kgateway 据此判断某个服务是否不健康。当检测到不健康的服务时，该策略定义如何把这个服务从健康目标池中移除，不再向它发送流量。更多信息见 [outlier detection](https://kgateway.dev/docs/latest/resiliency/outlier-detection/)。

### 全新的 kgateway 运维看板

当你安装 [OTel stack](https://kgateway.dev/docs/latest/observability/otel-stack/) 后，就可以使用全新的 Grafana kgateway 运维看板。该看板一眼呈现重要指标，例如翻译与 reconcile 耗时、操作总数、集群中的资源数量以及延迟。

看看下面这段演示，涵盖 kgateway 在全局策略挂载、HPA、监控与可观测性方面的部分新特性（原文此处为内嵌视频）。

## 🗑️ 已弃用或已移除的特性

基于 Envoy 的网关代理对 AI Gateway 与 Inference Extension 的支持已弃用，并计划在 2.2 版本中移除。如果你想使用 AI 能力，请改用 [agentgateway 代理](https://kgateway.dev/docs/latest/agentgateway/)。关于我们为什么认为 agentgateway 更适合作为 agentic AI 与 MCP 工作负载的网关，请查阅[这篇博客](https://www.solo.io/blog/why-do-we-need-a-new-gateway-for-ai-agents)。

下图对比了 v2.1 之后两种数据面的分工：

{{< figure src="/images/posts/cncf/1354-kgateway-v2-1-is-released/02-planes-compare.svg"
    caption="Envoy 退回 API 网关本职（会话亲和、重试、outlier detection 等增强仍在这里），AI 相关能力整体迁往 agentgateway；迁移窗口是 v2.1 到 v2.2。" >}}

## 发布说明

kgateway v2.1 发布的完整细节请查阅[发布说明](https://kgateway.dev/docs/latest/reference/release-notes/)。

## 可用性

准备好开始了吗？在 [GitHub](https://github.com/kgateway-dev/kgateway/releases) 下载最新版本，然后查阅我们的[快速开始指南](https://kgateway.dev/docs/latest/quickstart/)来安装 kgateway。

## 感谢贡献者！

kgateway v2.1 版本包含来自 42 位贡献者的 602 次贡献。查看 v2.1 发布周期的[项目开发统计](https://kgateway.devstats.cncf.io/d/74/contributions-chart?orgId=1&from=1743415325326&to=1760332256701)。我们向所有[贡献者](https://github.com/kgateway-dev/kgateway/graphs/contributors?from=4%2F1%2F2025&to=10%2F10%2F2025)致以诚挚感谢！

这个版本也标志着 kgateway 首次参与 [LFX Mentorship Program](https://lfx.linuxfoundation.org/tools/mentorship/)！我们的学员在项目的多项工作中做出了贡献，包括 kgateway 的自动化规模测试、改进生态集成文档、AI 扩展的 OpenTelemetry 可观测性，以及 agentgateway 的可观测性改进。我们当前 Term 3 的学员之一 Aryan Parashar 也参与撰写了本文！

## 参与其中

参与 kgateway 最简单的方式是加入我们的 [Slack](https://kgateway.dev/slack/) 和[社区会议](https://github.com/kgateway-dev/community?tab=readme-ov-file#community-meetings)。

感谢你一直以来的反馈与支持！

---

## 总结

- **这次发布的主线是一次架构分叉，而不是功能堆叠**：kgateway 从此有两个数据面，Envoy 管 API 网关，agentgateway 管 AI。判据很简单——流量是不是 LLM / MCP / Agent 相关。
- **迁移有硬截止**：AI Gateway 与 Inference Extension 的 Envoy 实现在 v2.1 弃用、v2.2 移除。现在还在用 Envoy 跑 AI 路由的部署，窗口只剩一个版本。
- **beta 二字要当真**：agentgateway 在 v2.1 是 beta，意味着 `GatewayClass` 的行为、CRD 字段都可能变；生产使用前先跟 beta 发布渠道，别把 `latest` 文档当成契约。
- **一致性达标是选型的硬指标**：完全符合 Gateway API 1.3.0 与 Inference Extension 1.0.0，说明上游规范里的用法基本可以直接套用，不必读实现源码猜语义。
- **day-2 运维能力这次补得比较齐**：全局策略挂载解决了跨命名空间策略的痛点，`kgateway.dev/policy-weight` 让多条 extAuth/extProc 策略的合并顺序可预测，HPA + outlier detection + 会话亲和补齐了生产必需的三件事。
- 一个容易忽略的细节：新的运维看板需要安装 OTel stack 才有数据，如果你只装了 kgateway，看不到任何指标。
