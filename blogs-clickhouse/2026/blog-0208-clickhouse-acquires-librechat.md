# ClickHouse 收购 LibreChat，用开源 Agentic Data Stack 让 AI 驱动的分析走向大众

> 原文标题：ClickHouse acquires LibreChat to democratize AI-driven analytics through the open-source Agentic Data Stack
> 原文链接：https://clickhouse.com/blog/clickhouse-acquires-librechat
> 发布日期：2026-07-28
> 原文作者：Tanya Bragin

---

## 核心要点

- ClickHouse 收购了开源 AI 聊天平台 LibreChat，创始人 Danny Avila 及其团队一并加入；两者共同构成开源 **Agentic Data Stack** 的基础。
- 内部实践数据：基于 LibreChat + ClickHouse 的 agent **DWAINE** 已承担 **70%** 的数仓查询、服务 **200+** 用户，截至 2025 年 10 月每天处理 **3300 万** LLM token（上线几个月时才 1500 万）。
- 落地案例覆盖多个行业：Shopify 接入了 **30 多个**内部 MCP server、拥有数千个自定义 agent；cBioPortal 用它把癌症基因组学数据的探索做成原型；Fetch 在 ClickHouse 上构建了 FAST 分析产品。
- 现有 LibreChat 部署**运维不变**；ClickHouse 用户将获得原生 LibreChat 体验、更强的数据可视化、企业级安全治理，以及定制语义层。
- 收购的逻辑主线是「缩短问题与答案之间的距离」，让任何用户都能直接对话 PB 级数据。

## 导读

这是一篇收购新闻稿，回答的问题是：当 MCP 与 agent 已经能直接查数据库时，企业到底还缺什么。ClickHouse 的判断是缺一个统一的、可控的、面向多模型的前端，于是收购了 LibreChat，把它和自己的查询引擎拼成一套「Agentic Data Stack」。文中给出了 Shopify、cBioPortal、Fetch 三个真实部署场景和 DWAINE 的运行数字，也写明了后续会补的企业级能力。读完可以判断这套栈适合替代什么、以及它离生产可用还差哪几步。

---

旧金山，2025 年 11 月 4 日——ClickHouse, Inc.（全球最快、最流行的实时分析数据库背后的公司）今日宣布收购 LibreChat，这是一个领先的开源 AI 聊天平台，为与大语言模型（LLM）交互提供统一界面。此次收购将 LibreChat 创始人 Danny Avila 及其团队带入 ClickHouse。

ClickHouse 与 LibreChat 共同构成了开源 Agentic Data Stack 的基础，让团队能够部署通过自然语言分析和操作大规模数据集的 AI agent。这种向 agentic 分析的转变，已经在改变 Shopify、Daimler Truck、Fetch、cBioPortal 等组织利用数据的方式，展示了它在真实应用中的即时价值。

在 Shopify，LibreChat 已经成为内部 AI 工作流的核心。Shopify 资深工程师 Matt Burnett 表示：「LibreChat 支撑着 Shopify 全公司反射式的 AI 使用。它几乎被普遍采用，拥有数千个自定义 agent，团队用它解决真实问题、提升生产力并保持高质量标准。通过连接 **30 多个**内部 MCP server，它让全公司对关键信息的访问变得大众化。」

在医疗领域，cBioPortal 使用 ClickHouse 与 LibreChat 组合而成的 Agentic Data Stack 解锁了新的研究能力。cBioPortal 生物信息软件工程经理 Ino de Bruijn 表示：「借助 ClickHouse、MCP 和 LibreChat 这套栈，我们很快向 cBioPortal 用户交付了一个原型，让他们能够对癌症基因组学与治疗轨迹提出全新的问题、快速得到答案，并以现有 UI 无法做到的方式探索数据。它把发现的能力直接放到了癌症研究者的指尖。」

这次收购 LibreChat，正值企业快速采用 agentic 分析，以让数据访问大众化、缩短获取洞察的时间。领先的移动奖励平台 Fetch 就在 ClickHouse 上构建了其 FAST AI 分析产品，把家庭购买行为转化为可行动的商业智能。Fetch 机器学习总监 Sam Corzine 表示：「我们把 agentic 分析视为数据交互的未来，它让信息的使用更直观、更动态、更有影响力。凭借无可匹敌的速度与可扩展性，ClickHouse 恰好有能力支撑这一代新的 agentic 体验，我们很高兴能一起深化合作。」

