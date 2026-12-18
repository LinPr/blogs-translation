# 在基于 ARM 的处理器上运行 VictoriaMetrics

> 原文标题：Running VictoriaMetrics on ARM-based processors
> 原文链接：https://victoriametrics.com/blog/vm-on-arm/
> 发布日期：2022-03-11

---


## 核心要点

- 相比 x86 机器，ARM 上的 VictoriaMetrics 具有更好的性价比。相同性能下，ARM 实例比 x86 便宜约 20%
- x86 系统上的读查询延迟更好——x86 实例的查询耗时约低 10%
- 测试中我在 AWS 创建了 3 个实例
- x86 版本的查询性能比优化后的 ARM 快约 10%，比未优化的 ARM 快约 25%
- 在我们的 benchmark 中，x86 的查询耗时仍比优化后的 ARM 低约 10%

## 导读

**摘要**：VictoriaMetrics 通过引入 CGO 构建并微调压缩库的使用方式，针对 ARM 硬件做了更高效的优化，缩小了与 x86 系统之间的性能差距。尽管 x86 在查询延迟上仍有优势，这些改进让 VictoriaMetrics 在 ARM 处理器上的性能更具成本效益和竞争力。（全文分 5 个小节展开。）

---

## 未来已来，而且是 ARM

根据许多 benchmark，ARM 处理器正变得更流行、更具成本效益。其中之一是 [Percona 针对 MySQL 做的测试](https://www.percona.com/blog/comparing-graviton-performance-to-arm-and-intel-for-mysql/)。

我们的一些用户反馈了 VictoriaMetrics 在 [AWS Graviton](https://aws.amazon.com/pm/ec2-graviton) 实例上的问题。主要担忧是：在相同规格、相同工作负载下，相比 x86 实例，CPU 与磁盘 IO 占用更高。

当时我们已经验证 VictoriaMetrics 在树莓派与 IoT 设备上运行正常，但从没针对 ARM 构建做过优化。

## Benchmark

x86 与 ARM 构建之间的主要差别在于我们用于数据编码的库。x86 构建使用 [gozstd](https://github.com/valyala/gozstd)——一个对用 C 编写的 [Facebook zstd](https://github.com/facebook/zstd) 的封装。

交叉编译的 ARM64 构建则使用由 [Klaus Post](https://github.com/klauspost) 用原生 Go 编写的 [compress](https://github.com/klauspost/compress) 库。

因此在许多方面，x86 构建与交叉编译的 ARM64 构建之间的性能差异很大程度上取决于这两个库的性能。

正因如此，为了提升 ARM 构建的性能，我们增加了 [CGO](https://pkg.go.dev/cmd/cgo) 构建，并做了[一些](https://github.com/VictoriaMetrics/VictoriaMetrics/commit/a8acad7453365254ae4e59a91bfcd66556d8dfdd)[微调](https://github.com/valyala/gozstd/commit/d4c2028fade890a6f5ee1ac6bd0650d688faf8f0)。

> 💡 **译注**：CGO 允许 Go 代码调用 C 库。VictoriaMetrics 的 x86 构建长期依赖 `gozstd`（对 C 版 zstd 的封装），因为 C 版 zstd 在 x86 上有大量手工 SIMD 优化；而纯 Go 的 `klauspost/compress` 可移植性好但压缩速度略慢。ARM 上启用 CGO 意味着可以复用同一套高度优化的 C 代码，代价是构建链路复杂化（需要交叉编译器和一并重编 C 依赖）。

### 测试环境

测试中我在 AWS 创建了 3 个实例：

1. `m5.4xlarge` —— 基于 Intel x86 的实例，**16 CPU** 与 **64 RAM**，$0.768/小时，运行 x86 构建的 VictoriaMetrics。
2. `m6g.4xlarge` —— 基于 graviton2 的实例，**16 CPU** 与 **64 RAM**，$0.61/小时，运行不带 [CGO](https://pkg.go.dev/cmd/cgo) 的交叉编译 ARM64 构建。
3. `m6g.4xlarge` —— 基于 graviton2 的实例，**16 CPU** 与 **64 RAM**，$0.616/小时，运行 ARM64 的 [CGO](https://pkg.go.dev/cmd/cgo) 构建。

并在每个实例上安装了 [vmsingle](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/) [v1.72.0](https://docs.victoriametrics.com/victoriametrics/changelog/#v1720)。

### 工作负载

为了产生工作负载，我使用了我们的 [benchmark 套件](https://github.com/VictoriaMetrics/prometheus-benchmark)，并另外搭了一个 [vmsingle](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/) 节点用于采集指标。

### 结果

最初的 CPU profiling 证实了这一猜想，并显示出使用 [gozstd](https://github.com/valyala/gozstd) 库带来的性能提升：

[](https://victoriametrics.com/blog/vm-on-arm/cpu_before_optimize.webp)优化前 VictoriaMetrics 的 CPU 使用

[](https://victoriametrics.com/blog/vm-on-arm/cpu_optimized.webp)优化后 VictoriaMetrics 的 CPU 使用

优化后的 ARM 与 x86 版本在磁盘 IO 占用上几乎一致：

[](https://victoriametrics.com/blog/vm-on-arm/disk_usage.webp)benchmark 期间的磁盘写入/读取

x86 版本的查询性能比优化后的 ARM 快约 10%，比未优化的 ARM 快约 25%：

[](https://victoriametrics.com/blog/vm-on-arm/query_performance.webp)benchmark 期间的查询延迟

下图汇总了三种构建在关键指标上的差距：

```
  指标                x86 构建        ARM64 (CGO)      ARM64 (无 CGO)
  ─────────────────────────────────────────────────────────────────
  压缩库              gozstd (C)      gozstd (C)       Go compress (纯 Go)
  磁盘 IO             基准            与 x86 几乎一致  偏高
  CPU 占用            基准            接近 x86         明显偏高
  查询延迟            基准            +10%             +25%
  实例小时成本        $0.768/h        $0.616/h         $0.61/h
                      └──────────── 约低 20% ─────────────┘
```

## 用 CGO 构建 ARM64 的 Go 程序

主要挑战之一是把 CGO 构建接入我们的交叉编译流水线。我们使用基于 [musl](https://www.musl-libc.org/how.html) 的构建，而默认的 musl 编译器并不知道如何为 ARM 构建代码。必须改用专门的 [aarch64-musl-gcc 编译器](https://musl.cc/)：

```
CC=/path_to_folder/bin/aarch64-linux-musl-gcc \
GOOS=linux GOARCH=arm64 CGO_ENABLED=1 go build main.go
```

重要提示：你的 C 语言依赖也必须用同一个编译器构建。在我的情况中，我必须重新编译 [gozstd](https://github.com/valyala/gozstd) 库。

## 结论

- 相比 x86 机器，ARM 上的 VictoriaMetrics 具有更好的性价比。相同性能下，ARM 实例比 x86 便宜约 20%。
- x86 系统上的读查询延迟更好——x86 实例的查询耗时约低 10%。
- 自 [v1.73.0 版本](https://docs.victoriametrics.com/victoriametrics/changelog/#v1730)起，VictoriaMetrics 已为 ARM 提供生产就绪的构建、预编译二进制与 Docker 镜像。

## 常见问题（Frequently Asked Questions）

### 是否存在 x86 仍具有明显优势的特定工作负载或查询类型？

存在。在我们的 benchmark 中，x86 的查询耗时仍比优化后的 ARM 低约 10%。对于以查询延迟为最高优先级的读密集型工作负载，x86 可能仍有优势，不过 ARM 整体上提供了很强的性价比。

### 为新部署的 VictoriaMetrics 在 ARM（例如 AWS Graviton）与 x86 之间应如何选择？

我们建议用你自己的工作负载在两者上都做测试。ARM 可以提供更好的性价比，尤其是在 AWS Graviton 上；而对查询延迟敏感的工作负载可能更适合 x86。请比较摄入、查询、磁盘 IO 与实例总成本。

### ARM 构建中哪些库差异（例如 zstd 与 Go compress）最重要？

主要差异在压缩。x86 构建使用 gozstd，而交叉编译的 ARM64 构建使用原生 Go 的 compress 库。大部分性能差距来自这些编码与压缩上的差异。

### 为获得良好的 ARM 性能，推荐哪些调优、flag 或构建选项？

为了获得最佳的 ARM 性能，我们增加了带 zstd 相关优化的 CGO 构建。手工构建时，请使用 ARM64 的 CGO 与正确的 aarch64 musl 编译器，并用同一个编译器重新构建 C 依赖。

### 未来 VictoriaMetrics 版本会进一步改善 ARM 的一致性表现或改变推荐的构建策略吗？

我们会继续在可能的地方改进性能。自 [v1.73.0](https://docs.victoriametrics.com/victoriametrics/changelog/#v1730) 起，我们提供了生产就绪的 ARM 构建、预编译二进制与 Docker 镜像，让 ARM 部署更容易、更实用。

---

## 总结

**关键结论**

- 相比 x86 机器，ARM 上的 VictoriaMetrics 具有更好的性价比。相同性能下，ARM 实例比 x86 便宜约 20%
- x86 系统上的读查询延迟更好——x86 实例的查询耗时约低 10%
- 测试中我在 AWS 创建了 3 个实例

**行文脉络**

- 未来已来，而且是 ARM
- Benchmark
- 用 CGO 构建 ARM64 的 Go 程序
- 结论
- 常见问题（Frequently Asked Questions）

*（本段由正文结构与核心要点自动整理。）*
