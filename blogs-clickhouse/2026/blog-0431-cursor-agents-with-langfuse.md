# 用 Langfuse 追踪与评估 Cursor agent，分析引擎由 ClickHouse 驱动

> 原文标题：Trace and evaluate Cursor agents with Langfuse, powered by ClickHouse
> 原文链接：https://clickhouse.com/blog/cursor-agents-with-langfuse
> 发布日期：2026-10-21

---

## 核心要点

- Langfuse Observability 插件通过 Cursor hooks 采集模型调用、工具执行与 token 用量，**每个 prompt 生成一条名为 `Cursor Turn` 的 trace**，其中的 `LLM` 观测项、工具观测项、子 agent 观测项都可下钻。
- 分析底座是 ClickHouse：Langfuse v4 用一张**宽表 `observations`** 把 user、session、tags、environment 与每条观测放在一起，避免为聚合查询再去 join trace 表与 observation 表。
- 成本要从 **trace 总量**读，不能按单次模型调用累加——Cursor 按「每轮」而非「每次模型调用」上报 token 用量，插件把它记在该轮最后一条 `LLM` 观测上。
- 优化闭环是数据驱动的：从成本看板找出异常贵的 turn，把它背后重复的上下文固化成 project rule，再用真实 prompt 组成 dataset + evaluator 验证「成本降了、完成率没掉」才上线。
- 同一套闭环可以套用在你自己用 Cursor 构建的 AI 应用上：离线 dataset 实验在 CI 里卡阈值（`langfuse/experiment-action`），上线后用 online evaluation 给生产 trace 打分，打分差的样本回流进 dataset。

## 导读

代码 diff 只能告诉你「改了什么」，但想改进一个编码 agent，你还得知道是哪几次模型调用、哪些工具产生了这个 diff，时间花在哪，这一轮跑下来花了多少钱。这篇指南给出了一条完整的实操路径：把 Cursor 接上 Langfuse，让每一次 prompt 变成一条可下钻的 trace，再从成本看板反查到具体那几轮为什么贵。它不只讲「怎么装」，还把后半段讲透了——怎么把发现固化成 project rule，怎么用 dataset + evaluator 证明这条规则真的有效而不是自我感觉良好。文末把同一套方法推广到你自己用 Cursor 写的 AI 应用，形成「离线实验 → CI 阈值 → 线上评分 → 样本回流」的闭环。读完你能立刻在自己团队里跑通第一轮。

---

代码 diff 展示了什么被改动了。但要改进 agent，你还得理解是哪些模型调用和工具产生了这个 diff、时间花在了哪里、这一轮跑下来成本是多少。

