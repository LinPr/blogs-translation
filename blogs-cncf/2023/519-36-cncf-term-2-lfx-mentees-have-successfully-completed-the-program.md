# 36 位 CNCF 第二期 LFX 学员顺利完成计划！

> 原文标题：36 CNCF term 2 LFX mentees have successfully completed the program!
> 原文链接：https://www.cncf.io/blog/2023/09/12/36-cncf-term-2-lfx-mentees-have-successfully-completed-the-program/
> 发布日期：2023-09-12

---

## 核心要点

- **36 名**学员在 2023 年 6、7、8 三个月完成了 CNCF 项目的 LFX 导师计划，横跨 Graduated、Incubating、Sandbox 三个成熟度层级。
- 覆盖项目包括 **Armada、Cilium、CNCF Landscape、Jaeger、Knative、Kyverno、Meshery、Strimzi、Thanos、Notary、LitmusChaos、Kubescape、KubeArmor、ORAS、Vitess、WasmEdge、CoreDNS、Konveyor、Kuma、KubeVela、Service Mesh Performance** 等。
- 代表性成果带具体数字：Kyverno 学员给 `verifyImage` 加了 **Ristretto 缓存**，把单次校验从 **15 秒降到几微秒**；LitmusChaos 学员的改动随 `litmusctl` **0.23.0** 发布，兼容 LitmusChaos **3.0.0-beta9** 及以上。
- Jaeger 项目的课题是**把后端自身遥测从已弃用的 OpenTracing SDK 迁移到 OpenTelemetry API/SDK**——这在可观测性项目里是普遍且紧迫的技术债。
- 完整名单以表格形式给出：每行含项目课题（带 LFX 项目页链接）、导师姓名、学员姓名，共 **36 个**课题。
- 学员普遍反馈「导师制的影响不止于三个月」：多名学员表示计划结束后仍持续贡献，甚至打算转为 LFX Mentor 回馈社区。

## 导读

这是 CNCF 每期导师计划结束时的例行公报，但内容不只是祝贺名单。它把 36 个真实课题摊开来给你看：谁在给 Kyverno 做策略引擎的缓存优化、谁在把 Jaeger 的内部遥测迁到 OpenTelemetry、谁在给 Strimzi 写 MQTT 到 Kafka 的桥。这些课题的共同特征是「有明确交付物、有导师把关、能被合并进上游」——正是新手进入开源项目最缺的那一环。读这份名单的价值在于：如果你正想参与某个 CNCF 项目，它就是一份现成的「哪些项目在带人、带的是什么方向」的清单。

---

祝贺这 36 位实习生！他们在 6、7、8 三个月里与 CNCF 项目合作，现已从 LFX 计划毕业。

