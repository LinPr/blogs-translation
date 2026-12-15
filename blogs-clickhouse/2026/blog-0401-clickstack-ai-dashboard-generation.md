# ClickStack 推出 AI 看板与工作流生成

> 原文标题：Introducing AI dashboard and workflow generation in ClickStack
> 原文链接：https://clickhouse.com/blog/clickstack-ai-dashboard-generation
> 发布日期：2026-07-18
> 原文作者：Alex Fedotyev

---

## 核心要点

- ClickStack 新增 **AI 看板生成**：用一句 prompt 描述你想理解什么，它自动探索遥测数据、生成查询、校验可视化并拼出看板。
- 不是「把 prompt 丢给 LLM 再返回成品」，而是复用 **AI Notebook** 把生成过程做成一次可回溯的调查：每一步查询、可视化与结论都留痕、可编辑、可分支。
- 还能从单个 prompt 生成**多个互相连接**的看板，组成完整的排查工作流——底层依赖 ClickStack 的 `dashboard actions` 能力。
- 生成器没有硬编码任何看板能力，它调用的是**与外部 agent 相同的 ClickStack MCP server**，因此平台新增能力会立刻对内外同时可用。
- 这套设计与「Bring Your Own Agents」理念一致：Claude Code、Cursor、Codex CLI 只要接上 `https://mcp.clickhouse.cloud/clickstack` 就能做同样的事。

## 导读

这篇讲的是 ClickStack 里新加的 AI 看板生成，但它真正想论证的不是「AI 能画图」，而是「好的看板本来就来自一次次调查，所以生成过程也应该被保留成调查」。作者反复强调他们的刻意选择：不用一次性后台任务，而是在 AI Notebook 里让模型和 SRE 一起探索、验证、逐步搭建。这样一来，产出的不只是一张看板，还有一份可回看、可分支、可继续改的调查记录；更进一步，多个看板可以通过 dashboard actions 连成工作流，而支撑这一切的依然是给外部 agent 用的那套 MCP 工具链。

---

## 从 prompt 到看板与工作流

做一个有用的看板，远不止把几张图摆到画布上。你需要理解自己的遥测数据，提出正确的问题，写查询，挑合适的可视化，而且往往要迭代好几轮才能得到一份值得分享的东西。

今天，我们发布 ClickStack 的 AI 看板生成功能，把其中大部分工作去掉。你不再需要手工搭建看板，而是描述你想理解什么，ClickStack 替你把看板生成出来。无论你想要服务健康总览、按端点拆分的延迟，还是按部署分组的错误，都可以从一句 prompt 开始，而不是从 SQL 和可视化构建器开始，然后在此基础上继续打磨。

这个功能有意思的地方，并不只是它能生成看板。排查很少始于、也极少终于一张看板，而做出一张有用的看板，本身就要求先理解底层数据、再决定可视化什么。ClickStack 没有让 LLM 直接吐出一个成品，而是通过 AI Notebook，用与外部 AI agent 相同的 MCP 工具去调查数据。这个过程让它能解释自己的推理、生成互相连接、组成完整排查工作流的多个看板，并留下一份完整记录，供你检查、打磨或日后继续构建。

## 让可观测性更易得

搭看板历来是从可观测性平台获得价值时最大的门槛之一。AI 看板生成去掉了其中大部分工作。你不再从一块空画布开始，而是描述你想理解什么，ClickStack 去探索你的遥测数据、生成查询、校验可视化结果，并拼出一张你可以立刻开始用的看板。每个图表都完全可编辑，所以生成出来的看板是起点，而不是成品。

对有经验的用户来说，这大幅减少了做日常看板的时间。对刚接触 ClickStack 的团队来说，它去掉了 schema 探索与写查询这两道学习曲线，让他们专注于理解自己的系统，而不是学习平台的机械操作。

体验从一句 prompt 开始。

