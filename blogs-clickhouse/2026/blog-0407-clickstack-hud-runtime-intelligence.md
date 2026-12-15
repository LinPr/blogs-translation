# ClickStack 与 Hud 为 AI 驱动的开发带来运行时洞察

> 原文标题：ClickStack and Hud bring runtime intelligence to AI-powered development
> 原文链接：https://clickhouse.com/blog/clickstack-hud-runtime-intelligence
> 发布日期：2026-08-13
> 原文作者：May Walter, Hud.io

---

## 核心要点

- AI 已经参与生成或补全开发者交付代码的 **42%**，预计到 **2027 年**这一比例将达到 **65%**，于是瓶颈从「写代码」转移到了「判断哪些改动可以安全上线」。
- ClickHouse 与 Hud 宣布集成，把两个层级的数据打通：ClickStack 提供**服务级**可观测性（定位到服务、部署、端点），Hud 的 Runtime Code Sensor 提供**函数级**运行时上下文（定位到具体代码行与改动）。
- 两者的关联机制刻意做得很朴素：**共用 trace ID**。Hud 采集的取证数据带上与 ClickStack 中 trace、日志相同的 trace ID，一个共享键就让两个产品变成一个系统。
- Hud 免手工埋点、生产环境低开销，它补的正是 OpenTelemetry 自动埋点覆盖不到的层——自动埋点只能钩住库和框架的边界（入站请求、出站调用、数据库查询），钩不到你和 coding agent 自己写的函数。
- 集成支持 bring-your-own-agent 工作流，典型三类：错误与性能退化的自动分诊与自动修复、发布后立即对比上一版本标记回归、以及按真实生产行为给 PR 打分的**部署前风险评估**。
- 上手方式：装 Hud SDK 并接入 ClickStack 账号，运行时洞察会与已有的 OpenTelemetry 数据一起流动。

## 导读

这是一篇集成公告，但它讨论的问题比「两个产品连起来」更具体：当代码大部分由 AI 生成，传统的评审与测试已经无法判断改动上线后的真实行为，于是可观测性必须同时回答「哪里坏了」和「为什么坏、怎么改、该不该放行」。文章把 ClickStack（服务级）与 Hud（函数级）的分工讲得很清楚，也解释了为什么 trace ID 这个「无聊」的共享键是关键。读完之后你会明白这套组合在部署前、发布时、事故中三个阶段各自做什么，以及它与 OpenTelemetry 自动埋点的边界在哪里。

---

AI 现在已经参与生成或补全开发者交付代码的 **42%**，据预计到 **2027 年**这一比例将达到 **65%**。ClickHouse 通过其开源可观测性栈 ClickStack 告诉团队「什么时候、在哪里出了问题」；Hud 的运行时代码传感器则告诉他们「为什么出问题、怎么修，以及这个有风险的改动一开始是否该被允许进入生产」。

今天，ClickHouse 与 Hud 宣布达成集成，闭合 AI 软件开发生命周期上的回路。Coding agent 可以在几分钟内产出改动，但人工评审和传统测试并不总能判定这些改动在真实世界中会如何表现。

难题已经转移：不再是「如何产出代码」，而是「哪些改动可以安全上线」、上线后如何发现问题，以及如何给工程师和 agent 都提供足够上下文以便快速解决。ClickStack 与 Hud 合起来提供了现代工程团队带着信心用 AI 构建和交付所需的那套栈：ClickStack 提供服务级可观测性，Hud 则用函数级的运行时上下文作补充，让问题在到达生产之前就能在代码中被识别出来。

本文讲的是走在前面的工程团队如何落地这套方法：把 ClickStack 与 Hud 的 MCP server 接到同一个 coding agent 上，用共享的 trace ID 在部署前检查、发布监控和事故响应中把服务级可观测性与函数级运行时上下文对应起来。

## 两个层级，合起来更强

ClickStack 与 Hud 工作在不同层级，而这正是它们配合得好的原因。

ClickStack 使用 OpenTelemetry 数据，为团队提供跨复杂分布式系统与基础设施的广域可见性。它能在规模下把一个定位到具体的服务、部署和端点。

