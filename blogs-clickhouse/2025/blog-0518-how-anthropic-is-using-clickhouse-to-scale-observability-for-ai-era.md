# Anthropic 如何用 ClickHouse 把可观测性扩展到 AI 时代所需的规模

> 原文标题：How Anthropic is using ClickHouse to scale observability for the AI era
> 原文链接：https://clickhouse.com/blog/how-anthropic-is-using-clickhouse-to-scale-observability-for-ai-era
> 发布日期：2025-07-07
> 原文作者：ClickHouse

---

## 核心要点

- Anthropic 在 2024 年 Claude 用量暴涨后，原有可观测性系统在实时摄取、查询延迟和成本上同时失守，用 Anthropic 技术员工 Maruth Goyal 的话说是「数据库着火、查询超时、钱也在烧」。
- 最终方案是把 ClickHouse Cloud 的架构**以气隙（air-gapped）方式私有化部署**进 Anthropic 自己的安全计算环境，控制面与数据面全部自运维，因为 Claude Opus 4 上线时启用的 AI Safety Level 3 要求「任何数据都不得离开 Anthropic 的安全计算环境」。
- 这套集群跑在 Kubernetes 上，由 **ClickHouse Operator** 编排，含 **3 个 keeper**（ZooKeeper 替代品，每个可用区一个），服务端可横向扩展，底层以对象存储作为持久层，Prometheus 负责监控、Vector 负责摄取。
- 团队规模很小——截至当年 1 月只有 **3 个人**；迁移后查询"极快"、运维负担降到「有位工程师说他已经很久没注意到数据库在跑了」。
- ClickHouse 不只用于可观测性，还直接参与了 **Claude 4** 的研发与发布：训练先进模型需要持续观察性能指标与系统行为，ClickHouse 提供实时分析这些数据的速度。
- 下一步是 **agentic analytics**：借助 ClickHouse 的 MCP server，把 Claude Code 这类 agent 直接接到 ClickHouse，用自然语言提问而不用写 SQL/PromQL。

## 导读

这是一篇官方客户故事，讲 Anthropic 为什么在 2024 年底换掉自有可观测性数据库、又为什么没有选现成的 ClickHouse Cloud 托管服务。文章给出的答案是：当模型规模、遥测数据量和安全合规三件事同时收紧时，"能不能实时吃下海量半结构化数据"和"数据能不能一行都不出自家机房"变成了同一道题，而 ClickHouse 的开源内核加上 Cloud 的存算架构，恰好可以拆开、只取后者塞进气隙环境。读者能从中拿到一个具体的三 AZ 部署清单（Operator + Keeper + 对象存储 + Vector + Prometheus），以及"三人小队如何维护一套 PB 级可观测性后端"的现实参照。

---