学员们在我们的 Graduated、Incubating 和 Sandbox 项目上都有机会参与，包括 Armada、Cilium、CNCF Landscape、Jaeger、Knative、Kyverno、Meshery，以及[更多更多](https://github.com/cncf/mentoring/tree/main/programs)项目！

关于顺利完成该计划的 CNCF 项目、导师与学员的更多细节，可见下文以及 [GitHub](https://github.com/cncf/mentoring)。

## 学员档案精选

### Strimzi

*我参与的项目是 MQTT-Kafka Bridge，它是一座桥，让你可以用 MQTT 协议向 Kafka topic 生产消息。它实现了 MQTT 与 Kafka topic 之间的单向通信与映射。有了这种映射，就能把基于 MQTT 的设备接入 Apache Kafka 集群，兼具互操作性与灵活性。*

**学员：** [António Pedro](https://www.linkedin.com/in/antoniopedro99l/)（[关于这次导师计划的个人博客](https://strimzi.io/blog/2023/08/25/my-lfx-mentorship-experience-with-the-cncf-strimzi-community/)）

**导师：** Paolo Patierno、Kyle Liberti

*「毫无疑问，导师是我这段导师之旅中最棒的部分。我视他们为 sensei，因为他们在塑造我对技术细节与开源文化的理解上起了关键作用。他们耐心回答我的问题、愿意带我穿越困难、鼓励我尝试不同路径，这些都无比珍贵。这种协作氛围并不限于我直接的导师——只要我去求助，Strimzi 社区总是随时提供见解与支持。当然，我很高兴即使在导师计划结束之后，我依然可以依靠我的导师和 Strimzi 社区。」*

### Kyverno

我在 LFX 导师计划中的旅程把我带到了几个令人兴奋的挑战面前：Sigstore Cosign 的更新、Kyverno CLI 的增强，以及优化 `verifyImage` 操作这个艰巨任务。后者是策略应用中的关键组件，它提出了一个独特的挑战——资源每次部署时，校验过程都会被重复执行，造成显著开销。我的解法？引入「`verifyImage` 缓存」这个改变游戏规则的概念。经过细致的基准测试，Ristretto 成为明确的赢家——一个快速、并发安全的缓存库，以对性能与正确性的坚定承诺著称。结果呢？惊人。原先要花 15 秒的操作，现在只需几微秒。这项优化不只是效率问题，它是在把 Kyverno 塑造成一台不可阻挡的策略引擎，重塑可能性的边界。

**学员：** [Amit Kumar](https://www.linkedin.com/in/amit3210/)（[关于这次导师计划的个人博客](https://medium.com/@amit9116260192/cncf-kyverno-sigstore-cosign-updates-d2ee9e05ce16)）

**导师：** Shuting Zhao、Vishal Choudhary

*「成为 LFX 导师计划的一员是梦想成真。虽然我第一次申请没被录取，但我把那次挫折当作动力，持续提升技能、积累有价值的经验。三个月里，我吸收了海量新知识，也在社区里建立了许多人脉，那里的每个人都极其支持我、对我的成长帮助巨大。LFX 是一个极其宝贵的平台，尤其对热爱云技术与 CNCF 的人而言。毫无疑问，这段导师经历是我人生旅程中具有转折意义的时刻。我要感谢 Linux 基金会和 CNCF 提供这样出色的计划。」*

### Knative

在边缘环境中启用 Serverless，把 Knative 移植到 Microshift，目标有两个：

1. 在 Microshift 中安装 Knative Serving。
2. 在 ARM 机器上运行 Microshift Serverless。

**学员：** [Naveenraj Muthuraj](https://twitter.com/naveenraj_m)（[关于这次导师计划的个人博客](https://naveenrajm7.github.io/devops/opensource-icebreaker/)）

**导师：** Reto Lehmann、Stavros Kontopoulos

*「一开始我对开源社区完全陌生，如今我已经成长为一个熟悉的朋友。感谢 LFX 导师计划。这是一段非常充实的经历，更重要的是，它给了我成功穿行开源生态的技能。因此，我打算继续为 Knative 项目做贡献，并有可能接续这个循环，作为 LFX 导师回馈社区。」*

### kubescape

我的项目是为 Kubescape 开发一个新的镜像漏洞修补命令。Kubescape 已经支持扫描镜像漏洞。我的任务是开发一个新命令来自动修补这些镜像漏洞，从而实现漏洞修复的自动化。

**学员：** [Anubhav Gupta](https://twitter.com/anubhavstwt)（[关于这次导师计划的个人博客](https://anubhav-gupta.hashnode.dev/lfx-mentorship)）

**导师：** Craig Box

*「在 LFX 导师计划中，特别是在 CNCF 的 Kubescape 项目里，我经历了一次不可思议的学习，它深刻地丰富了我的技能与知识。从走过选拔流程到深入我领到任务的核心，这个计划被证明是一次沉浸式的成长机会。值得一提的是，我在处理镜像漏洞、掌握 CVE、理解 SBOM 方面的专业能力都得到了扩展——而在参加计划之前，我对这个知识领域一无所知。计划的结构迫使我走出舒适区，深入 copacetic 和 grype 这类项目，培养出的适应力让我能够为多种不同的工作做出贡献。与导师和同期学员协作，不只磨练了我的技术能力，也培养出友谊与相互支持的氛围。为付出提供的津贴是一份受欢迎的认可，但真正的回报在于那些无价的经历与技能。最终，LFX 导师计划以其整体的方式，成为一个促进个人与职业成长的转型平台，让人深刻理解开源贡献与社区参与。」*

### Thanos

Thanos 是一个开源项目，为分布式系统提供可扩展的监控与可观测性方案。它扩展了 Prometheus 监控系统的能力——Prometheus 是用于采集和分析时间序列数据的主流工具——并为长期存储、可扩展性以及监控数据的全局视图提供了额外功能。

**学员：** [Nishchay Veer](https://twitter.com/nishchay_veer)（[关于这次导师计划的个人博客](https://nishnit.hashnode.dev/my-experience-as-an-lfx-mentee-on-the-cncf-thanos-project)）

**导师：** Saswata Mukherjee、Giedrius Statkevičius、Pradyumna Krishna

*「我在 LFX 导师计划的经历真正具有转型意义。在导师的专家级指导下，我对复杂技术概念有了深刻理解，并在真实环境中磨练了技能。这个计划不仅提供了关于开源社区的宝贵洞见，也培养了协作意识。导师分享的支持与知识推动了我的成长，如今我有了新的信心，能够为该领域做出有意义的贡献。LFX 导师计划是我职业旅程的催化剂，我深深感激这次机会。」*

### Notary

我的项目专注于为 Notary 文档开发内容，并撰写博客文章来向用户介绍 Notary 的使用场景。主要目标是编写带端到端场景的用户指南、贡献指南和开发者指南，确保新开发者能轻松上手并开始为 Notary 的子项目做贡献。我接到的任务是建立新的文档目录结构，并为 Notation v1.0.0 新版本更新文档。

**学员：** [Roseline Bassey](https://twitter.com/Hello_Roseline)（[关于这次导师计划的个人博客](https://docs.google.com/document/d/1lFZqmKQw2tbqnJdmboQrjqYJSuP2yYVXp7wjUrHu4XA/edit?usp=sharing)）

**导师：** Yi Zha

*「参与 LFX 导师计划对我来说是一次真正有回报的经历。通过这个计划，我有机会为 Notary 项目的文档做贡献，并从经验丰富的专业人士那里获得指导。这段经历不仅加深了我的技术能力，也通过与导师和开源社区的互动磨练了我的沟通与协作能力。这个计划提供了个人成长的平台，让我能为一个真实项目做出有意义的贡献。」*

### LitmusChaos

在我的 LFX 导师计划项目里，我为 LitmusChaos 生态做出了贡献——这是提升云原生应用可靠性的关键工具。以下是关键组件与我的贡献：

1. Chaos-Exporter：为 Chaos-Exporter 补充了单元测试用例。该组件负责监控并导出混沌实验的指标，这些测试保证了它的可靠性与有效性。
2. Chaos-Operator：升级了 Chaos-Operator 中的 Operator SDK。该组件是管理 Kubernetes 集群中混沌实验生命周期的核心，这次升级不仅增强了 Chaos-Operator 本身，也保证了与其他 LitmusChaos 仓库的兼容性。
3. Litmusctl：参与升级 LitmusCtl，这是一个简化混沌实验编排的命令行工具。这次更新让 LitmusCtl 兼容最新的 LitmusChaos 版本，具体是 3.0.0-beta9 或更高。这些更新尤其重要，因为新版本涉及重新设计，chaos-center 也被彻底改造。这些更新最终促成了 LitmusCtl 0.23.0 版本的发布。

**学员：** [Nagesh Bansal](https://www.linkedin.com/in/nagesh-bansal/)（[关于这次导师计划的个人博客](https://dev.to/nageshbansal/discovering-chaos-my-lfx-mentorship-with-litmuschaos-1e32)）

**导师：** Shubham Chaudhary、Saranya Jena、Sarthak Jain、Vansh Bhatia

*「我在 LitmusChaos 的 LFX 导师计划旅程是一次不可思议的学习经历。在此之前，我对它了解有限，但在计划期间，我有机会深入探索 LitmusChaos，理解它如何为 Kubernetes 环境中云应用的健壮性做出贡献。我积极参与了多个 LitmusChaos 项目，通过动手实践学习，并深入理解了在 Kubernetes 环境下做混沌工程所面临的挑战。我的进步很大程度归功于支持我的导师们，他们帮我穿越复杂挑战、提升编码能力。我们的每周会议对于让他们了解我的进展、讨论想法、解决障碍至关重要。现在，我对 LitmusChaos 的理解有了信心，也渴望继续贡献并为大家改进它。」*

### Jaeger

历史上，Jaeger 后端用 OpenTracing API 加上 Jaeger 自己的 Go SDK `jaeger-client-go` 来为自己的内部组件做分布式追踪插桩。由于 Jaeger 的 SDK 已被弃用，需要把 Jaeger 后端升级为直接使用 OpenTelemetry 的 tracing API 与 SDK。

**学员：** [Afzal Ansari](https://twitter.com/AfzalShams1)（[关于这次导师计划的个人博客](https://dev.to/afzal442/my-experience-as-an-lfx-mentee-for-jaeger-project-5fpo)）

**导师：** Yuri Shkuro、Albert Teoh

*「导师计划对我来说是一次很棒的经历。我学到了很多新东西，无论是云原生概念、可观测性，还是通过代码调试。最棒的是，我能得到一对一的辅导，去做生产级别的工作。」*

> 💡 **译注**：为什么「Jaeger 把自己的遥测迁到 OpenTelemetry」值得单列为一个课题？因为可观测性系统自身也是软件，也需要被观测——它内部的 span 用来回答「查询为什么慢、collector 为什么丢数据」。而 Jaeger 早期用自己的 `jaeger-client-go`，这个 SDK 随 OpenTracing 一起被弃用后，后端就卡在一个不再维护的依赖上。迁到 OTel SDK 不只是换库，还要把内部 span 的语义约定（属性名、层级）对齐新标准，否则原有的自监控面板会全部失效。

## 以下是全部成功结项的项目：

| 项目 | 导师 | 学员 |
| --- | --- | --- |
| [**Armada: Build interfaces around Postgres for Armada**](https://mentorship.lfx.linuxfoundation.org/project/73d90321-62b3-498e-bf37-d899ec99df9e) | **Geoffrey Wilson, Kevin Hannon** | **El Mehdi Rami** |
| [**Cilium: Tetragon Implement a Kubernetes operator to maintain pod IP to pod metadata mapping**](https://mentorship.lfx.linuxfoundation.org/project/659fe584-68e6-46bf-bd13-12653ef60268) | **Kornilios Kourtis, Michi Mutsuzaki** | **prateek singh** |
| [**CNCF Landscape: UX / UI Improvements II**](https://mentorship.lfx.linuxfoundation.org/project/c45cc842-278f-4663-9ff4-deecc3fc040d) | **Andrea Velázquez, Nate W., Chris Aniszczyk** | **Avantika Jain** |
| [**CoreDNS: Add DNS-over-QUIC (DoQ) and/or DNS-over-HTTP/3 (DoH3) support**](https://mentorship.lfx.linuxfoundation.org/project/dd10bf62-53d1-4a96-bea2-65bbb78bd10e) | **Yong Tang, Chris O'Haver** | **João Henri Carrenho Rocha** |
| [**Jaeger: Implement Critical Path analysis**](https://mentorship.lfx.linuxfoundation.org/project/0fc6c44b-5ddf-467f-8016-72cc35b4e3ff) | **Yuri Shkuro, Yash Sharma** | **GLVS Kiriti** |
| [**Jaeger: Upgrade Jaeger's internal telemetry to OpenTelemetry**](https://mentorship.lfx.linuxfoundation.org/project/b8009398-1252-4f63-82fe-363846ccc11d) | **Yuri Shkuro, Albert Teoh** | **Afzal Ansari** |
| [**Knative: Porting Knative Serving to Microshift**](https://mentorship.lfx.linuxfoundation.org/project/830eb064-cf8a-4a8e-bba3-97d429a6ca79) | **Reto Lehmann, Stavros Kontopoulos** | **Naveenraj Muthuraj** |
| [**Konveyor: Add Integration test suite and components testing to Konveyor**](https://mentorship.lfx.linuxfoundation.org/project/78852896-9785-4156-bb9b-bc3c5cb6ed17) | **Marek Aufart, David Zager** | **Yash Khare** |
| [**KubeArmor: Manage KubeArmor policies using OCI registry and use OCI hooks for container events**](https://mentorship.lfx.linuxfoundation.org/project/08d245cb-001f-4292-90eb-e8895189c77a) | **Anurag Kumar, Barun Acharya, Ankur Kothiwal** | **Akshay Gaikwad** |
| [**Kubescape: Prometheus exporter for image vulnerabilities**](https://mentorship.lfx.linuxfoundation.org/project/8c701687-7cde-42fc-8195-08d35fdb5ee8) | **Ben Hirschberg, Craig Box, David Wertenteil** | **Yash Raj Singh** |
| [**Kubescape: Store Kubescape configuration scan results as CRs**](https://mentorship.lfx.linuxfoundation.org/project/1a6a7aaf-7436-431b-9131-9422e4b2fb71) | **Ben Hirschberg, Craig Box, David Wertenteil** | **Tejas Jamdade** |
| [**Kubescape: Vulnerability-based Dockerfile generator**](https://mentorship.lfx.linuxfoundation.org/project/fbaf3d52-77ee-469c-8eb4-3e0378896159) | **Ben Hirschberg, Craig Box, David Wertenteil** | **Anubhav Gupta** |
| [**Kubevela: Auto-generate the TypeScript and Java languages API SDK**](https://mentorship.lfx.linuxfoundation.org/project/b97b2f2d-4dbd-45f5-9121-0e865aa6dfd9) | **Qiao Zhongpei, Yin Da** | **Zuoning Zhang** |
| [**KubeVela: Expand multiple database drivers for the API server**](https://mentorship.lfx.linuxfoundation.org/project/21c95d53-dd75-4a2f-a8fd-92374c54940d) | **Qiao Zhongpei, Zeng Qingguo** | **Neeraj Gartia** |
| [**Kyverno: Cleanup Policies, Phase 2**](https://mentorship.lfx.linuxfoundation.org/project/4689c5fa-165e-4015-ad21-951d9babcb7e) | **Charles-Edouard Brétéché** | **Ved Ratan** |
| [**Kyverno: Kuttl tests for the Kyverno policy library**](https://mentorship.lfx.linuxfoundation.org/project/85ebe560-e9ee-42fe-9dff-f8dc6a11ef27) | **Chip Zoller** | **Alok N** |
| [**Kyverno: Sigstore Cosign Updates**](https://mentorship.lfx.linuxfoundation.org/project/cabb007c-5669-4b16-8778-36d995a71591) | **Shuting Zhao, Vishal Choudhary** | **Amit Kumar** |
| [**Kyverno: ValidatingAdmissionPolicy support, Phase 2**](https://mentorship.lfx.linuxfoundation.org/project/e4be265d-fa05-46b7-8fad-2585b6a76082) | **Jim Bugwadia, Mariam Fahmy** | **SANCHITA MISHRA** |
| [**LitmusChaos: Enhance/improve chaos center code base and redesign chaos workflow apis**](https://mentorship.lfx.linuxfoundation.org/project/983193ea-9cca-405f-baa5-e6ade4df1ba2) | **Amit Kumar Das, Arkajyoti Mukherjee** | **Soham Ratnaparkhi** |
| [**LitmusChaos: Enhance/Upgrade chaos operator and chaos exporter module**](https://mentorship.lfx.linuxfoundation.org/project/bd6e875a-a64c-4405-af1c-677d8c45014b) | **Shubham Chaudhary, Vansh Bhatia** | **Nageshbansal Nageshbansal** |
| [**Meshery: Adopt OCI as the packaging and distribution format for Meshery MeshModels**](https://mentorship.lfx.linuxfoundation.org/project/26377c30-9ffd-41e3-bfea-839bf126f8f6) | **Lee Calcote** | **Aarush Singh** |
| [**Meshery: Meshery UI Permissions Framework**](https://mentorship.lfx.linuxfoundation.org/project/f4a9804f-2e46-42a4-b2ae-ad3ea7b29734) | **Lee Calcote, Abhishek Kumar** | **Usman Siddique** |
| [**Meshery: OCI compatible Kubernetes ontology**](https://mentorship.lfx.linuxfoundation.org/project/bb8ddf84-31d7-4a89-9e4b-e6aa9601c0db) | **Lee Calcote** | **Jamie Plubell** |
| [**Meshery: OPA policy evaluation in-browser using WebAssembly and Rego**](https://mentorship.lfx.linuxfoundation.org/project/005db8db-7efe-4433-9605-91d14174c72c) | **Lee Calcote, Abhishek Kumar** | **Mohd. Hamza Shaikh** |
| [**Notary: Design and implement the new Notary website**](https://mentorship.lfx.linuxfoundation.org/project/06774504-da91-469e-89f9-14fb18b6e0d8) | **Feynman Zhou** | **Sanjay Kumar** |
| [**Notary: Develop content for Notary documentation and blogs**](https://mentorship.lfx.linuxfoundation.org/project/007ca3e9-c121-4428-8e63-57bc0418e98a) | **Yi Zha** | **Roseline Bassey** |
| [**ORAS: Design and implement Artifact Explore web portal**](https://mentorship.lfx.linuxfoundation.org/project/9749bc0a-04c9-498d-a16c-e66c0930e819) | **Feynman Zhou, Billy Zha** | **Vasu Devrani** |
| [**ORAS: Refactor the ORAS documentation structure and write new user guides**](https://mentorship.lfx.linuxfoundation.org/project/2314fcc1-f09b-4dab-90fb-d0ef092b6c0e) | **Terry Howe, Asmit Malakannawar, Feynman Zhou** | **Deepesha Burse** |
| [**Service Mesh Performance: Service Mesh Performance IDE Plugin**](https://mentorship.lfx.linuxfoundation.org/project/4735d0fa-229f-43e7-9415-dff9220bf687) | **Lee Calcote, Xin Huang** | **Ashok Chadha** |
| [**Strimzi: Proof of Concept of an MQTT to Apache Kafka bridge for producing messages**](https://mentorship.lfx.linuxfoundation.org/project/8d301adf-94d8-4e5d-821d-f904ed15c3f9) | **Paolo Patierno, Kyle Liberti** | **Antonio Pedro** |
| [**Thanos: Continuation of add query observability for the new engine**](https://mentorship.lfx.linuxfoundation.org/project/1953e512-fa8c-4f0e-9b24-0e6c81a7cd39) | **Saswata Mukherjee, Giedrius Statkevičius** | **Nishchay Veer** |
| [**Vitess: Rework the frontend UI of Vitess' benchmarking tools**](https://mentorship.lfx.linuxfoundation.org/project/8299d27a-9e36-4de6-abbc-c9282634ee03) | **Florent Poinsard, Rohit Nayak** | **Camille Metard** |
| [**WasmEdge: A stream log processing framework for WasmEdge**](https://mentorship.lfx.linuxfoundation.org/project/55c226fe-d119-4b2c-aba0-e7415867f6e5) | **Michael Yuan** | **TIANYU CHEN** |
| [**WasmEdge: Serialization Completion**](https://mentorship.lfx.linuxfoundation.org/project/4a8a4f26-0ca9-4517-8cce-582c92092e33) | **Yi-Ying He, Hung-Ying Tai** | **龙 顾** |
| [**WasmEdge: Support Tensorflow and PyTorch in WasmEdge's Python runtime**](https://mentorship.lfx.linuxfoundation.org/project/884ff3f2-3ea3-4010-8928-ca27bbae219a) | **Michael Yuan, Asen Alexandrov** | **Eshaan Agarwal** |
| [**WasmEdge: zlib Plugin Support**](https://mentorship.lfx.linuxfoundation.org/project/74cecdf7-e886-4830-8bb0-7814f0d1aa2d) | **Yi-Ying He, Hung-Ying Tai** | **Saikat Dey** |

---

## 总结

- **这一期的关键词是「性能与迁移」**：Kyverno 的缓存优化把 `verifyImage` 从 15 秒压到微秒级，Jaeger 把内部遥测从 OpenTracing 迁到 OpenTelemetry，Thanos 继续为新查询引擎补可观测性——三个课题都在解决「系统跑起来之后才暴露的问题」。
- **课题粒度小到可以被一个新人完成**：加单元测试、加一个 CLI 子命令、写一组文档目录，这些都不是重构级任务，但都有明确的上游交付物（发版、合并、发布博客）。
- **成熟度不同，可参与的层次不同**：Graduated 项目（Kubernetes、Cilium、Prometheus、Jaeger）的课题偏内部演进；Sandbox 项目（WasmEdge、Meshery、Konveyor、KubeArmor）的课题更偏功能补全，新人有更大发挥空间。
- **文档与测试也是有效贡献**：Notary 的两个课题都是纯文档/门户建设，LitmusChaos 的第一项任务是补单元测试——它们在评审上比功能开发更快，适合作为第一个 PR。
- **导师人数与课题复杂度相关**：Kubescape、Kyverno、WasmEdge 这类课题常配 2–3 位导师，说明任务跨组件；单导师课题通常边界清晰。
- **计划的真实产出是「留下的人」**：多名学员明确表示毕业后继续贡献、甚至准备转为 Mentor，这比 36 这个数字更能说明计划的效果。
