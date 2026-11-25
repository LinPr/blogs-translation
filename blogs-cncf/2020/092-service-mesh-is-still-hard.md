# Service Mesh 依然很难

> 原文标题：Service mesh is still hard
> 原文链接：https://www.cncf.io/blog/2020/10/26/service-mesh-is-still-hard/
> 发布日期：2020-10-26
> 原文作者：Lin Sun（IBM 高级技术职员，KubeCon + CloudNativeCon NA Virtual 赞助商客座文章）

---

## 核心要点

- 「Service Mesh 变简单了」只对 **platform owner** 成立：控制面组件合并、认证/授权策略可按任意 scope 下发、入口网关可配置 TLS 而把路由下放给 service owner；**service owner** 一旦落到非主流场景，学习曲线依旧陡峭。
- 注入 sidecar 可能让应用**立刻起不来**：Zookeeper 默认监听 Pod IP，而 Istio 等 mesh 要求进程监听 `127.0.0.1`，结果 Zookeeper 集群选不出 leader、Pod 反复重启。上游已为 Zookeeper、Cassandra、Elasticsearch、Redis、Apache NiFi 补了绕行配置。
- Kubernetes 没有声明容器依赖的标准方式，sidecar 可能晚于应用容器启动、或早于应用容器停止；Sidecar KEP 尚未在任何版本落地，Istio 只能先用「延迟应用启动直到 sidecar ready」这个全局开关兜住。
- **零配置可行，零代码改动不可行**：至少要传播 trace header、重新审视业务代码里的重试与超时、并保证应用发的是明文流量好让 sidecar 升级成 mTLS。
- 一条请求在 mesh 里要穿过 **3 个连接池**（源容器→源 sidecar→目标 sidecar→目标容器），非 mesh 世界只有 1 个，每个连接池的超时/重试都必须单独配。
- Envoy 的 `idle_timeout` 至少有三层（HTTP 协议级、stream 级、route 级可覆盖），`retries` 指的是**允许的最大重试次数**而非实际重试次数——实际次数取决于重试条件、路由 timeout、重试间隔，且必须落在请求总超时和 retry budget 之内。

## 导读

这篇回答的是「Service Mesh 都已经 GA、都在讲易用性了，为什么用户还是上不去手」。作者 Lin Sun 与 Linkerd 的 William Morgan 在 ServiceMeshCon EU 上合讲了一场同题演讲，她把两人达成的共识拆成五条具体的「难」：不知道该不该上 mesh、注入 sidecar 就把服务打挂、启停顺序没有标准、零代码改动不成立、以及客户端与服务端超时重试配置的语义陷阱。每一条都配了真实案例（Zookeeper 选主失败、Istio 1.5 的 istiod 单体化、appProtocol 字段）。读完之后你能判断自己的组织卡在哪一条上，也能明白为什么「业务代码一行不改」这种宣传语在 mesh 里必须打折。

---

