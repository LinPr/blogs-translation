# CNCF 祝贺 36 名实习生完成 LFX 春季学期项目

> 原文标题：CNCF congratulates 36 successful interns with Spring Term LFX Program!
> 原文链接：https://www.cncf.io/blog/2022/07/07/cncf-congratulates-36-successful-interns-with-spring-term-lfx-program/
> 发布日期：2022-07-07

---

## 核心要点

- 2022 春季学期 CNCF 资助的 LFX Mentorship 项目共有 36 名实习生结业。
- 本轮有 15 个 CNCF 项目参与，覆盖 Graduated、Incubating、Sandbox 三个成熟度层级。
- 参与项目包括 Chaos Mesh、Kubernetes、KubeEdge、KubeVela、Karmada、Kyverno、Pixie、Tremor、Vitess、WasmEdge 等。
- 一个项目可以同时开多个课题：Karmada 一次开了 4 个（Dashboard、控制器扩展性、get 命令重构、调度框架重构）。
- 产出覆盖范围很广：从 katacoda 教学场景、e2e/CLI 测试、OpenTelemetry exporter，到 SLSA level 3 合规与 MySQL 函数解析。

## 导读

这是 CNCF 的例行结业公告，但里面藏着两份有用的清单：一份是各项目实习生的自述，另一份是 36 个课题的完整表格（项目、导师、实习生）。前者让你看到「参加一次 LFX 到底做什么、成长在哪」，后者是一张可以直接参考的样本——如果你的项目想在下一轮开课题，可以从这些题目的颗粒度（一个 PR 能收尾的、带明确验收标准的）反推自己该怎么写提案。读完你能知道这轮谁参与、做了什么、以及下一轮该往哪个方向报题。

---

经过一个充实的春季学期，36 名实习生从 CNCF 资助的最新一期 LFX 导师项目（LFX mentorship program）中结业！这一轮有 15 个 CNCF 的 Graduated、Incubating 与 Sandbox 项目参与，包括 Chaos Mesh、Kubernetes、KubeEdge、Pixie 等。

