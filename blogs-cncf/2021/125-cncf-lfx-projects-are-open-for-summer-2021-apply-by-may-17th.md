# CNCF LFX 项目开放 2021 夏季学期申请 —— 5 月 17 日截止！

> 原文标题：CNCF LFX Projects are Open for Summer 2021 – Apply by May 17th!
> 原文链接：https://www.cncf.io/blog/2021/05/04/cncf-lfx-projects-are-open-for-summer-2021-apply-by-may-17th/
> 发布日期：2021-05-04
> 原文作者：Chris Abraham

---

## 核心要点

- CNCF 参与 LFX 2021 夏季学期，周期为 **6 月 1 日 – 8 月 31 日**，共 **13 个**毕业/孵化/沙箱项目、**17 个**项目 idea。
- 申请截止 **5 月 17 日**，必须在 [LFX 平台](https://mentorship.lfx.linuxfoundation.org/#projects)提交；申请结果 **5 月 31 日**前通知到学员。
- 名额集中度更高：KubeEdge、Kubernetes WG Policy、OpenEBS、Thanos、Tremor 各 2 个，其余 8 个项目各 1 个（原文称 17 个 idea，清单中实际列出 18 条）。
- 语言分布很分散：Go 仍是主流，但 CoreDNS 涉及 DNS/TLS 证书管理，TiKV 的 Node client 要 JavaScript/TypeScript + Rust，Thanos 的 Block Viewer 要 React/TypeScript，Tremor 的两个课题是 Rust + 编程语言设计/UX 写作。
- 有一类课题几乎不写代码：Tremor 的「Web 重设计」要 UX/UI、技术写作与文档工程；KubeEdge 的「改进官网」要 JavaScript 与内容能力。这类反而是简历差异化最大的入口。

## 导读

这是一份季节性的「招生启事 + 课题清单」：前半段给时间线和申请规则，后半段把 18 个课题逐条列出，每条带描述、推荐技能、导师和上游 issue。它回答的是「2021 年夏天有哪些活可以干、我够不够格、该从哪个 issue 入手」。读完之后你应该能直接筛出 2–3 个候选——建议先看「推荐技能」，再点开上游 issue 读讨论，因为技能不匹配的申请基本没有胜算。把这份清单当技术雷达读也成立：这批 idea 的高频词，就是当时 CNCF 生态的欠账清单。

---

CNCF 为 [LFX](https://mentorship.lfx.linuxfoundation.org/) 夏季学期准备了一份很强的项目阵容，学期时间为 6 月 1 日至 8 月 31 日。共有 13 个毕业、孵化和沙箱项目参与，提供 17 个项目 idea 供学员认领。

LFX 是一个平台，让组织能为有兴趣参与开源项目的开发者提供带薪实习与导师指导。

如果你对下面某个项目（GitHub 上同样有）感兴趣，可以在 **5 月 17 日**之前直接在 [LFX 平台](https://mentorship.lfx.linuxfoundation.org/#projects)申请。

学员会在 **5 月 31 日**前收到申请结果通知。

如有任何疑问，欢迎直接联系我们，或到 [CNCF Slack](https://slack.cncf.io/) 的 `#mentoring` 频道提问。

\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_

[前往 LFX 平台](https://mentorship.lfx.linuxfoundation.org/#projects)，申请下面这些 [CNCF 项目](https://github.com/cncf/mentoring/blob/master/lfx-mentorship/2021/02-Summer/README.md#participating-projects)中的任意一个！

> 💡 **译注**：这份清单为什么每条都要标「推荐技能」和「上游 issue」？因为 LFX 的申请不是投简历，而是**对着一个具体 issue 投标**。导师想看到的是你读过讨论、能在 issue 里说出可行的切入点。所以正确用法是反过来的：先按技能筛出 2–3 个候选，再把对应 issue 的讨论串读完，在申请里用一两句话说明你打算怎么切。跳过这步直接海投，几乎必然落空。

### **Buildpacks**

#### [*在 OCI 镜像中嵌入源码元数据*](https://mentorship.lfx.linuxfoundation.org/project/25ea21de-7f06-43ae-a4a6-52262ce1193c)

- 描述：作为使用 `pack` 的 buildpack 用户，我希望能够检查最终的应用镜像，确定代码来自哪里，以及用的是哪个版本（需考虑 SCM 系统）。
- 推荐技能：Golang、Docker（容器）
- 导师：Javier Romero（@jromero）
- Issue：<https://github.com/buildpacks/pack/issues/1139>

### **CoreDNS**

#### [*为基于 DNS 的证书管理增加 ACME 协议支持*](https://mentorship.lfx.linuxfoundation.org/project/beb3a680-3f78-4716-b072-7f547cf417ab)

- [CoreDNS](https://github.com/coredns/coredns) 是一个面向服务发现的云原生 DNS 服务器。它最为人知的身份是 Kubernetes 的默认 DNS 服务器，但也能处理 Kubernetes 集群内外的许多其他场景，让基础设施管理更容易。证书管理就是其中之一。本项目要提供 ACME 协议支持，使得通过 CoreDNS 进行自动证书管理成为可能。更多细节与讨论见 <https://github.com/coredns/coredns/issues/3460>。
- 推荐技能：Golang、DNS、TLS、证书管理
- 导师：Yong Tang（@yongtang）、Paul Greenberg（@greenpau）
- Issue：<https://github.com/coredns/coredns/issues/3460>

### **Cortex**

#### [*Cortex 配置的 Cue 支持与校验*](https://mentorship.lfx.linuxfoundation.org/project/faccbbff-f651-4bc5-a825-be0f395315c9)

- 描述：[Cortex](https://github.com/cortexproject/cortex) 是一个云原生、兼容 Prometheus 的监控系统，由一组微服务组成，可以组合成适配多种用例的架构。但这种灵活性也会让配置文件变得复杂。应对这种复杂性的一个办法是给配置提供一等公民的校验支持，这正是 [Cue](https://cuelang.org/) 的用武之地。Cue 把数据校验做成语言特性，并且对 Go 有良好的支持。我们认为，让 Cortex 可以用 Cue 来配置，并为 Cortex 的配置文件及其他 Cortex 专属文件类型编写一份 Cue 规范，是提升项目易用性的好方向。
- 推荐技能：Golang
- 导师：Jacob Lisi（@jtlisi）
- Issue：<https://github.com/cortexproject/cortex/issues/4095>

### **Keptn**

#### [*支持通用 webhook 执行*](https://mentorship.lfx.linuxfoundation.org/project/38cafd48-6ffb-44e8-9ed1-5c467bc69fd2)

- 描述：作为用户，我希望能够通过注册在 Keptn 事件上的 webhook 调用任意 URL，从而与 Keptn 之外的系统交互。因此我希望有一套模板机制来定义 payload，以便与外部系统交互。
- 推荐技能：golang
- 导师：Jürgen Etzlstorfer（@jetzlstorfer）
- Issue：<https://github.com/keptn/keptn/issues/3822>

### **Kyverno**

#### [*通过 Kyverno CLI 测试 mutate 与 generate 策略*](https://mentorship.lfx.linuxfoundation.org/project/9ddced83-279c-460d-869a-3f92e9c98c2c)

- 描述：Kyverno 是一个 Kubernetes 原生的策略管理器，也能用在 CI/CD 流水线中。本项目将扩展 Kyverno 命令行工具，使其支持 mutate 与 generate 规则，补充更多 E2E/单元测试，并基于测试结果产出测试报告。
- 推荐技能：Golang、单元测试与功能测试
- 导师：Shuting Zhao（@realshuting）、Jim Bugwadia（@JimBugwadia）
- Issue：<https://github.com/kyverno/kyverno/issues/1821>

### **KubeEdge**

#### [*重构 cloudStream，改为透传请求而不是解析 Web 路径*](https://mentorship.lfx.linuxfoundation.org/project/446813c7-f2a6-4d81-ac64-ba407333fabe)

- 描述：edgestream 用于处理来自 apiserver 的请求，再通过隧道把请求转发给 edged。我们要找到一种办法，通过 hijack 机制来透传请求，而不是手工解析 Web 路径。
- 推荐技能：Golang、Kubernetes、KubeEdge
- 导师：Fei Xu（@fisherxu）
- Issue：<https://github.com/kubeedge/kubeedge/issues/2756>

#### [*改进 KubeEdge 官网*](https://mentorship.lfx.linuxfoundation.org/project/5ad92659-907e-45b6-8cac-e5531c4696bd)

- 描述：改进 KubeEdge 官网的设计与内容。
- 推荐技能：JavaScript、KubeEdge
- 导师：Kevin Wang（@kevin-wangzefeng）
- Issue：<https://github.com/kubeedge/website/issues/70>

### **Kubernetes 策略工作组（WG）**

*Kubernetes 策略工作组专注于开发让 Kubernetes 更安全、更易用的工具与方案。*

#### [*Falco Adapter*](https://mentorship.lfx.linuxfoundation.org/project/cab6e242-33d5-427d-a408-9adff1a95271)

- 描述：本项目将开发一个 adapter，用于在任意 Kubernetes 集群中运行 Falco，并周期性生成或更新 [Policy Report 自定义资源](https://github.com/kubernetes-sigs/wg-policy-prototypes/blob/master/policy-report/README.md)。候选人将学习 Kubernetes controller 与各类安全主题。
- 推荐技能：Linux、Golang、CLI、Kubernetes
- 导师：Jim Bugwadia（@JimBugwadia）
- 上游 Issue（URL）：<https://github.com/kubernetes-sigs/wg-policy-prototypes/issues/51>

#### [*Image Scanner Adapter*](https://mentorship.lfx.linuxfoundation.org/project/e88fb12c-5943-4c16-becc-83b449b15e9f)

- 描述：本项目将开发一个 adapter，用于在任意 Kubernetes 集群中运行镜像扫描工具（如 Clair 或 Trivy），并周期性生成或更新 [Policy Report 自定义资源](https://github.com/kubernetes-sigs/wg-policy-prototypes/blob/master/policy-report/README.md)。候选人将学习 Kubernetes controller、镜像安全与管理，以及 Kubernetes 自定义资源。
- 推荐技能：Linux、Golang、CLI、Kubernetes
- 导师：Jim Bugwadia（@JimBugwadia）
- 上游 Issue（URL）：<https://github.com/kubernetes-sigs/wg-policy-prototypes/issues/54>

### **OpenEBS**

#### [*为 OpenEBS 提供默认 Kyverno 策略*](https://mentorship.lfx.linuxfoundation.org/project/35b9d57a-fc2c-4b49-a5b3-9a5cf74af66c)

- 描述：Kyverno 是一个 Kubernetes 原生策略管理器，可以替代 PodSecurityPolicies。目前 OpenEBS 的 Helm chart 为许多存储引擎配置了 PSP。本项目要把这些 PSP 转成对应的 Kyverno 策略。OpenEBS 存储引擎还使用了一个自定义的准入 webhook 校验器，项目范围可以扩展到用 Kyverno 策略替换这些自定义校验器。
- 推荐技能：Golang、单元测试与功能测试
- 导师：Kiran Mova（@kmova）、Prateek Pandey（@prateekpandey14）
- Issue：<https://github.com/openebs/openebs/issues/3385>

#### [*在 OpenEBS hostpath Local PV 上强制 XFS 配额*](https://mentorship.lfx.linuxfoundation.org/project/7cd6af42-6f86-4a77-a077-304dc7d82134)

- 描述：OpenEBS Local PV hostpath 是目前 Kubernetes 上最简单易用的 Local PV 方案。很多应用使用 XFS 文件系统创建 Local PV。本项目要在 OpenEBS Local PV 的子目录上实现 XFS project quota，限制 Pod 不得超过通过 PVC 申请所分配的配额。
- 推荐技能：Golang、XFS、单元测试与功能测试
- 导师：Kiran Mova（@kmova）、Harsh Thakur（@realHarshThakur）
- Issue：<https://github.com/openebs/dynamic-localpv-provisioner/issues/13>

### **Racklet**

#### [*用树莓派这类通用计算硬件搭建数据中心的开源缩比模型*](https://mentorship.lfx.linuxfoundation.org/project/622bbf07-b001-470c-8da8-b714bb127183)

- 描述：“未来已经到来——只是分布得还不均匀。”——William Gibson
- 我们想介绍一个新开源项目的想法：Racklet。它是一个完整集成、树莓派形态的服务器机架与软件栈，目标是做超大规模数据中心的缩比模型。栈的所有层次都是 100% 的 OSS/OSH，并将与社区共同开发。它可以通过开放的 PCB 设计、3D 打印外壳和通用的现成硬件来复现。
- 我们希望降低成为云原生的门槛。Racklet 旨在以一种可触摸、有教育意义的方式，激发用户探索现代服务器架构如何工作。重点放在安全、知识共享、可扩展性与可移植性上。
- 目标是在概念上映射真实环境，并提供一条易获取、文档完善的路径，欢迎未来的人才进入云原生世界。
- 推荐技能：Go、Rust、Kubernetes、Linux、树莓派、API 与库设计、安全、文档、GitOps、嵌入式系统、电子、持续集成、虚拟化
- 导师：Davanum Srinivas（[@dims](https://github.com/dims)）
- 征求评论（RFC）说明（URL）：<https://docs.racklet.io/rfcs/0001-high-level-architecture.html>

### **Thanos**

#### [*增强 Block Viewer UI*](https://mentorship.lfx.linuxfoundation.org/project/3fee59ac-7716-4ad5-9282-ea63ccffea9b)

- 描述：Thanos BlockViewer UI 已被证明是 Thanos 项目可调试性叙事中不可或缺的一部分。它让管理员能以与厂商无关的方式查看对象存储中数据的精确状态。本项目要为这个 UI 增加更丰富的功能、上下文与操作，以提升可观测性并增强控制力。
- 推荐技能：React、TypeScript、Golang、对象存储
- 导师：Prem Saraswat（@onprem）、Lucas Servén Marín（@squat）
- Issue：<https://github.com/thanos-io/thanos/issues/3112>、<https://github.com/thanos-io/thanos/issues/3220>、<https://github.com/thanos-io/thanos/issues/3221>、<https://github.com/thanos-io/thanos/issues/3308>

#### [*用 OpenAPI 与 Protobuf 描述 API 定义*](https://mentorship.lfx.linuxfoundation.org/project/dfccf818-c7f7-4074-9e1b-2805698d9d89)

- 描述：为了改善 Thanos 的使用体验，我们希望用 protobuf/OpenAPI 定义我们的 API（HTTP 与 gRPC），并在官网上发布自动生成的文档。我们还希望用 protobuf 定义各组件的配置。这样用户就能借助文档、校验、类型检查乃至代码生成工具来高效使用我们的 API。项目期间我们还期待与 Prometheus 项目合作，在 Prometheus 一侧实现类似改进：https://github.com/cncf/mentoring/blob/master/summerofcode/2021.md#port-the-prometheus-api-to-openapi。此外，我们还希望为每个 Thanos 组件服务器做索引页，把这些资源暴露出来，方便调试。
- 推荐技能：Golang、Protocol Buffers、Yaml（：
- 导师：Bartlomiej Plotka（@bwplotka）、Prem Saraswat（@onprem）
- Issue：<https://github.com/thanos-io/thanos/issues/4102>

### **TiKV**

#### [*实现 Node client*](https://mentorship.lfx.linuxfoundation.org/project/eb96b91a-85c5-4ee5-aae4-46c9f10981e0)

- 描述：TiKV 是一个分布式 KV 数据库，支持 Rust、Golang、Java、C++ 和 Python 客户端，Node 客户端是最后缺失的一块。本项目将在 Rust 客户端之上实现 Node 客户端，做法与 Python 客户端、C++ 客户端相同。
- 推荐技能：JavaScript、TypeScript、Rust
- 导师：Liming Deng（@iosmanthus）、Andy Lok（@andylokandy）
- Issue：<https://github.com/tikv/tikv/issues/10054>

### **Tremor**

#### [*tremor-query 中的模块化子查询*](https://mentorship.lfx.linuxfoundation.org/project/de95a031-903b-4129-b34f-f39611fd176c)

- 描述：目前 Tremor 支持多种组合方式：把 pipeline 组合起来、函数组合，以及允许在可通过模块路径加载的外部模块中引用 query operator 的定义与常量。如果 Tremor 的模块化能力能完整延伸到查询语言，让不同子图可以被模块化并被多个查询复用，从而优化 Tremor 中面向流逻辑的复用，那就太好了。这需要扩展 Tremor 查询语言的模块支持，使其支持带参数的子图定义，这些参数可以被声明并在更高层的查询中使用。tremor-query 模块的现状见：https://docs.tremor.rs/tremor-query/modules/ 。本项目 idea 涉及设计子图模块的语法与语义，并对 lexer、语法、优化器与运行时做相应改动。它最适合对编程语言演进与设计感兴趣的候选人。
- 推荐技能：Rust、解析器、编程语言设计/实现（有兴趣即可）
- 导师：Darach Ennis（@darach）、Heinz N. Gies（@Licenser）、Matthias Wahl（@mfelsche）
- 上游 Issue（URL）：<https://github.com/tremor-rs/tremor-runtime/issues/940>

#### [*Tremor 网站重设计 —— 把 tremor 的线上形象做得更好*](https://mentorship.lfx.linuxfoundation.org/project/336820e5-b46e-4184-a7eb-8f0cb4dd18b4)

- 描述：作为早期阶段项目，我们一直倾向于先写清核心内容、尽快把材料补齐。这招有效，但副作用是内容散落在三四个地方（www、docs、rfcs 和课程材料）。结合 CNCF 的技术写作与学习最佳实践，请用你的 UX/Web 设计与技术写作专长来补我们在团队里欠缺的部分——让内容出色、用户体验卓越。下面是我们想到的一些改进方向，既不完整也不强制，欢迎更多建议：
- 把不同形态的内容统一到单一的整合主题与设计之下
- 便于导航（面包屑）
- 保留 markdown 作为数据录入方式（我们是程序员），并把设计分离出去（我们不是设计师，觉得这事实在太难）
- 一个干净、易导航、以用户体验为重的主题
- 与我们的 CI 和文档生成工具良好集成（可以理解为 docs 与内容的 GitOps）这个任务适合对全栈工程和完整软件开发生命周期感兴趣、并特别关注工程文档、Web 设计，以及如何把设计良好的内容以好的用户体验传达给他人的人——也就是运用优秀技术写作原则与面向技术内容消费者的内容管理系统 Web 设计。
- 推荐技能：UX/UI、技术写作、Web 设计、文档
- 导师：Darach Ennis（@darach）、Heinz N. Gies（@Licenser）、Matthias Wahl（@mfelsche）
- 上游 Issue（URL）：<https://github.com/tremor-rs/tremor-www-docs/issues/121>

### **Vitess**

#### [*为 Django 增加测试框架，确保与 Vitess 的兼容性*](https://mentorship.lfx.linuxfoundation.org/project/76f2edd5-0f1c-4755-90a1-41ee09fb4d4d)

- 描述：Vitess 是一套为 MySQL 做水平扩展的数据库集群系统。Vitess 的关键目标之一是在运行多个 MySQL 实例的同时模拟 MySQL 的行为，让 ORM 与框架能无缝工作。为此，我们希望增加一套完整的测试套件，以确保与 [Django](https://www.djangoproject.com/) 框架的兼容性。学员将进入分布式数据库的世界，理解一切是如何在没有让用户察觉到差异的情况下协同工作的。他们还会学到如何运行 Vitess，以及全面的测试技巧。
- 推荐技能：python、django、bash
- 导师：Manan Gupta（@GuptaManan100）
- Issue：<https://github.com/vitessio/vitess/issues/7905>

---

## 总结

- **时间窗口只有两周**：5 月 17 日截止、5 月 31 日出结果、6 月 1 日开学，从看到清单到提交申请不到半个月，犹豫的成本比投错还高。
- **技能匹配优先于项目名气**：18 条课题里 Go 是主流，但真正稀缺的是差异化技能——CoreDNS 要 DNS/TLS、TiKV 要 JS/TS 叠 Rust、Thanos Block Viewer 要 React/TypeScript、Tremor 要编程语言设计与 UX 写作。选一个你真有一手的，比系统性海投有效。
- **选题看「有没有一条已被讨论过的上游 issue」**：每条都挂了 issue 链接，这些讨论串是现成的方案草图，也是申请材料里唯一能证明你读过代码的地方。Racklet 用的是 RFC 而非 issue，说明它连方案都还在讨论中，切入点更宽也更模糊。
- **不写代码的课题是真实存在的**：Tremor 的 Web 重设计、KubeEdge 的官网改进都明确要设计/写作能力，导师并不指望你会写 Rust。对非工程背景的人是低成本入场券。
- **边界**：这是 2021 年夏季批次的具体清单，项目、导师、名额、截止日期都只对那一批有效；LFX 的机制（按学期开放、平台上按课题投标）长期有效，但这份清单不能当常设目录查。
- **容易踩的坑**：把「推荐技能」当硬门槛而放弃。多个课题明确写了「有兴趣即可」或「初学者亦可」，导师真正看的是学习意愿与已经动过手的证据。