短短几年间，[Anthropic](https://www.anthropic.com/) 建立了这样的名声：不仅把 AI 的能力边界往前推，而且是以安全、负责任的方式推进。作为 [Claude](https://www.anthropic.com/claude) 系列前沿语言模型背后的公司，这种承诺一直延伸到他们的基础设施深处——在那里，[可观测性](https://clickhouse.com/engineering-resources/best-open-source-observability-solutions)同时承担着性能与防护两个角色。

> "ClickHouse 在帮助我们开发和发布 Claude 4 的过程中发挥了关键作用。"
>
> —— Maruth Goyal，Anthropic 技术员工

2024 年 Claude 的使用量暴涨，Anthropic 的可观测性团队发现自己要处理的是洪水般的遥测、指标与日志。而每推出一个新模型，赌注就更高一层。他们需要实时发现问题、阻止敏感数据外泄，并且让所有东西都跑在一个管控严格、安全可信的计算环境里。

（原文此处嵌入了一段视频：[YouTube 视频播放器](https://www.youtube.com/embed/SrLKbzdFEWA?si=q5610y3g14TUSjcQ)）

## 能力越大，责任越大

2024 年 3 月 Anthropic 发布 Claude 3 时，"人们开始注意到我们了"，Maruth Goyal 说。但真正的转折点是几个月后的 Claude 3.5 发布——用他的话说，"事情彻底炸了"。

> **了解 ClickStack**
>
> 探索这套由 ClickHouse 驱动、为大规模 OpenTelemetry 而生的开源可观测性技术栈。[了解更多](https://clickhouse.com/use-cases/observability?loc=blog-o11y-global-cta&utm_source=clickhouse&utm_medium=web&utm_campaign=blog)

用量飙升，模型越来越复杂，支撑它的基础设施必须快速扩容。计算规模膨胀，随之而来的是监控、排障和微调日益复杂的训练与推理负载所需的数据量也在膨胀。忽然之间，他们原有的可观测性系统跟不上了。

![anthropic-1.jpg](https://clickhouse.com/uploads/anthropic_1_0d480442af.jpg)

"当你手上有一大堆数据会发生什么？"Maruth 问，"你的数据库会着火。查询开始超时。工程师开始烦躁。钱也在着火。"

与此同时，Anthropic 的安全标准只会越来越严。2025 年 5 月发布 Claude Opus 4 时，公司[启动了 AI Safety Level 3 防护措施](https://www.anthropic.com/news/activating-asl3-protections)——一套用于降低滥用风险的内部护栏。Maruth 解释说，这项工作的关键一环就是把数据访问锁死。

"我们担心的是，能力极强的模型权重可能被恶意行为者用来造成极坏的后果，"他说，"为了防住这一点，我们对集群的任何出向流量都做了非常激进的监控。任何数据都不应该离开 Anthropic 的安全计算环境。"

## 选择 ClickHouse 来扩展可观测性

2024 年底，Maruth 和 Anthropic 团队开始寻找更好的数据库方案。他们的愿望清单相当激进："我们需要实时摄取海量数据；需要对半结构化数据做快速、交互式、功能丰富的分析；需要它部署在 Anthropic 的安全计算环境里；还需要一套[可扩展的成本结构](https://clickhouse.com/blog/breaking-free-from-rising-observability-costs-with-open-cost-efficient-architectures)。"

在此之上，他们还想要一个能和业界标准可观测性工具配合良好、并且不需要人天天盯着的数据库。"我的团队在 1 月之前只有三个人，"Maruth 说，"我们不想把自己逼疯。"

以 Anthropic 的一贯风格，他知道不必满世界找答案。"如果我能去问一个超级智能我该用什么，那就太好了，"他开玩笑说，"要是我手边正好有一个，那就方便了。"

他问 Claude 有什么推荐，Claude 建议了 ClickHouse。仔细一看，他挺喜欢看到的东西。"它支持大规模实时摄取，"他说，"它提供快速分析、灵活的部署方式，以及高性价比的扩展能力。"

他把这个方案带给团队，团队一致同意："听起来很棒。"接下来要解决的，只是如何在气隙、严格管控的环境里把它跑起来。

![anthropic-1.png](https://clickhouse.com/uploads/anthropic_1_f8a40f8682.png)

## 按 Anthropic 的方式部署 ClickHouse

ClickHouse 在技术上是对的选择，但默认的部署选项并不完全匹配 Anthropic 的需求。开源版有明显好处——"上手快、久经验证、性能出色"——但也意味着要自己管磁盘、副本、重新分片，"以及这一整套麻烦事"，Maruth 说。"日子不好过——或者说，因为有 ClickHouse 日子还是挺好过的，但运维成本很高，"他补充道。

[ClickHouse Cloud](https://clickhouse.com/cloud) 也有自己的优势。"你有弹性伸缩，背后是高性价比且可靠的 blob 存储，"Maruth 说，"但它只在 ClickHouse Cloud 上可用。"这一点是致命的，因为 Anthropic 需要所有东西都跑在自己的安全计算环境内。

于是他们采取了混合路线。与 ClickHouse 团队合作，他们在 Anthropic 的基础设施内，部署了一套定制的、气隙隔离的 ClickHouse Cloud 架构。从控制面到数据面，全部由内部运营。

![anthropic-3.png](https://clickhouse.com/uploads/anthropic_3_7c4662a981.png)

*Anthropic 的 ClickHouse 部署*

集群跑在 Kubernetes 上，由 ClickHouse Operator 编排。它包含三个 ZooKeeper 替代品（"keeper"），每个可用区一个；服务端可横向扩展，并以对象存储作为持久层。Prometheus 负责监控，Vector 负责摄取，把可观测性管道干净高效地缝合在一起。

Maruth 解释说，这套配置满足了 Anthropic 的全部需求：随需求扩展，同时不让工程师陷在持续维护里。"而且最关键的是，所有东西都部署在 Anthropic 的安全环境中，完全由我们自己运营，"他说。

> 💡 **译注**：这里说的"keeper"指 ClickHouse Keeper——一个用 C++ 重写的 ZooKeeper 兼容组件（Raft 共识），用来替代 ClickHouse 原本对 ZooKeeper 的依赖。之所以值得单独一提，是因为它把复制元数据的协调从"再多养一套 Java 服务"变成"集群自带的一个进程"：气隙环境里少一个外部依赖，就少一处需要打补丁、开端口、做审计的攻击面。三个 keeper 各放一个可用区，本质是用奇数个 Raft 成员换取"挂掉一个 AZ 仍能选出 leader"。

## 速度、安全……还有人的精神状态

Anthropic 新的可观测性方案已经带来了明显的改善。用 Maruth 的话说，"数据库是绿灯，查询快如闪电，钱也不再着火了。"

"用之前的方案，"他解释，"我们的数据库运维会失眠、会沮丧，因为他们没法去做真正想做的事。他们的时间全花在离开数据库、联系支持、为重新分片和修写复制这类事情求助上。"

那现在呢？"这些都没有了，"Maruth 说。甚至有一位工程师告诉他："我已经有一阵子没注意到数据库在运行了。"而这恰恰是它应该有的样子。

有了 ClickHouse，在海量数据集上做快速、可靠的查询成了新常态。团队可以不再操心基础设施，转而专注于真正重要的事：构建更好的工具、更快地发布模型、把 Claude 的能力边界再往前推。

## 从 Claude 4 到 agentic analytics

除了扩展可观测性，Maruth 说，"ClickHouse 在帮助我们开发和发布 Claude 4 的过程中发挥了关键作用。"他解释说，训练先进模型需要持续观察性能指标与系统行为。ClickHouse 给了他们实时分析这些数据的速度与灵活性。"它已经在帮助打造最先进的语言模型上交付了显著价值，"他说。

今天，团队正看向下一个前沿：agentic analytics。随着 [ClickHouse MCP server 的推出](https://clickhouse.com/blog/integrating-clickhouse-mcp)，Anthropic 可以把自家的模型——比如 agentic 编码工具 [Claude Code](https://www.anthropic.com/claude-code)——直接连到 ClickHouse。这意味着 agent 可以以程序方式查询指标、提出问题并拿到答案，而不需要写传统查询语言。

"这件事让我非常兴奋，因为在我看来，可观测性不是关于 SQL 或 PromQL 的，"Maruth 说，"它是关于问题的。你希望能提出一个问题，然后拿回你需要的答案。从根本上说，这就是全部意义所在。"

借助 ClickHouse，Anthropic 有了支撑当今 AI 负载所需的、可扩展且安全的基础，同时朝着更动态、由 agent 驱动的未来继续搭建。

想进一步了解 ClickHouse、看看它如何为你团队的数据运营带来速度与可扩展性，[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

---

## 总结

- **规模与安全是同一道题**：Claude Opus 4 的 ASL3 要求"零数据出域"，这直接排除了所有 SaaS 托管选项，也决定了最终形态必须是气隙私有化部署，而不只是"选个快数据库"。
- **混合部署的关键取舍**：开源版性能足够但运维重（磁盘、副本、重分片全自理），Cloud 版有存算分离和弹性伸缩但只能在厂商侧运行；Anthropic 取的是"Cloud 的架构 + 自己的机房"，把两者拼起来。
- **一套可复用的参考清单**：Kubernetes + ClickHouse Operator + 每 AZ 一个 Keeper + 横向扩展服务端 + 对象存储持久层 + Vector 摄取 + Prometheus 监控，这套组合在三人团队的运维能力范围内可支撑海量遥测。
- **收益要按运维时间算，不只按 QPS 算**：文章反复强调的其实是"工程师不再为重新分片和写复制失眠"，这类隐性成本在选型时最容易被价格表忽略。
- **MCP 把可观测性的入口从查询语言换成自然语言**：这是本文给出的方向性判断——人（和 agent）问问题，系统负责翻译成查询，SQL 与 PromQL 退为中间实现细节。
