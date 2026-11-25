# API 优先级与公平性（API Priority and Fairness）进入 Alpha

> 原文标题：API Priority and Fairness Alpha
> 原文链接：https://kubernetes.io/blog/2020/04/06/kubernetes-1-18-feature-api-priority-and-fairness-alpha/
> 发布日期：2020-04-06
> 原文作者：Min Kim (Ant Financial), Mike Spreitzer (IBM), Daniel Smith (Google)

---

## 核心要点

- Kubernetes 1.18 引入的 API Priority and Fairness（APF）是 alpha 特性，把原先只有「mutating / readonly 两档 max-in-flight 限流」的 apiserver 保护机制，改造成按加权优先级切分并发。
- 每个到达 kube-apiserver 的请求会被一个 FlowSchema 匹配，据此获得一个优先级（PriorityLevel）和一个 flow 标识；flow 标识决定哪些请求被视为同一来源。
- 每个非 exempt 优先级拥有隔离的并发池，池大小按 concurrency shares 从总并发预算中按比例分配，总预算等于旧的 mutating 与 readonly 上限之和。
- 为防单个用户或命名空间独占优先级，一个优先级可以配多个队列，并用 Shuffle Sharding 把每条 flow 映射到队列子集，入队时选最短的那个队列。
- 有容量时用 Fair Queuing 在同一优先级的队列之间做等公平竞争；apiserver 自身请求与再入流量（如 admission webhook）所在优先级可标为 exempt，完全跳过排队与限流以避免优先级反转。
- 试用需要同时打开 API 组与 feature gate：`--runtime-config="flowcontrol.apiserver.k8s.io/v1alpha1=true"` 与 `--feature-gates=APIPriorityAndFairness=true`，随后集群里会出现一组默认的 FlowSchema 与 PriorityLevelConfiguration。

## 导读

在此之前，apiserver 对抗 CPU 与内存过载只有一招：给写请求和只读请求各设一个 max-in-flight 上限。这个机制不看请求是谁发的、在做什么，于是一批跑飞的控制器可以轻松把 API 打成 DoS，让 leader 选举、系统控制器这类关键流量间歇性失败——局部故障被放大成整个控制面不可用。APF 的思路是把「并发」这个稀缺资源显式分配：先用 FlowSchema 把请求归类并算出 flow 标识，再按优先级把并发切成互不侵占的池子，池内再用队列 + Shuffle Sharding + Fair Queuing 做公平调度。这篇文章解释了它要解决的问题、四步调度模型、两个核心 API 对象各自的字段语义，以及 alpha 阶段还缺什么。

---

这篇博客介绍 Kubernetes 1.18 中的一个新 alpha 特性：「API Priority And Fairness」。它允许集群管理员把控制面的并发能力划分成若干带权重的优先级。每一个到达 kube-apiserver 的请求都会被归入某个优先级，并公平地获得控制面吞吐量中属于自己的那一份。

## 它解决什么问题？

目前 apiserver 保护自己免受过量 CPU 和内存冲击的机制很简单：给 mutating 请求和 readonly 请求分别设置 max-in-flight 上限。除了这两者的区分之外，请求之间没有任何其他区别；因此会出现一些不理想的场景——某一类请求把其他请求挤出去。

简而言之，Kubernetes 工作负载实在太容易意外地对自己的 apiserver 发起 DoS，导致其他重要流量——例如系统控制器或 leader 选举——间歇性失败。在最坏的情况下，几个坏掉的节点或控制器就能把一个繁忙的集群推过临界点，把局部问题变成控制面中断。

> 💡 **译注**：这才是 APF 存在的根本理由。max-in-flight 是一个全局的、来源无关的阀门：它只知道「现在有 N 个写请求在跑」，不知道这 N 个请求里 95% 来自一个跑飞的 operator。于是阀门只能做成「要么全放、要么全拦」，而全拦的代价由所有租户一起承担。APF 把阀门的粒度从「整个 apiserver」缩到「每条 flow」，equal 的是同一条 flow 内部的请求，不再让不同来源的请求互相伤害。

## 我们怎么解决这个问题？

