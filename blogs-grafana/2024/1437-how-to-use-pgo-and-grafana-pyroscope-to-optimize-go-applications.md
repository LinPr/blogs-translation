# 如何用 PGO 与 Grafana Pyroscope 优化 Go 应用

> 原文标题：How to use PGO and Grafana Pyroscope to optimize Go applications
> 原文链接：https://grafana.com/blog/how-to-use-pgo-and-grafana-pyroscope-to-optimize-go-applications/
> 发布日期：2024-03-12

---


## 核心要点

- Go 团队的 PGO 文档提到，对一组有代表性的 Go 程序的基准测试显示，PGO 构建能把性能提升 2-7%（截至 Go 1.21）
- PGO 这项编译器特性最初在 Go 1.20 中以预览形式引入，现在在 Go 1.21 中默认启用
- 在内部，我们找到了 2-5% 性能提升这样的「低垂果实」，这在我们 diff 视图中很容易看出来
- %3Aquality(90)%2F&w=3840&q=75)
- 在 Go 中用 Pyroscope 配合 PGO 的过程包含 4 步

## 导读

Profile-guided optimization（PGO，基于剖析的优化）是一项编译器特性，它用运行时剖析数据来优化代码。PGO 现在已完全集成进 Go 1.21+，是提升应用性能的强大工具 —— 而借助 [Grafana Pyroscope](https://grafana.com/docs/pyroscope/latest/?pg=how-to-use-pgo-and-grafana-pyroscope-to-optimize-go-applications&plcmt=in-text)（我们开源的持续剖析数据库），你可以显著放大 PGO 的价值。（全文分 3 个小节展开。）

---

本文探讨 PGO 是什么、Pyroscope 团队如何在内部用它提升性能，以及你如何用 PGO 让自己写的程序更快。

## PGO 概览

PGO 这项编译器特性最初在 Go 1.20 中以预览形式引入，现在在 [Go 1.21](https://go.dev/doc/devel/release) 中默认启用。PGO 主要通过两种机制提升性能：

- 内联（inlining）热点（频繁执行）方法
- 接口调用的去虚拟化（devirtualization）

我们细看这二者。

### 内联

内联是 Go 中使用的一项关键优化技术：编译器把函数调用替换成函数体本身。这个过程以运行时剖析数据为依据，消除了函数调用的开销，从而允许进一步优化。内联对频繁调用的函数尤其有效。

一个 Go 示例可以帮助说明内联概念。（*注：下面的例子很简单，编译器实际上会自动执行内联。但 PGO 让这一能力覆盖更复杂的代码 —— 那些不会自动内联的场景*）。

下面是未内联的代码示例：


```
package main

import "fmt"

// Function to add two integers; this might be inlined automatically by the compiler
func add(a int, b int) int {
    return a + b
}

func main() {
    x := 5
    y := 6

    // Function call, a candidate for inlining
    result := add(x, y)

    fmt.Println("Result:", result)
}
```

不内联时，每次调用 `add` 都会产生一些开销，来自函数的「序言（prologue）」与「尾声（epilogue）」—— 前者为函数执行准备环境，后者负责清理。每次函数调用都有序言与尾声，都会消耗一些资源。

有了 PGO，如果 `add` 被识别为频繁调用的函数，编译器就可以内联它以避免这些开销：


```
package main

import "fmt"

// No separate function for add()

func main() {
    x := 5
    y := 6

    // Function body is inlined into the main function
    result := x + y

    fmt.Println("Result:", result)
}
```

下面是这段代码并排 diff 对比，展示内联的效果：

%3Aquality(90)%2F&w=3840&q=75)

人类写代码时，按可读性来写通常是有道理的；但当代码到达编译器时，它并不关心可读性，因此可以不受这个限制地利用函数内联。换个说法：为了让代码更可读、更易维护而引入的一些低效，编译器可以帮你消除。

在下面的例子中，内联把一个包含多层 —— `timeTravel()`、`setDate()` 与 `go()`，每层都有自己的序言与尾声 —— 的火焰图，变成只有一层、调用被合并的 `timeTravel(setDate(go()))`。这再次说明了内联如何减少序言与尾声的重复开销。

%3Aquality(90)%2F&w=3840&q=75)

有一点很重要：虽然这里为清晰起见把内联概念可视化了，但真正的内联过程发生在编译期，不会改动源码。内联的真正效果可以在优化后的二进制或生成的汇编代码中观察到 —— 函数调用开销被消除，程序执行效率提升。

