# AppFormix：帮企业把 Kubernetes 真正运维起来

> 原文标题：AppFormix: Helping Enterprises Operationalize Kubernetes
> 原文链接：https://kubernetes.io/blog/2016/03/appformix-helping-enterprises/
> 发布日期：2016-03-29
> 原文作者：Sumeet Singh（AppFormix）

---

## 核心要点

- 客户端/服务器时代那套监控与分析工具，面对现代云基础设施「敏捷、动态、持续变化」的负载已经不够用了。
- AppFormix 的定位是给 Kubernetes 用户一块「单一面板」，在私有与混合环境里统一监控和管理容器集群。
- 采集靠每台主机上的 AppFormix Agent，能给出亚秒级响应，并保留指标与「应用 / VM / 容器 / 主机」等元素的归属关系。
- Kubernetes Adapter 用 Kubernetes 的 REST API 与 watch endpoint 发现节点、pod、容器、service、replication controller，无需侵入式改造。
- 控制闭环是「策略触发动作」：例如某工作节点资源超阈值时，Health Analytics 可以调用 Kubernetes REST API 把该节点从调度池里摘掉。

## 导读

这是一篇厂商（AppFormix）投稿，回答的是「容器集群上了生产之后，运维人员缺什么」。它的核心论点很直接：容器让基础设施变得动态，而动态基础设施需要实时的、带元素归属关系的多层指标，否则 SLA 无从保障、容量规划无从谈起。文章介绍了 AppFormix 的四个子系统（Agent、Data Platform、Analytics、Policy Controller）以及 Kubernetes Adapter 如何用 REST API 和 watch 枚举集群对象。读它时要带着厂商视角的滤镜：文中没有给出任何性能数字或客户案例，但「指标必须带归属关系」「控制要能回写编排系统」这两个设计判断对今天做可观测性依然成立。

---

如果你以运营云为生，你一定很清楚：从客户端/服务器时代沿用下来的那套监控、分析与优化工具，放到今天这个敏捷、动态、快速变化的现代云基础设施世界里，已经不好使了。

而如果你是企业云的运维者，你也知道引入容器和容器集群管理，本质上是为了给应用开发者一套更敏捷、更响应、更高效的云基础设施。应用正在被重写、新应用正在被开发——不是为了那种负载相对静态的遗留环境，而是为了动态、可伸缩的云环境。云原生应用的动态特性，叠加向持续交付的转变，意味着应用对基础设施提出的需求在持续变化。

这种转变要求基础设施具备透明度，要求实时监控与分析。缺了这几块，应用和它们下面的管道都无法交付终端用户已经习以为常的低延迟体验。

**AppFormix 架构解析**

从运维角度看，必须理解应用是如何消耗基础设施资源的，才能最大化 ROI 并保障 SLA。AppFormix 软件让运维人员和开发者能够监控、可视化并控制物理资源是如何被云负载使用的。

软件的核心是 AppFormix Data Platform，它提供一个分布式分析引擎，对深入的高分辨率指标做可配置的实时评估。在每台主机上，资源占用很低的 AppFormix Agent 采集并评估从硬件、虚拟化层一直到应用层的多层指标。智能 agent 提供亚秒级响应时间，使问题能在影响到应用和用户之前被检测并解决。原始数据与构成云原生环境的那些元素建立关联：应用、虚拟机、容器、主机。随后 AppFormix Agent 把指标和事件发布给 Data Manager，由它存储数据并转发给 Analytics 模块。事件基于用户或基础设施运维者设定的预定义条件或动态条件，用来确保 SLA 与政策得到满足。

|  |
| 图 1：Kubernetes 集群的汇总视图。运维人员和用户可以定义自己的 SLA 政策，AppFormix 提供 Kubernetes 集群中所有元素健康状况的实时视图。 |

|  |
| 图 2：Kubernetes 节点遥测数据的实时可视化，可一览主机上的资源利用率，以及 pod 和容器消耗的资源。用户定义的 Label 让抓取 namespace 及其他元数据变得容易。 |

其余子系统是 Policy Controller 和 Analytics。Policy Controller 管理资源监控、分析与控制相关的政策，同时提供基于角色的访问控制。Analytics 模块分析 Data Platform 产出的指标与事件，支持跨多个元素做关联，从而向运维人员和开发者提供更高层的信息。Analytics 模块还可以根据基础设施中的状况，在 Policy Controller 中配置政策。

