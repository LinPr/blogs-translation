# 用 Agentic Coding 写 ClickHouse 应用：一个人、一套数据栈、一个全栈应用

> 原文标题：Agentic coding with ClickHouse. One person, one data stack, one full-stack application
> 原文链接：https://clickhouse.com/blog/agentic-coding-app
> 发布日期：2026-04-14
> 原文作者：Oussama Chakri

---

## 核心要点

- 作者用 Cursor 在**几天内**独立完成一个全栈零售分析应用 **ClickShop**：Next.js 14 前端、ClickHouse Cloud 分析、ClickHouse 托管的 PostgreSQL 事务、ClickPipes CDC 同步、18 个专用 AI agent、两套可观测（ClickStack + Langfuse）。
- 结论不是「AI 会写代码」，而是「**平台决定架构复杂度**」：当数据平台原生扛住并发访问和混合负载，你就不用再补缓存层和中间件。
- 数据侧走 **Medallion 架构**：Bronze 存镜像原始数据与事件流、Silver 用物化视图清洗去重、Gold 预聚合，仪表盘因此能亚秒级返回。
- 唯一一处两套 o11y 并存的关键区分：**基础设施可观测**（ClickStack，回答「应用健康吗」）与 **LLM 可观测**（Langfuse，回答「agent 答得好不好、一次会话多少钱」）——两者都跑在 ClickHouse 上。
- 全文最有价值的两条经验：安装 Cursor marketplace 里的 ClickHouse / Langfuse **Skills**，避免在每个 prompt 里重复讲最佳实践；项目结束后让 Cursor **把整段对话反编译成一个 Skill**，下次同类项目直接跳过学习曲线。
- 作者明确否认「prompt 到结果是一条直线」：每个干净 prompt 背后都有 AI 误解意图、乱重构、本地能跑上生产就崩的迭代，**review 和纠错的时间比预期多**。

## 导读

这是一位 ClickHouse 解决方案架构师的自述：他既不是前端也不是后端工程师，只有几天时间，却要做出一个能摆到零售客户面前说「你的生产环境可能就长这样」的演示应用。文章回答的是「当数据平台把难的部分原生解决掉之后，一个人靠 AI IDE 究竟能走多远」。读完之后你能拿到三层架构的具体分工、Medallion 各层的职责、两套可观测各自的边界，以及一份可直接复用的 prompt 清单和它没告诉你的代价。

---

## 摘要

我用 Agentic Coding 在几天里做出了一个完整的 AI 应用。

核心经验是：**当你的数据平台原生处理掉那些麻烦的部分，agentic coding 才成立**。开源组件、一致的 SQL 接口、对 AI 友好的工具链，是「跟技术栈搏斗」和「在技术栈之上构建」之间的分水岭。

作为 ClickHouse 的解决方案架构师，我想做的演示不能停留在幻灯片和截图上，得是零售客户一眼就能代入自己的东西：一个叫 **ClickShop** 的全栈零售分析平台。这个应用把实时分析（仪表盘亚秒级查询数十亿行）和事务型工作流（订单管理、合同摄入、客户更新）放在一起，再加上 18 个针对不同业务角色（CEO、销售、数据分析师）定制的 AI agent，以及一套完整的可观测技术栈，覆盖 LLM 链路追踪（prompt 管理、成本跟踪、用 Langfuse 做评估）和基础设施监控（指标、日志、分布式链路，走 ClickStack）。目标是把东西做得足够真实，能放到客户面前说：这就是你的生产环境可能的样子。难点在哪？我不是前端或后端开发者，而且我只有几天时间。这篇博客会走一遍我是怎么做的、做了哪些架构决策，以及为什么是 ClickHouse 数据栈让整件事成为可能。

下面是这个应用实际的样子：一个 CEO 工作区，有实时 KPI、地理营收拆分，以及一个会查询 ClickHouse 实时数据来回答业务问题的 AI agent。

