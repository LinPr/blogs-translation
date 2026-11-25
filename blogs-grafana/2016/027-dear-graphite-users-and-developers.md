# 致 Graphite 用户与开发者

> 原文标题：Dear Graphite Users and Developers
> 原文链接：https://grafana.com/blog/dear-graphite-users-and-developers/
> 发布日期：2016-07-07
> 原文作者：Raj Dutt

---

## 核心要点

- raintank（Grafana 背后的公司）公开承诺投入人力与资源复兴 Graphite，并把 Graphite 支持免费捆绑进旗下所有 Grafana 支持套餐。
- Graphite 2006 年由 Chris Davis 在 Orbitz 写成，十年后其查询语言的表达力仍是同类最强；Grafana 2013 年正是作为它的 front-end 诞生的。
- 官方宣布四件事：上线新官网 graphiteapp.org、即将公布企业支持订阅与 grafana.net 上的托管版、组织 Graphite 主题活动、继续维护并改造代码库。
- 点名的三大技术短板是：不支持 tags/维度、查询 API CPU 密集（考虑用 Go 重写、并借鉴 Facebook Gorilla 论文）、大集群难安装难调优。
- raintank 只有 11 人且尚未真正盈利，文中明确承认自己不拥有也不控制 Graphite，只以社区成员身份参与。

## 导读

这是一封写给 Graphite 用户的公开信，回答的是「raintank 既然靠 Grafana 吃饭，那对 Grafana 赖以起家的 Graphite 到底打算做什么」。作者的结论很明确：Graphite 的查询语言依旧是同类最强，但项目本身正在老化、社区情绪低落，raintank 要用人和钱把它重新推起来。信里给出的不是愿景口号，而是一张可核对的动作清单——新官网、支持订阅、托管服务、线下活动，以及三条具体的技术改造方向。读完你会知道 2016 年 Graphite 的处境、raintank 能做到与不能做到的边界，以及后来 tags、Gorilla 式压缩这些提法如何落到 Graphite 的演进里。

---

我是 Raj Dutt，raintank, Inc. 的联合创始人兼 CEO。

很多人知道，raintank 是 Grafana 背后的公司。Grafana 由我们的联合创始人 Torkel 在大约三年前创建，当时它的定位就是 Graphite 的一个 front-end。今天，Grafana 已经支持几十种不同的时序数据库。

总的来说，我们觉得 Graphite 相当了不起。

它最早由 Chris Davis 于 2006 年在 Orbitz 写成，帮助成千上万家公司把指标处理能力提升了一个量级。过去一年里，我和数百位喜爱并依赖 Graphite 的 Grafana 用户聊过。

我们的联合创始人、Grafana 的创造者 Torkel，每次被问到推荐哪个时序数据库，答案都是「Graphite」：

> 论查询能力，Graphite 依然是王者。没有任何其他 TSDB 能提供 Graphite 这样丰富的分析、嵌套查询、group by 和 transform。——Torkel Ödegaard

确实如此。即便十年过去，Graphite 在查询语言的表达力与强大程度上仍然领先，往里面送指标也依然简单。尽管毛病不少，它仍是一款非常稳定、被充分理解的软件。最棒的是，它完全开源。

遗憾的是，它确实开始显老了。过去十年里业界积累了大量经验教训。整体而言，它如今并不怎么受待见，这与它给世界带来的价值很不相称。在我参与的许多对话里，人们都在担心这个项目的整体健康度和推进速度。

在 raintank，这种局面让我们很难过。

我们想和 Grafana 社区一起，帮助 Graphite 重新活过来，给它一些急需的资源和推力。我们清楚自己并不拥有、也不控制 Graphite 项目，我们希望做一个合格的社区成员。

几周前，Jason Dixon 加入了 raintank 团队——他是 Graphite 项目非官方的「牧羊人」，也是 Monitorama 的组织者。我第一次去巴尔的摩和他聊我们在做的事时，他对 Graphite 项目、乃至对整个开源的热情让我印象很深。

这份热情将要更集中地投向 Graphite 项目，我为此非常兴奋。

行动胜于言辞，以下是我们正在做的事：

