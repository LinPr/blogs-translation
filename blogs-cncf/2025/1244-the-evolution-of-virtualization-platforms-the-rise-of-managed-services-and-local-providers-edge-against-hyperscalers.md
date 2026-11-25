# 虚拟化平台的演进：托管服务的崛起，以及本地服务商对抗超大规模云厂商的筹码

> 原文标题：The Evolution of Virtualization Platforms: The Rise of Managed Services and Local Providers’ Edge Against Hyperscalers
> 原文链接：https://www.cncf.io/blog/2025/07/18/the-evolution-of-virtualization-platforms-the-rise-of-managed-services-and-local-providers-edge-against-hyperscalers/
> 发布日期：2025-07-18

---

## 核心要点

- 虚拟机的角色已经变了：它不再是「跑应用的那台服务器」，而是交付托管服务的底层算力切片；用户真正消费的是 Kubernetes、数据库、缓存、队列，而不是 VM。
- 基础设施责任整体向服务商转移：客户从 IaaS（自己管 OS、中间件、运行时）迁向 PaaS（数据库、消息队列都变成托管服务），业务方要的是开箱即用而非运维。
- 这条路走过四个阶段：物理机「宠物」时代 → hypervisor 虚拟化（VMware、Hyper-V、Xen、Proxmox）→ 云 IaaS（OpenStack、OpenNebula、CloudStack）→ 容器与 Kubernetes 编排，每一代都在削弱「某一台机器」的重要性。
- 超大规模云厂商的护城河不是虚拟机本身，而是托管服务的广度；它们早已铺开成熟的 PaaS，资源有限的本地服务商大多停在基础 IaaS，长期处于追赶位置。
- Operator + CRD 把数据库专家知识封装成高层抽象（Postgres cluster、Redis、RabbitMQ），但这些 Operator 依赖 ingress 负载均衡、持久卷、自动扩缩容——恰恰是把用户绑在公有云上的那部分能力。
- Cozystack（CNCF Sandbox 项目）尝试把这个缺口开源化：整体构建在 Kubernetes 与 CNCF 项目之上，让本地服务商在自己的硬件上一键交付托管服务，包括 GPU 驱动的 AI 负载。

## 导读

这篇文章要回答的是一个正在发生的结构性问题：当「云」的本质从卖虚拟机变成卖托管服务，只在本地卖虚拟机的服务商还有活路吗？作者把基础设施的演进拆成四代——宠物式物理机、虚拟化、云 IaaS、容器与 Kubernetes——每一代都在把更多运维责任从客户手里拿走，最终把竞争焦点推到「托管服务的广度」上。结论是：本地服务商输在 PaaS 能力而不是硬件，而 Operator 生态虽然把数据库变成了声明式抽象，却也因为依赖公有云特性而加深了锁定。文章最后给出作者自己的答案：用一个完全基于 Kubernetes 的开源平台把托管服务能力下放到本地硬件。读完你能理清这条演进线，也能判断「自建 Kubernetes」和「真托管服务」之间差的是什么。

---

