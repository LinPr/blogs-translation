# 不可避免的 Kubernetes：十年过去，仍有大量工作要做

> 原文标题：The inevitable Kubernetes – 10 years, still a lot to do
> 原文链接：https://www.cncf.io/blog/2024/07/26/the-inevitable-kubernetes-10-years-still-a-lot-to-do/
> 发布日期：2024-07-26
> 原文作者：Sergey Pronin（Percona）

---

## 核心要点

- Kubernetes 于 2014 年 6 月发布；CNCF 2023 年度调查显示，84% 的组织正在使用或评估它，66% 的组织已在生产环境运行。
- Kubernetes 早已不只是容器编排器，而是「用来构建平台的平台」：统一 API 让同一套工作负载可以跑在多个云和混合环境里，规避厂商锁定。
- 数据库上 K8s 的起步很颠簸——StatefulSet 与 Persistent Volume 让人能跑有状态负载，但「启动一个数据库」和「让它长期健康运行」是两件不同的事。
- 据 Data on Kubernetes 社区，83% 的受访企业把超过 10% 的收入归因于在 Kubernetes 上运行数据，三分之一的企业生产力翻倍；这些企业已经在跑分析（67%）与 AI/ML（50%）等更复杂的负载。
- Operator 解决的是 day-2 运维，但没有消掉全部复杂度：排障仍要连 kubectl，多云多集群仍缺统一方案（KubeFed 已退役，Elotl Nova、Karmada 仍在推进）。
- 79% 的企业栈里有两种以上数据库技术，意味着要为每种数据库各维护一个 Operator，各自的配置模式与学习曲线叠加，运维负担进一步上升。

## 导读

这是一位数据库厂商工程师在 Kubernetes 十岁节点写的复盘：它承认 K8s 已经「不可避免」，但把注意力放在还没解决的那部分——在 Kubernetes 上跑有状态负载到底难在哪。文章按「数据库复杂性 → Operator 的遗留问题（复杂度 / 多云 / 多数据库）→ 更高一层抽象」三段推进，每一段都对应一类真实的手工操作。结论是 Operator 只是把 day-2 运维编码化，并没有把复杂度消掉，下一层抽象（平台化、统一 API）才是接下来的方向。文末不可避免地带上了 Percona Everest 的产品介绍，读的时候可以把这两部分分开看。

---

