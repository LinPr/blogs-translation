# Open Cluster Management 2022 年 11 月更新

> 原文标题：Open Cluster Management November 2022 update
> 原文链接：https://www.cncf.io/blog/2022/10/31/open-cluster-management-november-2022-update/
> 发布日期：2022-10-31
> 原文作者：Brae Troutman

---

## 核心要点

- OCM 0.9.0 发布，三项重点：Work Agent 在 managed cluster 上可按 ManifestWork 声明非 root 身份、cluster-proxy 支持把流量定向到集群内具体 Service、add-on API 支持引用 AddOn 配置并在配置变更时重新渲染。
- 安全侧的核心变化是「最小权限」：此前 work-agent 在 managed cluster 上以 admin 权限运行，现在可以逐 ManifestWork 授予必要权限。
- cluster-proxy 改动直指一个具体瓶颈——原本所有流量都走每个 managed cluster 的 Kubernetes API server，把负载压在 API server 所在节点上。
- 路线图四项：OCM 控制面独立可执行文件（边缘场景）、ArgoCD 的 pull 模型（MulticlusterApplicationSet）、spread 放置策略与拓扑感知调度、Hub 与 managed cluster 之间的 proxy-aware 通信。
- 项目现有 70+ 贡献者，来自 15 家以上公司；2021 年进入 CNCF Sandbox，定位为 KubeFed 归档后的多集群管理继任者。

## 导读

这是 OCM（Open Cluster Management）项目的月度进展通报，主体是一次版本发布说明加一份路线图预告。对多集群管理平台的建设者来说，值得关注的是 OCM 正在把「对 managed cluster 的权限」和「流量路径」这两件事收紧——0.9.0 允许 work-agent 降权到非 root，cluster-proxy 允许把请求打到具体 Service 而不是统一穿过 API server。文章后半段是社区公告和 KubeCon 议程，可以跳读。

---

随着 Open Cluster Management（OCM）项目与社区持续成长，我们认为有必要定期沟通项目正在做什么、要往哪里走、以及你可以如何参与。2022 年即将落幕，让我们仔细看看项目的最新进展。

## 关于 Open Cluster Management

OCM 是一个开源项目，用于简化对云端、本地或边缘环境中多个 Kubernetes 集群的管理。它提供了两组基础原语：理解集群清单（cluster inventory），以及编排工作负载在这些集群之间的分发与调度。OCM 同时提供了强大的扩展机制——「add-on」框架，使得与其他流行 CNCF 项目的集成成为可能，也允许针对你的具体场景向集群注入定制行为。

OCM 是 CNCF Sandbox 项目（2021 年），维护者来自 15 个以上不同组织，覆盖各类云原生与解决方案厂商。我们把它视为 Kubernetes SIG KubeFed 项目的一个可行替代方案，并致力于在 KubeFed 归档之后继续承担多集群管理的使命。

网站：<https://open-cluster-management.io/>

GitHub：<https://github.com/open-cluster-management-io/OCM>

## 发版说明

