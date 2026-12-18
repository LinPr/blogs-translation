# SevOne 如何为 Grafana 数据源实现实时流式推送

> 原文标题：How SevOne Is Live Streaming Grafana Data Sources
> 原文链接：https://grafana.com/blog/how-sevone-is-live-streaming-grafana-data-sources/
> 发布日期：2019-04-24

---

## 核心要点

- SevOne 用 Grafana 做自监控起家，随后给自家数据源实现了亚秒级实时推送：把原本返回的数据结构包进 RxJS observable 即可，不需要 fork Grafana。
- 默认 Grafana 刷新定时器最小是 1 秒或 5 秒；100 毫秒频率的数据在 1–2 秒的轮询里会被压成约 30,000 个点一次性过网，egress 成本与用户带宽都扛不住。
- 实现只需要两步：用支持不关闭 HTTP 连接的 fetch API 监听新数据，再喂进 RxJS observable；前提是数据源自己维护连接生命周期。
- 代价同样明确：panel 永远加载不完，缩放等图表交互失效；按 10 个指标/秒无节流重绘，约每 100 毫秒就要重绘一次，容易把浏览器拖死。
- 适用场景是「大段空窗 + 突发密集数据」的 IoT、以及要求最快可见的应急服务；示例代码在 seanlaff/simple-streaming-datasource。

## 导读

这篇记录了一个具体工程问题的解法：当数据本身是 100 毫秒级、且点数量巨大时，Grafana 的「定时轮询 + 整块返回」模型就变成了瓶颈。SevOne 的答案是绕过轮询，让数据源返回一个永不 complete 的 observable，从而复用 Grafana 已有的渲染管线实现流式更新。读完你能拿到实现路径（两个步骤）、知道它为什么「官方没怎么文档化」，也能看清四个必须自己兜住的副作用——尤其是重绘节流，这是最容易把浏览器搞崩的地方。

---

