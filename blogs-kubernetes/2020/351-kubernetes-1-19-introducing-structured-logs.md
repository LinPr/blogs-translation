# 引入结构化日志

> 原文标题：Introducing Structured Logs
> 原文链接：https://kubernetes.io/blog/2020/09/04/kubernetes-1-19-introducing-structured-logs/
> 发布日期：2020-09-04
> 原文作者：Marek Siarkowicz（Google）、Nathan Beach（Google）

---

## 核心要点

- Kubernetes 1.19 为 klog 引入结构化日志：日志从纯字符串变成 `(key, value)` 对，典型部署中超过 99% 的日志量已迁移到结构化格式。
- 默认输出仍是文本（形如 `pod="kube-system/kubedns"`），以保持向后兼容；加 `--logging-format=json` 才切换成 JSON 对象。
- klog 新增 `InfoS` 与 `ErrorS` 两个方法，`klog.KObj(pod)` 把对象引用序列化成 `{name, namespace}` 两个独立字段。
- 下游不必再用正则解析字符串，可以直接按对象字段过滤，做日志与 trace 的关联、自动模式识别。
- 大多数存储系统压缩结构化 `key=value` 比压缩非结构化字符串更高效，因此还能降低日志存储成本。
- 按日志量算还剩不到 1% 未迁移、但绝对数量仍有数千处，官方提供了迁移指南，适合当作第一次贡献的切入点。

## 导读

日志是可观测性的基础，但 Kubernetes 长期输出的是纯字符串，任何自动化解析都得靠正则去猜字段。1.19 把 (key, value) 对和对象引用做成了日志的一等公民，同时在输出侧保留文本格式，以免打断已有的采集管道。这篇文章讲清了三个问题：新 API 长什么样（`InfoS` / `ErrorS`）、同一次调用在文本与 JSON 下分别输出成什么、以及结构化之后下游能多做什么。判断一条日志改造是否值得，关键不在「好不好看」，而在于它是否把「解析」这件容易出错的事从下游搬回了产生端。

---

日志是可观测性的一个基本方面，也是调试的关键工具。但 Kubernetes 的日志传统上都是非结构化的字符串，这使得任何自动化解析都变得困难，也让下游的处理、分析或查询难以可靠地完成。

在 Kubernetes 1.19 中，我们加入了对结构化日志的支持，原生支持 (key, value) 对和对象引用。我们还更新了大量日志调用，使得在典型部署中超过 99% 的日志量已经迁移到结构化格式。

为了保持向后兼容，结构化日志仍然会以字符串的形式输出，字符串里包含这些 "key"="value" 对的表示。从 1.19 的 alpha 开始，还可以通过 `--logging-format=json` 参数以 JSON 格式输出日志。

## 使用结构化日志

我们为 klog 库新增了两个方法：InfoS 和 ErrorS。例如下面这次 InfoS 调用：

```
klog.InfoS("Pod status updated", "pod", klog.KObj(pod), "status", status)
```

会产生这样一行日志：

```
I1025 00:15:15.525108       1 controller_utils.go:116] "Pod status updated" pod="kube-system/kubedns" status="ready"
```

或者，如果设置了 `--logging-format=json` 参数，它会输出：

```
{
  "ts": 1580306777.04728,
  "msg": "Pod status updated",
  "pod": {
    "name": "coredns",
    "namespace": "kube-system"
  },
  "status": "ready"
}
```

> 💡 **译注**：`klog.KObj(pod)` 返回的是对象的结构化引用（namespace 与 name），而不是用 `fmt.Sprintf` 拼出来的 `"kube-system/coredns"`。两者的差别在输出时才显现：前者让 JSON 直接给出 `{"name": ..., "namespace": ...}` 两个字段，后者只能在文本里再按 `/` 切一次——这就是「结构化」与「看起来像结构化」的区别。

这意味着下游日志工具可以很容易地摄取结构化日志数据，而不必再用正则表达式去解析非结构化字符串。这也让日志处理更简单、查询更稳健、分析快得多。

{{< figure src="/images/posts/kubernetes/351-kubernetes-1-19-introducing-structured-logs/01-structured-log-path.svg"
    caption="结构化日志的产出与消费路径：调用方传入 (key, value) 对，klog 负责序列化，输出格式由 --logging-format 决定，下游据此按字段过滤而不是按正则解析。" >}}

有了结构化日志，所有对 Kubernetes 对象的引用都以同一种方式结构化，因此你可以过滤输出，只保留引用某个特定 pod 的日志条目。你也能找到说明调度器当时如何调度该 pod、pod 如何被创建、pod 的健康探针，以及 pod 生命周期中其他所有变化的日志。

假设你正在排查某个 pod 的问题。有了结构化日志，你可以只过滤出引用该 pod 的日志条目，而不必在可能数千行的日志里翻找相关的那几行。

> 💡 **译注**：为什么默认还要输出文本？klog 的文本编码是 logfmt 风格（`key="value"`），它把结构信息编码进一行字符串里——`grep`、既有的采集规则、CI 里的字符串断言都还能用，而解析器只要遵循同样的引号与转义规则就能还原出字段。JSON 才是彻底结构化的形式，但换格式会打断既有管道，所以它是逐组件 opt-in 的。

结构化日志不只在人工调试时更有用，它们还能支撑更丰富的能力，比如日志内部的自动模式识别，或者日志与 trace 数据之间更紧密的关联。

最后，结构化日志有助于降低日志的存储成本，因为大多数存储系统压缩结构化的 key=value 数据时，比压缩非结构化字符串更高效。

## 参与进来

虽然按日志量计算，我们在典型部署中已经更新了超过 99% 的日志条目，但仍有数千条日志等待更新。挑一个你愿意改进的文件或目录，[把现有的日志调用迁移到结构化日志](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-instrumentation/migration-to-structured-logging.md)。这是一个很好、也很容易的为 Kubernetes 做第一次贡献的方式！

---

## 总结

- **结构化日志的收益发生在解析边界上**：字段在产生端就定好了，下游不必用正则去猜，也就少了一整类「日志格式一改、查询全挂」的故障模式。
- **兼容策略值得抄**：先保证文本消费者不坏（默认仍是 `key="value"`），再为需要的人提供 JSON 开关；升级路径是渐进的，而不是一次断掉。
- **99% 是按日志量算的**：剩下的 1% 里挤着数千处零散的调用点，这类长尾改造最容易半途而废，作者的策略是把它变成可认领的贡献任务。
- **对象引用要尽早结构化**：`KObj` 让日志里的 pod 从字符串变成两个字段，这决定了后续能不能做按对象的聚合，而不只是按关键词搜索。
- **成本是顺带收益**：`key=value` 比自由文本更易压缩，存储账单的下降不是设计目标，但确实是这套结构化的副作用。
- 一句话：把「日志长什么样」从下游的负担，变成上游的契约。
