# Kubernetes 1.29 中的上下文日志：更高效的排障与更丰富的日志

> 原文标题：Contextual logging in Kubernetes 1.29: Better troubleshooting and enhanced logging
> 原文链接：https://kubernetes.io/blog/2023/12/20/contextual-logging-in-kubernetes-1-29/
> 发布日期：2023-12-20
> 原文作者：Mengjiao Liu (DaoCloud)、Patrick Ohly (Intel)

---

## 核心要点

- 上下文日志（contextual logging）是 Kubernetes 1.24 引入的 alpha 特性，在 1.29 已完成 `kube-scheduler` 与 `kube-controller-manager` 两个组件的迁移，以及若干目录的改造。
- 核心机制是「logger 由调用方传入」而非包内取全局变量：`WithValues` 追加 key/value（如 `pod`、`node`），`WithName` 追加以点号拼接的 logger 名。
- `kube-scheduler` 在 `-v3` 或更低时每调度周期只追加一次 `pod` 字段；`-v4` 起才额外追加 `node`、当前操作与插件名，避免高并发下日志本身成为瓶颈。
- 生产可用的详细度（`-v3` 及以下）实测无可测量的性能损失；调试级别下部分用例慢 28%，换来的是更易读的日志。
- 日志输出不属于 Kubernetes API 契约，每个版本都可能变化，依赖特定日志文本的下游工具需自行评估影响。

## 导读

Kubernetes 的日志长期是「全局 logger + 自由文本」，同一个调度周期里几百个 pod 的日志行相互交错，出问题时很难把属于某次操作的行挑出来。这篇文章由 Structured Logging WG 与 SIG Instrumentation 联合撰写，交代了 1.24 引入的上下文日志特性推进到 1.29 的状态：哪些组件已经完成迁移、字段是怎么一层层叠上去的、以及在什么日志详细度下会产生多少开销。如果你正在排查控制面日志、或者打算给自己的组件接上这套 API，文中关于 `-v3`/`-v4` 取舍的那一段最值得细读——它解释了「为什么不能见字段就加」。

---

