# 新的 Kubernetes Gateway API 及其使用场景

> 原文标题：The new Kubernetes Gateway API and its use cases
> 原文链接：https://www.cncf.io/blog/2022/08/16/the-new-kubernetes-gateway-api-and-its-use-cases/
> 发布日期：2022-08-16

---

## 核心要点

- Gateway API 是 SIG-Network 对 Ingress 的演进：把「只能靠厂商私有注解实现」的按 header 路由、流量加权、TCP/UDP 路由提升为规范内的一等能力。
- 设计目标有四条：角色导向（GatewayClass / Gateway / Route 分别对应基础设施提供方、集群运维、应用开发者）、可移植、表达力强、可扩展。
- 权重不是百分比而是相对值——同一条 route 内所有 backend 的权重之和才是分母，因此 90/10 与 9/1 等价，便于逐步调整灰度比例。
- 跨 namespace 路由让基础设施团队持有共享 Gateway、各业务团队自行管理 Route，权限可以按「某 namespace 内」精确收窄。
- 原文写作时（2022 年 8 月）多数实现仍处 beta，尚不能完全替代 Ingress；Flagger 已支持所有 Gateway API 实现，可用于 A/B、蓝绿与金丝雀。
- 各 Route 类型的 TLS 能力不同：HTTPRoute 只支持终止（terminated），TLSRoute 与 TCPRoute 支持透传（passthrough），UDPRoute 不支持 TLS。

## 导读

这篇文章回答的是一个具体的迁移问题：Ingress 已经够用，为什么社区还要再造一个 Gateway API，它多出来的东西到底解决什么场景。作者的结论是 Gateway API 通过角色拆分和类型化路由，把过去只能靠 service mesh 或厂商注解实现的流量能力搬回标准 API——加权分流、header 路由、TCP/UDP、跨 namespace 共享网关。读完你能拿到四类 Route 对象的能力边界、TLS 支持的对照表，以及一张「谁能改哪一层」的权限矩阵。

---

