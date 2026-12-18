# Grafana 界面的未来

> 原文标题：The Future of Grafana’s UI
> 原文链接：https://grafana.com/blog/the-future-of-grafanas-ui/
> 发布日期：2019-09-12

---

## 核心要点

- Grafana 的目标被定义为「让人对自己负责的可观测性基础设施有掌控感」，典型路径是：告警 → dashboard → ad hoc 查询 → 日志聚合或分布式追踪定位根因。
- dashboard 被当作**不可变（immutable）**的产物对待：它是某个人为某个具体问题设计的解决方案，改动应当有明确理由、并且是永久的。
- 截至 2019 年，Grafana 已打通「三大支柱」中的两个——metrics 与 logs：靠 data links、Explore 的双栏视图，以及在 PromQL 与 LogQL 之间延续标签集来保住查询上下文。
- 下一步的设想是**跨信号预判**：给定一个 selector，先查这个时间窗里到底有没有日志或链路数据，再用 histogram 或颜色把量级与错误簇标出来，省掉「盲查一遍才发现没数据」。
- exemplar 与 modal 下钻要解决的是同一个问题——从 heatmap 的某个 bucket 直接落到具体那次请求，再从这次请求落到日志，让指标异常有一条走到底的路径。
- 长期方向是把 Grafana 变成排障用的 IDE：Explore 从固定两栏升级为可命名、可保存的标签页，dashboard 支持注释，把一次事故的处理过程沉淀成团队可复用的页面。

## 导读

这是一篇 2019 年 9 月围绕 Grafana UI 演进方向的产品访谈，采访对象是 Grafana Labs 用户体验总监 David Kaltschmidt。它回答的问题是：当指标、日志、链路分属不同后端时，一个统一的界面应该怎样把它们「连起来」，而不是只做并排展示。文中给出的具体机制有三类——用 data links 和 Explore 保住查询上下文、用 exemplar 从聚合数据点回跳到单次请求、用标签页与注释把一次排障过程变成可保存的工作区。读完之后你能理解后来这些年 Grafana 里「metrics → logs → traces 一键下钻」的设计动机，也能判断哪些能力是当年已经落地的、哪些还只是设想。需要提醒的是，文中说法都是当时的规划，作者自己也强调「这些目前只是想法」。

---

