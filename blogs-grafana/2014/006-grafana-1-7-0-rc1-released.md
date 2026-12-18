# Grafana 1.7.0-rc1 发布

> 原文标题：Grafana 1.7.0-rc1 Released!
> 原文链接：https://grafana.com/blog/grafana-1-7-0-rc1-released/
> 发布日期：2014-08-06

---

## 核心要点

- v1.7.0-rc1 是 1.7 的首个候选版本，之所以只标 rc 而不直接发正式版，是因为这一版夹带了大量架构层面的改动，需要真实部署先跑一轮。
- InfluxDB 在这一版里同时占三处：dashboard 存储、指标数据源、annotation 数据源，部署上省掉一个额外组件。
- Elasticsearch 新增 annotation 数据源支持，annotation 从此不必绑定指标后端，Graphite / InfluxDB / Elasticsearch 三者都能提供事件。
- 图例新增 *Align as table* 与 *Right side* 两种排布：前者把 series 与数值竖向对齐成表，后者把图例挪到图右侧。
- 文档同步重写，新增 [Getting started](https://grafana.com/docs/features/intro?pg=grafana-1-7-0-rc1-released&plcmt=in-text) 与 [Troubleshooting](https://grafana.com/docs/troubleshooting?pg=grafana-1-7-0-rc1-released&plcmt=in-text) 两篇指南。
- 作者 Torkel 从上周起全职开发 Grafana，当时除自己公司（Coding Instinct AB）的储蓄外没有赞助也没有收入，公开征集赞助商，并把付费高级版与托管版列为备选出路。

## 导读

这篇是 1.7.0-rc1 的发布说明，但它真正回答的问题是「Grafana 的后端该怎么摆」。这一版没把力气全花在可视化上，而是把 dashboard 存储、指标数据源、annotation 数据源拆成三条可分别配置的链路：InfluxDB 可以存 dashboard，也可以供 annotation，Elasticsearch 则新加入 annotation 一侧；能立刻看见的界面变化只有图例排布。发布说明的后半段还夹了一段更重要的项目状态更新——作者从这周起全职做 Grafana，并公开寻找赞助、付费版或托管版这几条出路。读完你能判断这次升级对现有部署意味着什么，也能看到 Grafana Labs 成立之前那段「一个人加赞助」的日子。

---

新版本来了！v1.7.0-rc1 现在可以[下载](https://grafana.com/get?pg=grafana-1-7-0-rc1-released&plcmt=in-text)。

这是一个大版本，包含许多新功能和改进。同时也有大量架构层面的改动（这也是它被定级为 release candidate 的原因）。

![1.7.0 先发 rc1 再转正式版的路径：功能与架构改动一起进主干，rc 阶段用于真实部署验证，问题按 changelog 逐条修，验证通过才去掉 rc 标记。](/images/posts/grafana/006-grafana-1-7-0-rc1-released/02-rc-release-flow.svg)

> 💡 **译注**：release candidate（候选版本）不是「差不多能用的测试版」，而是「功能已经冻结、只等真实部署验伤」的阶段。作者把架构改动当成标 rc 的理由，是因为这类改动动的不是界面而是地基——数据源插件接口、dashboard 存储格式、配置项都可能变，一旦有部署方踩到问题，修补往往要动数据而不是改一行 CSS。所以 rc 的潜台词是：想尝鲜可以上，生产环境请等 1.7.0 正式版，并先读 changelog。

### 发布亮点

- InfluxDB 现在可以作为 dashboard 存储
- InfluxDB 可以作为 annotation 的数据源
- InfluxDB 的 series 别名改进（alias patterns）
- Elasticsearch 可以作为 annotation 数据源

新的**图例（graph legend）**选项：*Align as table* 与 *Right side*。Align as table 会把各条 series 竖向排成一列，图例数值也随之对齐；Right side 则把图例放到图的右侧。

下图把这一版里三条彼此独立的后端链路画在一起：

![1.7.0 里三条可分别配置的链路：dashboard 存在哪、指标从哪个数据源查、annotation 从哪读。InfluxDB 在这一版里同时出现在三处。](/images/posts/grafana/006-grafana-1-7-0-rc1-released/01-three-paths.svg)

> 💡 **译注**：在 Grafana 的模型里，这三件事从来不是一个开关。dashboard 存储决定「面板定义 JSON 存在哪」（本地文件、Elasticsearch 或 InfluxDB）；数据源决定「面板去查谁」；annotation 数据源决定「图上那些竖线（部署、发布、告警事件）从哪来」。1.7 把后两者从指标数据源上解耦，于是你可以「指标查 Graphite、事件读 Elasticsearch」，不必为了看事件而把指标也搬过去。把 dashboard 存进 InfluxDB 的意义类似：面板定义跟着已有的 InfluxDB 走，省掉一个文件共享或数据库依赖。

### 文档

文档也做了一次大改，包含大量改进与新增。例如新增了 [Getting started](https://grafana.com/docs/features/intro?pg=grafana-1-7-0-rc1-released&plcmt=in-text) 指南，以及 [Troubleshooting](https://grafana.com/docs/troubleshooting?pg=grafana-1-7-0-rc1-released&plcmt=in-text) 指南。

### 修复与小改动

本次发布还有一些小改进和修复，也包含一批架构改进，它们会让后续的功能和新增内容更容易实现与维护。完整列表见[下载页](https://grafana.com/get?pg=grafana-1-7-0-rc1-released&plcmt=in-text)上的 changelog。

## Grafana 与全职开发

Grafana 的前景看起来非常光明。从上星期开始，我在全职做这件事。目前除了我自己公司（Coding Instinct AB）的储蓄之外，我没有赞助者，也没有收入。所以任何愿意赞助开发的公司，都可以把自己的 logo 放到起始页上，并在发布说明和邮件里被提及。请发邮件到 [torkel@grafana.org](mailto:contact@grafana.org)。

如果赞助这条路走不通，我打算再探索另一条路：做一个付费的高级版本，以及一个托管版本。Grafana 在后续功能、改进和打磨上还有很多可做的事。此外还有大量耗时的维护工作（依赖库升级）、支持与文档需要完成。所以全职开发确实是必要的，问题在于怎么筹到钱。

## Meetup、会议，以及公司演讲与辅导

如果你想请我去讲 Grafana、应用指标、build measure learn（构建—度量—学习）或者 Graphite，请发邮件到 [torkel@grafana.org](mailto:contact@grafana.org)。我住在瑞典斯德哥尔摩，所以差旅可能是个问题，但我很灵活，随时可以安排 :)

干杯，继续画图！Torkel

---

## 总结

- **标 rc 的理由是架构而不是功能**：1.7.0 把「存 dashboard」「查指标」「读事件」拆成三条独立链路，界面上能立刻看到的只有图例排布和几个后端选项，真正的改动在下面一层。
- **InfluxDB 从数据源升级成「一站式后端」**：同一套 InfluxDB 可以同时承担 dashboard 存储、指标、annotation，部署上少一个组件；代价是三种用途共用连接与容量，规划时要一起算。
- **annotation 数据源的独立是这一版最关键的解耦**：Graphite、InfluxDB、Elasticsearch 都能提供事件，意味着「图上画竖线」不再绑定指标后端。
- **这篇文章同时是商业模式的转折点**：赞助、付费高级版、托管版三条路第一次被公开讨论，后来的 Grafana Enterprise 与 Grafana Cloud 就长在这个方向上。
- **适用边界**：rc 意味着接口与数据格式还可能变，生产环境等正式版并先读 changelog；`alias patterns` 只解决命名问题，不解决查询能力。
- 一句话：1.7.0 把 Grafana 的后端抽象做完了，剩下的问题是一个开源项目怎么养活它的作者。
