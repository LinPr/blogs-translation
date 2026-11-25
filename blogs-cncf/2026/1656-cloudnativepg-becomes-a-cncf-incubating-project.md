# CloudNativePG 晋级 CNCF 孵化项目

> 原文标题：CloudNativePG becomes a CNCF Incubating Project
> 原文链接：https://www.cncf.io/blog/2026/11/10/cloudnativepg-becomes-a-cncf-incubating-project/
> 发布日期：2026-11-10

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票接纳 CloudNativePG 为孵化项目；它 2025-01-21 才进入 sandbox，不到两年完成晋级。
- 项目是一个 Kubernetes operator，直接管理 PostgreSQL Pod 而不用 StatefulSet，内置流复制、自动故障切换、连接池、连续备份与 PITR。
- sandbox 期间发布 5 个版本（1.26–1.30），最新 v1.30.1 于 2026-09-23 发布；1.28 把基于 quorum 的故障切换转为 stable。
- 50 多家组织被列为生产采用者（含 IBM、Google Cloud、Microsoft Azure、Tesla、Ericsson），其中 10 家是 2026 年新增。
- 路线图：v1.31 约 2026-12 发布并原生支持 Barman Cloud，v1.32 约 2027-03 全面转向 CNPG-I 插件架构；Klio 于 2026 年底前推出，2027 年申请毕业。
- 规模数据：9,500 stars、7,301 个 PR、4,403 位贡献者（来自 1,487 个组织、49 个国家）、2.74 亿次 operator 下载。

## 导读

一条 CNCF 项目晋级公告，值得读的地方不在"晋级"本身，而在它顺带交出的作业：五个版本各解决了什么、架构上为什么敢不用 StatefulSet、以及为什么 2027 年才申请毕业。CloudNativePG 走的是"把 PostgreSQL 变成真正的 Kubernetes 原生资源"这条路线——状态、复制、故障切换全部交给声明式 API 和 operator 协调，而不是在 Pod 外面接一套 failover 工具。对正在评估"要不要在 Kubernetes 上跑生产 PostgreSQL"的团队，这篇公告里的组件清单和路线图比祝贺词有用得多。

---