### 去虚拟化

去虚拟化是指编译器把接口调用优化为直接函数调用。有运行时剖析数据时，编译器能更好地预测哪个具体实现会被调用，从而降低开销，并允许进一步优化（类似内联）。

看一个 Go 示例：


```
package main

type Greeter interface {
    Greet() string
}

type Friendly struct{}

func (Friendly) Greet() string {
    return "Hello!"
}

func greet(g Greeter) {
    _ = g.Greet()
}

func main() {
    f := Friendly{}
    greet(f)
}
```

最初，`greet` 对 `Greet` 发起的是接口调用。有了 PGO，如果剖析表明 `Friendly.Greet` 被频繁使用，编译器可能会直接调用 `Friendly.Greet` 而不走接口，从而提升性能：


```
func greet(g Greeter) {
    if f, ok := g.(Friendly); ok {
        _ = f.Greet() // Direct call
    } else {
        _ = g.Greet() // Original interface call
    }
}
```

这个简化过程展示了去虚拟化如何在可能的情况下，依据运行时观察到的真实使用模式，把通用的接口调用替换为具体的直接调用，从而让你的代码更快。

去虚拟化的首要目的是让直接调用的内联成为可能，而内联又能促成其他编译器优化，例如死代码消除（dead code elimination）与边界检查消除（bounds check elimination）。

## 如何在 Go 中配合 Pyroscope 使用 PGO

在 Go 中用 Pyroscope 配合 PGO 的过程包含 4 步：

