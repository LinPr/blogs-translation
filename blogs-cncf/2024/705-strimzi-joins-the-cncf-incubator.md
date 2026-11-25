# Strimzi 加入 CNCF 孵化器

> 原文标题：Strimzi joins the CNCF Incubator
> 原文链接：https://www.cncf.io/blog/2024/02/08/strimzi-joins-the-cncf-incubator/
> 发布日期：2024-02-08

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，**Strimzi 成为 CNCF 孵化项目**；它 2019 年 8 月进入 Sandbox，2024 年 2 月升级。
- Strimzi 用 operator 模式把「在 Kubernetes 上跑 Apache Kafka」的安装与 day-2 运维（升级、安全）自动化，降低运维复杂度。
- 项目 2017 年由 Red Hat 发起，现有 180+ 组织的 1600+ 贡献者、15 家公开[采用者](https://github.com/strimzi/strimzi-kafka-operator/blob/main/ADOPTERS.md)在生产环境使用。
- 里程碑数字：GitHub 4,200+ star、5,300+ PR、2,300+ issue、131 个 Release，`#strimzi` Slack 频道 2,800+ 用户。
- 三个 operator 分工明确：Cluster Operator 管集群与版本滚动升级，Topic Operator 管 `KafkaTopic`，User Operator 管 `KafkaUser` 与 ACL。
- 路线图包括完整支持基于 KRaft 的 Kafka 集群（移除 ZooKeeper）、broker 自动扩缩、cert-manager 集成、跨多集群的 stretch 集群，以及发布 Strimzi 1.0；StrimziCon 2024 定于 5 月 22 日线上举办，CFP 开放至 3 月 10 日。

## 导读

这不是一篇技术方案文，而是一份项目里程碑公告：Strimzi 从 Sandbox 升到 Incubator，官方顺带把项目定位、组件构成、社区数据和路线图集中交代了一遍。真正有信息量的是三处——三个 operator 各自的职责边界，说明「Kubernetes 原生」到底原生在哪儿；一组可核对的社区与代码指标；以及明确的下一步：KRaft 支持、自动扩缩、cert-manager 集成和 1.0 版本。文中还附了维护者与终端用户的原话，其中 Atruvia、Decathlon、LittleHorse 的用法描述比任何宣传语都更能说明这套东西在生产里是怎么被用的。

---

CNCF 技术监督委员会（TOC）已投票通过，接受 Strimzi 成为 CNCF 孵化项目。

Strimzi 专注于在 Kubernetes 上部署和运行 Apache Kafka 集群。Apache Kafka 是构建事件驱动微服务架构与实时数据管道的主流平台，设计上就具备水平扩展与容错能力。在 Kubernetes 上运行 Apache Kafka 可能很复杂，而 Strimzi 通过 operator 模式降低了这份复杂度，覆盖范围既包括初次安装，也包括升级与安全这类 day-2 运维。

Strimzi 由 Red Hat 于 2017 年开发，2019 年 8 月进入 CNCF Sandbox。该项目目前拥有来自 180+ 组织的 1600+ 贡献者，以及 15 家在生产环境中使用 Strimzi 的公开[采用者](https://github.com/strimzi/strimzi-kafka-operator/blob/main/ADOPTERS.md)，其中包括 Axual、Atruvia、Decathlon、LittleHorse 和 SBB 等。

> 「Strimzi 在让 Kafka 于 Kubernetes 上易于安装和管理这件事上做得非常出色。项目已经成熟到赢得了大量生产用户的信任。它周边的社区仍在持续增长，流程也已经搭建起来以承接这种增长。我很高兴看到 Strimzi 进入孵化阶段。」—— Matt Farina，Strimzi TOC Sponsor

> 「我既感到谦卑，也为我们所创造的东西能服务这么多人而自豪，我认为 Strimzi 有光明的未来。数据流架构和 Apache Kafka 的采用仍在以非常显著的速度增长。我们越能降低这些技术的运维成本和负担，就越多的人和组织能从中受益。要实现这样的愿景还有很多工作要做，但 Strimzi 成为 CNCF 孵化器的一部分之后，我真的很乐观：借助我们今天宣布的进展，我们可以扩大用户群、贡献者群体，也能因此扩大维护者队伍。」—— Tom Bentley，Strimzi 项目创始人兼维护者

> 「在 Kubernetes 上运行 Apache Kafka 集群并不容易，但从诞生起，Strimzi 在这个领域就一直是个规则改变者。用基于 operator 的方式来应对 day-2 运维负担，再加上 Kubernetes 通过自定义资源带来的声明式特性，这套组合广受好评。多年来 Strimzi 与用户一起成长，不断加入新特性、改进和缺陷修复，使其稳定并可用于生产。社区始终是一个开源项目成功与否的核心，而 Strimzi 有一个真正投入的社区。我非常自豪 Strimzi 被接受为 CNCF 孵化项目，因为这会让更多人信任它，看到它为在云原生环境中构建生产级数据与事件流架构所打开的空间。」—— Paolo Patierno，Strimzi 项目创始人兼维护者

**主要组件：**

Strimzi 提供三种不同的 operator：

- **Cluster Operator**，负责部署 Apache Kafka 集群，按期望配置启动 broker。它也负责处理任何 Apache Kafka 版本升级——需要时逐个滚动 broker。它还支持 Kafka Connect、Mirror Maker 2 等其他 operand。
- **Topic Operator**，负责处理 topic，让用户通过 `KafkaTopic` 自定义资源创建、更新和删除 topic。
- **User Operator**，对集群用户及相关 ACL（定义 topic 上的权限）提供同样的能力，通过 `KafkaUser` 自定义资源使用。
- 其他附加组件，为 Kafka 内的 OAuth 2.0 协议提供支持，提供基于 HTTP 的端点与 Kafka 集群交互，以及通过 ConfigMap 或环境变量进行配置。

{{< figure src="/images/posts/cncf/705-strimzi-joins-the-cncf-incubator/01-operators.svg"
    caption="三个 operator 的分工：三类自定义资源分别由一条独立的协调循环负责，互不耦合。" >}}

**值得注意的里程碑：**

- GitHub 4,200+ Stars
- 5,300+ pull requests
- 2,300+ issues
- 230+ contributors
- 131 Releases
- 15 家公开的生产用户
- `#strimzi` CNCF Slack 频道 2,800+ 用户

通过在 Kubernetes 上提供「云原生」方式运行 Apache Kafka，Strimzi 与包括 Prometheus、OpenTelemery、KeyCloak、OPA、Helm 等在内的其他 CNCF 项目实现了集成。

Strimzi 还在持续加入新特性与功能，包括：

- 完整支持基于 KRaft 的 Apache Kafka 集群，同时移除 ZooKeeper，并让用户能方便地从 ZooKeeper 模式迁移到 KRaft 模式。
- 更好地支持 Kafka broker 的自动扩缩。
- 与 cert-manager 之类的 TLS 证书管理工具更好的集成。
- 跨多个 Kubernetes 集群运行 stretch Kafka 集群。
- 发布 Strimzi 1.0。

Strimzi 社区还宣布了 [StrimziCon](https://community.cncf.io/events/details/cncf-virtual-project-events-2024-hosted-by-cncf-presents-strimzicon-2024-virtual/)，一个面向希望了解 Strimzi 与事件流的开发者、DevOps 工程师和解决方案架构师的活动。这场线上会议将于 5 月 22 日举行，[议题征集](https://sessionize.com/strimzicon-2024)开放至 3 月 10 日。

作为 CNCF 托管的项目，Strimzi 属于一个与自身技术利益一致的中立基金会，同时也属于更大的 Linux Foundation——后者提供治理、市场支持与社区推广。关于各成熟度级别的要求，请参阅 [CNCF 毕业标准](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

> 💡 **译注**：为什么「operator 模式」这件事值得单独拿出来说？Kafka 的运维难点不在「启动一个 broker」，而在于有状态组件的日常变更：改一个 broker 的配置要滚动重启且不能一次全停，升级 Kafka 版本要保证分区副本不丢数据，改 topic 的副本数或分区数要避免触发无谓的 leader 选举。这些操作靠人工执行容易出错，写成脚本又难以应对「执行到一半集群状态变了」的情况。Operator 的价值在于把「期望状态」和「当前状态」的比较放进一个持续运行的协调循环里，让 Kubernetes 的声明式模型去承担重试与收敛——这也是 Strimzi 把 topic、用户、ACL 都做成 CRD 的原因：一旦它们是 Kubernetes 资源，`kubectl`、GitOps、RBAC 就都能直接复用。

---

**终端用户与合作伙伴的支持言论**

> 「我从 2020 年初就开始在多家公司使用 Strimzi。刚开始用 Strimzi 时我也才刚接触 Apache Kafka，几乎不知道怎么运维一个集群。但 kube-native 的 Kafka CRD 让我可以凭借已有的 K8s 知识快速部署出一个健壮的集群。用 KafkaTopic CRD 管理 topic 也很轻松。在安全方面，Strimzi 用 KafkaUser 让事情变简单。在生产环境运行 Kafka 时，处理集群均衡、扩缩和监控是件令人望而生畏的任务，但与 KafkaRebalance CRD 的原生 Cruise Control 集成，加上提供的示例指标配置（Grafana + Prometheus），让我这个 Kafka 新手也能把东西做到生产可用。随着我的 Kafka 经验增长，我越来越能体会到 Strimzi 更高级的特性，比如新的 KafkaNodePool CRD、机架感知等等。」—— Colt McNealy，LittleHorse 创始人兼技术团队负责人

> 「Atruvia 大约 4 年前开始在生产环境使用 Strimzi。采用 Strimzi 之后，两名半团队成员的时间就足以支撑 150 个使用 Strimzi 托管 Kafka 的团队——这还包括了服务这些团队所花的时间，那是超出管理 Strimzi 这一技术工作之外的投入。通过 Strimzi 运维 Kafka 的两个主要方面是：云原生的设计与其系统架构契合得很好，以及 Strimzi 跟进支持新 Kafka 版本的速度。」—— Philipp Böcker，Atruvia 事件流产品负责人兼推动者

> 「Strimzi 让我们每天能把数亿条数据发送到生产环境。它显著缩短了数据管道的交付时间，并与我们的云原生技术栈无缝集成。它满足了我们将大量数据系统连接起来、同时保持高水平可扩展性、安全性和可靠性的需求。」—— Thomas Dangleterre，Decathlon 软件工程师

---

## 总结

- **事件本身**：Strimzi 从 2019 年 8 月的 Sandbox 升级为 CNCF 孵化项目，凭的是生产用户基数与社区治理成熟度，而不是新功能。
- **它解决的问题**：在 Kubernetes 上跑 Apache Kafka 的复杂度主要落在有状态组件的 day-2 运维（滚动升级、配置变更、安全），operator 模式把这些收敛进 Kubernetes 的声明式协调循环。
- **三个 operator 的边界要分清**：Cluster Operator 管集群与 Kafka 版本滚动（也管 Connect、Mirror Maker 2 等 operand），Topic Operator 管 `KafkaTopic`，User Operator 管 `KafkaUser` 与 ACL——判断某件事该找谁，看它对应的 CRD 是哪个。
- **数字上有一处原文自相矛盾**：正文说 180+ 组织的 1600+ 贡献者，里程碑列表写 230+ contributors；两者统计口径不同（前者更像仓库全域贡献者，后者更接近 operator 仓库的核心贡献者），引用时不要混用。
- **路线图看点**：KRaft 完整支持与 ZooKeeper 迁移路径、broker 自动扩缩、cert-manager 集成、跨集群 stretch 集群，以及 Strimzi 1.0——其中 KRaft 迁移是采用者最需要提前规划的一项。
- **生态位**：与 Prometheus、OpenTelemetry、Keycloak、OPA、Helm 的集成意味着它不只是一个 Kafka 安装器，而是把 Kafka 接进既有云原生运维体系的那一层适配。
