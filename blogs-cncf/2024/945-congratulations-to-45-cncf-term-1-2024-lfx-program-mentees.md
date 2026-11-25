# 祝贺 45 位 CNCF 2024 第二期 LFX 项目学员顺利结业！

> 原文标题：Congratulations to 45 CNCF Term 2 2024 LFX Program mentees!
> 原文链接：https://www.cncf.io/blog/2024/09/27/congratulations-to-45-cncf-term-1-2024-lfx-program-mentees/
> 发布日期：2024-09-27
> 原文作者：Nate Waddington

---

## 核心要点

- 45 名学员完成了 CNCF 在 LFX Mentorship 计划中的 2024 年第二期导师项目，覆盖 Graduated、Incubating、Sandbox 各阶段项目以及 TAG。
- 参与项目包括 Harbor、Jaeger、Kubescape、KubeEdge、Kubernetes、Meshery、TAG Network、Vitess、TUF、Thanos、KWOK、KCL、Knative、Prometheus、Crossplane、LitmusChaos、KubeArmor、Kubespray、OpenKruise、Karmada、WasmEdge、in-toto、Copa、ko、Kuma 等。
- 成果是可量化的：Crossplane 的 `beta validate` 命令未缓存执行时间从 50–60 秒降到 10–20 秒，缓存命中场景从 2–3 秒降到 500–800 毫秒。
- 单个项目常配 1–3 名 mentor，Jaeger 的三个方向（Kafka 架构、可观测性与健康检查、V2 统一遥测容器）由同一组 mentor 并行带教。
- 完整名单与项目链接以表格形式列出，便于按项目检索。

## 导读

每期 LFX 结业名单其实是一份「云原生生态当下在补哪些洞」的侧面地图。这一期 45 人分布很散：既有 Prometheus Remote Write 2.0 的压测工具扩展、Jaeger V2 的 Kafka 集成，也有 KWOK 的测试用例、Harbor Satellite、Kubescape 的 Backstage 插件。文章主体是逐项目的成果简介加学员感言，最后附完整名单表格。读它最实用的方式是当作贡献入口清单——想给某个项目贡献又不知从哪下手，这里每条都写着「上一个人做了什么、mentor 是谁」。

---

我们非常高兴地宣布，45 位参与 LFX 计划的 CNCF 学员已成功完成他们的导师项目。

Graduated、Incubating、Sandbox 各阶段的项目以及 TAG（Technical Advisory Group，技术咨询组）都参与其中，为学员提供了在开源与云原生生态中极为宝贵的实战经验。参与的项目包括 Harbor、Jaeger、Kubescape、KubeEdge、Kubernetes、Meshery、TAG Network、Vitess、TUF、Thanos 等等！

