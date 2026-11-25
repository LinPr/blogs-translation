# CNCF 祝贺 LFX 项目 2024 年第一学期的学员们顺利结业

> 原文标题：CNCF celebrates successful mentees from LFX Program Term 1 2024!
> 原文链接：https://www.cncf.io/blog/2024/06/19/cncf-celebrates-successful-mentees-from-lfx-program-term-1-2024/
> 发布日期：2024-06-19

---

## 核心要点

- CNCF 2024 年第一学期（3 月至 5 月）LFX 导师计划共有学员完成为期三个月的项目，覆盖 28 个毕业 / 孵化 / 沙箱阶段的项目，包括 Antrea、Istio、KubeEdge、OpenTelemetry、Prometheus 等。
- 项目产出都是可运行的功能，而不是调研报告：Antrea 的安装前后连通性检查与东西向延迟监测、Istio Ambient Mesh 的测试覆盖、Jaeger V2 基于 OpenTelemetry Collector 的存储后端集成测试。
- Knative 的两个项目方向相反：一个把事件链接（trigger / subscription）做成可跨 namespace 引用，新增了 RBAC 动词 `knsubscribe`；另一个研究社区贡献者的流失原因，输出可执行建议。
- Kyverno 学员把策略库里大量 validate 策略改写成 CEL 策略，并支持从 CEL 策略生成 `ValidatingAdmissionPolicy`，与 Kubernetes 原生准入控制打通。
- 安全与可观测性是两个高频主题：KubeArmor 有三个项目（Kata Containers 支持、Grafana 行为仪表盘、用 OCI Hooks 替代轮询），Inspektor Gadget 有两个（Uprobe/USDT 支持、镜像化 gadget 的测试框架）。
- 文末附完整名单：共 47 个导师项目，列出项目、导师与学员。

## 导读

这是一篇「结业典礼」式的汇总，但内容密度不低：它把 20 个最亮眼的学员项目逐一展开，每个项目都配了学员第一人称的技术描述与收获感言，后面再附上 47 个项目的完整名单。读它的价值不在于知道谁拿了证书，而在于看清 CNCF 生态里那些「不性感但真实」的工作——安装流程的自动化检查、eBPF 探针的支持、跨 namespace 的事件链接、策略语言从自定义语法迁移到 CEL。这些正是项目从能用变成好用的地方。想参与开源但不知道从哪切入的读者，可以把它当成一份带具体技术颗粒度的选题清单。

---

