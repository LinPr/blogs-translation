# 祝贺 57 位 CNCF 第一期 LFX 计划 mentee！

> 原文标题：Congratulations to 57 CNCF Term 1 LFX Program Mentees!
> 原文链接：https://www.cncf.io/blog/2023/06/09/congratulations-to-57-cncf-term-1-lfx-program-mentees/
> 发布日期：2023-06-09
> 原文作者：CNCF Staff

---

## 核心要点

- 本期 LFX Mentorship 有 **57 位** CNCF mentee 成功结业，覆盖面横跨毕业、孵化、沙箱三个成熟度层级以及多个 TAG。
- 参与项目包括 Cilium、Cloud Native Buildpacks、Karmada、KubeEdge、Kubernetes、Litmus Chaos、Thanos、Kyverno、Harbor、ORAS、WasmEdge 等 20+ 个。
- 每人一个具体工程目标，几乎都是「补一块缺失的能力」：多架构构建、OpenTelemetry 适配、SDK 对齐、打包分发、查询可观测性。
- 三个月的产出形态一致：代码 + 文档 + 教程，且多数 mentee 的成果已经合并进主干并被真实用户使用。
- 完整名单（项目 / 导师 / mentee 三方对照表）在文末，可作后续申请时的选题参考。

## 导读

这是一份结业名单，也是一份选题样本。文章先给出整体数字——57 位 mentee，覆盖 CNCF 各成熟度层级的项目与 TAG——然后摘录了十余位 mentee 对自己项目的描述和第一人称感想，最后附上完整的「项目 / 导师 / mentee」对照表。对想申请 LFX 的读者来说，真正有用的是中间那部分：它把「一个三个月的导师计划项目具体长什么样」摊开给你看，从改哪一行代码到怎么和导师同步。对已经在维护项目的人来说，这份名单也是一份「哪些方向适合交给新人」的实地记录。

本期 LFX 计划有大批 CNCF 实习生成功毕业：**57 位**！

CNCF 社区参与度很高，覆盖毕业、孵化、沙箱项目以及 TAG（技术咨询组），包括 Cilium、Cloud Native Buildpacks、TAG Network、Karmada、KubeEdge、Kubernetes、Litmus Chaos 等等！