本文代表 [Structured Logging Working Group](https://github.com/kubernetes/community/blob/master/wg-structured-logging/README.md) 与 [SIG Instrumentation](https://github.com/kubernetes/community/tree/master/sig-instrumentation#readme)，宣布 Kubernetes v1.24 引入的上下文日志特性现已成功迁移到两个组件（`kube-scheduler` 与 `kube-controller-manager`）以及部分目录。该特性的目标是提供更有用的日志，以便更好地排查 Kubernetes 问题，并让开发者有能力改进 Kubernetes 本身。

## 什么是上下文日志

[上下文日志](https://github.com/kubernetes/enhancements/tree/master/keps/sig-instrumentation/3077-contextual-logging)基于 [go-logr](https://github.com/go-logr/logr#a-minimal-logging-api-for-go) API。其关键思想是：库不再访问全局 logger，而是由调用方把一个 logger 实例传进来，库用它来打日志。日志实现由可执行程序决定，而不是由库决定。go-logr API 围绕结构化日志设计，支持往 logger 上附加额外信息。

由此多出了一些使用场景：

- 调用方可以往 logger 上附加额外信息：

  - [WithName](https://pkg.go.dev/github.com/go-logr/logr#Logger.WithName) 添加一个 `logger` 键，值为若干名称用点号拼接而成
  - [WithValues](https://pkg.go.dev/github.com/go-logr/logr#Logger.WithValues) 添加 key/value 对

  把这个扩展过的 logger 传进某个函数，只要该函数用它而不是用全局 logger，这些附加信息就会出现在它产生的所有日志条目里，无需修改生成日志的代码。这对高度并行的应用尤其有用：不同操作的输出相互交错，想找出属于某一次操作的所有日志行会变得很困难。

- 跑单元测试时，日志输出可以关联到当前测试。这样测试失败时，`go test` 只展示失败测试的日志输出。这些输出默认也可以更啰嗦，因为测试成功时它们根本不会显示。测试还可以并行执行而不让输出交错。

下图对比两种取用方式：

{{< figure src="/images/posts/kubernetes/563-contextual-logging-in-kubernetes-1-29/01-global-vs-contextual.svg"
    caption="差别不在输出格式，而在「谁决定日志里有哪些字段」：旧方式由打日志的包决定，新方式由调用方逐层叠加后传给下游。" >}}

上下文日志的其中一项设计决策，是允许把 logger 作为值附加到 `context.Context`。由于 logger 封装了这次调用在日志方面的全部意图，它属于 context 的*一部分*，而不仅仅是*使用* context。一个实际的好处是，许多 API 本来就有 `ctx` 参数，或者可以加一个。这还带来了额外优点，比如可以消除函数内部的 `context.TODO()` 调用。

## 如何使用

上下文日志特性从 Kubernetes v1.24 起处于 alpha 阶段，因此需要启用 `ContextualLogging` [特性门控（feature gate）](/docs/reference/command-line-tools-reference/feature-gates/)。如果你想在该特性处于 alpha 时试用，需要在 `kube-controller-manager` 和 `kube-scheduler` 上启用这个门控。

对 `kube-scheduler` 来说，除了启用 `ContextualLogging` 特性门控之外还有一点要注意：插桩还取决于日志详细度。为了避免 1.29 新增的上下文日志插桩拖慢调度器，选择在什么时候附加额外信息就很重要：

- 在 `-v3` 或更低时，每个调度周期只调用一次 `WithValues("pod")`。这能达到预期效果：该周期的所有日志消息都带上 pod 信息。等上下文日志 GA 之后，就可以从所有日志调用里删掉 `pod` 这个 key/value 对了。
- 在 `-v4` 或更高时，会产生更丰富的日志条目，`WithValues` 也会用于 node（适用时），`WithName` 则用于当前操作和插件。

下面这个例子展示了效果：

> I1113 08:43:37.029524 87144 default\_binder.go:53] "Attempting to bind pod to node" **logger="Bind.DefaultBinder"** **pod**="kube-system/coredns-69cbfb9798-ms4pq" **node**="127.0.0.1"

直接的收益是，操作名和插件名在 `logger` 里可见了。`pod` 和 `node` 在 `kube-scheduler` 代码里本来就是作为参数写在各个日志调用中的。等 `kube-scheduler` 之外的更多包（例如 client-go）也支持上下文日志后，它们在那里的日志中同样会可见。等特性 GA 之后，日志调用就可以简化，不必再重复这些值。

下图示意 logger 是如何一层层叠上去的：

{{< figure src="/images/posts/kubernetes/563-contextual-logging-in-kubernetes-1-29/02-logger-chain.svg"
    caption="调用方把 logger 放进 context 传给下游，每一层只追加自己知道的信息；最终落在 klog 的输出行里，观感取决于二进制启动时选择的实现。" >}}

在 `kube-controller-manager` 中，`WithName` 用来把用户可见的控制器名加到日志输出里，例如：

> I1113 08:43:29.284360 87141 graph\_builder.go:285] "garbage controller monitor not synced: no monitors" **logger="garbage-collector-controller"**

`logger=”garbage-collector-controller”` 是 `kube-controller-manager` 核心代码在实例化该控制器时加上的，会出现在它的所有日志条目中——至少在被它调用的代码支持上下文日志的范围内。像 client-go 这样的共享包还需要进一步改造。

## 性能影响

让一个包支持上下文日志，也就是接受调用方传入的 logger，成本很低。对 `kube-scheduler` 没有观察到任何性能影响。如前所述，添加 `WithName` 和 `WithValues` 则需要更谨慎。

在 Kubernetes 1.29 中，在生产详细度（`-v3` 或更低）下启用上下文日志没有给 `kube-scheduler` 带来可测量的减速，预计对 `kube-controller-manager` 也不会。在调试级别下，部分测试用例仍有 28% 的减速，考虑到产出的日志让调试更容易，这是可以接受的。细节见[关于将特性提升到 beta 的讨论](https://github.com/kubernetes/enhancements/pull/4219#issuecomment-1807811995)。

## 对下游用户的影响

日志输出不属于 Kubernetes API，每个版本都会定期变化——无论是开发者在改代码，还是因为正在进行结构化日志与上下文日志的转换。

如果下游用户依赖特定的日志内容，就需要了解这次改动会如何影响自己。

> 💡 **译注**：这一点常被忽视。上游把「日志不属于 API」当作免责任声明，但现实中大量运维脚本、告警规则、日志解析 pipeline 都在 grep 固定字符串。上下文日志改造的副作用不是格式变了，而是**同一行里可能多出或消失若干 key/value**——比如 `pod=` 从消息体挪进了 `WithValues`，或者某个字段只在 `-v4` 才出现。因此升级前应该先在预发环境跑一遍日志解析规则，而不是等生产环境的告警突然静默。

## 延伸阅读

- 阅读 [Contextual Logging in Kubernetes 1.24](https://www.kubernetes.dev/blog/2022/05/25/contextual-logging/) 一文。
- 阅读 [KEP-3077: contextual logging](https://github.com/kubernetes/enhancements/tree/master/keps/sig-instrumentation/3077-contextual-logging)。

## 参与其中

如果你有兴趣参与，我们始终欢迎新的贡献者加入。上下文日志为你提供了一个为 Kubernetes 开发做贡献并产生实际影响的绝佳机会。加入 [Structured Logging WG](https://github.com/kubernetes/community/tree/master/wg-structured-logging)，你就能积极参与 Kubernetes 的开发，并完成你的第一次贡献。这是了解社区、与社区互动的绝佳方式，同时也能积累宝贵经验。

我们鼓励你浏览代码仓库，熟悉正在进行的讨论和项目。这是一个协作环境，你可以在这里交换想法、提出问题，并与其他贡献者一起工作。

如果你有任何疑问或需要指导，欢迎随时联系我们，可以通过我们的[公开 Slack 频道](https://kubernetes.slack.com/messages/wg-structured-logging)。如果你还不在那个 Slack 工作区，可以访问 <https://slack.k8s.io/> 获取邀请。

我们要感谢所有提供了出色评审、分享了宝贵见解并协助实现该特性的贡献者（按字母顺序）：

- Aldo Culquicondor ([alculquicondor](https://github.com/alculquicondor))
- Andy Goldstein ([ncdc](https://github.com/ncdc))
- Feruzjon Muyassarov ([fmuyassarov](https://github.com/fmuyassarov))
- Freddie ([freddie400](https://github.com/freddie400))
- JUN YANG ([yangjunmyfm192085](https://github.com/yangjunmyfm192085))
- Kante Yin ([kerthcet](https://github.com/kerthcet))
- Kiki ([carlory](https://github.com/carlory))
- Lucas Severo Alve ([knelasevero](https://github.com/knelasevero))
- Maciej Szulik ([soltysh](https://github.com/soltysh))
- Mengjiao Liu ([mengjiao-liu](https://github.com/mengjiao-liu))
- Naman Lakhwani ([Namanl2001](https://github.com/Namanl2001))
- Oksana Baranova ([oxxenix](https://github.com/oxxenix))
- Patrick Ohly ([pohly](https://github.com/pohly))
- songxiao-wang87 ([songxiao-wang87](https://github.com/songxiao-wang87))
- Tim Allclai ([tallclair](https://github.com/tallclair))
- ZhangYu ([Octopusjust](https://github.com/Octopusjust))
- Ziqi Zhao ([fatsheep9146](https://github.com/fatsheep9146))
- Zac ([249043822](https://github.com/249043822))

本文是[原文](https://www.kubernetes.dev/blog/2023/12/20/contextual-logging/)的镜像。

---

## 总结

- **上下文日志解决的是归因问题，不是格式问题。** 每个日志行自带 `logger`、`pod`、`node` 等结构化字段，并行操作交错时仍能把行归属到具体调度周期或控制器，不再靠人肉 grep 时间窗口。
- **默认详细度下它是免费的。** `-v3` 每周期只追加一次 `pod`，实测无可测量开销；`-v4` 起的 28% 调试开销换来的是操作名、插件名、节点名全部可见，属于可以接受的取舍。
- **注意 `logger=` 字段的传播边界。** 控制器名会出现在所有日志里，但前提是被调用的代码支持上下文日志；client-go 等共享包仍在改造中，因此在 1.29 上别指望全链路都有完整字段。
- **升级前先盘点日志依赖。** 日志不属于 API 契约，字段可能被 `WithValues` 上提、也可能只在更高详细度出现。把告警和解析规则当代码对待，先在预发验证。
- 一句话：这次改动让控制面日志从「一行文本」变成「带字段的事件」，代价是你要重新审视自己对这些文本的依赖程度。
