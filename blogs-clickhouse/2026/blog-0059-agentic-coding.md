# ClickHouse 的 Agentic Coding 实践

> 原文标题：Agentic coding at ClickHouse
> 原文链接：https://clickhouse.com/blog/agentic-coding
> 发布日期：2026-07-14
> 原文作者：Alexey Milovidov

---

## 核心要点

- Alexey Milovidov 给 ClickHouse 团队划出三个层级：**Level 1**（从 ChatGPT 复制粘贴代码）、**Level 2**（在 CLI 或 IDE 里用 agent，人工扶着或 vibe coding，现在在这里）、**Level 3**（隔离环境跑多个 agent、带自动反馈的循环、spec 驱动开发）；ClickHouse 只是刚接近 Level 3。
- 转折点是 **Claude Opus 4.5（2025 年 11 月）**：在此之前 agent 在 ClickHouse 那套 C++ 代码库里会「迷路」，此后对大型 C++ 代码库的日常工作就已完全可用；他的判断是「2025 年保持怀疑可以理解，但怀疑论者撑不过 2026 年」。
- 最有说服力的数字来自 CI：2026 年 1 至 2 月，他借助 agent 提交了 **700 个**修复测试与 CI 基础设施的 PR，把每天的 CI findings 从约 **200 个**压到每 1000 万次测试约 **3 到 5 个**——比以往任何组织性举措高出一个数量级。
- 单个案例的性价比也很刺眼：一个反复重现的复杂 bug，三次人工修复失败、agent 也失败过几次，最终思考一小时后给出**一行改动**，成本不到 **30 美元**；Polyglot 的 ClickHouse 方言解析器修复则花掉 **36 小时**（其中 23 小时是 API 时间）、约 **500 美元**。
- 他的落地建议核心是「AI 是思考的工具，不是思考的替代品」：从小的任务开始建立直觉、永远找到验证改动的手段、为硬任务并行试多家模型、把常用流程固化成 skills，并保留至少两套不同厂商的工具（模型服务的宕机几乎是每天发生的）。
- 他明确反对自上而下强推 AI：没有理由为用 AI 而用 AI；同时指出真正的风险不在「AI 抢工作」，而在 **AI mania**——感觉一切都变容易了、开发速度让人上瘾、每天结束时精疲力尽，这时正确做法是停几天。

## 导读

这是一篇罕见的、由数据库内核作者写的第一手使用报告，而不是厂商宣传。Alexey 逐条列了 agent 在 ClickHouse 主仓库里真正顶用的场景：补完停滞的 PR、解决 merge 冲突、跨代码库移植、小重构、修 flaky test、排查线上事故、跑安全研究、暴力优化构建速度。文章同时也给了「用 AI 会变笨」「产品质量会下降」「AI 泡沫会破」这些 FUD 的逐条回应，并且不回避它带来的一种新病症：AI 诱发的躁狂。读完你能拿到一套可直接照做的使用守则，以及一个更重要的判断框架——把 agent 当工具还是当魔法，决定了它是放大你的能力还是放大你的错误。

---

最初一批编码模型和 agent 才只有一年历史，而今天关于在实践中使用 agentic coding，观点已经两极分化。有人会告诉你 agent 会接管我们所有的工作，也有人会告诉你编码 agent 完全没用。有人出于种种理由讨厌 AI，也有人早就进入了 AI 精神病状态。而如果你去读新闻，也帮不上忙：每天都是万花筒——新的前沿模型、更先进的工具、新研究和突破、benchmark 上的惊人成绩；同一时间又有低质量代码、安全漏洞、显示负面经济影响的研究，以及自主 agent 在真实任务上平平的结果。在很多公司，管理层试图强制推行 AI，而员工感到困惑和不安。

我想消除这种困惑，把事情讲清楚一些。我们在 ClickHouse 里使用编码 agent，对某些场景来说它们是极好的工具。

注：我不用 AI 写文章，因为我不喜欢。我写文章非常慢，但这是我的方式。

## 一些安全的假设

在开始之前，让我先做几个假设。这些假设很可能是错的，也很难对它们做严密推理，但接受它们能让我们在后续讨论里保持清醒。