今年 8 月的 ServiceMeshCon EU 上，来自 [Linkerd](https://linkerd.io/) 的 [William Morgan](https://twitter.com/wm) 和我做了一场联合演讲，题目叫 [service mesh is still hard](https://servicemeshconeu20.sched.com/event/abaN/service-mesh-is-still-hard-the-things-we-all-did-wrong-tales-of-woe-lin-sun-ibm-william-morgan-buoyant)。William 详细讲了 Linkerd 的改进，我讲了 [Istio](https://istio.io/) 的改进。很明显，两个项目都在努力让用户更容易采用 Service Mesh。

Service Mesh 比一两年前成熟多了，但对用户来说它依然很难。围绕 Service Mesh 有两类技术角色：platform owner 和 service owner。platform owner 也叫 mesh admin，拥有服务平台的、并为 service owner 制定采用 Service Mesh 的整体策略与实施方案。service owner 则拥有 mesh 中的一个或多个服务。

对 platform owner 来说，用 Service Mesh 确实变容易了，因为各项目都在实现各种手段来简化网络配置、安全策略配置以及整个 mesh 的可视化。举例来说，在 Istio 里，platform owner 可以在自己偏好的任意 scope 上设置 Istio 的认证策略或授权策略。platform owner 可以配置入口网关在 host/port/TLS 上的相关设置，同时把目标服务真正的路由行为与流量策略下放给 service owner。那些实现的是久经验证的常见场景的 service owner，正从 Istio 的易用性改进中受益，能轻松把微服务接入 mesh。而那些实现的是不那么常见场景的 service owner，仍然要面对陡峭的学习曲线。

我认为 Service Mesh 依然难，原因如下：

#### 1. 缺少清晰的指引告诉你到底需不需要 Service Mesh

在用户开始评估多个 Service Mesh、或者深入某一个 Service Mesh 之前，他们需要一份指引来判断 Service Mesh 能不能帮上忙。遗憾的是，这并非一个简单的「是/否」问题。要考虑的因素有很多：

- 你的工程组织有多少人？
- 你有多少个微服务？
- 这些微服务用什么语言写？
- 你有采用开源项目的经验吗？
- 你的服务跑在什么平台上？
- 你需要 Service Mesh 提供哪些特性？
- 对某个具体的 Service Mesh 项目来说，这些特性稳定吗？

更麻烦的是，答案对不同 Service Mesh 项目可能不一样。即使在 Istio 内部也是如此：在 Istio 1.5 之前的版本里，我们用微服务方式拆分以便充分利用 mesh，但后来决定把[多个 Istio 控制面组件合并成一个单体应用](https://istio.io/latest/blog/2020/istiod/)以降低运维复杂度。在那个场景下，跑一个单体服务比跑四五个微服务更合理。

#### 2. 注入 sidecar 之后你的服务可能立刻挂掉

去年感恩节，我在帮一位用户用最新的 Zookeeper Helm chart 把 [Zookeeper](https://zookeeper.apache.org/) 服务跑进 mesh。Zookeeper 以 Kubernetes [StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) 的形式运行。我一尝试给每个 Zookeeper Pod 注入 envoy sidecar 代理，Zookeeper Pod 就跑不起来了，一直重启，因为它们无法完成选主、也无法在成员之间通信。默认情况下，Zookeeper 监听 Pod IP 来做服务器之间的通信。然而 Istio 和其他 Service Mesh 要求进程监听的地址是 localhost（127.0.0.1），这就导致 Zookeeper 服务器之间没法互相通信。

与上游社区一起，我们为 Zookeeper 补了一份[配置绕行方案](https://istio.io/latest/faq/applications/#zookeeper)，同样处理了 Cassandra、Elasticsearch、Redis 和 Apache NiFi。我相信还有别的应用与 sidecar 不兼容。如果你知道，请告知社区。

#### 3. 你的服务在启动或停止时可能表现异常

应用容器有可能先于 sidecar 启动，从而导致应用失败。停止时也有类似的挑战：sidecar 可能先于应用容器被停掉。

Kubernetes 缺少一种声明容器依赖关系的标准方式。社区里有一个 [Sidecar Kubernetes Enhancement Proposal](https://github.com/kubernetes/enhancements/issues/753)（KEP），但它还没有在任何 Kubernetes 版本中实现，特性要稳定下来还需要时间。在这个空窗期里，service owner 可能会在启动或停止时观察到意料之外的行为。

为了缓解这个问题，Istio 实现了一个全局配置项，让 platform owner 可以[延迟应用启动直到 sidecar 就绪](https://medium.com/@marko.luksa/delaying-application-start-until-sidecar-is-ready-2ec2d21a7b74)。Istio 很快也会允许 service owner 在 Pod 级别配置这一项。

#### 4. 对你的服务而言，零配置是可能的，但零代码改动不可能

Service Mesh 项目的主要目标之一，是让 service owner 做到零配置。像 Istio 这样的项目加入了智能协议探测，帮助识别协议、简化接入 mesh 的体验，不过我们在生产环境仍然建议用户显式声明协议。随着 Kubernetes 增加了 [appProtocol](https://kubernetes.io/docs/concepts/services-networking/service/#application-protocol) 设置，service owner 现在有了标准方式来为运行在较新 Kubernetes 版本（例如 1.19）上的 Service 配置应用协议。

但要想充分释放 Service Mesh 的能力，很遗憾，零代码改动是不可能的。

- 为了让 service owner 和 platform owner 能正确观测服务链路，在服务之间[传播 trace header](https://istio.io/latest/faq/distributed-tracing/#how-to-support-tracing) 至关重要。
- 为了避免混乱和意料之外的行为，必须重新审视服务代码里的重试与超时，判断它们是否需要调整，并理解它们与 sidecar 代理上配置的重试、超时之间的相互关系。
- 为了让 sidecar 代理能检视应用容器发出的流量、并智能地利用其内容做决策（例如[基于请求的路由](https://istio.io/latest/docs/tasks/traffic-management/request-routing/)或[基于 header 的授权](https://istio.io/latest/docs/reference/config/security/conditions/)），service owner 必须确保源服务发往目标服务的是明文流量，并把连接升级成安全连接这件事托付给 sidecar 代理。

> 💡 **译注**：第三条是 mesh 里最容易被忽略的一条「为什么」。sidecar 想按 HTTP header、path、方法做路由或授权，前提是它**能看见**这些内容；而如果应用自己在代码里就发起了 TLS（比如 Java 里配好了 keystore），sidecar 拿到的就是一串密文，只能当 TCP 转发。所以 mesh 的设计是把加密这一段下沉给 sidecar：应用发明文，sidecar 之间用 mTLS，这样可观测性和策略控制才成立。也正因为如此，「零代码改动」在需要 header 级策略的场景里必然不成立。

#### 5. service owner 需要理解客户端与服务端配置的细枝末节

在接触 Service Mesh 之前，我完全不知道 Envoy 代理里有这么多与超时、重试相关的配置。大多数用户熟悉请求超时、空闲超时和重试次数，但这里面有一堆细微差别和复杂度：

- 说到空闲超时，HTTP 协议下有一个 [idle\_timeout](https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/core/v3/protocol.proto#envoy-v3-api-field-config-core-v3-httpprotocoloptions-idle-timeout)，它同时作用于 HTTP connection manager 和上游 cluster 的 HTTP 连接。还有一个 [stream\_idle\_timeout](https://www.envoyproxy.io/docs/envoy/latest/api-v3/extensions/filters/network/http_connection_manager/v3/http_connection_manager.proto#envoy-v3-api-field-extensions-filters-network-http-connection-manager-v3-httpconnectionmanager-stream-idle-timeout)，描述的是一个 stream 在[上游](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/intro/terminology)与[下游](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/intro/terminology)都无活动时可以存活多久；甚至还有路由级的 [idle\_timeout](https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/route/v3/route_components.proto#envoy-v3-api-field-config-route-v3-routeaction-idle-timeout) 可以覆盖 stream\_idle\_timeout。
- 自动[重试](https://www.envoyproxy.io/docs/envoy/latest/faq/load_balancing/transient_failures.html?#retries)同样复杂。重试配置指的不是「重试几次」，而是「最多允许几次重试尝试」，它可能并不等于实际发生的重试次数。实际重试次数取决于重试条件、路由请求的 [timeout](https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/route/v3/route_components.proto#envoy-v3-api-field-config-route-v3-routeaction-timeout)，以及两次重试之间的间隔——而这些必须落在请求总超时与 [retry budget](https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/cluster/v3/circuit_breaker.proto#envoy-v3-api-field-config-cluster-v3-circuitbreakers-thresholds-retry-budget) 之内。

在非 Service Mesh 的世界里，源容器和目标容器之间只有 1 个连接池；而在 Service Mesh 的世界里，有 3 个连接池：

- 源容器到源 sidecar 代理
- 源 sidecar 代理到目标 sidecar 代理
- 目标 sidecar 代理到目标容器

这三个连接池各自有独立配置。Karl Stoney 有一篇很棒的博客，讲了这种复杂度、三者中任意一个可能怎么出错、以及该检查什么来修好它们。

一条请求在 mesh 里要依次穿过三个各带独立超时/重试策略的连接池：

{{< figure src="/images/posts/cncf/092-service-mesh-is-still-hard/01-connection-pools.svg" caption="三个连接池各自持有独立的连接级超时、重试与熔断配置，任何一段的语义被误设，表现出来的都像是「mesh 背锅」的偶发超时。" >}}

#### 结论

我希望上面这些挑战能引起你的共鸣，无论你处在采用 Service Mesh 的哪个阶段。我期待看到所有项目继续创新——我们都在努力让 Service Mesh 尽可能「无聊」但有用。

## 总结

- **难点的分布是不对称的**：控制面易用性、策略 scope、入口网关配置这些「平台侧」能力这两年进步明显；而应用兼容性、启停顺序、业务代码里的超时重试语义这些「服务侧」问题，靠项目迭代解决不了，只能靠文档和绕行方案。
- **注入前先问三个问题**：应用监听的是 `127.0.0.1` 还是 Pod IP？应用有没有自己的 TLS / 连接池 / 重试？启动时是否依赖外部服务先就绪？Zookeeper 的选主失败就是第一类问题的典型后果。
- **「零配置」与「零代码改动」不是同一件事**。前者靠协议探测和 `appProtocol` 大致能做到；后者在需要 header 级路由/授权、需要链路追踪、需要业务侧重试与 mesh 重试不叠加的场景里必然不成立。
- **超时要从三层往下算**：`idle_timeout` → `stream_idle_timeout` → route 级 `idle_timeout`；重试要先确定「最大尝试次数」的上界，再确认重试间隔 × 次数 < 路由 timeout < 请求总超时，否则你配的重试一次都不会真正发生。
- **容易踩的坑**：把 `retries` 当成「实际重试次数」、只调一侧连接池的超时、以及在不了解 sidecar 启停顺序时把启动探针设得过短。