- 我们正投入精力把 Graphite 项目本身撑起来。既然 Jason 的日常工作就是 Graphite，这类事情可以推进得更快。这项工作几个月前就已经在公开状态下启动——和我们做 raintank 的一切事情一样。[把新官网做出来](http://graphiteapp.org)只是漫漫长路的第一步，目的是更好地推广这个项目、降低用户和开发者的进入摩擦。
- 我们很快就会公布 Graphite 的企业支持订阅。Graphite 支持将与我们所有的 Grafana 支持服务打包，不额外收费。我们还将公布 [grafana.net](http://grafana.net) 上的托管版 Graphite 兼容服务。
- 我们会围绕 Graphite 组织活动，让 Graphite 用户能聚到一起分享自己的 Graphite 故事、互相学习。我们是一个极其庞大的社区，交叉学习的空间太大了。
- 我们正在思考如何改进 Graphite 本身。第一步是把现有代码库维护好、支持好，但有几个关键领域我们想得很多（有些甚至已经在动手）：
  - Graphite 不支持序列的维度，也就是没有「tags」。一切都必须编码进序列名本身。这种方式虽然极简，限制也很强，尤其在今天的基础设施运行方式下。
  - 性能可以更好。已经有一些讨论和尝试（嗨 [@dgryski](https://twitter.com/dgryski)），比如用 Go 重写 CPU 密集的 API 部分，whisper 尤其有被替换的可能。Graphite 可以从 Facebook Gorilla 论文里记录的方法中学到东西。
  - 安装、调优、横向扩展一个大型 Graphite 集群有点难。对新手和超大规模用户来说，体验都可能让人吃不消。

> 💡 **译注**：Graphite 的「没有 tags」不是小缺陷，而是数据模型的根。序列标识是一串用点分隔的路径（如 `servers.web01.cpu.user`），查询时只能按路径前缀和通配符 `*` 匹配，想按「机房=北京 且 角色=api」这类正交维度筛选，只能靠命名约定把维度塞进路径并在 glob 里穷举。这也是后来 Grafana 用户大规模迁往 Prometheus 的直接原因之一；Graphite 直到 1.1 才引入 tagdb 与 tag 查询语法，标签与路径式命名并存，属于渐进式修补而非重写。

> 💡 **译注**：whisper 是 Graphite 自带的存储格式，每个序列一个固定大小的 `.wsp` 文件，按多个精度层级（retention）分段预留空间，比如 10 秒精度存 6 小时、1 分钟精度存 7 天。这种设计让写入是纯粹的顺序覆盖、永远不用 compaction，代价是文件大小按「最高精度 × 最长保留」写死，精度一变就得迁移，且不做压缩。文中提到 Gorilla，正是因为它证明了时序数据可以靠 delta-of-delta 时间戳和浮点 XOR 编码压到原体积的十分之一量级——这是「替换 whisper」这句话背后的技术依据。

大多数 Graphite 用户同时也是 Grafana 用户，所以这件事与 raintank「[让指标民主化](https://blog.raintank.io/democratize-metrics-sounds-interesting-but-what-does-it-mean/)」的整体使命高度一致。

我们是一家只有 11 个人、还谈不上盈利的小公司，只是真心热爱开源监控。

这件事我们绝无可能独自做成。我们需要你的帮助。我们的目标是为现有的广大 Graphite 用户铺一条平顺的前路，让这个故事继续讲下去。

---

{{< figure src="/images/posts/grafana/027-dear-graphite-users-and-developers/01-graphite-ecosystem.svg" caption="Grafana 与 Graphite 的分层：Grafana 只负责查询与展示，graphite-web、carbon、whisper 各自承担查询 API、接收聚合与存储；右侧三项是这封信点名要补的短板。" >}}

## 总结

- **这是一份带责任边界的承诺**：raintank 出人出钱，但明确说自己不拥有 Graphite，动作都在社区框架内——所以别指望它像自家产品那样排期。
- **四件事里三件是「项目运营」，只有一件是「改代码」**：新官网、支持订阅、线下活动解决的是可见度与商业化，技术改造则被放在「先维护好现有代码」之后，节奏上并不激进。
- **三条技术判断后来基本都兑现了方向**：tags 在 Graphite 1.1 落地，查询层重写与压缩算法是长期议题；但 2016 年时这些都还只是「想得很多」的阶段。
- **对 Graphite 用户的现实含义**：短期内不必迁移，稳定性和查询表达力仍是它的护城河；但要意识到「无维度」这件事会持续推着新项目走向 Prometheus 一类带标签的 TSDB。
- 一句话：这不是 Graphite 2.0 的发布，而是一家 11 人小公司公开认领了一个它依赖、却不拥有的开源项目的维护责任。
