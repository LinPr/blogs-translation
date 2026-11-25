# 什么是 Platform Engineering，公司为什么要采用它？

> 原文标题：What is Platform Engineering and why adopt it in your company?
> 原文链接：https://www.cncf.io/blog/2023/05/26/what-is-platform-engineering-and-why-adopt-it-in-your-company/
> 发布日期：2023-05-26

---

## 核心要点

- Platform Engineering 是应对云原生架构复杂度而出现的新学科，核心产物是 **Internal Developer Platform（IDP）**——开发者与底层系统之间的抽象层。
- Gartner 的判断是：到 **2026 年，80% 的 IT 公司**会被 Platform Engineering 波及。
- 平台团队和 DevOps 时代的产品团队没有本质区别：由 SRE、DevOps 工程师和产品经理组成，做市场调研、收集用户反馈、推动内部采用。
- 收益可以按四个维度衡量：效率与降本、可扩展性与灵活性、可靠性与安全、开发者体验（DevX）。
- **它和 DevOps 不是替代关系**：DevOps 侧重团队间协作与缩短交付时间，Platform Engineering 侧重造出灵活可扩展的基础设施；规模、文化与既有技能决定选哪条路。
- 案例：SparkFabrik 为意大利门诊连锁 Centro Medico Santagostino 基于 AWS + Backstage 建 IDP，上线三个月就加速了新服务与功能的开发。

## 导读

这是一篇来自 SparkFabrik 的科普型文章，回答两个问题：Platform Engineering 到底是什么，以及一家公司凭什么要投入一个专门做平台的团队。文章先给定义（IDP 才是产出物），再讲团队怎么运作，然后逐条拆收益，最后用一节把 Platform Engineering 和 DevOps 摆在一起比较，并附上一个真实交付案例。它不提供实施路线图，价值在于给出一套可用来向管理层解释「为什么要投这件事」的语言。读的时候注意一点：作者的立场是咨询公司，案例也是自家项目，判断收益时留一点折扣更稳妥。

---

*「Platform Engineering」这个词，指的是设计和开发工具链与内部工作流程的活动，目标是让组织里的员工在所有软件工程活动中都能自给自足。*

