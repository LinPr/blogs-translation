# Loki 新特性：不再因时间戳乱序而丢日志

> 原文标题：Avoid dropped logs due to out-of-order timestamps with a new Loki feature
> 原文链接：https://grafana.com/blog/avoid-dropped-logs-due-to-out-of-order-timestamps-with-a-new-loki-feature/
> 发布日期：2021-09-17

---

## 核心要点

- Loki v2.4 取消「同一 stream 内日志必须按时间戳递增到达」的硬性约束，开启配置后即可接受乱序写入，性能代价可忽略。
- 之前违反顺序要求的日志行会被**直接丢弃**，这是 Loki 社区呼声最高的特性需求之一（issue #1544）。
- 约束可按整个 Loki 集群开启，也可按 tenant（租户）粒度开启；还有一个可配置的时间窗口，用来限定「能旧到多久」的乱序日志仍然被接受。
- Grafana Cloud 已经默认接受乱序写入，且窗口为**最近 1 小时**，可立即试用。
- 最容易被这条约束伤到的场景是 Lambda 这类短生命周期、高并发的作业，以及「多个 agent 扇入聚合器」的采集管线。
- 取消约束不等于放弃优化：已按序到达的数据仍会走原有优化路径。

## 导读

这篇短文宣布 Loki v2.4 的一件事：日志到达顺序不再必须严格递增。原因是 Loki 按 stream 维护「已见过的最大时间戳」，比它更旧的行会被直接丢掉——当 Promtail 独占一个应用的日志文件时这没什么问题，但一旦出现多个实例、重试、Lambda 或「采集器扇入聚合器」的结构，乱序几乎不可避免，日志就这样静默消失了。v2.4 用几行配置把这条约束放开，并给出一个时间窗口来控制能接受到多旧的日志。读完你能判断自己的采集链路是否踩在这个坑上，以及该在集群级还是租户级打开这个开关。

---

*这篇博文与高级技术写作 Karen Miller 合作完成。*

