# Linkerd 加入云原生计算基金会

> 原文标题：Linkerd project joins the Cloud Native Computing Foundation
> 原文链接：https://www.cncf.io/blog/2017/01/23/linkerd-project-joins-cloud-native-computing-foundation/
> 发布日期：2017-01-23
> 原文作者：Natasha Woods

---

## 核心要点

- CNCF TOC 投票通过，Linkerd 成为第五个托管项目，与 Kubernetes、Prometheus、OpenTracing、Fluentd 并列。
- Linkerd 是 2015 年由 Buoyant 创始人 William Morgan 与 Oliver Gould 创建的开源 service mesh，构建在 Twitter 的 Finagle 微服务库之上。
- 它把可靠性能力从应用代码挪进基础设施层：延迟感知负载均衡、连接池、自动重试、熔断、透明 TLS、分布式追踪、请求级路由。
- Linkerd 是 CNCF 按 Graduation Criteria v1.0 接纳的**第一个 inception 级别项目**，将获得 TOC 导师指导、CNCF Community Cluster 优先使用权。
- 加入时的账本：29 个 release、28 位贡献者、400 名 Slack 成员、1370 个 GitHub star；生产用户包括 Monzo、Olark、Houghton Mifflin Harcourt、NCBI、Douban 等。

## 导读

这篇是一则项目接纳公告，回答的是「Linkerd 凭什么进入 CNCF，以及进去之后意味着什么」。结论是两层：技术上，Linkerd 把「服务之间怎么通信」从每个应用的代码里抽出来，做成一层独立的基础设施，从而在不改动业务代码的前提下加可靠性；治理上，它是 CNCF 分级制度落地后的第一个 inception 项目，因此这篇公告同时是新规则的第一次实跑。读完你能拿到 service mesh 在 2017 年初的准确定义与能力清单、它与 Kubernetes/DC-OS 以及 ZooKeeper/Consul/etcd 的集成边界，还有 CNCF 三级成熟度模型刚诞生时的原始措辞。

---

