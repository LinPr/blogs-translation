# 运行低成本、常驻的 agent 来监控你的环境：Watchers 背后的工程实现

> 原文标题：Run cost-effective, always-on agents to monitor your environment: the engineering behind Watchers
> 原文链接：https://grafana.com/blog/run-cost-effective-always-on-agents-to-monitor-your-environment-the-engineering-behind-watchers/
> 发布日期：2026-11-09

---

## 核心要点

- 告警规则只能覆盖你能预先写出的故障模式，Watchers 是 Grafana Assistant 里的常驻 agent，覆盖写不出来的那部分
- 核心设计是把智能只放在两头：校准阶段用能力强的模型 + 工具跑一次，之后每轮是纯代码 + 一次小模型调用（无工具）
- 成本差距很大：自建一个每 10 分钟跑一次的 agent，按单轮 agentic 调查 $0.56–1.26 计算，一个月要数千美元；内部 43 个 watcher 的中位数是每月不到 $5
- 43 个内部 watcher 里有 41 个每月不到 $10；最贵的一个（43 项检查、每 15 分钟一次）也就略高于 $20，单轮不到一美分
- Watchers 在 2026-12-01 之前免费，之后按 Assistant 的 token 用量计费，消耗计划中每月 system-initiated 的额度
- 团队自己跑在 Grafana Assistant 上的 watcher 在几个月内发现了 10 个以上影响客户的生产 bug，包括 Teams 集成崩溃循环、webhook 凭据缺失、Slack OAuth 失败

## 导读

告警规则对「可预测的故障」很有效，但对「你没想到要监控的东西」无能为力——这正是 Watchers 想补的缺口。它把「人工每天点一遍 dashboard」这件事变成常驻任务：你用自然语言描述要盯什么、选好数据源，它先学习「正常」是什么样，然后在偏离时告诉你。这篇文章的重点不是功能清单，而是**成本是怎么压下来的**：作者把「盯一个服务」拆成三件事，只在两头使用 LLM，中间那段交给代码。读完你会明白为什么同样是每 10 分钟跑一次，自建方案要花数千美元而 Watchers 只要几美元，以及哪一部分开销是你可以自己控制的。

---

告警规则很适合处理你能预判的故障，但对你预判不到的故障就力有未逮。随着现代 AI 的出现，你可能会以为解法是往技术栈里塞满 agent、让它们监控每一个细节，但那很快就会带来天文数字的账单。