Kubernetes 于 2014 年 6 月发布——从那时起，它在推广云原生应用设计、承载更多微服务部署方面发挥了巨大作用。容器部署规模增长迅猛，而 Kubernetes 是企业管好这些部署的必需品：根据[上一份 CNCF 报告](https://www.cncf.io/reports/cncf-annual-survey-2023/)的结论，84% 的组织正在使用或评估 Kubernetes，而在潜在用户与实际用户中，66% 已经在生产环境使用 Kubernetes。

今天的 Kubernetes 远不止是一个容器编排器。它是一个用来构建平台的平台。统一的 API 让 Kubernetes 成为跨多云、混合环境（本地与公有云并存）运行工作负载的好工具，帮助企业避免被单一厂商锁定。这反过来又让架构决策更灵活，并显著降低基础设施成本（尤其是云账单）。

这种逐年攀升的采用率，让人产生一种印象：在相当短的时间内，Kubernetes 会在每个组织里都变得不可避免。

问题在于——Kubernetes 的下一步是什么？所有问题都解决了吗？

## **数据库的复杂性**

在数据库领域，各个社区组织开始与 Kubernetes 接触，评估它如何与自己的项目配合，反过来也评估如何改造项目使其能跑在 Kubernetes 上。这些社区最想回答的关键问题，一是「在 Kubernetes 上跑数据库到底有哪些现存挑战」，二是「首次部署与性能优化阶段有哪些可复用的最佳实践」。

起步是磕磕绊绊的。凭借 StatefulSets 与 Persistent Volumes 的最初几个版本，工程师已经能在 Kubernetes 里跑有状态负载。但「启动一个数据库」和「让它活着、并且健康」是两个不同的挑战。在 k8s 里运行数据库的复杂度并没有被很好地理解（原文此处附了一张图，展示跑一套 Percona XtraDB Cluster 所需的若干 k8s 原语）。这导致了一个错误认知：Kubernetes 只适合无状态负载。

所幸工程师的好奇心没有止步。Container Storage Interface 逐渐成熟，让管理员对存储有了好得多的控制力。而随着 Kubernetes Operator 的推出，开发者得以大幅简化复杂应用（比如数据库）的部署与管理。

让 PostgreSQL、MySQL、MongoDB 这类数据库更容易以容器化的云原生数据部署方式运行之后，更多开发者得以在更广义上采用云原生应用方法。这次迁移为企业带来了更多价值与机会：根据 [Data on Kubernetes 社区](https://dok.community/newsroom/report-shows-increased-revenue-and-productivity-for-organizations-running-data-on-kubernetes-dok/)的数据，83% 的受访企业把超过 10% 的收入归因于在 Kubernetes 上运行数据，三分之一的企业生产力翻了一番。这些企业现在在 Kubernetes 上跑更复杂的负载，包括分析（67%）与 AI/ML（50%）。

继续阅读

- 回顾 [Kubernetes 的过去与未来](https://www.cncf.io/blog/2024/03/22/kubecon-cloudnativecon-europe-2024-day-four-how-cloud-native-is-powering-the-ai-movement-and-other-news/)
- 用 K8s Operator 构建[托管数据库服务](https://www.cncf.io/online-programs/cncf-on-demand-webinar-building-a-managed-database-service-with-kubernetes-operators/)
- 简化 [Kubernetes 中的监控](https://www.cncf.io/blog/2024/06/10/answering-your-top-9-questions-about-monitoring-in-kubernetes/)
- 立即注册 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

## **Operator 的问题**

Operator 无疑简化了数据库部署，但更重要的是它给 day-2 运维带来的改变——不必再手工执行例行任务，也把人为失误的可能性压到最低。

但并不是所有问题都解决了。

### **复杂度**

Operator 抽象掉了 Kubernetes 原语，也免去了配置数据库的需要。但这并没有完全消除复杂度：工程师仍然需要连上 Kubernetes、用 kubectl 交互来排查问题或执行各种运维任务。

### **多云**

如前所述，Kubernetes 抽象了基础设施并提供了统一 API。这样它就成了构建多云与混合云平台的理想工具。但与此同时，多云这件事并没有讲完。曾经有人尝试通过 Federation 来解决多集群部署（著名的[已退役 KubeFed](https://github.com/kubernetes-retired/kubefed)），以及像 Elotl Nova、Karmada 这样仍在推进的项目。

缺少统一方案，工程师只能自己造多集群能力的交付方式。例如所有 Percona Operator 都允许用户为数据库配置跨集群复制，但故障检测与故障转移仍然是手工的。

> 💡 **译注**：为什么「多云」在多集群这件事上总是卡住？因为跨集群的难点不是把 YAML 复制到 N 个集群，而是需要一个全局视角来做决策：哪个集群还活着、主库该切到谁、切过去之后旧主如何被隔离（防脑裂）。这属于分布式一致性问题，Kubernetes 单集群的控制面根本不承担这个职责，所以 Federation 类方案要么只做配置分发（价值有限），要么就得自带一套共识与仲裁机制（复杂度爆炸）。KubeFed 的退役正是这个矛盾的结果：它做了前者，而用户真正需要的是后者。

### **多数据库**

根据 [Redgate](https://www.datanami.com/2024/01/23/multi-database-shops-now-the-norm-redgate-says) 的数据，79% 的企业在技术栈里使用两种或更多数据库技术。映射到 Kubernetes 上，这意味着每种数据库技术都要跑一个 Operator。每个 Operator 都有自己的配置模式和学习曲线。这又一次抬高了复杂度与运维负担。

## **未来：越过 Operator 看更远**

向前看，我们预期会出现另一层抽象，帮助用户对抗上面列出的这些复杂度问题。我们猜测会有更多开源方案以 Web 应用或新 API 的形式出现。这正是开源软件的力量所在——先造出 Kubernetes 这样的东西，再把它变得更好。

{{< figure src="/images/posts/cncf/880-the-inevitable-kubernetes-10-years-still-a-lot-to-do/01-abstraction-layers.svg"
    caption="文章的三段结构对应三层抽象：原生原语负责「跑起来」，Operator 负责把 day-2 运维编码化，平台层再试着把多云、多库的差异收进同一套 API。" >}}

Percona 就是一个试图正面解决复杂度、多云、多数据库这三类问题的公司。我们最近发布了 [Percona Everest](https://docs.percona.com/everest/index.html)，一个开源云原生数据库平台，为用户提供「点一下就运行」的数据库管理与使用体验。Percona Everest 之所以独特、值得一试，是因为我们在同一个平台里解决了上面提到的这些问题。

Percona Everest 通过提供友好的图形界面与健壮的 API，简化了 Kubernetes 与 Operator 本身固有的复杂度。这直接回应了排障与 Kubernetes 管理方面的挑战。我们通过精简跨多个 Kubernetes 集群的多个 Operator 的编排，消除了多云数据库部署的复杂度。这把多区域与跨站点复制从一道 YAML 拼图，变成了点几下就能配置完成的体验。（该功能尚未发布。）

下面是一些初步数据——原文此处附了几张图表。

> 💡 **译注**：为什么「再包一层 GUI/API」能算解决问题，而不是单纯的包装？关键在于调用者变了。Operator 的调用者是 SRE，他必须懂 CRD 字段、懂 kubectl、懂这个 Operator 的特有语义；而平台层的调用者是使用数据库的开发者或 DBA，他只需要「我要一个 3 节点、带跨区复制的 MySQL」。把决策点从「如何描述运维动作」上移到「要什么结果」，才是真正削减复杂度的部分——如果只是把 YAML 表单化、底层仍要人工逐个集群拼装，那确实只是包装。

总的来说，随着越来越多企业采用 Kubernetes，我们会继续找到办法改进工作方式，节省开发者的时间与企业的金钱。Percona Everest 就是其中一个例子，我们期待在走向 GA 的过程中持续精简并强化它的能力。为 Kubernetes 的十年干杯，也为云原生下一个十年的持续创新干杯！

开源之所以繁荣，是因为有热情的社区聚在一起。你的声音至关重要！用我们的[快速开始指南](https://docs.percona.com/everest/quickstart-guide/quick-install.html)亲手体验 Percona Everest 的力量。在[论坛](https://forums.percona.com/c/percona-everest/81)里留下你的反馈，与其他工程师交流，并通过向我们的 [GitHub 仓库](https://github.com/percona/everest)贡献代码，帮助塑造云原生数据库管理的未来。让我们一起把 Percona Everest 建起来。

---

## 总结

- **Kubernetes 的「不可避免」已有数据支撑**：84% 的组织在使用或评估、66% 已上生产（CNCF 2023 年度调查），而它的价值主要不在编排容器，而在于统一 API 带来的跨云可移植性。
- **有状态负载是分水岭**：StatefulSet + PV 解决了「能跑」，CSI 与 Operator 解决了「好管」，但社区早期对复杂度的低估，造成了「K8s 只能跑无状态」这一长期误解。
- **Operator 的边界很清楚**：它把例行 day-2 操作写成控制器，消灭了重复劳动与人为失误，但排障入口仍是 kubectl，跨集群的故障检测与切换仍需人工——这属于分布式一致性问题，不是 Operator 的职责范围。
- **多数据库放大了运维负担**：79% 的企业用两种以上数据库技术，每个 Operator 一套配置模式与学习曲线，成本随技术栈数量线性叠加。
- **下一层抽象的方向**：把调用者从「会写 CRD 的 SRE」换成「只要结果的开发者」，用 GUI + 统一 API 收敛多云与多库差异；但要警惕只做表单化、底层仍靠人工拼装的「伪平台」。
- **一句话概括**：Kubernetes 用十年解决了「能不能跑」，接下来十年要解决的是「谁能不学它就能用」。