CNCF 技术监督委员会（TOC）投票决定接纳 [CloudNativePG](https://www.cncf.io/projects/cloudnativepg/) 为 CNCF [孵化项目](https://landscape.cncf.io/?item=app-definition-and-development--database--cloudnativepg)。

CloudNativePG 是一个开源的 Kubernetes operator，负责管理高可用 PostgreSQL 集群的完整生命周期。金融服务、保险、电信、汽车、零售和公共部门的各种组织用它来在 Kubernetes 上运行生产 PostgreSQL，而不必额外接一套独立的故障切换工具。

"2019 年，我们这个小团队在意大利普拉托（Prato）冒出的一个疯狂想法，如今正在成为在生产环境运行 PostgreSQL 的标准方式——它带来了 Kubernetes 所提供的声明式配置、标准化、不可变性和安全性，"EDB 副总裁兼杰出工程师、CloudNativePG 联合创始人兼维护者 Gabriele Bartolini 说。"我们没有接受现状：我们决定把 PostgreSQL 和 Kubernetes 同时推进到新的疆域。这很有挑战，也经历过艰难时刻，但今天我们拥有了大规模运行 PostgreSQL 的最佳方式之一。孵化只是阶梯上的又一级，旅程还在继续。"

## CloudNativePG 的里程碑与生态发展

CloudNativePG 采用主备（primary/standby）架构，并内置原生流复制。它不依赖外部工具，而是直接与 Kubernetes API 集成，因此集群状态像其他任何 Kubernetes 资源一样被声明、协调和观测。Operator 负责自动故障切换、滚动升级、自愈、连接池、连续备份和时间点恢复（point-in-time recovery，PITR）。它把 PostgreSQL 实例作为自己直接管理的 Pod 来运行，不使用 StatefulSet。

> 💡 **译注**：不用 StatefulSet 是这个项目最反直觉的设计决定，也是它"原生"二字的来源。StatefulSet 只保证"稳定网络标识 + 稳定存储 + 有序启停"，它并不知道哪个 Pod 是主库；而 PostgreSQL 的故障切换恰恰要求"我知道谁是主库、并且我能决定把谁提升为主库"。CloudNativePG 自己创建 Pod、自己维护实例身份与角色标签，于是提升（promotion）、隔离旧主库（fencing）、原地大版本升级这些动作可以在 operator 的协调循环里一步完成，而不是等 StatefulSet 的滚动节奏。代价是它接管了更多职责，收益是故障切换的语义不再被 StatefulSet 的抽象挡住。

EDB 在 PostgreSQL 上深耕二十余年，是该项目的主要贡献者。EDB 创建了 CloudNativePG 并于 2024 年将其提交给 CNCF，随后在 2025 年 1 月 21 日被正式接纳为 [sandbox 项目](https://www.cncf.io/sandbox-projects/)。自那以后，社区发布了五个版本（1.26 到 1.30），以及持续进行的补丁版本。最新的 v1.30.1 于 2026 年 9 月 23 日发布。亮点包括：

- **声明式、离线的原地大版本升级**（1.26）
- **PostgreSQL 扩展的动态加载**（1.27）
- **基于 quorum 的故障切换**晋升为 stable（1.28）
- **动态网络访问控制**（1.29）
- **基于 Lease 的安全主库选举机制**，以及新的 **DatabaseRole 资源**——自动签发并续期 TLS 客户端证书，实现免密码认证（1.30）

项目还参与 CNCF LFX Mentorship 计划，并在一份专门的治理仓库中把治理流程正式化，所有投票都以公开透明的方式记录为 GitHub issue。

CloudNativePG 通过有文档记录的集成连接更广泛的云原生生态，包括 [External Secrets](https://cloudnative-pg.io/documentation/current/cncf-projects/external-secrets/) 和 [Cilium](https://cloudnative-pg.io/documentation/current/cncf-projects/cilium/)。它也能与 cert-manager 配合管理 TLS 证书，通过内置的 Prometheus exporter 暴露指标，还提供 [Keycloak OAuth validator](https://github.com/cloudnative-pg/postgres-keycloak-oauth-validator)。2026 年 9 月的一篇 [CNCF 博客](https://www.cncf.io/blog/2026/09/16/running-openbao-on-kubernetes-with-a-cloudnativepg-postgresql-backend/)展示了这一实践：OpenBao 运行在 Kubernetes 上，以 CloudNativePG 作为其后端存储。该部署使用三实例集群和基于 quorum 的同步复制，在故障切换期间保护数据。DatabaseRole 资源签发并续期 TLS 客户端证书，因此没有任何数据库角色需要密码。显式的 `pg_hba` 规则要求证书认证，调度规则则让 PostgreSQL 跑在独立可用区的专用节点上。

被列为生产采用者的组织已超过 [50 家](https://github.com/cloudnative-pg/cloudnative-pg/blob/main/ADOPTERS.md)，包括 IBM、Google Cloud、Microsoft Azure、GEICO Tech、Akamai、Novo Nordisk、REWE International、PZU Group、Tesla、Ericsson，以及荷兰税务与海关管理局（Belastingdienst）。其中 10 家是在 2026 年新增的。

## CloudNativePG 的路线图

[CloudNativePG 路线图](https://github.com/orgs/cloudnative-pg/projects/1/views/1)包括计划于 2026 年 12 月前后发布的 v1.31，以及 2027 年 3 月前后的 v1.32。1.31 版本将原生支持 Barman Cloud，而从 v1.32 起将完全转向 [CNPG-I 插件架构](https://cloudnative-pg.io/docs/1.27/cnpg_i/)。基于 CNPG-I 构建的多层云原生备份与恢复方案 Klio 将在 2026 年底前推出。

除了版本发布，项目还计划：

- 把对开源项目安全基线（OSPS Baseline）的合规程度提升到 level 3
- 于 2027 年申请 CNCF 毕业
- 发布一批蓝图，通过 CloudNativePG 把 PostgreSQL 与 OpenTelemetry、Keycloak、SPIFFE/SPIRE 等其他 CNCF 项目集成起来
- 发布一组可分发的测试，任何人都能运行它来验证一个环境；随后推出官方的 CloudNativePG 一致性（conformance）计划，以支持更多发行版和基于 CNPG-I 构建的第三方插件
- 恢复参与 CNCF LFX Mentorship 计划

## 主要组件

CloudNativePG 的[主要组件](https://cloudnative-pg.io/documentation/current/architecture/)如下：

- **Operator 与 Cluster 资源：** 控制器与核心自定义资源，声明并协调整个 PostgreSQL 集群。它直接管理 Pod、卷、Service 和 Secret，不使用 StatefulSet，并逐个实例地编排故障切换与滚动升级。
- **Instance Manager：** 以 PID 1 运行在 PostgreSQL 容器内，没有 sidecar。它管理 PostgreSQL 的生命周期与提升，上报健康状态和复制延迟，提供数据库感知的探针，并在 PostgreSQL 内部协调 Database、Publication、Subscription 和 DatabaseRole 资源。
- **Operand 镜像与镜像目录：** 由项目维护的 PostgreSQL 容器镜像，以及用于跨集群管理版本的声明式目录。
- **CNPG-I：** 插件接口，让社区无需 fork 就能扩展 CloudNativePG，备份与恢复方案正是从这里接入。
- **备份与恢复：** 目前的 Barman Cloud 插件，以及即将推出的 Klio——基于 CNPG-I 构建的多层云原生备份与恢复方案。
- **工具链：** `kubectl cnpg` 插件、Helm chart、仪表盘，以及基于 PgBouncer 的连接池。

{{< figure src="/images/posts/cncf/1656-cloudnativepg-becomes-a-cncf-incubating-project/01-components.svg"
    caption="CloudNativePG 的三层结构：Operator 直接创建并管理 Pod（不经 StatefulSet），每个 PostgreSQL 容器里的 Instance Manager 以 PID 1 负责生命周期与提升，CNPG-I 插件则在旁路接入备份恢复等能力。" >}}

## 关键数据

- [9,500 GitHub Stars](https://github.com/cloudnative-pg/cloudnative-pg)
- [7,301 个 pull request](https://github.com/cloudnative-pg/cloudnative-pg/pulls)
- [3,905 个 issue](https://github.com/cloudnative-pg/cloudnative-pg/issues)
- [4,403 位贡献者，来自 1,487 个组织和 49 个国家](https://www.cncf.io/projects/cloudnativepg/)
- [2.74 亿次 Operator 下载](https://github.com/cloudnative-pg/cloudnative-pg/pkgs/container/cloudnative-pg)
- [1.92 亿次 Postgres operand 下载](https://github.com/cloudnative-pg/postgres-containers/pkgs/container/postgresql)

## CNCF 托管的项目

CNCF [TOC](https://www.cncf.io/people/technical-oversight-committee/)为云原生项目与社区提供技术领导。它定义并维护基金会的技术愿景，批准新项目，并在各个成熟度层级上引导它们。TOC 还让项目在整体[生态](https://landscape.cncf.io/)中对齐，制定跨领域的标准与最佳实践，并与终端用户合作以确保长期可持续性。作为其[原则](https://github.com/cncf/toc/blob/main/PRINCIPLES.md)的一部分，TOC 会在项目满足孵化要求、并继续向毕业推进的过程中对其进行评估与支持。

作为 CNCF 托管项目，CloudNativePG 现在属于一个与其技术利益一致的中立基金会，也属于更大的 Linux Foundation——后者提供治理、市场支持和社区推广。CloudNativePG 加入的孵化阶段技术项目包括 Artifact Hub、Backstage、Chaos Mesh、Cloud Custodian、Confidential Containers、Container Network Interface (CNI)、Contour、Cortex、Emissary-ingress、Fluid、gRPC、HAMi、k8gb、Keycloak、KServe、Kubescape、KubeVela、KubeVirt、Lima、Litmus、Longhorn、Meshery、metal3-io、Microcks、NATS、Notary Project、OpenCost、OpenFeature、OpenFGA、OpenKruise、OpenYurt、Operator Framework、Strimzi、Tekton、Thanos、Volcano 和 wasmCloud。

关于各层级的详细成熟度要求，请访问 [CNCF 毕业标准](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

---

## 总结

- **晋级的实质是"路线图可信"。** TOC 看的是五个版本连续交付、治理正式化、采用者名单可核查；sandbox 到 incubating 不到两年，说明这些证据是现成的。
- **架构选择的取舍很清楚：** 放弃 StatefulSet 换来对主库身份与提升的完全控制，代价是 operator 承担更多职责。这个取舍适合把 PostgreSQL 当"有状态一等公民"来运营的团队。
- **安全与备份正在补齐最后两块：** 1.30 的 DatabaseRole + 自动 TLS 证书把"免密码认证"做成声明式；1.31 原生 Barman Cloud、Klio 与 CNPG-I 把备份恢复插件化。
- **毕业时间点在 2027 年，不是现在。** 路线图里 OSPS Baseline level 3、一致性测试与 conformance 计划，都是为毕业准备的门槛项。
- **生态定位是"数据库层的粘合点"：** 对上接 OpenTelemetry、Keycloak、SPIFFE/SPIRE，对下接 Cilium、External Secrets、cert-manager——这些集成比版本号更能说明它想占的位置。
