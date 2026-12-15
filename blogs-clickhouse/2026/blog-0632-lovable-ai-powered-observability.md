# Lovable <3 ClickHouse：全球增长最快的软件公司如何做 AI 驱动的可观测性与分析

> 原文标题：Lovable <3 ClickHouse: AI-powered observability and analytics at the world’s fastest-growing software company
> 原文链接：https://clickhouse.com/blog/lovable-ai-powered-observability
> 发布日期：2026-05-14
> 原文作者：ClickHouse

---

## 核心要点

- Lovable 用 ClickHouse Cloud 承载数百万个 AI 生成应用的可观测性与 AI 辅助排障，日志量级达「数千亿行」。
- ClickHouse MCP 让 20–25 名工程师用自然语言排查问题，不必人人都是能写 SQL 的专家；MCP 自动拉取相关 trace、最近的 Git commit 和当前日志 schema。
- 应用侧 Web 分析只用 4 张表 + 4 个物化视图，由一名工程师在一周内搭完，查询在 50 毫秒左右返回。
- 规模：上线 8 个月订阅收入破 1 亿美元，超过 800 万用户，每天创建 10 万+ 项目、约 2.5 万个应用上线，累计已部署应用超过 300 万个。
- 新增负载包括 Lovable Cloud 的 AI gateway（记录模型、token、延迟、成本以支撑按量计费）与每日安全扫描（用 refreshable materialized view 每小时复查一次）。
- 团队每天有 200+ 次提交进入生产，ClickHouse 的价值是让任何人能直接查数据看变更表现，不必钻进不透明的日志管道。

## 导读

这篇是 ClickHouse Open House 阿姆斯特丹站的分享整理，主角是被称为「史上增长最快的软件公司」的 Lovable。它的特殊之处在于系统本身是「非常非确定性」的——每次请求背后是一串 LLM 驱动的工具调用，几分钟前还不存在。文章讲了四个落地场景：统一可观测性、AI 辅助排障、为 300 万个已部署应用做 Web 分析、以及按量计费与安全扫描。读完你能看到一件事：当系统行为无法靠读代码推断时，「让所有人（包括 AI）都能直接查原始数据」比预先设计好每一条管道更有效。

---

## 摘要

Lovable 用 ClickHouse Cloud 支撑数百万个 AI 生成应用的可观测性与 AI 辅助排障，覆盖高度动态的 LLM 工作流。ClickHouse MCP 让工程师用自然语言提示词排查数千亿条日志，缩短排障时间、保持开发速度。ClickHouse 同时为数百万个已部署应用提供实时分析，查询在 50 毫秒以内返回，而整条管道由一名工程师在一周内搭完。

