# Loki 的全部「非技术」优势：降成本、简化运维、带出更好的团队

> 原文标题：All the non-technical advantages of Loki: reduce costs, streamline operations, build better teams
> 原文链接：https://grafana.com/blog/all-the-non-technical-advantages-of-loki-reduce-costs-streamline-operations-build-better-teams/
> 发布日期：2020-09-10

---

## 核心要点

- Loki 只索引元数据（label）而不索引日志正文，索引体积约为数据的 1/10,000，比全量索引小四个数量级。
- 日志本体压缩成 chunk 落进 S3 这类对象存储，查询时按 label 定位、并行解压扫描，用廉价硬件顶替吃内存的索引集群。
- 不做写入侧的 schema 预处理，把复杂度推到查询时（query time），因此没有 schema 迁移、pipeline 兼容这些组织摩擦。
- 索引的创建、轮转、过期由 Loki 自动完成，存储版本升级时查询会自动跨版本切分再合并。
- 日志便宜之后，「少打日志」这种反向激励消失，故障排查时该有的 debug 日志就能留住。
- 团队分工因此清晰：开发者只管按 logfmt 打日志，运维只管跑 Loki 和配 promtail / label。

## 导读

这篇是 Loki 维护者 Owen 写的一篇「辩护状」：技术优势别人已经讲透了，他要讲的是成本结构与组织成本。文章的核心论点是——Loki 的两个设计选择（只索引元数据、存储层解耦到对象存储）不只是省钱，还顺带消灭了日志平台最招人恨的那部分工作：schema 治理、索引分层、冷热数据迁移、版本兼容。读完你会明白为什么在一个多人多团队的组织里，「查询时的债」通常比「写入时的债」更值得欠。

---