而这正是 [Watchers](https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/platform/watchers/?pg=run-cost-effective-always-on-agents-to-monitor-your-environment-the-engineering-behind-watchers&plcmt=in-text) 填补的空白：抓住告警漏掉的东西，同时把成本控制住。Watchers 自 [ObservabilityCON 2026](https://grafana.com/blog/observabilitycon-2026-announcements?pg=run-cost-effective-always-on-agents-to-monitor-your-environment-the-engineering-behind-watchers&plcmt=in-text) 起正式可用（Generally Available），是 [Grafana Assistant](https://grafana.com/products/cloud/ai-assistant?pg=run-cost-effective-always-on-agents-to-monitor-your-environment-the-engineering-behind-watchers&plcmt=in-text) 里的常驻 agent。你用自然语言描述要监控什么、选好数据源，watcher 会学习「正常」长什么样，并在你偏离那个状态时告诉你。

最终，这让你不必依赖告警也能把问题暴露出来，获得更广的覆盖面和对自己系统的更多信心。但我们要如何让 Watchers 对客户保持低成本——尤其是和自建一个 24 小时不停运行的 agent 相比？

举个例子：假设你自己部署了一个每 10 分钟检查一次的 watcher，意味着它一个月要跑 4,320 次。如果每一轮都是一次 agentic 调查，而在[最近的一次实验](https://grafana.com/blog/knowledge-graph-as-context-for-llms-demonstrating-decisive-rca-and-faster-production-performance/?pg=always-on-agents-for-less-than-10-a-month&plcmt=in-text)里这种调查的单轮成本在 $0.56 到 $1.26 之间，那你自建的那一个 watcher 一个月就要花掉数千美元。

然而**运行在我们自己 Grafana Cloud 技术栈上的 Watchers，成本中位数不到每月 $5**。这篇文章会讲清这个数字背后的工程实现，而它基本上归结为一个问题：你到底哪里需要 LLM 的智能，又需要多少？

## Watchers 速览

Watchers 盯住你关心的某一个东西，比如一个服务、一个依赖，或者你在某次故障之后上线的修复。你可以把它理解成「本来要人工做的 dashboard 巡检」变成了 24 小时不停。它平时保持安静，直到有事情需要关注，然后把它自己的评估以及评估所依据的证据发给你。对于严重发现，它还能在 Assistant 里发起一次 [Investigation](https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/platform/investigation/?pg=always-on-agents-for-less-than-10-a-month&plcmt=in-text) 去查原因。

下面简述它是如何以低成本的方式帮你发现潜在问题的，本文后续小节会展开细节：

- **设计：** 一个能力强的 agent 为每个 watcher 做一次校准，此后每一轮都只是纯代码加上一次对小型快速模型的调用。
- **成本：** 我们内部的 43 个 Watchers 里，有 41 个每月每个不到 $10。Watchers 在 2026-12-01 之前免费，之后按 Assistant 的 token 用量计费。
- **结果：** 覆盖范围超出你的告警，于是你能抓到那些你原本不知道要盯的东西，也更信任自己的系统。我们自己的 watcher 在过去几个月里发现了 10 个以上影响客户的生产 bug。
- **集成：** Watchers 能读你的大部分遥测，外加任何 HTTP API，并把发现发送到 Slack、Microsoft Teams、webhook 或 Grafana Alerting。

## 只在需要的地方放智能

盯住一个服务可以拆成三件事：

1. 弄清要盯什么，以及「正常」长什么样
2. 一遍又一遍地把同样的信号与正常状态做比较
3. 判断有没有什么事情值得去打扰某个人

只有第一件和第三件需要智能，而且它们需要的量差别极大。

回到开头那个每 10 分钟检查一次的 watcher 的例子。「决定盯什么」需要探索和判断，但一旦做出了决定，你并不需要不断重新审视它——毕竟，9 点和 9:10 的答案几乎不会变。而「判断某件事是否重要到值得打扰人」每一轮都需要判断，不过在基础工作已经做完之后，这是一个很窄的问题。中间那件事是取数据、做算术，这是代码擅长、LLM 不擅长的事。

所以一个 watcher 把工作拆成三份：

| 任务 | 谁来做 | 什么时候做 |
| --- | --- | --- |
| 决定盯什么，以及「正常」长什么样 | 校准 agent，配能力强的模型与工具 | 一次，以及你重新校准时 |
| 取数据并与基线比较 | 纯代码：查询、统计、日志模式跟踪 | 每一轮 |
| 判断是否重要，并解释原因 | 小型快速模型，单次调用、无工具 | 每一轮 |

这个工作流大致如下：

{{< figure src="/images/posts/grafana/2051-run-cost-effective-always-on-agents-to-monitor-your-environment-the-engineering-behind-watchers/01-run-loop.svg"
    caption="一个 watcher 的一轮：校准 agent 只跑一次并写下检查与基线，之后每轮由纯代码执行检查、把结果压成摘要，再交给一次无工具的小模型调用做判断。" >}}

> 💡 **译注**：这个拆分的洞察力在于它识别出「**LLM 的成本主要来自探索，而不是判断**」。一次 agentic 调查之所以贵，是因为模型要反复调用工具、读结果、再决定下一步——每一轮工具调用都会把上下文重新送进模型，token 消耗是平方级增长的。而「判断这个指标偏高是否值得告警」是一个封闭问题：输入已经被压缩成几十行摘要，模型只需要输出一个结构化判定。作者的做法本质上是**把「探索」这个昂贵的阶段从热路径上挪走**，让它只发生一次（校准时），并且把人（用户）的判断也吸收进校准过程。这也解释了为什么校准可以「最多几分钟」却不心疼——它对应的是一天 144 次运行里的 1 次。另一个值得注意的细节是「日志模式跟踪」：Loki 的 patterns API 在写入时就已经把日志行聚成模式，watcher 只需要跨轮维护一份模式清单，就能发现「新出现的模式」和「已知模式频率翻倍」。这是把**存储层的既有能力**复用成低成本的异常检测，而不是让模型去读原始日志——后者在成本上完全不可行。

## 校准：把困难的思考只做一次

校准是这里的秘诀。可以把它理解成预处理：当你创建一个 watcher 时，一个后台 agent 会完成一位有经验的工程师通常会做的准备工作，并把它学到的东西写下来。昂贵的推理只发生一次，此后每一轮继承的都是一个范围窄、准备充分、恰好是 LLM 擅长的任务。

校准 agent 会：

- **确定范围。** 它梳理你的遥测存放在哪里，并在遇到只有你能回答的问题时主动来问你。例如：「这个服务跑在 32 个生产集群和一个运维集群上。每个集群要单独判定吗？」
- **从你团队已知的东西出发。** 它先去挖掘你的告警规则和 dashboard，因为那里面已经编码了你们团队达成一致的故障模式、阈值与严重级别。
- **随时间测量「正常」。** 它在过去一周的多个时间点上检查每个信号，并读取日周期与周周期的流量规律，这样安静的周日夜里就不会被误判成故障。
- **验证并全部写下来。** 每一项检查在保存之前都会用实时数据验证，同时写下一份校准上下文：一份紧凑的决策指南，覆盖该服务、你的决策、部署行为、正常区间与已知噪声。

一次校准最多几分钟。按单次调用算，它是一个 watcher 所做的最贵的事情，但它只发生一次，而不是每 10 分钟一次。

## 跑纯代码，然后只调一次模型

校准过的 watcher 在运行时不做任何探索。它执行保存好的检查，并把结果变成一份紧凑的摘要——全程不涉及模型：

- **指标：** 代码把每个值与昨天同一时刻、以及一个统计基线做比较，再套用校准得到的阈值，于是模型拿到的是它无法算错的判定结论。
- **日志：** Loki 的 patterns API 在写入时就已经把日志行聚成模式。watcher 跨轮维护这些模式的清单，因此它能发现新模式、注意到某个已知模式的频率翻倍，并且只为新东西抓取样例。
- **部署：** 一个上报 rollout 的检查，让模型能把「这件事紧接着一次部署发生」与纯粹巧合区分开。

预处理在实际中的效果：查询返回的内容与模型实际读到的内容对比。健康的检查每项收缩成一行，摘要只送给一次模型调用，且不带工具。模型返回一个结构化决策：一个评估（OK、warning 或 critical）、一份简短报告、它正在跟踪的问题及其证据，以及是否要通知某人或发起调查。

举个例子：假设你上线了一次部署，五分钟后看到错误率略微上升，同时出现了一个没人见过的日志模式。这是噪声，还是值得把人叫起来？这正是 LLM 真正擅长的事。权衡这样的证据并解释自己的判断，是 LLM 的长处；而处理成千上万个数据点不是。因为这个问句足够窄，一个小型快速模型就够了。

我们也没有凭信念接受这一点。我们的 evals 会用真实生产决策去回放候选模型，而今天大多数 watcher 使用的模型没有漏掉任何一个 critical 案例，单次决策成本大约是它所替代的那个模型的一半。

## 成本是多少

按我们每百万 token $2 的目录价计算，运行在我们内部技术栈上的 43 个 Watchers 合计如下：

| Watchers 类型 | 每月运行成本 |
| --- | --- |
| 中位数 Watcher | 不到 $5 |
| 43 个中的 41 个 | 不到 $10 |
| 最贵的 Watcher（43 项检查，每 15 分钟一次） | 略高于 $20 |

即便是最贵的那一个，单轮花费也不到一美分。成本取决于你能控制的两件事：watcher 跑得多勤（从每 5 分钟到每 3 小时），以及它看多少东西。校准是额外的，watcher 发起的调查按调查单独计费。每个 watcher 的 **Overview** 标签页会估算它的月度 token 用量，于是你会在账单之前先看到成本。

下图对比了两种做法的成本结构差异：

{{< figure src="/images/posts/grafana/2051-run-cost-effective-always-on-agents-to-monitor-your-environment-the-engineering-behind-watchers/02-cost-shape.svg"
    caption="自建方案把每一轮都当成一次完整调查，成本随轮次线性放大；Watchers 把智能压缩到「校准一次 + 每轮一次窄判定」，成本只随运行频率与监控范围变化。" >}}

Watchers 在 2026-12-01 之前免费。之后它们会消耗你所在计划每月 system-initiated 的额度（与其他自动化工作共享），并按 Assistant 的 token 用量计费。更多信息见 [Grafana Assistant 定价](https://grafana.com/docs/grafana-cloud/platform/pricing-and-usage/assistant/?pg=always-on-agents-for-less-than-10-a-month&plcmt=in-text)。

> 注意：计费上线后 Watchers 的行为与今天完全一致，我们预期运行一个 watcher 的成本也会与这里给出的数字保持同一水平。

## 我们自己的 watcher 发现了什么

一个低成本的 watcher 只有在真能抓到东西时才值得。过去几个月里，我们团队跑在 Grafana Assistant 本身上的那个 watcher 发现了 10 个以上影响客户的生产 bug，其中包括：

- 一个不断崩溃重启（crashloop）的 Microsoft Teams 集成
- 坏掉的调查报告
- 一个新启用的区域里缺失的 webhook 凭据
- Slack OAuth 失败
- 甚至 Watchers 自身的 bug，比如告警从未到达 Alertmanager

其中很多是以日志里出现新错误模式的形式浮现的。单看一个新模式往往只是噪声，但如果它同时伴随着错误率上升和一次刚发生的部署，通常就不是了。这正是 watcher 擅长做的判断。

它对原因的判断并不总是对的，也不需要总是对的。在一次 rollout 期间，它从一台 MySQL 数据库被耗尽这件事上标出了真实的故障，但归因错了方向，而工程师们后来找到了一个很可能有贡献的昂贵查询计划。watcher 负责发现；深入下去的是人，或者一次 [Assistant Investigation](https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/platform/investigation/?pg=always-on-agents-for-less-than-10-a-month&plcmt=in-text)。

## 接进你的技术栈

一个 watcher 可以架在你技术栈的大部分东西之上：

- **数据源：** Prometheus（包括 Amazon Managed Service for Prometheus）、CloudWatch 指标、Loki、Tempo、Pyroscope、Synthetic Monitoring、Grafana 托管的告警，以及用于业务信号的 BigQuery。配合 Infinity 数据源，它还能读任何返回 JSON 或 XML 的 HTTP API。我们其中一个 watcher 就在盯 Assistant 所依赖的那些 LLM 厂商的状态页。
- **目的地：** Slack、Microsoft Teams、带签名的 webhook，以及 Grafana Alerting，于是发现会走你既有的通知策略与 contact point，包括 Grafana Cloud IRM。一个 critical 级别的发现还可以发起 Assistant Investigation 或触发 Assistant Automation。

[现在就在你的技术栈里试用 Watchers](https://grafana.com/launch/a/grafana-assistant-app/watchers)

Watchers 不替代告警规则，它们覆盖的是你无法提前写清楚的那部分。想找到合适的组合，可以让 Assistant 去 review 一个服务，它会针对每种故障模式建议用告警、用 watcher，还是两者都要。

想试试的话，在 Grafana Cloud 里进入 **AI > Watchers**，为你团队每次发布后都要人工检查的那个服务创建一个 watcher。描述正常状态长什么样、选好数据源，剩下的交给校准。想了解更多，参见 [Watchers 文档](https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/platform/watchers/?pg=always-on-agents-for-less-than-10-a-month&plcmt=in-text)。

---

## 总结

- **成本的杠杆是「频率 × 每次的智能量」，而不是模型单价。** 每 10 分钟跑一次意味着每月 4,320 轮，任何把「完整调查」放进热路径的设计都会乘以 4,320 倍。Watchers 把每轮的智能压到一次无工具的窄判定，这是三个数量级成本差的来源。
- **校准是一次性投入，但它同时是一次「把人拉进来」的机会。** 校准 agent 遇到只有你能回答的问题会主动提问（例如「32 个生产集群要各自判定吗」），并且先去挖你已有的告警规则与 dashboard。这一步的质量决定了后续每一轮的质量，所以值得认真对待。
- **代码做算术、模型做判断，这个分工不能反过来。** 指标对比、统计基线、阈值套用、日志模式清单的维护全部由代码完成，模型拿到的是「已经算好的判定」。让模型去处理成千上万个数据点，既贵又不可靠。
- **校准与调查的计费是分开的。** 文中明确「校准另算、watcher 发起的调查按调查计费」，这意味着单看「每轮不到一美分」会低估真实账单；Overview 标签页的月度估算才是该看的地方。
- **watcher 的定位是「发现」，不是「定位根因」。** 作者坦白了它归因错误的例子（MySQL 耗尽的真实故障被归错方向），并明确「watcher 负责发现，人或 Investigation 负责深入」。把它当成「不会漏掉的巡检员」而不是「自动 SRE」，预期才是对的。
- **它补的是告警写不出来的那部分，不是替代告警。** 判断用告警还是 watcher 的方法很实用：让 Assistant review 一个服务，由它针对每种故障模式给出建议。可预测的用告警（便宜、确定），写不出来的用 watcher。
