# Grafana 2.0、未来，以及 Raintank

> 原文标题：Grafana 2.0, the future, and raintank
> 原文链接：https://grafana.com/blog/grafana-2-0-the-future-and-raintank/
> 发布日期：2015-01-13

---

## 核心要点

- 闭源或商业版 Grafana 的计划正式取消：带 backend 的版本 100% 开源，社区不会被拆成 Pro/Enterprise 与 OSS 两拨用户。
- Grafana 2.0 只出一个代码库、一个变体，但保留纯前端的 standalone 构建，1.x 用户可以不部署 backend 继续用。
- backend 首批能力包括 sqlite3 内置 dashboard 与用户库（也支持 mysql/postgres）、多租户与授权、密码/GitHub OAuth/Google OAuth/LDAP 登录、面板服务端渲染成 PNG、数据源 HTTP 代理、HTTP API，以及从 Elasticsearch/InfluxDB 迁移 dashboard 的脚本。
- Grafana 2.0 尚未到 alpha/beta，代码与预览版计划在 2–3 周内公开。
- 和 Raj Dutt（Voxel 创始人）、Anthony Woods 共同创办 Raintank，做的是围绕开源指标与监控方案的 SaaS 平台，且该平台本身也完全开源。
- 项目从 2013-12-05 的第一个 commit 起步，2014-01-19 发布 1.0，v1.7/v1.8 之后拿到 Squarespace、Dreamhost、Demonware 三家赞助。

## 导读

这篇是 Grafana 从 2014 年走到 2015 年的转折点上的自述：回答了「Grafana 要不要做收费版」这个问题，结论是不要——后端能力全部并入开源主线，商业化交给新公司 Raintank 去做。作者把一年的项目史、全职化的决定、赞助商的支持，以及 2.0 的功能清单摊开讲清楚。读完你能知道 2.0 前后 Grafana 的架构发生了什么根本变化（从纯前端变成前端 + 可选 backend 两种模式），以及这个变化为什么必须发生。

---

这是一篇有点长的博文，讲我在 2014 年做 Grafana 的经历，以及 2015 年的计划。如果你想跳过那些个人和历史的部分，可以直接跳到末尾看 2015 年的消息和计划。

### 起点

Grafana 到现在已经开发了一年多一点，第一个 commit 是 2013 年 12 月 5 日。它最初只是一个深夜 hack：想办法让 Graphite 能在 Kibana 的 histogram 面板里跑起来。我当时刚在工作中用上 Kibana，一上手就喜欢上了它。它分析日志的能力太棒了，漂亮的深色 UI 让搭 dashboard 变得很容易，不必手工编辑 JSON 文件——而当时很多替代的 Graphite dashboard 都要求这么干。

那个深夜的 Kibana + Graphite hack 效果非常好，我很快就开始想象自己理想中的 Graphite dashboard 和 graph composer，几乎整个 2013 年圣诞假期都在不停地把这些最初的想法做出来。比如全屏的 graph 编辑模式，以及一个智能的 Graphite 表达式构造器，让 graphite 表达式更可读、可编辑、更好懂。在 Grafana 的所有功能里，我最自豪的就是 Graphite 表达式与函数编辑器。

> 原文配图：Graphite 查询编辑器——同一个查询分别在文本编辑模式和 Grafana 的 graphite 编辑器模式下呈现。

1 月 19 日第一次发布 Grafana 1.0 时，我真没抱太大期望。当时已经有那么多 Graphite dashboard，谁会在乎又多一个？我错得离谱。反响非常惊人。首次发布当晚，Grafana 就在 Graphite 社区里「小范围」病毒式传开了，我的手机因为转发提醒连续震了大约 40 分钟。

这些正面反馈给了我很大能量，也让我愿意在 2014 年冬春两季把大部分业余时间投在 Grafana 上。我常常早上 7 点就到公司，挤出一个小时做 Grafana，然后再开始「正经工作」。

### 2014 年 5 月的 Monitorama

