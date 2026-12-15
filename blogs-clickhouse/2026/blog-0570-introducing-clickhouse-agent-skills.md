# 正式发布 ClickHouse Agent Skills

> 原文标题：Introducing ClickHouse Agent Skills
> 原文链接：https://clickhouse.com/blog/introducing-clickhouse-agent-skills
> 发布日期：2026-07-28
> 原文作者：Al Brown and Doneyli De Jesus

---

## 核心要点

- 官方发布 [ClickHouse Agent Skills](https://github.com/ClickHouse/agent-skills)，把工程师与社区积累的 ClickHouse 最佳实践打包成可被 AI 助手调用的技能，仓库开源、Apache 授权。
- 首版包含 **28 条带优先级的规则**，覆盖 schema 设计、查询优化、数据摄入三大领域，目标是让通用 LLM 变成 ClickHouse 老手。
- 安装只需一条命令 `npx skills add clickhouse/agent-skills`，CLI 会自动识别本机已安装的 agent 界面并把指令放到正确位置。
- 技能基于 Anthropic 发布的 **Agent Skills 规范**，一种轻量、与具体 agent 无关的格式，让模型在真正需要时才加载领域知识。
- 首版聚焦影响面最大的六类问题：主键选择、数据类型、JOIN 优化、避免 mutation、插入批处理、异步插入，外加物化视图与分区策略两件进阶工具。
- 路线图明确会继续扩展集群配置、引擎级优化、复杂数据管道模式等更深的内容。

## 导读

LLM 写 ClickHouse 代码时经常「能跑但不对」：选错 `ORDER BY`、写出不随数据增长而扩展的 JOIN、忘记批量插入、不知道还有物化视图和专用索引。这些选择在原型阶段看不出代价，等上了生产或者需要扩容时才变成真问题。ClickHouse 官方把答案做成了一套可被 agent 调用的技能包，用 28 条优先级规则把「怎么做对」编码进模型的工作流，而不是指望它每次都去翻文档。本文说明了这套技能的定位、安装方式与首版覆盖范围。

---

我们正在发布官方的 [ClickHouse Agent Skills](https://github.com/ClickHouse/agent-skills)：一组开源的、打包好的技能，其中编码了我们的工程师与社区在 ClickHouse 上总结出的最佳实践。

这些技能为你的 AI 助手提供 **28 条带优先级的规则**，覆盖 schema 设计、查询优化与数据摄入。它能帮助你的 agent 从通用 LLM 变成 ClickHouse 老手。

[这个仓库是开放的，采用 Apache 授权，欢迎所有人贡献](https://github.com/ClickHouse/agent-skills)，所以如果你在「怎样才能用好 ClickHouse」这件事上有过血泪教训，我们很希望你能分享出来。

[演示视频（mp4）](https://clickhouse.com/uploads/dons_agent_skills_demo_90f83c3a19.mp4)

## 快速上手

你可以在几秒钟内把这些技能加到本地环境：

```shell
npx skills add clickhouse/agent-skills
```

这个 CLI 会检测你安装了哪些 agent 界面，并把指令放到正确的位置。

支持技能的 agent 会在合适的时机自动用上它们，但你也可以手动调用（例如在 Claude Code 里可以使用 `/clickhouse-best-practices`）。

## 为什么做这件事

LLM 是很好的加速器，而且我们相信，随着我们朝着 [agentic analytics](https://clickhouse.com/blog/agent-facing-analytics) 演进，它们只会在开发者工作流中变得更加普遍。但是它们（目前？）并不总能对 ClickHouse 这类专用系统做出完全正确的判断。

我们见过一些开发者在 LLM 做出「功能上能用、但并不理想」的选择时撞墙：

* 选错 `ORDER BY` 或数据类型。
* 写出无法扩展的 JOIN，或者没有对插入做批处理。
* 错过物化视图或专用索引。

这些选择会在后面带来摩擦——当你上线到生产，或者需要扩容的时候。我们想支持使用 AI 的开发者，而我们的文档虽然包含了关于「怎样做才对」的大量信息，LLM 却并不总能在正确的时机找到正确的信息。

## 里面有什么

我们是用 Anthropic 最近发布的 [Agent Skills](https://agentskills.io/) 规范来构建这些技能的。这是一种轻量、与具体 agent 无关的格式，让我们可以把深度领域知识编码成 LLM 在真正需要时才调用的形式。

首版聚焦于几乎对所有 ClickHouse 用户都适用、影响最大的最佳实践：


- **Schema 设计**
  - 主键选择
  - 数据类型
- **查询性能**
  - JOIN 优化
  - 避免 mutation
- **数据摄入**
  - 插入批处理
  - 异步插入
- **进阶工具**
  - 物化视图
  - 分区策略

> 💡 **译注**：为什么「打包成技能」比「把文档塞进上下文」更有效？把整本 ClickHouse 文档放进 prompt 既贵又会稀释注意力——模型的上下文预算被大量当前任务用不到的页面吃掉，反而更容易漏掉真正相关的那几条。Agent Skills 的做法是按需加载：平时只暴露技能的名字和一句话描述，等 agent 判断当前任务涉及 ClickHouse 建表或插入时，才把整份规则读进来。这样知识可以写得很细（28 条带优先级的规则），而日常对话的成本接近于零。这也是首版选择「主键/类型/JOIN/mutation/批处理/异步插入」这六项的原因——它们是 SQL 生成时最容易走偏、且一旦建表就难以回头修改的地方。

## 下一步

这仅仅是开始。我们会继续扩充更深入的知识，包括集群配置、引擎特定的优化、复杂数据管道模式等等。

看看[仓库](https://github.com/ClickHouse/agent-skills)，并[来 Slack 找我们](https://clickhouse.com/slack)，告诉我们接下来应该加哪些规则。

## 总结

- **定位**：这是一套「把官方最佳实践编码给 agent」的技能包，不是新功能，也不是新文档站；它解决的是 LLM 在正确时机找不到正确信息的问题。
- **形态**：遵循 Anthropic 的 Agent Skills 规范，与具体 agent 无关；安装靠 `npx skills add clickhouse/agent-skills`，自动识别并适配本机的 agent 环境。
- **范围**：28 条优先级规则，集中在 schema 设计、查询性能、数据摄入三类，另加物化视图与分区策略。
- **为什么是这几项**：主键、数据类型这类决策一旦建表就基本无法回头改，是最值得在生成 SQL 的第一时间纠正的地方；JOIN 与插入批处理则直接决定负载能不能随数据量扩展。
- **适用边界**：技能提供的是「默认正确」的路径，不替代对自身负载的理解——规则的优先级需要在具体 schema、数据分布和查询模式下再判断一次。
