# LFX 春季学期：最大规模的一届毕业班，28 名 CNCF 实习生顺利结业

> 原文标题：Spring Term LFX Program: Largest graduating class with 28 successful CNCF interns!
> 原文链接：https://www.cncf.io/blog/2021/07/13/spring-term-lfx-program-largest-graduating-class-with-28-successful-cncf-interns/
> 发布日期：2021-07-13
> 原文作者：Ihor Dvoretskyi

---

## 核心要点

- 最新一期由 CNCF 资助的 LFX mentorship 计划有 28 名实习生顺利毕业，是本项目迄今规模最大的一届毕业班。
- 本轮共有 16 个 CNCF Graduated、Incubating 与 Sandbox 项目参与，其中 Crossplane、Kubernetes、Thanos、Tremor 和 Volcano 是首次加入。
- CNCF 自 2017 年起参与 LFX 与 Google Summer of Code 等导师计划，累计已有超过 254 名实习生顺利毕业。
- 毕业生的项目覆盖混沌工程（Chaos Mesh）、打包（Buildpacks）、控制面（Crossplane、Keptn）、策略（Kyverno）、身份（SPIRE）、监控（Thanos、Prometheus）、调度（Volcano）、数据库（TiKV）与事件处理（Tremor）。
- 产出多是能直接进 CI 或产品形态的东西：`depstat` 进入了 Kubernetes 的两个 prow job，kube-bench adapter 产出 Policy Report，Thanos ruler 增加了「无状态」模式。
- 多名学员在反馈里提到同一个价值点：不是学会某个 API，而是「能在大型代码库里工作」以及「有人一对一告诉你为什么这样做」。

## 导读

这是一份 LFX 春季学期的毕业名单与学员反馈汇总，回答的是「CNCF 的导师计划到底产出了什么」。它把 28 名实习生的项目按上游项目分组列出：每个人做了什么、导师是谁、以及他们自己的原话。读完你能得到两层信息：一层是具体的工程产出（哪些特性进了上游、哪些工具开始跑在 CI 里），另一层是学员视角的真实体验——哪些环节帮到了他们，哪些地方（比如 3 个月的时长）他们希望改进。

---

28 名实习生刚刚从最新一期由 CNCF 资助的 LFX mentorship 计划顺利毕业。本轮共有 16 个 CNCF Graduated、Incubating 和 Sandbox 项目参与，包括来自 Crossplane、Kubernetes、Thanos、Tremor 和 Volcano 的项目。

> 💡 **译注**：这里把「Graduated / Incubating / Sandbox」并列，指的是 CNCF 项目的成熟度分级：Sandbox 是早期试验阶段，Incubating 表示已被广泛采用但还在打磨，Graduated 是最高级别、被视为生产可用。之所以值得留意，是因为导师计划的选题通常发生在项目「缺人手但已有稳定架构」的阶段——Sandbox 项目给学员的自由度更大，Graduated 项目的流程约束更严，能做成什么样很大程度上由这一层决定。

CNCF 自 2017 年起就参与 LFX 平台和 Google Summer of Code 这类导师计划，我们的项目累计已有超过 254 名实习生顺利毕业。

> 「我们的导师计划一直是把新开发者引入云原生社区的好办法，」Cloud Native Computing Foundation CTO Chris Aniszczyk 说。「它们不仅通过改进和修 bug 推动项目前进，还是构建这个吸引新贡献者的包容性社区的机会。我们期待继续这项投入，并祝贺这些新毕业生在提升开源与云原生经验方面取得的成功。」