关于成功完成项目的 CNCF 项目、导师与学生的更多细节，见下文以及 [GitHub](https://github.com/cncf/mentoring)。

> 💡 **译注**：为什么 CNCF 每年都要发一篇这样的「结业名单」？因为在开源项目里，导师制是唯一能稳定把「使用者」变成「维护者」的通道——代码贡献者的流失率极高，而一个被维护者手把手带过 3 个月的实习生，几乎必然会留下持续的提交记录。这篇文章里每个课题的描述其实都在回答同一个问题：这个项目当前最缺人手的、且新人能在 3 个月内独立完成的工作是什么。读这份名单，比读项目的 roadmap 更能看出项目此刻真实的瓶颈。

## 实习生档案精选

### KubeVela

*增强 KubeVela 的多集群可观测性*

**学员**：[Kunshuai Zhu](https://github.com/JooKS-me)（[博客](https://www.jooks.cn/posts/records-of-participation-in-lfx-mentorship-in-kubevela-community/)，记录实习经历）

**导师**：Jianbo Sun & Da Yin

*"这次参加 LFX Mentorship 是一次很棒的体验，不仅导师给了非常耐心的指导，我还在 KubeVela 社区里认识了很多友善的朋友。这段经历让我对云原生和 KubeVela 学到了很多，也把我真正带进了 KubeVela 社区。"*

### Vitess

*MySQL 函数的解析支持*

**学员**：[Kushal Kumar](https://twitter.com/_ill3gal_)（[博客](https://vitess.io/blog/2022-06-01-lfx-experience/)，记录实习经历）

**导师**：Manan Gupta

*"我在 CNCF 的 Vitess 项目上的经历非常棒。我从社区里学到很多，建立了人脉，也获得了宝贵的经验（技术的和有趣的），这些在将来一定会帮到我。"*

### KubeEdge

*本项目旨在打造一个开放平台以支撑边缘计算，把原生容器化应用编排能力延伸到边缘主机上。它构建在 Kubernetes 之上，为云与边之间的网络、应用部署和元数据同步提供基础支撑设施。*

**学员**：[Nilisha Jaiswal](https://twitter.com/nilu_jais)

**导师**：Fisher Xu

*"这段旅程收获颇丰。这 3 个月充满了学习新东西、钻研问题、读文档，以及处理一路上冒出来的意外障碍。了解 KubeEdge 很有意思。我甚至弄清了像 Linux Foundation 这样的开源组织是如何运作、如何构建这些影响数十亿人生活的项目的。这次机会让我成为更好的沟通者、更适应时区协作、也成为更好的开源贡献者。它让我意识到开源不只是代码，还关乎社区。"*

### Kubernetes：Gateway API

*Gateway API 是 Kubernetes Ingress 与 Service 网络能力的演进，目标是升级和改进这些 API。本课题要做一次文档评估，帮我们制定改进文档的计划。具体来说，我要审视内容组织、语言与概念的清晰度，确保它对实现者和最终用户都尽可能易读。我与导师以及项目的维护者一起工作，一个延伸目标是把我们评估阶段得出的改动真正落地。*

**学员**：[Meha Bhalodiya](https://twitter.com/mehabhalodiya)（[博客](https://medium.com/@mehabhalodiya/experience-of-lfx-mentorship-for-cncf-kubernetes-673417f125c8)，记录实习经历）

**导师**：Nate Waddington, Nick Young

*"除了技术层面的东西，这次辅导还帮我提升了软技能，让我成为更好的沟通者（我觉得这有时比写代码本身更重要），而这一切最终让我成为更好的开源公民。"*

### Kyverno

*Kyverno 是一个 Kubernetes 原生的策略引擎，用于加固和自动化 Kubernetes 配置。一条 Kyverno 策略就是一组规则的集合。每条规则由 validate、mutate、generate 或 verify image 声明组成。Kyverno CLI 的 test 命令用于验证策略行为是否符合预期。在我参加 LFX Mentorship 之前，test 命令只支持测试 validate 与 mutate 两类规则。我的课题是把 test 命令扩展到也支持测试 generate 类规则。这项增强还包括为之前未被覆盖的 generate 规则策略编写测试 YAML。*

**学员**：[Shubham Nazare](https://twitter.com/shubham_4443)（[博客](https://shubham4443.hashnode.dev/my-experience-in-lfx-mentorship-spring-22-program)，记录实习经历）

**导师**：Prateek Pandey, Vyankatesh Kudtarkar

*"导师项目在 3 月 1 日正式开始。每周四，Kyverno 社区会在 Zoom 上开贡献者会议，所有贡献者讨论各自的工作、项目和后续版本。我的第一次贡献者会议上，一位维护者介绍了当时在线的所有被录取学员。大家都很热情，对我们非常友好。我和导师约定每周五开一次会，同步进展、讨论遇到的问题。我需要跳出常规思路，因为 generate 类规则的实现方式与其他规则类型差别很大。导师让我准备一份设计方案，并在贡献者会议上向所有维护者做演示以获得批准。说实话我相当紧张，因为我以前从未在这么多人面前做过演示。幸运的是，演示进行得非常顺利。在演示并获得批准以及一些小的修改意见之后，我进入了实现阶段，也就是编码阶段。我在代码库里摸索，一步一步推进。这并不像听起来那么容易，因为代码库很庞大，虽然看起来结构清晰，第一次读仍然相当复杂。在这段时间里，我的导师给了我极大的帮助。在成功做出初始概念验证之后，我在贡献者会议上做了成果演示。大家都称赞了我的工作，那感觉真的很好。在导师项目接近尾声时，我的 PR 被合并了——当你 3 个月的努力终于落地时，那种感觉无法用语言形容！这次导师项目是一段我永远不想结束的美妙旅程。我学到了很多技术，比如 Kubernetes、大型项目一般如何运作，更重要的是，我结识了在这个领域经验丰富的人。我的导师鼓励我继续做开源贡献。"*

### Kyverno

*我的课题是改善 Kyverno 的安全态势、OSSF Security Scorecard 评分与流程。我还开发了一个 provenance 生成工具，帮助 Kyverno 达到 SLSA level 3 合规。*

**学员**：[Shubham Gupta](https://wryonik.netlify.app/)

**导师**：Jim Bugwadia

*"我很高兴能得到这个机会，并在导师期间学到了很多。参与这个项目、接受 Jim Bugwadia 的指导，是一段极好的经历。我们每周开同步会，讨论项目进展，解决我在实现过程中遇到的阻塞。"*

### Kyverno

*Kyverno 是为 Kubernetes 设计的策略引擎。有了 Kyverno，策略以 Kubernetes 资源的形式管理，编写策略不需要学习新语言。Kyverno 策略可以 validate、mutate、generate Kubernetes 资源，并确保 OCI 镜像供应链安全。Kyverno CLI 可在 CI/CD 流水线中测试策略、校验资源。*

**学员**：Oshi Gupta（[博客](https://dev.to/oshi36/my-lfx-mentorship-with-kyverno-35jo)，记录实习经历）

**导师**：Prateek Pandey 和 Vyankatesh Kudtarkar

*"作为 LFX 学员参与 Kyverno，是我最美好的经历之一。这是我第一次参与这么大的项目。我非常感谢我的导师、维护者和 Kyverno 社区，每当我卡住时他们都给予支持。"*

### Pixie

*我在 LFX Mentorship 的课题是给 Pixie 增加 AMQP 协议的消息解析支持。我需要开发一套机制：以 Pixie 的 eBPF 探针抓到的原始二进制流为输入，输出解析后的消息以及相关头部与元数据，交给 Pixie UI。这样开发者就能用 Pixie 监控 Pod 之间通信的 AMQP 消息。*

**学员**：Anubhav Choudhary

**导师**：Yaxiong Zhao

*"我的 LFX Mentorship 体验非常棒。过去几个月我学到的东西，靠自己学哪怕花两倍时间也学不到。LFX Mentorship 对每个新手开发者都是很好的机会。强烈推荐。"*

### Service Mesh Performance

*我参与 Layer5 项目的前端开发。我为 MeshMap UI 做贡献，学到了很多前端开发的概念与技术，例如 Reactjs、cytoscape、Figma 和 Javascript 等等。*

**学员**：[Nikhil Sharma](https://www.linkedin.com/in/nikhil-sharma-7538961b2/)

**导师**：Lee Calcote

*"作为 LFX 学员，我在这个导师项目里的体验很好。我遇到了很多优秀的人，从他们的经历中学到了很多。我获得的知识无疑会在未来的职业中帮到我。我会强烈建议想提升技能的同学加入 LFX Mentorship。"*

### Tremor

*我把 tremor 的发布流程从一份长长的手工检查清单，用 github-actions 加一些 bash 脚本改造成了一键自动化。*

**学员**：Prashant（[博客](https://www.tremor.rs/blog/2022/06/03/LFX-Blog-Prashant)，记录实习经历）  
**导师**：Heinz N. Gies

*"能成为 Tremor 项目的一员是一段很棒的体验。社区的导师非常友好、乐于助人，在很多方面帮助我成长。我期待为更多开源项目做贡献！"*

### Tremor

*作为学员，我的任务是为 Tremor 事件处理系统增加对 ClickHouse 数据库的支持。目标是让事件能够被存入 ClickHouse 数据库。我需要设计一套尽可能用户友好的配置语法。这个课题同时涉及 Rust 和 SQL 知识。*

**学员**：[Sasha Pourcelot](https://twitter.com/scrabsha)（[博客](https://hackmd.io/@scrabsha/BJMaQKJu9)，记录实习经历）

**导师**：Matthias Wahl

*"每个人对我都非常友善。维护者们尽力营造一个友好、平和的工作环境。他们为我详细解释了他们软件内部是如何工作的，并对我写的代码给出了很多宝贵反馈。毫无疑问，这是我见过的最适合工作的环境。"*

### WasmEdge Runtime

*主要目标是跑通 miniruby，以提升整体运行时性能*

**学员**：yao bing

**导师**：Hung-Ying Tai

*"我很幸运能和导师们一起工作。他们给了我很多帮助，我学到了很多无法直接从书本或视频里获得的知识（比如性能测量方法）。感谢这次导师项目！！"*

> 💡 **译注**：上面三次出现的 Kyverno 课题、以及 Karmada 一口气开 4 个课题，反映的是同一件事：LFX 的课题颗粒度是按「一个新人 3 个月能独立交付」来切的，而不是按项目的大 roadmap 切。所以看到某项目连续几轮开出「测试覆盖」「CLI 子命令」「导出器」这类看似琐碎的题目时，那不是项目没追求，而是这些环节恰好最缺人手、且能给出清晰验收标准——这正是适合新人上手的位置。

## 全部结业实习生名单如下：

|  |  |  |
| --- | --- | --- |
| **导师项目** | **导师** | **学员** |
| CNCF – Chaos Mesh: Interactive Katacoda Playground for Chaos Experiment Examples | Zhiqiang Zhou | Chengwei Guo |
| CNCF – Karmada: Dashboard development | Hongcai Ren | Chinmay Mehta |
| CNCF – Karmada: Enhancement for controllers scalability | Hongcai Ren | WenQing Dai |
| CNCF – Karmada: Refactor get command to leverage aggregated API | Hongcai Ren | Zhe Cheng |
| CNCF – Karmada: Refactor the scheduler framework | Kevin Wang | Fei Gao |
| CNCF – KubeArmor: Extending kubearmor-cli-tool filtering options | Rahul Jadhav | Sachin Maurya |
| CNCF – KubeArmor: Using mutating webhooks for applying pod/container kubearmor annotations | Rahul Jadhav | Achref BEN SAAD |
| CNCF – KubeEdge: Plans for Node Group Management | Kevin Wang | (zefeng) Yifei Zhang |
| CNCF – Kubernetes and Elekto: Elections Security Improvements | Josh Berkus | Vedant Raghuwanshi |
| CNCF – Kubernetes SIG ContribEx: Creating Katacoda Scenarios To Help New Contributors | Debabrata Panigrahi | Harshita Verma |
| CNCF – Kubernetes SIG ContribEx: Improvements to Kubernetes maintainers-related automation | Nikhita Raghunath | Raghav Roy |
| CNCF – Kubernetes SIG Network: Documentation assessment | Nick Young | Meha Bhalodyia |
| CNCF – Kubernetes: Automation of AMI build/test/publish pipelines for Cluster API Provider AWS | Sedef Savas | Abhinav Sinha |
| CNCF – Kubernetes: Improving unit test coverage(CAPV) | Geetika Batra | Tushar Malik |
| CNCF – Kubevela: Enhance multi-cluster observability | Jianbo Sun | Kunshuai Zhu |
| CNCF – Kubevela: Management of Terraform state | ZhengXi Zhou | Nan Li |
| CNCF – Kyverno: Automate Performance Testing | Shuting Zhao | Husni Alhamdani |
| CNCF – Kyverno: e2e tests and CLI tests to cover sample policies | Prateek Pandey | Oshi Gupta |
| CNCF – Kyverno: Extend Kyverno CLI test command for Generate policy rules | Prateek Pandey | Shubham Nazare |
| CNCF – Kyverno: OpenTelemetry exporter for Kyverno | Shuting Zhao | Tathagata Paul |
| CNCF – Kyverno: Security enhancements | Jim Bugwadia | Shubham Gupta |
| CNCF – LitmusChaos: Develop new feature and add integration tests for LitmusCTL | Raj Babu Das | Prayag Savsani |
| CNCF – Meshery: Service mesh playground (extended) | Lee Calcote | Aditya Chatterjee |
| CNCF – Meshery: Workflow engine (extended) | Lee Calcote | Aadhitya Amarendiran |
| CNCF – Pixie: Add support for new protocols in protocol tracer | Omid Azizi | Anubhav Choudhary |
| CNCF – Service Mesh Interface: Conformance Program (extended) | Lee Calcote | Pranav Singh |
| CNCF – Service Mesh Performance: Definition of MeshMark (extended) | Lee Calcote | Nikhil Sharma |
| CNCF – Thanos: Run a community Thanos demo instance | Giedrius Statkevičius | Soumya Singh |
| CNCF – Tremor | Heinz Gies | Prashant Mishra |
| CNCF – Tremor: Database Connectors | Matthias Wahl | Sasha Pourcelot |
| CNCF – Updating the kubeedge docs | Fei Xu | Nilisha Jaiswal |
| CNCF – Vitess: Add complete parsing support for MySQL functions | Manan Gupta | Kushal Kumar |
| CNCF – WasmEdge: Enable OpenVINO backend for WASI-NN | Hung-Ying Tai | Jianbai Ye |
| CNCF – WasmEdge: Improving the performance of running miniruby | Hung-Ying Tai | yao bing |
| CNCF – WasmEdge: Improving the performance of running rustpython | Hung-Ying Tai | Yiming WenJ |

---

## 总结

- **规模**：36 名学员、15 个项目，覆盖 Graduated / Incubating / Sandbox 三个层级，Sandbox 级项目（Chaos Mesh、LitmusChaos、Tremor 等）同样在列。
- **课题形态**：绝大多数是「补测试覆盖」「改子命令」「加导出器/连接器」「修文档」这类可独立验收的小块工作，而非重写核心引擎。
- **一个项目可以多题并行**：Karmada 4 题、Kyverno 5 题、WasmEdge 3 题，说明导师资源足够的项目会成批收人。
- **容易被忽略的收益**：多位学员的反馈里，「沟通能力」「跨时区协作」「读文档与提设计提案」的分量不亚于写代码，Kyverno 课题甚至要求先在社区会议上做设计演示并拿到维护者批准。
- **边界**：这是 2022 Spring 期次的名单，具体课题与人员只对当期有效；想报名要看当期的 LFX 项目页，而不是照抄本文题目。
