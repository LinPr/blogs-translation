# KubeCon + CloudNativeCon EU 回顾：关于 OpenMetrics 你需要知道什么

> 原文标题：KubeCon + CloudNativeCon EU recap: What you need to know about OpenMetrics
> 原文链接：https://grafana.com/blog/kubecon-cloudnativecon-eu-recap-what-you-need-to-know-about-openmetrics/
> 发布日期：2020-09-02

---

## 核心要点

- OpenMetrics 是由 Prometheus exposition format 影响而来的开放性指标标准，2018 年立项，目标是「只做一件事并做好」，拒绝变成人人都想要的大杂烩。
- 对计数器（counter）来说 `_total` 后缀变成强制约定：原本叫 `cpu_seconds` 的指标在切换后会变成 `cpu_seconds_total`，**指标名会变**。
- 时间戳从毫秒改为秒，与 Prometheus 全局单位保持一致；新增 `_created`、64 位整数、高精度时间戳，以及检测不完整抓取的手段。
- exemplar 是 OpenMetrics 最重的新特性，它把某条指标样本关联到一条示例 trace，Cortex 和 Thanos 已直接支持，Prometheus Go client 有有限支持。
- 文本格式仍是必选，protobuf 在 Prometheus v2.0 里被丢弃后由 OpenMetrics 重新引入为**可选**格式。
- 迁移只有三步：给 counter 补 `_total`、发送正确的 `Content-Type`、在 scraper 侧设置 `Accept` 头做内容协商。

## 导读

这篇是 KubeCon + CloudNativeCon EU 2020 上 Richard "RichiH" Hartmann 与 Brian Brazil 那场 OpenMetrics 入门演讲的文字回顾，回答的是「OpenMetrics 到底改变了什么，我手上的 instrumentation 要不要改」。结论是它绝大部分与 Prometheus 文本格式一致，真正的行为变化集中在 `_total` 命名和时间戳单位这两处，而最值得期待的新增能力是 exemplar 把指标和链路打通。读完你能判断自己的指标端点是否已经算 OpenMetrics、迁移要动哪几行代码，以及为什么「有人说 OpenMetrics 其实指的是 Prometheus 文本格式」这句警告值得记住。

---

在 Prometheus 之前，最接近指标领域通用标准的其实是 SNMP（Simple Network Management Protocol）——收集与组织信息、监控网络的互联网标准协议。SNMP 的核心是 ASN1，它缺少现代设计，那些过去说得通的取舍放在今天就不太合适了。除此之外，很多既有协议既啰嗦又慢，还都是私有的、极难实现，或者三者兼有。