ClickHouse 在内部也用 agentic 分析：由 LibreChat 和 ClickHouse 驱动的 **DWAINE**（Data Warehouse AI Natural Expert）目前承担了超过 **200** 名用户约 **70%** 的数仓查询；截至 2025 年 10 月，它每天处理 **3300 万** LLM token——而刚上线几个月时这个数字是 1500 万。

ClickHouse 工程总监 Dmitry Pavlov 表示：「最让我印象深刻的是 LibreChat 那个持续创新的活跃社区。ClickHouse Cloud 极快的查询性能与 LibreChat 灵活的多 LLM 架构之间的协同，正在开启新一代数据分析 agent——实时、安全、强大且易得。」

对现有 LibreChat 部署，运维保持不变，同时继续投入开源项目与社区。ClickHouse 用户将获得更强的集成能力，包括与 ClickHouse Cloud 实例并列的原生 LibreChat 体验、扩展的数据可视化支持、企业级安全与治理，以及定制的语义层。这些投入将确保 Agentic Data Stack 完全达到企业级就绪，满足全球最苛刻组织的要求。

ClickHouse CEO Aaron Katz 表示：「数据技术的每一次突破，本质上都是在缩短问题与答案之间的距离。通过与 LibreChat 联手，我们正在处理这段距离。现在，任何用户都能直接对话 PB 级数据，并立刻拿到可行动的洞察。」他接着说：「随着 AI agent 在各行各业扩散，胜出的将是那些能把人类智能与机器规模的数据处理无缝连接起来的公司。分析的未来不只是仪表盘，而是能解读数据、触发工作流、驱动实时决策的智能 agent。ClickHouse Agentic Data Stack 让这个未来今天就可用。」

### 关于 ClickHouse

ClickHouse 是一个快速、开源的列式数据库管理系统，为规模化实时数据处理与分析而构建。ClickHouse Cloud 以高性能为设计目标，提供卓越的查询速度与并发能力，非常适合需要从海量数据中即时获得洞察的应用。随着 AI agent 越来越多地嵌入软件、并产生更频繁更复杂的查询，ClickHouse 提供了一个为应对这一挑战而专门打造的高吞吐、低延迟引擎。ClickHouse 受到 Sony、Tesla、Anthropic、Memorial Sloan Kettering、Lyft、Instacart 等领先公司的信任，帮助团队以可扩展、高效、现代的数据平台解锁洞察、驱动更明智的决策。更多信息请访问 [clickhouse.com](https://clickhouse.com)。

### 关于 LibreChat

LibreChat 是一个领先的开源 AI 聊天平台，为与多个大语言模型交互提供统一界面。该平台让用户与组织对自己的数据、agent 和对话拥有完全控制权，同时支持规模化的企业级部署。

### 联系方式

Tanya Bragin
ClickHouse, Inc.
tanya@clickhouse.com

> 💡 **译注**：「Agentic Data Stack」这个词的分量落在「MCP」上。传统 BI 的链路是「人写 SQL → 看板 → 人解读」，中间每一步都要人翻译；而 MCP server 把数据库的表结构、语义层、查询能力包装成 agent 可调用的工具，模型才可能自己决定查哪张表、聚合哪个维度。Shopify 接 30 多个 MCP server 的意义就在这里——不是给聊天框加了个数据库连接，而是把公司内部分散的数据源都变成 agent 可触达的工具面。也正因如此，后面提到的「定制语义层」才是关键补丁：没有统一的指标定义，agent 会一本正经地算出互相矛盾的数字。

---

## 总结

- 这次收购解决的是前端与入口问题：ClickHouse 早已是最快的分析引擎，缺的是一个统一、多模型、可控的对话式界面，LibreChat 补的正是这一块。
- DWAINE 的数字是最有说服力的内部验证——70% 的查询占比、200+ 用户、日处理 3300 万 token，说明 agent 承担主要查询流量在真实组织中已经成立。
- 三类角色受益点不同：数据专业人员获得 agent 表现的可见性，开发者获得调试工具，业务用户直接用自然语言提问。
- 对存量用户是零冲击：LibreChat 现有部署运维不变，开源项目继续投入，变化主要体现在与 ClickHouse Cloud 的集成深度上。
- 值得关注的后续是企业级拼图——数据可视化、安全与治理、定制语义层，这三项决定这套栈能否从「好用的原型」走到「受监管的生产系统」。
