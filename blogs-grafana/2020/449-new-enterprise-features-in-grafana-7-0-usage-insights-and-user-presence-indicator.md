# Grafana 7.0 的 Enterprise 新功能：usage insights 与用户在线状态指示器

> 原文标题：New Enterprise features in Grafana 7.0: Usage insights and user presence indicator
> 原文链接：https://grafana.com/blog/new-enterprise-features-in-grafana-7-0-usage-insights-and-user-presence-indicator/
> 发布日期：2020-07-08

---

## 核心要点

- Grafana 7.0 的 usage insights 把「哪个 dashboard / 数据源在被人用、谁在用、报了多少错」做成产品的原生能力，不再依赖自定义插件。
- 设计取向是主动**存储最少的数据**：靠去重 + 限制增长，避免依赖高 I/O 的清理脚本，代价是不能把 usage insights 当数据源做自定义查询。
- 为配合这个功能，Grafana 开源版的搜索页开始支持按使用量/错误数排序，dashboard 顶栏也做了改造。
- 用户在线状态指示器在顶栏列出最近活跃用户的头像与用户名，主要场景是让 on-call 工程师看到还有谁在盯同一个故障。
- 下一个优先级是数据源层的 insights，目标随 Grafana Enterprise 7.2 发布。

## 导读

这篇回答的是「安装规模上了几千用户、几千个 dashboard 之后，怎么知道它们有没有人用」。结论是 Grafana 把这类问题收拢进了 usage insights：每个 dashboard 自带一个 dashboard-in-dashboard 视图，展示使用量、错误数、使用者与修改者，搜索页还能按这些指标排序。读完你会理解这个功能为什么刻意不存明细（也就不用清理脚本），因此在灵活性上做了哪些让步，以及在线状态指示器想解决的具体协作痛点——大型组织里，你往往不知道谁正在看同一个服务的状态。

---

不管用的是 Grafana 还是别的工具，dashboard 泛滥（dashboard sprawl）都是真问题。当用户涨到几千、dashboard 也涨到几千时，你自然会想更多地了解这个工具在组织里是怎么被使用的。毕竟，dashboard 如果没人用，它就帮不到任何人。

