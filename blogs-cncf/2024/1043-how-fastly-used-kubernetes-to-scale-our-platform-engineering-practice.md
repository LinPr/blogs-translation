# Fastly 如何用 Kubernetes 扩展平台工程实践

> 原文标题：How Fastly used Kubernetes to scale our platform engineering practice
> 原文链接：https://www.cncf.io/blog/2024/11/21/how-fastly-used-kubernetes-to-scale-our-platform-engineering-practice/
> 发布日期：2024-11-21
> 原文作者：Hannah Aubry

---

## 核心要点

- 五年前 Fastly 的瓶颈不是网络（当时全球互联容量已达 353 Tbps），而是研发团队如何协作、如何共用资源。
- 2020 年 Platform Engineering 团队（现 Foundation Engineering）着手构建内部开发平台 Elevation，内核是 Kubernetes 加一整套生态工具。
- Elevation 目前服务 200+ 个服务、40+ 个团队与项目，覆盖 AutoPilot、Neptune 这类支撑全球网络的关键应用。
- 迁移前每个应用维护自己的 Chef cookbook；迁移后团队只产出容器镜像并用标准化模式声明部署位置与方式。
- 平台内置 Kyverno：既能拦截「以 root 运行」这类不安全实践，也支撑了 Break Glass 紧急提权机制。
- Break Glass 在授权同时开启审计，权限从 2 小时起按需延长，让故障响应完全自助，同时保证合规可回溯。

## 导读

这是一篇由 Fastly 官方博客转载的案例，讲的是「平台工程」在一个 CDN 公司里如何从零长起来。文章先交代问题的起点——不是网络容量，而是研发协作与共享资源的扩展性；然后拆解 Elevation 平台的技术内核与 adoption 曲线，并特别诚实地记录了「一开始没人想用 Kubernetes，还经常拿它开玩笑」这段。后半部分的技术重点是 Kyverno：它既在准入阶段拦截不安全的 manifest，又是 Break Glass 紧急提权机制的实现基础。对正在做 IDP（内部开发平台）的团队，这篇给出了一个可直接对照的样本。

---

大约五年前，Fastly 遇上了一个规模问题。不，不是网络。Fastly 的网络一直在毫不费力地扩展，最近还轻松越过了我们内部一直跟踪的 353 Tbps（terabits per second）容量阈值。不，我们的问题在于如何扩展研发团队的协作方式，以及他们共用的资源。对任何一家工程职能重要且持续成长的公司来说，这都是常见问题，但对我们而言它带着一个独特转折——因为 Fastly 是整个互联网所依赖的少数几家公司之一，也因为我们的全部业务就是即时数字体验，所以我们对内部规模问题的解法不仅要可靠、有韧性，还必须非常非常快。