恭喜 CNCF 2024 年第一学期（3 月至 5 月）LFX 项目的学员们顺利结业！在为期三个月的项目中，他们与 28 个不同的毕业、孵化与沙箱阶段项目合作，包括 Antrea、Istio、KubeEdge、OpenTelemetry 和 Prometheus，以及[更多项目](https://github.com/cncf/mentoring/tree/main/programs/lfx-mentorship/2023/01-Mar-May)！

关于成功完成该计划的 CNCF 项目、导师与学员的更多细节，可以在下文中以及我们的[网站](http://mentoring.cncf.io)上找到。

## 学员项目亮点

### Antrea

*我的项目是简化 Antrea 的安装流程。为此我建立了两个框架，对集群做安装前与安装后的连通性检查。这减少了为确保一切按预期运行而做的人工检查，并能在出现问题时向用户告警。*

**学员：** [Kanha Gupta](https://x.com/TechieeeGuptaa)（个人[博客](https://medium.com/@kanhag4163/experience-of-lfx-mentorship-for-cncf-antrea-62d428b0bfac)记录了这段导师计划经历）

**导师：** Antonin Bas、Quan Tian、Lan Luo

「我在这段导师计划中的体验非常棒。导师们全程都非常乐于助人、对我很有耐心，我从这个项目里学到了很多。总的来说，我认为这是开源领域最好的项目之一。」

### Antrea

*在参与 CNCF Antrea 项目的 LFX 导师计划期间，我开发了一个东西向连通性监测工具，用来增强 Antrea 这个 Kubernetes 网络插件。Antrea 的职责是为跨不同节点、跨不同地理位置的 Kubernetes Pod 提供健壮的网络。我的项目是打造一个内置工具，能够监测并上报 Kubernetes 集群中任意两个节点之间的网络健康度与平均延迟。这项新能力是通过在 Antrea 中引入一个自定义 API 来采集和传递网络延迟数据实现的。此外，我们还计划扩展 Antrea 的 Web UI，加入延迟指标的热力图可视化，让整个集群的网络健康度更容易获取和理解。*

**学员：** [Bo Lv](http://medium.com/@boironic)

**导师：** Antonin Bas & Yang Ding & Anlan He

「LFX 导师计划提供了一段极其宝贵的经历，尤其是让我有机会为 CNCF 的 Antrea 项目做贡献。在专家导师的指导下工作，我对 Kubernetes 中的网络功能有了深刻的理解，也加深了自己在网络工程与软件开发方面的认识与技能。导师计划营造的协作氛围，让我能显著打磨技术能力，并在真实应用中学习新技术。这个项目不仅促进了我的职业成长，也通过改善 Kubernetes 网络可观测性为开源社区做出了有意义的贡献。我会继续支持开源项目！」

### Inspektor Gadget

*Inspektor Gadget 是一个用于调试和检查 Kubernetes 资源与应用的框架。我的项目主要聚焦于为 Inspektor Gadget 增加对 Uprobe 和 USDT 跟踪点（tracepoint）的支持。此外，我还移植了几个 gadget，用于监测 SSL 的加密解密、检测内存泄漏以及观察垃圾回收。*

**学员：** Tianyi Liu

**导师：** Alban Crequy、Mauricio Vásquez Bernal

「在参与 Inspektor Gadget 的 LFX 导师计划过程中，我收获很多。三个月里，我熟悉了 Inspektor Gadget 项目的使用场景与技术细节，积累了丰富的 eBPF 经验，并在一个独立模块上做了很有意思的工作。整个导师计划期间，我经常和导师讨论设计与技术细节，极大地拓宽了视野。我们一起深入 Linux 源码，为许多难题探索出开创性的解法。我不仅得到导师们热情的指导，也有机会结识 CNCF 社区里的许多人。导师计划结束后我打算继续参与 Inspektor Gadget 社区，为更多用户持续创造价值。」

### Inspektor Gadget

*我们设计了一个测试框架，用于验证基于镜像的 gadget——既包括 Inspektor Gadget 自带的，也包括用户自定义的——的功能是否正确。这个测试框架让用户可以轻松为自己的 gadget 编写测试，从而把 Inspektor Gadget「提供构建、打包与运行 gadget 的框架」这一目标又推进了一步。*

**学员：** [Pranav Pawar](https://www.linkedin.com/in/pranav-pawar-b54954242/?originalSubdomain=in)

**导师：** Alban Crequy

「在参与 Inspektor Gadget 的 LFX 导师计划过程中，我收获很多。

三个月里，我熟悉了 Inspektor Gadget 项目的使用场景与技术细节。整个导师计划期间，我经常和导师讨论设计与技术细节，这让我能够设计出更好的测试框架。我也由此有机会结识 CNCF 社区里的许多人。导师计划结束后我打算继续参与 Inspektor Gadget 社区，为更多用户持续创造价值。」

### Istio

*在我的 LFX 导师计划期间，我与 Istio 的导师合作，为 Istio 的 Ambient Mesh 提升测试覆盖率。我们的任务是：通过全面的测试来确保服务网格的可靠性与健壮性。*

**学员：** [Adil Mohamed M P](https://x.com/adil_mp2)

**导师：** Faseela K、Zhonghu Xu

「在我迄今为止与计算机打交道的经历里，我一直以为开始工作后要么做开发、要么做测试、要么做技术写作。这个误解被这段导师计划彻底打消了，这对我来说是最令人兴奋的部分。我最初被招来只是为了改进 Ambient Mesh 的集成测试，因为这个特性在最近发布的 Istio 1.22 中要晋升为 Beta。我很高兴能为这个版本做出贡献，但更高兴的是，从编写集成测试开始的工作很快扩展到为新 ambient 特性写一些文档。接着我又为文档写了测试，到最后我可以提出自己在测试中发现的问题，并开始自己修复它们！我的导师从未低估我的能力，他们把我纳入所有讨论，在 GitHub 上凡是能用得上我的地方都会 @ 我。当有人感谢我发现了那些问题时，我真的很开心，而且我看到其中一些问题很快就修好了。当我的名字出现在 Istio 最新最强的 1.22 版本变更说明里时，我超级激动。」

### Jaeger

*这个项目聚焦于 Jaeger V2——一个重要的新版本，把 Jaeger 的所有后端组件（agent、collector、ingester、query）都重建在 OpenTelemetry Collector 之上。在 Jaeger V2 中，我们集成了当前 Jaeger 版本支持的各类存储后端（Cassandra、OpenSearch、Elasticsearch、Badger、gRPC），并为这些存储系统编写了集成测试。*

**学员：** [Harshvir Potpose](https://x.com/HPotpose)（个人[博客](https://medium.com/@hpotpose26/journey-through-lfx-mentorship-6db24e2abc0c)记录了这段导师计划经历）

**导师：** Yuri Shkuro

「踏上这段旅程既刺激又兴奋！如今，从 LFX 导师计划毕业并写下这篇博客时，我可以肯定这段经历非常美好——过去三个月里它满足了我的全部预期，甚至超出预期。我深深感谢我的导师 Yuri Shkuro 在整个项目期间给予的鼎力支持。也衷心感谢整个 Jaeger 维护者团队、LFX 以及 CNCF 社区，没有他们，无论是这个项目还是这个计划都不可能实现。」

> 💡 **译注**：Jaeger V2「把后端组件重建在 OpenTelemetry Collector 之上」是这个项目最关键的架构决策，值得说清为什么。Jaeger 自己实现 receiver、处理管道、队列与重试，等于长期维护一套与 OTel 生态平行的运行时；而 Collector 已经把这些都做了，且是所有厂商的共同维护对象。基于 Collector 重建后，Jaeger 的 agent / collector / ingester / query 变成了同一进程内的不同 pipeline 配置，新增的存储后端只要写一个 exporter，采样、批处理、重试这些横切能力直接复用。代价是丢失了部分 Jaeger 专有的定制行为，并把 Jaeger 的命运和 Collector 的 API 稳定性绑在一起——这也是该项目需要为 Cassandra、OpenSearch、Elasticsearch、Badger、gRPC 逐个补集成测试的原因：接口变了，语义保证得由测试来兜。

### Knative Eventing

*在多租户场景下，某些用例可能要求把 broker 和 channel 放在与其发送事件的服务不同的 namespace 中。如果消费事件的团队对这些 broker 和 channel 所在的 namespace 有访问权限，这种部署方式是可以工作的，但情况并不总是如此。为解决这个问题，我们提出了一个新特性：让 trigger 与 subscription（事件链接）可以存在于与其引用的 broker 或 channel 不同的 namespace 中。LFX 导师计划让我把这个新颖且呼声极高的特性变成了现实。* *我用基于角色的访问控制（RBAC）来安全管理具体实现所需的权限。* *我们新增了一个 RBAC 动词 `knsubscribe`，允许用户订阅某个特定的 broker/channel。此外，我用 Subject Access Review 确保只有被授权的用户才能创建和管理这些跨 namespace 的事件链接，进一步增强了 Knative Eventing 框架内的安全性。配合这些新变更，控制面与数据面也相应做了调整，以保证特性顺畅执行。我们还编写了单元测试来确保特性按预期工作**。目前正在推进一个 E2E 测试，用于确认资源之间的事件投递。* *所有变更都放在特性开关（feature flag）之后，用户可以按需启用或关闭该特性。*

**学员：** Yijie Wang

**导师：** Calum Murray 与 Pierangelo Di Pilato

「这段导师计划经历对我而言极具变革性与价值。这个计划不仅帮我强化了编程能力，也加深了我对设计决策背后考量的理解。我的导师 Calum 和 Pierangelo 在这段成长中起到了决定性作用。他们不仅就特性的实现给出技术指导，还解释了这些选择背后的理由，加深了我对事件驱动架构的理解。每周的例会和 Knative Eventing 频道里的同步，让我能以结构化的方式推进项目：从小而可管理的任务开始，逐渐过渡到更大、更复杂的工作。回顾整个过程，这段旅程充满了挑战与胜利的交织。确实有令人沮丧的时刻，比如调试测试用例或修复错误的提交。但当我合并一个 PR、或终于定位到那行有问题的代码时，成就感远远盖过了这些时刻。我非常感激能成为这个计划的学员，这段经历我永远难忘。」

### Knative

*我的项目聚焦于改善 Knative 内部的贡献者体验。我做了全面的研究，识别贡献者与维护者面临的挑战，分析贡献者流失的原因，并提出可执行的建议来鼓励持续参与。这包括开展一对一访谈（对象是贡献者与维护者）、分析数据以发现关键主题，并制定改进上手引导（onboarding）、issue 标签、社区参与和反馈机制的策略。这些可执行建议的目标不仅是改善所有参与 Knative 的人的开发者体验，也是强化把我们联结为一个社区的纽带！*

**学员：** [Prajjwal Yadav](https://www.linkedin.com/in/prajjwalyd/)（个人[博客](https://knative.dev/blog/articles/enhancing-the-knative-experience/)记录了这段导师计划经历）

**导师：** Calum Murray & Mariana Mejía

「回顾这次 LFX 导师计划机会，我在开源协作、社区动态以及「把开发者体验放在第一位」的重要性方面收获了宝贵洞察。整个导师计划期间与 Knative 社区的互动尤其令人欣慰，我由衷感谢我的导师以及所有为我这个研究项目做出贡献的人。这段经历确实强化了我对开源开发与社区参与的投入，我也很期待继续参与 Knative！」

### KubeArmor

*我的 LFX 项目是为 KubeArmor 增加对 Kata Containers 的支持。Kata Containers 提供的运行时用轻量级虚拟机（VM）替代传统容器，营造出用起来、表现起来都像容器但隔离性更强的环境。这种隔离能防止攻击者攻陷宿主机系统，即使他们设法在容器内取得提权并尝试逃逸。*

**学员：** [Rishabh Soni](https://x.com/rootxrishabh)（个人[博客](https://rootxrishabh.medium.com/linux-foundation-mentorship-a-kickstart-to-my-career-e760b2758af8)记录了这段导师计划经历）

**导师：** Barun Acharya、Rudraksh Pareek、Prashant Mishra

「多亏了我的导师 Barun、Rudraksh 和 Prashant，我的 LFX 体验堪称出色。他们让我的导师计划旅程充满协作与支持。每当我遇到看似无法逾越的挑战时，导师们都会引导我越过障碍、继续前进。

LFX 对我有特殊意义，因为它带来了我的第一次求职面试，而我也成功通过了。我非常感谢导师们选择我参与这个独特的项目。为 Kata Containers 开发运行时安全支持是一项有价值的能力，它加强了对工作负载的保护，抵御攻击者的非预期执行。

此外，我项目里一个值得注意的方面是与另一位 LFX 学员的协作——他做的技术对我们的开发流程至关重要。这种协作很独特，也非常愉快。

总的来说，LFX 是我经历过的最好的导师计划，我对此深表感激。」

### KubeArmor

*这个项目的动机是构建一个应用行为仪表盘，在 Grafana 面板中展示应用行为。在测试了若干现有插件但结果不理想之后，我们专门为 KubeArmor 写了一个新的 Grafana 插件。我实现了两个面板的展示能力：一个是进程图，描绘进程之间的关系，尤其是用户创建的进程；另一个是网络图，展示 Kubernetes 集群内 Pod 与服务之间的通信。这个项目让我全面理解了如何借助 Grafana 和 KubeArmor 有效地可视化应用行为。*

**学员：** [Hari Sudarsan](https://x.com/HariSudarshan2)

**导师：** Barun Acharya、Rudraksh Pareek、Prashant Mishra、Anurag Kumar

「LFX 导师计划对我来说是一次了解 Kubernetes 与可观测性的绝佳经历。导师们非常支持、也很友善，确保学员与导师之间没有摩擦。我在 Grafana 和 KubeArmor 上学到了很多，也结识了许多优秀的人。总的来说，LFX 导师计划是一次极好的学习经历，也是建立宝贵人脉的机会。」

### KubeArmor

*KubeArmor 是一个运行时安全执行器，用于限制 Pod 的行为。* *它利用容器运行时的 UNIX socket 持续轮询新容器。本项目旨在通过使用 OCI hooks，把 KubeArmor 的模型从轮询模型改为事件驱动模型。这消除了对容器运行时 socket 的依赖，也消除了容器启动到 KubeArmor 开始监控它之间的时间差。*

**学员：** [Abdulrahman Elawady](https://www.linkedin.com/in/abdulrahmanelawady/)（个人[博客](https://abdelrahmanelawady.github.io/LFX-2024/)记录了这段导师计划经历）

**导师：** Barun Acharya、Rudraksh Pareek、Akshay Gaikwad

「这是一段非常有趣的经历。我进入了一个非常欢迎新人、乐于帮助和鼓励新人的社区。它充满了知识与新体验，是进入开源世界的绝佳入口。我真的很享受这段导师计划！」

### KubeEdge

*「Keink（KubeEdge IN kind）是一个用 Docker 容器作为「节点」来运行本地 KubeEdge 集群的项目，因此开发者可以在单台机器上安装多节点的边缘集群。本项目里我支持了 keink 中最新版本（KubeEdge 1.17）的安装。」*

**学员：** Zhiyuan Gao

**导师：** Hongbing Zhang & Fisher Xu

「参与 LFX 导师计划是一段极其宝贵的经历，它拓宽了我的技术视野、增强了我的实操能力。这段旅程中，我有机会直接与开源行业的专家互动，获得宝贵的指导与建议。此外，我参与了开源项目，学习了先进的开发工具与方法论，显著提升了团队协作与解决问题的能力。整个计划为我提供了一个展示自我与成长的平台，让我对未来的职业充满信心。我深深感谢 CNCF 提供这个机会，也希望更多人加入这个激动人心的社区。」

### KubeEdge

*在最新的版本中，KubeEdge 已经实现了镜像预拉取（pre-pull）能力**。不过目前每次任务执行只支持来自同一镜像仓库的镜像。我们将增强这个特性，支持覆盖镜像（override images）与 secret 等能力，并为它补齐端到端测试。*

**学员：** Yanpiao Han

**导师：** Yue Bao

「参与 LFX 导师计划让我度过了非常愉快的时光。这个项目为我提供了一个独特的机会，与经验丰富的导师紧密合作、共同探索与学习。我非常感谢项目团队的组织与管理，以及我的导师给出的宝贵建议与指导。我相信这些经历会对我的未来职业发展产生深远影响。」

### Kyverno

*我在导师计划期间的工作是把 Kyverno 的 validate 策略转换为 CEL 策略。结果是，Kyverno 的策略库现在包含了大量如何编写 CEL 策略的示例。Kubernetes 借助使用 CEL 语言的 ValidatingAdmissionPolicy，已经支持直接在 API server 中校验资源。Kyverno 有自己的原生语法来对资源做校验，同时也新增了对 CEL 的支持。用户现在可以编写 CEL 策略，并可选地从这些策略生成 ValidatingAdmissionPolicy。*

**学员：** [Chandan D K](https://www.linkedin.com/in/chandan-dk/)（个人[博客](https://chandandk.hashnode.dev/lfx-mentorship-my-personal-experience-with-kyverno)记录了这段导师计划经历）

**导师：** Mariam Fahmy、Anusha Hegde

「过去三个月里获得的学习经历，将在我的整个职业生涯中发挥作用。阅读文档、查找参考资料、动手测试等等，这些技能我都在导师计划期间得到了提升。作为一名学生，有机会为真实世界的项目做贡献，感觉太棒了。导师 Mariam Fahmy 与 Anusha Hegde 的支持让这段导师计划既有成效又充实。也要感谢 Kyverno 社区，帮助我让这些贡献成为可能。」

### Kyverno

*在 Kyverno 1.11 中，我们引入了对每条 attestation 条目中条件（conditions）的支持。但存在一个限制：在验证另一份签名的 attestation 时，无法使用某份 attestation 中的 payload。本项目旨在解决这个问题，使 attestation 验证工作流更灵活、更健壮。项目提出的方案增强了 Kyverno 的 attestation 验证能力，允许在验证一份已签名 attestation 时使用另一份 attestation 的 payload。允许 attestation payload 交叉引用，可确保安全检查更健壮、更互联。我们通过实例演示了这项改进，展示了基于特定条件的验证成功与失败案例，从而验证了新特性的效果与可靠性。*

**学员：** [D N Siva Sathyaseelan](https://x.com/__sivaaa10)（个人[博客](https://sivasathyaseelan.blogspot.com/2024/05/my-lfx-mentorship-journey-with-cncf.html)记录了这段导师计划经历）

**导师：** Shuting Zhao 与 Vishal Choudhary

「参与 LFX 导师计划对我来说是一次真正有回报的经历。我非常感谢导师 Shuting Zhao 与 Vishal Choudhary 在整个项目期间的帮助！我也想向 Kyverno、LFX 和 CNCF 社区表达诚挚的谢意。没有他们的支持，无论是这个项目还是这个计划都不可能实现。这段经历不仅加深了我的技术能力，也通过与导师和开源社区的互动磨炼了我的沟通与协作能力。这个计划为个人成长提供了平台，让我能对一个真实世界的项目做出有意义的贡献。」

### LitmusChaos

*在我的 LFX 导师计划项目中，我聚焦于增强 LitmusChaos：实现了多项目所有者（multiple project owner）功能，并集成 EFK（Elasticsearch、Fluentd、Kibana）日志栈来构建日志下载 API。最初我的任务是在 LitmusChaos 内支持多个项目所有者，以保证更好的协作与项目管理。随着项目演进，我把范围扩展到用户界面优化，以及开发一个完整的项目管理区块。此外，我集成了 EFK 栈，提供健壮的日志能力并创建了用于下载日志的 API，从而改善了用户的观测与调试体验。*

**学员：** [Aryan Bhokare](https://www.linkedin.com/in/aryan-b-3803751a7/)（个人[博客](https://anizen.hashnode.dev/skydiving-into-open-source-my-lfx-mentorship-journey)记录了这段导师计划经历）

**导师：** Saranya Jena、Hrishav Jha、Sahil Kumar

「我在 LFX 导师计划中的经历极具变革性、回报丰厚。过去 12 周里，我从开源社区的新手，转变为 LitmusChaos 项目上有信心的贡献者。导师 Hrishav Jha、Saranya Jena 和 Sahil Kumar 的支持与指导极其宝贵，帮我应对了最初的挑战并稳步推进任务。这段旅程显著提升了我的技术能力，尤其是在 Golang 与前端开发方面，同时也培养了我对协作式开源实践的更深理解。导师计划不仅充实了我的职业发展，也让我建立起坚韧与持续学习的意识。」

### Meshery

*Meshery 是一个用于协同设计与运维云及云原生基础设施和应用的平台。它支持所有基于 Kubernetes 的基础设施，并包含多个扩展，使其能够高效运作。*

**学员：** [Rex Joshua Ibegbu](https://x.com/rexford__)

**导师：** Lee Calcote

「这个导师计划为我提供了一个巨大的通道，让我更了解云基础设施、其运维涉及的流程，以及它如何有效地为众多使用其特性的产品与解决方案提供支撑。我也提升了对设计师—开发者工作流的理解，以及如何更高效地与工程师和开发者协作，去交付那些改善用户体验的特性与方案。」

### OpenTelemetry

*每种语言一个日志桥接（logging bridge）*

**学员：** [Khushi Jain](https://x.com/ja_khushi)（个人[博客](https://khushi21.hashnode.dev/insights-from-lfx-mentorship-with-opentelemetry)记录了这段导师计划经历）

**导师：** Juraci Paixao、Andrzej Stencel

「我在 OpenTelemetry 的旅程极具变革性。我喜欢其中的每一个方面，从参与特别兴趣小组（SIG）的讨论，到安静地头脑风暴解决方案。这段经历体现了我一直向往的那种工程实践。除此之外，为保证良好的编码实践与代码质量，评审过程有时会比较慢，但这并不构成让人退缩的理由。」

### Prometheus

*作为 LFX 学员，我为 Prometheus 的 `client_golang` 项目做贡献，聚焦于增强 CI/CD 流水线与自动化。这个项目对 Go 应用的指标埋点至关重要。我的工作主要是自动化 Go 版本升级、自动生成用于运行时指标采集的 Go 文件，以及简化新版本的 changelog 生成。最初在开源世界里摸索时感到不知所措，但在合适的资源与指导下，它变成了一场激动人心的冒险。*

**学员：** [Sachin Sahu](https://www.linkedin.com/in/sachin431/)（个人[博客](https://medium.com/@sachin431/lfx-mentee-with-prometheus-fa0921cfcf9a)记录了这段导师计划经历）

**导师：** Kemal Akkoyun、Arthur Silva Sens

「LFX 导师计划是一段奇妙的、一生只有一次的经历，它带来了来自资深开发者的宝贵知识，也把我引入了一个互相支持的开源社区。这段导师计划实现了我为开源做贡献的愿望，也让我体会到坚持与持续学习的价值。尽管最初有些挣扎，但为一个大规模项目做出贡献所带来的成就感极其丰厚，让我在面对真实世界的工程问题、以及为开源社区做贡献时更有信心。谢谢 LFX 带来这个美好的计划！」

### WasmEdge

*我的工作是为 Apple 新的机器学习库 MLX 做一个 C++ 前端库，然后把它集成到 WasmEdge 运行时环境中。这很有挑战性，涉及编写一个插件和一个新的 C++ 扩展库，以确保 LLAMA、Phi3 这类神经网络模型的权重能被正确加载，并可用于 `.wasm` 文件。*

**学员：** [Aryan Gupta](https://twitter.com/g_aryan16)（个人[博客](https://rift-bagel-de2.notion.site/My-Journey-with-the-Linux-Foundation-Mentorship-Program-Building-a-Custom-Plugin-for-Wasm-Edge-and--550bfdb121f44af592d3a6929263c18c?pvs=4)记录了这段导师计划经历）

**导师：** Hung-Ying Tai

「我在 LFX 导师计划中的体验非常棒。从 C++ 世界的完全新手，到为 WasmEdge 和 MLX 写出扩展库与插件，这段导师计划让我最大限度地挑战自己、学到了很多。毕竟，最好的学习方式就是在实践中学习。」

## [完整学员名单](https://github.com/cncf/mentoring/tree/main/programs#2024-term-1-march---may)

|  |  |  |
| --- | --- | --- |
| **导师项目** | **导师** | **学员** |
| [Antrea – 用 CLI 安装 / 升级 Antrea](https://mentorship.lfx.linuxfoundation.org/project/ae950bcf-d16b-4d26-aed0-702c1eedb507) | Quan Tian, Lan Luo, Antonin Bas | Kanha Gupta |
| [Antrea – Pod 网络的东西向连通性监测工具](https://mentorship.lfx.linuxfoundation.org/project/12b695a0-e05c-46b9-a42d-c7e4709f0129) | Yang Ding, Anlan He, Antonin Bas | Bo Lv |
| [Antrea – 用 Go 内置的覆盖率分析工具替换已废弃的 bincover](https://mentorship.lfx.linuxfoundation.org/project/8f08ebb1-05a8-41fb-8c4c-85626f63c195) | Antonin Bas, Lan Luo | Shikhar Soni |
| [Chaos Mesh – StressChaos 的可观测性](https://mentorship.lfx.linuxfoundation.org/project/8ad2c24f-120d-4369-866c-c911a5c885e9) | Zhiqiang Zhou, Yue Yang, Cwen Yin | KAAAsS Gu |
| [Cilium – 治理文档](https://mentorship.lfx.linuxfoundation.org/project/eeaec4a9-5a9c-4cae-945d-f99265e85275) | Bill Mulligan | Katie Struthers |
| [Cloud Native Buildpacks – 用 buildkit 制作多架构镜像的概念验证](https://mentorship.lfx.linuxfoundation.org/project/2c5ced86-d23b-41f5-aec3-59730e29f092) | Jerico Pena, Juan Bustamante, Natalie Arellano | Sai Kiran Maggidi |
| [CNCF TAG Network – 映射 Kubernetes 资源](https://mentorship.lfx.linuxfoundation.org/project/1e9ac76e-0434-45fc-8137-fc5698f29cd0) | Lee Calcote, Uzair Shaikh | Akshay Sharma |
| [CRI-O – 全自动化的 CRI-O 发布](https://mentorship.lfx.linuxfoundation.org/project/7ed311c5-6b9b-4056-a8ee-acf04b9f55b9) | Sascha Grunert, Krzysztof Wilczynski | Francis Shonubi |
| [Flux – AWS 上的合规性测试（conformance tests）](https://mentorship.lfx.linuxfoundation.org/project/61486d56-9b28-42db-9e61-7a74b846cc15) | Stefan Prodan | Sunny Gogoi |
| [Harbor – Harbor CLI](https://mentorship.lfx.linuxfoundation.org/project/8654848d-1233-4e9f-8ed6-559af0ea8298) | Vadim Bauer, Yan Wang, Orlin Vasilev | Amandeep Singh |
| [Harbor – Harbor Satellite](https://mentorship.lfx.linuxfoundation.org/project/31d2e818-5ce1-4f87-aba1-a8b2f71a0e01) | Vadim Bauer, Yan Wang, Orlin Vasilev | Roald Brunell |
| [Inspektor Gadget – 支持新型 eBPF 程序](https://mentorship.lfx.linuxfoundation.org/project/f016029e-f15f-4ee9-aaf5-5719bee72b59) | Alban Crequy, Mauricio Vásquez Bernal | TIANYI LIU |
| [Inspektor Gadget – 面向镜像化 gadget 的测试框架](https://mentorship.lfx.linuxfoundation.org/project/65719d46-b71f-4778-a29b-3bb878d6ec70) | Alban Crequy, Mauricio Vásquez Bernal | Pranav Pawar |
| [Istio – 提升 Istio Ambient Mesh 的测试覆盖率](https://mentorship.lfx.linuxfoundation.org/project/263ef898-ac07-49d7-9aff-ebd319159163) | Zhonghu Xu, Faseela K | Adil Mohamed M P |
| [Jaeger – Jaeger V2 自适应采样](https://mentorship.lfx.linuxfoundation.org/project/00e78fef-e9a7-4e2c-bf29-e6099ac14b65) | Yuri Shkuro, Jonah Kowall | Pushkar Mishra |
| [Jaeger – Jaeger V2 可观测性](https://mentorship.lfx.linuxfoundation.org/project/077f3bec-e3d3-41f7-a527-655c62661f80) | Yuri Shkuro, Jonah Kowall | Harshvir Potpose |
| [Jaeger – Jaeger V2 存储后端](https://mentorship.lfx.linuxfoundation.org/project/66aaa053-e7b1-4682-a285-73ce66420f86) | Yuri Shkuro, Jonah Kowall | James Ryans |
| [K8sGPT – 提升 K8sGPT 分析器的单元测试覆盖率](https://mentorship.lfx.linuxfoundation.org/project/57907615-6548-462d-81dc-62c88476f122) | Alex Jones, Aris Boutselis, Matthis Holleville, JuHyung Son | Vaibhav Malik |
| [KCL – KCL 包版本管理](https://mentorship.lfx.linuxfoundation.org/project/06b5baee-bdcd-4f5e-9a1a-454191445a01) | Pengfei Xu, Zhe Zong | Akash Kumar |
| [Knative – 贡献者旅程研究](https://mentorship.lfx.linuxfoundation.org/project/54afaf17-4dc9-4783-9641-a95b5a33af9e) | Calum Murray, Mariana Mejia | PRAJJWAL YADAV |
| [Knative – 跨 namespace 的事件链接](https://mentorship.lfx.linuxfoundation.org/project/eba6b385-1293-4192-b2b4-7da3afb74476) | Calum Murray, Pierangelo Di Pilato | Yijie Wang |
| [Konveyor – Move2Kube：产物操作的探索性方案](https://mentorship.lfx.linuxfoundation.org/project/f304369d-62eb-40e0-b52b-630276bf4000) | Akash Nayak, Harikrishnan Balagopal, Mehant Kammakomati | Shashank Sathola |
| [Kubearmor – 应用行为与 KubeArmor 状态的面板](https://mentorship.lfx.linuxfoundation.org/project/a604ba9c-565d-4e8c-aed2-dcd4ebedc85d) | Barun Acharya, Prashant Mishra, Rudraksh Pareek, Anurag Kumar | Hari sudarsan |
| [Kubearmor – KubeArmor 对 Kata Containers 的支持](https://mentorship.lfx.linuxfoundation.org/project/0ece2baf-071b-4155-b1e8-696fbe58e991) | Barun Acharya, Prashant Mishra, Rudraksh Pareek | RISHABH SONI |
| [Kubearmor – 利用 OCI Hooks 处理容器事件](https://mentorship.lfx.linuxfoundation.org/project/70f1ef34-7ddd-466d-a5bc-0f74e98c06f8) | Barun Acharya, Akshay Gaikwad, Rudraksh Pareek | Abdulrahman Elawady |
| [KubeEdge – 自动生成 KubeEdge API 文档](https://mentorship.lfx.linuxfoundation.org/project/b36e22c3-ff66-46b8-9422-510c86f1e3c3) | Shelley Bao, Fisher Xu | Lingyu Hou |
| [KubeEdge – 镜像预拉取特性增强](https://mentorship.lfx.linuxfoundation.org/project/267cdecd-8ab9-43ab-be0e-ccf70ae1c023) | Shelley Bao, Fisher Xu | 滟飘 韩 |
| [KubeEdge – Keadm 工具增强](https://mentorship.lfx.linuxfoundation.org/project/94e63e48-4b72-4135-b7ca-84687d6f731e) | Willard Hu, Shelley Bao | Ting Huang |
| [KubeEdge – 在 keink 中支持最新版本并运行演示](https://mentorship.lfx.linuxfoundation.org/project/198a9ab4-1f6b-4db5-8e0a-404486235089) | Fisher Xu, Hongbing Zhang | ZHIYUAN GAO |
| [Kyverno – 把 Kubernetes 最佳实践策略转换为 CEL](https://mentorship.lfx.linuxfoundation.org/project/521122b6-aed0-475d-93de-fb2cbfff85d2) | Anusha Hegde, Mariam Fahmy | Chandan DK |
| [Kyverno – 用 Kyverno 做 Envoy 授权](https://mentorship.lfx.linuxfoundation.org/project/5da34595-8dd2-4045-a77d-e86d4c64fbc3) | Charles-Edouard Brétéché, Anushka Mittal | Sanskar Gurdasani |
| [Kyverno – 验证多份镜像 attestation](https://mentorship.lfx.linuxfoundation.org/project/f1041093-65f3-4169-8c70-187a0f286aa4) | Vishal Choudhary, Shuting Zhao | D N Siva Sathyaseelan |
| [LitmusChaos – Chaos Center：多项目所有者与日志下载 API](https://mentorship.lfx.linuxfoundation.org/project/0b526c4c-a8ed-4a81-a3f1-1c6ebf328977) | Saranya Jena, Sahil Kumar, Hrishav Kumar | Aryan Bhokare |
| [LitmusChaos – 增强 litmusctl：增加 E2E 测试、探针 CRUD 命令与包管理器可用性](https://mentorship.lfx.linuxfoundation.org/project/48008595-14d2-4725-a0dc-15d441568bc2) | Vedant Shrotria, Sarthak Jain, Nagesh Bansal | Shivam Purohit |
| [LitmusChaos – 增强 Chaos Center：E2E 测试用例与 CVE 问题处置](https://mentorship.lfx.linuxfoundation.org/project/828a5410-6e18-49a8-986e-0ad2dd5ecfa2) | Namkyu Park, Shubham Chaudhary, Raj Babu Das | DHANUSH M R |
| [Meshery – 扩展用于仓库管理的 CLI 能力](https://mentorship.lfx.linuxfoundation.org/project/441ebbbd-8084-4e4c-b072-bc78112502ef) | Lee Calcote, Uzair Shaikh | Sanjay Kumar Mishra |
| [Meshery – 扩展与 Artifact Hub 的集成](https://mentorship.lfx.linuxfoundation.org/project/83c60c5f-3e79-4532-8ee6-1266e30d21e0) | Lee Calcote, Aabid Sofi | Umar Ali |
| [Meshery – UI 从 MUI v4 迁移到 MUI v5 与 Next.js 13](https://mentorship.lfx.linuxfoundation.org/project/9dc784dd-dbfb-4d60-81ce-4da95e0b48a0) | Lee Calcote, Antonette Caldwell | Rex Joshua Ibegbu |
| [OpenTelemetry – 每种语言一个日志桥接](https://mentorship.lfx.linuxfoundation.org/project/2d114b9d-015e-40f4-bdd7-9acbb836d84e) | Juraci Paixão Kröhling, Andrzej Stencel | Khushi Jain |
| [Prometheus – Client\_golang 的 CI/CD 改进](https://mentorship.lfx.linuxfoundation.org/project/8c1ba948-5237-4bae-9dd2-ee9580b5a018) | Arthur Sens, Kemal Akkoyun | Sachin Kumar Sahu |
| [Service Mesh Performance – 用 Nighthawk 做自适应负载控制](https://mentorship.lfx.linuxfoundation.org/project/98b9a7d7-4dd4-45aa-96f9-145e058efcee) | Lee Calcote, Xin Huang | Shivam Gupta |
| [Service Mesh Performance – 用 Nighthawk 做分布式负载测试](https://mentorship.lfx.linuxfoundation.org/project/bad94872-bd61-4960-915a-ea1945ddd15c) | Lee Calcote, Xin Huang | Mukesh Sharma |
| [Vitess – 提升单元测试覆盖率](https://mentorship.lfx.linuxfoundation.org/project/efed074b-3c68-4337-90ab-2a3f2d15c836) | Manan Gupta, Harshit Gangal | Noble Mittal |
| [Volcano – Volcano 支持 DRA 集成](https://mentorship.lfx.linuxfoundation.org/project/3c2d290a-6e93-4185-88f5-56736365fe85) | william wang, Xuzheng Chang | SUBHASISH BEHERA |
| [Volcano – Volcano 支持多集群 AI 工作负载调度](https://mentorship.lfx.linuxfoundation.org/project/132a4971-6969-4ca6-a695-783ece3ac768) | william wang, Xuzheng Chang | 仁天 周 |
| [WasmEdge – 把 Intel Extension for Transformers 集成为新的 WASI-NN 后端](https://mentorship.lfx.linuxfoundation.org/project/8b592388-6a17-4a8f-82e4-121131c217d0) | Hung-Ying Tai, Meng-Han Lee | Han-Wen Tsao |
| [WasmEdge – 把 MLX 集成为新的 WASI-NN 后端](https://mentorship.lfx.linuxfoundation.org/project/395d3659-e7c2-413f-8f95-42d079c9d0bc) | Hung-Ying Tai, Meng-Han Lee | Aryan Gupta |

---

## 总结

- **学员的产出是真代码，不是调研报告。** 从 Antrea 的安装前后连通性检查、Jaeger V2 的存储后端集成测试，到 Kyverno 的 CEL 策略迁移，每一项都落在具体仓库里，且多数已随版本发布。
- **eBPF 与运行时安全是本期最集中的方向。** Inspektor Gadget 两个项目（Uprobe/USDT 支持、镜像化 gadget 测试框架）、KubeArmor 三个项目（Kata Containers 支持、Grafana 行为面板、OCI Hooks 替代轮询），说明这两个项目正在补齐「从能观测到能验证」的基础设施。
- **两个「反直觉」的改动值得注意。** KubeArmor 把轮询容器运行时 socket 改成用 OCI Hooks 事件驱动，消除了容器启动到开始监控之间的时间差——这是安全性问题，不只是性能问题；Knative 新增 RBAC 动词 `knsubscribe`，把跨 namespace 订阅从「给权限」变成「给一个专用动词」，权限模型更细。
- **Knative 的贡献者体验研究是唯一非代码项目。** 它通过一对一访谈分析贡献者流失原因，指向的是社区治理层面的问题——这类工作往往被低估，但直接影响项目的长期健康度。
- **完整名单有 47 个项目、28 个上游项目。** 覆盖从 Antrea、Cilium、Istio、Jaeger 到 WasmEdge、Volcano、Vitess 的广泛范围，是寻找参与开源切入点的实用索引。
- **一句话概括**：这份名单的价值不在「谁结业了」，而在它展示了让云原生项目从可用变好用的那类具体工作。
