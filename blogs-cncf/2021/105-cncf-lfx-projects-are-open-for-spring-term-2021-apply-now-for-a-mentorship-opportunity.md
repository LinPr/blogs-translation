# CNCF 的 LFX 项目开放 2021 春季学期申请！现在就来抢一个导师名额！

> 原文标题：CNCF LFX Projects are Open for Spring Term 2021! Apply Now for a Mentorship Opportunity!
> 原文链接：https://www.cncf.io/blog/2021/02/03/cncf-lfx-projects-are-open-for-spring-term-2021-apply-now-for-a-mentorship-opportunity/
> 发布日期：2021-02-03
> 原文作者：Chris Abraham

---

## 核心要点

- CNCF 参加 LFX（原 CommunityBridge）2021 春季学期，学期为 **3 月 1 日 – 5 月 31 日**，共有 **15 个**毕业/孵化/沙箱项目提供 **35 个项目 idea**。
- 申请截止时间为 **2 月 12 日**，必须直接在 [LFX 平台](https://mentorship.lfx.linuxfoundation.org/#projects)提交；申请结果会在 **2 月 26 日**前通知到学员。
- 名额分布很不均匀：Kubernetes 4 个、TiKV 3 个、Tremor 4 个、KubeEdge 3 个、Thanos 4 个、Crossplane 3 个、Volcano 3 个，其余项目各 1–2 个。
- 门槛以 Go 为主，但并非只有 Go：SPIFFE/SPIRE 要 Go，TiKV 要 Rust（其中一个还要 Clojure），OpenTelemetry 那个课题只要 PHP，Kubernetes SIG Usability 要的是用户研究能力而非编码。
- 产出形态大多落在可观测性 / 可扩展性上：Prometheus 指标暴露（Keptn、Kyverno、OpenEBS）、事件与告警（LitmusChaos）、健康检查子系统（SPIRE）、多租户遥测（Thanos），适合作为进入 CNCF 生态的切入点。

## 导读

这是一份「招生启事 + 全部课题清单」的组合：前半段是时间线和申请规则，后半段把 35 个 idea 逐条列出，每条都带描述、推荐技能、导师和上游 issue 链接。它回答的问题是「2021 年春季这一批有哪些活可以干、我够不够格、从哪个 issue 开始看」。读完之后你能直接判断自己该投哪个课题——建议先看「推荐技能」那一行，再点上游 issue 看讨论热度，因为技能不匹配的申请基本没有胜算。想拿这份清单当技术路线图读也可以：35 个 idea 里的高频词就是当时 CNCF 生态的欠账清单。

---

CNCF 很高兴再次参与即将开始的 [LFX](https://mentorship.lfx.linuxfoundation.org/)（原 CommunityBridge）春季学期，时间为 3 月 1 日至 5 月 31 日。本次共有 15 个毕业、孵化与沙箱项目参与，为学员提供 35 个项目 idea。与 Google Summer of Code、Outreachy 类似，LFX 是一个平台，为希望参与开源的开发者提供带薪实习与导师指导的机会。

如果你对下面某个项目（GitHub 上同样有）感兴趣，可以在 **2 月 12 日**之前直接在 [LFX 平台](https://mentorship.lfx.linuxfoundation.org/#projects)申请。

学员会在 **2 月 26 日**前收到申请结果通知。

如有任何疑问，欢迎直接联系我们，或到 [CNCF Slack](https://slack.cncf.io/) 的 `#mentoring` 频道提问。

\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_

[前往 LFX 平台](https://mentorship.lfx.linuxfoundation.org/#projects)，申请下面这些 [CNCF 项目](https://github.com/cncf/mentoring/tree/master/lfx-mentorship/2021/01-Spring#participating-projects)中的任意一个！

> 💡 **译注**：为什么这份清单要逐条标出「推荐技能」和「上游 issue」？因为 LFX 的申请不是简历投递，而是**对着一个具体 issue 投标**：导师要看的是你有没有读过讨论、能不能在 issue 里提出可行方案。所以正确的用法是反过来的——先按技能筛出 2–3 个候选，再把对应 issue 的讨论串读完，用一两句话在申请里点出你打算怎么切。跳过这一步直接海投，几乎必然落空。

### [Kubernetes](https://kubernetes.io/)

#### WG Policy

[*CIS Benchmarks Policy Report*](https://mentorship.lfx.linuxfoundation.org/project/0fd19dde-0990-4987-9ab3-2fe9b2ce26b2)

- 描述：执行 CIS benchmark 检查并产出 Policy Report CRD。
- 推荐技能：Golang、CLI、JSON
- 导师：Jim Bugwadia（@JimBugwadia）
- 上游 Issue（URL）：<https://github.com/kubernetes-sigs/wg-policy-prototypes/issues/29>

#### SIG Usability

[*Jobs-to-Be-Done study*](https://mentorship.lfx.linuxfoundation.org/project/a06b291e-6cab-4506-8d32-2d15264e48dc)

对用户访谈录音做定性分析，用于 Jobs-to-Be-Done 研究

- 描述：SIG Usability 正在做一项 Jobs-to-Be-Done 研究，目的是找出改进 Kubernetes UX 影响最大的领域。我们正在开展用户访谈，需要有人帮忙回溯已转写的录音，做标注并从对话中提炼洞察。总体而言，对于学过或从事过 UX / IA / 可用性工作的人，这是一个参与开源的好机会。
- 推荐技能：用户研究、UX、综合归纳（synthesis）
- 导师：Gaby Moreno（@morengab）、Tasha Drew（@tashimi）
- 上游 Issue（URL）：<https://github.com/kubernetes-sigs/sig-usability/issues/9>

#### SIG Architecture

[*开发用于评估 Kubernetes 依赖更新的工具*](https://mentorship.lfx.linuxfoundation.org/project/7c510003-5f52-45c2-b5de-b6664851d3de)

- 描述：实现命令行工具，帮助 Kubernetes 开发者评估新依赖——通过采集统计数据/指标，估算引入某个新依赖的代价。这需要深入 golang 依赖链（传递依赖/共享依赖），并提出新的指标来衡量「引入一个新东西有多沉重」或者「去掉一个东西能省多少」，从而让我们能排出优先级，从开发者工作流角度提升效率。
- 推荐技能：Golang、CLI
- 导师：Davanum Srinivas（@dims）
- 上游 Issue（URL）：<https://github.com/kubernetes/kubernetes/issues/98698>

#### SIG Cluster Lifecycle

[*为 `kubeadm upgrade apply` 增加 phases 支持*](https://mentorship.lfx.linuxfoundation.org/project/790f44dd-a690-4149-aad7-c7a5cbd7dc96)

- 描述：为 kubeadm 的 `upgrade apply` 命令实现「phases」支持。phases 的作用类似子命令，允许以更细的粒度执行功能。
- 推荐技能：Golang、CLI
- 导师：Lubomir I. Ivanov（@neolit123）
- 上游 Issue（URL）：<https://github.com/kubernetes/kubeadm/issues/1318>

### [Keptn](https://keptn.sh/)

[*改进 Prometheus 集成并暴露 Prometheus 指标*](https://mentorship.lfx.linuxfoundation.org/project/54adaade-8537-4150-b4ea-988454615ed7)

- 描述：当前实现中，Keptn 里的 Prometheus 集成缺少可定制性与配置项。此外，Keptn 核心服务也应被插桩以暴露 Prometheus 指标。本项目的目标是重构或重写该集成，并把 Prometheus 接入 Keptn 核心服务。
- 推荐技能：golang、有 Prometheus 使用经验
- 导师：Jürgen Etzlstorfer（@jetzlstorfer）
- 上游 Issue（URL）：<https://github.com/keptn-contrib/prometheus-service/issues/53>

[*通过 CLI 生成服务骨架*](https://mentorship.lfx.linuxfoundation.org/project/630a656a-74ee-4494-9467-b10201ae9b20)

- 描述：为 Keptn CLI 提供一个命令，用于生成模板仓库，以便开始开发 Keptn 服务集成。
- 推荐技能：golang、go-templates、Docker
- 导师：Jürgen Etzlstorfer（@jetzlstorfer）
- 上游 Issue（URL）：<https://github.com/keptn/keptn/issues/3034>

### [Kyverno](https://kyverno.io/)

[*用 Prometheus 监控 Kyverno*](https://mentorship.lfx.linuxfoundation.org/project/e01ba557-af88-4716-8efe-398ce31a6fb2)

- 描述：把 Kyverno 的策略执行指标发布到 Prometheus 与 Grafana。
- 推荐技能：Golang、Prometheus
- 导师：Shuting Zhao（@realshuting）
- 上游 Issue（URL）：<https://github.com/kyverno/kyverno/issues/256>

### [OpenTelemetry](https://opentelemetry.io/)

[*通读 OpenTelemetry 用户研究文档并落实修复*](https://mentorship.lfx.linuxfoundation.org/project/08b86a82-9603-4b17-89b1-cace6b341c16)

- 描述：落实用户研究文档中提出的修复项，让这个项目对最终用户更好用。
- 推荐技能：PHP
- 导师：Bob Strecansky（@bobstrecansky）
- 上游 Issue（项目 URL）：<https://github.com/open-telemetry/opentelemetry-php/projects/5>

### [TiKV](https://tikv.org/)

[*Coprocessor 插件*](https://mentorship.lfx.linuxfoundation.org/project/f0bb4ba5-e7e9-4678-8cd1-75f7a7977381)

- 描述：基于 Wasmer 实现一个基础的 coprocessor 插件运行时。
- 推荐技能：Rust
- 导师：Andy Lok（@andylokandy）、Alex Chi（@skyzh）
- 上游 Issue（URL）：<https://github.com/tikv/tikv/issues/8036>

[*为 TiKV 实现 Jepsen 测试*](https://mentorship.lfx.linuxfoundation.org/project/1417be44-d2e2-4cdd-8ba7-9de70b87e1a2)

- 描述：使用 TiKV Rust client 为 TiKV 构建基于 Jepsen 的集成测试框架。
- 推荐技能：Rust / Clojure
- 导师：ZiQian Qin（@ekexium）、Andy Lok（@andylokandy）
- 上游 Issue（URL）：<https://github.com/tikv/tikv/issues/9588>

[*支持 Windows 构建*](https://mentorship.lfx.linuxfoundation.org/project/0b27faeb-8d89-4f25-aabf-a6e4908c8450)

- 描述：让 TiKV 能在 Windows 上构建并运行。
- 推荐技能：Rust
- 导师：Andy Lok（@andylokandy）
- 上游 Issue（URL）：<https://github.com/tikv/tikv/issues/9103>

### [Tremor](https://www.tremor.rs/)

[*支持 Syslog 协议*](https://mentorship.lfx.linuxfoundation.org/project/8e98bdb5-a131-4298-a195-31962d1a8564)

- 描述：让 Tremor 能够接收与发送 Syslog 协议消息（<https://tools.ietf.org/html/rfc5424>），并尽可能支持那些可能偏离标准的 Syslog 实现。
- 推荐技能：Rust 编程（初学者亦可）、有一定 Syslog 经验（初学者亦可）
- 导师：Matthias Wahl（@mfelsche）、Anup Dhamala（@anupdhml）
- 上游 Issue（URL）：<https://github.com/tremor-rs/tremor-runtime/issues/12>

[*持续基准测试与基准测试基础设施*](https://mentorship.lfx.linuxfoundation.org/project/187dd140-0a0b-44f0-b5b8-23910692c1cf)

- 描述：搭建周期性运行 Tremor 基准测试的基础设施。
- 推荐技能：Rust 编程、GitHub CI、Shell 脚本、Linux 命令行
- 导师：Anup Dhamala（@anupdhml）、Darach Ennis（@darach）
- 上游 Issue（URL）：<https://github.com/tremor-rs/tremor-runtime/issues/722>

[*为 tremor-script 做基于性质的测试*](https://mentorship.lfx.linuxfoundation.org/project/04fda726-ab2a-4111-aaf2-3ec7b95771e5)

- 描述：扩展 tremor script 的基于性质的测试（property-based testing）。
- 推荐技能：Erlang 编程、Rust 编程、基于性质的测试（EQC）
- 导师：Heinz Gies（@Licenser）、Matthias Wahl（@mfelsche）
- 上游 Issue（URL）：<https://github.com/tremor-rs/tremor-runtime/issues/721>

[*Google Cloud 连接器*](https://mentorship.lfx.linuxfoundation.org/project/4e30e06e-1e2e-4f0b-b618-834599446c0c)

- 描述：为 Tremor 增加面向 Google Cloud Platform 的连接器。
- 推荐技能：Rust 编程（初学者亦可）、有一定 Google Cloud 或其他平台经验
- 导师：Darach Ennis（@darach）、Heinz Gies（@Licenser）
- 上游 Issue（URL）：<https://github.com/tremor-rs/tremor-runtime/issues/724>

### [Chaos Mesh](https://chaos-mesh.org/)

[*Chaos Engineering as a Service*](https://mentorship.lfx.linuxfoundation.org/project/5dd87db8-769b-4647-97c1-2bc4ab571808)

- 描述：Chaos Mesh 目前还不是「Chaos Engineering as a Service」的形态：
  - 可观测性差：混沌实验的结果不容易观察和判断，用户需要手工确认混沌效果是否生效。
  - [Chaosd](https://github.com/chaos-mesh/chaosd)（面向物理节点）过于简单：只支持命令行操作，不支持任务调度与生命周期管理。
  - 学习与运维成本高：Chaos Mesh 与 Chaosd 的维护方式不统一。
- 它应当成为一个统一的地方，用于管理多平台、多集群的混沌实验，并且能看到实验的监控数据。
- 推荐技能：Golang
- 导师：Wang Xiang（@[WangXiangUSTC](https://github.com/WangXiangUSTC)）
- 上游 Issue（URL）：<https://github.com/chaos-mesh/chaos-mesh/issues/1462>

[*丰富 AWS 混沌能力*](https://mentorship.lfx.linuxfoundation.org/project/1d49ebad-29fa-430c-8492-44f29ee61cc1)

- 描述：我们已经为 AWS Chaos 做了一个技术预览实现，目前可以注入一些简单混沌，比如停止/重启 EC2 实例。我们想让它更稳定、更结构化。AWS 混沌还有另一个方向：AWS 服务故障，这对测试基础设施自动化工具可能很有用。基本上我们要做两件事：用 localstack 丰富 e2e 测试用例；通过把 awscli 请求劫持到改造过的 localstack 来模拟 AWS 服务故障，从而提供更多混沌能力。
- 推荐技能：Golang、Python（可选）
- 导师：Zhiqiang Zhou（@STRRL）
- 上游 Issue（URL）：<https://github.com/chaos-mesh/chaos-mesh/issues/1472>

### [KubeEdge](https://kubeedge.io/en/)

[*为大规模集群支持多实例高可用 cloudcore*](https://mentorship.lfx.linuxfoundation.org/project/083f4362-1046-4939-9db7-fd0553de5875)

- 描述：Cloudcore 是 kubeedge 在云端的核心组件，负责把云端资源下发到边缘。当前 cloudcore 以 leader/follower 模式运行，同一时刻只有一个实例在工作。对于更大规模的集群，我们需要为 cloudcore 支持多实例高可用。
- 推荐技能：Golang、KubeEdge
- 导师：Kevin(Zefeng) Wang（@[kevin-wangzefeng](https://github.com/kevin-wangzefeng)）
- 上游 Issue（URL）：<https://github.com/kubeedge/kubeedge/issues/2543>

[*为边缘计算的特定场景设计更多测试*](https://mentorship.lfx.linuxfoundation.org/project/cf597b73-56fd-45b8-a605-5bb73f6b838d)

- 我们需要做一些设计，来增加更多测试，尤其是针对边缘计算的特定场景，例如：
  - 网络断开时的应用迁移
  - 网络不稳定时的系统稳定性
  - 周期性运行大规模集群测试
- 推荐技能：Golang、KubeEdge
- 导师：Fisher(Fei) Xu（@[fisherxu](https://github.com/fisherxu)）
- 上游 Issue（URL）：<https://github.com/kubeedge/kubeedge/issues/2544>

[*基于边缘侧 list-watch 的第三方 CNI/CSI 集成与验证*](https://mentorship.lfx.linuxfoundation.org/project/fc674c5f-3429-4591-9cae-8f58d347560f)

- 我们需要为边缘应用开发第三方 CNI/CSI 的集成与验证。
- 推荐技能：Golang、KubeEdge
- 导师：Zhe Gong（@[GsssC](https://github.com/GsssC)）、Fisher(Fei) Xu（@[fisherxu](https://github.com/fisherxu)）
- 上游 Issue（URL）：<https://github.com/kubeedge/kubeedge/issues/2545>

### [Thanos](https://thanos.io/)

[*Thanos 运维的多租户可观测性（Instrumentation）*](https://mentorship.lfx.linuxfoundation.org/project/328fcf60-0dd2-425d-93a4-06046e4166fb)

- 描述：Thanos 可以同时为多个租户存储与提供数据。但目前 Thanos 并不总能提供与租户相关的动作所需的这类内省信息（例如 external labels）。让管理员能按租户获取租户在查询、运维与写入方面的信息，可以带来可行动的洞察，并回答诸如「租户 X 的哪些数据被用得/查得最多」这类问题。在这次导师项目中，你将实现相关逻辑，极大改善大规模运行多租户 Thanos 的体验。你会学到更多 Go、插桩（instrumentation）、多租户、API，以及 SLO 这类 SRE 概念。
- 推荐技能：Go、Prometheus（基础）、插桩（基础）
- 导师：[@yashrsharma44](https://github.com/yashrsharma44)、[@kakkoyun](https://github.com/kakkoyun)
- 上游 Issue（URL）：
  - <https://github.com/thanos-io/thanos/issues/3572>

[*无状态 Ruler*](https://mentorship.lfx.linuxfoundation.org/project/74a898a5-d741-4c92-87c9-456541214395)

- 描述：Thanos Ruler 是 Thanos 中的关键组件，负责告警评估与记录规则。然而，少数几条庞大的规则就可能产生大量时序数据，从而限制了 Thanos Rule 的可扩展性，因为它使用的是单个内嵌 TSDB。记录/告警规则是监控基础设施的重要一环，所以我们希望确保用户能以简单的方式运行 Ruler 并对其扩缩容。目前除了把规则按功能分片到多个 Thanos Ruler 实例之外，没有办法扩展规则评估与存储。幸运的是，我们已经通过 Thanos Receiver 解决了跨多个进程扩展时序存储的问题。为了扩展规则评估与存储，在这次导师项目中，你将有机会实现这样一个提案：让 Thanos rule 组件具备无状态模式，把查询结果发送到 Thanos receive 的 hash-ring 上，而不是存到本地。你会学到 Go、时序数据库、分布式系统设计、Prometheus，当然还有 Thanos。
- 推荐技能：Go
- 导师：[@bwplotka](https://github.com/bwplotka)、@squat、[@kakkoyun](https://github.com/kakkoyun)
- 上游 Issue（URL）：
  - <https://github.com/thanos-io/thanos/issues/3761>

[*垂直分块（Vertical Block Sharding）*](https://mentorship.lfx.linuxfoundation.org/project/9920021d-11d2-4c7b-9534-c13e1b5660cc)

- 描述：目前 Thanos 的拓扑总体上按水平扩展设计。但随着时间推移，部署 Thanos 的用例与方法发生了变化。早期 Thanos 通过 sidecar 实现写入，现在 Thanos receiver 的用法已经相当常见。这意味着「TSDB block 尺寸确定」这个不变量不再成立。配合离线去重（offline deduplication）与任意 Receive 租户，数据可能被写入巨大的、常常有上百 GB 的 [TSDB block](https://thanos.io/tip/thanos/storage.md/#tsdb-block)。这让在这些 block 之上扩展 compaction 与查询操作变得更困难。这个工作的想法是，用一种常见的扩展技术——分片（sharding）——把大 block 垂直切成小 block。作为学员，我们会带着你朝这个目标推进，与有经验的开发者一起，为垂直分块交付透明的自动化！我们期待与你合作！在这次导师项目中，你会大量学习 Go 编程、分布式系统、时序数据库、Prometheus 与 Thanos！
- 推荐技能：Go
- 导师：[@bwplotka](https://github.com/bwplotka)、[@kakkoyun](https://github.com/kakkoyun)
- 上游 Issue（URL）：
  - <https://github.com/thanos-io/thanos/issues/3068>

[*gRPC Exemplars API*](https://mentorship.lfx.linuxfoundation.org/project/7ce99708-8ead-40df-ba12-6ed02f639c04)

- 描述：Exemplar 是一个很棒的方案，它能把指标与日志、链路等关联起来！最近 Prometheus 增加了对 OpenMetrics API 所定义 Exemplar 的支持。在 Thanos 中，凭借我们强大的部署灵活性，我们可以把 Exemplar 联邦到多集群乃至全局层面！在这个任务中，学员将与导师一起开发一个新的 gRPC API，使得在 Thanos 层面可以访问 Prometheus 的 exemplar。这是一项把新颖的前沿技术带入开源的工作，将极大地帮助 Thanos 用户。在这次导师项目中，你会大量学习 Go 编程、分布式系统、gRPC 可观测性、Prometheus 与 Thanos！
- 推荐技能：Go、gRPC
- 导师：[@squat](https://github.com/squat)、[@prmsrswt](https://github.com/prmsrswt)
- 上游 Issue（URL）：<https://github.com/thanos-io/thanos/issues/3435>

### [Crossplane](https://crossplane.io/)

[*Crisscross —— 用你选择的语言编写 controller*](https://mentorship.lfx.linuxfoundation.org/project/55f5e428-bf78-480d-81db-55eef0c4d293)

- 描述：Crossplane 提供了一大批 Kubernetes 自定义资源，让你可以编排 Kubernetes 之外的系统，其中包括 AWS S3 bucket、GCP CloudSQL 实例、Azure Cosmos 表、普通的 SQL 数据库、Helm release，甚至 Domino's 披萨。我们把这些称为「managed resource」。Crossplane 的目标是让平台团队构建自己的自定义资源，这些资源又由这些原语组合而成，而无需用 Go 编写 Kubernetes controller。[Crisscross](https://github.com/hasheddan/crisscross) 是一个实验性项目，让人不写 Go 代码就能给 Crossplane 增加新的 managed resource。我们希望有人帮忙完善 Crisscross 的概念验证。形式大致是写一个 Web 服务，暴露若干端点接收来自 Crossplane 的 CRUD 动词，并用它们编排外部系统——比如对一个 DigitalOcean Droplet 或 OpenStack Server 做 CRUD。熟悉 Go 是加分项（Crisscross 本身是 Go 写的），但不是必须的（Crisscross 的 managed resource 可以用任何语言编写）。
- 推荐技能：用任意语言编写 REST API。有一些 Go 经验，或有兴趣学习。
- 导师：@hasheddan、@negz、@jbw976
- 上游 Issue（URL）：<https://github.com/crossplane/crossplane/issues/2109>

[*把云资源导入 Crossplane*](https://mentorship.lfx.linuxfoundation.org/project/c63704b7-7199-486a-b715-4f17e4cf64ef)

- 描述：Crossplane 提供了一大批 Kubernetes 自定义资源，让你可以编排 Kubernetes 之外的系统，其中包括 AWS S3 bucket、GCP CloudSQL 实例、Azure Cosmos 表、普通的 SQL 数据库、Helm release，甚至 Domino's 披萨。我们把这些称为「managed resource」。Crossplane 的目标是让平台团队构建自己的自定义资源，这些资源又由这些原语组合而成，而无需用 Go 编写 Kubernetes controller。Crossplane 目前支持把已有的云基础设施（数据库等）「导入」到 Crossplane 管理中，但这样做很繁琐——你必须写一份与当前基础设施状态完全一致的 Crossplane YAML。理想情况下，Crossplane 应提供一个导入工具，用户指向一个已有的 RDS 实例（举例），就能生成代表该实例的 Crossplane YAML。
- 推荐技能：最好是 Go 编程，不过我们也接受用其他语言做这个工具的原型。
- 导师：@negz、@hasheddan、@jbw976
- 上游 Issue（URL）：<https://github.com/crossplane/crossplane/issues/1243>

[*自动化端到端测试基础设施*](https://mentorship.lfx.linuxfoundation.org/project/2e2239cf-2964-434f-a5c9-676b857fc29a)

- 描述：Crossplane 提供了一大批 Kubernetes 自定义资源，让你可以编排 Kubernetes 之外的系统，其中包括 AWS S3 bucket、GCP CloudSQL 实例、Azure Cosmos 表、普通的 SQL 数据库、Helm release，甚至 Domino's 披萨。我们把这些称为「managed resource」。Crossplane 的目标是让平台团队构建自己的自定义资源，这些资源又由这些原语组合而成，而无需用 Go 编写 Kubernetes controller。Crossplane 目前有大量单元测试，但自动化集成/e2e 测试还很欠缺。我们要测试的面积非常大（大约有上百个与云厂商交互的 controller），因此希望建立一套集成测试的最佳实践，让社区在改动 Crossplane 时能方便地贡献集成测试。
- 推荐技能：Go 编程、测试最佳实践。
- 导师：@hasheddan、@negz、@jbw976
- 上游 Issue（URL）：<https://github.com/crossplane/crossplane/issues/1033>

### [OpenEBS](https://openebs.io/)

[*一个易用的 OpenEBS 命令行界面（CLI）*](https://mentorship.lfx.linuxfoundation.org/project/ca619db0-1b2d-4fbb-a9a7-d4d24c4340c3)

- 描述：OpenEBS 是完全 Kubernetes 原生的，并以微服务方式实现。OpenEBS 可以通过 kubectl 或 Helm chart 安装，通过 Kubernetes 自定义资源管理。为了提升 OpenEBS 的易用性，提案是提供一个类似 kubectl 的易用 OpenEBS CLI，用来完成这些操作：
  - upgrade => 升级 OpenEBS 的 pool 与 volume
  - status => 打印各组件的就绪状态，验证运行 openebs pool 与 volume 的前置条件是否满足
  - version => 打印 OpenEBS 版本及相关镜像
  - describe => 描述 OpenEBS 组件状态，如 component/control plane、pool 与 volume
  - create => 创建 OpenEBS 资源
  - delete => 删除 OpenEBS 资源
- 推荐技能：Go、Kubernetes
- 导师：Kiran Mova（@kmova）
- 上游 Issue（URL）：<https://github.com/openebs/openebs/issues/2946>

[*用于监控 OpenEBS 的 Grafana Dashboard*](https://mentorship.lfx.linuxfoundation.org/project/d797e3e7-a036-4aa1-831a-fd06b00ed316)

- 描述：OpenEBS 是完全 Kubernetes 原生的，并以微服务方式实现。OpenEBS 可以通过 kubectl 或 Helm chart 安装，通过 Kubernetes 自定义资源管理。OpenEBS 的每个组件/服务都暴露 Prometheus 指标。本提案是提供用于监控 OpenEBS 服务的 Grafana dashboard。
- 推荐技能：Go、Kubernetes、Grafana、Prometheus
- 导师：Kiran Mova（@kmova）
- 上游 Issue（URL）：<https://github.com/openebs/openebs/issues/3333>

### [Volcano](https://volcano.sh/en/)

[*增强 GPU 支持*](https://mentorship.lfx.linuxfoundation.org/project/4d74f4f4-7eb0-4568-8e25-c58a736c08dd)

- 描述：Volcano 已经支持 GPU 共享，但还不够——device plugin 中尚未支持为一个容器使用多个 GPU。你的任务是完成 GPU 支持相关的功能。
- 推荐技能：Go（基础）、Kubernetes（基础）、Volcano
- 导师：@William-Wang
- 上游 Issue（URL）：<https://github.com/volcano-sh/devices/issues/12>

[*系统稳定性增强*](https://mentorship.lfx.linuxfoundation.org/project/79b69ae1-0ce4-46a6-affe-6338022ff40a)

- 描述：增加更多 UT/E2E 以覆盖更多典型场景。开展完整的压力测试与回归测试，输出测试报告，给出改进方案并落地执行。
- 推荐技能：Go、测试
- 导师：@Thor-wl、@William-Wang
- 上游 Issue（URL）：<https://github.com/volcano-sh/volcano/issues/1284>

[*阅读材料更新与补充*](https://mentorship.lfx.linuxfoundation.org/project/3562429e-6650-49e5-bcac-87095cdb0622)

- 描述：为了让 Volcano 更易用、更易理解，你的任务是改进阅读材料。
- 推荐技能：英语、Volcano
- 导师：@Thor-wl
- 上游 Issue（URL）：<https://github.com/volcano-sh/volcano/issues/1285>

### Project Rekor

[*CNCF 发布签名安全*](https://mentorship.lfx.linuxfoundation.org/project/8ffde3ac-79a5-4715-8d4d-10f2ce952536)

- 描述：Rekor 是一个新项目，提供安全的软件供应链透明日志 / 账本。本提案要研究的是：CNCF 项目可以如何实现对发布物的密码学签名，并把签名存入 Rekor 的透明日志。在此之后，应给出简单步骤与方法，让用户能对下载到的发布物获得安全保证。
- 推荐技能：脚本、GitHub、信息安全（理解密码学签名的基本应用，例如 GPG）。
- 导师：@lukehinds、@dlorenc、@bobcallaway
- 上游 Issue（URL）：<https://github.com/projectrekor/rekor/issues/144>

### [LitmusChaos](https://litmuschaos.io/)

[*为 Litmus portal 增加事件与告警基础设施*](https://mentorship.lfx.linuxfoundation.org/project/d9968740-faa6-4f6a-a943-dc9f427fd81c)

- 描述：LitmusChaos 是一个 Kubernetes 原生的混沌工程框架，帮助 SRE 与开发者发现部署中的弱点，混沌意图通过自定义资源来定义。Litmus portal 是一个 dashboard，专注于简化用户的混沌工程体验，并支持执行由一到多个混沌实验组成的复杂「混沌工作流」。这个 portal dashboard 需要改进以承载更多可观测性信息，主要形式是事件日志与告警，帮助用户收集关于混沌实验状态以及集群整体状态的重要信息。
- 推荐技能：Golang、TypeScript
- 导师：@gdsoumya、@ksatchit
- 上游 Issue（URL）：https://github.com/litmuschaos/litmus/issues/2429

### [SPIFFE/SPIRE](https://spiffe.io/)

[*在 SPIRE 中设计并实现健康/状态子系统*](https://mentorship.lfx.linuxfoundation.org/project/5c4a200d-b81e-4332-bea6-50120fbf28b4)

- 描述：SPIRE（<https://spiffe.io>）——SPIFFE 运行时环境——是一个可扩展系统，实现了 SPIFFE 标准所体现的各项原则。SPIRE 管理平台与工作负载的身份验证（attestation），提供用于控制验证策略的 API，并协调证书签发与轮转。作为一个关键系统，运维人员能够监控（并响应）其 SPIRE 部署的当前健康/状态非常重要。为此，SPIRE 需要生长出一个功能完整的健康子系统，能够收集其他子系统的状态并对外报告。在这个项目中，你将在 SPIRE 维护者的帮助与指导下设计并实现这个新子系统。
- 推荐技能：Go
- 导师：Andrew Harding（@azdagron）、Evan Gilman（@evan2645）
- 上游 Issue（URL）：<https://github.com/spiffe/spire/issues/2047>

## 总结

- **时间窗口很紧**：2 月 12 日截止申请、2 月 26 日出结果、3 月 1 日开学，也就是说从看到这份清单到提交申请只有不到两周，别把时间花在犹豫投哪个上。
- **技能匹配优先于项目名气**：Thanos 的四个课题全要 Go、TiKV 三个要 Rust、OpenTelemetry 那个只要 PHP、Kubernetes SIG Usability 甚至不需要写代码。按技能筛比按项目筛命中率高得多。
- **选题看「有没有一个已经讨论过的上游 issue」**：35 条每条都挂了 issue 链接，这些讨论串就是现成的方案草图，也是申请材料里唯一能体现你真的读过代码的地方。
- **边界**：这是 2021 年春季学期的具体批次清单，项目、导师、截止日期都只对那一批有效；机制（LFX 平台投标、按学期开放）长期有效，但清单不能当常设目录用。
- **容易踩的坑**：把「推荐技能」当成硬性门槛就放弃。多个课题明确写了「初学者亦可」（Tremor 的 Syslog 与 Google Cloud 连接器、TiKV 的 Windows 构建），导师看的是学习意愿与已经动过手的证据，而不是你已经精通。