管理大型安装正是 [Grafana Enterprise](https://grafana.com/products/enterprise/) 增强 Grafana 的方向之一，而我们在 [7.0 中推出的 usage insights](https://grafana.com/docs/grafana/latest/guides/whats-new-in-v7-0/#usage-insights-and-presence-indicator) 是其中的关键部分。

最初我们试着用一个自定义数据源插件，收集每次查询的相关数据。看起来可行，于是我们去问客户，客户确认：这对他们有用。

但最初这个版本有两个我们无法带着交付给客户的大问题：它大幅提高了运维 Grafana 的成本，而且它不像 Grafana 的一等公民。要做正式版本，我们希望这个功能完全集成进产品，并且确保它回答的是最重要的问题。

为了找出「最重要的问题」是什么，我们再次去找客户。最常见的回答集中在：哪些 dashboard 和数据源受欢迎（哪些不受欢迎），以及哪些用户在活跃、活跃在哪儿。回答这些问题，就是 usage insights 以及建立在它之上的那些功能的目标。

## Dashboard 使用情况洞察

usage insights 最直观的用法是「dashboard 里的 dashboard」视图——[dashboard insights](https://grafana.com/docs/grafana/latest/enterprise/usage-insights/)。你能看到某个 dashboard 被用了多少、产生了多少错误、谁在用、谁在改。这些信息能帮你发现不健康的 dashboard。而如果某个 dashboard 你出于某种原因想删掉，它也能帮你找出还在用它的活跃用户，好在删除前先通知到人。

我们既想在这里给出尽可能多的信息，又希望它可理解，而且特别在意它能上能下地扩展。这意味着要尽量少存数据。我们不想过度依赖清理脚本——它们 I/O 密集、会破坏数据库索引，本身就是潜在的可扩展性问题。通过去重并限制 usage insights 数据的增长，我们能用极低的 CPU、I/O、内存和磁盘成本提供重要洞察。代价是，我们没法把 usage insights 当作数据源来做自定义查询。

> 💡 **译注**：这个取舍值得展开。它意味着 usage insights 存的不是「查询流水」，而是**聚合后的状态**——比如某个 dashboard 的最近使用时间、一段时间内的查看次数、错误计数。一旦只留聚合值，就没法回溯「上周二下午三点谁查了哪个面板」，因为原始事件早已被折叠掉。反过来说，这也正是它能做到「几乎不增加运维负担」的原因：没有明细表，就没有需要定期清理的大表。选型时的判断标准很简单——如果你要的是审计日志（谁在什么时候干了什么），那就不该指望这个功能；如果你要的是「哪些 dashboard 该删、哪些该修」，聚合值恰好够用。

逐个翻 dashboard 去拿这些信息太费劲。为了便于发现，我们改动了 Grafana 的搜索实现，让它支持排序，这样你就能看到哪些 dashboard 用得最多/最少、错误最多/最少，然后去修。

当我们推出新的 Enterprise 功能时，很在意它要成为整体 Grafana 体验的一部分。这次我们最终改进了开源项目里的搜索页和 dashboard 顶栏，才做到想要的效果。对我来说，知道自己不只是在做 Enterprise 体验、还直接参与了整体 Grafana 体验的改进，是很有成就感的事。在 Grafana 7.0 上这一点很具体：我们从 Grafana 其它团队的 backlog 里挑了一些他们赶不上这个版本的条目，做完了。

## 用户在线状态指示器

在电子游戏 [Journey](https://en.wikipedia.org/wiki/Journey_(2012_video_game)) 里，玩家独自穿越空旷的沙漠，忽然可能遇到另一个玩家。交流手段只有动作和一声鸣叫，但这场沙漠中的偶遇形成的人际连接令人惊叹。Google Docs 里也有个功能，你能看到还有谁正在看你正在看的那份文档。它是个话题引子，提供了一层自动的沟通，最终让我们觉得彼此更靠近。

我们想在 Grafana 里做出类似的东西。而且数据本来就在那儿，足以把点连起来。用户在线状态指示器是 Grafana 顶栏里一列用户头像与用户名，让你一眼看到最近还有谁在这个 dashboard 上活跃。

状态指示器的主要作用是帮 on-call 工程师感知到还有谁在看同一个故障。在小公司里，把所有人都 ping 一遍是可行的；但在大型组织里这不现实——你甚至可能不知道还有别人在关心某个服务的状态。

## 展望

usage insights 的路线图上想做的事有上百万件，所以必须不断把它们挪来挪去、反复排优先级。对我们来说头号优先级是把数据源层的 insights 做出来——用户和 dashboard 这两块已经有了。这方面的大量工作已经完成，希望随 Grafana Enterprise 7.2 发布。

我们还想改进数据收集的方式（例如，对已修改但未保存的 dashboard 不再上报统计）、给搜索视图加上元数据、让用户状态指示器更好用、把墙上的大屏和机器人跟真人区分开、以及提供更多关于错误的信息。我们的优先级主要来自客户反馈，也包括我们自己在看到改进空间时的想法。

你可以把 Grafana 跑在从树莓派到 IBM 大型机、再到巨型 Kubernetes 集群的任何地方。所以最大的挑战之一是：确保资源很少的 Grafana 用户不会被 usage insights 拖垮，同时仍然提供有用的洞察，让你能以最适合组织的方式使用 Grafana。这也是我们在持续改进的方向。

虽然还有很多属于未来，但 dashboard 的 usage insights 和用户在线状态指示器已经在 [Grafana Enterprise 7](https://grafana.com/products/enterprise/) 里默认开启，你可以直接去看自己 dashboard 的那些数字了。

---

## 总结

- **它回答的是「该删哪个、该修哪个」，不是「谁在什么时候做了什么」**：usage insights 存聚合值而非事件流水，所以做不了审计，也当不了自定义查询的数据源——这是刻意的设计约束。
- **低成本来自「少存 + 去重」而不是「定期清理」**：作者明确否掉了清理脚本路线（I/O 密集、破坏索引、自身也是扩展性问题），因此数据量上限是被设计死的，不能指望它随规模线性扩展分析维度。
- **Enterprise 功能反哺了开源版**：按使用量/错误数排序的搜索能力和 dashboard 顶栏改造落在开源项目里，非 Enterprise 用户也能用上其中一部分。
- **在线状态指示器的价值在大型组织里才显现**：小团队可以人工 ping 一圈，大组织里「谁在盯这个服务」本身就是未知信息，这个信号比聊天工具更贴近上下文。
- **默认开启意味着要留意资源开销**：作者把「低配 Grafana 不被拖垮」列为待改进项，说明 7.0 阶段的开销控制还不是终点。