![](https://clickhouse.com/uploads/image2_8ec42cd02e.png)
*在这里，我们要求用热力图展示 span 性能随时间的变化，并清晰标出 p90 与 p99 延迟，以暴露尾延迟问题*

从这里开始，ClickStack 着手生成所要求的看板。乍看之下，这似乎可以交给一个后台 worker：调用 LLM，过几秒钟返回一张做好的看板。我们刻意选了另一条路。

## 搭看板本身就是一次调查

把 prompt 发给 LLM，几秒钟后返回一张成品看板，这本来很容易做到。但那不符合好看板实际被做出来的方式。搭看板是一个调查过程。工程师探索遥测数据、检查字段、验证假设、试查询，逐步拼出一组能回答某个问题的可视化。ClickStack 的 AI 看板生成遵循的正是同样的过程。

正因如此，每一张生成的看板都是在 ClickStack 已有的 AI Notebook 功能里构建的——那是一个协作式调查工作区，模型与 SRE 一起探索遥测数据、验证假设、一步步把看板搭起来。每一条查询、每一个可视化、每一项发现都被记录进一份持久、可编辑的调查里，让模型能够展示它是如何得到最终看板的，而不是直接把成品丢给你。

[观看演示视频](https://clickhouse.com/uploads/building_dashboard_B_fullres_crf32_2783376cc8.mp4)

生成结束后，notebook 依然完全可编辑。你可以修改查询、重新生成可视化，或者从这次调查的任意一点分支出去探索另一种思路。notebook 还会解释每个可视化为什么被放进来，让你在使用之前能够校验这张生成的看板。

![](https://clickhouse.com/uploads/image5_09aed11427.png)

notebook 的最后一个 cell 直接链接到生成的看板，从调查到成品之间的过渡是无缝的。看板会成为你的主工作区，而 notebook 则作为一份完整、可编辑的历史保留下来，你可以随时回去打磨查询、分支调查，或者随着理解加深再生成更多看板。

![](https://clickhouse.com/uploads/image3_cd12283343.png)

## 从看板到工作流

生成一张看板，连同产出它的那次调查，都很有用，但看板很少能单独解决问题。大多数排查从高层总览开始，再收窄到某个服务、端点、部署或 trace。实践中，工程师在诊断问题时会在一组互相关联的看板之间来回切换。

这正是 AI 看板生成超越「生产力功能」的地方。ClickStack 最近的若干新增能力，包括 [dashboard actions](https://clickhouse.com/blog/whats-new-in-clickstack-may-2026#dashboard-actions)，让看板可以被连接成排查工作流。由于这些能力通过 AI 看板生成所使用的同一套 MCP 工具暴露，模型可以自动把这些工作流搭出来。

你不必只要求一张看板，而是可以要求 ClickStack 创建一整套工作流。在下面的例子里，prompt 要求的是一张系统健康总览，并链接到服务级看板。

![](https://clickhouse.com/uploads/image8_50660884ad.png)

模型调查遥测数据，生成两张看板，配置它们之间的链接，并在工作过程中解释每一步。

[观看演示视频](https://clickhouse.com/uploads/multi_dashboard_building_D_1280p_mp4_7b7861e03d.mp4)

到调查结束时，notebook 产出的是两个互相连接的看板产物，而不是一个。第一个提供全集群视角的系统健康视图，第二个聚焦调查过程中识别出的那些具体服务。

[观看演示视频](https://clickhouse.com/uploads/ai_dashboards_navigation_B_fullres_crf32_aa676dbedb.mp4)

ClickStack 产出的不是一张孤立看板，而是一套用户可以立刻开始探索和扩展的排查工作流。

## 一套 MCP 工具链，到处可用

本文中展示的看板都利用了诸如阈值感知的[配色方案](https://clickhouse.com/blog/whats-new-in-clickstack-may-2026#dashboard-actions#custom-color-palettes-for-number-visualizations)和 [dashboard actions](https://clickhouse.com/blog/whats-new-in-clickstack-may-2026#dashboard-actions)这样的能力。这些能力没有任何一项被硬编码进看板生成器。相反，notebook 用的是与外部 agent 相同的 ClickStack MCP server，因此它能访问同一套高层可观测性与看板管理工具。

这体现了我们更宏观的[「带上你自己的 agent」](https://clickhouse.com/blog/the-future-of-observability-not-one-proprietary-ai-agent-thousands-by-teams)理念。我们不认为可观测性工作流应该被限制在 ClickStack 内部的单一 AI 体验里。许多团队已经在用 Claude、Cursor 或 Codex 这类工具构建自己的 agent、prompt 和自动化。通过在 ClickStack MCP server 上暴露同一套语义化工具，这些 agent 可以用与 ClickStack 自身完全相同的 API 来创建、打磨、扩展看板，无论那些看板是手工创建还是由 AI 创建。

**从 Claude、Cursor 或 Codex 使用 ClickStack MCP server**

在 ClickStack 服务内进入 Team Settings → API & Agents。这里你能找到为受支持客户端预配置好的 MCP 连接串，包括 Claude Code、Cursor 和 Codex CLI，以及完成鉴权所需的凭证。

![MCP 连接串](https://clickhouse.com/uploads/image4_aa6e884ebd.png)

> 用与之前相同的 prompt，我们也可以通过 MCP 工具从 Claude 生成一张看板。流程基本相同，同样需要那一步校验，用来确认看板符合所要求的系统总览与服务下钻视图。

例如，要把 ClickStack 加到 Claude Code 里：

```bash
claude mcp add clickstack --transport http https://mcp.clickhouse.cloud/clickstack --header "x-service-id: <your-service-id>"
```

添加完 server 后，启动 Claude Code 并运行：

```bash
/mcp
```

选择 clickstack 完成 OAuth 鉴权流程。连上之后，Claude 就能使用本文中描述的同一套看板与工作流管理工具。

这样得到的就是一条会一起演进的工具链。每当新的看板能力被构建出来，它立刻通过 MCP server 可用，因此也立刻在 ClickStack 内部以及外部 agent 那里可用，无需另做实现。

## 结论

AI 看板生成让 ClickStack 更容易上手，但我们的目标从来不只是让看板更好搭。目标是让排查更好做。通过把看板创建当作一次调查，每一张生成的看板背后都有完整的历史：查询、推理与决策。这份历史是可编辑的，让用户能在初始看板生成很久之后，继续打磨、分支和扩展这次调查。

我们认为看板生成只是开始。更有意思的问题在工作流生成。工程师不会用彼此孤立的看板解决问题，他们是在一串相互连接的调查中来回移动来解决问题的。把 AI Notebook、dashboard actions 和 ClickStack MCP server 结合起来，ClickStack 能够从一句 prompt 生成这些工作流，而随着平台及其连接可视化组件的能力演进，这项能力还会继续扩展。

---

## 今天就上手

想看看托管版 ClickStack 在你自己的可观测性数据上表现如何？几分钟就能开始用 Managed ClickStack，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=o11y&loc=blog-cta-1337-get-started-today-sign-up&utm_blogctaid=1337)

---

## 总结

- **生成的是调查，不是图片**：AI Notebook 保留了每条查询、每个可视化与每条推理，看板只是这次调查的最终产物；这也意味着你可以从任意一步分支重做。
- **过程可校验**：notebook 会解释每个可视化为何被放进来，让用户在使用前判断生成结果是否可信，而不是盲信一个黑箱输出。
- **工作流才是真正的解法**：单个看板很少能独立定位问题，dashboard actions 让看板之间可以跳转，因此 prompt 可以直接要求生成「总览 + 下钻」的多看板组合。
- **一套工具链两处生效**：生成器不自造轮子，直接调用 ClickStack MCP server；这意味着任何新看板能力会自动同时对内嵌 AI 与外部 agent 开放，不会出现两套实现漂移。
- **边界要自己把握**：生成结果完全可编辑、可分支，但校验责任仍在人——它缩短的是从 prompt 到初稿的距离，不是从初稿到可信的距离。

> 💡 **译注**：为什么「不把结果一次性返回」是关键技术决策？因为可观测性看板的质量取决于对数据真实分布的理解——字段的基数、时间粒度的可用性、查询代价都可能推翻最初的假设。如果生成器只看 prompt 而不看数据，它就只能猜字段名、拼出语法正确但语义可疑的查询。让模型用与外部 agent 相同的 MCP 工具逐步探查，本质是把「先理解数据再决定画什么」这个人类流程编码进生成过程，代价是耗时更长，收益是每一步都可被人复核。
