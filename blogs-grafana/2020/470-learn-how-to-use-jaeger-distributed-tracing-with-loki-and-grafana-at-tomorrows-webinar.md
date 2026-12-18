# 明天这场 webinar：学会把 Jaeger 分布式追踪与 Loki、Grafana 一起用

> 原文标题：Learn how to use Jaeger distributed tracing with Loki and Grafana at tomorrow’s webinar
> 原文链接：https://grafana.com/blog/learn-how-to-use-jaeger-distributed-tracing-with-loki-and-grafana-at-tomorrows-webinar/
> 发布日期：2020-08-06

---

## 核心要点

- Grafana Labs 高级后端开发 Joe Elliott 主讲的入门 webinar「Introduction to distributed tracing」，时间是 2020 年 8 月 6 日 9:30 AM PT（16:30 UTC），可注册看直播或事后点播。
- 内容分三块：追踪能回答什么问题、常见的开源追踪选型、以及部署 Jaeger 的基础知识。
- Demo 路径是完整的闭环：给一个简单应用做 tracing 插桩 → 把 trace 送到 Jaeger 后端 → 在 Loki 里做一次典型搜索 → 从日志跳取 Jaeger 里的 trace → 在 Grafana 中查看。
- 这场分享的隐含前提是「日志与链路要能互相跳转」，否则拿到一条慢请求的日志也无法定位它走了哪些服务。

## 导读

这是一篇 webinar 预告，回答的是「分布式追踪该从哪学起」。作者给出的路径很具体：先讲追踪能答什么问题、开源方案有哪些，再落到 Jaeger 的部署，最后用一个从 Loki 日志跳到 Jaeger trace、再在 Grafana 里看的完整 demo 收尾。读完你会知道这场分享的组织逻辑，也能据此判断自己团队该补的是插桩、后端还是查询侧的关联。

---

对分布式追踪感兴趣？希望你能参加明天这场入门 webinar，主讲人是 [Grafana Labs 高级后端开发 Joe Elliott](https://grafana.com/author/joe/?pg=learn-how-to-use-jaeger-distributed-tracing-with-loki-and-grafana-at-tomorrows-webinar&plcmt=in-text)。现在可以注册参加直播，也可以注册后另外收取点播回放的链接。

## [分布式追踪入门](https://grafana.com/go/introduction-to-distributed-tracing/?pg=blog&plcmt=body-txt&cta=tracing-webinar)

**8 月 6 日 9:30 AM PT / 12:30 PM ET / 18:30 CET / 16:30 UTC 直播**

在这场 webinar 中，Joe 会讲清追踪（tracing）是什么、它能回答哪些问题，介绍常见的开源追踪方案，以及部署 [Jaeger 这个流行的追踪系统](https://github.com/jaegertracing/jaeger)的基础知识。在 demo 环节，他会拿一个简单应用做例子，为它加上追踪插桩，再把这些 trace 送到 Jaeger 后端。之后他会执行一次典型的 Loki 搜索，从 Jaeger 取回对应的 trace，并在 Grafana 中查看这条 trace。

> 💡 **译注**：这个 demo 的顺序值得注意——它是先「从日志找到线索」再「跳到 trace」，而不是反过来。原因是排障的真实起点通常是某条报错日志或某个异常时间点，此时你手上只有一个 request id 或时间窗；把 Loki 的搜索结果直接联动到 Jaeger 的 trace，等于把「日志里的一句话」变成「一次请求的完整调用链」。这种日志与链路的双向跳转需要在日志里注入 trace id（或反过来在 span 上记录日志字段），是这类集成能否真正省时间的关键，也是 demo 里最容易被忽略的一步。

[在这里注册「Introduction to distributed tracing」webinar](https://grafana.com/go/introduction-to-distributed-tracing/?pg=blog&plcmt=body-txt&cta=tracing-webinar)。

## 总结

- **入门路径是「问题 → 选型 → 部署 → 演示」**：先确认追踪能回答什么（延迟归因、跨服务依赖、错误传播），再谈工具，避免为了装 Jaeger 而装 Jaeger。
- **Jaeger 在这套组合里只负责存与查 trace**：日志归 Loki，可视化归 Grafana，三者靠数据源与跳转关系串起来，缺一环 demo 就走不通。
- **日志到 trace 的跳转需要预先埋好关联字段**：如果日志里没有 trace id，Loki 搜出来的结果只能靠时间戳猜，联动就形同虚设。
- **直播时间有多个时区口径**：9:30 AM PT 对应 16:30 UTC、18:30 CET，跨时区报名时以 UTC 换算为准。
- 一句话：追踪入门的门槛不在装 Jaeger，而在把日志、trace、视图三者的关联关系设计对。