AppFormix 围绕主机与实例（容器或虚拟机）以及这类元素的逻辑分组来组织云基础设施中的元素。AppFormix 通过 Adapter 模块与云平台集成，这些模块发现环境中的物理与虚拟元素，并把它们配置进 Policy Controller。

下图示意 AppFormix 的子系统与数据流向：

{{< figure src="/images/posts/kubernetes/057-appformix-helping-enterprises/01-architecture.svg" caption="Agent 在每台主机上采集多层指标并关联到应用/VM/容器/主机，Data Manager 负责存储转发，Analytics 做跨元素关联，Policy Controller 既管政策也把动作回写到被管理的系统。" >}}

**把 AppFormix 与 Kubernetes 集成**

企业往往同时运行许多套环境，有的在本地、有的在外部，还同时使用不同的计算技术（VM、容器、裸金属）。我们在 AppFormix 开发的分析平台，给 Kubernetes 用户一块单一面板，用来在私有与混合环境中监控和管理容器集群。

AppFormix Kubernetes Adapter 利用 Kubernetes 的 REST API 来发现节点、pod、容器、service 和 replication controller。借助每个元素的关系信息，Kubernetes Adapter 能在我们的系统里表示出所有这些元素。pod 是一组容器；service 和 replication controller 是两种不同类型的 pod 分组。此外，通过 watch endpoint，Kubernetes Adapter 能持续感知环境的变化。

**在 AppFormix 助力下的企业 DevOps**

有了 AppFormix，开发者和运维人员可以协同优化应用与基础设施。用户可以享受自助式 IT 体验，获得对 CPU、内存、存储、网络消耗的可见性，并按栈的每一层拆分：物理硬件、平台、应用软件。

- **实时多层性能指标**——开发者可以实时查看多层指标，它们在「容器所运行的那台物理节点」的上下文中展示容器的资源消耗。有了这个上下文，开发者就能判断应用性能是被物理基础设施限制（资源竞争或耗尽），还是被应用设计限制。
- **主动的资源控制**——AppFormix Health Analytics 根据集群中的状况提供基于政策的动作。例如，当某个工作节点的资源消耗超过阈值时，Health Analytics 可以调用 Kubernetes REST API 把该节点从调度池中移除。这种动态控制由每个节点上的实时监控驱动。
- **容量规划**——Kubernetes 会调度工作负载，但运维人员需要理解资源是如何被使用的：哪些资源需求最大？需求随时间如何变化？运维人员可以生成报告，为容量规划提供必要数据。

如你所见，我们正在努力为 OpenStack 和 Kubernetes 两种环境下的用户提供实用且高性能的工具集，让运维人员能够为应用开发者交付自助式 IT。我们很高兴作为合作伙伴为 Kubernetes 生态与社区做贡献。

> 💡 **译注**：为什么「指标要带元素归属关系」这件事值得单独强调？因为容器让「谁在用资源」这个问题变复杂了：同一个物理 CPU 上跑着 VM、VM 里跑着容器、容器里跑着某个应用的某个副本，任何一层都可能是瓶颈来源。只报「这台机器 CPU 90%」无法定位问题，必须把指标同时挂到应用、pod、容器、主机四个坐标上，才能回答「是我的代码问题还是邻居在抢资源」。这也是后来 Kubernetes 生态里 cAdvisor、metrics-server、Prometheus 的 `kubelet` 与 `cadvisor` 指标都坚持带 label 的原因。

## 总结

- 文章的论点成立但论据单薄：它正确指出动态基础设施需要实时、带归属关系的多层指标，却没有给出任何测量数据或客户验证，属于典型的厂商架构介绍。
- 设计上值得借鉴的有两点：一是采集端在主机侧完成元素关联再上报（而不是上报裸指标让后端猜），二是控制动作通过调用编排系统的 API 完成（而不是绕过编排直接操作主机）。
- 「把节点从调度池摘掉」这个例子说明监控系统可以具备执行能力，但同时也引入了风险——策略误判会直接改变集群容量，因此这类动作必须有审计与回滚路径。
- 集成方式选择了 REST API + watch，没有修改 Kubernetes 本身；这在今天仍是第三方工具接入的首选路径，代价是受制于 API 的可见粒度。
- 原文中的两张截图在迁移过程中未保留，图注已译出，说明文字仍可参考。