关于成功完成该计划的 CNCF 项目、mentor 与学员的更多细节，见下文以及 [GitHub](https://github.com/cncf/mentoring)。

> 💡 **译注**：LFX Mentorship（前身是 CommunityBridge）是 Linux Foundation 面向开源项目的带薪导师制项目，按「term」分批招募，每个 term 约 3 个月。它是先由项目维护者提交任务提案、再由学员申请的双向匹配机制——所以文中的项目清单本质上就是各项目公开的「待办事项」。这也是为什么结业文章的实用读法不是看谁拿了证书，而是看各个项目当前最缺什么样的贡献。

## 学员风采

### KWOK

KWOK 是 Kubernetes 的子项目；人们常把这类子项目称为 Kubernetes 特别兴趣组（SIG）项目。它允许开发者用极少的资源模拟出包含数百个节点与 Pod 的大规模集群。它使用真实的 Kubernetes 组件，但不需要 Kubelet 即可运行。

**学员**：[Charles Uneze](https://x.com/network_charles)（[个人博客](https://dev.to/charlesuneze/my-experience-working-on-the-kwok-project-as-an-lfx-mentee-8n2)：导师项目经历）

**Mentor**：Zhenghao Zhu 和 Shiming Zhang

*「LFX Mentorship 计划拓宽了我对 Kubernetes 的理解，也让我看到其他云原生项目是如何用 KWOK 这样的项目来测试 Kubernetes 控制面、或它们自己的自定义控制面的。在学 CKA 知识点的时候，我只知道 Kubernetes 控制面的存在。我还学会了如何用 Git 进行主动协作。我想鼓励那些希望进入云原生行业的人，借助 LFX Mentorship 计划获取实战经验，你不会后悔的。」*

+++

### NCF Jaeger，一个分布式追踪平台

增强 Jaeger V2 中的 Kafka 集成——Jaeger 是领先的分布式追踪平台。

**学员**：[Harshith Mente](https://www.linkedin.com/in/harshith-mente/?originalSubdomain=in)（[个人博客](https://medium.com/@menteharshith/a-kafka-fueled-journey-my-lfx-mentorship-experience-with-jaeger-633152397b4d)：导师项目经历）

**Mentor**：Yuri Shkuro、Jonah Kowall 和 Yash Sharma

*「我在 LFX Mentorship 计划的经历收获极大，也极具转变性。能与 Jaeger 社区一起做真实世界的项目，不仅扩展了我的技术能力，也加深了我对开源协作的理解。来自 Yuri Shkuro、Jonah Kowall 和 Yash Sharma 这些业界专家的指导弥足珍贵，他们给出的建议和洞见极大提升了我的学习旅程。这个计划让我有信心去应对复杂的挑战，也给了我继续为开源生态贡献的动力。我对这段经历深怀感激，期待在未来的工作中用上所学的知识。」*

+++

### CNCF – Jaeger 项目

为 Jaeger 的 V1 与 V2 组件实现统一的遥测容器。

**学员**：[Saransh Shankar](https://www.linkedin.com/in/saransh-shankar-93ab65223/)（[个人博客](https://medium.com/@saransh.shankar/my-journey-as-an-lfx-mentee-with-cncf-jaeger-b001f136ca0b)：导师项目经历）

**Mentor**：Yuri Shkuro、Jonah Kowall 和 Yash Sharma

*「我从 mentor Yuri Shkuro 和 Jaeger 社区得到的指导是无价的。他们总是随时准备帮忙，给出反馈、分享自己在这个领域的丰富知识。这种协作氛围不仅促进了我的学习，也提升了我作为开发者的信心。我学到了编码、调试以及在分布式团队中协作的最佳实践，这些对在 DevOps 与开源开发领域取得成功的职业生涯都至关重要。」*

+++

### Meshery

通过为 Meshery design 实现版本管理，增强 Meshery 的设计能力。

**学员**：[Saurabh Kumar Singh](https://x.com/Saurabh_1203)（[个人博客](https://docs.google.com/document/d/1jNIn5hP1qvMPLlo49UsqzV-wch-MrOw5BAazBI5JHGo/edit?usp=sharing)：导师项目经历）

**Mentor**：Lee Calcote 和 Uzair Shaikh

*「我在 LFX Mentorship 计划的经历收获极大，让我对云原生生态与工具获得了宝贵的接触机会。通过这次导师项目，我得以培养并提升一系列对软件行业职业发展至关重要的技术能力。在 Meshery 这类真实项目上的动手经验极大增强了我的信心，也为我未来的职业机会做好了准备。此外，计划提供的津贴是很大的支持，进一步激励我以更大的决心追求自己的职业目标。总的来说，LFX Mentorship 计划是我职业发展中一个关键的经历。」*

+++

### KCL

该项目旨在为 tree-sitter-kcl 支持更多 IDE 特性，补全 KCL 的完整语法，使解析器能通过所有集成测试。主要目标是把 KCL 文档中出现的所有语法都补齐，从而在实际使用中提升开发者生产力，并通过大量测试用例与健壮的错误处理来提升代码质量。

**学员**：[Korada Vishal](https://twitter.com/VishalK91_4)（[个人博客](https://vishalk91-4.hashnode.dev/my-lfx-mentorship-journey-cncf-kcl)：导师项目经历）

**Mentor**：Zheng Zhang 和 Zong Zhe

*「我的 mentor 和 KCL 项目都非常好。我一直希望参与能学到很多新兴技术的项目，而通过做相关的小项目，我确实学到了 web3、Rust 和 KCL。结业后我会继续为 KCL-lang 做贡献。」*

+++

### Prometheus

Prometheus 有一个「Remote Write」特性，可以将它采集的指标发送到其他时序数据库。在 Remote Write 2.0 中，实现与线格式（wire format）会有显著变化以提升传输效率。我的任务是扩展 Prometheus 的压测工具 Prombench 以支持这一新特性。

**学员**：[Moeka Mishima](https://x.com/yomek33)（[个人博客](https://medium.com/@yomek33/my-experience-as-an-lfx-mentee-for-the-prometheus-project-271af9b089e1)：导师项目经历）

**Mentor**：Jesús Vázquez 和 Callum Styan

*「LFX Mentorship 计划对我而言是一个重要的里程碑。能为 Prometheus 这样一个关键的开源项目做贡献、并掌握新技能，对我的职业发展是极大的推动。我打算继续在这个项目上投入，并用所学与更多开发者协作，为开源社区的成长做贡献。」*

*+++*

### Litmus

**学员**：[Dahyeon Kang](https://www.linkedin.com/in/dusdjhyeon/)（[个人博客](https://medium.com/@dusdjhyeon/lfx-mentorship-where-to-start-to-become-a-good-opensource-contributor-8497057820be)：导师项目经历）

**Mentor**：Vedant Shrotria、Sayan Mondal 和 Raj Babu Das

*「我从 LFX Mentorship 中收获很多，不只是开源方面，还有英语、沟通能力（比如表达自己的观点）以及有意义的贡献。这段经历会在我未来的技术和职业成长中帮到我。」*

*+++*

### CNCF KubeEdge

为 KubeEdge 增强并改进测试覆盖率，为项目新增单元测试与端到端测试。我还把测试从标准库迁移到了新的断言库，并为 KubeEdge 的多个版本撰写了博客。

**学员**：[Shubham Singh](https://twitter.com/1SHUBHAM7)（个人博客：导师项目经历）

**Mentor**：Fisher Xu 和 Shelley Bao

*「这 3 个月的 LFX 导师项目是我在技术领域最好的学习经历之一。这 3 个月里，我探索了如何使用 KubeEdge，与 mentor 一起提升项目的测试覆盖率，也为文档做了贡献。我真的很感激能在一个新兴的 CNCF 项目上工作，而且 mentor 是这么有经验的工程师。与这样优秀的工程师紧密合作，让我对云原生应用开发、测试以及更多东西有了很多认识。感谢 Linux Foundation 举办这样出色的开源计划并多年持续举办。我强烈建议，如果你是学生、或者对 FOSS 感兴趣，至少去申请一下 LFX——光是申请过程和贡献本身就能教你很多 FOSS 开发的东西。」*

*+++*

### Kubespray

添加新特性（如安装 Gateway API）、修复 CI 问题（如 CentOS 7 EOL）、更新应用版本（包括 OpenStack Cloud Controller Manager 和 Cert Manager）。

**学员**：[ChengHao Yang](https://yangjerry.tw/)（[个人博客](https://blog.yangjerry.tw/lfx-mentorship-kubespray-en/)：导师项目经历）

**Mentor**：Kai Yan 和 Mohamed Zaian

*「参与 LFX Mentorship 计划为我带来了宝贵的成长机会。首先，我要感谢我的 mentor Kai Yan 和 Mohamed Zaian，以及其他维护者如 Antoine Legrand，他们给了我自由探索自己想法的空间，并在恰当的时机给出如何修复不同分支 CI 的指导。能与开源社区里这样的专家协作是极大的荣幸。除了获得动手经验，我还拓宽了技术视野，对未来的职业规划也更有信心。虽然这次导师项目 已经结束，但我的贡献不会停在这里。未来我会继续投入精力维护 Kubespray。」*

*+++*

### Litmus

为 Litmus 3.x 集成升级代理（upgrading agent），简化 Chaoscenter 的升级流程，不再需要重新全新安装。该特性保证了版本之间的平滑过渡，在面临较大变更时尤其有用。

**学员**：[Kartikay](https://x.com/KartikaySaxena4)（[个人博客](https://docs.google.com/document/d/1hDSGDcPTZJ37_riID2_8w5swHwCyBtktgHSHp7K0cJo/edit)：导师项目经历）

**Mentor**：Sarthak Jain 和 Saranya Jena

*「LFX Mentorship 是一段令人惊喜、具有转变意义的旅程，它让我掌握了更好的行业实践，也帮助我成长为一名自信的开源贡献者。这次导师项目 还让我在参与大规模代码库贡献的同时，与有经验的开发者一起学习和成长，尤其提升了我在 Golang 方面的技术能力。非常感谢这个计划！」*

*+++*

### KubeArmor

该项目旨在改进 KubeArmor 的系统测试覆盖率，并为各种模式下的宿主机保护补充测试。这些测试使用 Ginkgo 框架编写，并通过 GitHub workflow 自动化执行。

学员：[Navin Chandra](https://www.linkedin.com/in/navin-chandra-b610b2144/)（[个人博客](https://medium.com/@navinchandra772/my-lfx-journey-with-kubearmor-improving-system-test-coverage-and-practices-8a32642bf309)：导师项目经历）

Mentor：Barun Acharya 和 Rudraksh Pareek

*「LFX Mentorship 计划对我的职业发展影响很大。从学习 eBPF、LSM 这类运行时安全的新概念，到提升我原有的 golang、GitHub Actions 和 Kubernetes 技能，对我来说都是极好的学习经历。」*

*+++*

### Knative

改进 Knative Eventing 新用户的上手体验。项目结合用户调研、问卷与深度访谈，识别出用户在第一次接触 Knative Eventing 时面临的关键痛点。

**学员**：[Firat Bezir](https://www.linkedin.com/in/firatbezir/)（[个人博客](https://medium.com/@fbezir/my-lfx-mentorship-journey-improving-knative-eventing-onboarding-cc9502014fce)：导师项目经历）

**Mentor**：Leo Li 和 Mariana Mejia

*「LFX Mentorship 计划是一段收获极大的经历，让我有机会参与真实世界的开源项目，同时向行业专家学习。整个导师项目期间，我在 Knative Eventing 上获得了动手经验，加深了对事件驱动架构的理解，也提升了用户研究和文档撰写能力。mentor 与更广泛社区营造出的支持性协作氛围，让这段旅程既有教育意义又令人愉快。这段经历不仅强化了我的技术能力，也增强了我在开源生态中做贡献的信心。我很感激有机会为 CNCF 做贡献，并期待未来继续贡献。」*

*+++*

### Vitess

Arewefastyet 是 Vitess 的基准测试系统。

**学员**：[Jad Chahed](https://www.linkedin.com/in/jad-chahed/)（[个人博客](https://vitess.io/blog/2024-09-06-lfx-mentorship-journey/)：导师项目经历）

**Mentor**：Florent Poinsard

*「难以置信的经历！」*

*+++*

### Crossplane

改善 Crossplane 用户的开发者体验。我们使用并分析了开发者正在使用的工具链，以便造出更好的体验。我的重点主要在 `beta validate` 命令上。我们为该命令加入了非常重要且实用的特性，并提升了它的整体性能。这次导师项目 之后，`beta validate` 的执行时间从 50–60 秒（未缓存）降到 10–20 秒（未缓存），从 2–3 秒（缓存）降到 500–800 毫秒（缓存）。我们还为工具增加了未知字段校验等特性。

**学员**：[Mehmet Enes](https://x.com/enesonus)（[个人博客](https://docs.google.com/document/d/174tA2fveNQdHDzPmnDtsK0LPLOLSIS3SxiwHnd-OyBw/edit?usp=sharing)：导师项目经历）

**Mentor**：Jared Watts 和 Ezgi Demireal

*「我想感谢我的 mentor 在整段导师项目中的友善与帮助。这次导师项目是我自我驱动与高质量技术洞见的重要来源。有几次我真的很迷茫，会想『我连这些东西怎么运作都不懂，怎么可能做出贡献？？』但 mentor 的指导让我在 golang 和 Crossplane 上学到了非常多。在很短时间内，我学会了把软件当作一种用户体验来审视，我觉得这大大改善了我对软件开发的看法。我与 Crossplane 社区的总体体验非常好，而这次导师项目让它变得完美，非常感谢一切！」*

### 结业学员完整名单

|  |  |  |
| --- | --- | --- |
| **Mentoring 项目** | **Mentor** | **学员** |
| [CNCF – WasmEdge: Finetune LLM models for Rust coding assistance](https://mentorship.lfx.linuxfoundation.org/project/d52d172e-598d-4817-be97-3338d5b96432) | [Michael Yuan](https://github.com/juntao)、[Hung-Ying Tai](https://github.com/hydai) | Akshat Shrivastava |
| [CNCF – KCL: KCL Package Management Dependencies Sparse Checkout](https://mentorship.lfx.linuxfoundation.org/project/09391266-0de5-426b-9e11-ceb4c28202ef) | [Zhe Zong](https://github.com/zong-zhe)、[Pengfei Xu](https://github.com/Peefy) | Asish Kumar |
| [CNCF – Harbor: Harbor CLI](https://mentorship.lfx.linuxfoundation.org/project/a8a71ad1-4a1b-422e-9928-01c153ac2daf) | [Vadim Bauer](https://github.com/vad1mo)、[Yan Wang](https://github.com/wy65701436)、[Orlin Vasilev](https://github.com/OrlinVasilev) | Bishal Das |
| [CNCF – KWOK: Enhancement of Technical Outcomes](https://mentorship.lfx.linuxfoundation.org/project/ef8e7637-2eb6-4672-8f6c-c9f9f0677da0) | [Shiming Zhang](https://github.com/wzshiming)、[Zhenghao Zhu](https://github.com/Zhuzhenghao) | Charles Uneze |
| [CNCF – KubeEdge: Iterating Enhancement for KubeEdge Dashboard](https://mentorship.lfx.linuxfoundation.org/project/174db042-047a-4036-a523-1598fa386325) | [Hongbing Zhang](https://github.com/HongbingZhang)、[Shelley Bao](https://github.com/Shelley-BaoYue) | Chen Su |
| [CNCF – Kubernetes SIG Project Kubespray: bug fixes & enhance helm support for add-ons](https://mentorship.lfx.linuxfoundation.org/project/22b0ef86-d390-4ea2-b302-79e819dcbdfc) | [Kay Yan](https://github.com/yankay)、[Mohamed Zaian](https://github.com/mzaian) | Cheng Hao Yang |
| [CNCF – Copacetic: Add new scenarios to Copa’s existing image patching features](https://mentorship.lfx.linuxfoundation.org/project/955a5956-de58-44ea-8760-d606feb82165) | [Ashna Mehrotra](https://github.com/ashnamehrotra)、[Robert Kielty](https://github.com/RobertKielty) | Cynthia Toporowski |
| [CNCF – LitmusChaos: Revamp Litmus Helm Agent, UBI migration of Images](https://mentorship.lfx.linuxfoundation.org/project/98777e02-dc5b-4380-b6cb-c57603b56e37) | [Sayan Mondal](https://github.com/S-ayanide)、[Vedant Shrotria](https://github.com/Jonsy13)、[Raj Babu Das](https://github.com/imrajdas) | Dahyeon Kang |
| [CNCF – in-toto: Documentation Boost!](https://mentorship.lfx.linuxfoundation.org/project/34314eb1-0fc3-4802-ab04-2265418c2e48) | [Justin Cappos](https://github.com/JustinCappos)、[Patrice Chalin](https://github.com/chalin)、[Lukas Pühringer](https://github.com/lukpueh) | Dariksha Ansari |
| [CNCF – TAG Network: Technical Content Creation CNCF Challenges](https://mentorship.lfx.linuxfoundation.org/project/1a620529-f2be-4a6f-8b4d-0562731cb840) | [Lee Calcote](https://github.com/leecalcote)、[Nic Jackson](https://github.com/nicholasjackson) | Emeka Ama |
| [CNCF – Crossplane: Make Crossplane Easy – Improving the Developer Experience](https://mentorship.lfx.linuxfoundation.org/project/87e81040-eb5e-4628-babd-820ef23cd261) | [Jared Watts](https://github.com/jbw976)、[Ezgi Demirel](https://github.com/ezgidemirel) | Enes Onuş |
| [CNCF – Knative: Improve Knative Eventing Onboarding](https://mentorship.lfx.linuxfoundation.org/project/1da7e3d2-b170-4236-a2c6-0fa4b0e792e3) | [Leo Li](https://github.com/Leo6Leo)、[Mariana Mejia](https://github.com/mmejia02) | Fırat Bezir |
| [CNCF – Jaeger: Jaeger-V2 Kafka-based architecture](https://mentorship.lfx.linuxfoundation.org/project/6c6181c6-030a-4053-af29-18f09e5e2c4f) | [Yuri Shkuro](https://github.com/yurishkuro)、[Jonah Kowall](https://github.com/jkowall)、[Yash Sharma](https://github.com/Yahsharma1911) | Harshith Mente |
| [CNCF – Service Mesh Performance: Convergence of Network and Graph topologies](https://mentorship.lfx.linuxfoundation.org/project/c605139b-8736-477a-835a-c6b45112bee4) | [Lee Calcote](https://github.com/leecalcote)、[Xin Huang](https://github.com/gyohuangxin) | Iram Sofi |
| [CNCF – Vitess: Improve the website of our automated-benchmarking tool (migrate to shadcn ui and typescript)](https://mentorship.lfx.linuxfoundation.org/project/cba8a6c6-4b09-4618-98f7-bf24391e8c9e) | [Florent Poinsard](https://github.com/frouioui)、[Frances Thai](https://github.com/notfelineit) | Jad Chahed |
| [CNCF – LitmusChaos: Enhancements in Chaoscenter: GitOps Support for Azure Git, Group Chaos Infra by Environments in Infrastructure Selection Modal](https://mentorship.lfx.linuxfoundation.org/project/e9bf62a9-a7f6-41bb-be7a-e16b7a35a58a) | [Shubham Chaudhary](https://github.com/ispeakc0de)、[Amit Das](https://github.com/amityt)、[Sahil Kumar](https://github.com/SahilKr24) | Janhavi Alekar |
| [CNCF – Kubescape: Advanced Kubescape plugin features for VSCode](https://mentorship.lfx.linuxfoundation.org/project/b846284b-76e6-45f1-85da-cd36b9bb489e) | [Ben Hirschberg](https://github.com/slashben)、[David Wertenteil](https://github.com/dwertent) | Jayant Pranjal |
| [CNCF – in-toto: Sigstore support for in-toto-jenkins](https://mentorship.lfx.linuxfoundation.org/project/fd34fe37-e736-47bb-b0d5-54a2a0d9875a) | [Santiago Torres-Arias](https://github.com/SantiagoTorres)、[Pradyumna Krishna](https://github.com/PradyumnaKrishna) | Jyothi Kiran Satya Raju Jamy |
| [CNCF – LitmusChaos: Implementing Upgrade Agent Support in Litmus 3.x](https://mentorship.lfx.linuxfoundation.org/project/9ac6f8b4-4f76-41d0-b02b-89c79534e619) | [Saranya Jena](https://github.com/Saranya-jena)、[Sarthak Jain](https://github.com/SarthakJain26) | Kartikay Kartikay |
| [CNCF – Vitess: Community building and engagement](https://mentorship.lfx.linuxfoundation.org/project/1e395914-9adb-4254-a02d-08e6e03e3b93) | [Deepthi Sigireddi](https://github.com/deepthi)、[Florent Poinsard](https://github.com/frouioui) | Kirtan Chandak |
| [CNCF – KCL: Supports tree-sitter for KCL](https://mentorship.lfx.linuxfoundation.org/project/47661e9d-d390-45d8-b05e-0fb3a30612f4) | [Zheng Zhang](https://github.com/He1pa)、[Zhe Zong](https://github.com/zong-zhe) | Korada Vishal |
| [CNCF – Kubescape: Backstage plugin that adheres to the new plugin system](https://mentorship.lfx.linuxfoundation.org/project/1e20bf55-4bcf-40ef-afee-d2b73948cd79) | [Rotem Refael](https://github.com/rotemamsa)、[Matthias Bertschy](https://github.com/matthyx) | Leo Yang |
| [CNCF – KubeEdge: KubeEdge Documentation Improvement](https://mentorship.lfx.linuxfoundation.org/project/0add127b-8504-4940-97ac-ad989f58e109) | [zhiying](https://github.com/zhiyingfang2022)、[wbc6080](https://github.com/wbc6080) | Mingdi Xue |
| [CNCF – Prometheus: Prometheus Remote Write Benchmarking Capabilities](https://mentorship.lfx.linuxfoundation.org/project/0462446f-aeea-4a19-9bd6-f4241ee5e8f2) | [Callum Styan](https://github.com/cstyan)、[Jesús Vázquez](https://github.com/jesusvazquez) | Moeka Mishima |
| [CNCF – KubeArmor: Improve System Test Coverage and Pratices for KubeArmor](https://mentorship.lfx.linuxfoundation.org/project/a6a22ae5-856d-472f-9a11-17a2375b86ba) | [Barun Acharya](https://github.com/daemon1024)、[Rudraksh Pareek](https://github.com/DelusionalOptimist)、[Anurag Kumar](https://github.com/kranurag7)、[Prashant Mishra](https://github.com/primalpimmy) | Navin Chandra |
| [CNCF – KWOK: Enhancement of Test Cases](https://mentorship.lfx.linuxfoundation.org/project/1969ce6c-5468-4842-89a2-06c020bd2ad1) | [Shiming Zhang](https://github.com/wzshiming)、[Zhenghao Zhu](https://github.com/Zhuzhenghao) | Neeraj Nagure |
| [CNCF – Harbor: Harbor Satellite](https://mentorship.lfx.linuxfoundation.org/project/93a94aec-8026-4587-b840-52c96ab25020) | [Vadim Bauer](https://github.com/vad1mo)、[Yan Wang](https://github.com/wy65701436)、[Orlin Vasilev](https://github.com/OrlinVasilev) | Prasanth B |
| [CNCF – Jaeger: Jaeger-V2 Service Performance Monitoring](https://mentorship.lfx.linuxfoundation.org/project/574c4759-09fa-468d-9cfd-4fbb0fb98c09) | [Yuri Shkuro](https://github.com/yurishkuro)、[Jonah Kowall](https://github.com/jkowall)、[Yash Sharma](https://github.com/Yahsharma1911) | Raghuram Kannan |
| [CNCF – Meshery: Project tutorials, design patterns, & publish reference architectures](https://mentorship.lfx.linuxfoundation.org/project/7ec5139b-fca8-43db-bafc-bdb2faa58047) | [Yash Sharma](https://github.com/Yahsharma1911)、[Lee Calcote](https://github.com/leecalcote) | Rishab Sharma |
| [CNCF – Meshery: End-to-End Testing with Playwright](https://mentorship.lfx.linuxfoundation.org/project/62f4866e-9461-490d-890d-9f221a3941b4) | [Aabid Sofi](https://github.com/aabidsofi19)、[Lee Calcote](https://github.com/leecalcote) | Rudraksh Tyagi |
| [CNCF – OpenKruise: Enhancement for Kruise-Game Dashboard](https://mentorship.lfx.linuxfoundation.org/project/3967228d-75a7-4963-b092-f2e92fcd57c8) | [Qiuyang Liu](https://github.com/chrisliu1995)、[Zhongwei Liu](https://github.com/ringtail) | Sahil Gupta |
| [CNCF – TUF: Documentation assessment and improvements](https://mentorship.lfx.linuxfoundation.org/project/e35f28f9-f333-47a8-a76a-119567cf10ca) | [Justin Cappos](https://github.com/JustinCappos)、[Patrice Chalin](https://github.com/chalin)、[Lukas Pühringer](https://github.com/lukpueh) | Sandra Dindi |
| [CNCF – Jaeger: Jaeger-V2 Observability and Healthchecks](https://mentorship.lfx.linuxfoundation.org/project/bd752f55-9080-4826-af09-ad86d3614ab2) | [Yuri Shkuro](https://github.com/yurishkuro)、[Jonah Kowall](https://github.com/jkowall)、[Yash Sharma](https://github.com/Yahsharma1911) | Saransh Shankar |
| [CNCF – Meshery: Support versioning for Meshery designs](https://mentorship.lfx.linuxfoundation.org/project/8e1ab317-9043-4f29-8b83-9b9ffa2b8b40) | [Lee Calcote](https://github.com/leecalcote)、[Uzair Shaikh](https://github.com/muzairs15) | Saurabh Singh |
| [CNCF – Knative: Applying pre-prepared website design](https://mentorship.lfx.linuxfoundation.org/project/e18d5c08-312d-4fc1-884c-47c676c12c87) | [Ali Ok](https://github.com/aliok)、[Calum Murray](https://github.com/cali0707)、[Zainab Husain](https://github.com/zainabhusain227) | shravani kaware |
| [CNCF – KCL: Optimization of KCL LSP prompt information](https://mentorship.lfx.linuxfoundation.org/project/6d85e491-332b-4667-9b57-6ec052310494) | [Pengfei Xu](https://github.com/Peefy)、[Zheng Zhang](https://github.com/He1pa) | Shruti Sharma |
| [CNCF – Thanos Compactor: Display TODO plan in UI](https://mentorship.lfx.linuxfoundation.org/project/05b3d261-f874-4b8c-bd7e-c4fa83c979b4) | [Michael Hoffmann](https://github.com/MichaHoffmann)、[Saswata Mukherjee](https://github.com/saswatamcode) | Shu Guan |
| [CNCF – KubeEdge: KubeEdge test cases enhancement](https://mentorship.lfx.linuxfoundation.org/project/ea773daf-d755-46ec-a80c-1eb5f8bbaf16) | [Fisher Xu](https://github.com/fisherxu)、[Shelley Bao](https://github.com/Shelley-BaoYue) | Shubham Singh |
| [CNCF – TAG Network: Mapping CNCF Landscape one Relationship-at-a-time](https://mentorship.lfx.linuxfoundation.org/project/bec63054-bc32-4444-b6c5-2b427f527e16) | [Lee Calcote](https://github.com/leecalcote)、[Uzair Shaikh](https://github.com/muzairs15) | Shubham Upadhyay |
| [CNCF – WasmEdge: Create a search-enabled API server for local LLMs](https://mentorship.lfx.linuxfoundation.org/project/0a4e08a1-3404-46fc-b0d0-5117ec4ec119) | [Michael Yuan](https://github.com/juntao)、[Hung-Ying Tai](https://github.com/hydai) | Suryansh Arya |
| [CNCF – Prometheus: Mark Out-of-order ingestion as stable](https://mentorship.lfx.linuxfoundation.org/project/454caa5a-6fd5-4e27-bde4-7649abf6d8ca) | [Bryan Boreham](https://github.com/bboreham)、[Jesús Vázquez](https://github.com/jesusvazquez) | Vanshika Vanshika |
| [CNCF – in-toto: Add GUAC support](https://mentorship.lfx.linuxfoundation.org/project/abfb7093-b057-40da-8be1-c67bd8839698) | [Santiago Torres-Arias](https://github.com/SantiagoTorres)、[Pradyumna Krishna](https://github.com/PradyumnaKrishna) | Yashveer |
| [CNCF – Karmada: Certificate Lifecycle Management](https://mentorship.lfx.linuxfoundation.org/project/9120164b-feef-4a5a-bd2a-d9ac42bb8d4a) | [Hongcai Ren](https://github.com/RainbowMango)、[Zhen Chang](https://github.com/XiShanYongYe-Chang) | Ying Zhang |
| [CNCF – WasmEdge: Support piper as a new backend of the WASI-NN WasmEdge plugin](https://mentorship.lfx.linuxfoundation.org/project/61014739-ac16-4188-bdab-c87c0a502470) | [Hung-Ying Tai](https://github.com/hydai)、[dm4](https://github.com/dm4) | YU, SHAO-YU |
| [CNCF – KubeEdge: Router Manager Support HA](https://mentorship.lfx.linuxfoundation.org/project/0cf43d24-c7f3-4792-81c9-bff4aa01a96e) | [Shelley Bao](https://github.com/Shelley-BaoYue)、[jiawei](https://github.com/JiaweiGithub) | zhijia yang |

## 总结

- 这是一份结业名单，也是一份贡献入口地图：45 个条目每条都写着「项目 + 具体任务 + mentor」，照着抄就能找到适合自己的第一个 issue。
- 任务类型分布很真实：测试覆盖率、CI 修复、文档改进占了大半，说明开源项目的瓶颈往往不在写新特性。
- 可量化的收益最能说明价值：Crossplane `beta validate` 的执行耗时下降了 3–5 倍，这类「工具链提速」是学员最容易做出可见成果的方向。
- KWOK、KubeEdge、Kubespray 这类 Kubernetes 周边项目的门槛比想象中低——不少任务只要会 Go、会写测试就能上手。
- 一句话：想进云原生社区，LFX 这类带 mentor 的结构化入口，比自己在 issue 列表里乱撞效率高得多。