关于顺利完成该计划的 CNCF 项目、导师和学生的更多细节，可以在下文以及 [GitHub](https://github.com/cncf/mentoring) 上找到。

## Chaos Mesh

*我接到的任务是为 Chaos Mesh 项目下的 AWS chaos 增加更多功能。我和导师一起成功把 awsssmchaosrunner 集成进了 AWS Chaos，为 Chaos Mesh 带来了一大批新特性，这些特性现在可以随 Chaos Mesh 一起使用，并在看板上观察。*

**学员**：[Debabrata Panigrahi](https://twitter.com/debaelopedev)

**导师**：Zhou Zhiqiang

*「我开始参加导师计划时对 CNCF 生态完全陌生，而且作为自学出身的程序员，一开始真的很没底气。但多亏我的导师持续提供各种资源帮助我，现在我可以自己写 Kubernetes controller、生成 CRD 了。而且我现在对 Kubernetes、分布式系统和混沌工程有了清晰的理解，这在没有这个导师计划的情况下是不可能的。」*

## Chaos Mesh

*我负责改进 Chaosd——一个面向非 Kubernetes 节点的守护进程，让它能接入统一化的 Dashboard。这样就使得把 Chaos Mesh 当作云无关的「混沌工程即服务」来使用成为可能。*

学员：[Shivansh Saini](https://twitter.com/ss9_me)

导师：Wang Xiang

*「我从导师那里学到很多，也大量接触到开源最佳实践和与社区协作的方式。所以做这个项目的过程中我非常享受，肯定会推荐同学们来试试这个计划！」*

## Cloud Native Buildpacks

*我的项目叫「CNCF – Cloud Native Buildpacks: Design and implement Buildpack Registry Search」。在导师计划期间，我更新了多个仓库的 readme 文件、增加了 GitHub Action 功能、在 https://registry.buildpacks.io 上加了深链接，还为 Rails 应用加了一些 rake 任务。为开源项目做贡献对我来说是全新的体验，但我的导师让我可以毫无顾虑地问他任何问题，我因此得以学习和尽力做到最好。*

学员：[Aswin Timalsina](https://www.linkedin.com/in/aswin-timalsina/)

导师：Joe Kutner

*「这是我作为学员最好的一段经历。特别感谢我的导师 Joe Kutner。他工作那么忙，却总是很快回复，帮我解决遇到的所有问题。无论是推荐资源还是写长篇回复，他都投入了大量时间只为提升我的能力。我学到了很多新东西，比如 Buildpacks、Ruby on Rails、GitHub Action、rake 和自动化。即使从 LFX Mentorship 毕业后，我也会继续为各种项目做贡献，并持续向别人介绍开源和 CNCF 的世界。」*

## Crossplane

*Crossplane 提供了一个丰富的 Kubernetes 自定义资源库，让你可以编排 Kubernetes 之外的系统。这些资源包括 AWS S3 bucket、GCP CloudSQL 实例、Azure Cosmos 表、普通的老式 SQL 数据库、Helm release，甚至 Domino's 披萨。我们把这些称为「managed resource」。Crossplane 的目标是让平台团队能够构建自己的自定义资源，而这些资源又由这些原语组合而成，全程不需要用 Go 写 Kubernetes controller。Crossplane 目前有充分的单元测试，但自动化集成/e2e 测试还不多。*

学员：Rahul Grover

导师：Jared Watts、Daniel Mangum 和 Muvaffak Onus

## Keptn

*我的主要任务是把 Keptn 的 Prometheus 服务重写，使其不再依赖 Prometheus 的安装方式。我在一个月内完成了这个任务，接着开始处理另一个 issue：把 Keptn 的 SLI 服务功能并入 Keptn Prometheus 服务，这对我来说本身就是个大而复杂的任务。最终我在导师计划期内完成了剩余任务，最后针对代码改动重构了 Keptn 的文档和教程。*

学员：[Raj Babu Das](https://twitter.com/rajdas98)

导师：Jürgen Etzlstorfer

*「我很高兴有机会参与这样一个出色的开源项目。*

*LFX Mentorship 对想要参与项目的学生和在职人员来说是个很棒的地方，它能激发并成倍提升一个开发者在大团队中工作的能力。」*

## Keptn

*我的主要任务是给 Keptn CLI 增加功能，让用户可以生成 keptn-service 并自动完成配置，这样他们就能直接用一条命令进入自己要接入 Keptn 的服务的核心逻辑开发；很快人们就能在自己的 CLI 里生成 keptn-service 并开始开发。*

学员：[Hemanth Krishna](https://github.com/DarthBenro008)

导师：Jürgen Etzlstorfer

*「我很高兴获得这个机会，在三个月里学到了很多。我觉得这是个非常酷的机会——你能被那些构建工具解决问题的优秀工程师亲自指导。参与这个项目、被 Jürgen Etzlstorfer、Johannes Bräuer 和 Florian Bacher 指导，是一段极好的经历。我们每周开同步会，讨论各自的项目，并解决我在实现过程中遇到的阻塞问题。」*

## Kubernetes

*我的项目是跟随几位 UX 研究员做用户访谈：做记录，并协助整理我们之后用于撰写 Jobs-to-be-done 研究的数据。*

学员：Enjeck Mbeh Cleopatra

导师：Tasha Drew 和 Gaby Moreno

*「我的 LFX Mentorship 体验非常棒。我申请这个计划时，是想提升技能并为开源做贡献，LFX Mentorship 给了我这个以及更多。最棒的部分是被分配给有经验的导师，他们帮我成长。我唯一遇到的问题是关于导师计划的时长——我希望它能持续 6 个月而不是 3 个月。我的导师也同意，但我们不知道该怎么联系 LFX 团队申请延期。」*

## Kubernetes

*作为项目的一部分，我们调研了评估 Kubernetes 仓库依赖更新的方法。我们做出了「depstat」——一个用 Cobra 构建的命令行工具，用于分析任何启用了 Go modules 的项目的依赖。depstat 现在作为 Kubernetes CI 系统中两个 prow job 的一部分运行。depstat: https://lnkd.in/eAsgXzP*

学员：Arsh Sharma

导师：Davanum Srinivas

*「我的体验非常非常好。我很高兴得到这个机会。对我来说最棒的是，我不仅从社区学到很多，还交到了很多朋友。整体体验极佳 :)」*

## Kubernetes

*Kubernetes Policy WG 正在定义一个 Policy Report CRD，用来统一多个策略引擎的输出。这能帮集群管理员管理集群，因为策略结果可以像 Kubernetes 资源一样，从任何 Kubernetes 管理工具（kubectl、dashboard、Octant 等）查看和管理。项目范围是创建一个工具，定期运行 kube-bench 这类 CIS benchmark 检查并产出 policy report。现在项目已成功实现：kube-bench adapter 用 kube-bench 跑 CIS benchmark 检查，并基于 Policy Report 自定义资源定义产出 policy report。*

学员：[Mritunjay Sharma](https://mritunjaysharma.in/)

导师：Jim Bugwadia

*「我无法用语言形容这个计划对我有多大意义。从有机会和 Priyanka Sharma（CNCF 总经理）一起在 KubeCon Europe 做主题演讲嘉宾，到参与 Buildpacks 等更多云原生项目，再到在 HackerRank 拿到软件工程师实习——LFX Mentorship 就像我人生的分水岭。这一切离不开我出色的导师 Jim Bugwadia，以及 Kubernetes 和 CNCF 社区其他优秀成员的支持，他们帮我在技术上成长，也帮我提升软技能。对于想体验在工业界工作、甚至还能拿到报酬的学生，这个计划我绝对 100/100 推荐。感谢所有 CNCF 和 LFX 的同仁组织了这么棒的项目！」*

## Kyverno

*我的项目目标是为 Kyverno 编写一个自定义的 Prometheus exporter，暴露符合 Prometheus 规范的指标，从而围绕 Kyverno 的行为、以及进入集群的 Kubernetes 资源与用户集群上 Kyverno 策略的合规情况，提供一组很有价值的洞察。*

学员：[Yashvardhan Kukreja](https://twitter.com/yashkukreja98)

导师：Shuting Zhao

*「我一直想参与一个出色的开源项目，尤其是 Kubernetes 原生领域的项目，而 LFX Mentorship 给了我一段完全符合这个期待的极佳体验。它让我得到优秀工程师的一对一指导，去增强一个在 Kubernetes 原生领域极其有用的工具。同时，我也获得了大量与开源社区良好互动的机会，真的很有趣 :)」*

## SPIRE

*在导师计划期间，我负责实现一个新的 SPIRE 健康子系统。在此之前，SPIRE 用的是简单的健康子系统：存活检查通过 ping 服务并拿到 HTTP 响应来判断，就绪检查则在 agent 和 server 上执行简单任务并看响应。在导师计划期间，我们做了新的健康子系统，它会对不同子系统分别执行独立检查，并汇总所有这些响应，以判断整个系统的全局存活与就绪状态。*

学员：[Sachin Kumar Singh](https://sachinkumarsingh092.github.io/)

导师：Evan Gilman 和 Andrew Harding

*「LFX mentorship 对我来说是一段有趣的学习经历。我在工作中学会了很多工具和良好实践。每当我卡住时，定期的反馈和与导师的互动帮了大忙。社区很棒，也非常欢迎新人。我要感谢我的两位导师 Evan Gilman 和 Andrew Harding，让这段经历如此美好。我现在面对复杂项目时更有信心了。」*

## Thanos

*我参与增加了一个名为 `--endpoint=<address>` 的新参数，它会被传给 Thanos query，并取代当前的 `--store=<address>` 和 `--rule=<address>` 参数；同时增加一套发现机制，用于判断这个 endpoint 可以提供哪些类型的服务。*

学员：[Hitanshu Mehta](https://twitter.com/Hmehta99)

导师：Lucas Servén Marín 和 Prem Saraswat

*「对我来说这是一段很棒的学习经历。除了项目相关的技术，我现在对 Thanos 有了更深的理解，也对大型代码库更有信心了。这会帮助我继续为开源项目做贡献。我的导师非常乐于助人、支持我，也很灵活。Thanos 社区也非常欢迎新人、鼓励参与。我会继续为 Thanos 和其他 CNCF 项目做贡献。非常感谢我的导师和 CNCF 提供这个机会。」*

## Thanos

*Thanos 可以同时为多个租户存储并提供数据。但它没有提供关于租户相关操作（比如 external labels）所需的洞察信息。我的项目聚焦于让管理员能按租户获取查询、操作和写入的信息，从而得到可执行的洞察，帮他们知道哪个租户的数据被查得最多，并跟踪每个租户的数据使用情况，比如 CPU 和内存利用率。我的项目改善了在规模上运行多租户 Thanos 的体验。*

学员：[Abhishek Singh Chauhan](https://twitter.com/_abhIshek_357)

导师：Kemal Akkoyun 和 Yash Sharma

*「整体来说是一段很棒的体验。我有机会和一些真实世界、有显著影响力的项目里的资深开发者合作，学到了很多新东西，比如 instrumentation、多租户、API，以及 SLO 这类 SRE 概念。我不仅获得了技术知识，还通过在项目相关的分享中演讲提升了软技能。」*

## Thanos

*Thanos ruler 目前使用内嵌的 TSDB。这无法扩展，因为规则足够大时会创建大量时间序列，进而导致巨大的 TSDB。本项目的目标是为 Thanos ruler 实现一种「无状态」模式：把规则评估结果发送到远端对象存储，而不是存进内嵌 TSDB。*

学员：[Michael Okoko](https://mchl.xyz/)

导师：Lucas Servén Marín 和 Bartlomiej Płotka

*「太棒了！我觉得几乎任何从导师计划毕业的人都会提升技术能力。我更多地了解了 Go、Prometheus 和 gRPC。除此之外，我尤其喜欢导师们有意地去帮助你不只在这个计划期间做贡献，而是在之后也继续贡献。我也有机会了解开源整体的协作性质，并帮助那些对代码库不太熟悉的人从「零到英雄」。」*

## TiKV

*我的任务是为 TiKV 实现一个「可插拔 coprocessor 框架」。TiKV 是一个用 Rust 写的分布式事务型键值数据库。想法是让用户可以在 TiKV 里运行自定义的 coprocessor 插件，从而实际上能在存储节点上直接执行任意代码。这对某些应用能带来显著的性能提升，因为它们可以（a）节省大量网络带宽，（b）更好地利用存储节点上可用的硬件资源。*

学员：[Andreas Zimmerer](https://twitter.com/_jibbow)

导师：Andy Lok、Alex Chi

*「在 TiKV 的 LFX Mentorship 计划是一段真正非凡的经历！一开始我有点被项目规模吓到，但维护者在我有问题时总是非常乐于帮忙。多亏了我出色的导师 Andy Lok 和 Alex Chi，我学到了很多系统编程和数据库内部原理。最棒的部分是我的项目引起了一些并非直接参与者的关注。我还获得了深入并成为 TiKV 开源社区一员的机会，我相信未来我也会继续为 TiKV 做贡献 :)」*

## Tremor

*我在实习期间的项目是为 Tremor 增加对 Google Cloud 连接器的支持。我做了 Google Cloud Storage 和 Google Cloud Pub/Sub 两个连接器。连接器的用途就是向外部世界发送事件、以及从外部世界接收事件。*

学员：[Jigyasa Khaneja](https://twitter.com/jigyasak05)

导师：Darach Ennis

*作为 LFX Mentorship 的一部分为 Tremor 做贡献，整体是一段很棒的旅程。在这三个月里，在导师的支持下我学到了很多。我非常感谢 CNCF 组织这个项目，因为它给了我学习事件处理、分布式系统、Rust、云原生技术等的机会。如果我没有参加这个导师计划，就不可能在三个月里学到这么多。这绝对是一段有趣的学习经历。*

## Tremor

*我项目的目标是让 Tremor 能接收和发送 Syslog Protocol 消息——一种用来发送系统日志或事件消息的标准协议。需求是通过 UDP 和 TCP/TLS 同时支持标准的 IETF 格式和旧的 BSD 格式。*

学员：[Nupur Agrawal](https://twitter.com/_mur3x_?s=09)

导师：Matthias Wahl、Anup Dhamala 和 Heinz Gies

*「Tremor 社区非常乐于助人、友好。导师帮了我很多，从很傻的 Rust 疑问到让人神经紧绷的代码调试与测试。定期的代码审查和实时编程（live coding）环节激励我去改进并坚持下去。重点始终放在学习上，而不是把活干完。这无疑是我最有收获、学到最多的经历之一，我希望继续为社区和项目做贡献。」*

## Tremor

*我在这段时间里学习全新的技术，如果没参加这个项目，我大概不会这么容易接触到并动手构建。整个计划的结构和执行方式都很出色。*

学员：[Rohit Dandamudi](https://www.diru.tech/)

导师：Heinz N. Gies 和 Matthias Wahl

*「整体进行得相当顺利。如果能增加一些帮助学员找工作或获得后续支持的机制，会是很棒的补充。除此之外，让学员更深入地参与社区，是我希望被积极鼓励和支持去推动的改变。」*

## Volcano

*Volcano 是一个构建在 Kubernetes 之上的批处理调度系统，部分基于 kube-batch。它为云原生架构下的批处理和弹性工作负载提供了强大的机制，涵盖机器学习、生物信息学和大数据应用，比如批处理和流处理。与 Kubernetes 默认调度器相比，Volcano 借助其通过多种插件实现的 job 生命周期管理所带来的可扩展性，在更多场景下更有能力。*

学员：[Yuchen Cheng](https://github.com/rudeigerc)

导师：Lei Wu

*「我们常说，由于各种现实场景的差异，学术界和工业界之间存在鸿沟。我相信通过 LFX mentorship 计划去弥合这道鸿沟是值得一试的。我一直在与社区紧密合作，从与象牙塔之外社区成员的协作和沟通中获得了宝贵经验。这段经历也会鼓励我持续探索云原生的世界，并为开源项目做贡献。」*

---

## 总结

- **一届的数字**：28 名学员毕业，16 个项目参与，CNCF 自 2017 年以来累计毕业超过 254 名实习生——这是判断该项目规模的基准线。
- **产出是可验证的**：`depstat` 跑在 Kubernetes 的两个 prow job 里、kube-bench adapter 产出 Policy Report CRD 格式的报告、Thanos ruler 新增无状态模式、TiKV 有了可插拔 coprocessor 框架，这些都不是练习项目。
- **学员反馈里最高频的两个词是「被一对一指导」和「能在大型代码库工作」**：技术细节会过时，这两项能力不会，这也是导师计划相对自学教程的真正差异点。
- **明显的改进诉求**：至少一名学员明确提出希望时长从 3 个月延长到 6 个月，并反馈不知道如何向 LFX 团队申请延期——如果你要申请，提前确认沟通渠道比事后抱怨更有用。
- **适用范围**：这是一份公告与学员反馈汇总，不含技术方案细节；想了解某个项目的具体实现，应顺着文中链接去看对应仓库与 PR。