![clickshop.png](https://clickhouse.com/uploads/clickshop_affb6a4523.png)
*ClickShop Intelligence 界面：高管仪表盘与 AI agent 交互*

## 要解决的问题

作为解决方案架构师，我大部分时间在帮客户设计数据架构。我画图、审 schema、讲查询优化。但一旦要展示 ClickHouse 在真实应用上下文里能做什么，幻灯片就不够用了。我想做点零售客户一看就能明白平台怎么嵌进自己技术栈的东西，不是玩具演示，而是一个带有他们日常面对的那种复杂度的真实应用：分析、事务、AI、监控俱全。

挑战在于，正常建这种应用需要一个完整团队干上几个月。这两样我都没有。于是问题变成：一个人，一把 AI 驱动的 IDE，加上正确的平台，能不能做出可信的东西？

架构长这样：

![clickshop-1.jpg](https://clickhouse.com/uploads/clickshop_1_a4410e27d9.jpg)

应用分三层：

* **前端**（Next.js）为每个业务角色提供独立的工作区。CEO、销售经理、数据分析师，各有自己的仪表盘、自己的数据范围、自己的 AI agent。
* **数据层**把 [ClickHouse](https://clickhouse.com/) 和 [PostgreSQL](https://clickhouse.com/cloud/postgres) 组合起来。ClickHouse 承担分析负载：仪表盘和报表亚秒级查询数十亿行。PostgreSQL 承担事务侧：订单管理、客户更新、合同摄入。[ClickPipes](https://clickhouse.com/cloud/clickpipes) CDC 实时把 PostgreSQL 的变更同步进 ClickHouse，所以分析看到的一直是最新状态。而对偏好 Python 的数据科学家，[chDB](https://clickhouse.com/docs/chdb)（一个进程内的 ClickHouse 引擎）让他们继续用熟悉的 Pandas 工作流，执行在底层下推到 ClickHouse。
* **智能体层**（[LibreChat](https://www.librechat.ai/) + LLM）驱动 18 个专用 AI agent。LibreChat 管理对话与路由，每个 agent 有自己的 system prompt、上下文和数据范围。CEO agent 解释上周营收为什么掉了，销售 agent 找出哪些产品在起量，数据 agent 帮忙写并优化 SQL 查询。

在此之上，应用还有两套彼此独立的可观测层。这个区分很重要，因为监控一个 AI 应用意味着盯两件完全不同的事：

![clickshop-3.jpg](https://clickhouse.com/uploads/clickshop_3_1ee25e0091.jpg)

* **基础设施可观测**（[ClickStack](https://clickhouse.com/cloud/clickstack)）：经典的应用监控。指标（CPU、内存、请求延迟）、日志、通过 OpenTelemetry 采集的分布式链路。它回答：应用健康吗？API 调用慢吗？瓶颈在哪？
* **LLM 可观测**（[Langfuse](https://langfuse.com/)）：这是 AI agent 特有的。它跟踪每一个发给 LLM 的 prompt、每一个返回的响应、每次调用的成本、延迟，并支持质量评估（自动评分与人工评审）。它回答的是另一个问题：agent 答得好不好？哪些 prompt 需要调？每段对话花了多少钱？

Langfuse 和 ClickStack 都跑在 ClickHouse 上。再加上用于分析的 ClickHouse Cloud、由 ClickHouse 托管的 PostgreSQL 负责事务、ClickPipes 负责数据搬运，整套技术栈跑在一个平台上。

{{< figure src="/images/posts/clickhouse/blog-0060-agentic-coding-app/01-layers.svg" caption="ClickShop 的分层：三层业务（前端、分析侧的 ClickHouse、事务侧的 PostgreSQL，由 ClickPipes 打通）叠上两套边界清晰的可观测——ClickStack 看基础设施，Langfuse 看 LLM 调用。" >}}

## 为什么选 agentic coding，为什么是现在

AI 辅助编码已经从新鲜玩具变成工作流的标配。作为解决方案架构师，我注意到这些工具成熟到足以做一件我琢磨了很久的事：不依赖工程团队，自己建一个完整的演示应用。

动机很实际。我见零售客户时，对话常常是同一个走向：他们想看到 ClickHouse 怎么处理自己的用例，不是在跑分里，而是在一个看起来像他们真实环境的东西里。有真实数据的仪表盘、能回答业务问题的 agent、能展示底层发生了什么的监控。幻灯片做不到这些，一个能跑的应用可以。

所以我决定试试。我拿起了 Cursor——一个能从自然语言生成代码的 AI 驱动 IDE——给自己定了个简单的目标：做一个能在客户会议上用的零售分析平台，全栈跑在 ClickHouse 数据栈上。

## Cursor 作为 AI 驱动的 IDE

这个项目我用的工具是 [**Cursor**](https://cursor.com)，一个从自然语言 prompt 生成代码的 IDE。实际工作流是这样：你描述需要什么，Cursor 写代码，你审阅，必要时调整，然后进入下一个功能。

对这个项目，循环很直接：

1. 我用平实的英文描述一个功能（例如：「做一个仪表盘，显示最近 30 天按国家划分的营收，数据查 ClickHouse」）
2. Cursor 生成前端组件、API 路由和 SQL 查询
3. 我审阅输出，本地测试，必要时迭代
4. 一旦跑通，我推到 [GitHub](https://github.com)，[Vercel](https://vercel.com) 自动部署

有一件事帮助很大：ClickHouse 是开源的，文档也很充分。LLM 本来就知道 ClickHouse SQL、MergeTree 引擎族等等。技术栈里其他开源组件同理：PostgreSQL、LibreChat、Langfuse。因为这些项目有大量公开的代码库和文档，AI 从一开始就能生成相关的代码，来回次数少得多。这是构建在开源之上的真实优势：如果是专有的闭源数据库，LLM 根本接触不到代码库和内部实现，只能靠猜，猜错的概率就高得多。

> 💡 **译注**：为什么「开源」会直接变成编码 agent 的产出质量？因为 LLM 的能力边界由训练语料决定，而闭源数据库的内部实现（系统表结构、错误信息措辞、配置项名称、驱动 API 细节）大多不在语料里。agent 遇到这类未知时不会停下来问，而是按「最像的已知模式」补全——于是生成的 `ORDER BY` 键、TTL 语法、连接参数看起来合理却跑不通，你还要花更多轮去纠正。开源项目把「猜」变成「回忆」，这才是省下来的那部分时间。

### Cursor marketplace 与 Skills

在此之上，Cursor 有一个 **marketplace**，可以安装社区构建的 skills。Skills 是小型知识包，教 AI 某个特定工具的最佳实践。这个项目我装了 **ClickHouse Best Practices** [skill](https://github.com/ClickHouse/agent-skills) 和 **Langfuse** [skill](https://github.com/langfuse/skills)，两者在 marketplace 里都能直接找到。它们引导 AI 选对引擎、正确设计 schema、遵循集成约定，我不必在每个 prompt 里重复解释这些。

再给一个实用技巧：任何项目结束时，在已经用 Cursor 迭代了数小时、架构也稳定之后，让 Cursor 把整段对话转成一个 skill。它会把期间确立的所有决策、模式和约定固化下来，下次你开同类项目时，完全跳过学习曲线。

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-359-get-started-today-sign-up&utm_blogctaid=359)

## 一步步构建 ClickShop

这一节我想逐层走一遍应用是怎么拼起来的。我刻意保持在较高层面，让整体思路容易跟上——这里的目标是给你全局图。

### 从数据层开始

我建的第一样东西是数据基础。应用需要两类负载：事务型（创建订单、更新客户、摄入合同）和分析型（仪表盘亚秒级查询数十亿行）。我没有去选两家不同厂商，而是用了 ClickHouse 数据栈：**由 ClickHouse 托管的 PostgreSQL** 负责事务侧，**ClickHouse Cloud** 负责分析侧。

为了让两边保持同步，我配了 **ClickPipes CDC**，把事务数据从 PostgreSQL 实时镜像进 ClickHouse，没有任何外部管道要管。在 ClickHouse 这一侧，数据遵循 **Medallion 架构**：镜像过来的事务数据和原始事件流一起落到 **Bronze** 表，**Silver** 表用物化视图清洗并去重，**Gold** 表做预聚合，结果可以直接支撑亚秒级的仪表盘。

> 💡 **译注**：为什么 Medallion 的三层刚好对应 ClickHouse 的能力？Bronze 只需要「原样落盘」，所以用最朴素的 `MergeTree` 加短 TTL 就够；Silver 的清洗去重天然适合用增量物化视图在写入时完成，而不是事后跑批——这样下游永远看到去重后的状态；Gold 的预聚合则把「十亿行扫一遍」的成本从每次查询挪到每次写入，这是仪表盘能做到亚秒级的原因。关键是每一层都是独立表，你不满意 Gold 的聚合粒度时可以直接重建它，不影响上游。

### 构建前端工作区

数据就位后，我用 Next.js 14 建了前端，部署在 Vercel。每个业务角色都有独立工作区，仪表盘和工具针对其职责裁剪：

* **CEO 工作区**展示高管 KPI、营收分布的世界地图、趋势分析
* **销售工作区**聚焦管道管理、交易探查，以及从 PDF 摄入合同
* **数据工作区**提供交互式 SQL notebook，可以并排查 ClickHouse 和 PostgreSQL，另外还有 **chDB**——一个进程内的 ClickHouse 引擎，让数据科学家写熟悉的 Pandas 代码，而执行在底层下推到 ClickHouse
* 一个 **Diagnostics** 页面校验所有服务是否健康，并允许你生成测试数据

每个工作区还内嵌自己的 AI agent，这就把我们带到智能体层。

### 加入 AI agent

AI agent 由 **[LibreChat](https://www.librechat.ai/)** 驱动，这是一个包含在 ClickHouse 数据栈里的开源智能体平台。每个角色都有专用 agent，各有 system prompt、数据范围和上下文。CEO agent 关注高层业务指标，销售 agent 理解管道和营收，数据 agent 帮忙写并优化 SQL 查询。

在对话之上，**Langfuse** 负责 LLM 可观测这一侧：每个 prompt 都有版本，每个 agent 响应都被追踪，成本按会话记录，质量可以通过自动评分或人工评审来评估。

### 用可观测闭环

我加上的最后一层是通过 **ClickStack** 做基础设施可观测。应用通过一个 OpenTelemetry collector 把指标、日志和分布式链路导出到 ClickHouse，ClickStack 在此之上提供仪表盘、告警和会话回放。这意味着我能精确看到用户加载一个仪表盘或向 agent 提问时发生了什么：调用了哪个 API、ClickHouse 查询花了多久、响应有没有被缓存。

再加上 Langfuse 的 LLM 可观测，应用就有了两套互补的监控层：一套看基础设施，一套看 AI。两者都跑在 ClickHouse 上。

## 构建 ClickShop 用到的 prompt

现在你有全局图了，下面是我构建各层时用到的一些 prompt。为了把博客聚焦在思路和架构上，我对它们做了简化。后续文章会深入给出完整 prompt、代码样例和实现细节。

关键洞察是：好的 prompt 读起来像给同事的交代，而不是像代码。你塞进去的领域知识越多，输出越好。

![clickshop-2.jpg](https://clickhouse.com/uploads/clickshop_2_0bcfd80649.jpg)

### 数据层

*「我需要 PostgreSQL 放运营数据（客户、商品、订单、支付），ClickHouse 做分析（页面浏览、购物车事件、结账事件、支付事件、订单事件）。把 schema 设计成一个真实电商平台该有的样子。」*

这里是领域知识起作用的地方。我一开始就点明双数据库策略，Cursor 为每个引擎生成了正确的 DDL。对 ClickHouse，它应用了合适的 `ORDER BY` 键、`LowCardinality` 和 TTL 策略；对 PostgreSQL，它建了带外键和索引的关系 schema。

我还从 Cursor marketplace 装了两个 MCP 连接器：一个连 **ClickHouse**，一个连 **PostgreSQL**。MCP 让 Cursor 能直连各个数据库实例、发现 schema、执行查询，我完全不用打开数据库控制台。不用 `clickhouse-client`，不用 `psql`。

### 前端工作区

*「给我建一个带深色/浅色主题的 Web 应用。我要给 CEO、销售经理、数据分析师各自的独立工作区。加一个落地页和导航栏。」*

这一个 prompt 生成了项目结构、样式、布局和导航。之后每个工作区再增量构建，配上自己的仪表盘、数据范围和内嵌的 AI agent。

### AI agent

*「把 LibreChat 加到项目里。我要它嵌入每个工作区用于自由对话，同时作为 API 驱动专用 agent，每个 agent 回答关于我数据的一个特定问题。」*

LibreChat 承担两个角色：iframe 给用户自由形式的聊天体验，API 驱动针对特定任务的专用 agent（欺诈检测、管道健康、营收分析、查询优化）。每个 agent 有自己的 system prompt 和数据范围。

### 用可观测闭环

*「为 LibreChat 的 agent 接上 Langfuse，它原生支持集成。对 ClickStack，我要对每个组件做完整可观测：链路、日志、指标，以及整个技术栈中每个服务名的会话回放，通过 OpenTelemetry 发送。」*

在 LLM 侧，Langfuse 与 LibreChat 有原生集成：几个环境变量，不用自定义代码。每次 agent 交互自动带会话上下文、prompt 版本、成本跟踪和评估分数被追踪。在基础设施侧，ClickStack 收集分布式链路、指标、结构化日志和会话回放，全部存进 ClickHouse，全部可用 SQL 查询。

### 部署

*「把这个项目推到 GitHub 并部署到 Vercel。确保环境变量都配好了。」*

Cursor 建了仓库、推了代码、配了 Vercel 部署。之后每次 `git push` 都会触发自动重新部署。

## prompt 里看不到的东西

读这篇博客，你可能会以为 agentic coding 是从 prompt 到结果的直线。并不是。上面每一个干净的 prompt 背后，都有 AI 误解意图、重构了我没让它碰的东西、或者生成了本地能跑但生产上崩掉的代码的迭代。你花在审阅和纠错上的时间会比预想的多。Agentic coding 很快，但不是线性的。本文里简化过的 prompt 反映的是最终奏效的版本，不是走通全程的过程。而且每次迭代都有成本：每个 agent 调用、每次 prompt 重试、每段对话都在消耗 token。这正是 Langfuse 变得不可或缺的地方——它按 agent、按会话、按用户跟踪成本，让你知道预算花在哪、哪些 prompt 需要优化。

## 为什么平台很重要

如果这个项目只能让你带走一件事，那就是：**你构建在其上的平台，决定了你的架构会变得多简单或多复杂**。

大多数数据平台并不是为直接服务应用而设计的。它们在并发访问下撞到性能天花板，难以处理混合负载（分析与事务同时进行），逼你加缓存层或中间件来把响应时间拉回可接受范围。你加的用户和 agent 越多，架构在压力下弯得越厉害。最后你是在围绕数据库的局限做设计，而不是在它之上构建。

用 ClickHouse 数据栈，这些我一件都不用处理。ClickHouse Cloud 扛分析负载，由 ClickHouse 托管的 PostgreSQL 处理事务，ClickPipes 原生在两者间同步数据、没有外部管道要搭，LibreChat 提供智能体层，Langfuse 提供 LLM 可观测，ClickStack 提供基础设施监控。这些组件全是开源的，全都把数据存在 ClickHouse 里，全都说 SQL。架构之所以保持简单，是因为技术栈是一致的；而且像我前面提到的，每个组件都开源意味着 AI 本来就知道怎么跟它们打交道。ClickHouse 在让[技术栈对 agent 友好](https://clickhouse.com/ai)上也投入很多：MCP 连接器、IDE skills，以及一套建立在 LibreChat 和 Langfuse 之上的完整智能体数据栈。

这就是让 agentic coding 在数据密集型应用上变得现实的原因。当你的数据平台原生处理掉难的部分，而 AI 又深入理解那个平台时，你把时间花在产品上，而不是管道上。因为活动的部件更少，你迭代得更快。而结果是一个真能上生产的应用，因为地基就是为此设计的。

## 构建在数据之上，而不是管道之上

ClickShop 开始时只是给客户会议用的演示。它变成了更重要的东西：一个证明——一个人，配上合适的数据栈和 AI 驱动的 IDE，可以在几天内做出覆盖分析、事务、AI agent 和可观测的全栈应用。

如果你是开发者或构建者，正在为下一个项目找数据平台，希望这能给你一个具体画面：什么是可能的。ClickHouse 不只是一个快的分析引擎，它是一套完整的数据栈——你可以在里面跑事务、搬数据、监控基础设施、追踪 LLM 调用，并用 SQL 查询一切。这种简洁性才是差别所在。

现在轮到你了。挑一个用例，打开你喜欢的 AI 编码工具（Cursor、Claude Code、Codex，或你偏好的任何一个），开始在 ClickHouse 数据栈之上构建你的应用。

---

## 总结

- **真正的变量是平台，不是模型。** 同样的 Cursor、同样的几天时间，如果底层要自己拼 ClickPipes 之外的同步管道、自己加缓存层扛并发，这个应用做不出来。平台把「难的部分」原生化之后，一个人的产能才有意义。
- **两套可观测不能合并。** ClickStack 回答「应用健康吗」，Langfuse 回答「agent 答得好不好、花了多少钱」。它们在数据模型上就是不同的东西（链路/日志/指标 vs prompt 版本 + 评分 + 成本），只是恰好都落在 ClickHouse 上，所以才能在一个 SQL 界面里同时查。
- **Skills 是这套工作流里性价比最高的一环。** 把 ClickHouse / Langfuse 的最佳实践装成 skill，等于把「每轮 prompt 都要重复的约束」变成一次性加载的上下文；项目完成后把对话反编译成 skill，则是把这次的学习曲线固化成资产。
- **适用边界很清楚。** 这是「一个人几天做出可演示的全栈应用」，不是「一个人替代整个团队上生产」。作者自己承认 review 和纠错占了大量时间，prompt 是简化后的成功版本。
- **成本必须被看见。** agentic coding 的每次重试都在烧 token，这也是 Langfuse 从「可选」变成「必需」的原因——按 agent / 会话 / 用户拆成本，才知道该优化哪个 prompt。
- 一句话概括：先把数据平台选对，agentic coding 才是加速器而不是放大器——它放大的是平台的能力，也是平台的缺陷。