要说增长故事，比 [Lovable](https://lovable.dev/) 更惊人的基本找不到。这家瑞典创业公司上线仅 8 个月，订阅收入就突破了 1 亿美元，成为[史上增长最快的软件公司](https://www.forbes.com/sites/iainmartin/2025/07/23/vibe-coding-turned-this-swedish-ai-unicorn-into-the-fastest-growing-software-startup-ever/)。

他们的使命简单而深刻：让任何人都能创造软件，从而释放人的创造力。承载这一使命的是一个 AI 驱动的平台——用户仅凭自然语言提示词，就能从零构建全栈应用。

今天，超过 800 万人在使用这个平台。他们每天合计创建 10 万多个项目、把约 2.5 万个应用推上生产。公司近期已越过 300 万个已部署应用的关口，而且这个数字还在快速攀升。正如技术人员 Tomas Nordström 所说：「这意味着我们肯定需要更好的可观测性。」

在[阿姆斯特丹的 Open House Roadshow](https://clickhouse.com/openhouse/amsterdam) 上，Tomas 分享了 Lovable 如何用 [ClickHouse Cloud](https://clickhouse.com/cloud) 跟上这个每分钟都在演化的系统，包括工程师如何用 [ClickHouse MCP](https://clickhouse.com/blog/integrating-clickhouse-mcp) 排查不可预测的 AI 行为。他还讲了 Lovable 如何为所有已部署应用提供 Web 分析，以及团队下一步要扩展到哪里。

## 场景一：规模化的可观测性

Lovable 运行着一套深度分布式的 AI 系统，由多个分布式服务组成，支撑着数百万个已发布的应用。每个新项目都会触发一串内部 API 调用、外部集成和 LLM 驱动的动作。结果就是一个 Tomas 所说的「非常非确定性的系统」，理解它的行为格外困难。

「我们对外暴露了很多 API，同时也和大量外部 API 通信，」他补充道。「这是个相当随机的系统。」

为了看清这些活动，团队搭了一条完整的 OpenTelemetry 管道，直接流进 ClickHouse。来自 Go API 后端、Cloudflare Workers、沙箱环境、Temporal 工作流和 Kubernetes 集群的日志与 trace，全部落到同一套统一的 ClickHouse schema 里。随后团队在 Grafana 里做可视化，得到一幅流量如何流经每个 endpoint 的实时视图——按 Tomas 的说法，既包括「我们自己暴露的那些」，也包括「我们对外通信的所有 endpoint」。

ClickHouse 给了他们所需的高吞吐写入能力，以及跨数千亿事件的快速查询。而由于 ClickHouse 的 schema 模型足够灵活，团队可以在新服务、新模型、新工作流上线时持续演进而不会拖慢开发。

{{< figure src="/images/posts/clickhouse/blog-0632-lovable-ai-powered-observability/01-flow.svg" caption="Lovable 的可观测链路：Go API、Cloudflare Workers、沙箱、Temporal 与 K8s 的日志和 trace 经 OpenTelemetry 管道汇入同一套 ClickHouse schema，再在 Grafana 中按 endpoint 观察流量。" >}}

## 场景二：AI 辅助排障

但即便对微服务有了完整可见性，Lovable 仍需要一种方式去理解这些服务**之间**发生了什么——也就是 LLM 驱动的逻辑内部，而那部分逻辑可能一次请求与另一次请求都不一样。当一个出站请求失败或表现异常时，根因往往藏在一串模型驱动的工具调用里，而这些调用几分钟前还不存在。正如 Tomas 所说：「人们在用非常奇怪的方式使用 Lovable，完全超出我们的预期。」这些边缘情况要在数千亿条日志里追出来，难度极高。

这正是 [ClickHouse MCP server](https://clickhouse.com/blog/integrating-clickhouse-mcp) 被称为「游戏规则改变者」的地方。20–25 名工程师要支撑 800 多万用户，Lovable 不可能指望每个人都是 SQL 专家、能在故障期间查询数千亿行日志。MCP 拆掉了这道门槛。工程师只需描述问题，MCP 就会去取正确的 trace、最近的 Git commit 和当前日志 schema——不需要写任何 SQL。

「MCP 真的是我们能要求的最好帮手，」Tomas 说。「它是我们坚持用 ClickHouse、并开始爱上它的主要场景之一。」

> 💡 **译注**：为什么这里要的是 MCP，而不是再做一个漂亮的排障面板？因为面板的前提是「你知道要查什么维度」，而 LLM 工作流的失效模式恰恰是未知的——今天失败的链路可能昨天根本不存在，异常发生在哪一步连字段名都是新的。MCP 让模型去读 schema、拼查询、按需迭代，等于把「先设计好指标再看板」倒过来变成「先提问再现场构造查询」。代价是依赖模型选对表与字段，所以 schema 的可读性和表注释在这种用法下变成了生产资产，而不只是文档。

## 场景三：为 300 万个应用做分析

随着越来越多人用 Lovable 部署应用，另一个需求浮现出来：让用户看到自己的应用在真实世界里表现如何。已部署应用有数百万个，使用模式跨度「从每天一次访问到每天数百万次访问」，团队需要一个能处理极端多租户规模的分析层。

跟 ClickHouse 团队简短聊过之后，方案就很清楚了。「我们意识到，这其实非常适合直接用 ClickHouse 来做，」Tomas 说。

今天，每次应用渲染一个 HTML 页面，都会通过 Cloudflare Workers 发出一个轻量事件，直接写进 ClickHouse。一个围绕 4 张表和 4 个[物化视图](https://clickhouse.com/docs/materialized-views)构建的小服务负责其余部分，驱动实时看板，跟踪访客、页面浏览、会话、跳出率、来源、设备等等。

尽管流量差异极大，系统依然很快、运维也省心，查询大约 50 毫秒返回。同样值得一提的是，这条管道「由一名工程师在一周内完成」，Tomas 说。「搭起来太容易了，完全不用犹豫。」

{{< figure src="/images/posts/clickhouse/blog-0632-lovable-ai-powered-observability/02-analytics.svg" caption="应用分析链路：每次页面渲染产生一个轻量事件，经 Cloudflare Workers 直写 ClickHouse，4 张表加 4 个物化视图在写入时完成聚合，实时看板查询约 50 毫秒返回。" >}}

## 场景四：更多 ClickHouse 应用

Lovable 一直在扩展 ClickHouse 的用法，让新功能享受它的速度、可靠性和低运维开销。「有很多场景我们可以继续用 ClickHouse，」Tomas 说。

最近的一个例子是 [Lovable Cloud](https://lovable.dev/cloud)，也就是公司的原生后端托管环境。它带来了一个新的 AI gateway，记录每一次 LLM 调用——模型、token、延迟、成本——以支撑按用量计费。由于团队早已知道如何在 ClickHouse 里高效地组织、物化和聚合数据，Tomas 说把 gateway 接进来是很自然的事。

安全扫描是另一个新用途，驱动力来自「vibe coding」的兴起以及人们对它产出的应用的安全担忧。「我们认为有责任尽最大努力让这些应用尽可能安全，」他说。Lovable 现在每天扫描所有已部署应用，查找泄漏的密钥、权限问题和其他漏洞。任何发现都会写入 ClickHouse、做物化，并通过[可刷新物化视图](https://clickhouse.com/docs/materialized-view/refreshable-materialized-view)每小时复查一次，判断是否需要提醒用户。

## 为什么 ClickHouse 对 Lovable 重要

Lovable 想让软件平民化，这背后还有第二个目标：让软件之下的基础设施也平民化。正如 Tomas 所说：「我们希望自己能跑得非常非常快——也希望让我们的用户跑得非常非常快。」

他说，其中一部分就是把 ClickHouse 越来越多地暴露给 Lovable 的用户。「用 ClickHouse 时你有很多选项，但从某种意义上说，你也可以走很多捷径。你不必成为数据库专家。」有了合适的抽象层，人和 AI 都能探索数据、提出问题、理解正在发生什么，而不需要搞清底层 schema 的每个细节。

这种灵活性在公司内部同样重要。每天有 200 多次提交进入生产，一旦有哪里看起来不对，工程师需要快速拿到答案。ClickHouse 给了他们这种速度。团队里任何人都可以直接进 ClickHouse，立刻看到某个变更在真实环境里的表现，而不必是 SQL 专家，也不必去翻不透明的日志管道。这缩短了反馈回路、减少了运维摩擦，也让开发速度维持在高位。

Tomas 用 Lovable 自己的一段话结束了演讲：「在 Lovable，我们让任何人都能构建软件。ClickHouse 让任何人——无论是人还是 AI——都能在规模上理解和分析这些软件。」

---

## 准备好扩展团队的数据运营了吗？

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-591-ready-to-scale-your-team-s-data-operations-sign-up&utm_blogctaid=591)

---

## 总结

- **非确定性系统更需要原始数据而不是预设指标。** LLM 驱动的调用链每次都可能不同，预先设计好的看板追不上变化；把日志和 trace 统一进一套 schema、让人和 AI 现场查询，才是能跟上演化的做法。
- **MCP 解的是「专家瓶颈」，不是「查询性能」。** 20–25 人要支撑 800 万用户，瓶颈在于能写 SQL 的人太少；把自然语言翻译成查询，等于把排障能力从少数人扩散到整个团队。
- **多租户分析可以极简。** 300 万个应用、流量差异跨越六个数量级，却只需 4 张表 + 4 个物化视图、一名工程师一周完成——关键在于写入时就聚合，而不是查询时才算。
- **物化视图是「写入时付一次、查询时省很多次」的交换。** 看板要的是秒级刷新、毫秒级响应，把聚合挪到写入路径上，查询侧只剩读小结果集。
- **ClickHouse 的复用价值来自团队已经掌握的建模肌肉。** AI gateway 的按量计费、安全扫描的每小时复查，都是把已知的「结构化 + 物化 + 聚合」套路套到新数据源上，而不是引入新系统。
- **抽象层的目标是让非专家也能自服务。** 200+ 次/天的提交意味着反馈必须够快，把 ClickHouse 直接暴露给工程师和用户、靠抽象降低门槛，比建一个只能由 DBA 操作的中央管道更有效。
