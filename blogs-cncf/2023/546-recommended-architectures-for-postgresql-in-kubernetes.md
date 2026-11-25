# Kubernetes 上运行 PostgreSQL 的推荐架构

> 原文标题：Recommended architectures for PostgreSQL in Kubernetes
> 原文链接：https://www.cncf.io/blog/2023/09/29/recommended-architectures-for-postgresql-in-kubernetes/
> 发布日期：2023-09-29
> 原文作者：Gabriele Bartolini（EDB 云原生副总裁，CloudNativePG 维护者）

---

## 核心要点

- Kelsey Hightower 2018 年说「Kubernetes 支持有状态负载，我不支持」，2023 年改口「可以，因为和跑在 VM 上本质相同」；作者更进一步：满足前提时，PostgreSQL 在 Kubernetes 上跑得比 VM 更好。
- 前提只有三条：团队懂 Kubernetes、懂 PostgreSQL、有一个能管完整生命周期的可靠 operator（如 CloudNativePG）。
- 核心建议：用 **Postgres 应用层复制**同步状态，不要用存储层复制——存储复制不会改善 RPO/RTO，只会引入写放大拖慢性能。
- 别把数据中心「孤岛化」成一个数据中心一个集群；应该在单集群内用 3 个以上可用区，开箱即得区域内 RPO=0、低 RTO 的高可用。
- 分级从「共享一切」到「共享工作负载 + 本地存储」再到「专有节点 + 本地存储（shared nothing）」；实测同构集群可跑到 1.8 万+ OLTP 级 TPS，主库突然故障不丢数据。
- 跨区域用 CloudNativePG 的 replica cluster：仅靠从对象存储拉取 WAL 即可追平，跨区灾备 RPO 上限约 5 分钟；开启流复制可压到接近 0。

## 导读

这是一篇立场鲜明的架构建议文。作者以 CloudNativePG 维护者的身份，回应了「数据库该不该跑在 Kubernetes 上」这个长期争论：他认为问题不在能不能，而在有没有人、有没有 operator、以及架构有没有按 Kubernetes 的方式设计。文章把可选架构按「故障域大小」排成阶梯——从共享存储到 shared nothing——并反复强调一条主线：状态同步应该交给 PostgreSQL 自己的复制机制，而不是存储层。读者能拿到的是选型依据：你的 RTO/RPO/TPS 预期对应哪一档架构，以及在只有两个数据中心时该怎么退而求其次。

---