嗨，我是 Owen，Loki 的维护者之一。我现在提笔（比喻意义上的笔）是想说服你 Loki 为什么重要。这不是因为它[能扩](https://grafana.com/docs/loki/latest/operations/scalability/?pg=all-the-non-technical-advantages-of-loki-reduce-costs-streamline-operations-build-better-teams&plcmt=in-text)（它确实能），也不是因为我[在 Grafana Labs 工作](https://grafana.com/about/careers/?pg=all-the-non-technical-advantages-of-loki-reduce-costs-streamline-operations-build-better-teams&plcmt=in-text)（我确实在）。而是因为那些常被忽视、也常被低估的组织层面的好处。

*组织层面的好处*？！这什么邪教发言？你为什么要回避技术细节？

欸欸欸，先别急。技术上的理由依然成立，只是别处已经讲得很好了（比如[这里](https://grafana.com/blog/2020/05/12/an-only-slightly-technical-introduction-to-loki-the-prometheus-inspired-open-source-logging-system/?pg=all-the-non-technical-advantages-of-loki-reduce-costs-streamline-operations-build-better-teams&plcmt=in-text)、[这里](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/?pg=all-the-non-technical-advantages-of-loki-reduce-costs-streamline-operations-build-better-teams&plcmt=in-text)和[这里](https://grafana.com/blog/2020/08/27/the-concise-guide-to-labels-in-loki/?pg=all-the-non-technical-advantages-of-loki-reduce-costs-streamline-operations-build-better-teams&plcmt=in-text)），我觉得它们获得的曝光已经够多了。

我想聊的是 Loki 做了什么——或者说，更好的是，它让你**不必**做什么。那些我踩过坑才学会的事。那些在你要扩展的是人、团队或项目、而不是数据集时才显出其意义的事。

这大致可以分成两类：*成本*与*流程*，其中成本指钱，流程指组织。

## Loki 如何改善账本

先简单过一遍 Loki 的工作原理，后面的内容才好展开。Loki 是一个高性价比、可扩展、不强加观点的日志聚合器，大体上沿用 [Prometheus](https://prometheus.io/) 的 label 范式，再用 [Cortex](https://cortexmetrics.io/) 的内部实现拼起来以支撑扩展。

Loki 接收你的日志并让它们可被检索。你知道的，就是那些装着技术债的 amorphous 化身的文本文件；你的应用那份脆弱、试探性的叙事线；那些 metrics 的简洁永远无法表达的东西；那些在一切阳光明媚时看着毫无用处、但在故障期间价值千金的 debug 日志。

本质上，Loki 做了两个选择，其余一切都由此继承：

- 第一，它只索引一小部分元数据，而不是整行日志。
- 第二，它把存储层解耦成一对可插拔后端：一个放索引，一个放压缩后的日志。

下图是这两条选择合起来的样子：

![Loki 的写入与查询路径：只有 label 进索引，日志正文压缩成 chunk 进对象存储，查询时靠索引定位再并行扫描 chunk。](/images/posts/grafana/495-all-the-non-technical-advantages-of-loki-reduce-costs-streamline-operations-build-better-teams/01-flow.svg)

### 为什么 Loki 只索引元数据

那么，Loki 只索引元数据，这到底是怎么让它更省钱的，又能省多少？

在全量索引的方案里，索引本身比它所索引的数据还大是常态。而索引的运行成本很高，因为它需要更贵的硬件（通常是吃内存的实例）。

Loki 完全不索引日志内容，只索引它们来自哪里的元数据（`app=api`、`environment=prod`、`machine_id=instance-123-abc` 这样的 label）。

于是，与其维护成批的昂贵实例去服务庞大的全量索引，Loki 只需要操心其中极小的一部分。按经验值，这大约是数据量的 4 个数量级之小（1/10,000）。

所以从一开始，Loki 就把「运行带索引的日志聚合器」中运维代价最高的那部分压到了最低。

> 💡 **译注**：这里 1/10,000 的对比要理解成「索引体积 vs 日志体积」，而不是「Loki 比别的系统快一万倍」。它的代价在查询侧：没有正文倒排索引，意味着 `grep` 类检索只能靠并行扫描 chunk 来扛，靠的是对象存储的吞吐和可水平扩展的 querier，而不是索引命中。换句话说，Loki 把「随机读索引」换成了「顺序扫压缩块」，赌的是对象存储便宜、CPU 可加机器——这正是它成本曲线与全量索引方案分道扬镳的根因。

### 为什么 Loki 用对象存储放日志

刚才说了 Loki 在索引上的选择，现在看存储解耦如何进一步降成本。毕竟 Loki 也得把日志存下来。它的做法是把日志压成 chunk，送进 AWS S3 这类可插拔对象存储。

比起前面说的那些吃内存的昂贵实例，对象存储~~便宜得像土~~非常划算。日志就待在那儿，直到有人来查。本质上，那张极小的 label 索引负责把请求路由到对象存储里的压缩日志，然后这些日志被解压、在商用硬件上以高度并行的方式扫描。

为了过渡到更偏流程的好处，我想指出一点：当日志很便宜时，「少打日志」这种反向激励就消失了。因为存储和检索太贵而不打那些 debug 日志，是一种反模式。存储便宜时，我们就能避开这些艰难抉择，确保故障排查时手上有需要的资源。

## Loki 如何减少运维头痛

上面讲的是让会计们喜欢 Loki 的那些以美元计价（或你选的任何货币）的理由，下面进入运维团队同样偏爱 Loki 的具体原因。

因为 Loki 对日志采取不建索引的路线，它就不依赖「用结构化日志来驱动对日志数据的运维洞察」这件事。这意味着不需要和预处理工具去协调 schema 定义，也不用在跨多个应用或团队改这些定义时玩打地鼠。

于是，「搭一堆临时 pipeline 工具」和「做向后兼容的迁移」这两类问题基本不适用。不过，避免预处理也有代价，必须说明：**查询时**我们必须懂得如何有意义地与数据交互。

但这个区别太好了！查询时的技术债可以有无数种管理方式，可以慢慢还，也可以永远不还（这也是我们在查询时用 logfmt 来保证可读性和可 grep 性的主要原因）。

反过来，写入时预处理需要巨大的前期投入，对变更极其脆弱，并且会造成组织摩擦。

问题永远在于：内部各群体的使用场景、格式和专业度差异巨大。而这两种日志方案里，只有一种给了我们应对这种差异的灵活性，另一种没有。

Loki 没有形式化的 schema，并不意味着它不能用于分析。只是它面向开发者和运维，优先支持的是故障响应而非历史分析。话虽如此，Loki 的下一个版本会带来强大的、面向即席指标的分析[能力](https://www.youtube.com/watch?v=jRb20Nw4HLA&feature=youtu.be)。

也不只是 grep。它的 LogQL 查询语言脱胎于 Prometheus 的 PromQL，能快速验证假设，并在日志与指标之间无缝切换。比如，从日志条目里快速算出错误率，就这么简单：

> 💡 **译注**：原文此处嵌入了一段 LogQL 示例代码块，抓取时未能保留。按上下文（「从日志条目里快速算出错误率」）推断，写法大致是 `sum(rate({app="api"} |= "error" [5m]))` 这一类——「标签选择器 + 行过滤 + 区间聚合」三步，把日志当计数器用。这里引用仅为示意，不是原文片段。这正是 LogQL 模仿 PromQL 的意义：日志侧算出的错误率可以直接和 Prometheus 指标放进同一个面板对比，不必先建一套日志转指标的离线管道。

如前所述，我最喜欢 Loki 的几点，都在于它让我们**不必**做什么。

还记得那张极小的索引和无 schema 的数据模型吗？Loki 让我们不必去操心冷热索引、生命周期管理，也不必在审计需求冒出来时，用一次性的「招魂仪式」把旧数据救活。把旧数据丢进廉价对象存储就行，不用在昂贵硬件上管理一层又一层以性能为目标的索引。

Loki 会自动创建、轮转并过期它自己那张极小的索引，保证它不会变得过大，同时让你在设定的保留期内透明地查询任何数据。

Loki 也能无缝处理内部存储版本的升级。想用上某些新改进？没问题。Loki 记录了各版本之间的边界，透明地在它们之间切分查询，再把结果拼回去。不用为了兼容性去卸载、重载旧的 schema 版本。

（如果还想进一步降低运维负担，可以看看 [Grafana Cloud](https://grafana.com/products/cloud/?pg=all-the-non-technical-advantages-of-loki-reduce-costs-streamline-operations-build-better-teams&plcmt=in-text)——Grafana Labs 面向 metrics、logs 和 dashboard 规模化的全托管可观测性平台。[这里注册免费试用](https://grafana.com/products/cloud/?pg=all-the-non-technical-advantages-of-loki-reduce-costs-streamline-operations-build-better-teams&plcmt=in-text)。）

## Loki 如何改善你的团队

最后，我想聊聊 dev 与 ops。把这两者结合（devops）越来越流行，也确实有道理。

不过这里有个区别——不要把「理解软件如何、在哪里部署」和「运行可观测性系统」混为一谈。让你的应用开发者想打什么日志就打什么，不必操心自己该用哪种日志 schema 才能不弄坏可观测性工具里某条预处理管道。

前面提到，我们在 Grafana Labs 偏好 logfmt，因为它输出简单，查询时可以很方便地 grep 和操作。要点是：一定程度的规范是好事，但不是必需品。让你的开发者和运维专注于本职工作的核心，而不是操心可观测性系统的范式。

Loki 没有用户自定义 schema、且不建索引的特性，减轻了开发者和运维的认知负担，让他们能重新聚焦本职，然后在需要时切到 Loki 里查询。

让你的运维团队去掌握 Loki 的运行与扩展，包括配置 promtail（或你用的任何 agent）这类附属需求。我建议用 label 给日志附上环境标识，例如 `application=api`、`env=prod`、`cluster=us-central` 等等。这样用户可以自由组合 label 过滤条件，迅速缩小问题范围，并利用 Loki 读路径高度可并行的特性，以低成本在潜在的巨大数据集上做任意查询。

别担心——开源是*可迁移的*。它保证理解 Loki 的门槛相对较低。你不必只从其他大机构招人，也不必担心新来的工程师没用过你选的工具。

Loki 可以像 Prometheus 那样，以单机全合一（single binary）模式跑在一台机器上；随着用量增长，出于规模、冗余或可用性的考虑再水平扩展。我们的用户分布极广，从树莓派到大规模水平扩展的集群都有。

Loki 不是什么都做，但我们认为它为自身的使用场景做了极好的取舍：一个快速、划算、高度可扩展的日志聚合器，与 [Prometheus](https://grafana.com/oss/prometheus/?pg=all-the-non-technical-advantages-of-loki-reduce-costs-streamline-operations-build-better-teams&plcmt=in-text) label 模型深度集成，让指标与日志之间的切换毫不费力。

## 总结

- **省钱的两个杠杆是分开的**：label-only 索引砍掉了最贵的 RAM 实例，存储解耦把日志挪到对象存储，二者叠加才有量级上的成本差。
- **代价落在查询侧，且是可控的债**：没有正文索引就靠并行扫描；查询时的债可以慢慢还、也可以不还，写入时的债不行。
- **「不强制 schema」是组织收益而非技术收益**：它消除的是跨团队协调 schema、写兼容迁移、维护临时 pipeline 这类隐性人力成本。
- **别指望它做历史分析**：Loki 面向开发者和运维、优先故障响应；要即席分析能力得看后续版本（作者写作时的下一个 release）。
- **labelling 是唯一需要纪律的地方**：`application`、`env`、`cluster` 这类环境标识必须打对，否则查询时缩小不了范围，成本优势会被无效扫描吃掉。
- 一句话：Loki 的取舍是拿「查询时的技术债」换「写入时的组织债」，在多团队环境里这笔交换几乎总是划算的。