我们很高兴宣布 OCM 0.9.0 可用。在这个版本中，我们提升了 managed cluster 的安全性，并让「把集群内服务暴露给 hub」这件事变得更灵活。你可以在[这里](https://github.com/orgs/open-cluster-management-io/projects/2/views/9)跟进项目路线图，继续往下读可以看到本次发布的亮点以及后续排期。

下图示意 OCM 的基本形态：

{{< figure src="/images/posts/cncf/264-open-cluster-management-november-2022-update/01-hub-managed.svg"
    caption="OCM 的 Hub–Managed 结构：hub 侧由 placement API 与 work 分发决定「部署到哪、部署什么」，每个被管集群运行一个 Klusterlet（registration-agent + work-agent），两者之间走 OCM 建立的安全通道。" >}}

### 0.9.0 版本亮点

#### 在 Managed Cluster 上降低 Work Agent 权限 [[issue](https://github.com/open-cluster-management-io/work/issues/124)]

在 OCM 此前的迭代中，Work Agent 进程在 managed cluster 上以 admin 权限运行。本次发布为了践行最小权限原则，支持在每个 ManifestWork 对象内定义非 root 身份，让最终用户可以只给 agent 授予与其所管理集群交互所必需的权限。

> 💡 **译注**：为什么这条比看上去重要？OCM 的信任模型是「hub 可信、managed cluster 有边界」，但 work-agent 是唯一一个从 hub 侧受控、又必须在 managed cluster 上执行动作的进程。它长期以 admin 运行，等于把 hub 的误配置放大成被管集群的提权路径——一个写错的 ManifestWork 就能改动集群级资源。把身份下沉到每个 ManifestWork 粒度，实际效果是让「这个应用需要哪些权限」变成一份可审计、可 review 的声明，而不只是运维口头约定。

#### 允许定向到 Managed Cluster 内的具体 Service [[issue](https://github.com/open-cluster-management-io/cluster-proxy/issues/53)]

cluster-proxy add-on 支持把 managed cluster 内的服务暴露给 hub 集群，即使跨越 Virtual Private Cloud 也能做到。最初，所有流量都经由每个 managed cluster 上的 Kubernetes API server 路由，这加重了承载 API server 的那个节点的负载。现在 proxy agent add-on 支持在集群内指定某个特定的目标服务，从而让 hub 集群发出的请求获得更好的负载均衡，也让「向 hub 暴露哪些资源/API」有了更细粒度的控制。

#### 支持用 AddOn API 引用 AddOn 配置 [[enhancement](https://github.com/open-cluster-management-io/enhancements/tree/main/enhancements/sig-architecture/58-addon-configuration)]

部分 add-on 希望带着配置运行，因此我们增强了 add-on API，使其支持引用 add-on 配置；在 add-on 框架中，我们支持在配置发生变化时触发 add-on deployment 的重新渲染。

### 其他更新

除了上述三个亮点，以及前面提到的常规缺陷修复与清理，本次发布还在若干跨版本议题以及 ClusterSet 与 Placement API 上有所推进：

- **ManagedClusterSet API 升级到 v1beta2 [[issue](https://github.com/open-cluster-management-io/OCM/issues/67)]** —— 更新 ClusterSet API 并逐步移除遗留的自定义资源，同时允许把遗留资源转换为对应的 v1beta2 资源。

- **改进 Placement API 的状态反馈 [[issue](https://github.com/open-cluster-management-io/OCM/issues/66)]** —— 增加更细粒度的 Placement condition 与错误类型，供最终用户在调试 Placement 的调度错误和/或配置错误时使用。
- **改进 OCM 网站的[用户场景](https://open-cluster-management.io/scenarios/)页面 [[issue](https://github.com/open-cluster-management-io/OCM/issues/37)]** —— 分享更多 OCM 的真实用例与场景、进一步演示如何把应用部署到多个集群，以及如何使用 OCM 的核心功能。

## 接下来做什么

OCM 后续的更新方向是：更好地融入当前 Kubernetes 社区标准，让为项目做贡献更易上手，以及把现有功能打包成适合资源受限边缘环境的形态。

### OCM 控制面独立可执行文件 [[issue](https://github.com/open-cluster-management-io/OCM/issues/43)]

作为让 OCM 适配边缘场景的持续努力的一部分，我们已经做出了 OCM 控制面独立二进制的原型（由 @ycyaoxdu 在[这里](https://www.youtube.com/watch?v=fTaU9dncgHY)演示）。在下一个版本中，我们计划进一步推进这个概念——从 apiserver 中移除那些不使用的 K8s API，即用于与 node、pod 以及其他比 OCM 所管理的集群级对象更细粒度的 K8s 资源交互的部分。

### ArgoCD 集成 —— Pull 模型 [[issue](https://github.com/open-cluster-management-io/OCM/issues/70)]

在 OCM 此前的版本中，hub 集群上的 ArgoCD Controller 负责直接与 managed cluster 通信，把源码仓库中 manifest 描述的期望应用状态落地。这绕过了 hub 与 managed cluster 之间已建立的 OCM 安全通信通道，并把「检查并更新 managed cluster 状态」的工作负载压在 hub 集群上。我们计划引入 MulticlusterApplicationSet——一个自定义资源定义，用来收集 ArgoCD 应用模板，并通过 OCM 安全通信通道把它们分发到 managed cluster 上。此后，这些 managed cluster 上的 ArgoCD controller 就能对模板求值并部署应用。

{{< figure src="/images/posts/cncf/264-open-cluster-management-november-2022-update/02-argocd-pull.svg"
    caption="ArgoCD 集成的 Push → Pull 转变：旧模型里 hub 上的 controller 直连每个被管集群；新模型只分发模板，求值与部署下沉到被管集群侧的 controller。" >}}

### Spread 放置策略 + 拓扑感知调度 [[issue](https://github.com/open-cluster-management-io/community/issues/49)|[issue](https://github.com/open-cluster-management-io/community/issues/153)]

在跨多云与多种集群类型管理应用时，有些[用例](https://docs.google.com/document/d/1aaRSnyChczgJvejzug-fkY2eYhhQWfa2CPmqRq5s-SA/edit#)需要指定某个工作负载应该部署到哪种类型的集群、哪个云上。我们希望把相关功能打包，支持在把应用应用到集群时采用三种特定的部署策略：cluster affinity（集群亲和）、cluster anti-affinity（集群反亲和）与 spread（打散）。它们分别用来表达我们偏好哪类集群、不偏好哪类集群，以及目标集群应该分布在什么位置。

### Hub 与 Managed Cluster 之间的 Proxy-Aware 通信 [[issue](https://github.com/open-cluster-management-io/community/issues/97)]

在多集群架构中，有些 managed cluster 只能通过代理服务器访问，这要么需要在代理上做复杂配置，要么干脆让该 managed cluster 完全无法通过 OCM 的认证与鉴权协议被访问。通过允许以 token 注册作为「从 hub 集群向 managed cluster 代理出示 Certificate Signing Request」的替代方案，OCM 得以灵活到能与更广泛的集群配置建立安全连接。

## 贡献者致谢

开源软件之美，在于一个社区为它的贡献者所带来的经验与贡献的多样性。OCM 自豪地拥有 70 多位贡献者，横跨[15 家以上](https://openclustermanagement.devstats.cncf.io/d/5/companies-table?orgId=1)公司。在像我们这样的项目里，社区的每一位成员都在软件的成长与发展中扮演着重要且值得感谢的角色——无论是以贡献的形式，还是以开源自带的那种社区建设与参与的形式。

话虽如此，我们很高兴在 OCM 发布周期最近约 90 天里迎来几位[新贡献者](https://openclustermanagement.devstats.cncf.io/d/52/new-contributors-table?orgId=1&from=now-90d&to=now)：

- [Ian Miller](https://github.com/imiller0)：他提出并协助启动了 OCM 组织 enhancements 仓库中的 [selective policy enforcement（选择性策略执行）](https://github.com/open-cluster-management-io/enhancements/pull/57)功能的实现。
- [TYTaO](https://github.com/TYTaO)：在 ManifestWork 原语中引入了[哈希功能](https://github.com/open-cluster-management-io/work/pull/151)，简化了区分不同 OCM 资源的过程。
- [IlonaShishov](https://github.com/IlonaShishov)：对 OCM 的 VSCode 扩展做了多方面改进，包括但不限于：清理 Webview UI toolkit 并补充更多信息、为 ManagedCluster 与 Klusterlet 这两个 OCM 对象添加 UI 组件。

当然，一个社区项目若无人使用便没有多少价值。以下是一些正在探索并在多集群应用编排中使用 OCM 的用户及其所在组织：

- 来自 TietoEvry 的 Endre Karlson（@[ekarlso](https://github.com/ekarlso)）正在试验用 OCM 管理他们的 Kubernetes 集群。
- 来自 Expedia Group 的 Dan Gorst（@dgorst）正在改进 OCM 的注册流程，加入第三方身份提供方支持。
- 来自 ESET 的 Ivan Farinic 正在原型验证把 OCM 用作他们的多集群控制面。

## 了解更多

### 近期活动

#### KubeCon（2022/10/24 – 2022/10/28）

- [Multicluster Kubernetes Management Made Easy With Open Cluster Management](https://kccncna2022.sched.com/event/182IA/multicluster-kubernetes-management-made-easy-with-open-cluster-management-joshua-packer-red-hat?iframe=yes&w=100%&sidebar=yes&bg=no)
- [Open Cluster Management (Workload distribution with Placement API)](https://kccncna2022.sched.com/event/1Banx/virtual-project-office-hours-open-cluster-management-workload-distribution-with-placement-api?iframe=yes&w=100%&sidebar=yes&bg=no)
- [Work API a Kubernetes SIGs project](https://kccncna2022.sched.com/event/1Baom/virtual-project-office-hours-work-api-a-kubernetes-sigs-project?iframe=yes&w=100%&sidebar=yes&bg=no)

### 参与进来

对这里看到的内容感兴趣，或者想为 open cluster management 做贡献？联系我们！你是否：

有问题？ -> K8s Slack 的 [Open Cluster Management](https://kubernetes.slack.com/archives/open-cluster-mgmt) 频道

有 issue 或想提交贡献？ -> GitHub 上的 [OCM Organization](https://github.com/open-cluster-management-io)

想要定期的项目更新？ -> [Gmail Group](https://groups.google.com/g/open-cluster-management)

想当面交流？ -> [每周社区 Zoom 会议](https://calendar.google.com/calendar/u/0/embed?src=openclustermanagement@gmail.com)

如果你不知道从哪里开始，可以看看我们的[项目网站](https://open-cluster-management.io/)，了解 OCM 的概览：它的用例、架构，以及你如何参与。

---

## 总结

- **0.9.0 的主线是「收紧权限、细化路径」**：work-agent 从 admin 降到可按 ManifestWork 声明的非 root 身份，cluster-proxy 从「所有流量穿过 API server」改为「可指定目标 Service」。这两项都是在补多集群控制面的信任边界。
- **add-on 配置化是扩展性的关键一步**：add-on API 支持引用配置，并在配置变更时触发重新渲染，意味着 add-on 不必把参数硬编码进部署模板。
- **路线图四项指向同一个目标——让 OCM 更贴合社区标准与边缘形态**：控制面独立二进制去掉不需要的 K8s API；ArgoCD 改 pull 模型以复用 OCM 通道；spread 策略解决跨云放置；token 注册解决只能经代理访问的集群。
- **适用边界要看清**：OCM 是 CNCF Sandbox 项目，定位是 KubeFed 归档后的继任者；如果你的场景只有两三个同构集群，引入一套多集群控制面的收益可能还不如直接用 ArgoCD 的多集群 ApplicationSet。
- 一句话概括：OCM 0.9.0 不是功能大爆发式的版本，而是把「hub 能对 managed cluster 做多少事」这件事往最小权限方向挪了一步。