Hud 工作在代码层。它的 Runtime Code Sensor 捕获函数级指标与深度取证上下文，把生产环境的行为与背后的源码和改动连接起来。**它不需要手工埋点，且在生产环境中以很低的开销运行。**

用 OpenTelemetry 给应用里每个函数都埋点是不现实的。一旦 ClickStack 把搜索空间收窄，Hud 就提供理解「代码内部究竟发生了什么」所需的细粒度上下文。

这也正是 Hud 与 OpenTelemetry 自动埋点的区别所在。

自动埋点钩住的是应用已经在用的库和框架，所以它覆盖的是边界：入站请求、出站调用和数据库查询。它触及不到你的团队和 coding agent 写的那些函数，因为那些不是库调用。Hud 自动覆盖这一层，不需要手工添加 span，也不需要为「每个函数」的用量付费。

在客户自定义的工作流中，Hud 可以在部署前依据生产环境的运行时行为评估代码改动，并标记出有风险的改动以供评审。部署之后，ClickStack 用服务级遥测把问题定位到受影响的服务、部署或端点，Hud 则识别出背后的函数级行为与代码改动。合起来，它们给工程师和 coding agent 提供了判断「该回滚还是该改代码」所需的上下文。

![ClickStack 与 Hud 的分层协作：ClickStack 在服务级定位问题，Hud 在函数级给出根因](https://clickhouse.com/uploads/clickstack_hud_aug2026_image3_a89c8abeb9.png)

> "和所有现代工程组织一样，我们越来越多代码是用 AI 写的。我们写代码快得多，但挑战已经转移到如何同样快地交付，同时保持「新代码不会造成伤害」的信心。ClickHouse 给我们规模下的广域运行画像，Hud 给我们评估并放心交付 AI 生成代码所需的运行时洞察和更深一层的自省能力。真的出了问题，把 ClickHouse 与 Hud 合起来能让我们快速分诊和解决。对一家用 AI 构建的公司来说，这个组合是显而易见的选择。"
>
> —— Rom Kadria，monday.com 高级软件工程师

## 用 trace ID 连接 ClickStack 与 Hud

两个数据集通过一个刻意做得很朴素的机制保持关联：trace ID。Hud 捕获的取证信息会用与 ClickStack 存储在其 trace 和日志中相同的 trace ID 来富化。正是这个共享键，让这套组合不止于两个并排的产品。

[观看演示视频](https://clickhouse.com/uploads/Hud_issue_Hyper_DX_1_52a90d860b.mp4)

当 Hud 识别出某个失败或退化的函数时，它的取证信息会精确定位涉及的 trace，并直接链接到 ClickHouse 中对应的日志。这把工程师直接带到相关信号前，不必去扫低信噪比的数据，也不必手工按时间范围缩窄调查。这个集成反过来也成立：当 ClickStack 检测到问题，agent 可以向 Hud 查询理解并修复所需的代码级上下文。

> 💡 **译注**：用 trace ID 而不是自建一套关联 ID，是关键的设计取舍。trace ID 本来就在 OTel 语境里天然贯穿一次请求的所有服务与 span，它既是分布式追踪的主键，也已经被写进日志里；复用它意味着无需新增字段、无需数据回填，也不需要两个产品互相回调查询——代价只是要求 Hud 的样本必须落在同一次被追踪的请求上。

## 带着根因一起到达的告警

许多回归一开始都很小：某条查询变慢、某条代码路径消耗了更多资源、某个函数在一种特定负载下表现异常。这些变化会先出现在函数级数据里，之后才在服务级指标或用户反馈中显现。

Hud 的 Runtime Code Sensor 检测这些问题，并把它们与失败或性能回归的代码级根因一起标记出来。

> "我们的用户已经信任 ClickHouse 能在规模下存储和查询他们的 OpenTelemetry 数据。正在发生的转变，是从「仅仅盯着系统或调查问题」转向「用这些数据做日常工程决策」。Hud 把可观测性数据与背后的代码和改动连起来，让整套栈对用 AI 构建和交付软件的团队更有用。"
>
> —— Mike Shi，ClickHouse 可观测性负责人

---

## 用 Hud 与 ClickStack 亲手看运行时洞察

了解 ClickStack 与 Hud 如何帮助你的团队更快、更放心地交付 AI 生成的代码。今天就可以预约演示。

[预约演示](https://clickhouse.com/company/contact?loc=blog-cta-1528-see-runtime-intelligence-in-action-with-hud-and-clickstack-book-a-demo&utm_blogctaid=1528)

---

## 构建解锁真正 agentic 工程的智能体工作流

借助 ClickStack 与 Hud，团队可以构建把更多运行时上下文引入 SDLC 的 agentic 编码工作流。该集成支持 bring-your-own-agent 模式，包括：

1. 面向错误与性能退化的自动分诊与自动修复工作流。
2. 发布监控工作流：新版本一上线就与之前版本对比并立即标记回归，同时给出回滚机制，以及基于 Hud 根因数据生成的代码级修复。
3. 部署前风险评估：用来自生产环境的真实运行时行为给 PR 打分。

![](https://clickhouse.com/uploads/clickstack_hud_aug2026_image1_8818d57a84.png)

![](https://clickhouse.com/uploads/clickstack_hud_aug2026_image4_5ae2610e6f.png)

运行时洞察可以用来简化 agentic 编码，办法是盯住真正的瓶颈：团队如何把 AI 生成的代码安全地交付到生产。一段 AI 生成的改动在上线之前，会先依据受影响函数在生产中的真实表现被评估——拿真实的参数与行为取证数据做对比，于是有风险的改动会被拦下来等待评审、测试或修正。

有了 ClickStack 与 Hud，agent 不再只是对孤立的告警或静态代码做推理，而是对真实的、近期的运行数据做推理，其中带有函数级上下文，也带有应用行为的历史。这才让自主工程变得足够可信、足够安全。

> "AI 正在加速团队产出代码的速度，但要带着高度信心安全交付，需要生产环境的上下文。Hud 与 ClickHouse 以空前的广度和深度带来真实的生产行为，让团队可以构建一个「懂生产」的 AI SDLC：上线前拦截、上线后主动验证、出问题即修——全部基于真实的运行时事实。与 ClickHouse 一起，我们正在把这种洞察带到整个 AI SDLC 上。"
>
> —— Roee Adler，Hud CEO

## 开始使用

随着 AI 写出越来越多的软件，ClickHouse 与 Hud 正在构建一套「懂生产」的工程栈，让运行时洞察在 AI SDLC 的每个阶段都可用。

在我们扩展这项集成的过程中，很期待听到你的使用体验。

想试用的话，安装 Hud SDK 并把它接入你的 ClickStack 账号。运行时洞察就会与你已经在收集的 OpenTelemetry 数据一起流动起来。可以[阅读文档](https://docs.hud.io/docs/clickhouse-clickstack-integration)完成配置。

---

## 今天就试试

了解 ClickStack 与 Hud 如何帮助你的团队更快、更放心地交付 AI 生成的代码。今天就可以预约演示。

[预约演示](https://clickhouse.com/company/contact?loc=blog-cta-1529-try-it-today-book-a-demo&utm_blogctaid=1529)

---

## 总结

- **分工按「层级」而不是「功能」划分**：ClickStack 回答「哪个服务、哪个部署、哪个端点」，Hud 回答「哪个函数、哪一行、哪次改动」，两者不重叠，所以能叠起来用而不是互相替代。
- **trace ID 是这套集成的最小公共契约**。它已经在 OTel 里贯穿请求全链路并写进日志，复用它几乎零成本；代价是采样必须对齐，否则两边的数据关联不上。
- **补的是自动埋点的盲区**：OTel 自动埋点覆盖库与框架边界，团队自己写的业务函数（也正是 AI 生成代码集中的地方）没有 span，Hud 声称无需手工埋点就能覆盖这一层。
- 三个落地场景的价值排序很清楚：**部署前风险评估**最省事（拦在门外），**发布监控**最直接（版本对比 + 回滚），**自动分诊/修复**最省人力但最依赖上下文质量。
- 适用边界要看清：这是一次集成公告，效果取决于你是否已经在用 ClickStack 收 OTel 数据、以及是否有 coding agent 工作流可以接入 MCP server。如果只是想要更好的日志检索，这套组合并不解决问题。