今天，云原生计算基金会（CNCF）的技术监督委员会（TOC）投票通过，接纳 [Linkerd](https://linkerd.io/) 为第五个托管项目，与 Kubernetes、Prometheus、OpenTracing 和 Fluentd 并列。你可以在项目的 [GitHub 页面](https://github.com/BuoyantIO/linkerd)上找到更多信息。

Linkerd 是一个开源、高弹性的 service mesh，面向云原生应用。它由 Buoyant 创始人 [William Morgan](https://twitter.com/wm) 和 [Oliver Gould](https://www.linkedin.com/in/olivergould) 于 2015 年创建，构建在 [Finagle](https://twitter.github.io/finagle/) 之上——后者是支撑 Twitter、Soundcloud、Pinterest 和 ING 等公司的可扩展微服务库。Linkerd 以 service mesh 的形态，把久经生产验证的可扩展性与可靠性带给云原生应用：service mesh 是一层专用于服务通信的基础设施，为应用增加弹性、可见性与控制力，而无需复杂的应用侧集成。

> 💡 **译注**：`service mesh`（服务网格）这个词在 2017 年初还没有后来那么普及，所以原文特意给了一句定义：**dedicated infrastructure layer for service communication**。理解它的关键在于「把通信从代码里拿出来」——在它之前，重试、超时、熔断、mTLS 都要靠每种语言的客户端库各写一遍（Java 用 Hystrix、Go 用另一种、Python 再一种），语言一多就无法统一策略，也无法统一观测。service mesh 的做法是在应用旁边放一个代理，让所有进出流量都经过它，于是这些能力变成配置项而不是代码。代价是多了一跳网络延迟和一个必须高可用的新组件——这也是后来几年 mesh 方案反复争论的点。
>
> 另外要留意 Linkerd 与 Finagle 的继承关系：Finagle 是 Scala 写的 RPC 框架，Twitter 用它承受了极高的请求量，Linkerd 复用了它的负载均衡与重试逻辑。这解释了为什么 Linkerd 一开始是 JVM 上的「重」代理（按主机部署，而非每个 Pod 一个 sidecar），与后来围绕 sidecar 模型设计的方案在资源模型上差别很大。

Redmonk 行业分析师 Fintan Ryan 表示：「随着企业持续转向云原生部署模型，它们正在应对一系列新挑战——运行带有复杂服务交互的大规模生产环境。Linkerd 中的 service mesh 概念为这些挑战提供了一致的抽象层，让开发者能够兑现微服务与云原生应用在规模上的承诺。Buoyant 把 Linkerd 交到 CNCF 的羽翼之下，是为更广泛的云原生社区提供了一个可以放心使用的重要构件。」

**支撑有弹性、响应及时的微服务架构**

Linkerd 为跨服务提供一致、统一的可见性与控制层，并带来规模化可靠性所必需的能力，包括延迟感知负载均衡、连接池、自动重试与熔断。作为 service mesh，Linkerd 还提供透明 TLS 加密、分布式追踪和请求级路由。这些能力组合起来，让应用具备可扩展性、性能与弹性。Linkerd 可直接与 Kubernetes（[示例](https://linkerd.io/)）和 DC/OS（[演示](https://www.youtube.com/watch?v=3fV7v1gyYms)）等编排环境集成，并支持 ZooKeeper、Consul、etcd 等多种服务发现系统。它最近还加入了 HTTP/2 与 gRPC 支持，并能以 Prometheus 格式暴露指标。

> 💡 **译注**：把上面这串能力按「它替应用做了什么事」重排一遍会更清楚，这也是理解 mesh 的最短路径：
>
> | 能力 | 替应用承担的职责 | 不放进 mesh 的后果 |
> |------|------------------|--------------------|
> | 延迟感知负载均衡 | 按实时 RTT 选实例，而不是轮询 | 慢节点持续分到流量，长尾放大 |
> | 连接池 / 自动重试 / 熔断 | 管理连接生命周期与失败退避 | 每个语言、每个团队各写一套，策略不一致 |
> | 透明 TLS | 服务间加密与身份校验 | 集群内东西向流量明文，合规过不去 |
> | 分布式追踪 | 在代理层生成 span，无需改代码 | 只有少数服务被插桩，调用链断在中间 |
> | 请求级路由 | 按 path/header 做灰度与故障注入 | 灰度只能靠改部署或改业务代码 |
>
> 「支持 ZooKeeper / Consul / etcd」这一条常被忽略：Linkerd 不要求你先把服务发现换成 Kubernetes 的，它能挂在既有的注册中心上——这是它当时能进存量环境的原因，也是与「只服务 Kubernetes」的方案的关键差别。

下图是 Linkerd 在 2017 年的典型位置：应用不再直接连对端，而是连本机的 Linkerd，由它做服务发现、负载均衡与重试，再把调用发到对端主机上的 Linkerd。

{{< figure src="/images/posts/cncf/004-linkerd-project-joins-cloud-native-computing-foundation/01-service-mesh.svg" caption="Linkerd 的数据路径：应用只与本机代理通信，跨主机的可靠性策略集中在 mesh 层；服务发现、指标与追踪都从代理侧采，业务代码零改造。" >}}

Buoyant CEO、Linkerd 共同创作者 William Morgan 表示：「service mesh 正在成为构建可扩展、可靠云原生应用的关键部分。我们在 Twitter 的经验表明，面对不可预测的流量、不可靠的硬件和快速的生产迭代节奏，大型微服务应用的上线时间与站点可靠性，取决于组成该应用的服务之间如何通信。Linkerd 让运维人员能在规模上管理这种通信，提升应用可靠性，而无需把它绑定到某一套特定的库或实现上。」

世界各地都有公司在生产环境中使用 Linkerd 支撑其软件基础设施，包括 [Monzo](https://monzo.com/blog/2016/09/19/building-a-modern-bank-backend/)、Zooz、Foresee、[Olark](https://www.youtube.com/watch?v=r0nhQwbe8OY&index=107&list=PLj6h78yzYM2PqgIGU1Qmi8nY7dqn9PCr4)、Houghton Mifflin Harcourt、美国国家生物技术信息中心（NCBI）、Douban 等；它也被作为默认组件纳入一些云原生发行版，例如 Apprenda 的 Kismatic Enterprise Toolkit 和 StackPointCloud。

重要里程碑：

- **29** 个 release
- 28 位贡献者和 400 名 [Slack](https://slack.linkerd.io/) 成员
- **1,370** 个 GitHub star

CNCF 首席运营官 Chris Aniszczyk 表示：「Linkerd 是基于真实世界的开发者经验构建的——这些经验来自在 Twitter、Google 这类 Web 规模公司构建大型生产系统时遇到的问题。它把这些专长带给了大众，让更多公司能从微服务中受益。我很高兴 Linkerd 成为 CNCF 的 inception 项目，也高兴他们能与更广泛的 CNCF 社区分享构建云原生 service mesh 与可扩展可观测系统的知识。」

作为 CNCF 按 [CNCF Graduation Criteria v1.0](https://github.com/cncf/toc/blob/master/process/graduation_criteria.adoc) 接纳的第一个 inception 级别项目，Linkerd 将获得 TOC 的导师指导、[CNCF Community Cluster](https://www.cncf.io/cluster) 的优先使用权，以及在 [CloudNativeCon/KubeCon Europe](http://cloudnativeconeu.org/) 等 CNCF 活动上的国际曝光。CNCF Graduation Criteria 最近由 TOC 投票通过，为每个 CNCF 项目提供 inception、incubating 或 graduated 三级成熟度标签，使 CNCF 能按不同成熟度对项目进行评审，从而推进云原生技术与服务的发展。

> 💡 **译注**：这是理解 CNCF 治理的关键一段，也是最容易被后来读者读错的一段。文中的 **inception** 是今天的 **Sandbox** 的前身——2017 年 1 月的三级是 inception → incubating → graduated，不久后 CNCF 把最低一级改名为 Sandbox（沙箱），并补上了准入条件与退出机制。所以「Linkerd 是第一个 inception 项目」不能读成「Linkerd 是最低级的项目所以不重要」，恰恰相反：它是新分级制度的第一块试验田，先有 Linkerd 进来，规则才被验证。今天回头看这篇公告时，应把它当成**分级制度尚未定型的原始快照**——后面每改一次名字或门槛，这句话的语境都会变。
>
> 「TOC 导师指导」这一条也值得注意：CNCF 的项目接纳不是发个证书，而是给每个新项目配 TOC 成员做 mentor，帮它补齐治理文档、贡献者流程、发布规范——这套「陪跑」机制正是 CNCF 与普通开源基金会托管（只提供法律与基础设施）的区别所在。

想进一步了解 Linkerd，可以听 The New Stack 的 Alex Williams 与 Morgan 的[访谈](http://thenewstack.io/navigating-service-discovery-buoyants-linkerd/)，或者读 Morgan 即将发布的博客，讲项目的起源以及 Linkerd 为什么加入 CNCF。

---

## 总结

- **第五个托管项目的意义在「层」而不在「量」**：Kubernetes 管编排、Prometheus 管指标、OpenTracing 管追踪、Fluentd 管日志，Linkerd 补的是服务间通信——四个观测/运行面加上一个通信面，CNCF 的项目版图到这一天第一次成形。
- **service mesh 的核心主张是「不绑语言、不绑库」**：重试、熔断、mTLS、追踪都在代理层实现，因此多语言栈才可能有一致策略。代价是多一跳网络与一个新引入的故障域，选型时必须把这两项计入预算。
- **支持 ZooKeeper / Consul / etcd 是它当时的差异化**：Linkerd 不要求先完成 Kubernetes 化，能挂在存量注册中心上；这也解释了它为什么先于 Istio 在企业里落地。
- **读 old 公告要留意术语漂移**：inception 已改名为 Sandbox；「第五个托管项目」在今天已是几十个项目的规模。引用这类公告时，时间点必须一起带上，否则数字会失真。
- **别把里程碑数字当规模指标**：29 个 release、28 位贡献者、1370 个 star 是 2017 年初的横截面，它说明项目仍处在早期、社区很小——这既是接纳为 inception 的理由，也提示当时的生产用户靠的是 Twitter 血统的信任而非生态体量。