[Langfuse](https://langfuse.com/) 是我们开源的 agent 可观测性与评估平台，能帮你审视并改进这些工作。Cursor Marketplace 里的 [Langfuse Observability 插件](https://cursor.com/marketplace/langfuse/langfuse-observability) 会把 Cursor 的模型调用、工具执行和 token 用量采集为 trace。ClickHouse 驱动着这些 trace 背后的分析，让你既能调查单次运行，也能跨团队比较模式。

在这篇指南里，我们会把 Cursor 接到 Langfuse，检查一轮昂贵的对话，并用评估来确认某个改动是否真的改善了结果。

## ClickHouse 如何驱动 Langfuse 的分析 {#how_clickhouse_powers_langfuse_analytics}

Agent 可观测性产生的就是分析型数据：模型调用、工具执行、token 用量、延迟和评估分数。ClickHouse 是 Langfuse 背后的分析数据库，同时支撑对单次运行的调查和跨团队的分析。

在 [Langfuse v4](https://langfuse.com/changelog/2026-08-17-langfuse-v4) 中，一张宽表 `observations` 把 user、session、tags 和 environment 与每条观测放在一起。Langfuse 的看板和 [Metrics API v2](https://langfuse.com/docs/metrics/features/metrics-api) 基于这些观测来聚合记录的用量、成本和延迟。把 trace 上下文与每条观测放在一起，这些查询就不必再去 join 独立的 trace 表和 observation 表。

对一个使用 Cursor 的团队来说，这意味着你可以从一条成本趋势出发，找到趋势背后的那些 turn，再检查需要关注的模型与工具活动。

> 💡 **译注**：为什么 Langfuse 要在 v4 里把 trace 字段冗余进 `observations` 宽表，而不是老老实实做范式化？因为分析型查询的形状和事务型查询完全不同。看板上最常见的一类问题是「按用户/模型/时间分组求成本」，如果按范式化建模，这条查询每次都要把 observation 表和 trace 表按 trace_id join 一遍——而这两张表都是逐秒增长的十亿级事实表。ClickHouse 的排序键只能加速单表内的扫描与裁剪，join 虽然支持，但会失去「只读需要的列」这一最大优势。把 user、session、tags 提前拷贝到每一行，代价是存储上的一点冗余（这些字段本身很小，而列式压缩对高重复度的字符串效果极好），换来的是每个聚合查询都退化成单表扫描。这是列式分析库里典型的「反规范化换查询速度」取舍。

## 在 Cursor 里配置 Langfuse 插件 {#set_up_the_langfuse_plugin_in_cursor}

1. 在 [Langfuse Cloud](https://cloud.langfuse.com/) 或你[自托管](https://langfuse.com/self-hosting)的实例里创建一个项目，复制它的 API keys。
2. 从 [Cursor Marketplace 安装 **Langfuse Observability**](https://cursor.com/marketplace/langfuse/langfuse-observability)：打开 **Customize**，进入 **Plugins**，选择 **Browse Marketplace**，然后搜索它。
3. 把密钥写进 `~/.cursor/langfuse.json`：

```json
{
  "publicKey": "pk-lf-...",
  "secretKey": "sk-lf-...",
  "baseUrl": "https://cloud.langfuse.com"
}
```

这个示例用的是 EU 区域。其他区域或自托管实例请使用[集成文档](https://langfuse.com/integrations/developer-tools/cursor)里对应的 base URL。

4. 重启 Cursor，然后向 agent 发一个 prompt。

插件以 MIT 许可开源。它会把 prompt、assistant 消息、工具输入输出、token 用量和其他 trace 元数据发送到你的 Langfuse 项目。文件读取内容的采集默认关闭；要开启需要同时设置 `captureFileContent` 和 `captureToolOutput`。插件会遮盖你的 Langfuse 密钥，并且默认在上传失败时只记日志、不打断 Cursor。在配置里把 `enabled` 设为 `false` 即可停用。[集成文档](https://langfuse.com/integrations/developer-tools/cursor)覆盖了所有选项，以及 Cursor CLI 和 Cloud Agents。

## 一次 Cursor turn 在 Langfuse 里长什么样 {#what_a_cursor_turn_looks_like_in_langfuse}

插件运行在 Cursor hooks 上，每个 prompt 生成一条 trace，命名为 `Cursor Turn`。在其中你会看到：

* 每一条 assistant 消息对应一个 `LLM` 观测项，输入是对话历史，输出是文本、thinking 和请求的工具调用。
* agent 执行的每个工具对应一个工具观测项，例如 `Shell`、`Read`、`StrReplace` 以及各类 MCP 工具，带输入、输出、耗时和错误状态。
* 子 agent 会生成嵌套的 `Cursor Subagent` 观测项；Cursor 压缩上下文时会产生一个 event。

同一次对话的所有 turn 会归入一个 [session](https://langfuse.com/docs/observability/features/sessions)，用户默认取当前登录 Cursor 账号的邮箱，除非你覆盖它。

Cursor 按「每轮」而不是「每次模型调用」上报 token 用量。插件把它记在该轮最后一条 `LLM` 观测上，所以请从 trace 总量读取成本。

## 跨团队追踪成本与用量 {#track_cost_and_usage_across_a_team}

每条 trace 都带着 Cursor 用户、你的 tags 和一个 environment 标签，因此你可以把编码 agent 的 trace 与生产环境的 trace 分开。[自定义看板](https://langfuse.com/docs/metrics/features/custom-dashboards)可以按用户、模型、时间绘制成本与用量，同一套筛选条件也适用于 trace 表。没有价格定义的模型会显示 token 但不显示成本；你可以为它们添加[自定义模型定义](https://langfuse.com/docs/observability/features/token-and-cost-tracking)。要在多个团队推广这套做法，参见 [追踪并优化编码 agent 用量](https://langfuse.com/coding-agents)。

## 找出昂贵的 turn，并验证修复 {#find_expensive_turns_and_check_the_fix}

假设一个团队把 Cursor 推广到了所有工程师。跑了一周 trace 之后，成本看板显示出按开发者和模型划分的开销，其中有几轮显得特别贵。

**1.** 团队打开这些 turn。它们的形状很相似：agent 反复读同样的文件，某条 shell 命令失败后被重试，直到成功。

**2.** 团队把这段重复的上下文固化成一条 project rule，说明相关代码在哪里、该跑哪个构建命令。

**3.** 为了确认这条规则有用，团队用这些真实会话里的 prompt 构建了一个 [dataset](https://langfuse.com/docs/evaluation/experiments/datasets)。一个 evaluator 判断每个任务是否完成，[对比视图](https://langfuse.com/docs/evaluation/experiments/compare-experiments)则把这些分数与成本、延迟并排展示。成本下降且完成率保持住，规则才能发布。

{{< figure src="/images/posts/clickhouse/blog-0431-cursor-agents-with-langfuse/01-flow.svg" caption="优化闭环：把贵的 turn 里重复的上下文固化成 project rule，再用真实 prompt 组成的 dataset 加 evaluator 验证成本下降且完成率不跌，才发布。" >}}

你也可以让 Cursor 自己去做这个检索。[Langfuse 插件](https://cursor.com/marketplace/langfuse/langfuse)会附带 Langfuse skill，通过 Langfuse CLI 把 trace、prompt、dataset 和分数交给 agent。把它和 Langfuse Observability 一起安装，然后问：「列出本周最贵的 Cursor turn，并说明它们的共同点。」

推广之后，第一步里的那张看板会显示每轮成本是否降了下来。

## 在你用 Cursor 构建的 AI 应用上复用同一个循环 {#use_the_same_loop_on_the_ai_application_you_build_with_cursor}

Cursor 也会改你自己应用的 prompt、模型和工具，而每一次改动都可以是一次实验。把真实案例存成 dataset，用 LLM-as-a-judge、[代码 evaluator](https://langfuse.com/docs/evaluation/evaluation-methods/code-evaluators) 或人工评审来定义[分数](https://langfuse.com/docs/evaluation/scores/overview)，在 dataset 上跑这个应用，然后在合并前把这次运行与你当前的版本作比较。在 [CI](https://langfuse.com/docs/evaluation/experiments/experiments-ci-cd) 里，`langfuse/experiment-action` 这个 GitHub Action 会在分数违反阈值时让任务失败。

部署之后，[online evaluation](https://langfuse.com/docs/evaluation/get-started/online) 会用同样的 evaluator 给一部分生产 trace 打分。打分很差的 trace 会被放回 dataset，这样下一轮实验就会覆盖到它们。Langfuse Academy 的 [AI engineering loop](https://langfuse.com/academy/ai-engineering-loop) 描述了完整的循环。

Cursor 可以帮你把这套东西搭起来。装好 Langfuse skill 后，向 agent 发这样的 prompt：

```bash
Set up offline evaluation for this application with Langfuse.
```

## 开始使用 {#get_started}

创建一个 [Langfuse Cloud 项目](https://cloud.langfuse.com/)，或使用你自托管的实例，然后按上面的步骤捕获你的第一个 Cursor 会话。检查一轮昂贵的对话，更新相关的指令，在推广之前先评估结果。

如果你的应用用到 ClickHouse，[ClickHouse 的 Cursor 插件](https://cursor.com/marketplace/clickhouse)会给 agent 提供关于 schema 设计、查询优化和数据写入的指导。让 Cursor 帮你审一张表的 schema，或者按 ClickHouse 最佳实践检查 SQL。

---

## 立即上手

想看 ClickHouse 在你的数据上跑得怎么样？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-2772-get-started-today-sign-up&utm_blogctaid=2772)

---

## 总结

- **可观测性的第一步是让 trace 可下钻，第二步才是聚合**。只看成本看板能发现「哪一轮贵」，但要解释为什么贵，必须能打开那一轮看 `LLM` 观测项和工具观测项的具体输入输出。
- **成本口径要对齐上报粒度**。Cursor 每轮报一次 token，插件记在该轮最后一条 `LLM` 观测上；如果按「每次模型调用」去累加，一轮里有多次调用时就会重复计数或漏计。
- **宽表 `observations` 是最关键的工程决策**。把 user/session/tags/environment 冗余进每一行，让看板和 Metrics API v2 的所有聚合都变成单表扫描，代价只是少量存储冗余。
- **优化必须有验证环节，否则等于赌博**。project rule 这类改动很容易「感觉变好了」，用真实 prompt 组 dataset、配 evaluator、看对比视图里的成本与完成率，才能判断它是否真的有效。
- **同一套闭环可复用**：离线 dataset 实验 → CI 阈值卡关 → 上线后 online evaluation → 差样本回流 dataset。这套循环对「调试 Cursor 本身」和「调试你用 Cursor 写的应用」是同一个东西。
- 容易踩的坑：没有价格定义的模型只显示 token 不显示成本；文件内容采集默认关闭，需要同时打开 `captureFileContent` 和 `captureToolOutput` 才有。