大家好！我是 Andrey Kvapil，Ænix 的 CEO，也是 [Cozystack](https://github.com/cozystack/cozystack) 的开发者——Cozystack 是一个用于构建云基础设施的开源平台与框架。在本文里，我想分享自己对几个问题的看法：现代云模式如何改变了基础设施的建设方式、服务商与公有云在这个格局中扮演的角色如何演变，以及最重要的一点——虚拟化在当今的基础设施栈里，其目的已经发生了根本性变化。

### 本地服务商面临的核心挑战

现代应用依赖的技术栈越来越长：数据库、缓存、队列、S3 存储，等等。这种复杂度同时抬高了基础设施团队的技术负担与认知负担。结果是熟练工程师的薪资水涨船高，维护基础设施的成本远远超过了应用开发本身。

风险还会随规模叠加。组件越多，潜在故障点越多；一个关键设计缺陷就可能卡住增长，甚至拖垮整个系统。每一分钟停机都意味着收入损失或直接的财务影响。

在今天这个云主导的世界里，基础设施的责任越来越多地落到服务商身上。企业更偏好交钥匙方案，把注意力从底层运维转回核心业务。这推动了从 IaaS（客户自己管 OS、中间件和运行时）向 PaaS 的迁移——在 PaaS 里，服务商不仅维护基础设施，还把数据库、消息代理这类能力以托管服务的形式交付，顺滑程度和开一台 VM 一样。

这些变化彻底重塑了虚拟化的目的。虚拟机正在把地盘让给托管服务：Kubernetes、数据库、缓存、队列等等。这天然有利于 AWS、GCP、Azure 这类云平台，而不利于传统服务商（尤其是缺乏对等基础设施的本地服务商）。超大规模云厂商有庞大的研发预算和工程团队，成熟的 PaaS 产品早已就位；而资源受限的本地服务商往往还困在提供基础 IaaS 的阶段，永远在追赶。

那么，我们是怎么走到这一步的？让我们梳理一遍「即服务（as-a-Service）」生态的兴起，并探讨本地服务商可以采取哪些可执行的策略，去和这些根深蒂固的巨头竞争。

### 起点：服务器还是「宠物」的时代

那时候，所有服务器负载都只跑在本地。互联网又慢又不可靠，公共服务仅限于大学和大型机构。硬件放在自己机房里，塞进公司的服务器间，由系统管理员精心照料。虚拟机这个概念当时还不存在。

每台服务器都要手工配置，让它同时跑多个应用，因为进程隔离根本不是标准做法。把整台服务器只留给一个应用在技术上可行，但闲置的硬件浪费太大，只有大公司才负担得起。扩容就更麻烦了。

每次要部署新东西，你都得走同一套流程：

- 买一台满足需求的物理服务器。
- 安装操作系统。
- 配置网络。
- 安装并配置一个或多个应用。

而且上线之后你还得继续维护它：打补丁、排故障，把服务器当「宠物」养——照顾它、坏了修它、想尽办法让它活着。服务器只有几台时这套办法还行；一旦数量涨起来，它就变成了乏味的日常苦役。

### 虚拟化的到来

虚拟化彻底改变了基础设施管理方式，简化了无数任务。它让我们能更灵活地对待服务器：不必为每一个新部署去买新硬件，只要从 hypervisor 里划出资源、开一台 VM 就行。硬件故障也不再那么致命，因为 VM 可以迁移到其他服务器上。整机快照与备份的能力带来了前所未有的便利。

由此诞生了一批专用的虚拟化平台，比如 VMware、Hyper-V、Xen 和 Proxmox。这些平台提供了自动化部署、网络配置和 VM 模板化的工具。但尽管有这些进步，使用 VM 的基本方式并没有变——你依然要对每台 VM 的整个生命周期负全责。装系统通常还是挂虚拟光驱，然后手工配置，或者上配置管理工具。

即使通过克隆预配置镜像把流程简化了，这些虚拟服务器依然按「宠物」的方式运行。一台 VM 挂了，跑在里面的应用也跟着死。这种宠物模型仍然需要大量维护投入。

这些方案今天依然存在，功能也更强，提供了更好的「养宠物」工具，但它们在本质上仍然面向宠物。行业显然需要一次进化。

### 从虚拟化转向云

托管公司和云服务商在推动云计算转型中起了关键作用。当虚拟机可以在云上买到时，很多企业发现这比自建硬件、自养支持团队划算得多。

客户用钱投票，服务商迅速扩张，建起可靠的数据中心、容错存储和网络。随之出现了一类新的虚拟化平台，交付基础设施即服务（IaaS）。OpenStack、OpenNebula、CloudStack 这类方案通过模板、黄金镜像、资源池、flavor 和实例类型来管理 VM 集群，彻底改变了运维方式。

这些新一代平台完全抛弃了「宠物」思维。它们给用户提供的是自助式的资源消费界面；VM 不再是物理服务器的虚拟副本，而只是底层硬件的切片。单台 VM 的故障不再致命，因为云原生应用此时已跨多台 VM 运行，具备内建的容错能力。

范式转向了完全自动化：用户按需开通任意 VM。数据从系统盘迁移到持久卷和外部存储，VM 变成了只提供 CPU 和内存的一次性计算单元。

但有一个挑战依然存在：企业要求基础设施可复现，这直接催生了 Infrastructure as Code 实践的爆发式增长。

### 基础设施即代码

Web 界面适合做可视化，但工程师始终更愿意直接对 API 操作，而 AWS、GCP 这些主流云平台都提供 API。

Terraform 这类工具让基础设施可以用代码管理：你定义应用的需求，几秒钟内就能开通出完全一致的开发、staging 或生产环境。这种做法便于动态验证新功能，同时避免生产环境出意外。Ansible 和其他配置管理系统负责 VM 内部的 OS 配置与软件部署——尽管容器化技术在企业中的采用率不断上升，这个模式至今仍然流行。

基础设施自动化的问题基本解决了，行业于是转向下一个问题：我们已经能熟练地「创建」基础设施，但基础设施「里面」的组件仍然靠手工管理。在声明式的基础设施定义之外，还残留着大量命令式逻辑——OS 配置、装包、应用交付——通常由 Ansible 承担。然而每一个部署步骤都是潜在故障点，而企业对「可靠、可复现的工作负载部署」的要求越来越高。

此外，各家服务商的 API 差异巨大，形成了标准化壁垒，最终不可避免地导致厂商锁定。

### Docker 与容器化的崛起

从很多方面看，Docker 是把云上那些成功的模式搬到了操作系统层面。你不用装包，只要拿一个现成的容器镜像，带上所需参数直接跑起来。镜像从 Docker Registry 拉取，实例化成容器——很像从黄金镜像启动一台云 VM，只不过发生在 OS 层面。

这个做法极其有效，它革新了软件交付与执行方式。无数应用被容器化；Docker 还统一了日志方式、防火墙配置，并教会我们把数据放在容器外面（以免数据丢失）。它还确立了一个实践：不同进程跑在不同容器里——遵循 Docker 的哲学，容器只应作为单个进程的沙箱。

但 Docker 也有局限：它在单机上表现出色，一旦面对集群化负载和大量容器的管理就力不从心。它解决了工作负载的可复现性，却又引出新问题：大规模下的智能编排，包括自动故障转移和流量均衡。Kubernetes 就是在这个位置登场的，并把自己确立为服务器工作负载部署的新标准。

### Kubernetes 成为容器化标准

Kubernetes 出自 Google 内部，很快获得了大型厂商的支持，这把它推上了行业标准的位置。有意思的是，它的开发主要由那些大型云厂商推动——它们恰好需要一个工具帮客户更高效地使用云服务。

从一开始，Kubernetes 就与云厂商的 API 紧密集成，提供自动开通实例（autoscaling）、负载均衡器和持久存储卷这类能力。

*来源 –* [*Kubernetes Project Journey Report*](https://www.cncf.io/reports/kubernetes-project-journey-report/)

自然地，很多爱好者试图复制大型云厂商的成功，在自己的硬件上跑 Kubernetes。但这类部署往往只能得到静态集群，缺乏那些真正释放 Kubernetes 潜力的大量集成。

不过，这并没有阻止 Kubernetes 建立起庞大社区，并成功普及了新的应用设计方式。最终，Kubernetes 为企业提供了统一的抽象，让应用可以在任何提供托管 Kubernetes 服务的云上运行，使应用更加云无关。

随着 Kubernetes 演进，它引入了扩展机制，并通过 operator 与 CRD 扩大了对有状态负载的支持。这把复杂数据库等方案的运维统一了起来，把专家级开发者的知识封装进 operator 里。用户现在面对的是 Postgres cluster、Redis、RabbitMQ 这类高层抽象，底层逻辑由专门的 operator 处理。

然而，这些 operator 需要一个功能齐备的 Kubernetes 环境：ingress 负载均衡、持久卷、自动扩缩容——而这些特性恰恰把用户牢牢绑在公有云上。要在私有基础设施上重建同等能力，今天依然困难。云厂商清楚这个优势，也在积极把自家托管服务作为交钥匙方案来推。

> 💡 **译注**：这里的因果链值得留意——Operator 把「运维一个数据库」的复杂度降下来了，但它把这份复杂度转移到了对 Kubernetes 平台能力的要求上。也就是说，省掉的是 DBA 的活，换来的是「你得先有一个和公有云一样完备的集群」。本地服务商如果只提供裸 Kubernetes，客户装完 Postgres Operator 却发现没有可用的 `LoadBalancer`、没有能动态供给的 `StorageClass`，最终还是会回到公有云。这正是下文 Cozystack 要补的那一段。

### 平台化与本地服务商的未来

云原生彻底改变了我们构建现代应用及其底层系统的方式。我们不再把所有鸡蛋放在一个篮子里，而是严格地拆分职责。云平台承担越来越多例行任务，让开发者专注于真正重要的事——应用的业务逻辑。

云平台已经把抽象做到了几乎一切之上。除了虚拟机，它们现在还提供托管 Kubernetes 集群、数据库、缓存、消息队列、S3 存储——这些在今天都算必需的基础设施组件。

选择云厂商的决策，越来越取决于它能运营多广的托管服务。关键洞察是什么？**终端用户想消费基础设施，而不是运营基础设施。**

超大规模云厂商引领了这次转型：它们迅速把 Kubernetes 集成进自家平台，并通过托管 Kubernetes 等服务把业务需求变现。本地服务商再一次发现自己只能在后面追：构建一个基于 Kubernetes 的云平台，不仅需要大笔投入，还需要很深的技术积累。

直到不久前，在大规模交付托管服务这件事上，还没有开源的标准化方案。我们的社区正是通过免费的 Cozystack 平台（CNCF Sandbox 项目）来应对这个挑战。

Cozystack 扮演的是下一代 hypervisor / 云平台的角色，让本地服务商可以在自己的硬件上，不止提供 VM，还能以单击之简便交付完整的托管服务。它完全构建在 Kubernetes 与 CNCF 托管的方案之上，用经过充分验证的云原生组件满足现代服务商对真正托管服务的需求。

作为一个开放的 CNCF 项目（Kubernetes、Cilium、Flux 等项目的归属地），Cozystack 帮助服务商拥抱数字主权、改善毛利、消除厂商锁定，同时缩短可盈利云服务（包括 GPU 驱动的 AI 负载）的上市时间。

下图把这条演进线按「谁负责运维」的视角排了一遍，可以看到每一代都在把责任往上推一层：

```
┌────────────────────────────────────────────────────────────────┐
│ 托管服务层（PaaS）       Kubernetes / DB / Cache / Queue / S3  │  ← 用户只消费
├────────────────────────────────────────────────────────────────┤
│ 云 IaaS 层               OpenStack / OpenNebula / CloudStack   │  ← API + 自助开通
│                          VM = 硬件切片，可丢弃、可复制         │
├────────────────────────────────────────────────────────────────┤
│ hypervisor 层            VMware / Hyper-V / Xen / Proxmox      │  ← 仍是「宠物」
│                          VM = 某台服务器的虚拟副本             │
├────────────────────────────────────────────────────────────────┤
│ 物理机层                 一机一应用，手工装 OS 与网络          │  ← 责任全在客户
└────────────────────────────────────────────────────────────────┘
```

### 结语

云技术世界正以惊人的速度演进。在这个新时代，适应快的人才能生存。超大规模云厂商很早以前就把注押在自动化与抽象上，把企业从基础设施事务中解放出来。现在，本地服务商也有了同样的机会。

Cozystack 是应对这个关键节点的一个答案。它不只是一个技术性的开源平台（CNCF Sandbox 项目），更是一个「均衡器」，让服务商有能力与全球领先者竞争。我们相信，未来属于建立在经过验证的云原生原则之上的开放、透明方案。我们邀请你一起参与建设这个未来。

加入我们的社区，开发你自己的托管服务，让我们一起把云技术变得可及、自主、公平——为所有人。

### 延伸材料

**文章**

- [DIY: Create Your Own Cloud with Kubernetes](https://kubernetes.io/blog/2024/04/05/diy-create-your-own-cloud-with-kubernetes-part-1/)
- [How we built a dynamic Kubernetes API Server for the API Aggregation Layer in Cozystack](https://kubernetes.io/blog/2024/11/21/dynamic-kubernetes-api-server-for-cozystack/)
- [Cozystack Becomes a CNCF Sandbox Project](https://blog.aenix.io/cozystack-becomes-a-cncf-sandbox-project-3702b8906971)

**视频**

- [Journey to Stable Infrastructures with Talos Linux & Cozystack | Andrei Kvapil | SREday London 2024](https://www.youtube.com/watch?v=uhXujtTzG44)
- [Talos Linux: You don’t need an operating system, you only need Kubernetes / Andrei Kvapil](https://www.youtube.com/watch?v=9CIMTum9bTA)
- [Comparing GitOps: Argo CD vs Flux CD, with Andrei Kvapil | KubeFM](https://www.youtube.com/watch?v=4RVe32xRITo)
- [Cozystack on Talos Linux](https://www.youtube.com/watch?v=s79VqXu-eG4)
- [GPU-Powered AI on VMs, Kubernetes & Bare Metal with Cozystack](https://www.youtube.com/watch?v=slQxsj6Oj4M)
- [Kubernetes is the new Skynet or the rise of Kubernetes automation: CNCF webinar](https://www.youtube.com/watch?v=9LSwnr31t7Y)

### 加入 Cozystack 社区

- [Telegram](https://t.me/cozystack)
- [Slack](https://kubernetes.slack.com/archives/C06L3CPRVN1)（在 [Kubernetes Slack 工作区](https://communityinviter.com/apps/kubernetes/community)）
- [社区会议日历](https://calendar.google.com/calendar?cid=ZTQzZDIxZTVjOWI0NWE5NWYyOGM1ZDY0OWMyY2IxZTFmNDMzZTJlNjUzYjU2ZGJiZGE3NGNhMzA2ZjBkMGY2OEBncm91cC5jYWxlbmRhci5nb29nbGUuY29t)

---

## 总结

1. **虚拟化的目的变了，不是被淘汰了。** VM 依然存在，但它从「应用的家」降级成「托管服务的底座算力」，价值判断标准从「这台机器多强」变成「能在这台机器上交付多少种托管服务」。
2. **竞争焦点是托管服务的广度，不是虚拟机价格。** 用户要的是消费基础设施而不是运维它，所以只卖 IaaS 的本地服务商天然吃亏，因为它们卖的是最容易被比价的那一层。
3. **Operator 是一把双刃剑。** 它把数据库运维知识封装成 CRD，明显降低使用门槛；但它把依赖转移到 ingress、持久卷、自动扩缩容上，反而强化了公有云的优势。
4. **每一代抽象都在把责任上移。** 物理机 → 虚拟化 → IaaS → 容器与 Kubernetes，判断一次技术换代是否成立，看它有没有把某类例行运维从客户手里拿走即可。
5. **落地时要问的问题：** 私有基础设施能不能提供与公有云对等的平台能力（`LoadBalancer`、`StorageClass`、autoscaling）？如果答案是否，那么 Operator 装了也用不顺手，客户还是会回去。Cozystack 这类方案的意义就在于把这段能力开源化，把「可竞争」重新带给本地服务商。