*在那些正在推行以改善开发者体验（Developer Experience，DevX）为核心的[云原生](https://www.sparkfabrik.com/it/library/?page=1#approfondimenti)开发模式的场景里，Platform Engineering 是一种尤其有效的实践。*

## 什么是 Platform Engineering？

Platform Engineering 是一门新学科，它出现的原因，是按照**云原生架构**标准设计的系统正变得越来越复杂。

从方法论角度看，**Platform Engineering 描述的是如何开发和维护一个 Internal Developer Platform（IDP）**，也就是一套公司内部工具，充当开发者与他们所对接的系统之间的抽象层。

这门实践大约在 2022 年开始起势，尤其是在那些希望在 DevOps 转型上再往前迈一大步的组织里。根据 **Gartner** 的判断，Platform Engineering 这股浪潮**到 2026 年将波及 80% 的 IT 公司**，它承诺的是优化开发者体验、加速产品开发、为最终用户创造更多价值。

> 💡 **译注**：为什么一定要额外加一层抽象？因为云原生的复杂度并不线性——一个开发者要交付一个服务，得同时理解容器镜像、Kubernetes 清单、Helm chart、CI 流水线、密钥管理、可观测性接入和云资源配额。这些知识加起来的认知负担，往往超过业务代码本身。IDP 的作用不是「让底层变简单」，而是把这些复杂度**收敛成少量经过验证的默认路径**，让开发者只在需要时才下沉到细节。这也是为什么文章反复强调平台团队要「像产品团队一样工作」：默认路径设计得对不对，只能由使用者反馈来验证。

## Platform Engineering 如何运作？

**Platform Engineering 团队**和 DevOps 时代的普通产品团队没有区别。团队里通常有若干 [SRE（Site Reliability Engineer）](https://blog.sparkfabrik.com/en/guides/sre-definition-and-advantages?hsLang=en)、DevOps 工程师和产品经理。他们一起**挑选并集成成套的产品与技术**，定义技术与方法论层面的做法，去解决公司开发者和架构师日常会遇到的一系列问题，并设计出适合本组织的工作流与逻辑。

和任何产品团队一样，Platform Engineering 团队及其工程师会做**市场调研**、主动**向用户收集反馈**，并努力让自己打造的 **Internal Developer Platform** 在内部被真正采用，从而在整个组织范围内最大化影响力和生产力收益。

## 对企业来说，Platform Engineering 有什么好处？

一家打算采用 Platform Engineering 模式、也就是建立内部 Platform Engineer 团队（或平台团队）的公司，可以通过监测若干关键因素来衡量这项举措是否成功，例如效率与成本降低、可扩展性与灵活性、可靠性与安全，以及整体开发者体验的改善。

### 效率与成本降低

一个既不用 DevOps 也不用 Platform Engineering 的组织，自动化水平通常很低。这会导致在低附加值活动上**浪费资源**（时间、金钱和技能），例如搭建测试环境、准备数据、开通产品团队需要的新云服务或基础设施服务。

相反，**充分的自动化与集成**（包括测试）能在不牺牲质量与速度的前提下为业务方创造价值。因此，新功能进入生产环境的周期会更短。

### 可扩展性与灵活性

一提到可扩展性和灵活性，人们立刻想到的是应用要扛住流量高峰或大负载。但大家往往忽略了：一个产品团队在其自然生命周期里也有这类需求。比如**新成员加入**时需要高效快速的上手，或者需要几乎立刻适应**标准与操作流程的变化**。

通过一支平台工程师团队，这些问题可以被有效解决：新成员可以用预装、虚拟化好的工作环境立刻开始工作；或者通过更简单、更直观的定制界面，把底层运维流程与工具的复杂度遮蔽掉。

### 可靠性与安全

通过平台工程团队对软件与产品开发进行**标准化**，也意味着可以治理开发软件所用的框架、库和指南。这样一来，不稳定或不安全的代码库可以被过滤掉，也可以避免在日志、遥测、凭据管理等重要设计环节上出错——这些恰恰是诊断应用运行状况、缩小攻击面的关键能力。

### 更好的 DevX

Platform Engineering 让开发者对他们需要的基础设施与技术能力拥有更大掌控力。**每个开发者都能方便地获取组织内创建并共享的资源与材料**（无论是文档还是代码），从而把注意力放在自己的任务上，而不是花在理解和应付所在组织的流程官僚上。

## Platform Engineering 与 DevOps 的区别

我们前面两个都提到了，但 DevOps 和 Platform Engineering 到底差在哪？它们是两种不同的、用来提升研发与运维团队生产力与效率的思路。**DevOps 侧重团队之间的协作**、缩短软件交付时间；**Platform Engineering 则旨在构建灵活可扩展的基础设施**，以支撑应用与服务的开发。

两种思路各有优势与挑战，选 DevOps 还是 Platform Engineering，取决于组织的具体需求和长期目标。

{{< figure src="/images/posts/cncf/411-what-is-platform-engineering-and-why-adopt-it-in-your-company/01-devops-vs-pe.svg"
    caption="两种做法的侧重对照。注意原文的态度并不是二选一：它给出的判断依据是项目规模、组织文化和团队既有技能，而不是「哪个更先进」。" >}}

**更大、更复杂的项目**可能从 **Platform Engineering** 思路中获益更多，因为它更灵活、更可扩展；而对于更小或复杂度更低的项目，DevOps 思路可能就够了。

此外，组织文化和业务目标也是选择时要考虑的两个因素：如果组织已经具备很强的**协作文化**、团队之间沟通顺畅，DevOps 可能是最佳选择；而如果主要目标是构建灵活可扩展的基础设施以支撑未来增长，Platform Engineering 可能更合适。

最后，**组织内已有的技术与技能**是另一个要考虑的因素：如果团队已经有[**容器化**](https://www.sparkfabrik.com/en/services/cloud-native-services/kubernetes-consultancy/)、[**编排**](https://blog.sparkfabrik.com/en/orchestration-vs-choreography?hsLang=en)和**云计算**方面的经验，采用平台工程思路会更容易；而如果他们更习惯传统工具与流程，DevOps 可能是更自然的路。

## Platform Engineering：一些成功案例

Platform Engineering 落地为 Internal Developer Platform 的一个成功例子，是 [SparkFabrik 为 Centro Medico Santagostino 做的项目](https://www.sparkfabrik.com/en/success-stories/santagostino/)。Centro Medico Santagostino 是一家意大利公司，运营着一张门诊诊所网络，以可负担的价格提供范围广泛的高质量专科服务。

这个项目的挑战是：在技术栈已经相当明确的前提下，**把内部数字服务的运作方式标准化、条理化**。这一挑战有两个基本方面。

1. 第一是建立一个 **Internal Developer Platform**，把服务与文档集中起来、管理服务的全生命周期、简化开发者的工作。
2. 第二是建立**一系列互联服务**，简化主要内部产品之间的通信，并让业务支撑真正有效。

SparkFabrik 的方案基于 AWS 技术栈与 Backstage，在平台上线后仅用三个月运行时间，就**加快了新服务与新功能的开发**。

## 结论

Platform Engineering 可以是组织手里的一张王牌。**通过平台工程，公司能提升软件开发、发布与演进流程的效率**，同时不牺牲软件的质量、安全与效率。

通过组建专职团队，其目标是自动化并提升内部团队的生产力，你可以缩短用新功能与改进为用户创造价值所需的时间。

**Platform Engineering 是 DevOps 旅程的下一步：它提升组织内开发者的敏捷性与可靠性**，也让他们更容易采纳云原生开发实践。

---

## 总结

- **产出物是 IDP，不是流程文档**。Platform Engineering 的交付形态是一个内部产品：有用户（开发者）、有反馈回路、有采用率指标，而不是一套写在 wiki 上的规范。
- **收益要按维度衡量，不要笼统说「提效」**。文章给的四个维度——效率与成本、可扩展性与灵活性、可靠性与安全、DevX——每一个都能对应到具体指标，这也是向管理层论证投入时的抓手。
- **可扩展性不只是扛流量**。新成员入职、标准变更、环境准备这些「团队生命周期」问题，往往比流量峰值更影响交付速度。
- **DevOps 与 Platform Engineering 是互补而非替代**。判断依据是项目规模、协作文化与既有技能；把两者对立起来讨论，通常会得出错误结论。
- **标准化是安全的副产品**。统一框架、库和指南之后，日志、遥测、凭据管理这些容易漏掉的环节才有机会被默认覆盖，攻击面也随之收窄。
- **案例数据要打折看**。「三个月加速开发」这类结论来自咨询公司自家的交付项目，没有基线数据，只能当作方向性参考。