[Grafana](https://grafana.com/grafana?pg=the-future-of-grafanas-ui&plcmt=in-text) 的目标一直是帮人对自己负责的可观测性基础设施保持掌控感。用户往往是带着一条告警进来的：告警把他带到一块 [dashboard](https://grafana.com/grafana/dashboards?pg=the-future-of-grafanas-ui&plcmt=in-text)；他在上面做 ad hoc 查询；然后再用日志聚合或分布式追踪，找到能解决这次事件或问题的修复方案。

Grafana Labs 用户体验总监 David Kaltschmidt 说：「我们假设 Grafana dashboard 是某个人为了某个目的、为解决某个问题而设计的。他们把 dashboard 当作『看清楚某个问题域』的解决方案，这意味着这些 dashboard 通常被当作不可变的。如果有人改了它，那是有理由的，而且这个改动是永久的、是为了大家好。」

Kaltschmidt 说，随着 Grafana 演进，我们希望守住自己的[使命](https://grafana.com/about/mission/?pg=the-future-of-grafanas-ui&plcmt=in-text)——用一个界面把可观测性基础设施里的日志、指标和链路串起来。「我们正在研究各种办法，让这些元素都更容易访问、彼此连接得更紧密。」

下面看看 Grafana Labs 现在正在怎么做，以及我们如何为未来梳理各种可能性。

## Grafana 今天

[可观测性三大支柱](https://grafana.com/blog/2019/05/27/grafana-labs-at-kubecon-what-is-the-future-of-observability/?pg=the-future-of-grafanas-ui&plcmt=in-text)中，人们已经可以在 Grafana 内部穿行于其中两个——日志和指标。「挑战在于，随着数据越堆越大，我们必须给用户更强的能力去排除掉他们不需要的信息，同时保留那些能帮助他们提升排障效率的必要上下文」，Kaltschmidt 说。

举个例子：大多数人只有一个 Grafana，但取决于公司规模，背后可能有多个指标数据源。

「在 Grafana Labs，我们有一堆日志源和两三个指标数据源。早期采用我们的客户情况类似」，Kaltschmidt 说。「再往后是我们的大客户，他们可能用 Grafana 做绘图、用 Splunk 做日志——这正好落在 Grafana [可插拔](https://grafana.com/grafana/plugins?pg=the-future-of-grafanas-ui&plcmt=in-text)的叙事里——用 Metrictank 做指标系统。他们甚至可能有一套自研的工单系统，配一个自定义插件。」

借助 [Grafana 6.3](https://grafana.com/blog/2019/08/06/grafana-v6.3-released/?pg=the-future-of-grafanas-ui&plcmt=in-text) 提供的一些特性，「我们已经能帮用户优化这些个性化的系统与多数据源的组合」，Kaltschmidt 说。

![幻灯片：Grafana 6.3 时代多数据源并存的使用场景](https://a-us.storyblok.com/f/1022730/eb8d27954b/lgtm_ux_slide5.png)

其中一个特性是 [data links](https://grafana.com/blog/2019/08/27/new-in-grafana-6.3-easy-to-use-data-links/?pg=the-future-of-grafanas-ui&plcmt=in-text)：你可以把它配成从 dashboard 数据点的悬停菜单里跳出去，并且能拿到该点的数据、所属 time series、x 值与 y 值，从而动态生成跳转目标。「这些链接可以从一个系统跳到另一个系统」，Kaltschmidt 说。

另一项「把不同系统[拼起来](https://grafana.com/blog/2019/08/14/new-in-grafana-v6.3-introducing-lokis-log-row-context-viewer/?pg=the-future-of-grafanas-ui&plcmt=in-text)」的能力是 [Explore](https://grafana.com/docs/features/explore/?pg=the-future-of-grafanas-ui&plcmt=in-text)。你可以在左边放一个数据源、右边放另一个，而且「两者可以不同」，Kaltschmidt 解释道。「你可以指标配指标，也可以指标配日志。」

我们还有一套逻辑来在切换数据源时[保留查询上下文](https://grafana.com/blog/2019/06/27/how-to-mix-metrics-and-logs-with-grafana-and-influx/?pg=the-future-of-grafanas-ui&plcmt=in-text)。一个例子是 PromQL 与 LogQL 之间的查询语言翻译：保留标签集，这样你就能拿到「刚才看的那些指标」对应的日志。

## 把更多数据混进 Grafana

Kaltschmidt 说，下一个挑战是：「我们怎么在现有基础上加一些新能力，把日志、链路和指标推得更近？」

![幻灯片：在同一个界面里混用多种数据](https://a-us.storyblok.com/f/1022730/9bc9bed5a6/lgtm_ux_slide8.png)

Grafana 正在探索的一个方向是更聪明的 dashboard 建议。「比如，我觉得按时间顺序推荐『人们看完这块 dashboard 通常接着开哪一块』会是个有意思的主意」，Kaltschmidt 说。「目标是把内部的分析数据收集起来并提供出来，帮你在那套反复出现的调试流程里走得更顺。」

「我们也可以做一件事：允许一个查询的结果与另一个查询的结果组合」，Kaltschmidt 说。他指出这在 PromQL 里已经存在，Grafana 也提供了指标与日志的组合。「但不是每种查询语言都允许你这么干。所以如果你想混用不同来源的数据，也许可以在 Grafana 这一侧做，让用户对数据有更强的掌控。」

![幻灯片：跨查询、跨数据源的组合](https://a-us.storyblok.com/f/1022730/435deff1a6/lgtm_ux_slide10.png)

真正的圣杯仍然是把几个支柱拱起来——尤其是要告诉用户「这条 time series 是有日志的」。一种做法是给用户能力去发起一个查询，判断哪些日志数据源是已配置的。如果某个 selector 有对应日志，就把用户带到日志服务，免去猜着查的过程。

「我们甚至可以再往前一步，直接准备好一个 histogram，让我们知道有多少日志数据可用」，Kaltschmidt 说。「你可能已经能看到一些尖峰，或者靠颜色看出那里有一簇错误。然后你就能更好地预选时间范围，让日志和指标同步起来。」

对链路也可以这么做。「给定某个 label set 或 tag set 的指标和链路，我们可以向链路服务发起查询，让我们知道这次事件相关的链路是否可用」，Kaltschmidt 说。

![幻灯片：在指标视图里叠加链路信息](https://a-us.storyblok.com/f/1022730/297f516294/lgtm_ux_slide13.png)

这些信息随后可以被叠加进来，而且「与其放一个 histogram，不如更多利用一条 trace 上的整体属性」，Kaltschmidt 说。「比如我们可以把 trace 的耗时画在 y 轴上，这样就能看出跟某个实例相关的那次 trace 花的时间最长。」

## Exemplars 与 Modal

![幻灯片：引入 exemplar 与 modal](https://a-us.storyblok.com/f/1022730/38db11f61a/lgtm_ux_slide14.png)

Grafana 在日志与链路之间研究的另一个整合方向，是基于日志消息里的模式。（[Elastic 与 Zipkin](https://www.elastic.co/blog/distributed-tracing-opentracing-and-elastic-apm) 之间已有类似能力。）「这意味着我们要接入那些期望识别出某种模式的日志行格式化器，并把它变成链接」，Kaltschmidt 说。「这个链接可以是内部的，跳转到 Grafana 即将推出的内部链路查看器；也可以像我前面提到的 data link 那样，跳转到你自己运行的任何服务。」

下面这个 demo 展示了 Grafana 里 heatmap 上的 exemplar 会是什么样子：exemplar 按 heatmap 中特定的 packet 区间被查询出来。这里你拥有从 bucket 到 exemplar 的直接映射。

> 💡 **译注**：为什么 exemplar 值得单独做一个 UI？因为 heatmap / histogram 本质是**聚合**——一个 bucket 只告诉你「这段时间里耗时落在 200–300ms 的请求有多少个」，聚合过程已经把「是哪一次请求」这个身份信息丢掉了。exemplar 就是在写入聚合数据的同时，额外挂一个高基数样本（通常是 traceID）到某个 bucket 上；查询时把它一起取回来，于是「这个桶里有个异常」就能直接点进「具体是哪一次请求」，而不必再去日志里靠时间戳猜。代价是需要在指标写入路径上就支持 exemplar（Prometheus 的 OpenMetrics 格式、Grafana Agent 与 OTLP 都逐步提供了支持），否则事后补不回来。

![幻灯片：heatmap 中 bucket 与 exemplar 的直接映射](https://a-us.storyblok.com/f/1022730/06eae57e52/lgtm_ux_slide15.png)

Kaltschmidt 说，快速查看这些数据的一个想法是引入 modal，在 Grafana 内部把一条 trace 拉起来，让用户继续往里钻。

「这个 modal 还可以扩展，让它顺便去找日志。这样你先拿到指标数据、再拿到链路，然后从那里跳到日志」，他说。

![幻灯片：用 modal 层层下钻](https://a-us.storyblok.com/f/1022730/5fb0011b6d/lgtm_ux_slide17.png)

对日志来说几乎是一样的，因为某些 label 本来就是链路的一部分。「那里的主要想法是加一套逻辑，基于这组 label 去检查日志是否可用」，Kaltschmidt 说。

然后一旦你点了「view logs」，又一个 modal 叠在那个 modal 上面。「于是你满屏都是 modal，但你现在有了完整画面」，Kaltschmidt 说。我们还在试验，像 IDE 那样的标签页视图会不会带来更好的体验。

从指标到日志的这条路径，可以画成一条单向链路：

![跨信号下钻的关键是每一步都能带上上一步的身份：heatmap 的 bucket 通过 exemplar 指向一次具体请求，这次请求再通过 traceID 与 label 集指向它自己的日志。](/images/posts/grafana/259-the-future-of-grafanas-ui/01-flow.svg)

## 实现标签页

Kaltschmidt 的一个主要目标是把 Grafana 变成排障用的 IDE。

一种做法是让 Explore 不仅能分屏，还能引入标签页。「目前你被限制在只能开两个 panel」，Kaltschmidt 说。「但下一步是：为什么我不能把一个标签页存下来并给它起个名字？然后你可以在左边和右边各开几个 Explore 标签页，基本就是把你想互相比较的数据源和查询都准备好。」

![幻灯片：Explore 从两栏走向可命名的标签页](https://a-us.storyblok.com/f/1022730/1f95145799/lgtm_ux_slide21.png)

![幻灯片：标签页承载的是「一组准备好的查询」](https://a-us.storyblok.com/f/1022730/4812b14c55/lgtm_ux_slide22.png)

![幻灯片：把一次排障过程中的多个视图并排放置](https://a-us.storyblok.com/f/1022730/22952603f5/lgtm_ux_slide23.png)

## 加注释

为了让 Grafana dashboard 更有「社交性」，Kaltschmidt 指出团队可以在具名标签页上实现注释，并把注释集中起来，这样任何人都能引用它们。[Jupyter Notebook](https://jupyter.org/) 提供了类似的界面，但 Grafana 可以做得更好，因为「处理完一次事故之后，如果能把我去过的所有页面、我做过的所有工作轻松导出来，并注释在一个标签页里留给团队以后用，那就太好了」，Kaltschmidt 说。

「所有这些目前都只是想法」，Kaltschmidt 说。「其中有些比另一些更激进一些。」

最后，Kaltschmidt 和整个 Grafana Labs [团队](https://grafana.com/about/team/?pg=the-future-of-grafanas-ui&plcmt=in-text)保证有一件事永远不会变。「Grafana dashboard 会一直是那块让你汇集大量数据的单一玻璃面板」，他说。「我们只是想让产品和服务继续演进，帮你把日志、链路和指标推得更近。」

## 总结

- 这篇文章的价值不在功能清单，而在**判断标准**：凡是能减少「用户盲猜哪个后端有数据」的改动，都被归入正确方向；凡是让用户离开当前上下文去另一个工具重新输查询的，都被视为待消除的摩擦。
- 「dashboard 不可变」这条假设直接决定了产品取舍：注释、标签页、建议都是从**旁边加一层**，而不是让大家去改别人的 dashboard；这解释了为什么 2019 年列出的方向里没有「协作编辑 dashboard」。
- 已经落地的部分很少：data links、Explore 分屏、PromQL↔LogQL 的标签延续；exemplar、跨信号预检、tab、注释在当时都还是 demo 与设想，读者不宜把它们当成已有功能去找。
- exemplar 是这三条路径里技术含量最高的一条，因为它要求在**写入时**就把高基数样本挂到聚合 bucket 上；等到查询时再想「还原是哪个请求」已经不可能。
- 一个当时的隐含限制值得记住：三个支柱里 traces 在 Grafana 内部还没有自己的查看器（文中说「即将推出」），所以跨信号下钻的最后一步往往还是要跳出 Grafana 到 Jaeger 一类的系统。