关于成功完成该计划的 CNCF 项目、导师和学生的更多细节，见下文以及 [GitHub](https://github.com/cncf/mentoring)。

## 实习生项目亮点

### Cloud Native Buildpacks

我的项目是为 Cloud Native Buildpacks（CNB）生态增加多架构构建支持。达成这个目标分两部分：第一是补齐处理多平台镜像所需的工具，第二是为多个平台交叉编译应用。在导师计划期间，我们在 CNB 的 imgutil 库里编写了处理 Image Index（也就是 Manifest List）的包，并为 pack-cli 增加了一组新命令，用来从已有镜像为不同平台创建和操作 Manifest List。最终目标是让 `pack` 用户能够为任意架构和操作系统构建，而不管他们运行命令的主机是什么系统。

**Mentee**：[Husni Faiz](https://twitter.com/husni_lk)（关于这次导师经历的个人博客[文章](https://medium.com/@husnifaiz/multi-architecutre-builds-support-for-cloud-native-buildpacks-part-i-219878a2de14)）

**导师**：Juan Bustamante、Aidan Delaney、Jerico Pena

> *「申请这个导师计划时，我只有嵌入式系统领域的经验，对云技术完全陌生。所以我并不太乐观自己能被选上。当我收到 CNCF 的邮件说我被选中参与 Cloud Native Buildpacks 项目时，我特别兴奋。我参加过好几个其他的导师计划，而我在 LFX Mentorship 和 CNCF 社区的经历是独一无二的，尤其是和导师们的结对编程环节。我希望自己能成为 Cloud Native Buildpack 项目的活跃贡献者。」*
>
> Husni Faiz

+++

### Kubescape

我的工作是做一个独特的 Kubernetes 端口与服务发现扫描器，叫 [Kubescape Network Scanner](https://github.com/kubescape/kubescape-network-scanner)。这个扫描器利用不同的 OSI 层来识别网络上运行的服务。它采用顺序探测的方式：从传输层（TCP/UDP）开始，然后到会话层（TLS/SSL），接着是表示层（HTTP），最后到达应用层（Kubelet、PostgreSQL、MySQL、etcd 等），并支持判断认证是否开启。此外，这个工具允许把结果导出为 JSON 文件，也可以当作独立 API 使用。未来我们计划在扫描器里加入漏洞扫描能力。

**Mentee**：[Karanjot Singh](https://twitter.com/13tcluelessbird)（个人博客文章将发布在[这里](https://drquark.netlify.app/)）

**导师**：Ben Hirschberg

> *「我很高兴成功完成了 LFX Mentorship 计划。这是一段收获极大的旅程，让我学到了很多新技能，也探索了不熟悉的领域。参与一个有分量的项目，对提升我的 Golang 能力、以及学会把大型代码库整合进受控环境特别有帮助。此外，它也让我认识到有效沟通和按时参加会议的重要性。我非常感谢我的导师 Ben 提供的宝贵指导与专业经验。在他的指导下，我不仅对 Kubernetes、也对高效的任务管理等方面有了广泛的认识。」*
>
> Karanjot Singh

+++

### KubeArmor

为了让 KubeArmor 输出的大量遥测数据变得可理解，我们把 Syslog 支持与 E(F/L)K 或 PLG 可视化栈集成起来。这些技术栈可以解析、过滤并可视化 KubeArmor 的遥测数据，在仪表盘上展示，从而让用户更容易在运行时监控并分析云原生工作负载里那些被 KubeArmor 检出的、非预期的恶意行为。

**Mentee**：[Sibasish Behera](https://twitter.com/fangedHam)（关于这次导师经历的个人博客[文章](https://hashnode.com/draft/6458be622c7018000fc059bf)）

**导师**：Barun Acharya、Rahul Jadhav、Anurag Kumar、Ankur Kothiwal

> *「LFX Mentorship 计划给了我一次极好的学习体验。在计划期间，我有幸在多个领域获得了深入的知识与专业能力，包括 Go 语言、Kubernetes 生态、可观测性和容器安全。导师们的指导与支持对我在这些复杂主题上前行弥足珍贵，我感谢他们对我成长始终如一的投入与承诺。我衷心感谢 LFX Mentorship 计划提供这样一次充实而具有变革性的机会。」*
>
> Sibasish Behera

+++

### KubeArmor

我的项目是给 KubeArmor 增加 OpenTelemetry 支持。OpenTelemetry 是一组 API 和 SDK，提供了与厂商无关的方式从软件中获取 metric、trace 和 log，让应用在可观测性后端的选择上更灵活。KubeArmor 会输出三类日志：主机可见性日志、告警，以及它自身的应用日志。我的任务是写一个适配器，让这些日志符合 OpenTelemetry 规范。我通过实现一个基于 OpenTelemetry 的 log receiver 完成了这件事。

**Mentee**：[Ononiwu Maureen Chiamaka](https://www.linkedin.com/in/maureen-ononiwu/)（关于这次导师经历的个人博客[文章](https://chinwendu-ihunnaya.hashnode.dev/my-experience-building-an-opentelemetry-receiver-for-kubearmor-as-a-linux-foundation-intern)）

**导师**：Anurag Kumar、Barun Acharya、Ankur Kothiwal、Rahul Jahdav

> *「这段经历让我学到了很多。我获得了为 OpenTelemetry 构建组件的实践经验，也通过这个过程更深入地理解了这些组件内部是如何工作的。我还更了解了 KubeArmor 以及它输出的各种日志。我也稍稍涉足了数据分析领域，学习了 LogQL 查询语言，并用 Grafana 为 Kubearmor 日志做了可视化。多亏了我出色的导师们，每当我有疑问或困惑时总有人可以求助。我每周和导师开会，向他们同步进展、过一遍我的想法、并沟通遇到的阻碍。除周会之外，我也能方便地在 Slack 上联系他们，沟通任何问题或进展。这些都带来了一次很棒的实习经历和项目的成功完成。」*
>
> Ononiwu Maureen Chiamaka

> 💡 **译注**：这个项目的价值在于「把非标准的日志接进标准管道」——KubeArmor 原本把三类日志直接打到 stdout 或 syslog，下游只能按厂商格式解析；改成 OpenTelemetry log receiver 之后，日志带上 resource 与语义约定，就能和 trace、metric 走同一条 Collector pipeline。这类「适配器型」任务是 LFX 里最适合新人的形态：边界清晰、验收标准客观（符合 OTLP 规范）、而且能立刻被别人的部署用到。

+++

### Kubewarden

Kubewarden 项目是面向 Kubernetes 这个流行容器编排平台的安全策略引擎。随着越来越多企业把应用搬到云上，容器已成为管理和部署应用越来越流行的方式。但随着这种流行度上升，安全担忧也随之上升。Kubewarden 项目通过提供在 Kubernetes 中强制执行安全策略的方式来回应这些担忧。

我的任务是实现 Go SDK，让它与现有的 Rust SDK 达到功能对齐。这是一项有挑战的任务，因为 Rust SDK 的特性更多、也比 Go SDK 更成熟。

**Mentee**：Khaled Emara（关于这次导师经历的个人博客[文章](https://blog.khaledemara.dev/my-experience-in-the-lfx-mentorship-program-with-the-linux-foundation)）

**导师**：José Guilherme Vanz

> *「LFX 导师计划是一次不可思议的经历。我得到了导师以及 Kubewarden 社区其他资深开发者的支持。我们定期开会、做代码评审，我能得到对自己工作的反馈，也能从别人的经验中学到东西。」*
>
> Khaled Emara

+++

### KubeVela

在 KubeVela 的 provider 体系里，我们可以在 CUE schema 中使用自定义的 Go 函数。Go provider 通常有参数和返回值。Go provider 里的字段与 CUE schema 里的字段是一致的，所以支持从 Go struct 自动生成 CUE schema 与文档既可行也很重要。

**Mentee**：[Junyu Liu](https://github.com/iyear)（关于这次导师经历的个人博客[文章](https://kubevela.github.io/blog/2023/05/30/lfx-cue-generator/)）

**导师**：FogDong、Da Yin

> *「这是我第一次参加 LFX Mentorship 计划，在三个月的沟通与协作中，两位导师在细节和决策上都给了我大量帮助与指导。我们还做了完整的功能演示，并通过线上会议讨论了社区的未来方向。开源是一个由兴趣与自驱力驱动的过程。开发者可以通过在不同社区的经历不断提升自己，并与社区一起成长。我非常感激通过 LFX Mentorship 遇到 KubeVela 社区，也期待未来能更深入地参与并贡献社区！」*
>
> Junyu Liu

+++

### Karmada

把第三方资源打包进 Resource Interpreter 框架

**Mentee**：Yike Bu

**导师**：Tiecheng Shen、Ren Hongcai

> *「导师们热情且专业，活跃的社区氛围令人难忘。参与 LFX Mentorship 计划对我来说是一次宝贵的经历。」*
>
> Yike Bu

+++

### Kubescape

Kubescape 是一个面向 DevSecOps 的开源 Kubernetes 安全平台。我的工作重点是把 Kubescape 引入到常用的包管理器，包括 OpenSUSE Build Service（DEB 和 RPM）、Ubuntu Launchpad PPA、Homebrew Tap、Chocolatey、Snapcraft、Arch User Repository（AUR）和 Gentoo Portage。此外，我还改进了已有的包，比如 Homebrew、Krew、Scoop。我也改进了 GitHub Actions 的发布 CI 工作流，新增对 Linux AArch64 二进制的构建与测试支持，并为 macOS M1/M2 交叉编译二进制。在主项目之外，最值得提的贡献是我用 Golang 为 Kubescape 实现了 SARIF 规范里的 fix 对象，然后用生成的 SARIF 报告与 Reviewdog 实现了针对 GitHub pull request 的 Kubescape 增强代码评审流程，使它能自动发布带修复建议的评审评论。整个项目期间，我通过处理 bug 报告、解决问题、协助新增特性，积极与社区互动。

**Mentee**：[Songlin Jiang](https://github.com/HollowMan6)（关于实习的个人博客[文章](https://hollowmansblog.wordpress.com/2023/05/14/my-cncf-lfx-mentorship-spring-2023-project-at-kubescape/)）

**导师**：Craig Box

> *「在参与 LFX Mentorship 计划的过程中，我在 CNCF Kubescape 项目上的工作非常高效且充实。这个导师计划让我能为 Kubescape 项目做出实质贡献并与导师和社区有效协作，过程中也提升了我的技能与知识。我很自豪能有这样一段经历！」*
>
> Songlin Jiang

+++

### Kyverno

Kyverno 策略库在 Artifact Hub 上的上架

1. 把已有策略添加到 Artifact Hub，并确保其元数据 100% 完整。
2. 设计一套系统/应用，让未来可以方便地添加新策略。
3. 为未来的贡献者编写文档与教程，提醒他们添加 Kyverno 策略的步骤。

**Mentee**：[Haoyu Guo](https://github.com/guohaoyu110)

**导师**：Chip Zoller

> *「我在 CNCF 的 Kyverno 项目上的 LFX Mentorship 是一次收获极大、非常充实的经历。项目聚焦于开发一套系统，让所有 Kyverno 策略都能在 Artifact Hub 上被检索，目标是做成可扩展、可供未来复用的系统。我参与了这套系统的设计与实现。在整个学期里，我不仅磨炼了技术能力，也对开源社区的运作方式有了宝贵的认识。这次导师经历进一步让我认识到维护健壮系统基础设施的重要性。我的导师 Chip Zoller 的指导与支持对达成项目预期成果起了关键作用。我很感激这次机会，也期待未来能为开源社区做更多贡献。」*
>
> Haoyu Guo

+++

### OpenKruise

我参与的 LFX Mentorship 项目，核心是通过把 OpenKruise 的 rollout API 集成到 Advanced DaemonSet 的操作中，来增强 Kubernetes 生态。这个项目的目标是让 Kubernetes 集群内的 Advanced DaemonSet 支持批量更新，从而为管理员和开发者简化部署与扩缩容流程。这项工作会包括开发必要的软件组件，随后进行严格的单元测试与端到端测试，以确保其功能、稳定性与易用性。完成后，这个项目会对 Kubernetes 的运维效率做出重要贡献，并提升其处理复杂大规模部署的能力。

**Mentee**：Yadan Wei

**导师**：Zhen Zhang

> *「参与 LFX Mentorship 计划是一次真正具有变革性的经历。通过参与，我有机会深入研究进阶的 Kubernetes 技术，并把它们应用到实际的真实场景中。这种动手经验极其宝贵，为我提供了一个为服务真实用户的项目做贡献的平台，过程中也加深了我的理解与技能。此外，这个计划让我看到了开源社区充满活力、乐于协作的一面。看到并成为这个由来自世界各地开发者组成的网络的一部分——大家共同努力做出有影响力的方案——令人鼓舞。这段经历在我心里种下了未来为开源项目做更多贡献的愿望。」*
>
> Yadan Wei

+++

### Linkerd

为 Linkerd 的 policy controller 增加 profiling 能力。它让用户可以对运行中的应用做动态性能分析，这对调试和诊断有极大帮助。用户因此能实时定位并处理性能瓶颈或其他问题，并据此采取行动。借助启用 pprof 的新 CLI 参数，用户可以对单个 controller 的资源消耗做性能分析，并了解 policy-controller 的运行情况。

我也处理了与 CNI 插件相关的问题。目标是增强 CNI 插件的功能，引入 `--set` 标志，把插件 Helm chart 中的所有值都纳入进来，从而扩展安装 CNI 插件时可用的配置项集合。这让 CNI CLI 工具与其他 CLI 工具在功能上达到一致。

**Mentee**：[Amit Kumar](https://twitter.com/kramit6662)

**导师**：Alejandro Pedraza

> *「LFX 导师计划给了我一次难以置信的成长与发展机会。参与这个计划显著提升了我的知识与技能，也丰富了我的职业履历。在导师计划期间，我从导师那里得到了宝贵的支持与指导，这对我的学习经历帮助极大。这个计划最有价值的一点是接触新技术。我有机会探索并使用多种技术栈，扩展了我对不同工具与框架的理解。这种动手经验让我获得了实用洞察，也对不断演进的 tech landscape 形成了更广的视角。」*
>
> Amit Kumar

+++

### ORAS

我项目的重点是给 ORAS 项目开发一个新网站。与用 MKDocs 构建的旧网站不同，新网站用 Docusaurus 做了完全重新设计的界面。主要目标是为新老贡献者提供一个易用的平台，帮助他们理解 ORAS CLI 与背后的社区。通过简化开发者体验，新网站希望鼓励更多人在项目内参与和贡献。

**Mentee**：[Asmit Malakannawar](https://twitter.com/asmitbm,%20https://asmit.bio.link/)（关于这次导师经历的个人博客[文章](https://dev.to/asmitbm/from-mentee-to-mentor-my-journey-through-lfx-mentorship-bnk)）

**导师**：Feynman Zhou

> *「LFX Mentorship 计划对我来说是一次极其宝贵的经历。这个计划不仅提升了我的技术能力，也让我培养了沟通、团队协作这类重要的软技能。我很感激能成为 LFX Mentorship 计划的一部分，也强烈推荐给任何想在开源世界里拓展视野的人。」*
>
> Asmit Malakannawar

+++

### TestGrid

在 Lit Component 框架里做前端开发

**Mentee**：Ankur Ashok Patil（关于这次导师经历的个人博客文章）

**导师**：Michelle Shepardson 和 Sean Chase

> *「我非常感谢我的导师 Michelle Shepardson 和 Sean Chase 在整个项目过程中的帮助。另外也要大大感谢 Sultan Duisenbay，他也帮了我很多！我想向 Kubernetes、LFX 和 CNCF 社区表达诚挚的谢意。没有他们的支持，这个项目和这个计划都不可能实现。」*
>
> Ankur Ashok Patil

+++

### Thanos

我的项目是给 Thanos 的 PromQL 引擎增加查询可观测性

**Mentee**：[Pradyumna Krishna](https://twitter.com/iPradyumnaK)（关于这次导师经历的个人博客[文章](https://thanos.io/blog/2023-06-02-lfx-mentorship-query-observability/)）

**导师**：Giedrius Statkevičius 和 Saswata Mukherjee

> *「整体体验很棒，我强烈推荐这个计划给其他在找导师计划的人。我在 Golang 和 TypeScript 上都获得了新的技能。从导师那里得到了技术和职业方面的指导。」*
>
> Pradyumna Krishna

+++

### Thanos

Thanos 用于监控。监控数据以 TSDB block 格式保存。在导师计划期间，我们想把某个特定的 TSDB block 转成 parquet 文件，并在这份 parquet 文件之上做查询。它对我们有帮助的原因是：Parquet 是列式格式，而 TSDB 是行式格式。这样做可以帮助我们更快地查询。如果这件事做成，我们也可以用 PromQL 去查询任意其他格式。

**Mentee**：[Shubham Kumar Diwakar](https://twitter.com/lord_say_hi)（关于这次导师经历的个人博客[文章](https://medium.com/@shubhamdiwakarkumar/my-experience-as-an-lfx-mentee-at-cncf-thanos-8c33e0603b96)）

**导师**：Filip Petkovski 和 Prem Saraswat

> *「人生中最不寻常的经历往往来自意外的相遇与深刻的连接。我在 LFX 导师计划里作为 Thanos mentee 的旅程，就是这样一个非凡的篇章。我的导师在软件工程和软技能方面都帮了我很多。他们以最好的方式带我入门开源贡献。」*
>
> Shubham Kumar Diwakar

## 以下是所有成功结业的实习生名单：

|  |  |  |
| --- | --- | --- |
| **导师项目** | **导师** | **Mentee** |
| [CNCF – Cilium: Website Use Cases pages](https://mentorship.lfx.linuxfoundation.org/project/81a0e506-1c05-45fa-90c4-6bde8bdc0e61) | Bill Mulligan | Paul Arah |
| [CNCF – Cloud Native Buildpacks: Multi-Architecture Builds](https://mentorship.lfx.linuxfoundation.org/project/ee387e1b-de4e-4c1e-9bef-0239a2e9ca40) | Aidan Delaney, Jerico Pena, Juan Bustamante | Husni Faiz |
| [CNCF – Cloud Native Buildpacks: Pack Performance enhancements](https://mentorship.lfx.linuxfoundation.org/project/33e0747c-4ab8-4074-aa90-3b908b3a588e) | Natalie Arellano, Joe Kimmel | Lingi Wu |
| [CNCF – CNCF Landscape: UX UI improvement](https://mentorship.lfx.linuxfoundation.org/project/df011bb8-8ce1-4092-bfc6-1e92ce40a17d) | Andrea Velázquez, Nate W., Chris Aniszczyk | Hilda Okafor |
| [CNCF – CNCF TAG Network: Representing Kubernetes ontology in MeshModel](https://mentorship.lfx.linuxfoundation.org/project/96080e3d-83e2-46ed-928c-b6e7f3154bf3) | Lee Calcote | Ayush Sharma |
| [CNCF – Cortex: API to import Prometheus & Thanos blocks](https://mentorship.lfx.linuxfoundation.org/project/184ccb3e-6abe-4bf9-9659-b42b5c07c5a5) | Alan Protasio , Daniel Blando | Siddharth Asthana |
| [CNCF – Cortex: Automated nightly benchmarks](https://mentorship.lfx.linuxfoundation.org/project/0071e2ff-f538-4817-978b-07b267cfcd6a) | Ben Ye | Kama Huang |
| [CNCF – Cortex: Experimental Auth Gateway](https://mentorship.lfx.linuxfoundation.org/project/820f9269-ddef-44e9-bf77-95a8d2444c1e) | Friedrich Gonzalez | Doğukan Teber |
| [CNCF – Harbor: An official Golang API client and CLI for Harbor](https://mentorship.lfx.linuxfoundation.org/project/7e8cb88a-5b37-471c-8db8-e11907b5a661) | Vadim Bauer, Yan Wang, Orlin Vasilev | Akshat Akshat |
| [CNCF – Harbor: Harbor Robot accounts with full Harbor API access](https://mentorship.lfx.linuxfoundation.org/project/4a96c735-6480-4464-8b33-4f9c58ba1005) | Vadim Bauer, Yan Wang, Orlin Vasilev | Paarth Agarwal |
| [CNCF – Harbor: Regex replication rules](https://mentorship.lfx.linuxfoundation.org/project/49749be9-5a67-4b2b-9312-7def13ae98b8) | Vadim Bauer, Yan Wang, Orlin Vasilev | Wilfred Almeida |
| [CNCF – Karmada: Bundle third-party resources into the Resource Interpreter framework](https://mentorship.lfx.linuxfoundation.org/project/891b4b92-0a78-409e-8b90-dcd58d126225) | Tiecheng Shen , Hongcai Ren | Yike Bu |
| [CNCF – Karmada: Enhance Karmada testing coverage](https://mentorship.lfx.linuxfoundation.org/project/1b2c5ff4-d6ea-4ca5-b138-75fce03407b4) | Zhen Chang , Hongcai Ren | Xinyu Wu |
| [CNCF – Karmada: Provide interactive environments for Karmada](https://mentorship.lfx.linuxfoundation.org/project/6a6e8093-660a-4b6e-8d29-24b8ef70e4f0) | Wei Jiang , Hongcai Ren | diandian zhang |
| [CNCF – Konveyor: Move2Kube Allow customizations](https://mentorship.lfx.linuxfoundation.org/project/fc06da19-fadd-499f-ae71-3da2caba5aea) | Mehant Kammakomati, Harikrishnan Balagopal | Venkat Bandarupalli |
| [CNCF – Konveyor: Move2Kube Consume Move2Kube through a plugin on VSCode](https://mentorship.lfx.linuxfoundation.org/project/d8a7022f-8c62-4776-9e7c-4cc12f306177) | Mehant Kammakomati, Harikrishnan Balagopal | Roshan Swain |
| [CNCF – Konveyor: Move2Kube Implement a test suite](https://mentorship.lfx.linuxfoundation.org/project/6d457c37-68cb-4d52-b9d6-798b09350255) | Mehant Kammakomati, Harikrishnan Balagopal | Tarun Kumar |
| [CNCF – KubeArmor: Adding OpenTelemetry Support](https://mentorship.lfx.linuxfoundation.org/project/369f081d-398e-4ce8-b645-e9605b62326a) | Anurag Kumar, Ankur Kothiwal, Barun Acharya | Maureen Ononiwu |
| [CNCF – KubeArmor: KubeArmor Telemetry Monitoring and Dashboards](https://mentorship.lfx.linuxfoundation.org/project/a0696db8-509e-44ff-ae61-82a3442853c1) | Anurag Kumar, Ankur Kothiwal, Barun Acharya | SIBASISH BEHERA |
| [CNCF – KubeEdge: Cloud-Robotic AI Benchmarking for Edge-cloud Collaborative Lifelong Learning](https://mentorship.lfx.linuxfoundation.org/project/50cdbd65-e0cd-4c0f-8c63-6bd5c603ba89) | Siqi Luo , Fisher Xu | Shijing Hu |
| [CNCF – KubeEdge: Design and implement the KubeEdge Dashboard](https://mentorship.lfx.linuxfoundation.org/project/4d9d8e17-8484-4c3e-9210-bb911633f57c) | Vincent Lin , Fisher Xu | Qian Chen |
| [CNCF – KubeEdge: Re-design and implement the KubeEdge website](https://mentorship.lfx.linuxfoundation.org/project/a50fec46-7bc6-4fa0-ba84-848f0c136b5c) | Shelley Bao, Fisher Xu | pengfei yang |
| [CNCF – Kubernetes: CAPA Reimagining how we handle AWS account preparation](https://mentorship.lfx.linuxfoundation.org/project/2d76dbe6-43eb-465e-a852-64b2e48f2c68) | Richard Case, Ankita Swamy | Atharva Shinde |
| [CNCF – Kubernetes: CAPG Add telemetry and profiling support](https://mentorship.lfx.linuxfoundation.org/project/55469b74-0c98-44f1-b8e1-4244a736bf82) | Carlos Panato , Richard Case | Phong Nguyen |
| [CNCF – Kubescape: Build debugging capabilities for Helm](https://mentorship.lfx.linuxfoundation.org/project/570b1bba-206d-47ac-9667-22268ff7a6d9) | Ben Hirschberg | Mo Jiehong |
| [CNCF – Kubescape: Implement security controls based on penetration testing best practices](https://mentorship.lfx.linuxfoundation.org/project/db63c23a-2b41-40e0-a833-cf0e2c33c739) | Ben Hirschberg | Karanjot Singh |
| [CNCF – Kubescape: Release engineering: add Kubescape to commonly-requested package managers](https://mentorship.lfx.linuxfoundation.org/project/138e9cac-ec86-43cb-a04f-c2980e3c2865) | Craig Box | Songlin Jiang |
| [CNCF – Kubevela: Extend the capability of KubeVela by making several useful addons](https://mentorship.lfx.linuxfoundation.org/project/51398c19-87c2-4b50-9dd3-760fbd820688) | Jianbo Sun, Wong Yike | Sahil Afroj |
| [CNCF – Kubevela: Support auto generation of CUE schema and docs from Go struct](https://mentorship.lfx.linuxfoundation.org/project/85f61cae-02d7-4931-8d87-d3da3128060e) | Fog Dong , Da Yin | Junyu Liu |
| [CNCF – Kubewarden: Kubewarden SDKs feature parity](https://mentorship.lfx.linuxfoundation.org/project/ddc368b7-1e24-42ed-9e30-02abdf6fcd33) | José Guilherme Vanz , Victor Cuadrado Juan | Khaled Emara |
| [CNCF – Kyverno: Artifact Hub listing of Kyverno Policy Library](https://mentorship.lfx.linuxfoundation.org/project/f502b839-a804-4a6c-8da5-3985ce25883e) | Chip Zoller | Haoyu Guo |
| [CNCF – Kyverno: Kubernetes Validating Admission Policy Support](https://mentorship.lfx.linuxfoundation.org/project/a00294be-06a0-4e66-a2a5-6e2dfb3a097c) | Jim Bugwadia | Mariam Fahmy |
| [CNCF – Kyverno: OCI references support](https://mentorship.lfx.linuxfoundation.org/project/e5da551f-8a3d-42ec-8c00-e9ae10a86aa2) | Jim Bugwadia | Vishal Choudhary |
| [CNCF – Kyverno: Pod Security Admission Integrations](https://mentorship.lfx.linuxfoundation.org/project/59afc794-c33e-4930-a5b8-eb3abd8d9896) | Shuting Zhao | Liang Deng |
| [CNCF – Linkerd: Add dynamic profiling to Linkerd Rust controllers](https://mentorship.lfx.linuxfoundation.org/project/e1ff5120-32e4-44a8-a1be-4e0717ef9ad6) | Oliver Gould, Alex Leong, Alejandro Pedraza | Amit Kumar |
| [CNCF – Linkerd: Prototype multi-cluster service discovery and operations](https://mentorship.lfx.linuxfoundation.org/project/ce8883ce-9e32-4337-8fe0-5c51fed758e4) | Oliver Gould, Matei David | Rushikesh Butley |
| [CNCF – LitmusChaos: Improve code quality and add unit tests of litmus chaos components](https://mentorship.lfx.linuxfoundation.org/project/a222f58a-08ee-4727-80c8-41c4d6f5a2a9) | Amit Kumar Das , Sayan Mondal | NamKyu Park |
| [CNCF – Meshery: Distributed client-side policy evaluation in WASM and Rego](https://mentorship.lfx.linuxfoundation.org/project/7e3382be-5d82-443e-b0bc-4dcd2194705d) | Lee Calcote, Ashish Tiwari, Nikhil Ladha | Ritik Saxena |
| [CNCF – Meshery: Distributed workflow engine](https://mentorship.lfx.linuxfoundation.org/project/73202d21-d4ca-4435-9a73-f326c9b3e796) | Lee Calcote, Ashish Tiwari | Azanul Haque |
| [CNCF – Meshery: Multi-user cloud native playground](https://mentorship.lfx.linuxfoundation.org/project/2ee7a912-e26e-4602-9dfc-4febe3842df3) | Lee Calcote, Abhishek Kumar | Shivam Sood |
| [CNCF – NATS: End-to-end example of a multiplayer game using NATS in Unity](https://mentorship.lfx.linuxfoundation.org/project/127da817-037b-4225-83a6-3a3eeea8b421) | Waldemar Quevedo | Jose de Jesus Garcia Hernandez |
| [CNCF – Notary: HashiCorp Vault plugin](https://mentorship.lfx.linuxfoundation.org/project/9710c834-913d-487d-9ebf-8205cdf48ab4) | Patrick Zheng, Shiwei Zhang | Bingqi Shang |
| [CNCF – OpenKruise: Bring progressive delivery to daemon workload](https://mentorship.lfx.linuxfoundation.org/project/d3a1507a-b132-4c7c-aead-dfe78fd34eb8) | Zhang Zhen , Zhang Lei | Yadan Wei |
| [CNCF – OpenKruise: Support customize arbitary fields of workload subset in UnitedDeployment](https://mentorship.lfx.linuxfoundation.org/project/9e0f01ab-615f-44ed-b65b-0f1296037a48) | Zhang Zhen , Zhang Lei | 程 乐齐 |
| [CNCF – ORAS: Develop .NET SDK for ORAS](https://mentorship.lfx.linuxfoundation.org/project/5d331c88-fc2d-4635-a92c-5d25fb42f47d) | Sylvia Lei, Shiwei Zhang | Samson Amaugo |
| [CNCF – ORAS: Develop ORAS Website](https://mentorship.lfx.linuxfoundation.org/project/7f633ade-64f5-477c-bcbe-7b6693329c63) | Feynman Zhou, Shiwei Zhang | Asmit Malakannawar |
| [CNCF – Service Mesh Performance: Adaptive Load Controller II](https://mentorship.lfx.linuxfoundation.org/project/2597fc3d-eb2c-411f-b02d-940c8347328d) | Lee Calcote, Xin Huang | Harkirat Singh |
| [CNCF – TestGrid: Frontend development inside Lit Component Framework](https://mentorship.lfx.linuxfoundation.org/project/ca622980-cc8c-4f18-8a74-b9a7b4b49e3a) | Sean Chase , Michelle Shepardson | Ankur Patil |
| [CNCF – Thanos: Add query observability for new promql engine](https://mentorship.lfx.linuxfoundation.org/project/a0958ddf-1fd6-4c8e-887f-adb28639a9f4) | Giedrius Statkevičius , Saswata Mukherjee | Pradyumna Krishna |
| [CNCF – Thanos: Querying Apache Parquet files with PromQL](https://mentorship.lfx.linuxfoundation.org/project/a04cfbe4-4dde-4c7e-8b70-9570639b48a7) | Filip Petkovski , Prem Saraswat | Shubham Diwakar |
| [CNCF – Thanos: Series Cardinality API](https://mentorship.lfx.linuxfoundation.org/project/dbce5279-d029-46f3-b117-9e9dd7f84bd6) | Ben Ye | Jatin Agarwal |
| [CNCF – Vitess: Add complete parsing support for Spatial MySQL functions III](https://mentorship.lfx.linuxfoundation.org/project/d338ee93-e767-4f44-a0ea-02dbf803a55a) | Manan Gupta | Ayman Nawaz |
| [CNCF – Vitess: Implement a benchmarking and load testing framework for the VReplication module](https://mentorship.lfx.linuxfoundation.org/project/b903d812-c3ff-47bf-8626-0b9274fec742) | Rohit Nayak | Yash Raj |
| [CNCF – WasmEdge: A Rust library crate for mediapipe models for WasmEdge NN](https://mentorship.lfx.linuxfoundation.org/project/e4e6d486-e6df-475d-8074-a363d0361076) | Michael Yuan | Bo Yang |
| [CNCF – WasmEdge: Streaming data processing with WasmEdge](https://mentorship.lfx.linuxfoundation.org/project/484542b0-84d6-43e3-b3fe-16fb2624f1b2) | Michael Yuan | Tianxiao Shen |
| [CNCF – WasmEdge: Unified WasmEdge tools](https://mentorship.lfx.linuxfoundation.org/project/2ebb39fd-3497-44f3-90d7-e95b444b2bc8) | Hung-ying Tai | Huang WEN\_YUAN |
| [CNCF – WasmEdge: WasmEdge C++ SDK](https://mentorship.lfx.linuxfoundation.org/project/1d5d1fcd-b671-4367-b6db-13ef263aece1) | Yiying He | Subhradeep Chakraborty |

---

## 总结

- **57 位结业的规模说明 LFX 已经是 CNCF 人才管道的主干。** 覆盖 20+ 个项目、跨毕业/孵化/沙箱三个层级，不是个别项目的试点，而是全生态的常规机制。
- **项目形态高度一致：补能力，而不是造新东西。** 多架构构建、OpenTelemetry 适配、Go SDK 对齐 Rust SDK、打包分发、查询可观测性——每一项都是「已有边界、只缺一块」的活，这也解释了为什么三个月的周期够用。
- **产出不止代码。** Kyverno 那条明确要求「写文档和教程提醒后续贡献者步骤」，ORAS 那条整个项目就是重做网站——说明 LFX 认可文档与开发者体验作为一等贡献。
- **导师制是这套机制的核心变量。** 多位 mentee 在感想里提到的都是「周会 + 随时的 Slack + 结对编程 + 代码评审」，而不是「拿到任务自己啃」。名单里同一项目配 2–3 位导师也很常见。
- **名单本身就是选题库。** 文末的「项目 / 导师 / mentee」对照表可以直接用来判断：某个项目今年招过什么方向、导师是谁、下期可能还招类似题目。
- **给想申请的人一条可执行建议**：从这份表里挑 2–3 个和自己技术栈接近的已完成项目，读它的 PR 和 mentee 的博客，再对着下期项目列表申请——这比泛泛地写「我热爱开源」有效得多。

一句话概括：这 57 个人不是「被选中的幸运儿」，而是 57 个把三个月时间换成一次真实主干提交的具体路径。
