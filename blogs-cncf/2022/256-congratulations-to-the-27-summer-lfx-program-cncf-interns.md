# 祝贺 27 位夏季 LFX 项目 CNCF 实习生顺利结业！

> 原文标题：Congratulations to the 27 Summer LFX Program CNCF interns!
> 原文链接：https://www.cncf.io/blog/2022/10/03/congratulations-to-the-27-summer-lfx-program-cncf-interns/
> 发布日期：2022-10-03

---

## 核心要点

- 本期 LFX 导师制由 CNCF 资助，共 15 个 CNCF 毕业/孵化/沙箱项目参与，覆盖 Cluster API、Karmada、KubeArmor、Kyverno、OpenELB、Tremor、Volcano、WasmEdge 等。
- 学员交付的不是文档补丁，而是可合并的上游功能：CAPG 的 GPU 支持、KubeArmor 对 cri-o/OpenShift 的支持、OpenELB 的 BGP 策略、Kyverno 与 Pod Security Admission 的集成。
- 收获是多向的：学员拿到云原生实战经验与远程协作能力，项目侧拿到新维护者，社区侧拿到更低的参与门槛。
- 完整结业名单共 27 条导师项目记录，全部公开在 [cncf/mentoring](https://github.com/cncf/mentoring) 仓库，可按项目、导师、学员检索。
- 学员反馈里反复出现的三个关键词是：社区响应速度、导师的耐心、以及「第一次给开源提交代码」的心理门槛被跨过。

## 导读

这是一篇典型的社区公告：CNCF 公布最新一期 LFX 导师制（LFX Mentorship）的结业名单，并用几段学员自述展示「实习到底做了什么」。文章价值不在结论，而在样本——你能看到 2022 年云原生项目真实需要什么样的贡献，以及一个新人从读文档到合并 PR 的路径长什么样。如果你在考虑参与下一期，或者你的项目想申请成为导师项目，这篇可以作为预期管理的材料。

---

经过一个激动人心的春季学期，又有 36 位实习生从 CNCF 资助的最新一期 LFX 导师制项目中结业！本轮共有 15 个 CNCF 毕业、孵化与沙箱项目参与，包括 Chaos Mesh、Kubernetes、KubeEdge 和 Pixie 等。

关于具体项目、导师以及顺利完成项目的学员，更多细节见下文，也可在 [GitHub](https://github.com/cncf/mentoring) 上查看。

> 💡 **译注**：LFX 导师制是 Linux 基金会面向开源项目的带薪远程实习计划，CNCF 为其名下的云原生项目买单。它之所以重要，不是因为「培养新人」这种口号，而是因为它解决了一个结构性难题：沙箱与孵化阶段的项目往往只有一两位核心维护者，缺人做那些「重要但不紧急」的活——补 e2e 测试、适配新运行时、修边缘平台的兼容性。这些任务正好适合有导师带、有三个整月专注时间的实习生，于是实习生的产出直接变成了上游代码，而项目也借机把「一次性贡献者」转化成「潜在维护者」。顺带一提，原文本身有两处不一致：标题写「夏季」「27 位」，正文写「春季学期」「36 位实习生」。本文按原文照译，不做统一——读这类社区公告时，具体数字以官方 mentoring 仓库的名单为准。

## 实习生档案精选

### Cluster API Google Cloud Platform（CAPG）

*这次导师制的主题是为 CAPG 增加 GPU 支持。对 Google Cloud Platform 而言，目前它支持的是 NVIDIA GPU。所以我们先规划路线图，梳理加入 GPU 支持需要哪些步骤。第一件事是做一个带 GPU 驱动的操作系统镜像，好让虚拟机里的 GPU 能被用起来。为此我们提交了这个 PR，主要是加 packer 配置文件，让镜像构建时带上 NVIDIA GPU 驱动。接着我们改 CAPG 的 API，使得在 GCP 上创建带 GPU 的虚拟机所需的字段可以被声明。之后我们为新 API 变更补上校验与 webhook，保证进来的请求会被正确校验。最后我们加了单元测试和端到端测试，这样主分支上的软件是经过完整测试的。*

**学员**：[Aniruddha Basak](https://twitter.com/aniruddha_2000)（[*博客*](https://aniruddhab.home.blog/2022/09/25/my-lfx-mentorship-experience-contributing-to-custer-api-gcp/) 记录了实习经历）

**导师**：Davanum Srinivas、Carlos Tadeu Panato Junior、Richard Case

> “几个月前我从没想过要做 LFX。让我一直有动力、一直贡献下去的是这个很棒的社区和这些项目。一开始为了熟悉项目，导师让我用 Cluster API 在 GCP 上起一个普通的 Kubernetes 托管集群，并读文档。整个导师制期间，Dims、Richard 和 Carlos 帮我跨过了各种挑战，也给了我动力和热情去突破边界、每天学新东西。这段经历不仅让我成为更好的云原生开发者，也让我在解决真实工程问题方面成为更好的思考者。用两个词概括我的 LFX 体验：fabulous 和 wonderful。最后但同样重要的是，如果没有我的同期学员 Subhasmita，以上都不完整。”

### Karmada

*Karmada Dashboard 是 Karmada 的通用 Web 控制面板。Karmada 是一个多集群管理项目。*

**学员**：[Rupesh Gelal](https://rupeshgelal.com.np/)

**导师**：Ren Hongcai

> “在 LFX 导师制期间，我研究并阅读了大量相关领域的存量代码。同样地，我一边写代码一边反复重构。这显著提升了我的编程能力。
>
> 最喜欢的部分：远程参与项目、弹性工作时间、获得新技能（沟通、创造性思考、解决问题）、有机会独立工作。
>
> 有挑战的部分：时间管理、偶尔的沟通不畅、整个过程里需要自己保持动力。”

### Karmada

*Karmada Dashboard 是 Karmada 的通用 Web 控制面板。我的任务是在 Figma 里为 Dashboard 设计三个页面——FederatedResourceQuota、SearchRegistry 和 MultiClusterIngress——根据反馈多轮迭代改进，然后用 ReactJS 把它们开发出来，并抽成可复用的 UI 组件。*

**学员**：[Shwet Khatri](https://www.linkedin.com/in/shwet-khatri-4ab216196/)（[*博客*](https://medium.com/@shwetkhatri/my-journey-in-lfx-mentorship-program-summer22-39d861c97313) 记录了实习经历）

**导师**：Hongcai Ren、Chinmay Mehta

> “我在 Karmada 社区度过了很棒的时光，社区成员在整个过程中一直支持和帮助我。能远程、跨地域协作构建开源软件，是非常好的体验。我在很短的时间里从他们身上学到很多，并且一定会继续学习和贡献。LFX 导师制确实是为帮助开发者而设计的——其中很多人是第一次做开源贡献者——它提供必要的技能和资源去学习、试验，并有效地为开源社区做贡献。”

### KubeArmor

*我做的方向是 KubeArmor 的 probe 工具。这个 probe 工具的用途是根据当前环境提供 KubeArmor 的各种信息：当前环境是否支持 KubeArmor、KubeArmor 当前运行模式、KubeArmor 使用的 enforcer、环境中由 KubeArmor 接管的 Pod、应用到这些 Pod 上的策略等等。*

**学员**：[Esther Adenekan](https://www.linkedin.com/in/esther-adenekan-2949549a/)（[*博客*](https://medium.com/@adenekanesthertomi/my-lfx-mentorship-experience-67be5696c137#e986-e17dda3b60e7) 记录了实习经历）

**导师**：Rahul Jadhav、Barun Archarya、Ankur Kothiwal

> “这是我第一次做开源贡献，我必须说体验非常棒。刚开始时我对项目了解很少，但导师们极其热心和支持，文档也很出色，所以我很快就上手了。另外 Slack 社区是我见过响应最快的，他们有问题就答、有 bug 就修。这让我觉得很舒服，于是我决定继续给这个项目做贡献。”

### KubeArmor（OpenShift 支持）

*KubeArmor 是一个云原生运行时安全执行系统，它在系统层面限制容器与节点（虚拟机）的行为，例如进程执行、文件访问和网络操作。KubeArmor 借助 Linux 安全模块（LSM），如 AppArmor、SELinux 或 BPF-LSM。这次导师制的目标是让 KubeArmor 兼容 Red Hat OpenShift 容器平台。KubeArmor 需要借助机器上运行的容器运行时与集群中的机器通信。KubeArmor 支持 docker、containerd、k3s 等容器运行时，但不支持 RHEL 机器上的 cri-o。Red Hat OpenShift 容器平台跑在 RHEL 机器上，要与之通信就必须支持 cri-o。*

**学员**：Vikas Verma

**导师**：Rahul Jadhav、Barun Acharya、Ankur Kothiwal

> “导师制体验非常棒。我有机会在开源项目上跟导师一起工作，而且项目主攻安全方向。我开始导师制时刚通过 CKS，所以有机会从安全角度更深入地探索 Kubernetes。我学到了 Go、OpenShift 平台、RHEL 操作系统、容器运行时和 LSM。导师们很棒，非常有耐心、非常支持，跟他们一起头脑风暴收获很大。这三个月很精彩。”

### Kyverno

*Pod Security admission（PSa）是一个内置方案，为 Pod 应用不同隔离级别的 Pod Security Standards。随着 Kubernetes v1.25（2022 年 8 月）发布，一个重要变更就是移除 PodSecurityPolicy，并让 Pod Security Admission 正式 GA。*

*一旦为命名空间启用 PSa，配置的 Privileged、Baseline 或 Restricted 级别就会作用于该命名空间内所有 Pod 与工作负载。级别通过命名空间上的标签配置，无法选择特定 Pod 或特定控制项来做细粒度策略。*

*我的任务是创建一条新的 Kyverno 规则，使其能与 PSa 集成，并通过细粒度检查等能力扩展 PSa。*

**学员**：[Hyok Il KIM](https://medium.com/@altariah007)（[*博客*](https://medium.com/@altariah007/experience-as-a-lfx-mentee-at-kyverno-d470e6ddb159) 记录了实习经历）

**导师**：Shuting ZHAO

> “在这个项目上工作是一段有洞见也有挑战的经历。再次非常感谢所有 Kyverno 维护者的帮助与热情支持。我把这段导师制经历当作我开源旅程的起点，一定会继续为 Kyverno 和其他项目做贡献。”

### OpenELB

*OpenELB 是一个开源负载均衡器实现，用于在裸金属、边缘和虚拟化环境中暴露 Kubernetes 的 LoadBalancer 类型 Service。本项目旨在让 OpenELB 支持 BGP 策略，借助 GoBGP 的策略特性来控制路由通告。这个特性在其他 BGP 实现里有时也叫 Route Map。*

**学员**：[Amal Thundiyil](https://www.linkedin.com/in/amal-thundiyil/)（[*博客*](https://amalthundiyil.hashnode.dev/linux-foundation-mentorship-22-with-openelb) 记录了实习经历）

**导师**：Chauncey Jiang、Yunkang Ren、Feynman Zhou

> “在 K8s 控制器、CRD 和一个涉及网络概念的项目上工作非常有趣。过程中有不少曲折，但最终把所有东西整合起来并落地了。所有导师一路都极其热心、响应及时，我真心感谢他们花时间和精力指导我完成这个项目 🚀。后会有期，我会带着新的 PR 和新的进展再来 😁。再见 👋。”

## 完整结业名单

| 导师项目 | 导师 | 学员 |
| --- | --- | --- |
| CNCF – Crossplane: 为从私有 registry 拉取包编写文档并增加自动化测试 | Daniel Mangum、Jared Watts | Parul Sahoo |
| CNCF – Crossplane: 在 Pull Request 中报告 CustomResourceDefinition schema 的破坏性变更 | Jared Watts、Muvaffak Onuş | Ruhika Bulani |
| CNCF – Devfile: 在 spec API 中支持 Compose 文件 | Mario Loriedo | Ishan Shanware |
| CNCF – Devfile: 增加语法糖以指定启动时部署的组件 | Mario Loriedo | Rajib Mitra |
| CNCF – Karmada: 集群资源建模 | Ren Hongcai | Dezhi Yu |
| CNCF – Karmada: 设计与开发 FederatedResourceQuota、SearchRegistry 与 MultiClusterIngress | Ren Hongcai、Chinmay Mehta | Shwet Khatri |
| CNCF – Karmada: 开发 Override policy、Resource Binding、Work 页面 | Ren Hongcai、Chinmay Mehta | Jun Xiang |
| CNCF – Karmada: 开发 Propagation policy、Settings、About 页面 | Ren Hongcai、Chinmay Mehta | Rupesh Gelal |
| CNCF – KubeArmor: 扩展 kArmor 以包含 KubeArmor 配置 | Rahul Jadhav、Ankur Kothiwal、Barun Acharya | Esther Oluwatomi Adenekan |
| CNCF – KubeArmor: 支持 OpenShift | Rahul Jadhav、Ankur Kothiwal、Barun Acharya | Vikas Verma |
| CNCF – Kubernetes: 为 Cluster API Provider GCP（CAPG）增加 GPU 支持 | Richard Case、Carlos Panato、Davanum Srinivas | Aniruddha Basak |
| CNCF – Kubernetes: Cluster API Provider GCP | Richard Case、Carlos Panato、Davanum Srinivas | Subhasmita Swain |
| CNCF – Kyverno: CLI 测试 schema 与增强 | Chip Zoller、Vyankatesh Kudtarkar | Prateek Nandle |
| CNCF – Kyverno: 把 Kubernetes Pod Security 与 Kyverno 集成 | Shuting Zhao | Hyokil Kim |
| CNCF – Kyverno: Kyverno SLSA 3 | Jim Bugwadia | Zahid Ur Rehman |
| CNCF – Meshery: 云原生演练场 | Lee Calcote、Aditya Chatterjee | Debopriya Bhattacharjee |
| CNCF – Meshery: Design Configurator | Lee Calcote、Ashish Tiwari | Aritra Sur |
| CNCF – OpenELB: 为 OpenELB 提供管理 EIP 与 IP 池的 Web UI | Feynman Zhou、Changjiang Li、Yunkang Ren | Anurag Pathak |
| CNCF – OpenELB: 在 OpenELB 中支持 BGP 策略 | Feynman Zhou、Chauncey Jiang、Yunkang Ren | Amal Thundiyil |
| CNCF – Service Mesh Performance: 实现 MeshMark | Lee Calcote、Abhishek Kumar | Gaurav Chadha |
| CNCF – Thanos: 实现统一端点发现 | Bartlomiej Płotka、Saswata Mukherjee | Srushti Sapkale |
| CNCF – Tremor: pipeline 的卫生化错误处理与校验 | Heinz Gies、Matthias Wahl | Carol Geng |
| CNCF – Tremor: 可插拔日志 | Darach Ennis、Ramona Łuczkiewicz | Rebecca Abli |
| CNCF – Volcano: 官网文档增强 | Lei Wu、Liang Tang | Jiaojiao Wu |
| CNCF – Volcano: Volcano 可扩展性增强 | Lei Wu、Liang Tang | Jiahuan Chen |
| CNCF – WasmEdge: 在 WasmEdge 中实现类 Tokio 的异步运行时 | Michael Yuan | Heng Zhang |
| CNCF – WasmEdge: 在 WasmEdge 中支持 Durable Objects（DO） | Michael Yuan | Richard Chien |

---

## 总结

- **产出是真实的上游功能，而非练手作业。** CAPG 的 GPU 支持要改 API、加 webhook、补 e2e；KubeArmor 要新增 cri-o 运行时适配才能跑在 OpenShift 上；OpenELB 要接 GoBGP 的策略模型。这些任务都有明确的验收标准，糊弄不过去。
- **项目需求与实习生能力是双向匹配的。** 沙箱项目缺的是「有边界、可并行、不阻塞主干的增量工作」，实习生缺的是「有人 review、有明确入口」的题目，两者刚好互补。
- **导师的时间投入是真正的瓶颈。** 每期能开多少题目，取决于有多少维护者愿意在三个月里持续做 code review 和答疑，而不取决于申请人数。
- **远程协作能力是副产品也是硬通货。** 学员自述里反复出现时间管理、沟通不畅、自我驱动，这些恰恰是分布式团队最看重的能力。
- **从「一次贡献」到「持续贡献」的转化率才是衡量指标。** 多位学员明确表示会继续提交 PR，这比结业名单的人数更能说明项目是否真的受益。

一句话概括：LFX 导师制是 CNCF 用「带薪三个月 + 一位维护者」把新人变成贡献者的流水线，文章公布的是这一期的产出样本。