Graphite 项目的主要开发者之一 Jason Dixon（@obfuscurity）邀请我去波特兰的 Monitorama 大会演讲（这是一个很棒的监控会议，由 Jason 组织）。我借机认识并交流了不少优秀的人，比如 Jason、Luke Kanies、InfluxDB 的 Paul Dix、Hosted Graphite 的 Dave Concannon 等等。

演讲的反响，以及那么多参会者走过来表达他们对 Grafana 的喜爱和感谢，真的让人难忘。2015 年 6 月还会有一场 Monitorama，到时见！

### 全职投入

到 4 月底，我已经迫不及待想全职做 Grafana 了。可改进的地方那么多，时间却那么少。于是我决定在夏天结束后辞掉外包工作，全职投入 Grafana。公司账上还有些积蓄，够我撑大约一年，所以我想，拿出一年来做开源应该会挺有意思。我也计划探索把 Grafana 商业化的可能，或者去找赞助。夏天过去，秋天也过去了。全职做 Grafana 让我非常享受，v1.7 和 v1.8 里发布了一些相当大的改进。用户量持续增长，用户反馈和贡献也在增长。我还拉到了几个赞助商！

### 贡献与赞助

特别感谢过去一年里以 pull request、GitHub 与 IRC 上的反馈等方式为 Grafana 做出贡献的所有人。还要特别感谢 Grafana 的赞助商：[Squarespace](http://www.squarespace.com)、[Dreamhost](https://www.dreamhost.com/) 和 [Demonware](http://www.demonware.net/)，感谢他们支持 Grafana 的全职开发工作。

### 2015 年的 Grafana

开始全职做 Grafana 的时候，我也开始写一个 Grafana backend。我当时的想法是：一个能做认证、服务端渲染面板、集成 hipchat 和 slack、做告警的 Grafana backend，可以做成收费的「Pro」版。但我在这上面没花多少时间，因为前端想做的事太多了，所以它在 2014 年始终没能见天日。

### Raintank

现在已经没有做闭源版或商业版 Grafana 的计划了。带 backend 的版本会 100% 开源。让这件事成为可能的是 Grafana 的赞助商，以及我和 Raj Dutt（Voxel 创始人）、Anthony Woods 一起创办的公司。公司叫 [Raintank](http://raintank.io)，专注围绕开源指标与监控方案（Grafana 是其中之一）构建并提供 SaaS 平台。这个 SaaS 平台会完全开源。

我们组建了一支很强的团队，有大量工程和设计人才，他们要做的事情之一是加速 Grafana 的开发，并壮大开源监控社区。

{{< figure src="/images/posts/grafana/009-grafana-2-0-the-future-and-raintank/01-timeline.svg" caption="从 2013-12 的第一个 commit 到 2015-01 创办 Raintank：全职化带来「钱从哪来」的问题，答案最终是公司而不是收费版，这条线索直接决定了 2.0 的走向。" >}}

### Grafana 2.0

好消息是：Grafana 用户社区不会被拆成 Pro/Enterprise 用户和 OSS 用户两拨。只有一个开源 Grafana 代码库、一个变体。对于偏爱 Grafana 纯前端形态的用户，独立的 standalone 构建会继续存在。Grafana 的前端架构做了小幅重新设计，以便同时支持 standalone 和 backend 两种模式。在 backend 模式下，它会用 backend 来保存和搜索 dashboard，并启用一批视图（login、admin 等）。

{{< figure src="/images/posts/grafana/009-grafana-2-0-the-future-and-raintank/02-two-modes.svg" caption="同一份前端代码的两种部署形态：standalone 里浏览器直接读写 dashboard、直连数据源；backend 模式下凭据、dashboard、数据源访问全部收归服务端。" >}}

> 💡 **译注**：所谓「前端架构做了小幅重新设计」，改的重点不在界面，而在前端依赖的那层接口。1.x 的前端要自己拼发往 Elasticsearch / InfluxDB 的请求、自己把 dashboard JSON 写回存储；一旦要同时支持 standalone 和 backend 两种模式，读写 dashboard、访问数据源这些动作就不能再写死，必须收敛成「有 backend 就走 backend，没有就退回浏览器直连」的可切换实现。清单里那条「为所有数据源内置 HTTP 代理」正是同一个思路的落点：代理一旦成为查询的唯一出口，前端在两种模式下才能共用同一套查询代码，CORS 也顺带变成服务端的事。

2.0 中 backend 最初会带来的能力是：

- 内置的 dashboard 与用户数据库（sqlite3）
- 也可以使用 mysql 或 postgres 作为数据库
- 多租户的用户账号与授权（可以关闭）
- 用户名与密码
- GitHub OAuth
- Google OAuth
- LDAP 集成
- 把面板在服务端渲染成 PNG 图片
- 易用的数据源管理 UI（也可以通过配置文件配置）
- 为所有数据源内置 HTTP 代理（用来绕过 CORS 问题）
- HTTP API
- 把存在 Elasticsearch 或 InfluxDB 里的 dashboard 迁移过来的脚本

> 💡 **译注**：清单里有两项容易被读成「顺手加的」，其实是全套能力里最难绕开的。「服务端把面板渲染成 PNG」在 1.x 里根本做不到——面板是浏览器里由 JS 画出来的 canvas/SVG，服务端既没有 DOM 也没有渲染器，想把图贴进邮件、hipchat 或 slack 只能人工截图。它必须先有 backend、并且 backend 能自己发查询，才能把「一次面板渲染」变成一个可调用的接口。「迁移脚本」则是为存量用户准备的：dashboard 原本存在 Elasticsearch 或 InfluxDB 里，2.0 换成 sqlite3/mysql/postgres 之后，没有这个脚本，升级就等于 dashboard 全部重做。而 sqlite3 做默认值、mysql/postgres 做可选项，也说明这个 backend 是按「单机能跑、规模上去能换库」设计的。

这是我们眼下瞄准的最基础的一组功能。现有的 dashboard 和 panel 功能大概率也会有很多增强，而在最初版本发布后，会很快跟上更高级的能力，比如集成 hipchat、slack 与 hubot、用户偏好设置，最终还有告警。

Grafana 2.0 目前还不到 alpha 或 beta 的程度。但代码和一个预览版很快会公开，希望是在 2–3 周内。

#### 其他消息

- Grafana 1.9.1 已在两周前发布（以防你错过）
- Grafana 现在有了用户邮件列表和开发者邮件列表。[点此订阅](https://groups.io/org/groupsio/grafana)
- Graphite 0.9.13-pre1 已发布！[阅读发布说明](http://graphite.readthedocs.org/en/latest/releases/0_9_13.html)。
- [Grafana plugins](https://github.com/grafana/grafana-plugins) 仓库最近有些动静：KairosDB 数据源有更新，另外还多了一个 Atlas 数据源（Netflix 的指标数据库）的基础实现。

---

## 总结

- **2.0 的分水岭是「有没有 backend」，不是「免费还是收费」**：Grafana 放弃了 Pro 版的念头，把认证、存储、代理、PNG 渲染全部做进开源代码，社区因此没有被切成两个版本。
- **standalone 仍然是正式支持的一等形态**：不想引入服务端的人可以继续只部署前端，dashboard 照旧存在本地文件 / Elasticsearch / InfluxDB 里；只有需要登录、多租户、服务端出图时，backend 才是必需项。
- **CORS 与凭据是这轮重构的真正驱动力**：数据源 HTTP 代理和 OAuth/LDAP 登录解决的是「浏览器直连数据源」这个 1.x 时代的结构性限制，而不是单纯加功能。
- **别拿这篇当 2.0 的功能承诺**：作者明确说还没到 alpha/beta，清单是「最基础的一组」，hipchat/slack/hubot、用户偏好、告警都排在后续版本。
- **商业化路径换了主体**：钱不再从 Grafana 的闭源版来，而是从 Raintank 的 SaaS 平台来——这个选择在此后几年定义了 Grafana 与 Grafana Cloud 的关系。
- 一句话：2015 年 1 月的 Grafana 决定先把「一个开源产品」做扎实，再谈怎么靠它做生意。
