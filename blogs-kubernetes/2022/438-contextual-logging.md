# Kubernetes 1.24 中的上下文日志

> 原文标题：Contextual Logging in Kubernetes 1.24
> 原文链接：https://kubernetes.io/blog/2022/05/25/contextual-logging/
> 发布日期：2022-05-25
> 原文作者：Patrick Ohly (Intel)

---

## 核心要点

- Kubernetes 1.24 引入 alpha 特性 `ContextualLogging`：库不再访问全局 logger，而是使用调用方通过 `context.Context` 传进来的 logger 实例。
- 默认关闭（`default=false`），关闭时所有新的 klog 上下文日志 API 都是空操作（no-op），因此不会有性能或行为回归。
- 1.24 中**没有任何 Kubernetes 组件完成迁移**，仓库里只有一个 `component-base/logs/example` 示例程序演示如何启用与观察输出。
- klog 为此新增了 `FromContext`、`Background`、`TODO`、`SetLoggerWithOptions`、`LoggerWithName`、`LoggerWithValues`、`NewContext`、`EnableContextualLogging` 等包装调用，用法由 linter 强制检查。
- 同时新增 `ktesting` 包：测试日志通过 `testing.T` 输出，`go test` 只显示失败用例的日志，因此默认可以开得更啰嗦，且并行测试的输出不会互相穿插。
- `logcheck` 从「结构化日志 linter」扩展为也检查上下文日志与传统 klog 调用，已在 Kubernetes 中真实发现过 `klog.Info` 误用（应为 `klog.Infof`）这类 bug。

## 导读

在 Kubernetes 这种高度并发的程序里，日志最大的问题不是「没打」，而是「打出来分不清是谁的」——多个请求的输出交错在同一个流里，出故障时根本没法把某次操作的日志捞出来。上下文日志的思路很工程化：让 logger 像 `ctx` 一样沿着调用链传下去，谁调用就带上谁的字段。这篇文章既讲了设计取舍（为什么塞进 `context.Context`、为什么不破坏 klog v2 兼容性），也给出了实际可跑的命令与输出对比。读完你会明白这个特性为什么默认关闭、迁移成本在哪，以及写单测时它能省下多少排查时间。

---

