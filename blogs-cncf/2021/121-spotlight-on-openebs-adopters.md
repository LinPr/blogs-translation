# 聚焦 OpenEBS 的使用者

> 原文标题：Spotlight on OpenEBS adopters
> 原文链接：https://www.cncf.io/blog/2021/04/14/spotlight-on-openebs-adopters/
> 发布日期：2021-04-14
> 原文作者：Kiran Mova

---

## 核心要点

- CNCF 2020 年调研显示，55% 的受访组织已在生产使用有状态应用，另有 12% 在评估、11% 计划采用。
- 同一份调研把 MayaData（OpenEBS）列入最流行存储方案的前 5，其中超过 60% 的采用者已在生产环境使用。
- 使用最集中的三个有状态负载是 Elasticsearch、Prometheus、PostgreSQL，也是 Kubernetes 早期就有 operator 支撑的三类负载。
- Arista Networks 约 90% 用量跑在基于 ZFS 的 cStor 上，10% 跑在较老的 Jiva 引擎上，覆盖 Dev / Staging / Prod 多套集群。
- CNCF 与 Linux Foundation 用 OpenEBS 承载 DevStats、MariaDB、ElasticSearch、Postgres 等，全部有状态应用跑在裸机上。
- ByteDance 在 Elasticsearch 负载上用 Local PV + Dynamic Provisioning，拿到接近本地磁盘或 host path 的 IO 性能。

## 导读

这篇文章是 OpenEBS 社区的使用者画像汇总，回答的是「谁在用、拿来跑什么、为什么留下」这三个问题。作者从前 5 个采用者的 ADOPTERS.md 里挑出具体场景，逐个列出「What Worked Well」的条目，最后用一张表把企业与有状态负载对上。读完之后你能拿到一份真实的选型参照：如果自己的负载也是 Elasticsearch / Prometheus / PostgreSQL 这一类，可以直接对照别人踩过的坑；也能看清 OpenEBS 各存储引擎（cStor、Jiva、Local PV、Mayastor）分别被用在什么位置。

---