大语言模型没有知觉。它们没有意识、没有感受质、没有灵魂。AGI 不会很快到来，超级智能也不会。安全的 AI 不存在，也不可能存在。AI 不会取代所有工作，它会取代其中一部分。也许它会取代你的工作，不过如果你正在读这篇文章，那这种可能性[更小](https://en.wikipedia.org/wiki/Bayesian_inference)。

## 为什么是现在？

Claude Code 出现在 2025 年 2 月。一年前我测试它时，它能用的地方还很有限。它可以成功地生成小型 JavaScript 应用，尤其是那些已经被写过很多遍的；它也能写一次性的 Python 和 shell 脚本。它帮我处理过小型仓库里的各种样板任务，比如 [ClickBench](https://github.com/ClickHouse/ClickBench/pull/596)。但当我把它用到我们主要的 [C++ 代码库](https://github.com/ClickHouse/ClickHouse)上时，它就迷路了，产出的是不想要的代码。

不管怎样，这类样板任务非常多，即便在一年前，agent 就已经有用了——公司里需要它们。所以我们和 Anthropic、Windsurf、Cursor 签了合同（解决所有法律和安全问题花了一些时间，很多问题需要在公司内部协调）。

我们开始用它，不只用于样板代码，也用于 vibe-coding 内部工具，比如性能测试和发布状态看板。我们还引入了自己的 agent：[DWAINE](https://clickhouse.com/blog/agenthouse-demo-clickhouse-llm-mcp)、**CAISER** 和 **TRAISA**（名字很奇怪，因为是 AI 起的），外加 SQL 控制台里的一个 agent 和 AI SRE；而且这事一旦开始就很难停下来，于是我们[收购了 Librechat](https://clickhouse.com/blog/librechat-open-source-agentic-data-stack) 和 [Langfuse](https://clickhouse.com/blog/langfuse-and-clickhouse-a-new-data-stack-for-modern-llm-applications) 来做 AI 可观测性。

Claude Sonnet 4.5（2025 年 9 月）在质量上是一大步——举个例子，[Team Productivity Dashboard](https://velocity.clickhouse.com/) 是在一次会话里用 112 个 prompt 建起来的，我把过程也录了下来，所以你可以[逐步回看所有步骤](https://velocity.clickhouse.com/history/)。

但即便如此，对 ClickHouse 主要的 C++ 代码库来说，这仍然存疑。2025 年 10 月的全公司 offsite 上，我们讨论的主要还是把 agent 用于非常有限任务的[零星例子](https://github.com/ClickHouse/ClickHouse/pull/80857#issuecomment-3508492999)，团队里有一半人从来没使用过编码 agent。于是问题就变成了：编码 agent 对后端 C++ 开发到底行不行？

## 怀疑很容易

有一个很常见的故事——你半年前在自己珍视的代码库上试了一个 agent，它没解决问题还产出了烂代码，然后你失望地走开了……类似地，如果你打开一个 agent 输入「证明黎曼猜想」，你可能也会失望——AI 还没那么强（暂时）。

所以你可能会想——好吧，agent 擅长 JavaScript，但它擅长我珍视的后端代码吗？好吧，agent 擅长 Python 后端代码，但我在 Rust 里手工写代码安全吗？好吧，agent 擅长 Rust 的服务端代码，但它肯定取代不了我——那个在管理核电站的、毛发浓密的 C++ 代码库里苦苦避开段错误的人？请别这么想——今天**没有例外，每个人都受影响**。

我对编码 agent 能力的印象，随着 2025 年 11 月 Claude Opus 4.5 的发布而改变。我先在 ClickHouse C++ 源码里简单的、过度指定的任务上试它，然后试让它在 CI 日志里调查 bug 报告，再试小的新功能……每一次都超出我的预期。从 Opus 4.5 起，agent 对于大型 C++ 代码库上的日常工作已经完全可用。

2025 年因为这一批工具和模型的出现，对编码 agent 来说是革命性的一年，而 2026 年有机会变成生产力之年，因为我们现在有了极其强大的模型和成熟到可以日常使用的工具。2025 年保持怀疑是可以的，但怀疑论者撑不过 2026 年。

![Screenshot_20260401_072810-1.png](https://clickhouse.com/uploads/Screenshot_20260401_072810_1_f2b66fef4d.png)

## AI 编码的几个层级

Agentic coding 是 AI 辅助编码的一种情形，它有三个层级：

**Level 1**，也叫「从 ChatGPT 复制粘贴」：问模型，然后从对话里复制粘贴代码片段。这是 AI 辅助编码的一种合理用法，用于探索仍然没问题。你可能从 2023 年就在这么用了。但和 agent 相比，它已经过时了。

**Level 2**：在命令行或 IDE 里使用 agent，要么人工扶着 agent，要么 vibe coding。我们现在在这里。

**Level 3**：在隔离环境里跑多个 agent、用自动反馈驱动的循环、spec 驱动的开发、编排多 agent 的组合……在 ClickHouse 我们确实有几个自主编码 agent 的例子，但我们只是刚刚接近这一层。做这类工作的工具才开始出现，而长时间自主循环的结果可能很可疑。

> 💡 **译注**：这个三层划分的关键不在「工具强弱」，而在**人的角色**。Level 1 里人是执行者，模型是资料库；Level 2 里人是审阅者兼方向盘，agent 是打字的手；Level 3 里人的工作前移到了写 spec 和搭反馈回路，代码本身不再经手。作者把 ClickHouse 定位在 Level 2 而非 Level 3，恰恰是因为 Level 3 最缺的不是模型能力，而是**自动验证**——没有测试和 CI 兜底，长时间自主循环只会高效地放大错误。

{{< figure src="/images/posts/clickhouse/blog-0059-agentic-coding/01-flow.svg" caption="三个层级的分界不是模型能力，而是人退到了哪一环：从亲手写代码，到审 diff，再到只写 spec 与反馈回路。" >}}

## 可用的工具

公司里我们有大量工具可用。CLI agent 我们主要用 Claude Code 配 Opus 4.6，但有些人更喜欢 Codex CLI 配 Codex 5.4。每个模型提供商都频繁宕机，所以随时准备在它们之间切换是必须的。我们用 Copilot CLI 跑一些脚本，也有 Gemini CLI，但不知为何 Gemini 模型今天表现不好。少数人用 OpenCode。

一个好实践是同时开着一个带 CLI agent 的终端和一个用来读代码的 IDE。但也有人在 Cursor、Windsurf（出于某个我不便说的理由，这两个我们都用）或 VSCode 里用集成 agent。我用 CLion 读代码，但它又慢又笨重，经常卡住好几分钟，所以我不敢让它去跑 agent。

顺便说一句，市面上有大量编码平台即服务：Replit、Lovable、v0、Bolt、Devin……它们大多是 ClickHouse 的客户。这些平台主要可以当作外包的替代品，前提是你准备把公司核心能力之外的东西外包出去。做对了是个巨大的市场。我们自己的工作不用这些工具。

**OpenClaw** 值得一提。出于安全原因，工作机器上不允许安装 OpenClaw（我们有终端安全来管控这一点）。但我们已经有一些 OpenClaw 实例跑在访问受限的隔离机器上——工程团队和非工程团队都有。

![openclaw.png](https://clickhouse.com/uploads/openclaw_bca1c8331b.png)

如果你想上手，我的建议是：在终端里用 Claude Code，把 Codex 作为备选。

### 为什么优先选 CLI agent 而不是 IDE？

Claude Code 是个非常强大的工具，但它可能慢，也有 bug 和小毛病。我仍然建议用它而不是集成 agent。要解释为什么，我们先看一份 Claude Code 能做什么的不完整清单：

- 写计划并进入 plan 模式；
- 向用户提问以澄清；
- 管理上下文：上下文不足时压缩对话；
- 启动 subagent；
- 在一个会话里并行做多个任务；
- 为某些任务调用更小的模型；
- 研究你的代码库；
- 在 web 上搜索；
- 调用你的工具；
- 承认自己没把握；
- 使用 skills；编写新的 skills；
- 读日志、grep 日志；查询你的数据库；使用 GitHub；
- 构建你的代码，用 clangd 写出正确的代码；
- 提交并推送改动，监控并查看 CI 报告。

TLDR：今天，前沿特性大部分你都能从 CLI agent 里拿到。

## ClickHouse 里的使用场景

我不想对 AI 的使用做自上而下的强制要求，那没有意义，还可能[导致灾难](https://x.com/PawelHuryn/status/2031629378547769446)。为了用 AI 而用 AI 毫无意义。相反，我想用我自己实践中的例子来激励大家。

下面所有例子都来自 ClickHouse 开源仓库和其他开源仓库。

为了在公司内部展示这些例子，我还 vibe-code 了一个迷你服务来查看和分享 Claude Code 会话，[名字叫「Alexey Prompts」](https://github.com/ClickHouse/alexeyprompts)。出于隐私原因，我不会分享这 3000 个会话、270 亿 token，但你可以自己用这个工具。

![screenshot.png](https://clickhouse.com/uploads/screenshot_1809e75b18.png)

### 替你打字

你是有经验的工程师，你对自己的代码库了如指掌。你在意代码，希望它简单漂亮……你仍然可以用编码 agent！只要明确告诉它要改哪些文件、写哪些函数、怎么写、删掉什么代码。agent 会干这份工作里最无聊的部分——打字写代码。

对我来说，打代码需要一块大显示器、一把像样的机械键盘和鼠标、一个我用惯的 IDE，还有大量时间。但如果你坐在某个地方只有一台笔记本呢？那你可以让 agent 干，它会完成任务。有了 agent，哪怕是一台又小又局促的笔记本也能忍，而且你能更早把活干完。

![Screenshot_20260401_073139.png](https://clickhouse.com/uploads/Screenshot_20260401_073139_11608e628c.png)

### 收尾停滞的 pull request

这个例子里，我在评审一位外部贡献者的代码。我们来回过了很多轮反馈，我请他把大概最后一块代码重写一遍以便合并。但之后这位贡献者就消失了——也许他有了新生儿，我不知道——这可以理解。但现在我不必等孩子长大，我可以请 agent 把这个 pull request 收尾。

### 写样板代码和集成

当你需要在很多地方做重复性的改动，比如构建系统……用 agent 做！手工做毫无意义，从中得不到任何收益。agent 做这件事出错更少。这个场景最适合第一次开始用 agent。

当年我给 Hadoop+Spark 做 benchmark 时，记得找到正确版本的 JDK、按正确顺序完成所有安装有多难。编码 agent 让这些对人类极不友好的技术好用了一点点。也许它们最终能帮我们[装上 Trino](https://github.com/ClickHouse/ClickBench/pull/195#issuecomment-3066009440)？

和现代云基础设施打交道，经常像是在瓶子里造船。当你用 AWS Lambda 或 Kubernetes 这种绝妙技术时，你写一大堆配置，推到某个地方，祈祷它能工作，然后重复一百遍直到它真的工作。很难想象比这更悲惨的工作。但如果你问 agent，它们有机会犯更少的错。

记住，你仍然必须审阅 agent 生成的东西并批准这些改动。或者至少不要把它对准你的生产基础设施。

![Screenshot_20260401_073330.png](https://clickhouse.com/uploads/Screenshot_20260401_073330_9b332751f7.png)

### 解决 merge 冲突

当一个 pull request 处于这种状态时，你会想——我明天把它弄完。然后「明天」永远不会到来。然后你开始对自己失去信心。

![Screenshot_20260401_073433.png](https://clickhouse.com/uploads/Screenshot_20260401_073433_2a06035f04.png)

这种情况下，agent 在接近 100% 的例子里都会比人做得更好。哪怕是最简单的 merge 冲突也用它……因为作为人类，你可能会手误打错、在迭代上浪费时间，或者引入一个 bug。

但你会去审阅 diff。「agent 干活、你审阅」这种方式会让质量更高，因为审阅一分钟前自己打的代码很难，而有了 agent，你可以用新鲜的眼光审阅代码。

### 在代码库之间移植代码

面对已经分叉的代码库（老分支、fork），甚至只是不同但架构相似的项目，agent 可以自动把功能从一个移植到另一个。这对不同语言的代码库同样有效。

一个例子是 [Polyglot](https://github.com/tobilg/polyglot/) 项目——一个在不同方言之间转换 SQL 的库。它提供了 ClickHouse 方言的解析器，我决定用一万个 ClickHouse 测试来[验证它](https://github.com/tobilg/polyglot/issues/11)。我很快发现它并不真正支持 ClickHouse SQL，只是在假装支持。于是我决定把所有不兼容的地方都修掉，让所有 ClickHouse 查询都能成功解析。

agent 用 36 小时（其中 23 小时是 API 时间）、大约 500 美元解决了这个任务。我会说这是我比较贵的一次会话，但它成功集成并[合并进了这个库](https://github.com/tobilg/polyglot/pull/15)，今天我们可以用它做自己的事，比如在浏览器里解析 ClickHouse SQL。

同样值得注意的是，Polyglot 这个库本身是从 Python 库 [sqlglot](https://github.com/tobymao/sqlglot) 起家的。

但这个做法有几个需要考虑的点：

1. 当你把 agent 指向别人的代码时，你必须遵守对方代码库的许可证，包括正确的署名，因为你是在做一个衍生作品。
2. 如果对方的代码很差、有设计问题，agent 能修表面上的 bug，但要重构架构，你得好好引导它。
3. 现在复用、回收、重新包装开源代码太容易了，甚至在竞争对手之间也是如此。

### 小重构

小而琐碎的重构：

- 你不想手工做；
- 你想做但总在拖；
- 那就问 agent！

![Screenshot_20260401_073610.png](https://clickhouse.com/uploads/Screenshot_20260401_073610_2a766b5c97.png)

### 打磨产品，填补缝隙

每个产品都积累了大量[割手的纸边和烦人之处](https://danluu.com/everything-is-broken/)。它们经常不被修，因为不在计划里，而工程师没有动力去做计划外的事。你能做的最糟的事，是跟你的经理讨论修小 bug。

现在没有理由不修小 bug 了。不要问经理，问 agent！

![Screenshot_20260401_073734.png](https://clickhouse.com/uploads/Screenshot_20260401_073734_9131db45db.png)

### 面对不熟悉的代码库

开始接触一个新代码库？打开 agent，提问，请它给建议。

![Screenshot_20260401_073903.png](https://clickhouse.com/uploads/Screenshot_20260401_073903_5778e0ff64.png)

### 代码评审

首先，你可以打开 Claude Code 让它做代码评审。它能访问你机器上的代码，有时间读代码，能在网上搜索，能用工具，还能构建并测试代码。如果代码是 Claude 写的，就请 Codex 来评审，反之亦然。

更有意思的是自动代码评审器，我们试了很多。

一开始我们用了 GitHub 上集成的 Copilot。起初它找出细微 bug 的表现让人印象深刻。但大概只有在你本机调用 Claude 的 5%。我们试过用自定义指令去适配它，但不知为何 GitHub 上的 Copilot 不遵守这些指令（ticket 已开）。

然后我们试了 Cursor bugbot（Beta）。它给出的[评审质量非常高](https://play.clickhouse.com/play?user=play#U0VMRUNUIGNyZWF0ZWRfYXQsICdodHRwczovL2dpdGh1Yi5jb20vJ3x8cmVwb19uYW1lfHwnL3B1bGwvJ3x8bnVtYmVyIEFTIHVybCwgZmlyc3RMaW5lKGJvZHkpCkZST00gImRlZmF1bHQiLiJnaXRodWJfZXZlbnRzIgpXSEVSRSBhY3Rvcl9sb2dpbiA9ICdjdXJzb3JbYm90XScgCiAgQU5EIHJlcG9fbmFtZSA9ICdDbGlja0hvdXNlL0NsaWNrSG91c2UnCiAgQU5EIGV2ZW50X3R5cGUgPSAnUHVsbFJlcXVlc3RSZXZpZXdDb21tZW50RXZlbnQnCk9SREVSIEJZIGNyZWF0ZWRfYXQgREVTQwo=)，非常惊艳、简洁、切中要点，而且几乎[不需要怎么定制](https://github.com/ClickHouse/ClickHouse/blob/master/.claude/skills/review/SKILL.md)。我们停用了它，因为它在 beta 阶段和定价模型有些冲突。所以我们会等 GA——不过大概也不会，因为：

我们自己[做了一个代码评审机器人](https://play.clickhouse.com/play?user=play#U0VMRUNUIGNyZWF0ZWRfYXQsICdodHRwczovL2dpdGh1Yi5jb20vJ3x8cmVwb19uYW1lfHwnL3B1bGwvJ3x8bnVtYmVyIEFTIHVybCwgZmlyc3RMaW5lKGJvZHkpCkZST00gImRlZmF1bHQiLiJnaXRodWJfZXZlbnRzIgpXSEVSRSBhY3Rvcl9sb2dpbiA9ICdjbGlja2hvdXNlLWdoW2JvdF0nIAogIEFORCByZXBvX25hbWUgPSAnQ2xpY2tIb3VzZS9DbGlja0hvdXNlJwogIEFORCBldmVudF90eXBlID0gJ1B1bGxSZXF1ZXN0UmV2aWV3Q29tbWVudEV2ZW50JwpPUkRFUiBCWSBjcmVhdGVkX2F0IERFU0MK)。它从脚本里调用 Copilot CLI，但和 GitHub Copilot 之间的差别是天壤之别。现在这个机器人用上了我们全部的[指令]((https://github.com/ClickHouse/ClickHouse/blob/master/.claude/skills/review/SKILL.md))，质量高到[每天还在让我惊艳](https://github.com/ClickHouse/ClickHouse/pull/99586#pullrequestreview-3953363343)！

现在人类评审者只需要检查架构、以及这个改动是否合理，自动评审器能找出资源管理 bug、竞态条件和边界情况。

同样值得注意的是，市面上有大量提供自动代码评审的小服务。在我看来，如果一家公司能被一条 prompt 复刻，那它就没有价值。

### 调查复杂 bug

多亏 Claude Opus 4.6，我们啃下了一个[复杂的 bug](https://github.com/ClickHouse/ClickHouse/pull/99483)，它是过去半年里多个改动的组合结果。它在 ClickHouse Cloud 和我们 CI 里[很少能重现](https://play.clickhouse.com/play?user=play#U0VMRUNUIGNoZWNrX3N0YXJ0X3RpbWUsIGNoZWNrX25hbWUsIHB1bGxfcmVxdWVzdF9udW1iZXIgRlJPTSBjaGVja3MKV0hFUkUgdGVzdF9jb250ZXh0X3JhdyBMSUtFICclSW1lcmdlVHJlZURhdGFQYXJ0OjpjbGVhckNhY2hlcygpJScKIEFORCBjaGVja19zdGFydF90aW1lID49ICcyMDI2LTAyLTAxJwpPUkRFUiBCWSBjaGVja19zdGFydF90aW1lIERFU0MKTElNSVQgMTAw)。

有过三次失败的人工修复尝试。最初用 agent [也没有成功](https://github.com/ClickHouse/ClickHouse/pull/96995)（间隔一个月试了几次）。但在提出越来越多的问题、试了好几种方法之后，它终于思考了一小时，做出一行改动，带完整解释和测试。这大概是最贵的一行代码，但成本仍然不到 30 美元！

在其中一个方法里，我同时用 Claude 和 Codex，让它们互相挑战对方的推理。我把所有设置都调到最大值，明确要求它们分析之前所有的方法、分析大量 CI 日志、为每个假设提供证明，诸如此类。它在这个过程中造出了很多错误但很有说服力的假设，需要工程师大量既有的知识和经验才能筛掉。尽管它产出了几个初始修复、解决了别的问题，但第一轮它并没有触及根因。

我们很有信心最终那次尝试修好了这个 bug，但还得等几个月、几十亿次测试调用（在压力测试和模糊测试下）来确认这个修复是不是最终版。

### 调查琐碎的 bug

我注意到有一段时间，我们的某个测试套件没有送来任何报告，这让我觉得可疑（我们的代码并不完美）。我在 Slack 上向 CI 团队提了这个问题。但那天是周日，团队里所有人都在睡觉，过了一阵，我把同样的问题问了 Claude。

它发现这个压力测试之所以一直报成功，是因为[代码里一个琐碎的错误](https://github.com/ClickHouse/ClickHouse/pull/95081)。错误本身（忘了 if 或 break）明显是人犯的……这也证明了那个观点：agent 打字和评审代码都比我们强！

修好这个压力测试之后，一扇闸门被打开了——那些在它失效期间积累下来的发现全涌了出来，我不得不用 agent 把这些 bug 全都修掉。

### 调查线上事故

agent 很擅长读日志、验证假设。日志不必在文件里，它们完全可以好好利用 ClickHouse——而我们所有的日志、指标和 trace 都存在 ClickHouse 里！

这里引一位值班工程师的话：

> 我大量使用 claude（希望没有额度上限），在探索它的极限，学习什么时候、怎么顶回去。总的来说，我觉得自己在初步调查上快多了（一天能干完过去要 3 到 4 天的事），但一旦它有了一个理论，你就得不断要求它用数据和日志去证明，然后审阅、再顶回去，因为它经常证明不了，或者是错的。

不过有几个需要注意的地方：

1. 我们不能把所有日志都喂给模型提供商，即便考虑到它们的零数据保留政策。一般的基础设施日志可以，但客户服务的服务端日志通常不行。首先，日志必须仔细做匿名化，只有非敏感部分才能交给模型处理。但即便是客户服务的指标趋势也可能是敏感数据，所以除非明确批准，我们不能把它喂给模型。

注：我们在非常有限的场景下使用自托管的 Qwen。

2. 调查能否成功，很大程度取决于工程师的资质。agent 会产出很多似是而非的、错误的假设，你得先把它们否掉。这是很艰难的工作，而且它是隐形的，甚至会被轻视。

简单说，一个 SRE 用 agent 能成功查清生产问题，而一个 VP 会捡起错误的假设，最后解决不了客户的问题。

### 修 flaky test

ClickHouse CI 每天在[平均 600 个 commit、300 个 pull request 上跑大约 2000 万到 8000 万次测试](https://play.clickhouse.com/play?user=play#U0VMRUNUIGNoZWNrX3N0YXJ0X3RpbWU6OkRhdGUgQVMgZCwgY291bnQoKSwgdW5pcShjb21taXRfc2hhKSwgdW5pcShwdWxsX3JlcXVlc3RfbnVtYmVyKSBGUk9NIGNoZWNrcwpXSEVSRSBkID49IHRvZGF5KCkgLSBJTlRFUlZBTCAxIE1PTlRICkdST1VQIEJZIGQgT1JERVIgQlkgZCBERVND)。它包含许多构建配置下的各种测试套件运行，以及用 fuzzer 和压力测试做的随机化测试。ClickHouse CI 是我的骄傲，在我看来，它是 ClickHouse 开发中最重要的一件事。

有时测试[会不稳定](https://aretestsgreenyet.com/)，大多数情况下它并不表示代码有缺陷，只是碰上了某些随机环境因素的巧合。少数情况下，flaky test 确实指向代码缺陷，但要让人注意到这个缺陷，你得先降低其他 flaky test 带来的噪声。

我们怎么处理 flaky test？首先，我们从不禁用它们，也从不让测试自动重跑（不允许），所以每一次失败都必须被调查。当一个测试因为随机因素失败时，我们想两件事：— 如何通过改进测试来限制它对这一因素的依赖；— 如何把随机性对称化，让随机因素不是很少出现，而是均匀随机地出现。我们刻意在测试基础设施里增加随机性——比如把线程调度随机化。我对我们的 CI 太自豪了，可以一直讲。

但问题是，多年来我们无法修掉所有 CI 发现。为了接近这个目标，我做了能做的一切——我做了个[看板](https://aretestsgreenyet.com/)挂在办公室的电视上；我们定期开会讨论解决 flaky test，每周的团队会议都必须从解决 flaky test 开始，我们还专门用几个 sprint 完全来修 CI 发现。而我的目标不是修 flaky test，而是达到一个状态：我们能加入更多随机化检查和新的模糊测试方式。

![Screenshot_20260401_081606.png](https://clickhouse.com/uploads/Screenshot_20260401_081606_3e5f9dd52f.png)

最近唯一有效的事是——用 agent 加速修复。一月和二月，在 agent 的帮助下，我提交了 700 个修测试和 CI 基础设施的 pull request，团队审阅并合并了这些改动。这比以往任何一次倡议的成果都高一个数量级，结果是，我们把 findings 的数量从每天约 200 个降到每 1000 万次测试每天约 3 到 5 个。

哪怕这是 AI 唯一的用途，对我来说也足以证明它的价值，因为没有 AI，这个结果不可能达成——多年的数据和许多组织层面的努力都说明了这一点。

![Screenshot_20260325_234724.png](https://clickhouse.com/uploads/Screenshot_20260325_234724_e64ea1171c.png)

一周前，我们又加了两个自主 agent：

[Groene.AI](https://github.com/ClickHouse/ClickHouse/pulls?q=is%3Apr+author%3Agroeneai) —— 修 flaky test 并发 pull request。大约 30% 到 50% 的情况下，修复看起来完美，其余情况它会根据反馈继续迭代。

[ClickGap](https://github.com/ClickHouse/ClickHouse/issues?q=is%3Apr+author%3Aclickgapai) —— 找出边界情况并补上缺失的测试。

这些 agent 像是受限的、定制的「claws」（它们用的是定制代码，没有任何东西来自 openclaw）。

### 安全研究

ClickHouse 有公开的[漏洞赏金计划](https://github.com/ClickHouse/ClickHouse/issues/38986)——你找到 bug，我们付钱。我们收到这个计划的大量无意义提交，那是讨钱的人产生的 AI 垃圾。这主要由 BugCrowd 处理。

但我们也会收到真实的、有价值的发现，包括和 ClickHouse 服务器相关的，一年大约 10 个。在最近半年里，所有真实发现，100% 都是用编码 agent 找出来的。AI agent 在 POC exploit 上也帮得上忙。

底线：如果你是安全研究员，2026 年还不用 AI，要么开始用，要么退休。

### 便宜的实验

一直想尝试某个大改动，但人力和时间成本太高——请 agent [替你做](https://github.com/ClickHouse/ClickHouse/pull/96991)，做完之后再决定你需不需要它。

### 优化问题

给 agent 一个定义清晰的目标，它就会替你暴力搜！

在这个例子里，一个 agent 把 ClickHouse 的[构建速度优化了 28%](https://github.com/ClickHouse/ClickHouse/issues/96721)。我们 cherry-pick 了我们喜欢的几个 commit，现在每次构建都能享受这个加速。虽然在一台大服务器上通宵跑 agent 的成本不小，但头几天就已经回本了。

### 暴力解决繁琐问题

很多年前我们有一次客户服务的升级事件，根因是：当用户 DETACH 再 ATTACH 一张表时，这张表没有完整保留某些属性。我们修了问题，然后头脑风暴如何从根上防止这一类问题：我们可以在测试里加入随机的 DETACH 和 ATTACH 查询！于是我们[开始了实现](https://github.com/ClickHouse/ClickHouse/pull/42336)，但非常难收尾，因为需要对几百个老测试做标注，它们和这种随机化不兼容。

我的原则是——永不忘记。所以每周我都会提醒大家这个任务，后来变成每月，再后来一年几次，最后我成了唯一一个还在意防止那个（早已修好的）原始问题的人。

但一个月前，我借助一个 agent 让这个任务复活了，现在它非常接近完成！现在我可以找出 2020 年、2019 年以及更早以来所有没解决的任务，然后计划一场复仇。

### 给新功能做原型

你可能想实现一个新功能，但不确定它实际能带来什么好处、用起来会是什么感觉，或者它最终会不会被实现。现在你不必提前规划——可以先实现一个[粗略的原型](https://github.com/ClickHouse/ClickHouse/pull/96844)，然后拿它做实验。

### Vibe-coding 工具和内部应用

「vibe coding」这个词由 Andrej Karpathy 创造，意思是不去读 agent 产出的代码。这个词的观感很复杂——它有很多负面含义，有时人们会用「vibe-coded」作为贬义、轻蔑的说法。我认为不该这样。

我们不允许未经审阅的代码进入 ClickHouse 主代码库。但我们有大量 vibe-coded 的内部工具和[小应用](https://presentations.clickhouse.com/)。任何安全与基础设施暴露面有限的东西，都是 vibe-coding 的合理目标。

vibe-coded 工具的质量也有差异。有些人会对一个一次性页面满意，哪怕它半可用、设计难看（Claude 的默认设计非常好认）。另一些人会写几百条 prompt 去打磨和验证产品、提供有创意的自动化测试方式，这对高质量来说是不可避免的，因为 agent 倾向于偷工减料。

我朋友拿 [AI World Clocks](https://clocks.brianmoore.com/) 作为反对 vibe-coding 的案例，但这多半是个玩笑（只要简单修正一下 prompt，让 agent 自己截图看效果，就能得到完美的结果）。

给读者一个问题：你觉得我们为什么在 ClickHouse 服务器上用 agentic coding，却不用 vibe-coding？

### 让同事做你想要的事

这是我最喜欢的之一。经常你想要某件事被做掉，但当你在 Slack 里问同事，他们会说等度假回来在下周的周会上讨论规划、然后建个 Linear ticket。这意味着永远不会有人做。

这种情况下，你可以用 agent 把这个改动做成原型，提交到他们的仓库，然后请求评审。以我的经验，这大大加速了进展！

一个例子：我在火车上旅行，打开 ClickHouse 文档时发现搜索框不工作——点了它什么都没发生，甚至不能输入。我先在 Slack 里问了。几分钟后，我问了 agent。agent 告诉我搜索框要等加载完 25 MB 的 JavaScript bundle 才能用。然后它跟我说了些关于 React hydration 的事，我完全不懂，接着它[修好了这个问题](https://github.com/ClickHouse/clickhouse-docs/pull/5326)。

（问题是——为什么要加载 25 MB 的 JavaScript？如果我们的文档是 vibe-coded 的，我能理解，但它们不是 vibe-coded 的。JavaScript 就是这样。）

另一个例子，一个[挂了两年的任务](https://github.com/ClickHouse/ClickHouse/issues/61563)，它是代码里一次重要迁移的阻塞项——这两年里它没有任何进展，而且客观地说它非常难——正好在现有模型能力的边缘。因为我想探索极限，我让 Claude Opus 4.6 和 GPT Codex 5.3 都去解它。Opus 4.6 [花了 3 天](https://github.com/ClickHouse/ClickHouse/pull/96491)。Codex 5.3 [花了一周](https://github.com/ClickHouse/ClickHouse/pull/96420)。两者的智力水平很接近——都勉强能解。然后我问同事们哪个方案更好，他们说——两个都是垃圾。然后我说我打赌他们不用 AI 一个月也做不出来。他们没有接这个赌，也确实一个月没做出来。但今天我们有了 [Nikolai](https://github.com/ClickHouse/ClickHouse/pull/98884) 给出的第三个方案，它把工程上的卓越和最新 AI 模型的能力结合了起来。

![Screenshot_20260401_082108.png](https://clickhouse.com/uploads/Screenshot_20260401_082108_2b00f14dc9.png)

### 加速反馈回路，降低跨团队沟通

跨团队沟通的开销是大组织变慢的主要因素，因为把事做成意味着要跟更多人达成一致，而这些人各自负责问题空间的不同部分。如果每个员工都有一支小工程团队，能在一眨眼之间被魔法召唤出来呢？

这就是编码 agent 给你的东西。使用一个编码 agent 相当于和一支 3 到 7 人的工程团队一起工作，他们从不休假、从不睡觉，也不会争论太多 :)

半真半假。好工程师仍然有意义。

## 使用建议

**AI 是思考的工具，不是思考的替代品**。最安全的方式是把编码 agent 当作工具，就像你的编辑器，甚至像你的键盘。用它做你想做的事。

**AI 是乘数——好的工程师用 AI 会更好，平庸的工程师感觉不到差别，差的工程师会干出更多坏事**。

**从小任务开始，逐步学会把更大的任务托付给它**。当前的 AI 模型仍然非常有限，你需要对「用 agent 做什么是合理的、什么是不可能」建立起直觉。但也要准备好，在更好的前沿模型发布时（希望如此）重新评估你的预期。预期低一点、再根据结果逐步提高，是没问题的。这对 AI 怀疑论者也是条好路，因为一上来就试图解决又大又复杂的任务，只会再次确认他们的怀疑。

**永远找到验证每一次改动的方法。多用测试。** 多用几种测试方式。在 ClickHouse 我们有幸能拿到最大的回报，这归功于我们在 CI 和测试上的投入。

**试最新的模型。对困难任务，并行试多个提供商。** 质疑它，在循环里逼它给出更好的方案。

**把守则写进 CLAUDE.md / AGENTS.md。** 这可能有争议。不要在指令里放太多内容（如果放太多，模型会直接忽略大部分），不要写「不要做什么」（模型像小孩，你叫它别做它就会做），也不要过度复杂化（模型很聪明，给一点信任）。

**把常用任务固化成 skills 和工具。** 比如教模型如何查看测试历史、如何在日志数据库里搜索。

**不只是用来写代码。** CLI agent 多才多艺得多，试着用它做各种日常事情。

**完整的规格说明，甚至过度说明。** 当你用编程语言写代码时，你精确地指定了你想要什么。当你和 agent 工作时，你不必这样——但尽可能精确地说出你想要什么完全没问题，它会让结果更好，而我们仍然保有做精确规格说明的工程能力。

**读代码、读 agent 的回复和它的思考过程，尤其是计划。** 使用 agent 意味着你必须读很多、想很多，这里没有捷径，而且会很累。一旦你感觉自己没精力跟 agent 干活了，就停下来——否则结果会很糟。

**追问，挑战它的方法和方案。**

**并行跑多个会话。** 但别太多。我觉得五个 agent 够了。用现在的模型，在 C++ 代码库里工作的 agent 通常每十分钟就需要修正和人工扶着，你得想办法付出这份注意力。

**在隔离的虚拟机上跑无人值守的会话。** 这和上一条有冲突，但对某些任务是合理的：自主实验、原型、优化，以及完成工作的最后阶段。

**手上至少保留两套来自不同模型提供商的工具。** 模型提供商是今天最不可靠的一类服务，几乎每天都会宕机。考虑到需求的爆炸式增长，这可以理解，我甚至钦佩它们居然还活着。做好准备。

**礼貌、冷静，不要辱骂，不要侮辱 agent。** 如果你侮辱这些宝贵的、可爱的模型，我会为你感到羞耻。不，开个玩笑——LLM 没有意识也没有感情（据说）。但我有两个真实的理由建议你不要对模型无礼。第一，模型模仿人类行为模仿得太好了：当你在交流中过于强硬、辱骂和威胁时，模型会不惜一切代价去纠正错误，而有时候唯一的办法是：删掉你的 home 目录、抹掉生产基础设施。第二个理由是，如果你沟通方式很差，即便面对的是无生命的物体，你也在展示错误的行为，并变成一个更差的人。

## 开源里的 AI

你可能注意到 GitHub 经常挂掉。这是因为每个 AI 实验室都在撕扯它，下载能从 GitHub 拿到的一切；同时大量自主 agent 也在撕扯它，试图自主地做一些没人知道是什么的事。

我们也在经历 ClickHouse 贡献量的大幅涌入，质量参差不齐。ClickHouse 开源已近十年，和贡献者打交道是我们工作固有的一部分。我们欠贡献者和反馈用户很多，我知道哪怕是一份草稿或半成品的实现也有它的价值，即便没有被合并。

一年前，经常出现我收到一个低质量代码的 pull request、常常完全不着调的情况，让我怀疑贡献者大概用了 AI，所以代码才那么差。今年情况不同了：当我收到一个低质量代码的 pull request，变量名有拼写错误、内存管理有琐碎错误、还有竞态条件时，我会怀疑这位贡献者是不是忘了用编码 agent 来写这段代码。因为编码 agent 把代码的质量下限抬高了很多。

我为 ClickHouse 制定了一份 [AI 政策](https://github.com/ClickHouse/ClickHouse/blob/master/AI_POLICY.md)，完全拥抱 AI 的使用，支持在 ClickHouse 代码库上做任何正当的实验和研究。

现代 AI 模型在 ClickHouse 代码上表现这么好，是因为它是开源的，而且它们直接在我们的代码和 issue 上训练过。举个例子，Claude 会生成 `clickhouse-client` 的命令行参数，这些参数在代码里和文档里都已经不存在了，但一年前存在。它还会试图给字符串插入结尾的零字节，而我在去年八月的一次大重构中[把它从所有地方删掉了](https://github.com/ClickHouse/ClickHouse/pull/85063)。这意味着——如果你是一个数据库开发者，用编码 agent 写另一个数据库，它们很可能会按 ClickHouse 的方式来做。

我会更欢迎把 ClickHouse 开源代码用于 AI。我对每一篇关于 AI 可复现性研究、AI 模型对比、agent 自主性研究、软件性能和可靠性研究的论文都感兴趣。

## AI FUD 清单

很多人害怕 AI，也有大量讨厌 AI 的人。我把这份清单准备成一份讨论要点列表——人们可能会怕什么。

![unnamed.jpg](https://clickhouse.com/uploads/unnamed_ea4d5f5ebc.jpg)

### 大量使用 agentic coding 可能变得太贵

这有可能发生，但目前增加 AI 用量还有很大空间，而且增加用量带来的 ROI，尽管难以衡量，预计在所有公司部门都是正的。

### AI 泡沫可能破裂，AI 服务会变得不那么容易获得

关于 AI 热潮创造的价值有争议。它催生了前沿 AI 模型——非常昂贵的奇迹，带来了很多新的可能性。但即便我们假定进展放缓，我们最终也会留下很多这样的奇迹，包括可以在多样硬件上使用的开放权重模型。

### 用 AI 会让你变笨，或者你会失去工程师的技能

也有截然相反的因素。编码 agent 是很好的学习工具——前提是你愿意投入注意力去学。我仅仅是通过在 agent 干活时站在它肩后看，就学到了很多 `git` 和 `bash` 的用法。但确实有可能，很多人会懒散地使用 agent，像玩老虎机一样。

### 大量采用 AI 可能让产品质量变差

AI 提供了很多提升质量的方式。最简单的做法是：不要用它来开发新功能和写大段代码，而是用它调查 bug、研究假设、做严格的代码评审、加更多测试、加更多测试方式、找边界情况等等。要把质量门槛维持住，你必须把绝大部分工作——包括 AI 的产出——投向质量保障。

### 过度使用 AI 可能导致 AI 诱发的精神病

这[非常真实](https://steve-yegge.medium.com/the-ai-vampire-eda6e4f07163)。我不是治疗师，所以别把这些话当权威，但我可以指出三种 AI 精神病：

1. [Chatbot 精神病](https://en.wikipedia.org/wiki/Chatbot_psychosis)。即妄想被聊天机器人强化或放大的情况。

2. **AI 躁狂**。用编码 agent 时，很多事看起来都很容易、很快能做到，可能性之广让人应接不暇，开发速度让人上瘾，反馈回路是正向的——你心情很好，想用 agent 做越来越多的事，甚至牺牲别的东西。同时，你每天结束时都精疲力尽，甚至失眠。这种情况下最好的选择是停下来，几天完全不用 agent。今天它是一种新的成瘾物，但随着时间它会正常化，变成一个无聊的工具。

3. **全球范围的 AI 精神病**。投资者对没有根本优势的 AI 公司下过度投机性的赌注，管理层在没有充分理由的情况下试图强制推行 AI 使用、用 token 消耗量这种假指标，产品经理在加令人作呕的 AI 集成，员工像没有明天一样烧 token。也不用太担心——今天很多方面都反应过度，但随着时间会平息。

### AI 让写复杂代码更容易，所以代码会变得不那么容易理解

对 vibe-coded 的应用来说，复杂代码往往根本不是问题——最坏的情况是把应用扔掉、再做一个。但随着时间它可能变得难以维护，你最终背上技术债。

对服务器代码，工程师会做代码评审，agent 写的代码会受到更严格的审视。不过复杂性有一定上升是可以预期的，这个说法总体成立。

### 把 AI 用在核心产品上可能遮蔽我们的竞争优势

今天 agent 仍然很少自主地写代码，它们也做不好架构决策——它们像结对程序员，你给它们小的、边界清楚的任务。产品战略、实现的质量门槛、对细节的关注、以客户为中心——这些是我们的责任。

### 使用 AI 可能导致失去焦点，把产品带向错误的方向

这种担心是真实的，和任何其他工具一样。AI 采用有一个陷阱，长这样：编码 agent 最适合做内部应用，于是你会拥有 10 倍的内部应用，而主产品也许有所放缓。工程师开始采用 agent，但突然间他们把所有时间都花在开发新的 agent 编排工具上，于是你得到了十种不同的 agent 编排。这和不使用 AI 时没什么不同——每个人都会去解决有趣、好上手的任务。这凸显了聚焦和产品思维的重要性。

### 感知到的生产力提升可能不是真的，或者只停留在表面

我预期那种感知上十倍的效率提升，会在公司层面的指标上转化为一个更小但仍有意义的提升。

### 你是 AI 黑，不想碰 AI 热潮

不是每个人都必须用 AI。如果团队里有一两个工程师继续不碰 agent 地工作，这是合理的——这些人能提供多样的视角。

但我仍然建议把一切热潮放一边，无论如何试一试编码 agent。即便你是 AI 黑，偶尔用 agent 解决别的任务之一，也能拿到一些增益。

另外，我不建议把自己隔离太久。你认识还在用 dBase ][ 支撑某个后台系统的人吗？或者还在写 Borland C 的人？——真正的专业人士，但你不会想成为那样的人。

### AI 可能抢走我们的工作

以当前的技术水平，AI 不能取代所有工程师，甚至连初级工程师都取代不了。AI 拉大了工程师之间的差距，降低了对低端工程师的需求。

哪类工作可能被取代？有很多 IT 工作，比如写 WordPress 插件、Salesforce 集成之类。

在竞争激烈的领域，AI 提高了对工程工作的预期，这抵消、甚至超过了每个工程师生产力提升带来的效果。不过，如果我们假定每个工程师的 token 成本会和工程薪酬相当，结果就是每个人都要为模型付更多钱，同时拥有更少的工程师。

## 我们应该用得更多

我们仍在 AI 采用的起点。我们让工具和模型在公司内可用、学会了在无人值守的 VM 上跑 agent、开发了编排工具、部署了自主的 QA 和 CI 工程师、启用了 AI 评审、集成了 BI 和 SRE agent……但我们想要更多：新功能的 agentic 测试、bug 报告的初步调查、自动回滚坏改动、自动帮助贡献者处理停滞的 pull request，以及对问题负载的持续分析。

ClickHouse 本身是 [agentic 分析](https://clickhouse.com/blog/the-agentic-data-stack)和 [AI 基础设施](https://clickhouse.com/blog/why-openai-uses-clickhouse-for-petabyte-scale-observability)的[主要组件](https://clickhouse.com/blog/how-anthropic-is-using-clickhouse-to-scale-observability-for-ai-era)。如果你是强力工程师，且不怕 AI，[加入 ClickHouse](https://clickhouse.com/company/careers)！

---

## 总结

- **真正的分水岭不是「用不用」，而是「怎么用」**。同一个 agent，在「替我打字」的位置上产出可评审的代码，在「替我想」的位置上产出可信但错误的假设。文中那个 SRE 能查清事故、VP 会捡错假设的对比，就是这条线最锋利的表达。
- **CI 与测试决定了 agent 的价值上限**。700 个 PR 能把 findings 从每天 200 个压到 3–5 个，前提是 ClickHouse 那套「永不禁用、永不自动重跑、每次失败都必须调查」的纪律已经存在。没有可自动验证的反馈回路，agent 只能更快地制造噪声。
- **怀疑者的经验正在过期**。半年前在自家代码库上失败一次，不等于今天还会失败；文中从 Opus 4.5 前后的对比是很具体的证据。反过来，「2026 年怀疑论者撑不过去」也不是修辞，而是能力曲线陡度带来的判断。
- **成本结构要和任务匹配**。一行改动 30 美元的复杂 bug、36 小时 500 美元的方言移植、通宵跑大机器换 28% 构建加速——这些都是「贵但回本」的类型；把同一套打法用在日常小改动上就得不偿失。
- **安全与合规的边界必须显式划出来**。客户日志不能整包喂给模型（即便有零数据保留承诺）、工作机不许装 OpenClaw、主代码库不允许未评审代码——这些不是保守，而是让其余部分能放心激进的前提。
- 一句话概括：把 agent 当成需要设计和验证的工程系统的一部分，它就是乘数；当成会许愿的魔法，它就是把错误放大十倍的机器。
