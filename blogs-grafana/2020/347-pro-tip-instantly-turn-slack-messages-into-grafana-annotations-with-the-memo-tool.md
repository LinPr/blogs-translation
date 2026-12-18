# 实用技巧：用 memo 工具把 Slack 消息一键变成 Grafana Annotation

> 原文标题：Pro Tip: Instantly Turn Slack Messages into Grafana Annotations with the Memo Tool
> 原文链接：https://grafana.com/blog/pro-tip-instantly-turn-slack-messages-into-grafana-annotations-with-the-memo-tool/
> 发布日期：2020-02-13

---

## 核心要点

- Grafana 的 annotation 能把「某个时间点发生了什么事」叠在指标或日志曲线上，是排查「指标为什么变了」最快的手段。
- Grafana 提供[创建/管理 annotation 的 HTTP API](https://grafana.com/docs/grafana/latest/http_api/annotations/)，任何会改变系统状态的动作（部署、配置变更、营销活动）都应该调它打点。
- 自动化覆盖不到的手工操作，用 [`memo`](https://github.com/grafana/memo) 补齐：在 Slack 消息前加一个 `memo` 前缀，Slackbot 就会把它变成一条 annotation。
- memo 支持 shell 与 Slack 两个入口，并自动打标签：shell 下带用户名与主机名，Slack 下带作者与频道名，因此可以按服务/频道过滤。
- 标签可以自定义，配合「一个服务一个 Slack 频道」的组织方式，就能在面板里只看自己关心的那部分事件。

## 导读

这篇回答一个很小但很实际的摩擦点：知道了该在曲线上标点什么，为什么还是没标？因为打一条 annotation 需要切到 Grafana、填表单、想标题，成本高于收益，于是大家干脆不标了。作者的解法是把入口搬到聊天窗口——反正你要在 Slack 里说这件事，那就顺手加个 `memo` 前缀。读完你会知道 annotation 该用来记什么、memo 在 shell 和 Slack 里分别自动打哪些标签，以及为什么「标签」才是让 annotation 从装饰变成可查询维度的关键。

---

从 Grafana 这个概念成型几乎第一天起，我就是它的重度用户。

这些年里，我熟悉了它的一些怪癖，也熟悉了它的很多功能，其中有些相当冷门。

我最喜欢、但很少人知道的功能之一就是 [annotation](https://grafana.com/docs/grafana/latest/reference/annotations/)。把时间点上的文本事件和时间区间拉进来、叠在指标或日志数据之上，是关联不同信息片段的绝佳方式：把营销活动叠在页面浏览量上，把配置部署叠在服务延迟曲线上，诸如此类。

由此获得新洞察、把模式变化归因到具体事件，可能性相当明显。

Grafana 有一套很好用的 [API 来创建和管理 annotation](https://grafana.com/docs/grafana/latest/http_api/annotations/)。因此我建议所有做部署系统、配置管理系统、营销自动化的人——以及*任何可能让某些图表变得诡异的东西*——都用这套 API 创建 annotation 来点缀你的图表。它在跨领域场景尤其好用，因为你可以给 annotation 打标签来分类，然后按具体用途只显示相关的那部分。

我的同事 Joe 已经分享过[我们如何用 Loki 和 kubernetes-diff-logger 把事件（特别是 Kubernetes deployment）展示成 annotation](https://grafana.com/blog/2019/12/09/how-to-do-automatic-annotations-with-grafana-and-loki/)。但世界并不完美，我们并没有 100% 的自动化。有时候我们做了一个改动、触发了某个事件，却没有对应的自动化，而我们又想手工补一条 annotation。

这种场景下，我们需要**一种尽可能无摩擦的方式，把带分类的 annotation 加进 Grafana**。

于是……[“memo”](https://github.com/grafana/memo) 登场了。

memo 只做一件事，并且把它做好：就在你所在的地方，把你的消息送进 Grafana。

把一句以 `memo` 开头的 Slack 消息……

……变成面板上的一条 annotation（原文这里放了两张前后对照的截图：一张是普通的 Slack 对话，另一张是同一件事在时间轴上留下的那条竖线，鼠标悬停就能看到消息内容与自动带上的标签）。

> 💡 **译注**：annotation 之所以值得专门做工具，是因为它的查询语义和 dashboard 是绑在一起的——每个面板在渲染时会带上自己的时间范围和标签过滤条件去问 `/api/annotations`，落在范围外的事件根本不会被取回来。这意味着打点不是「写进一个日志文件」那么简单：标签打错，事件就在所有面板里都看不见；而标签打得对，同一批事件能在「全部服务」和「只看某个服务」两种视图里各自呈现。memo 把作者与频道名自动变成标签，正是为了保证后一种情况默认成立。

好在这次改动在 Slack 里 memo 过了；否则有人看到这张图大概会吓一跳！

目前 memo 工具支持 shell 和 Slack 两个入口。在 shell 里，它默认会加上你的用户名和主机名作为标签；在 Slack 里，它会带上作者和频道名作为标签。

标签也可以自定义，而这已经足以支撑相当程度的分类了。比如我们把不同的 Slack 频道对应到不同的托管服务上，这样就很容易只看那些相关服务的 annotation，以及它们所依赖的服务的 annotation。

如果发生了什么事、而你想告诉同事，只要在句子前面加个 “memo”。Slackbot 会捡起这条消息，把它变成一条 Grafana annotation。

![memo 的链路：聊天窗口里的一句「memo ……」经 Slackbot 出手，调用 Grafana annotations API 落成一条带标签的事件，在面板上表现为一条可悬停的竖线。](/images/posts/grafana/347-pro-tip-instantly-turn-slack-messages-into-grafana-annotations-with-the-memo-tool/01-memo-flow.svg)

就这样。很想听听你的想法！

---

## 总结

- **annotation 的价值在于「给曲线配上下文」**：单看延迟曲线只能说「变差了」，叠上部署事件才能说「因为 14:02 那次发布」。所以只要动作可能影响指标，就值得打点。
- **memo 解决的是摩擦成本，不是能力**：annotation API 本来就能做这些事，memo 只是把入口从浏览器搬到 shell 和 Slack，让人真的会用。
- **自动标签省掉的是分诊环节**：作者、频道、主机名这些元数据不用手填，才能做到「一个频道对应一个服务」的过滤方式；不同团队共享一个 Grafana 时，这点尤其重要。
- **适用边界是「人工、低频、需要人解释的事件」**：高频、可枚举的变更（比如每次 deployment）应该走 kubernetes-diff-logger 这类全自动管道，用 memo 反而会漏。
- 一句话：把「说一句」变成「标一笔」，是让 annotation 真正被用起来的最小改动。