于是 Fastly 的 Cloud and Container Services 团队登场了。2020 年，Platform Engineering 团队——现在是 Foundation Engineering——开始探索如何让 Fastly 的工程团队更有效、更高效。差不多同一时期，一种新的工程范式正在升温。平台工程是这样一种[实践](https://platformengineering.org/blog/what-is-platform-engineering)：「在云原生时代，为软件工程组织设计与构建工具链和工作流，使其具备自助服务能力。」以平台工程为中心的组织所用的一项关键工具是[内部开发平台](https://internaldeveloperplatform.org/)（Internal Development Platform，IDP）。IDP 之所以让个体工程师和他们所在的组织都受益，是因为它把云资源、安全策略、用户管理等的控制权集中起来。换句话说，它让工程师专注于生产力，也让组织更容易分配资源、让新员工上手。

今天，我们把 Foundation Engineering 团队构建的这个 IDP 叫做 Elevation。为了理解 Fastly 的 Elevation 平台是如何运作的，我和 Fastly Cloud and Container Services 团队最早的成员之一 Danny Kulchinksy 聊了聊。

> 💡 **译注**：IDP（内部开发平台）与「一堆脚本 + 一份 wiki」的区别在于「控制面」。平台团队真正交付的不是工具，而是把资源申请、权限、安全策略、可观测性这些横切关注点收敛到同一处的能力——这样开发者自助时不会越界，运维也不必每次都人工审批。Fastly 选择 Kubernetes 作为这层控制面的底座，是因为它的 CRD + 控制器模型天生适合「把组织约定写成代码」。

## Fastly 的 Elevation 平台是怎么运作的

像 Elevation 这样的平台，目标是为 Fastly 所有开发者提供标准化的界面与体验。具体来说，它当前在 Fastly 架构中的角色，是为开发团队提供公共且集中拥有的基础设施——这些团队构建的应用控制着我们网络的关键环节，比如 [AutoPilot](https://www.fastly.com/blog/turning-a-fast-network-into-a-smart-network-with-autopilot/)，它在我们的[接入点（Points of Presence，POP）](https://www.fastly.com/network-map/)之间自动做流量负载均衡以提升性能；再比如 Neptune，它运行 Fastly 的 TLS 特性。此前，Fastly 为这类应用逐个维护自定义的 [Chef](https://www.chef.io/) cookbook，这给每个工程团队带来了大量维护工作：不只是写 cookbook，还要搞清楚怎么部署应用、给服务器打补丁、处理随时可能发生（也可能不发生）的宕机——这个清单还能继续列下去。

Elevation 的核心是 [Kubernetes](https://kubernetes.io/)（以及 Kubernetes 生态里的许多其他工具）。团队不再各自管理自己的基础设施，而是产出带有标准化部署模式的容器镜像，从而只需声明他们想在何处、以何种方式部署应用。在此基础上，我们的 Foundation Engineering 团队利用控制器完成所有必要的初始化、密钥管理与自动扩缩容流程。更重要的是，Elevation 使用自定义控制器，确保我们的工作负载在长期运行中始终符合策略。

下图展示了在 Elevation 上新建一个 namespace 时，控制器会连带完成的事情：

{{< figure src="/images/posts/cncf/1043-how-fastly-used-kubernetes-to-scale-our-platform-engineering-practice/01-elevation-controller.svg"
    caption="Elevation 的控制器常驻每个集群：检测到新 namespace 后，自动在 Vault 中建好密钥空间与策略，并把校验、监控、日志采集一并接上。" >}}

「所以我们做的就是构建一个控制器，它跑在每一个 Elevation 集群上。一旦检测到有新的 namespace 被创建，它就自动去和 [Vault](https://www.vaultproject.io/)——一个开源的密钥存储系统——通信，创建密钥 namespace、相关策略、角色，以及用户上手所需的一切机制。如果我们需要随时间调整策略，这也会由控制器自动下发。」Danny 说。

### 推动采纳与 Elevation 的未来

Elevation 的成功很大程度上归功于 Cloud & Container Services 团队周密的规划、执行与内部推广。已迁移团队给出的成功反馈与正面评价也帮了不少忙——如今 Elevation 已在 Fastly 内部服务 200+ 个服务和 40+ 个团队与项目。

「首先也最重要的是，我们知道 Elevation 必须非常可靠、有韧性，同时还要简单。因为这对工程团队来说是一种调整，如果它太难用、或者好处不明显，他们就不会采纳。而且我们花了相当长时间才赢得各个工程团队的信任，因为一开始没人想用 Kubernetes。它当时太新了，围绕它有很多玩笑，我们费了不少力气去证明和展示这是一个可靠、值得用的平台。但从我们起步至今，已经切换过来的团队没有一个后悔。他们都觉得自己的处境比之前更好。」

当被问到团队接下来想如何扩展平台时，Danny 说他们的主要关注点始终是确保开发团队在使用 Elevation 时持续获得良好体验，即便用户规模与复杂度都在增长。相比 Elevation 早期，他现在不得不对更多被提议的特性说「不」或「明年再说」，但团队的目标没变：确保用户有独立操作的自由，同时确保他们不会误伤别人的服务。监控用 [Prometheus](https://prometheus.io/) 和 [Thanos](https://thanos.io/)，指标与日志的自动采集用 [FluentD](https://www.fluentd.org/)。但对 Fastly 而言，Kubernetes 生态里最多才多艺的工具也许是策略引擎 [Kyverno](https://kyverno.io/)。它在资源创建或更新时进行 mutate、validate 与 generate 的能力，对 Fastly 尤其强大。举例来说，如果某位开发者试图对 Fastly 的基础设施做一件不安全或不符合策略的事——比如以 root 身份运行应用——Kyverno 会用我们的校验策略处理部署 manifest，并阻止该应用运行。

### Break Glass

抽象基础设施对软件开发生命周期来说是极大的便利，但在紧急场景下呢？比如发生故障、开发团队可能需要扩展权限来修复问题时怎么办？Platform Engineering 团队想到了这一点。使用 Elevation 的 Fastly 开发团队可以使用一个叫做 Break Glass 的独特自动化机制——它用 Kyverno 构建——在生产集群上扩展他们的权限。

「本质上，服务 owner 在生产环境里能做什么是有特定权限集合的。一般来说我们不允许某些操作，因为从安全角度看它们有风险，或者我们有一些合规要求，不能直接应用变更，必须走审批流程。但如果出现紧急情况、发生故障，工程师必须进去做点事情来修复，他们可以 Break Glass。一旦这么做，会发生两件事。一是他们获得限时的提权，从两小时起，必要时可以延长。二是同时启动完整的审计追踪。我们知道是谁执行的 Break Glass、他做了什么，因此可以在事后回溯、理解到底发生了什么。这个特性帮我们缩短了故障响应的滞后时间，因为它完全自助，同时又确保我们始终合规。」Danny 说。

下图是 Break Glass 的完整时序：

{{< figure src="/images/posts/cncf/1043-how-fastly-used-kubernetes-to-scale-our-platform-engineering-practice/02-break-glass.svg"
    caption="Break Glass 的关键设计是「提权」与「审计」原子绑定：没有只提权不审计的路径，权限到期自动回收，延长也留痕。" >}}

了解 Fastly 如何帮你把内部开发平台成功扩展起来：注册[免费账号](https://www.fastly.com/signup/)，或加入我们的[论坛](https://community.fastly.com/)参与讨论。

---

## 总结

- **先把问题定义对**：Fastly 的瓶颈不在网络（353 Tbps 仍在轻松扩展），而在「团队如何协作、如何共用资源」。平台工程要解决的正是后者，误判成前者会去做无用功。
- **平台的交付物是控制面，不是工具清单**：Kubernetes 只是内核，真正产生价值的是那批控制器——它们在 namespace 创建时自动接上 Vault、校验、监控与日志。
- **标准化是采纳的前提**：从「每个应用一套 Chef cookbook」到「容器镜像 + 标准部署模式」，减少的是每个团队各自的运维负担，这才是团队愿意迁移的真实理由。
- **采纳靠信任，不靠强制**：Danny 明确说初期「没人想用 Kubernetes」，靠的是持续证明可靠性与收益；已迁移团队零后悔，是最有说服力的推广材料。
- **护栏与自助必须同时给足**：Kyverno 拦住以 root 运行这类越界行为，Break Glass 又在紧急时打开受控通道——只给护栏会憋死团队，只给自助会出事。
- **审计要绑在授权动作上**：Break Glass 的价值不在提权本身，而在「谁在什么时候做了什么」始终可回溯，这让自助操作与合规要求不再互斥。