尽管 [Kubernetes](https://www.armosec.io/glossary/kubernetes/) 是一个庞大而复杂的开源项目，它仍然以惊人的速度持续演进。作为各类平台与方案的中心，Kubernetes 项目最大的挑战是保持厂商中立。这正是社区推出 **Kubernetes Gateway API** 的原因。

Gateway API 是 SIG-Network 社区的一个新项目，旨在通过一致且可扩展的接口增强服务网络能力，让多个厂商都能实现这些接口，从而为开发者社区提供更广泛的选择。

在本文中，我们将了解 Gateway API、它与 Ingress 有何不同，以及我们能用它做什么。

## Gateway API 与 Ingress 的差异

通常，部署完 Kubernetes 应用后，你需要把它暴露给最终用户。这通常通过 **[Ingress Controller](https://www.armosec.io/glossary/kubernetes-ingress/)** 这类构件来处理南北向流量。Ingress API 对象定义了外部流量到 Kubernetes Service 的路由与映射；它还提供负载均衡、SSL 终止和基于名称的虚拟主机。

许多现成的控制器，例如 [NGINX Ingress controller](https://www.armosec.io/glossary/kubernetes-nginx/) 和 HAProxy，都实现了 Ingress 接口。这些控制器通过提供更多特性（例如借助私有扩展实现高级负载均衡）来彼此区分。当前 Ingress API 的范围被刻意限制得很窄，以保证生态内更好的可移植性。

Gateway API 是 Ingress 的演进，它通过扩展 API 定义原生提供高级特性。其中一些特性过去由各家 Ingress 厂商作为私有扩展提供，但这些实现彼此并不一致。现在有了 Gateway API，许多这类能力将由多个厂商按同一份规范实现，用户因而可以在不同实现之间选择。

Gateway API 的重要新增包括 HTTP 与 TCP 路由、流量拆分，以及一种角色导向的方法，让集群管理员和开发者各自聚焦于与自己职责相关的配置。

## Kubernetes Gateway API 概念

SIG-Network 社区为 Gateway API 提出了以下设计目标，以改进 Ingress 资源：

- **角色导向（Role-oriented）**：用于管理 Kubernetes 服务网络的 API 资源应当对组织中的不同角色建模，让每个角色管理自己范围内的资源。
- **可移植（Portable）**：和 Ingress 一样，这些 API 也应当可移植，并拥有通用规范。
- **表达力强（Expressive）**：API 原生支持按 header 路由、流量加权等核心功能，而这些在 Ingress 里只能通过自定义注解实现。
- **可扩展（Extensible）**：API 的每一层都可以通过自定义资源扩展，从而对 API 结构做细粒度定制。

四条目标里，角色导向是最能解释「为什么需要新 API」的一条：它把一份 Ingress spec 里搅在一起的三类决策拆开了。

{{< figure src="/images/posts/cncf/242-the-new-kubernetes-gateway-api-and-its-use-cases/01-roles.svg"
    caption="角色导向的分层：基础设施提供方给出 GatewayClass，集群运维持有 Gateway，应用团队只在自己的 namespace 内写 Route，最底层的 Service 仍由应用自己负责。" >}}

Kubernetes API Gateway 其他值得注意的能力包括：

- **GatewayClasses**：把负载均衡的实现类型形式化，让用户清楚理解 Kubernetes 资源模型提供的各种能力。
- **共享网关与跨 namespace 支持**：允许按职责在团队之间做隔离。我们会在下一节进一步讨论。
- **类型化路由与类型化后端**：支持 HTTPRoute、TCPRoute、TLS、UDPRoute 等，覆盖所有协议。

那么问题来了：你能用 Gateway API 做什么？

## 高级流量路由与渐进式交付

Ingress 缺失的最重要能力之一就是高级流量路由。在此之前，这个问题要靠 service mesh 解决，这使方案变复杂，并与 mesh 的具体实现紧耦合。

下面我们介绍 Gateway API 原生提供的一些高级路由场景，这样你就不再需要 mesh 了。

### 简单 Gateway

这是用 Gateway 与 Route 暴露服务的最简单方式，两者由同一个所有者管理。负载均衡器由 Gateway controller 管理，它把到达服务的所有流量转发过去。这给了服务所有者自主权，让他们可以按自己的意愿暴露服务，这种模型与 Ingress 类似：

图 2：简单 Gateway 模式，流量经由负载均衡器流动。（来源：[Kubernetes Gateway API](https://gateway-api.sigs.k8s.io/)）

### HTTP 路由

HTTPRoute 允许你基于过滤器把流量路由到多个服务。下面的例子里，有两个 route 挂在同一个 gateway 上。

- **HTTPRoute foo-route**：所有匹配主机名 `foo.example.com` 与 `/login` 的流量都发往 `foo-svc`。
- **HTTPRoute bar-route**：来自主机 `bar.example.com/*` 的所有流量发往 `bar-svc`，而带有 header `env: canary` 的流量发往 `bar-svc-canary` 服务。

这种模型让你可以引入渐进式交付策略：

图 3：带多路径与基于 header 路由的 HTTP 路由。（来源：[Kubernetes Gateway API](https://gateway-api.sigs.k8s.io/)）

### HTTP 流量拆分

在这个模型里，你可以做加权流量路由，并与 A/B 或金丝雀策略组合，以简单的方式实现复杂的发布。在上图中，HTTPRoute 把流量按 90/10 拆分，分别发往 `foo-v1` 服务和 `foo-v2` 服务。

这里权重并不代表百分比。相反，单条 route 内所有 backend 的权重之和才是所有 backend 的分母。这样可以实现新版本的逐步放量：

图 4：*HTTP 流量拆分示例*（来源：[Kubernetes Gateway API](https://gateway-api.sigs.k8s.io/)）

你也可以通过「权重相同、但对 header 加过滤器」的方式实现基于 header 的路由。一条带 header `traffic=test` 的金丝雀 route 会被发往新服务 `foo-v2` 用于测试，从而在不影响 v1 流量的前提下实现更安全的发布：

图 5：基于 header 的路由（来源：[Kubernetes Gateway API](https://gateway-api.sigs.k8s.io/v1alpha2/guides/traffic-splitting/)）

### 跨 namespace 路由

在跨 namespace 路由中，你可以共享 gateway，并按团队控制各自的 route。例如在大型部署中，基础设施团队负责管理共享 gateway，而各个团队管理自己的 route。这让用户之间形成清晰的职责分离：

图 6：使用共享 gateway 模型的跨 namespace 路由（来源：[Kubernetes Gateway API](https://gateway-api.sigs.k8s.io/)）

下表中我们可以看到每种资源类型对应的角色与职责。例如基础设施提供方可以访问所有层，而应用开发者只能拥有指向自己服务的 route：

|  |  |  |  |
| --- | --- | --- | --- |
|  | **GatewayClass** | **Gateway** | **Route** |
| **Infrastructure Provider** | Yes | Yes | Yes |
| **Cluster Operator** | Sometimes | Yes | Yes |
| **Application Admins** | No | In specific namespaces | In specific namespaces |
| **Application Developers** | No | No | In specific namespaces |

### TLS

Gateway API 支持在客户端到服务之间的网络路径上的多个位置配置 TLS——上行与下行可以各自独立。取决于 listener 配置，可以使用不同的 TLS 模式与 route 类型；同时也支持与 cert-manager 集成：

图 7：上行与下行的 TLS 配置（来源：[Kubernetes Gateway API](https://gateway-api.sigs.k8s.io/v1alpha2/guides/tls/)）

下面这张表来自官方文档，说明了每种对象应在何时使用，以及各自提供的 TLS 支持：

|  |  |  |  |  |
| --- | --- | --- | --- | --- |
| **Object** | **OSI Layer** | **Routing Discriminator** | **TLS Support** | **Purpose** |
| HTTPRoute | Layer 7 | Anything in HTTP Protocol | Terminated only | HTTP and HTTPS routing |
| TLSRoute | Between Layer 7 and Layer 4 | SNI or other TLS properties | Passthrough or terminated | Routing of TLS protocols including HTTPS where inspection of the HTTP stream is not required |
| TCPRoute | Layer 4 | Destination port | Passthrough or terminated | Allows for forwarding of a TCP stream from the listener to the backends |
| UDPRoute | Layer 4 | Destination port | None | Allows for forwarding of a UDP stream from the listener to the backends |

### TCP 路由

你可以用 Gateway API 实现许多协议，包括对 TCPRoute 的支持。gateway 下的 listener 需要在配置中设置 `protocol: TCP` 才能启用 TCP 路由并管理 TCP 流量。

> 💡 **译注**：先把「TLS 支持」这一列读成「这一层能不能看到并改写内容」。HTTPRoute 只支持 terminated，是因为它必须解密后才能按 path、header 做七层过滤；TLSRoute 用 SNI 做判别，本来就不需要解密，所以既能透传也能终止；UDPRoute 之所以 TLS 支持为 None，是因为 QUIC 之类的协议把加密握手下沉到了传输层自身，网关无从插手。选 route 类型实际上是在选「你要不要看流量内容」。

## 与渐进式交付工具的集成

结合各种高级流量路由能力，API Gateway 目前还提供了与 Flagger 的集成——Flagger 是一个渐进式交付工具，支持 A/B、蓝绿和金丝雀等高级部署策略。它与 Gateway API 的[所有实现都兼容](https://www.cncf.io/blog/2022/04/11/flagger-adds-gateway-api-support/)。

### 可移植性

引入 Gateway API 的主要初衷，是让各方案提供的 Ingress 能力保持一致。这也带来了可移植性：当你把工作负载迁移到其他提供方，或编写多云方案时，它可以以同样的方式工作，不需要对规范做大量改动。

## Kubernetes Gateway API 演示

有许多厂商正在推进 Gateway API 实现，例如 Contour、Emissary-Ingress、GKE 和 Traefik。你可以[在这里](https://gateway-api.sigs.k8s.io/implementations/)获取实现列表。只是要记住，其中大多数仍处于 beta，尚未真正可用于生产。

## 结论

Kubernetes Gateway API 已经演进为面向实现者（基础设施提供方、集群运维、应用开发者）的表达力强、可移植、可扩展的 API 规范。尽管目前它还不是 Ingress 的完整替代，但你应当尽可能使用 Gateway API，因为它为开发者提供了更多选项，而且不需要引入大量注解或不可移植的改动。

此外，service mesh 与 Ingress controller 领域的所有项目都已实现 Gateway API，Flagger、cert-manager 等工具同样如此——随着它在 CNCF 生态中越来越流行，你可以预期还会有更多项目加入。上面讨论的大多数实现都处于 beta，但预计很快会 GA。想进一步了解 Gateway API 晋级 beta 及其 GA 发布计划，请查看 KubeCon + CloudNativeCon Europe 2022 上的[这场演讲](https://kccnceu2022.sched.com/event/ytrD/gateway-api-beta-to-ga-rob-scott-google-nick-young-vmware)。

---

## 总结

- **Gateway API 的价值主要不在「功能更多」，而在「把能力放进了规范」**：以前 header 路由、加权分流是各家 Ingress 注解的方言，写下去就锁死了实现；现在这些是 API 字段，换实现不用重写清单。这是可移植性的实际含义，也是评估迁移收益时该盯的点。
- **角色拆分是它最强的约束，也是最容易被用错的地方**：GatewayClass（提供方）/ Gateway（平台）/ Route（应用）三层让权限可以被切得很细，但反过来要求组织里真的存在这三种角色。小团队里同一个人兼任三层时，这套模型只是在增加对象数量。
- **权重的语义要提前和团队对齐**：`90/10` 与 `9/1` 等价，因为分母是同一条 route 内的权重总和。这意味着在一条已有 90/10 的 route 里再加一个 backend，会把原有版本的实际占比稀释，灰度比例不是「加一个 10%」那么简单。
- **TLS 能力按 Route 类型断层**：需要按 header 路由就必须终止 TLS（HTTPRoute）；要透传就只能用 TLSRoute/TCPRoute，此时网关看不到路径与 header。想「既透传又按路径分流」在这个模型里做不到，得改用 mesh。
- **2022 年 8 月的现实是 beta**：原文明确说多数实现未达生产可用，且 Gateway API 尚不能完整替代 Ingress。是否现在就迁，取决于你能否接受 API 版本在 beta 期间变动（`v1alpha2` → `v1beta1` → `v1` 的路径上字段会改名）。
- 容易踩的坑：把 Gateway 当成 Namespace 内的资源来规划。Gateway 是集群级或按 namespace 授权共享的对象，跨 namespace 引用 backend 还需要 ReferenceGrant 之类的显式授权——不配这一步，route 会静默不生效。

一句话概括：Gateway API 用「谁能改哪一层」的权限模型，换来了 Ingress 一直缺的表达力，代价是 beta 期的 API 波动与更长的学习曲线。