因时间戳乱序而丢日志这件事可以成为过去了！允许乱序写入一直是 [Loki](https://grafana.com/oss/loki/?pg=avoid-dropped-logs-due-to-out-of-order-timestamps-with-a-new-loki-feature&plcmt=in-text) [呼声最高的特性](https://github.com/grafana/loki/issues/1544)之一，我们很高兴地宣布：在即将发布的 v2.4 里，日志行必须按时间戳顺序到达的要求将被取消。只需一点简单配置，就能为 Loki v2.4 打开乱序写入。如果你在用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=avoid-dropped-logs-due-to-out-of-order-timestamps-with-a-new-loki-feature&plcmt=in-text)——我们这个把指标、日志、链路和看板集成在一起的托管平台——那么乱序写入已经被接受了。

## 这条限制及其影响

从 Loki 作为一个内存高效的日志聚合工具诞生之初，它就要求同一个 stream 内的日志条目按时间顺序到达。违反顺序要求写入 Loki 的日志条目会被丢弃。

1. timestamp=“10/02/2021 07:00:06 -0700” app=“widget”, env=“prod”, cluster=“eu-west2”
2. timestamp=“10/02/2021 07:00:08 -0700” app=“widget”, env=“prod”, cluster=“eu-west2”
3. timestamp=“10/02/2021 07:00:05 -0700” app=“widget”, env=“prod”, cluster=“eu-west2”
4. timestamp=“10/02/2021 07:00:10 -0700” app=“widget”, env=“prod”, cluster=“eu-west2”

如果这几行日志按上列表的顺序到达，那么第三条（也就是高亮那一条）就是乱序的——它的时间戳比第二条早了三秒。Loki 会丢掉这条乱序日志。

当 Promtail 是那个跟踪单个独立应用日志的 agent 时，要求日志按序到达并没那么糟。但如果你引入了同一个应用的多个实例，或者让系统复杂一些，这些乱序的日志行就成了问题。

下面是一些会出问题的部署方式：

- Promtail 之外的 agent 可能不会考虑顺序约束。
- 在高负载系统里，或者配置了重试的系统里，数据稍微乱序发送是很常见的。可能只差几秒，但日志行依然会乱序到达。
- 除了设计得极其小心的处理管线之外，在一组源采集器扇入（fan in）到日志聚合器或处理器的场景里，数据常常是稍微乱序发送的。
- Lambda（短生命周期作业）是另一个很好的例子。它们寿命短、并发高，很难在一条顺序约束下工作。实现方案只能左右为难：要么加上会让索引膨胀的标签，要么精心构造一套 Promtail agent，要么承担日志丢失的后果。我写过[一篇博文详细说明这些问题与解法](https://grafana.com/blog/2020/09/16/how-were-making-it-easier-to-use-the-loki-logging-system-with-aws-lambda-and-other-short-lived-services/?pg=avoid-dropped-logs-due-to-out-of-order-timestamps-with-a-new-loki-feature&plcmt=in-text)。

> 💡 **译注**：为什么这个约束偏偏是 Loki 的痛点？因为 Loki 的索引是按 stream 的标签做的，日志本体按时间顺序追加进 chunk 并压缩存储；一条比 chunk 内「最大时间戳」更旧的行，如果硬塞进去就要重排、重压已经封好的块，代价很高——所以早期版本选择直接丢弃。而「必须有序」这个前提只有在你完全掌控采集端（单实例 + Promtail 顺序 tail 文件）时才成立。一旦采集端变成多副本、重试、扇入聚合，顺序就无从保证，丢掉的是最不该丢的排障日志。v2.4 的做法是把代价显式化：允许乱序，但用一个时间窗口限制「乱」到什么程度，超出窗口仍然拒绝。

## 配置乱序写入

在 Loki v2.4 中，你可以用简单的配置解除顺序限制。Loki 会以可忽略的性能代价接受无序数据，并在可能的地方继续对已排好序的数据应用优化。

你可以在[文档中找到配置细节](https://grafana.com/docs/loki/next/configuration/?pg=avoid-dropped-logs-due-to-out-of-order-timestamps-with-a-new-loki-feature&plcmt=in-text#accept-out-of-order-writes)。这条限制可以为整个 Loki 集群解除，也可以按 tenant 逐个解除。还有一个可配置的时间窗口，用来定义一条乱序日志行距当前时间多远以内仍然会被接受。

下图是 Loki 写入路径上的排序检查发生的位置：

![distributor 只按 stream 分片转发，排序判断发生在 ingester：比该 stream 已见过的最大时间戳更旧的行被拒收，这正是 v2.4 放开的那一步。](/images/posts/grafana/746-avoid-dropped-logs-due-to-out-of-order-timestamps-with-a-new-loki-feature/01-write-path.svg)

下面这张图对比了开关前后的行为差异：

![乱序写入开关前后的对比：约束被取消，但时间窗口仍在兜底，且已有序的数据继续走原有优化路径。](/images/posts/grafana/746-avoid-dropped-logs-due-to-out-of-order-timestamps-with-a-new-loki-feature/02-ordering-compare.svg)

如需更详细的信息，请阅读[设计文档](https://grafana.com/docs/loki/latest/design-documents/2021-01-ordering-constraint-removal/?pg=avoid-dropped-logs-due-to-out-of-order-timestamps-with-a-new-loki-feature&plcmt=in-text)。

## 现在就试试！

现在你就可以在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=avoid-dropped-logs-due-to-out-of-order-timestamps-with-a-new-loki-feature&plcmt=in-text) 里试用这个功能：最多 1 小时以前的乱序写入都会被接受。我们提供覆盖各种使用场景的免费与付费 Grafana Cloud 套餐——[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

---

## 总结

- 丢日志的根因不是「Loki 不想要旧数据」，而是它的存储布局假设了追加有序：乱序插入需要重排、重压已封好的 chunk。理解这一点，才能理解为什么解法是「可配置窗口」而不是「无条件接受」。
- v2.4 的开关有两个维度：作用范围（整个集群 or 单个 tenant）和时间窗口（能接受多旧的乱序行）。两者要一起考虑——窗口开得越大，chunk 的乱序容忍成本越高。
- 最该检查自己是否踩坑的，是用了 Lambda、多副本采集、重试机制，或者「采集器扇入聚合器」这类拓扑的团队；单实例 Promtail tail 文件的场景基本无感。
- Grafana Cloud 用户已经不用处理这个问题：1 小时内的乱序写入默认接受。
- 官方强调的一点值得记住：放开约束不等于放弃优化，有序数据仍走原来的快路径——所以不必担心「为了容忍乱序，所有写入都变慢」。
- 一句话：这次改动把「静默丢日志」变成了「由你定义可接受的乱序范围」。