「*你可以在 Kubernetes 上跑数据库，因为它和在 VM 上跑数据库本质上是一回事*」，[Kelsey Hightower 就在几个月前这样发推](https://twitter.com/kelseyhightower/status/1624081136073994240?s=20&t=9ApWhweLYU7XxK_Cc_YWCw)。这和他作为前 Google 工程师、倡导者在 [2018 年的推文](https://twitter.com/kelseyhightower/status/963419099144495104)里说的恰好相反：「*Kubernetes 支持有状态负载；我不支持。*」

事实是，我现在同意他，就像当年我也同意他一样。那时候，Kubernetes 在存储能力上的整体供给还很稚嫩（本地持久卷要到第二年才 GA），operator 模式——如今已被证明对有状态应用至关重要——还没被广泛接受，而 [Data on Kubernetes Community](https://dok.community/) 还要等两年多才成立（2020 年下半年）。

如今情况完全不同了。我也相信，过去几年为把有状态负载带进 Kubernetes 而努力过的人都会同意：Kelsey 最近这句有力的话会有助于扭转公众认知、推动我们共同的使命——前提是我们继续把事情做好。

我个人的看法更进一步：只要满足某些前提，在 Kubernetes 上跑 PostgreSQL 比在 VM 上更好——PostgreSQL 最近刚被评为[世界上最受欢迎的数据库管理系统](https://www.enterprisedb.com/blog/postgres-most-admired-database-in-stack-overflow-2023)。

## Kubernetes、PostgreSQL 与 CloudNativePG

具体来说，我从 2019 年起的使命就是帮助改善 Postgres 在 Kubernetes 和云原生组织里的体验。我和我出色的团队决定去探一探 Kubernetes 本地存储的上限，看看它相比我们十多年来在世界上一些最大规模 PostgreSQL 部署上使用的裸金属与 VM 方案表现如何。作为试点项目的一部分，2019 年底我们在一个裸金属 Kubernetes 集群上跑了基准测试，按 fail-fast 的方式判断这件事值不值得做。结果超出预期，[后来发表在一篇博客文章里](https://www.2ndquadrant.com/en/blog/local-persistent-volumes-and-postgresql-usage-in-kubernetes/)。那时我们开始意识到：在 Kubernetes 上跑 Postgres 所面临的存储挑战，和裸金属或 VM 场景是同一类，但它需要三样根本性的东西：

- 团队或组织内部的 Kubernetes 知识
- 团队或组织内部的 PostgreSQL 知识
- 一个可靠的 operator，用来管理高可用 PostgreSQL 数据库集群的完整生命周期

由于我是一个快速增长的开源 operator（[CloudNativePG](https://github.com/cloudnative-pg/cloudnative-pg)）的维护者，日常主要和有 PostgreSQL 背景的客户与用户打交道，本文假设后两条前提已经满足，重点谈 Kubernetes 这一侧。

首先，有一点必须澄清：Kubernetes 帮你解决的是更宏大、更复杂的**虚拟数据中心**问题——而不只是一个按比例缩放的 VM 供给服务。

显然，如果你选择自建自管的本地 Kubernetes 环境，你就是在有意识地投资于人和技能，让组织能以标准化的方式把大部分业务连续性要求和问题压到基础设施层去解决。采用跨 3 个以上可用区的公有云托管 Kubernetes 服务，确实能减少这方面的投入，但你仍然需要在多学科、面向业务流的团队里（或组织内多个团队共享的平台团队里，正如 [Skelton 与 Pais 在《Team Topologies》中定义的](https://teamtopologies.com/book)）拥有理解 Kubernetes 的 T 型人才。好消息是 Kubernetes 是可以学会的。另一个好消息是，Kubernetes 提供了一套标准化的基础设施，你可以随后轻松迁移到公有云或私有云（这也是我最近在客户那里最常见的两种模式），再逐步探索混合云或多云分布式策略——它是对抗云厂商锁定的一剂无价解药，也是谈判筹码。

因此，我的建议是远离那种把数据库从传统环境「原样搬迁」（lift-and-shift）到 Kubernetes 的诱惑——除非这是一个长期旅程中有意识的中间决策。旅程初期的 Kubernetes 技能至关重要：这个阶段做出的决定，后面很难甚至不可能更改。然而，当目标（一个具备云原生意识的组织）同时也是变革的手段时，这个问题就会系统性地浮现——我们无法解决一个自己（尚）看不见的问题。

如果你正在读这篇文章，并且打算在云原生环境里使用 Postgres 却没有任何 Kubernetes 背景，我的建议是从第 0 天起就[寻求认证服务提供方的专业协助](https://kubernetes.io/partners/#kcsp)——大家都上 Kubernetes，并不意味着这对你的组织就一定是好主意！

即使你请了专业协助，也请把本文给那些帮你做架构决策的 Kubernetes 专家看，因为他们可能并不完全熟悉在 Kubernetes 内部运行 PostgreSQL 这类有状态负载。

另外，CNCF 内部的存储技术咨询组（TAG Storage）出品的《[Cloud Native Disaster Recovery Whitepaper](https://github.com/cncf/tag-storage#cloud-native-disaster-recovery-whitepaper)》里有很有价值的信息，它提供了基础术语与概念，能帮你更好地理解本文。

## Kubernetes 架构

Kubernetes 被设计为可以跨不同可用区运行，并能自动提供对单个（甚至多个同时发生）数据中心故障的韧性。前提是这些数据中心之间由高带宽、低延迟、冗余的网络互联。满足这个前提时，Kubernetes 的控制面被共享在位于不同数据中心的节点上，Kubernetes 的工作负载（比如 Web 应用或 Postgres 数据库）同样如此。所有主流云厂商都提供在同一区域内跨至少 3 个可用区的 Kubernetes 服务。

有些厂商把这类集群称为「拉伸」（stretched）Kubernetes 集群。作为一条参考准则，[Red Hat 建议](https://access.redhat.com/documentation/en-us/red_hat_openshift_data_foundation/4.13/html/configuring_openshift_data_foundation_disaster_recovery_for_openshift_workloads/introduction-to-stretch-cluster-disaster-recovery_stretch-cluster)只有当不同位置节点之间的延迟不超过 5 毫秒 RTT、最大不超过 10 毫秒 RTT 时，才使用拉伸的 OpenShift 集群。

然而，在与做本地部署的客户交流时，我仍然看到可用区/数据中心与 Kubernetes 集群之间是 1:1 的映射，即使这些数据中心位于同一城市或同一都市圈（通常其中一个就在马路对面的另一栋楼里）。于是：

- 有一个数据中心，就有一个 Kubernetes 集群（显然）
- 有两个数据中心，就有两个独立的 Kubernetes 集群（可以理解，但值得商榷）
- 有三个数据中心，就有三个独立的 Kubernetes 集群（非常值得商榷）

原因大概有两个：

- 「原样搬迁」操作：我们本來就有两个跑传统 VM/裸金属环境的数据中心，迁移到 Kubernetes 时沿用了同一套范式
- 无状态思维定式：认为 Kubernetes 只适用于无状态应用的观点仍占主流；数据库应该跑在外面（VM 或托管服务），如果非要跑有状态负载，就用存储能力做跨集群复制

第一种情况我能理解；但我认为我们需要开始推动全世界计划做本地 Kubernetes 部署的组织，在其区域内规划 3 个或更多数据中心，去模仿云厂商已经做了十多年的事。从 2 个数据中心转向 3 个以上不会一夜发生，但现在就该开始规划。

至于第二种情况，要考虑到我们讨论的应用是 PostgreSQL。十五年来，PostgreSQL 一个主版本接一个主版本地持续增强对物理复制与逻辑复制的原生支持和性能。物理复制是以下两者的基础：

- [通过持续备份与时间点恢复（PITR）实现灾难恢复](https://www.postgresql.org/docs/current/continuous-archiving.html)：需要周期性基础备份，以及源源不断的 WAL 文件（Postgres 的事务日志），并把它们安全地归档到对象存储等异地位置
- [通过「单主库 + 多只读副本」架构实现高可用](https://www.postgresql.org/docs/current/high-availability.html)：基于最先进可靠的复制协议之一，支持同步复制（可在单事务级别控制）、级联复制和读一致性

这些能力 Postgres 开箱即有，CloudNativePG operator 也原生支持。

因此，在 Kubernetes 上运行 Postgres，我的建议是：

- 依靠 PostgreSQL 复制在集群内和跨集群同步状态——用 Kubernetes 的说法：选择应用层复制（Postgres），而不是存储层复制
- 充分利用 Kubernetes 的可用区，而不是把数据中心「孤岛化」成独立的 Kubernetes 集群，从而在单一区域内开箱获得零数据丢失、极低 RTO 的高可用

下面每一节会针对你可能遇到的最常见用例给出更具体的信息与细节。

## 两个独立的单数据中心 Kubernetes 集群

如果你没法突破两个数据中心，最终形成了两个独立的 Kubernetes 集群，也不必绝望。

你实际上是在接受：把其中一个数据中心当作主中心，另一个当作灾备，构成某种主动/被动（active/passive）场景。你也在接受：需要在这两个数据中心之间协调活动（也就是自己去补上多可用区拉伸集群里 Kubernetes 本该做的那些基础工作），并且在主数据中心意外故障时可能需要手工操作——这甚至可能以固定节奏发生，因为你的业务连续性/灾备计划可能要求每 3 到 6 个月做一次演练。

好消息是，即便不是最优，只要你在每个数据中心里尽可能消除单点故障（SPoF），Postgres 在 RPO/RTO 上依然能取得很好的结果。例如，如果可能，让同一数据中心的 Postgres 实例除了网络之外不共享任何东西——把它们调度到不同的 worker 节点和不同的存储上。这些建议在任何情况下都算好实践，但在这里是决定性的——因为你无法使用拉伸 Kubernetes 集群里那种无缝的多数据中心自动故障转移。

CloudNativePG 提供了一个叫「Replica clusters」的特性，让你可以在另一个数据中心重建一套对称的 Postgres 架构。副本集群处于持续复制状态，随时可以手动提升（promote）——即使没有活跃的流复制连接，也能仅靠从对象存储拉取 WAL 文件完成。我会在下面「超越单一 Kubernetes 集群」一节里更深入地讲副本集群。

### 共享工作负载，共享存储

从鸟瞰视角看，先暂时放下可用区不谈，在 Kubernetes 上运行 PostgreSQL 的入门形态是「共享一切」（share everything）。你把 Postgres 当作普通应用，让 Kubernetes 调度器按请求的资源把数据库放到有空闲的地方，并共享同一套网络存储（虽然你可能会有疑问，但那确实是一个 SPoF）。

只要你不对性能、业务连续性（RTO 与 RPO）和每秒事务数（TPS）有可预期性要求，这个方案是能用的。

下一档是把 PostgreSQL 工作负载的 worker 节点与其它工作负载的节点分开，用 Kubernetes 原生调度能力实现，例如 affinity、anti-affinity、node selector 和 taint。你依然使用同一套存储，但在 CPU 与内存使用上能获得更多可预期性。

当组织内 Postgres 的采用度提升后，你可以开始考虑为数据库工作负载**专用**网络存储。虽然这种分离主要是逻辑上的，但这里想表达的是：只要你对 RTO/RPO/TPS 以及总成本有清晰预期，你能调整的余地有多大。

不过，基于多年 Postgres 经验，我的建议是：生产环境尽量避开上面这些「共享一切」的方案。

### 共享工作负载，本地存储

当你开始考虑采用本地存储时，事情对数据库爱好者来说才真正有趣起来。这适用于从公有云到带专用硬件的裸金属节点（包括 [NVMe](https://en.wikipedia.org/wiki/NVM_Express) 盘）的任何环境。下面的示例展示了 Postgres 工作负载与非 Postgres 工作负载的清晰分离：它依赖挂载在专用 Postgres worker 节点上的本地持久卷。这样你就能把「非 Postgres 工作负载（无状态与有状态）用的共享存储」和「PostgreSQL 用的本地存储」区分开——后者不需要、也不应该在存储层复制。

确实，设想一个 Postgres 集群：一个主库、两个副本，至少一个是同步复制（RPO=0），各自位于使用本地存储的不同 worker 节点上。Postgres 复制保证整个集群的状态至少在另一个节点上立即可用，从而降低数据丢失风险。你的单点故障立刻退到「数据中心」这一层——如果这些 worker 节点位于低延迟网络内的不同可用区，甚至退到「区域」这一层。你什么都不用做，只是配置。

而如果在存储层再加一层复制，你的业务连续性结果不会有寸进，反而会因「写放大」效应拖累性能。感兴趣的话，可以看我与 Ondat（现 Akamai）的 Chris Milsted 在 2022 年底特律 KubeCon NA 上的演讲[《Data On Kubernetes, Deploying And Running PostgreSQL And Patterns For Databases In a Kubernetes Cluster》](https://www.youtube.com/watch?v=99uSJXkKpeI&ab_channel=CNCF%5BCloudNativeComputingFoundation%5D)，里面给出了证据：在一个 Kubernetes 内的 Postgres 同步集群上跑到超过 1.8 万次类 OLTP 事务每秒，且在主库突然故障后没有数据丢失（备库几乎瞬时自动提升）。

从备份与恢复的角度看，你既可以依赖 Postgres 原生的对象存储能力（时间点恢复的 RPO 通常为 0，区域性灾难下最多 5 分钟），也可以用 Velero、Kasten 这类 Kubernetes 原生备份方案。

这个场景用 taint 与 toleration 就能轻松实现：你可以清晰地把 Postgres 工作负载限制在特定专用节点上，无论虚拟还是物理。例如一个不错的折中是：每个可用区先起一个专用节点，至少 3 个节点——尤其当你的 Kubernetes 集群架构已经设计定型时。

### 专有工作负载，本地存储

假设你有一个非常庞大且关键的数据库想特别关照，可以为它单独留出一个 worker 节点。

作为 Postgres 狂热爱好者，这远是我最喜欢的场景——如果你还记得文章开头，这正是我们最初试点项目想验证的用例。它是两个世界融合的完美范例：数据库要求完全掌控，Kubernetes 要求完全自动化。在分布式数据库管理系统里，这种架构也被称为 shared nothing 架构。

3 个不同可用区里每个 Postgres 实例独占一个 worker 节点、至少带一个同步副本、全部在单一 Kubernetes 集群内——这毫无疑问是我 15 年以上职业生涯中见过的、从第 0 天到第 2 天体验最好的 Postgres 运行方式。

{{< figure src="/images/posts/cncf/546-recommended-architectures-for-postgresql-in-kubernetes/01-tiers.svg"
    caption="三档架构的本质差别不是功能多少，而是故障域从「整套共享存储」一路收缩到「单个节点」；越往下，可预期性越高，需要的人与运维投入也越多。" >}}

### 超越单一 Kubernetes 集群

你在单一 Kubernetes 集群里采用的同一套架构，可以复制到一个或多个区域。下面这张图展示的是左侧一个带主库和两个备库（其中一个同步）的 PostgreSQL 集群：持续备份已就位，主库至少每 5 分钟把 WAL 文件归档到与集群同区域的对象存储，物理基础备份按周期存放（每天或每周一次，取决于你的需要）。对象存储既可以在公有云，也可以在集群内部——再借助所选对象存储的长期保留能力，转发到公有云服务或远端位置。

右边的 Postgres 集群在 CloudNativePG 术语里叫副本集群（replica cluster）。可以看到它是一套对称架构，有一个被指定的主库（designated primary），本地副本通过原生流复制与之保持同步——designated primary 是一个在主区域故障时随时可以接任主库的备库。同时，一个区域对象存储被配置为接收持续备份数据（即基础备份与 WAL 文件）。

仅仅依靠 Postgres 复制，你就轻松在两个区域都有备份对象了。

> 💡 **译注**：为什么「从对象存储拉 WAL」就能顶替流复制？因为 PostgreSQL 的恢复本质上是「重放 WAL 到某个 LSN 或时间点」——流复制只是把 WAL 通过网络实时推过去，归档恢复则是按需从对象存储拉。两者重放的是同一份日志，差别只在延迟与是否常驻连接：流复制毫秒级，拉归档受归档周期（这里是 5 分钟）限制。这也解释了为什么 RPO 的数字恰好等于 WAL 归档间隔。

{{< figure src="/images/posts/cncf/546-recommended-architectures-for-postgresql-in-kubernetes/02-replica-cluster.svg"
    caption="副本集群：左侧主集群把 WAL 与基础备份归档到区域对象存储，右侧副本集群只需拉取这些 WAL 就能追平，无需常驻的流复制连接。" >}}

更进一步，副本集群可以仅靠从源集群的对象存储（左侧那个，前提是右侧集群有读权限）拉取 WAL 文件来保持同步，不需要任何活跃的流复制——用的是 PostgreSQL 自 2006 年 8.2 版本引入 warm standby 以来就有的能力。在 CloudNativePG 里，这个特性开箱即可为跨区域灾备提供大约最多 5 分钟的 RPO。取决于网络和数据库工作负载，你还可以在主集群与副本集群之间启用流复制，用 mTLS 和两端之间的安全通道，把跨区域 RPO 压到接近 0。

如果需要，你还能以级联复制的方式再加更多副本集群。下面的草图展示了一个复制到 3 个区域（例如美洲、欧洲、亚太）的 Postgres 集群示例。

正如开头提到的，如果你的 Kubernetes 集群只有单个可用区，那么副本集群是唯一能以低 RTO 帮你从数据中心故障中脱身的选项。

## 结语

本文列出的几个场景并不是可能架构的穷尽清单。我的建议是：把「共享一切」到「shared nothing」这两个极端都摆出来，再根据你的目标和预算做选择。

本文只是简要触及了存储部分：存储需要单独讨论，这里的关键结论是——涉及 Postgres 时，你应该用数据库的复制系统来在 Kubernetes 这样的分布式系统内、以及跨集群同步状态。未来我一定会专门写一篇文章讨论这个话题，尤其考虑到 CloudNativePG 正在为 Postgres 表空间和 Kubernetes `VolumeSnapshot` API 增加声明式支持，以便在超大规模数据库（VLDB）上引入增量与差异备份。我还会在 11 月 7 日芝加哥的 KubeCon NA 2023 上，与 Michelle Au（Google 的 Kubernetes 存储专家）一起讲[《Disaster Recovery with Very Large Postgres Databases》](https://sched.co/1R2ml)。

从第 0 天起就把 Postgres 在 Kubernetes 上的体验规划好，会给你一个前所未有的机会：通过自动化的持续交付与部署流水线（包含微服务数据库，即 GitOps），在应用开发者和应用最终用户之间修一条高速通路。

回到 Kelsey 的说法：我不仅认为我们可以在 Kubernetes 上跑数据库，因为「它和在 VM 上跑数据库本质上是一回事」，我还相信借助 CloudNativePG operator，我们所有人都能把 Postgres 跑得比在 VM 上更好。依靠 PostgreSQL 与 Kubernetes 这样扎实的开源技术，并利用那门极其强大（却常被遗忘）的标准 SQL 语言，Postgres 可以成为各个行业云原生应用的基础方案。

CloudNativePG 最初由 EDB 创建，[2022 年 5 月开源](https://www.enterprisedb.com/blog/introducing-cloudnativepg-new-open-source-kubernetes-operator-postgres)，现在由一个厂商中立的社区公开治理。如果你有兴趣改善 Postgres 在 Kubernetes 上的体验，欢迎到 [cloudnative-pg.io](https://cloudnative-pg.io/) 或直接在 [GitHub](https://github.com/cloudnative-pg/cloudnative-pg) 参与这个社区。

Gabriele Bartolini 是 [EDB](https://www.enterprisedb.com/)（PostgreSQL 开源项目最大的贡献者之一）的副总裁，资深 Postgres 爱好者，也是 CloudNativePG 的维护者之一。可以在 [LinkedIn](https://www.linkedin.com/in/gbartolini/) 或 [X (Twitter)](https://twitter.com/_GBartolini_) 上关注他。

---

## 总结

- **先决条件是人和 operator，不是存储**：Kubernetes 知识、PostgreSQL 知识、一个可靠的 operator，三者缺一，讨论架构都为时过早。
- **状态同步交给数据库，不要交给存储**：Postgres 复制已经能覆盖同步/异步、级联、时间点恢复；在存储层再叠一层复制只会带来写放大，对 RPO/RTO 毫无改善。
- **可用区优先于集群数量**：一个跨 3 个可用区的集群，胜过一个数据中心一个集群的三个孤岛——后者把本该由 Kubernetes 承担的故障转移变成了人工流程。
- **按故障域选档**：共享一切适合非关键场景；专用节点 + 本地存储（shared nothing）能同时满足数据库要掌控、平台要自动化的诉求，也是作者的首选。
- **跨区域靠对象存储兜底**：副本集群仅靠 WAL 归档就能维持约 5 分钟 RPO，需要更低 RPO 时再加流复制与 mTLS。
- **容易踩的坑**：把 lift-and-shift 当成终点、在没有 Kubernetes 能力时硬上、以及忽视「第 0 天的决定后面几乎改不动」。

一句话：Kubernetes 不是把数据库变简单了，而是把「让数据库变可靠」这件事从手工操作变成了可声明、可自动化的架构选择。