开源社区最好的地方之一，就是用户愿意分享自己的专业经验，也愿意说出抱怨。这种真实世界的经验分享，帮助我们学会别人是怎么解决我们可能正面临的问题。OpenEBS 社区也一样——很多用户花时间填写了 [Adopters.md](https://github.com/openebs/openebs/blob/master/ADOPTERS.md)，分享他们如何使用 OpenEBS 这个 Container Attached Storage（CAS）领域的领先方案，以及它如何在用 Kubernetes 承载数据的同时解决他们的常见问题。

先补充一点背景。如果你已经知道 CAS 是什么，可以直接跳过。简单说，Container Attached Storage（CAS）把存储系统拆解成许多松耦合的服务，为*单个工作负载*、*单个小团队*提供存储。这些服务独立运行，同时通过副本（本地和远端都可能有）提供更高层级的韧性。由于这种分布式特性，该方案既适配云原生架构，也适配云原生的组织结构。

下图对比这两种存储组织的差别：

{{< figure src="/images/posts/cncf/121-spotlight-on-openebs-adopters/01-compare.svg" caption="CAS 把存储控制面拆成随工作负载部署的服务：每个工作负载、每个小团队各有一套，韧性靠软件副本提供，而非外置阵列。" >}}

OpenEBS 最初由 [**MayaData**](https://mayadata.io/) 开发，现在是 CNCF Sandbox 项目，拥有一个由组织和个人组成的活跃社区。

OpenEBS 包含：

- 多种形态的**本地卷管理**，
- 两个版本的 **NFS**，面向需要 *read-write-many* 的工作负载，
- 以及越来越知名的高性能 **Mayastor**。

作为领先的开源 Container Attached Storage 软件，OpenEBS 自 2017 年初首次发布以来，已经成为不少 Kubernetes 部署的常用存储方案。这一点在 [CNCF 2020 年调研报告](https://www.cncf.io/wp-content/uploads/2020/11/CNCF_Survey_Report_2020.pdf) 中也有体现：55% 的受访组织已在生产中使用有状态应用，其余组织中 12% 在评估、11% 计划采用。调研还把 MayaData（OpenEBS）列入最流行存储方案的前 5，其采用者中超过 60% 已在生产实例中使用。

*图片来源：cncf.io*

## 参考采用者

本文汇总了一些 OpenEBS 采用者分享的经验。你也可以直接去读这些内容，并在这里贡献你自己的：<https://github.com/openebs/openebs/blob/master/ADOPTERS.md>。

先来个快速预览——如你所见，作为存储方案，OpenEBS 的用例非常多样：从跑在 Raspberry Pi 上的家庭实验室，到某些最大电商或金融分析公司的后端。

本文中我们整理了采用者名单，挑出几个用例来突出主要工作负载，以及那些帮助组织高效、可靠地承载有状态（韧性负载与非韧性负载）的关键特性。虽然有不少数据点帮我们了解了组织层面的用例，但一个有意思的发现是 OpenEBS 承载的工作负载种类之多。翻遍这些负载，最常使用 OpenEBS 的是：

- Elasticsearch
- Prometheus
- PostgreSQL

用图形的方式看最常用负载会更简单：

注意 Elastic 和 Prometheus 同时也是 Kubernetes operator 最早支持的有状态负载。即使是那些本来不用于有状态负载的 Kubernetes 部署，也常常会随着 Kubernetes 平台自身的运维而跑起 Elastic 和 Prometheus。

### [Arista Networks](https://www.arista.com/en/)

作为早期采用者之一，Arista 使用 OpenEBS 的用例特别有意思：随着时间推移，他们开始跑多个有状态应用，包括 **Gerrit（多个变体）、NPM、Maven、Redis、NFS、Sonarqube**，以及若干内部存储工具。

Arista 在多套集群实例上使用 OpenEBS，包括 Dev、Staging 和 Prod。大约 90% 的用量在基于 ZFS 的 OpenEBS cStor 上，10% 的用量在较老的 Jiva 存储引擎上。

#### 对 Arista 有效的部分

- OpenEBS 对 Kubernetes 滚动升级的无缝支持；尤其是在无需所有副本/节点在线的情况下维持 master 节点多数派。
- 退化副本的自动重新部署，无需运维介入。
- 卷分散在集群的多个节点上。
- 让开发者可以专注于核心开发，而不必操心存储架构。
- 与其他流行存储方案相比，OpenEBS 运行所需的节点数相对更少。
- OpenEBS 允许通过 NDM 与 cStor Pool 对存储节点做大量自定义配置——从而掌控底层节点。
- 通过 `helm install` 一行命令完成部署。
- OpenEBS 把应用节点与存储节点解耦，便于隔离维护、优化以及高效的灾难恢复。
- OpenEBS 借助 iSCSI 存储网络协议解耦存储与应用。

[CodeWave](https://codewave.eu/)

CodeWave 交付可扩展的定制 Web 方案，并为全球客户运营云上基础设施。其大部分应用负载跑在裸机集群上，部分节点位于基于内核的虚拟机中。

CodeWave 在预发与生产实例上用 OpenEBS 的 Jiva 存储引擎承载一批有状态应用，包括：

- Bitwarden，
- Bookstack，
- Allegros Ralph，
- LimeSurvey，
- Grafana，
- Hackmd/Codimd，
- MinIO，
- Nextcloud，
- Percona XtraDB Cluster Operator，
- Nextcloud，
- SonarQube，
- Sentry，以及
- JupyterHub。

#### 对 CodeWave 有效的部分

CodeWave 认为**易用性**与**集群上的稳定性**是最突出的优势，这让 OpenEBS 胜过其他存储方案。在这个用例里，CodeWave 也确认了把 OpenEBS 作为默认 StorageClass 在多个层次上的广泛使用，包括持久数据库、实时文件存储和备份。

### [Cloud Native Computing Foundation (CNCF)](https://www.cncf.io/)

CNCF 是由 Linux Foundation 运营的最大的非营利项目之一，目标是构建并推动新兴云原生框架与工具的采用。作为云原生倡导的旗手之一，CNCF 致力于开源、厂商中立项目生态的成长与采用。多年来，CNCF 孵化了包括 Kubernetes、Prometheus 和 Envoy Proxy 在内的多个开源项目，帮助它们成长并扩大采用。

除了把 OpenEBS 纳入其 [Sandbox 项目](https://www.cncf.io/sandbox-projects/) 从而扮演赋能者之外，CNCF 和 Linux Foundation 自身也持续在测试与生产实例上使用 OpenEBS 承载一批有状态应用，包括：

**CNCF：**

- PostgreSQL（含自动备份）
- NFS server（用于允许多客户端读写访问）
- Nginx（提供主页、备份、CSV 报表等）
- 用于存放 Git 仓库克隆的存储
- 所有 DevStats 应用（自研）

**The Linux Foundation：**

- MariaDB 数据库（Helm master + slave 复制，自动备份）
- ElasticSearch 集群（Helm chart master + 4 个 slave 节点）
- Postgres（含自动备份）
- Redis
- Grimoire 栈（CHAOSS）
- 用于存放 Git 仓库克隆的存储
- 自研工具（SDS——同步数据源，用于拉取 Grimoire 数据的 Golang 编排器）

#### 对 CNCF 有效的部分

在这个用例里，CNCF 确认所有有状态应用都跑在裸机服务器上，并因运行速度而选择 OpenEBS Local PV 存储引擎来承载有状态数据库。此外，CNCF 也使用 NFS server（底层是 Local Persistent Volume）来允许多客户端访问。总结来说，CNCF 确认 Kubernetes 上安装的一切都以 OpenEBS 作为存储方案。

目前使用 OpenEBS 提供存储的 CNCF / Linux Foundation 站点列表：

- [https://devstats.cncf.io](https://devstats.cncf.io/)（及其所有子项目）——生产实例
- [https://teststats.cncf.io](https://teststats.cncf.io/)（及其所有子项目）——测试实例
- https://devstats.coreinfrastructure.org
- [https://devstats.graphql.org](https://devstats.graphql.org/)
- [https://devstats.cd.foundation](https://devstats.cd.foundation/)
- https://devstats.cncf.io/backups（备份）
- DevStats REST API：https://devstats.cncf.io/api/v1（详情见[此处](https://github.com/cncf/devstatscode#api)）

### [ByteDance](https://www.bytedance.com/)

ByteDance 是一家互联网公司，在全球运营一系列技术驱动的内容平台。通过 TikTok 等热门平台，ByteDance 让人们借助新兴技术建立连接、创作内容。

ByteDance 是 OpenEBS 的企业采用者之一，一直在 Elasticsearch 有状态负载上使用它，目前正在评估更广泛的使用。

#### 对 ByteDance 有效的部分

ByteDance 使用 OpenEBS Local PV 存储引擎，从工作节点上的本地磁盘或 host path 创建持久卷。这让 ByteDance 获得与该卷所基于的本地磁盘或文件系统（host path）等同的性能。此外，ByteDance 还利用了 OpenEBS 的 **Dynamic Provisioning** 特性，并称该特性帮他们在 Elasticsearch 集群里节省了大量设置与维护存储磁盘的时间。

下面是部分 OpenEBS 企业采用者及其负载的快速快照。

| 企业 | Elasticsearch | Prometheus | PostgreSQL | Redis | MySQL |
| --- | --- | --- | --- | --- | --- |
| [Arista Networks](https://www.arista.com/en/) |  |  |  | Yes |  |
| [ByteDance](https://www.bytedance.com/) | Yes |  |  |  |  |
| [CNCF, The Linux Foundation](https://www.linuxfoundation.org/) | Yes |  | Yes | Yes |  |
| [KubeSphere](https://kubesphere.io/) | Yes | Yes |  | Yes | Yes |
| [Optoro](https://www.optoro.com/) | Yes | Yes | Yes | Yes | Yes |
| [Orange](https://www.orange.com/en/home) |  | Yes | Yes | Yes | Yes |

> 💡 **译注**：为什么 Elasticsearch / Prometheus / PostgreSQL 会成为 Kubernetes 上有状态存储的「三大件」？因为它们都是自带 operator、且对存储的诉求相对可预测的负载：Elasticsearch 需要每分片独占卷并容忍副本重建，Prometheus 是纯追加写的时序数据、对单卷 IO 要求中等但对容量要求持续增长，PostgreSQL 关心 fsync 延迟与一致性而非吞吐峰值。这三类正好覆盖了「随机读写 + 顺序追加 + 强一致」三种 IO 形态，所以一个存储方案能不能吃下这三个负载，基本就决定了它能不能在云原生环境里通用。反过来说，读这份采用者名单时也要注意：文中出现的是**引擎**（cStor / Jiva / Local PV / Mayastor），它们的能力边界差别很大，不能把某一家用好 cStor 的经验直接套到 Local PV 上。

## 结语

通过这篇文章，我们不仅想突出 OpenEBS 采用者分享的用例，也想对这个活跃社区持续的反馈与支持表达感谢。正是这些合力帮助我们做出了一个能回应团队真实需求的方案：以更高的敏捷性、韧性、成本节省，以及摆脱云与存储绑定的自由来运行有状态负载。

随着 OpenEBS 继续成为大量工作负载的默认存储方案，并积累成功的用例（尤其是在 Kubernetes 上运行开源数据库方面），我们相信 OpenEBS 采用度的增长还会持续多年。

### 资源：

阅读采用者用例或贡献你自己的：<https://github.com/openebs/openebs/blob/master/ADOPTERS.md>。

我们的许多用户活跃在 Kubernetes 的 **#OpenEBS** 频道。欢迎加入我们、提问并分享你的经验：<https://openebs.io/community>

如果你对 Rust 以及 Kubernetes 上数据的性能感兴趣，还有一个专属于 OpenEBS Mayastor 的 Discord 服务器：<https://discord.gg/zsFfszM8J2>

---

## 总结

- 这份名单的读法不是「谁的部署最大」，而是「同一个项目里不同引擎出现在什么位置」：本地性能优先用 Local PV，需要 ZFS 快照与多副本用 cStor，早期场景用 Jiva，高性能块存储看 Mayastor。
- CNCF 与 Linux Foundation 的用例最能说明问题——他们把 DevStats、MariaDB、ElasticSearch、Postgres 全放在裸机的 Local PV 上，理由是**运行速度**；这意味着「存储方案选型」在有状态数据库场景里首先是延迟问题，其次才是功能问题。
- Arista 的 90/10 分布（cStor / Jiva）提示了一个常见路径：新负载落在新引擎上，老负载留在惯性里，最终形成双引擎并存的运维面。
- CodeWave 提到的「默认 StorageClass 覆盖持久数据库、实时文件存储和备份」是被低估的价值：存储抽象真正的收益是让同一套 StorageClass 语义贯穿开发与备份流程，而不是某个基准测试的 IOPS。
- 容易忽略的边界：官方调研数字（55% 生产使用有状态应用）与「前 5 存储方案」的排名来自 2020 年的自报数据，样本与口径都由调研方决定，引用时应带年份，不宜当成当前市场份额。

*本文为 OpenEBS 社区与 MayaData 视角的采用者汇总，涉及引擎能力对比时请以各项目文档为准。*
