# 面向云原生电信的人、流程与工具

> 原文标题：People, processes, and tools for the cloud native telco
> 原文链接：https://www.cncf.io/blog/2021/12/08/people-processes-and-tools-for-the-cloud-native-telco/
> 发布日期：2021-12-08

---

## 核心要点

- 电信基础设施承载 911 紧急呼叫、空管、债券交易信号这类关键业务，风险代价太高，导致其技术迭代速度长期慢于企业 IT。
- CNCF 把电信云原生化拆成三条腿，各有一个对应项目：人→Telecom User Group（TUG），流程→Cloud Native Network Function Working Group（CNF WG），工具→CNF Test Suite。
- TUG 是开放论坛，产出需求文档与白皮书（如《Cloud Native Thinking for Telecommunications》），每月第一个周一开会，在 11:00 UTC 与 15:00 UTC 两个时段轮换。
- CNF WG 由服务提供方、CNF 开发者与 Kubernetes 社区共同参与，用真实用例反推 CNF 的最佳实践，每周一 16:00 UTC 开会。
- CNF Test Suite 复用 OPA Gatekeeper、Helm linter、Promtool 等上游工具，覆盖兼容性、状态、安全、微服务、可扩展性、可观测性、安装升级、硬件资源与调度、韧性等类别。
- 三个项目解决的是「如何安全地试」：让 telco 能在不冒险动关键系统的情况下测试、设计、部署和迭代。

## 导读

这篇文章回答的是：电信行业明知道云原生能带来更好的弹性和更快的迭代，为什么还是走得慢，以及 CNCF 具体在做什么来降低这个门槛。答案被拆成三块——人、流程、工具，分别对应 TUG、CNF WG 和 CNF Test Suite 三个项目。文章给出了每个项目的定位、产出物、例会时间与参与方式。读完你能判断自己的团队该从哪一条腿切入，也知道去哪里提需求、对实践、跑测试。

---

电信公司提供着世界上一些最关键的服务。从 911 紧急呼叫到空中交通管制，再到推动数十亿美元债券交易的买卖信号，电信网络影响着我们的安全、社会稳定与经济繁荣。正因为赌注如此之高，电信基础设施在设计、维护与升级上一贯以「最小化风险、最大化可靠性与在线时长」为目标。这为社会提供了可靠底座，但也拖慢了电信行业采用新技术的速度。

另一边，企业与 IT 组织正在快速采用云原生技术，构建更有韧性、性能更高、更经济的基础设施并运行工作负载。随着云原生成为企业与 IT 的事实选择，电信行业也将从其平台、网络与电话应用采用云原生架构中获益。

像电信这样的大型行业做技术转型并不简单，需要人、流程与工具同时到位才能成功。CNCF 在每一个方向上都有一系列举措，帮助电信公司转向云原生的思考、工作与运营方式。这些举措覆盖多个方面：既有让人分享新想法、协同工作、讨论行业最佳实践的空间，也有帮助引导这次转型的工具。下面我们会深入了解 Telecom User Group、Cloud Native Network Function Working Group 与 CNF Test Suite，看看它们如何帮助达成这些目标。

下图概括这三条腿如何衔接：

{{< figure src="/images/posts/cncf/171-people-processes-and-tools-for-the-cloud-native-telco/01-people-process-tools.svg" caption="CNCF 电信云原生化的三条腿：TUG 收需求并产出文档，CNF WG 把用例沉淀为最佳实践，CNF Test Suite 把实践变成可执行、可重复的检查。" >}}

**人（People）**