Prometheus 改变了这一切。而现在，OpenMetrics 这个致力于确定指标暴露标准的工作组（受 [Prometheus exposition format](https://prometheus.io/docs/instrumenting/exposition_formats/) 影响）正把这个生态再往前推一步。

8 月 20 日，在 [KubeCon + CloudNativeCon EU](https://events.linuxfoundation.org/kubecon--cloudnativecon-europe/register/) 上，Grafana Labs 社区总监、OpenMetrics 创始人 [Richard "RichiH" Hartmann](https://grafana.com/author/richih/?pg=kubecon-cloudnativecon-eu-recap-what-you-need-to-know-about-openmetrics&plcmt=in-text) 和 Robust Perception 的 Brian Brazil 做了一场 [OpenMetrics](https://github.com/OpenObservability/OpenMetrics) 入门，内容包括如何重写现有的 instrumentation、迁移需要做什么，以及要支持这套标准你的监控系统需要具备什么。

## [Prometheus](https://grafana.com/oss/prometheus/?pg=kubecon-cloudnativecon-eu-recap-what-you-need-to-know-about-openmetrics&plcmt=in-text) 如何改变了游戏规则

谈 OpenMetrics 就不可能不谈 Prometheus。

Prometheus 很快成了云原生指标监控领域的事实标准，从而也让它背后的 exposition format 成了事实标准。

「导出数据的这种便利引发了兼容指标端点的大爆发，」Hartmann 说，他同时也是 Grafana Labs [Prometheus](https://grafana.com/categories/prometheus/?pg=kubecon-cloudnativecon-eu-recap-what-you-need-to-know-about-openmetrics&plcmt=in-text) 团队的成员。「我们有成千上万个 exporter 和集成，都是人们为了让自己的东西进到 Prometheus 里而自己写的。」

标准 exporter 和库同样让接入变得容易。「我们甚至更进一步，做了一个标准 exporter 脚手架，你可以用它写自己的 exporter，而不用操心 HTTP 端点怎么写，」Hartmann 说。「它就是那么简单、那么强大。」

访问和处理数据也是一样。「标签集让你能把数据铺成一个矩阵。你要按客户、按部署、按区域、按版本切片切块，它都做得很好，」Hartmann 说。

Hartmann 说层级数据模型「几乎从不贴合你的需求」，而且「基本上一旦你把它定义完，它就已经坏了」；相比之下在 Prometheus 里用标签集，「只要你有对应的标签，你总能精确地按需要访问数据」。

## OpenMetrics 的采用进展

在推一个开放标准方案时，「总免不了政治，」Hartmann 说。

「有一些厂商和项目对采用一个带着 Prometheus 名字的东西很纠结，尤其是更传统的厂商，」Hartmann 说。

但自 2018 年项目启动以来，OpenMetrics 团队认为让 Prometheus 站在实现 OpenMetrics 的最前线很重要——既能复用已安装的 Prometheus 基数来降低采用成本，也能借它的覆盖面。

这招奏效了。已有十几家大型科技公司表示有兴趣采用 OpenMetrics，比如 Google、Grafana Labs、InfluxData 和 Uber。

「有很多不同的公司参与塑造了 OpenMetrics，所以我敢说我们确实达成了一个中立的标准，」Hartmann 说。他每两周和 OpenMetrics 贡献者们开一次会，讨论项目路线图。

随着 OpenMetrics 演进，总体目标始终是拒绝「大杂烩」式做法，避免试图让 OpenMetrics 满足所有人的所有需求。

「我们想遵循 Unix 的信条——把一件事做好，所以我们确实保持了专注，」Hartmann 说。「老实说，我们对做法是有点自己的主见的，原因就是我们经验够多。」

除了 OpenMetrics 背后的这些「马拉松选手」——包括 Hartmann 和 Brazil，以及 GitLab 的 Ben Kochie 和 Chronosphere 的 Rob Skillington——Hartmann 说，「我们也有很多来自不同公司的参与者。」

总的来说，Hartmann 说，「公司内部愿意采用 OpenMetrics 的人给了我们大量承诺。」

## OpenMetrics 怎么工作

好消息是：OpenMetrics 在绝大部分上与 Prometheus 文本格式相同。

更好的消息是：「如果你在用官方的 Prometheus Python client library，那你很可能已经用了一年半的 OpenMetrics，因为参考实现就在里面，」同时也是 Prometheus 核心开发者的 Brazil 说。「总体计划是，除 Python client 之外，其他客户端库到某个时间点也会在你不察觉的情况下把你透明地迁移到 OpenMetrics。一切都照常工作。」

但最近 OpenMetrics 内部「做了些清理，去掉了些瑕疵，」Brazil 说。「也加了几个新特性。」

最大的变化之一是把「计数器名字以 `_total` 结尾」这条约定落成实现，现在它对时间序列是**强制性**的。

「如果你本来就在遵守这条约定，这次变化是无缝的，」Brazil 说。「如果没有，那么当你的客户端库切换过去时，指标名就会变。所以这事能提前做就提前做。」

举个例子，如果你有个指标叫 `cpu_seconds`，迁移之后它在 Prometheus 里就会叫 `cpu_seconds_total`。

另一个近期的变化是时间戳现在用秒。「因为我们在 Prometheus 里到处都用秒，为了一致性我们改成了这样，」Brazil 说。

其他改进与互操作能力包括：

- 转义只有一种写法，而不是两种。
- 有新的办法检测不完整的抓取（incomplete scrape）。
- 时间戳分辨率更高。「这是 Influx Data 提的需求，」Brazil 补充道。
- 支持 64 位整数值。
- 新增 `_created`，用于表示指标的创建与重置。「这是 Google 提的需求，它处理了一些边角情况，」Brazil 说。
- 对 push 和 pull 两种模式都做了考虑，「确保 OpenMetrics 对所有人都可用，」Brazil 说。
- 文本格式仍然是必选的，但「历史上 Prometheus 也有过 protobuf 格式，它在 Prometheus v2.0 里被淘汰了，」Brazil 说。所以 OpenMetrics 把 protobuf 重新引入为**可选**格式。

## OpenMetrics 里有什么新东西

OpenMetrics 引入的最大特性之一是 exemplar，它能把某些指标关联到示例 trace 上。

「指标只是监控方案的一部分。你还有日志和 trace，」Brazil 说。「exemplar 的想法是，你可以说『刚才这个请求在这个 histogram 里花了一秒，我能去链路系统里把它找出来吗？』这件事在 Cortex 和 Thanos 里已经被直接支持，将来很可能也会在 Prometheus 本体里得到支持。」

> 💡 **译注**：传统的 histogram 只有聚合后的桶计数，你看到 `p99` 突然升高，却没有任何办法回到具体那一次请求——因为聚合过程把请求身份抹掉了。exemplar 的做法是在样本旁边挂一条「引用」（trace ID、span ID 等），代价是每个桶多存一点元数据，收益是排障路径从「指标报警 → 猜可能是哪个服务 → 翻日志」缩短成「指标报警 → 直接点开那条 trace」。这也是为什么 exemplar 对存储的写入协议有要求：它必须作为 OpenMetrics 行尾附加字段传输，而不属于原来的 Prometheus 文本格式。

## OpenMetrics 与 Prometheus——以及更远处

如前所述，OpenMetrics 和 Prometheus 之间的绑定很强。Prometheus Python client 已经是 OpenMetrics 的参考实现，它在内部已经采用了 OpenMetrics 数据模型。而且自 Prometheus v2.5 起，抓取时它会优先协商 OpenMetrics。

此外，Go client 对 exemplar 有有限支持。

最后，info 和 enum 现在是一等特性。「这些是多年来为了表示字符串而出现的不同约定，」Brazil 说。「方便之处在于它能优雅降级。所以即使你在用 info 和 enum，而最终没有协商成 OpenMetrics，你照样会看到它们以 gauge 的形式呈现，和现在 Prometheus 里的样子一样。整个过程是透明的。」

因为 OpenMetrics 是开放标准，其他公司也在摄取它。「今天所有主要的指标监控厂商，无论商业还是非商业，都支持 Prometheus 文本格式，」Brazil 说。

DataDog 不仅支持摄取 OpenMetrics，还向 Python 解析器贡献了性能改进。

「OpenTelemetry 也计划把 OpenMetrics 支持为一等的传输格式，」Brazil 说。「在我们进行的一些讨论里，我们知道 OpenMetrics 和 Prometheus 总体上正在帮助塑造 OpenTelemetry。」

对于正在考虑 OpenMetrics 的人，有一条警告：「如果有人说 OpenMetrics，他很可能实际指的是 Prometheus 文本格式，」Brazil 提醒道。「遗憾的是这里确实存在混淆。」

区分两者最简单的办法就是看 `_total` 这处计数器改动。

在第一个例子里，`_total` 出现在 type 行或者实际的时间序列上。而在 OpenMetrics 里，你会看到它带有 unit（因为 unit 并不属于 Prometheus 文本格式），同时 `_total` 不再出现。

> 💡 **译注**：这句话值得展开成可验证的对照。Prometheus 文本格式里，`_total` 带在 type 行上：`# TYPE cpu_seconds_total counter`，样本行也是 `cpu_seconds_total`。OpenMetrics 把「计数器的基础名」和「样本名」分开了：`# TYPE cpu_seconds counter`、`# UNIT cpu_seconds seconds`，而样本行依然是 `cpu_seconds_total`——`_total` 只加在样本上。所以看到 `# TYPE` 行里没有 `_total`、却多了一行 `# UNIT`，基本就是 OpenMetrics。这也解释了为什么迁移只改命名约定就够：客户端库要动的是「怎么声明」，不是「怎么取数」。

还有一个 `_created` 的例子，它在结尾带 `#EOF`。有了这个标记，我们就能知道这次 exposition 不是传到一半被打断的。

## 如何迁移到 OpenMetrics

如果你对 OpenMetrics 感兴趣，记住三步就够了。

第一步，先给计数器名加上 `_total`。

「如果你现在就加上，并且做得对，你其实能自己控制什么时候完成切换。所以我们强烈建议你这么做，」Hartmann 说。（不过要说明的是，所有客户端库集成都会自动帮你处理这件事。）

对于那些在暴露数据或让别人抓取自己数据的系统，Hartmann 提醒你要确保发送正确的 Content-Type，这样 Prometheus 才能判断对方到底是 OpenMetrics 还是 Prometheus 文本格式。

最后，对于写 scraper 或 ingestor 的人，「请相应设置 Accept 头，这样你能按需要协商 Prometheus 或 OpenMetrics，」Hartmann 说。

## OpenMetrics 标准化的未来

自 2018 年以来，OpenMetrics 一直在 Prometheus 的背后运行，但它还没有真正成为行业标准。

「实现比标准走得远得多，」Hartmann 说。

不过进展还是有的。文本格式和 protobuf 的规范已经完成，但文档仍在压缩中，之后要递交 Internet Draft 走 Review for Comments（RFC）流程，再交给 IETF 批准。

「我们一开始是大约 52 页的纯规范，」Hartmann 说。「其中 16 页已经压缩掉了，还剩 36 页要走。」

标准化方面还有其他进展。

现在有官方的解析器合规测试套件。「它基于 Python client library，你现在就可以用它做合规测试，为正式落地做好准备，」Hartmann 说。

除了在所有官方 Prometheus 客户端库里支持 OpenMetrics 之外，Hartmann 说 exemplar 支持已经在一个分支上，等着进 Prometheus 主线。最后，M3DB、Grafana 和 Loki 这样的下游项目都能用上这些新元数据。

Hartmann 在演讲结尾对这项工作终于修成正果表示乐观——不只是作为 Prometheus 背后的东西，而是他看到的横跨更大生态的 OpenMetrics。

「一直以来的顺序都是指标、日志、trace，」Hartmann 说。「OpenMetrics 在标准化 Prometheus 所做的事。Loki 是 Prometheus 的必然结果。我很期待接下来会发生什么，以及 exemplar 能带来什么样的规模。」

*在 Grafana Labs 社区里了解更多 [Prometheus](https://grafana.com/categories/prometheus/?pg=kubecon-cloudnativecon-eu-recap-what-you-need-to-know-about-openmetrics&plcmt=in-text) 相关内容，并了解 Grafana Labs 在 [KubeCon + CloudNativeCon EU](https://grafana.com/blog/2020/08/14/kubecon--cloudnativecon-preview-grafana-labs-team-members-talk-about-prometheus-cortex-and-openmetrics/?pg=kubecon-cloudnativecon-eu-recap-what-you-need-to-know-about-openmetrics&plcmt=in-text) 上的所有演讲。*

*如果你想和 Prometheus、Cortex、Loki 以及我们的其他项目一起工作，何不看看 Grafana Labs 的[开放职位](https://grafana.com/about/careers/?pg=kubecon-cloudnativecon-eu-recap-what-you-need-to-know-about-openmetrics&plcmt=in-text)？*

---

![同一条 counter 在两种格式下的声明差异：Prometheus 文本格式把 `_total` 写进 `# TYPE` 行，OpenMetrics 的 `# TYPE` 用基础名并新增 `# UNIT`，样本行仍是 `_total`，结尾多一个 `#EOF`。](/images/posts/grafana/490-kubecon-cloudnativecon-eu-recap-what-you-need-to-know-about-openmetrics/01-format-compare.svg)

## 总结

- **OpenMetrics 不是新协议，而是 Prometheus 文本格式的标准化收口**：绝大多数指标端点已经「算」OpenMetrics，真正的行为差异只有 `_total` 命名约定与时间戳单位两处。
- **`_total` 是唯一可能打断现有面板的改动**：如果指标名从 `cpu_seconds` 变成 `cpu_seconds_total`，所有写死旧名字的查询、告警、recording rule 都会失效，所以官方建议自己先把名字改好以掌握切换时机。
- **迁移成本几乎都落在「声明」而非「取数」上**：暴露端补 `Content-Type`、抓取端设 `Accept`，双方做内容协商；文本格式仍是必选，protobuf 只是可选加项。
- **exemplar 是这次标准里真正改变排查路径的东西**：它把指标样本与 trace 关联起来，也是后续 Cortex、Thanos、Loki 这类下游项目能用上新元数据的前提。
- **别被名字混淆骗了**：说「我们用 OpenMetrics」的团队，很可能只是在用 Prometheus 文本格式；看 `# TYPE` 行有没有 `_total`、有没有 `# UNIT` 和 `#EOF` 就能分辨。
- 一句话：2020 年的 OpenMetrics 是「实现跑在标准前面」的典型——数据面已经在用，纸面标准还在从 52 页压到 RFC。