[SevOne](https://www.sevone.com/) 是一家在网络监控领域做了 14 年的公司。去年它开始用 Grafana 做自监控，因为当时组织里没几个前端工程师。

「我们一下子就爱上了它，」SevOne 的技术负责人 Sean Lafferty 在他那场[GrafanaCon 演讲](https://www.youtube.com/watch?v=PfGprOffOxk&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr&index=32&t=11s)中说，那场演讲讲的正是这家公司如何为 Grafana 数据源做实时流式推送。

这家公司的旗舰产品是一台架装式的物理设备，负责采集 SNMP、Netflow 等数据，监控着世界上一些最大的网络，客户包括运营商、电信公司和金融机构。SevOne 还即将发布一款新的 SaaS 监控产品，团队从零开始构建它，目标是「解决超大型 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-sevone-is-live-streaming-grafana-data-sources&plcmt=in-text) 部署上的一堆痛点」，Lafferty 说。

## 极高频率的数据

这要求能够流式传输极高频率、极高基数（high-cardinality）的遥测数据。「在把这个东西建起来的过程中，我们意识到需要一种好的方式来体现这类高频数据的价值，」他说。

「我们越来越依赖 Grafana，但发现想拿到『亚秒级实时数据』那种惊艳效果是有麻烦的，因为 Grafana 的定时器是 1 秒或 5 秒，」Lafferty 说。「我们开始把 Grafana 里的定时器越调越低，想让数据渲染得越来越快。这个体验并不好，而且我们还开始遇到别的问题：如果你有 100 毫秒频率的数据，那每过一秒、两秒，就会有大约 30,000 个点过网。这可不妙，因为出口流量（egress）是要花钱的，用户也得把这些数据从自己网络上拉过去。」

## 需要真正的流式推送

「我们开始问自己：让 Grafana 把这些数据实时推给我们，能有多难？能不能在我们自己的数据源里做？是不是得 fork Grafana？他们会不会愿意把这个特性收进上游？」Lafferty 说。

做了一些调研之后，团队发现解法其实相对简单。「这件事在 Grafana 里没什么文档，我甚至不确定它算不算被官方支持，」Lafferty 说，「但你平时作为数据源返回的那个数据结构，可以把它包进一个 RxJS observable 对象里。」

这个特性之所以存在于 Grafana 代码库中，源于早前围绕 web socket 的一些实验。基本做法是：

1. 把你的数据放进 observable 对象，并使用一个支持「不关闭 HTTP 连接」的 http 库（例如 fetch API）来持续监听新数据。
2. 把数据喂进那个 RxJS observable。这样你作为数据源就能实现实时流式推送，而完全不需要对 Grafana 核心做任何改动。

「过网的数据量太大了，而我们不必退回去做数据缓冲，」Lafferty 说。「这对我们来说是救命稻草——我们要建的这个产品得能处理每秒数百万个数据点，而我们需要对消息队列的表现、以及 ingestion pod 之类东西的扩缩容有极其细粒度的洞察。」

下图示意这条链路的三个角色与两个方向：查询请求往右走，数据块沿同一条 HTTP 长连接往左回，中间那一层负责把「流」翻译成 Grafana 认识的 observable。

```
     Grafana panel                  数据源插件                  后端流式接口
  ┌──────────────────┐         ┌──────────────────┐         ┌──────────────────┐
  │    发起 query    │────────▶│   query() 返回   │────────▶│   HTTP 长连接    │
  │                  │         │ RxJS Observable  │◀────────│  持续推送 chunk  │
  │   收到一批数据   │◀────────│  每次 push 触发  │         │                  │
  │  → 触发面板重绘  │         │ 不调用 complete  │         │                  │
  └──────────────────┘         └──────────────────┘         └──────────────────┘
```

关键点是：Grafana 认为「查询」是一次会结束的调用，而这里它永远不结束。面板每收到一次 `next()` 就重绘一次，定时器因此被彻底绕过——数据到达的速度就是界面的刷新速度，节流必须由数据源自己负责。

## 使用场景与注意事项

Lafferty 指出了这个特性的其他可能用法：有些 IoT 服务会有大段完全没有数据的时间，随后又涌来大量超细粒度的密集数据；应急服务则需要尽可能快地看到这些数据。

但在那之前，他说还有几处需要改进：

1. panel 永远加载不完，因为数据一直在进来，所以缩放之类的很多图表交互都失效了。
2. 「很容易把浏览器搞死，」他说。「一旦用上亚秒级数据，就像一门大炮对着自己的脚。」举例来说，如果你每次指标到达就重绘，而指标以每秒 10 个的速度进来，他指出，那你可能每 100 毫秒就要重绘一次。重绘需要做缓冲。
3. 打开着的流的生命周期很难控制，因为 panel 永远渲染不完。
4. 如果同一个 panel 上同时有实时数据和非实时数据，用户体验会很混乱。

尽管如此，Lafferty 说 SevOne 团队对继续打磨这个特性感到很兴奋。如果你有兴趣试试，可以看看 Lafferty 的[示例代码](https://github.com/seanlaff/simple-streaming-datasource)。

> 💡 **译注**：为什么「返回一个 observable」就能生效？因为 Grafana 的数据源接口在类型上就把 `query()` 的返回值定义成 `Observable<DataQueryResponse>` 而非 Promise，本身是为「一次请求可能分多批返回」准备的（早期 web socket 实验留下的口子）。数据源只要不调用 `complete()`，Grafana 就持续订阅，每来一批数据就更新一次 panel——既不用改核心，也不需要新协议。代价也来自同一处设计：Grafana 的加载态、取消、面板销毁都建立在「查询会结束」的假设上，所以流的生命周期、重绘节流这些边界只能由数据源自己兜。

想了解 [GrafanaCon 2019](https://grafana.com/blog/2019/03/19/grafanacon-l.a.-recap-grafana-6.0-lgtm-and-more/?utm_source=blog&utm_campaign=timeshift_82&pg=how-sevone-is-live-streaming-grafana-data-sources&plcmt=in-text) 的更多内容，可以在 [YouTube](https://www.youtube.com/watch?v=EsU8558QQIw&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr) 上观看全部演讲。

## 总结

- 解法是「复用」而不是「改造」：Grafana 的数据源接口本来返回 Observable，不 complete 就能持续推数，因此无需 fork 核心、也无需换协议。
- 触发条件是成本而非性能见解：100 毫秒数据在 1–2 秒轮询下会变成约 30,000 点/次过网，egress 与用户带宽都付不起。
- 代价集中在交互与资源上：panel 永不结束加载、缩放失效、流的生命周期无人托管、同 panel 混用实时与非实时数据会让用户困惑。
- 最容易踩的坑是无节流重绘——10 指标/秒意味着约每 100 毫秒一次全量重绘，「像大炮对着自己的脚」，重绘必须缓冲。
- 这条路径适合高频、突发、要求最快可见的数据；低频指标继续用默认轮询更划算。