[Structured Logging 工作组](https://github.com/kubernetes/community/blob/master/wg-structured-logging/README.md)为 Kubernetes 1.24 的日志基础设施增加了新能力。这篇博客解释了开发者如何利用这些能力让日志输出更有用，以及如何参与到改进 Kubernetes 的工作中来。

## 结构化日志

[结构化日志](https://github.com/kubernetes/enhancements/blob/master/keps/sig-instrumentation/1602-structured-logging/README.md)的目标，是用一套语法清晰、把消息与参数分开存储的日志条目（例如 JSON 结构）取代 C 风格的格式化，以及由此产生的那些不透明日志字符串。

在结构化日志调用仍使用传统 klog 文本输出格式时，字符串最初以 `\n` 转义序列打印——除非它嵌在结构体内部。对于结构体，日志条目依然可能跨多行，且没有干净的办法把日志流切分成一条条独立条目：

```
I1112 14:06:35.783529  328441 structured_logging.go:51] "using InfoS" longData={Name:long Data:Multiple
lines
with quite a bit
of text. internal:0}
I1112 14:06:35.783549  328441 structured_logging.go:52] "using InfoS with\nthe message across multiple lines" int=1 stringData="long: Multiple\nlines\nwith quite a bit\nof text." str="another value"
```

现在，`<` 与 `>` 标记以及缩进被用来保证「按行首的 klog 头部来切分」是可靠的，同时让输出仍然人可读：

```
I1126 10:31:50.378204  121736 structured_logging.go:59] "using InfoS" longData=<
	{Name:long Data:Multiple
	lines
	with quite a bit
	of text. internal:0}
 >
I1126 10:31:50.378228  121736 structured_logging.go:60] "using InfoS with\nthe message across multiple lines" int=1 stringData=<
	long: Multiple
	lines
	with quite a bit
	of text.
 > str="another value"
```

请注意，日志消息本身是带引号打印的。它本意是一个标识某类日志条目的固定字符串，因此其中应避免出现换行。

在 Kubernetes 1.24 之前，kube-scheduler 里仍有一些日志调用为了避开不可读的输出，对多行字符串继续使用 `klog.Info`。现在所有日志调用都已更新为支持结构化日志。

> 💡 **译注**：这里的 `<`/`>` 看起来只是排版细节，实际解决的是一个很实际的问题：日志采集器（比如各家的 log agent）靠正则匹配行首的 `I1112 14:06:35.783529 ...` 来判定新条目。一旦某条日志的结构体内容跨行，后面几行就会被误判成独立日志，导致条目被切断。用一对明确的边界标记包住多行值，采集端就能可靠地做多行拼接，这也是为什么这个改动优先级高于「输出更好看」。

## 上下文日志

[上下文日志](https://github.com/kubernetes/enhancements/blob/master/keps/sig-instrumentation/3077-contextual-logging/README.md)基于 [go-logr API](https://github.com/go-logr/logr#a-minimal-logging-api-for-go)。核心想法是：库由它的调用方传入一个 logger 实例，并用这个实例记录日志，而不是去访问全局 logger。日志实现由二进制程序决定，而不是由库决定。go-logr API 是围绕结构化日志设计的，并支持把额外信息附加到 logger 上。

这带来了额外的使用场景：

- 调用方可以给 logger 附加信息：

  - [`WithName`](https://pkg.go.dev/github.com/go-logr/logr#Logger.WithName) 添加前缀
  - [`WithValues`](https://pkg.go.dev/github.com/go-logr/logr#Logger.WithValues) 添加键值对

  当把这个扩展过的 logger 传给某个函数、而该函数用它取代全局 logger 时，这些额外信息就会出现在所有日志条目中，无需修改生成日志条目的代码。这在并行度很高的应用里很有用——不同操作的输出会相互交织，导致很难辨认出某次操作的全部日志。

- 运行单元测试时，日志输出可以关联到当前测试。这样当某个测试失败时，`go test` 只显示失败测试的日志输出。这份输出还可以默认更啰嗦，因为它不会为通过的测试显示。测试可以并行运行，而输出不会互相穿插。

上下文日志的设计决策之一是允许把 logger 作为值附加到 `context.Context` 上。由于 logger 封装了本次调用在日志方面的全部意图，它是上下文的一部分，而不只是在使用上下文。一个实际好处是：许多 API 已经有 `ctx` 参数，或者新增一个还能带来别的好处，比如借机清掉函数内部的 `context.TODO()` 调用。

另一个决策是不破坏与 klog v2 的兼容性：

- 如果库在一个已经设置好上下文日志的二进制程序里继续使用传统 klog 日志调用，它仍然能工作，并通过该二进制选择的日志后端记录。不过这类输出不会包含额外信息，在单元测试里也不好用，因此库应当被改造以支持上下文日志。结构化日志的[迁移指南](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-instrumentation/migration-to-structured-logging.md)已经扩展，现在也覆盖上下文日志。
- 当某个库支持上下文日志、并从自己的上下文中取出 logger 时，即使所在二进制程序没有初始化上下文日志，它也能工作——因为它拿到的 logger 会通过 klog 记录。

下图示意 logger 如何沿调用链流动：

{{< figure src="/images/posts/kubernetes/438-contextual-logging/01-logger-propagation.svg"
    caption="上下文日志的数据流：调用方把带名字与键值的 logger 放进 ctx，库函数用 FromContext 取出，最终由二进制选定的后端（zapr 的 JSON 或 klog 文本）输出。" >}}

在 Kubernetes 1.24 中，上下文日志是一个新的 alpha 特性，特性门控名为 `ContextualLogging`。当它被禁用（默认即如此）时，新的 klog 上下文日志 API 调用（见下文）会变成空操作，以避免性能或功能上的回归。

目前还没有任何 Kubernetes 组件完成转换。Kubernetes 仓库中的一个[示例程序](https://github.com/kubernetes/kubernetes/blob/v1.24.0-beta.0/staging/src/k8s.io/component-base/logs/example/cmd/logger.go)演示了如何在二进制中启用上下文日志，以及输出如何随二进制参数变化：

```
$ cd $GOPATH/src/k8s.io/kubernetes/staging/src/k8s.io/component-base/logs/example/cmd/
$ go run . --help
...
      --feature-gates mapStringBool  A set of key=value pairs that describe feature gates for alpha/experimental features. Options are:
                                     AllAlpha=true|false (ALPHA - default=false)
                                     AllBeta=true|false (BETA - default=false)
                                     ContextualLogging=true|false (ALPHA - default=false)
$ go run . --feature-gates ContextualLogging=true
...
I0404 18:00:02.916429  451895 logger.go:94] "example/myname: runtime" foo="bar" duration="1m0s"
I0404 18:00:02.916447  451895 logger.go:95] "example: another runtime" foo="bar" duration="1m0s"
```

`example` 前缀和 `foo="bar"` 是记录 `runtime` 消息与 `duration="1m0s"` 值的那个函数的调用方加上的。

klog 的示例代码里还包含一个[示例](https://github.com/kubernetes/klog/blob/v2.60.1/ktesting/example/example_test.go)，演示带「按测试输出」的单元测试。

下图对比全局 logger 与上下文 logger 的差别：

{{< figure src="/images/posts/kubernetes/438-contextual-logging/02-global-vs-contextual.svg"
    caption="两种日志接入方式的差异：全局 logger 让并发操作的输出混在一起，上下文 logger 让每条输出都带上调用方的名字与字段。" >}}

## klog 的增强

### 上下文日志 API

以下调用负责 logger 的查找：

- [`FromContext`](https://pkg.go.dev/k8s.io/klog/v2#FromContext)：从 `context` 参数中获取，取不到时回退到全局 logger。
- [`Background`](https://pkg.go.dev/k8s.io/klog/v2#Background)：全局回退 logger，不打算支持上下文日志。
- [`TODO`](https://pkg.go.dev/k8s.io/klog/v2#TODO)：全局回退 logger，但仅作为临时方案，直到该函数通过参数接收 logger 的改造完成。
- [`SetLoggerWithOptions`](https://pkg.go.dev/k8s.io/klog/v2#SetLoggerWithOptions)：更换回退 logger；当以 [`ContextualLogger(true)`](https://pkg.go.dev/k8s.io/klog/v2#ContextualLogger) 调用时，该 logger 已可直接调用，此时日志将不再经过 klog。

为了支持 Kubernetes 中的特性门控机制，klog 为对应的 go-logr 调用提供了包装函数，以及一个控制它们行为的全局布尔值：

- [`LoggerWithName`](https://pkg.go.dev/k8s.io/klog/v2#LoggerWithName)
- [`LoggerWithValues`](https://pkg.go.dev/k8s.io/klog/v2#LoggerWithValues)
- [`NewContext`](https://pkg.go.dev/k8s.io/klog/v2#NewContext)
- [`EnableContextualLogging`](https://pkg.go.dev/k8s.io/klog/v2#EnableContextualLogging)

在 Kubernetes 代码中对这些函数的使用是通过 linter 检查强制执行的。klog 自身对上下文日志的默认值是**启用**，因为在 klog 看来这项功能已经稳定。只有在 Kubernetes 的二进制程序里这个默认值才会被覆盖，并且（在部分二进制中）通过 `--feature-gate` 参数控制。

> 💡 **译注**：这里体现了一个容易被忽略的分层：klog 作为通用库默认开启，而 Kubernetes 作为使用方默认关闭。原因在于 klog 无法预料自己的使用者处于什么阶段——库的默认值应该反映「功能是否可用」，二进制程序的默认值则要反映「迁移是否完成」。1.24 时没有任何组件迁移，所以默认关；等组件逐个完成改造，这个门控才会翻成默认开。

### ktesting logger

新的 [ktesting](https://pkg.go.dev/k8s.io/klog/v2@v2.60.1/ktesting) 包通过 `testing.T` 实现日志，使用 klog 的文本输出格式。它提供了[单个 API 调用](https://pkg.go.dev/k8s.io/klog/v2@v2.60.1/ktesting#NewTestContext)来为一个测试用例接入日志，并[支持命令行标志](https://pkg.go.dev/k8s.io/klog/v2@v2.60.1/ktesting/init)。

### klogr

[`klog/klogr`](https://pkg.go.dev/k8s.io/klog/v2@v2.60.1/klogr) 继续受支持，其默认行为未变：它用自己的自定义格式格式化结构化日志条目，并通过 klog 打印结果。

不过这种用法不再被推荐，因为该格式既不可机器读取（与 Kubernetes 使用的 go-logr 实现 zapr 所产出的真正 JSON 输出相对），也不够人类友好（与 klog 文本格式相对）。

取而代之，应当用 [`WithFormat(FormatKlog)`](https://pkg.go.dev/k8s.io/klog/v2@v2.60.1/klogr#WithFormat) 创建 klogr 实例，从而选用 klog 文本格式。更简单的构造方法是新增的 [`klog.NewKlogr`](https://pkg.go.dev/k8s.io/klog/v2#NewKlogr)，效果相同。当没有配置任何其他 logger 时，klog 返回的回退 logger 就是它。

### 可复用的输出测试

很多 go-logr 实现都有非常相似的单元测试，用来检查某些日志调用的结果。如果一个开发者不知道某些陷阱——比如某个 `String` 函数被调用时会 panic——那么很可能这种陷阱的处理和对应的单元测试都缺失了。

[`klog.test`](https://pkg.go.dev/k8s.io/klog/v2@v2.60.1/test) 是一组可复用的测试用例，可以应用到任何 go-logr 实现上。

### 输出刷新

klog 过去会在 `init` 阶段无条件启动一个 goroutine，按硬编码的间隔刷新缓冲数据。现在这个 goroutine 只在需要时启动（即写文件且带缓冲时），并可以用 [`StopFlushDaemon`](https://pkg.go.dev/k8s.io/klog/v2#StopFlushDaemon) 和 [`StartFlushDaemon`](https://pkg.go.dev/k8s.io/klog/v2#StartFlushDaemon) 控制。

当一个 go-logr 实现内部有缓冲时，可以通过 [`FlushLogger`](https://pkg.go.dev/k8s.io/klog/v2#FlushLogger) 选项注册该 logger，从而把它的刷新动作集成进 [`klog.Flush`](https://pkg.go.dev/k8s.io/klog/v2#Flush)。

### 其他各类改动

关于其他所有增强的说明，见[发布说明](https://github.com/kubernetes/klog/releases)。

## logcheck

[`logcheck`](https://github.com/kubernetes/klog/tree/788efcdee1e9be0bfbe5b076343d447314f2377e/hack/tools/logcheck) 工具最初是作为结构化日志调用的 linter 设计的，现在已被增强为同时支持上下文日志和传统 klog 日志调用。这些增强后的检查已经在 Kubernetes 中发现了 bug，比如本应调用 `klog.Infof` 却调用了 `klog.Info`（带格式串和参数）的情形。

它既可以作为插件被纳入 `golangci-lint` 调用（[Kubernetes 现在就是这么用的](https://github.com/kubernetes/kubernetes/commit/17e3c555c5115f8c9176bae10ba45baa04d23a7b)），也可以单独运行。

我们正在[把这个工具迁移](https://github.com/kubernetes/klog/issues/312)到一个新的仓库，因为它其实和 klog 关系不大，它的发布应当被独立跟踪和打标签。

## 后续步骤

[Structured Logging 工作组](https://github.com/kubernetes/community/tree/master/wg-structured-logging)一直在寻找新的贡献者。从 C 风格日志迁移的工作，现在改为一步到位地走向结构化、上下文日志，以减少整体的代码改动量与 PR 数量。修改日志调用是参与 Kubernetes 的一个很好的入门贡献，也是了解各个不同领域代码的机会。

本文是[原文](https://kubernetes.dev/blog/2022/05/25/contextual-logging/)的镜像。

---

## 总结

- **上下文日志解决的是「日志归属」问题**，不是「日志格式」问题：结构化日志让条目可被机器解析，上下文日志让条目可被追溯到具体操作。
- **默认关闭是刻意的**：1.24 时没有任何组件迁移，门控关闭时新 API 是 no-op，所以升级到 1.24 不会带来任何日志行为变化或性能开销。
- **兼容性走双向兜底**：库用传统 klog 调用能在已启用上下文日志的二进制里工作；库支持上下文日志也能在未启用的二进制里工作（拿到的是走 klog 的 logger）。
- **单测收益可能比生产收益更早显现**：`ktesting` 让 `go test` 只输出失败用例的日志，因此可以放心把日志开得更详细，并行测试也不再互相污染。
- **迁移是渐进式的，`logcheck` 让它可被验证**：`Background` 与 `TODO` 两个调用本质上是在代码里标记「这里还没改造」，而 `logcheck` 对 `klog.Info` / `klog.Infof` 误用的检查已在真实代码里抓到过问题，值得接入 CI。
- 一句话概括：让 logger 跟着 `ctx` 走，等于给每一次操作贴上标签，从此并发日志不再是「一堆交错的字符串」，而是可以按操作聚合的事件流。