[Telecom User Group](https://github.com/cncf/telecom-user-group)（TUG）是一个开放论坛，来自整个行业的人——厂商与服务提供方——可以聚在一起讨论行业面临的话题与挑战。它是一个让大家相聚、分享想法、表达需求、提出关切的空间。这些内容可以被整理成需求文档、差距分析以及其他文档，例如那篇关于电信云原生思考的[白皮书](https://github.com/cncf/telecom-user-group/blob/master/whitepaper/CNCF%20_TUG_Cloud%20Native%20Thinking%20for%20Telecommunications.pdf)。最后，它也是一个审阅与讨论新的电信云原生技术的地方，例如 [Orkestra](https://github.com/Azure/orkestra)、[ENO](https://github.com/Nordix/eno) 与 KubeEdge。TUG 让人们围绕最新技术彼此连接。它每月第一个周一开会，在 11:00 UTC 与 15:00 UTC 两个时段之间轮换。

**流程（Processes）**

[Cloud Native Network Function Working Group](https://github.com/cncf/cnf-wg)（CNF WG）的目标是通过推荐云原生最佳实践，让云原生网络功能（CNF）的生产与消费都更容易。它是服务提供方、CNF 开发者与 Kubernetes 社区之间的协作，目的是理解各方为达到对所有人都最好的结果需要遵循哪些实践与流程。它的工作建立在真实世界的[用例](https://github.com/cncf/cnf-wg/tree/main/use-case)之上，并由这些用例反哺最佳实践。它每周一 16:00 UTC 开会。

**工具（Tools）**

对于想测试自己的 CNF、判断它是否符合 CNF WG 最佳实践的实践者，有 [CNF Test Suite](https://github.com/cncf/cnf-testsuite)。它是一个面向 CNF 开发者与网络运营者的开源测试套件，用于评估一个网络应用在多大程度上遵循云原生原则与最佳实践。CNF Test Suite 借助 [OPA Gatekeeper](https://github.com/open-policy-agent/gatekeeper)、[Helm linter](https://github.com/helm/chart-testing) 与 [Promtool](https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/) 等上游工具来测试 CNF，并把它们打包，使安装、配置与版本管理可重复。它测试的类别很广，包括兼容性、状态、安全、微服务、可扩展性、配置与生命周期、可观测性、安装与升级、硬件资源与调度，以及韧性。任何人都可以用它来评估 CNF；该小组每周四 15:15 UTC 开会（夏令时期间为 14:15 UTC）。

> 💡 **译注**：这里值得注意的不是「有个测试套件」，而是它测的东西大半不是功能正确性，而是**运维属性**：能不能升级、状态是否外置、有没有暴露指标、被杀死后能否自愈。原因是 CNF 在 telco 里的失败往往不来自「功能不对」，而来自「升级时业务中断」「扩容后状态不一致」。也正因为这些检查依赖 OPA Gatekeeper、Promtool 之类已经在 Kubernetes 生态里存在的工具，测试结果才容易和运营商现有的流水线、策略系统对接，而不是又造一套孤立的标准。

**结论**

云原生对电信的巨大承诺，是给电信应用的开发与改进装上涡轮增压。CNCF 希望 TUG、CNF WG 与 CNF Test Suite 能帮助行业在推进技术栈现代化的过程中，越过人、流程与工具上的障碍。这样一来，telco 将能自由地测试、设计、部署、供给、修订，并最终以快得多的节奏创新。随着流程与组织向云原生思维和设计做出调整，telco 将能利用这种新的自由度构建更有韧性的基础设施与应用，并以更低的风险、更少干扰关键受监管系统与职能的顾虑，更快地推出新特性与新能力。请加入我们的旅程，参与我们的工作。

---

## 总结

- **三条腿的先后顺序是「需求→实践→验证」**，不是三个平行项目：TUG 收集运营商真实痛点写成白皮书与差距分析，CNF WG 把用例转成最佳实践，CNF Test Suite 把实践落成可执行的检查项。缺少任何一环，另外两环都会退化成文档或脚本。
- **慢不是技术问题，是风险结构问题**。电信网络承载紧急呼叫与金融信号，一次升级失败的社会成本远高于互联网公司，所以「先在沙箱里验证」的能力比「技术本身多先进」更决定采纳速度。
- **CNF Test Suite 的价值在于可重复**。它把安装、配置、版本管理都打包，且复用上游工具，因此结果能进 CI、能对接 OPA Gatekeeper 这类策略系统，而不是一次性的手工评估。
- **适用边界要清楚**：这套东西是「让 CNF 更云原生」的引导与评估，不是认证考试，也不是性能基准。测试通过不等于你的网元能满足电信级 SLA，它只说明架构上没有明显的反模式。
- **参与门槛比想象中低**：TUG 每月第一个周一、CNF WG 每周一、测试套件组每周四，都是公开例会。带着一个真实用例去比带着一个抽象问题去有效得多。
- 一句话概括：CNCF 在 telco 这条线上做的不是标准，而是「让试错变便宜」的基础设施。