新特性「API Priority and Fairness」的本质，是把每个 apiserver 中现有的 max-in-flight 请求处理器泛化，让它的行为更智能、更可配置。整体思路如下。

1. 每个请求都由一个 *Flow Schema* 匹配。Flow Schema 规定匹配它的请求属于哪个 Priority Level，并为这些请求分配一个「flow 标识」。系统正是依靠 flow 标识来判断请求是否来自同一来源。
2. Priority Level 可以配置成多种行为。每个 Priority Level 拥有自己隔离的并发池。优先级还引入了「对无法立即处理的请求排队」这一概念。
3. 为防止任何单个用户或命名空间独占某个 Priority Level，可以为一个优先级配置多个队列。系统使用 [“Shuffle Sharding”](https://aws.amazon.com/builders-library/workload-isolation-using-shuffle-sharding/#What_is_shuffle_sharding.3F) 把每条请求 flow 分配到队列的一个子集。
4. 最后，当有容量可以处理请求时，用 [“Fair Queuing”](https://en.wikipedia.org/wiki/Fair_queuing) 算法选出下一个请求。在每个优先级内部，各队列以同等公平的方式竞争。

早期结果非常令人期待！可以看看这份[分析](https://github.com/kubernetes/kubernetes/pull/88177#issuecomment-588945806)。

一次请求从进来到被处理，要依次经过匹配、定级、入队、出队四步：

{{< figure src="/images/posts/kubernetes/329-kubernetes-1-18-feature-api-priority-and-fairness-alpha/01-request-path.svg"
    caption="一个请求在 APF 中的路径：FlowSchema 匹配并算出 flow 标识、决定优先级，随后请求进入该优先级下自己可见的队列，最后由 Fair Queuing 选出并占用并发名额。" >}}

## 我该怎么试用？

要试用这个特性，你需要准备以下内容：

- 下载并安装高于 v1.18.0 版本的 kubectl
- 在 kube-apiserver 上用命令行参数 `--runtime-config="flowcontrol.apiserver.k8s.io/v1alpha1=true"` 启用新的 API 组
- 在 kube-apiserver 上用命令行参数 `--feature-gates=APIPriorityAndFairness=true` 打开 feature gate

成功启动 kube-apiserver 之后，你会在集群中看到一些默认的 FlowSchema 和 PriorityLevelConfiguration 资源。这些默认配置旨在为你的集群提供通用的保护与流量管理。你可以用常用工具查看并定制默认配置，例如：

- `kubectl get flowschemas`
- `kubectl get prioritylevelconfigurations`

## 它在底层是如何工作的？

请求到达处理器之后，会被分配到一个且仅一个优先级，以及该优先级下的一个且仅一个 flow。因此理解 FlowSchema 和 PriorityLevelConfiguration 的工作方式，有助于你管理流经 kube-apiserver 的请求流量。

- FlowSchema：FlowSchema 会指定一个 PriorityLevelConfiguration 对象，以及计算请求「flow 标识」的方式。目前我们支持按以下维度匹配请求：发起请求的身份、verb，以及目标对象。身份可以按用户名、用户组名或 ServiceAccount 匹配。至于目标对象，我们可以按 apiGroup、resource[/subresource] 和 namespace 匹配。

  - flow 标识用于 shuffle sharding，因此如果请求来自同一来源，它们拥有相同的 flow 标识这一点非常重要！我们喜欢用「大象」（发送大量/重型请求）与「老鼠」（发送少量/轻型请求）的比喻来思考这些场景：必须确保大象的所有请求都拿到同一个 flow 标识，否则在系统眼里它们就会变成许多只不同的老鼠！
  - API 文档见[这里](https://kubernetes.io/docs/reference/generated/kubernetes-api/v1.37/#flowschema-v1alpha1-flowcontrol-apiserver-k8s-io)！
- PriorityLevelConfiguration：定义一个优先级。

  - 对于 apiserver 自身的请求，以及任何再入流量（例如自身会发起 API 请求的 admission webhook），可以把优先级标记为「exempt」，这意味着完全不做任何排队或限流。这样做的目的是避免优先级反转（priority inversion）。
  - 每个非 exempt 优先级都配置了若干「concurrency shares」，并获得一个隔离的并发池供其使用。该优先级的请求在这个池未满时在其中运行，绝不会在别处运行。每个 apiserver 配置有一个总并发上限（取旧的 mutating 与 readonly 请求上限之和），然后按 concurrency shares 的比例在各个 Priority Level 之间划分。
  - 非 exempt 优先级可以选择队列数量以及用于 shuffle sharding 的「hand size」。Shuffle sharding 以优于一致性哈希的方式把 flow 映射到队列。给定的一条 flow 可以访问一小批队列，对每个到来的请求选择其中最短的队列。当优先级配置了队列时，它还会设置队列长度上限。请求在队列中可以等待的时长也有限制，这个限制是 apiserver 请求超时的一个固定比例。既无法执行、也无法（继续）排队的请求会被拒绝。
  - 另一种选择是，非 exempt 优先级可以选择立即拒绝，而不是排队等待。
  - 该特性的 [API 文档](https://kubernetes.io/docs/reference/generated/kubernetes-api/v1.37/#prioritylevelconfiguration-v1alpha1-flowcontrol-apiserver-k8s-io)见此处。

队列子集的映射关系是 Shuffle Sharding 的精髓，也是它比一致性哈希更适合这个场景的原因：

{{< figure src="/images/posts/kubernetes/329-kubernetes-1-18-feature-api-priority-and-fairness-alpha/02-shuffle-sharding.svg"
    caption="Shuffle Sharding 的队列归属示意：每条 flow 只能进入自己的队列子集，因此一条重请求（elephant）打满自己的队列时，也只能挤占与它重叠的那部分队列，不会清空整个优先级的容量。" >}}

## 还缺什么？什么时候会有 beta？

我们已经在基于 alpha 规划若干增强，随着用户向社区反馈，还会增加更多。以下是一份清单：

- 针对 WATCH 与 EXEC 请求的流量管理
- 调整并改进默认的 FlowSchema/PriorityLevelConfiguration 集合
- 增强对这个特性运行情况的可观测性
- 在这里参与讨论：<https://github.com/kubernetes/enhancements/pull/1632>

另外可能根据对返回结果大小的估算，对 LIST 请求区别对待。

## 我该如何参与？

一如既往！可以在 Slack 的 [#sig-api-machinery](https://kubernetes.slack.com/messages/sig-api-machinery) 联系我们，或通过[邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-api-machinery)联系。我们有许多令人兴奋的特性要构建，各种形式的帮助都用得上。

非常感谢把这个特性推进到今天的贡献者：Aaron Prindle、Daniel Smith、Jonathan Tomer、Mike Spreitzer、Min Kim、Bruce Ma、Yu Liao、Mengyi Zhou！

## 总结

- **问题定性**：APF 不是「限流更狠」，而是「把并发当成可分配资源」。旧机制无法区分请求来源，才会让小部分流量拖垮整个控制面。
- **两个对象分工明确**：FlowSchema 管「谁归哪类、怎么算 flow 标识、给哪个优先级」，PriorityLevelConfiguration 管「这个优先级有多少并发、几个队列、多少 hand size、等待多久算超时」。
- **flow 标识是关键设计点**：它把「同源请求」绑在一起，是 elephant 与 mice 之分的落点；标识算得太细，同一个重客户端就会被拆成无数条 mice，shuffle sharding 就失效了。
- **exempt 优先级不能滥用**：它的语义是「绕开一切排队与限流」，只应留给 apiserver 自身与可重入的 webhook 流量，用来防优先级反转；给业务流量开 exempt 等于把老问题原样搬回来。
- **alpha 的边界**：默认的 FlowSchema/PriorityLevelConfiguration 集合仍在演进，WATCH/EXEC 尚无流量管理，可观测性也未完善；此时上生产只适合观察与验证，不适合依赖它的拒绝行为做容量规划。
- **一句话**：APF 把「apiserver 会不会被打挂」从概率问题变成了配额问题——代价是集群管理员必须认真定义自己的流量模型。
