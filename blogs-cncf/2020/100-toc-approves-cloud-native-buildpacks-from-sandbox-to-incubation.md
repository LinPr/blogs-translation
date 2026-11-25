# TOC 批准 Cloud Native Buildpacks 从 Sandbox 晋级孵化阶段

> 原文标题：TOC Approves Cloud Native Buildpacks from Sandbox to Incubation
> 原文链接：https://www.cncf.io/blog/2020/11/18/toc-approves-cloud-native-buildpacks-from-sandbox-to-incubation/
> 发布日期：2020-11-18

---

## 核心要点

- CNCF TOC 于 2020-11 投票把 Cloud Native Buildpacks（CNB）从 Sandbox 晋级为孵化（Incubation）项目；该项目 2018 年 10 月进入 Sandbox。
- 晋级依据是三个可量化信号：新增 15 家以上生产用户、来自更多组织的 committer、以及成文的开放治理流程与路线图。
- 项目定位是把源码编译成 OCI 镜像，三个抓手是开发者效率、容器安全、以及规模化的容器化运维；同时用一份正式 spec 统一历史上彼此割裂的 buildpack 生态。
- 规模数据：6 名 maintainer（Salesforce / VMware）、20 名 committer、2000+ 贡献、近 5000 次提交、15 名 contributor。
- 与 Helm / Harbor / Kubernetes 天然互补：产出 OCI 镜像 → 由 Helm 管理 → 存在 Harbor → 部署到 Kubernetes。
- 同期生产用户与集成方包括 Salesforce、VMware、Greenhouse；Cloud Foundry on K8s、Google Skaffold、HashiCorp Waypoint、kpack；商业产品包括 DigitalOcean App Platform、Google Cloud、Salesforce Evergreen、VMware Tanzu Build Service。

## 导读

这篇是 CNCF 官方的一则里程碑公告：TOC 把 Cloud Native Buildpacks 从 Sandbox 提升到孵化级别。它回答的问题是「凭什么晋级」——答案不是功能清单，而是社区指标：生产用户数、贡献者来源的多样性、以及治理与路线图是否成文可查。文中还顺带厘清了 CNB 想解决的三件事（开发者效率、容器安全、规模化运维），并给出一份当时的生产落地地图，从 Cloud Foundry on K8s 一直铺到 Google Cloud 与 VMware Tanzu。读完之后，你能判断这个项目在云原生构建链路里站在哪个位置、和 Helm/Harbor/Kubernetes 怎么串起来。

---