1. 构建带剖析能力的初始 Go 二进制
2. 从生产环境收集运行时 profile
3. 用 Pyroscope 的 [profilecli](https://grafana.com/docs/pyroscope/latest/ingest-and-analyze-profile-data/profile-cli/?pg=how-to-use-pgo-and-grafana-pyroscope-to-optimize-go-applications&plcmt=in-text) 查出最合适的 PGO 数据文件
4. 应用并验证该 PGO 文件

如果你想看一个使用 PGO 的可运行示例，可以访问我们 [Pyroscope 仓库中的 PGO 示例](https://github.com/grafana/pyroscope/tree/685506f01b4dd31de0d5d13575f9cd42301a4ddf/examples/golang-pgo)。

### 构建带剖析能力的初始 Go 二进制

先构建包含剖析 hook 的 Go 二进制。这个初始构建不包含 PGO 增强，但为收集有价值的运行时数据打下基础。


```
go build ./…
```

### 从生产环境收集运行时 profile

profile 数据最好的来源是你的应用生产环境。使用 Pyroscope 的 [grafana/pyroscope-go](https://github.com/grafana/pyroscope-go)（它扩展了 pprof）收集 profile，并发送到 Grafana Cloud Profiles 或你本地的 Pyroscope 服务器。

### 用 Pyroscope 的 profilecli 查出最合适的 PGO 数据文件

PGO 的成败在很大程度上取决于剖析数据的质量与相关性（通过 [`profilecli`](https://grafana.com/docs/pyroscope/latest/ingest-and-analyze-profile-data/profile-cli/?pg=how-to-use-pgo-and-grafana-pyroscope-to-optimize-go-applications&plcmt=in-text) 导出）。Pyroscope 的 `profilecli` 工具让你能够聚焦到真正重要的特定性能数据上。

通过筛选最近时间段或特定应用 label 的负载，你可以排除过去构建留下的过时数据。这种灵活、有针对性的选择过程，确保你的 PGO 文件反映应用的当前状态，从而带来更准确、更有效的优化。

下面是如何用 `profilecli` 生成精细调优的 PGO 文件：


```
profilecli query merge \
    --query='{service_name="ride-sharing-app"}' \
    --profile-type="process_cpu:cpu:nanoseconds:cpu:nanoseconds" \
    --from="now-5m" \
    --to="now" \
    --output=pprof=./default.pgo
```

利用 Pyroscope 强大的查询能力，你可以创建一个精确反映应用当前性能状况的 PGO 文件，为大幅优化铺平道路。

### 应用并验证 PGO 文件

最后，要把 PGO 文件应用到你的应用，只需在构建命令中提供 `-pgo` 参数：


```
go build -pgo=./default.pgo
go version -m main  # Verify PGO file application
```

把 `.pgo` 文件提交到你的版本控制中，以获得一致、可复现的构建。对于自定义场景，用 `-pgo` 参数来定制构建。

*注：你也可以在 [Pyroscope GitHub 仓库的 PGO 示例](https://github.com/grafana/pyroscope/tree/main/examples/golang-pgo#readme)中看到上述过程。*

## PGO 在 Go 中的真实收益

Go 团队的 [PGO 文档](https://go.dev/doc/pgo)提到，对一组有代表性的 Go 程序的基准测试显示，**PGO 构建能把性能提升 2-7%**（截至 Go 1.21）。随着未来 Go 版本中有更多优化利用 PGO，性能收益预计还会随时间增加。

在内部，我们找到了 2-5% 性能提升这样的「低垂果实」，这在我们 diff 视图中很容易看出来：

%3Aquality(90)%2F&w=3840&q=75)

虽然这个百分比看起来不大，但在你的 Go 工作流中使用 PGO 收益很高、代价很小，所以我们推荐试试！

本文提到的所有做法都可用于[开源的 Grafana Pyroscope](https://grafana.com/oss/pyroscope/?pg=how-to-use-pgo-and-grafana-pyroscope-to-optimize-go-applications&plcmt=in-text) 或 [Grafana Cloud Profiles](https://grafana.com/docs/grafana-cloud/monitor-applications/profiles/?pg=how-to-use-pgo-and-grafana-pyroscope-to-optimize-go-applications&plcmt=in-text)。如果有任何问题，欢迎在我们的 [Slack 频道](https://slack.grafana.com/?pg=how-to-use-pgo-and-grafana-pyroscope-to-optimize-go-applications&plcmt=in-text)或 [GitHub](https://github.com/grafana/pyroscope) 上联系我们！

下图展示 PGO 的完整闭环：

```
       ① 初始构建（不含 PGO）
          go build ./…
                 │
                 ▼
 ┌─────────────────────────────────┐   ② 运行期
 │ 生产环境中的应用                 │   pyroscope-go 采集
 │  grafana/pyroscope-go (pprof)   │──────────┐
 └─────────────────────────────────┘          │
                                              ▼
                                  ┌────────────────────────┐
                                  │ Grafana Cloud Profiles │
                                  │ 或自建 Pyroscope        │
                                  └───────────┬────────────┘
                                              │ ③ profilecli query merge
                                              │   按 service_name / 时间窗筛选
                                              ▼
                                     ./default.pgo
                                              │
                                              ▼
                                  ┌────────────────────────┐
                                  │ go build -pgo=…        │
                                  │  · 热点函数内联          │
                                  │  · 接口调用去虚拟化       │
                                  └───────────┬────────────┘
                                              ▼
                                     更快的二进制（2%-7%）
                                              │
                                              └──▶ 再跑一轮 ①②③（持续收敛）
```

这个闭环的关键在第③步的筛选：profiling 数据的价值不在于「多」，而在于「跟当前版本相关」。

> 💡 **译注**：几个概念需要分清。**PGO 的收益来源**只有两个机制（内联与去虚拟化），本质都是「让编译器掌握程序实际怎么跑」，而不是换算法。**内联**消除了函数调用时序言/尾声的开销；**去虚拟化**把「通过接口间接调用」变成「直接调用」，从而让内联能作用到它 —— 两者是串联关系，文中也点明了这一点。术语上，`process_cpu:cpu:nanoseconds:cpu:nanoseconds` 是 Pyroscope 的 profile 类型命名格式（`<样本类型>:<单位>...`），`pprof` 是 Go 生态通用的 profile 格式。注意 PGO 数据必须来自**当前版本**的生产负载，过期的 profile 会把编译器引向错误的优化方向 —— 这也是 `profilecli` 支持按时间窗与 label 过滤的原因。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手持续剖析、指标、日志、链路与仪表盘最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- Go 团队的 PGO 文档提到，对一组有代表性的 Go 程序的基准测试显示，PGO 构建能把性能提升 2-7%（截至 Go 1.21）
- PGO 这项编译器特性最初在 Go 1.20 中以预览形式引入，现在在 Go 1.21 中默认启用
- 在内部，我们找到了 2-5% 性能提升这样的「低垂果实」，这在我们 diff 视图中很容易看出来

**行文脉络**

- PGO 概览
- 如何在 Go 中配合 Pyroscope 使用 PGO
- PGO 在 Go 中的真实收益

*（本段由正文结构与核心要点自动整理。）*