今天，CNCF 技术监督委员会（Technical Oversight Committee，TOC）投票决定把 [Cloud Native Buildpacks](https://buildpacks.io/) 从 CNCF Sandbox 提升为孵化项目。自 2018 年加入 CNCF 以来，Cloud Native Buildpacks 项目新增了 15 家以上[生产用户](https://github.com/buildpacks/community/blob/master/ADOPTERS.md)，committer 来自更多组织，并定义了[开放治理流程](https://github.com/buildpacks/community/blob/main/GOVERNANCE.md)与清晰的[项目路线图](https://github.com/buildpacks/community/blob/main/ROADMAP.md)。

Cloud Native Buildpacks（CNB）项目的目标是把源代码转换成容器镜像，关注点放在开发者效率、容器安全，以及规模化容器化应用的运维上。项目还希望用一份定义良好的契约，把历史上彼此割裂的 buildpack 生态统一起来——这份契约正是为现代云原生平台准备的。

> 💡 **译注**：为什么「统一契约」比「能构建镜像」更重要？在 CNB 之前，buildpack 基本是 Heroku 时代的私有实现，检测与构建逻辑跟平台强绑定，换一个平台就得重写。CNB 把 interface 拆成两层：平台↔buildpack 的契约（buildpack 只按约定读写 `/workspace`、`/layers`，输出 OCI image），以及 lifecycle 负责调用顺序与缓存。契约一旦稳定，同一个 buildpack 就能被 Skaffold、kpack、Tanzu 等完全不同的平台复用——这才是「生态可组合」的技术前提，也是晋升孵化阶段所考察的「跨组织采用」能力的根基。

“Cloud Native Buildpacks 让开发者可以在对自己最高效的那一层抽象上工作，同时把脆弱的依赖、缓慢的构建这类大问题交给工具解决，”Buildpacks maintainer、VMware 资深工程师 Emily Casey 说。“项目扎实的 spec 与工具已经催生出一个可组合的 buildpack 生态，能与各种平台互操作。随着 Buildpacks 进入孵化阶段，我们很期待继续壮大社区。”

“Heroku（Salesforce）在 2012 年把最初的 Buildpacks 项目开源，希望它能走出 Heroku 平台，”Buildpacks 联合创造者、Salesforce 首席工程师 Terence Lee 说。“2018 年 Heroku 与 Pivotal（VMware）一起把 Cloud Native Buildpacks 作为 CNCF Sandbox 项目启动。从 Sandbox 走到 Incubation，Buildpacks 正在兑现那个愿景：采用 OCI Image 标准、提升透明度、建设社区。我们期待与社区一起做新特性、拿到更多采用。”

Cloud Native Buildpacks 于 2018 年 10 月被 CNCF Sandbox 接受。终端用户组织已经在生产中使用 Buildpacks，包括 Greenhouse、Salesforce 与 VMware；云原生开源软件中有 [Cloud Foundry on K8s](https://github.com/cloudfoundry/cf-for-k8s/blob/master/README.md#purpose)、[Google Skaffold](https://github.com/GoogleContainerTools/skaffold/tree/master/examples/buildpacks)、[Hashicorp Waypoint](https://www.hashicorp.com/blog/announcing-waypoint) 与 [kpack](https://github.com/pivotal/kpack)；商业产品中则有 [DigitalOcean App Platform](https://www.digitalocean.com/docs/app-platform/concepts/buildpack/)、[Google Cloud](https://cloud.google.com/blog/products/containers-kubernetes/google-cloud-now-supports-buildpacks)、[Salesforce Evergreen](https://developer.salesforce.com/blogs/2019/11/introducing-salesforce-evergreen.html) 与 [VMware Tanzu Build Service](https://tanzu.vmware.com/build-service)。

“HashiCorp Waypoint 从第一天就是围着 buildpack 设计的。我们希望给开发者一条从代码到部署尽可能快、尽可能简单的路，而 Cloud Native Buildpacks 提供了实现这一目标所需的标准、技术与社区，”HashiCorp 创始人 Mitchell Hashimoto 说，“我们会继续投入并改进 buildpack 的使用。”

“开发者不应该被迫思考该怎么打包自己的应用才能部署，所以看到 Cloud Native Buildpacks 晋升为 CNCF 孵化项目我很兴奋，”Google Cloud 开发者布道师 James Ward 说。“在 Google Cloud，我们开源了自己的 Buildpacks，并把它接进了众多产品，包括 Cloud Build、Cloud Run、App Engine、Cloud Functions、Cloud Code、Cloud Shell 与 Skaffold。现在从源码到在云上跑起来更简单了。”

**Buildpacks 主要特性：**

- **Specification（规范）** —— 一份形式化的[规范](https://github.com/buildpacks/spec)，描述平台与 buildpack 之间的契约。
- **Implementation（实现）** —— 平台要支持用 buildpack 构建镜像，所需的健壮 lifecycle 工具链。
- **Platform（平台）** —— 直接把开发者体验交付给最终用户的组件，包括与主流构建工具和云平台的集成。

**关键里程碑：**

- 6 名 maintainer，来自 Salesforce 与 VMware
- 20 名 committer
- 超过 2k 次贡献
- 近 5k 次提交
- GitHub Star 超 1200k
- 15 名 contributor

Cloud Native Buildpacks 与其他 CNCF 项目互补，包括 Helm、Harbor 与 Kubernetes。Cloud Native Buildpacks 产出 Open Container Initiative（OCI）镜像，这些镜像由 Helm 管理、存放在 Harbor 中、部署到 Kubernetes 上。项目的总体目标是提供一条可靠、安全、模块化且快速的路径，从源码或输入构件构建出 OCI 镜像。

“Cloud Native Buildpacks 提供了一种可靠且顺滑的方式把代码变成容器，”CNCF CTO、OCI 执行总监 Chris Aniszczyk 说。“这降低了开发者利用云原生技术的门槛，也改善了一类开发者与云原生平台的开发者体验。”

“用户需要一种简单的方式来打包、供给和管理云原生应用。Buildpacks——最初用在 Heroku 或 Cloud Foundry 上——现在已完全云原生化，吸收了 Kubernetes 推广开来的那些关键模式，”Weaveworks CEO、前 CNCF TOC 成员 Alexis Richardson 说，“这些也正是 GitOps 的核心模式；两者结合起来，能让 Weaveworks 的客户升级并给应用部署打补丁。”

作为 CNCF 托管项目，Cloud Native Buildpacks 加入了 Argo、CloudEvents、CNI、Contour、Cortex、CRI-O、Dragonfly、etcd、Falco、gRPC、Linkerd、NATS、Notary、OPA、OpenTracing、Operator Framework、Rook、SPIFFE、SPIRE、Thanos 与 KubeEdge 等孵化技术之列，成为一个与自身技术利益一致的中立基金会的一部分，同时也是更大的 Linux Foundation 的一部分——后者提供治理、市场支持与社区外联。关于各个成熟度级别的具体要求，请访问 [CNCF Graduation Criteria](https://github.com/cncf/toc/blob/master/process/graduation_criteria.adoc)。

想进一步了解 Cloud Native Buildpacks，请访问 [buildpacks.io](https://buildpacks.io/)。maintainer 们将在 [KubeCon + CloudNativeCon North America Virtual 2020](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/) 期间举办[答疑时段（office hours）](https://kccncna20.sched.com/event/focW?iframe=no)，回答关于项目的任何问题，记得注册并在 11 月 20 日（周五）美东时间下午 4:00 参加。

## 总结

- 晋级孵化的判据是社区与治理指标，不是技术炫技：15+ 生产用户、跨组织 committer、成文治理与路线图，这三样缺一不可。
- CNB 的价值主张要拆成两层看：对开发者是「源码直出镜像」，对平台方是「一份稳定契约可复用同一个 buildpack 生态」——后者才是它在 CNCF 里获得跨厂商支持的原因。
- 它在链路里的位置很清楚：上游从源码/构件构建 OCI 镜像，下游交给 Helm 管理、Harbor 存储、Kubernetes 运行。所以它是补位而非替代。
- 注意文中「GitHub Star 超 1200k」这一数字明显是原文笔误（应为 1.2k），翻译保留原样，引用时不要当事实使用。
- 这类公告里的引语密集，但真正有信息量的只有晋级理由、规模数字与生产落地清单；客户证言部分基本是立场表达。
