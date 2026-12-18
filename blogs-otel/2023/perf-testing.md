# OTel 组件性能基准测试

> 原文标题：OTel component performance benchmarks
> 原文链接：<https://opentelemetry.io/blog/2023/perf-testing/>
> 发布日期：2023 年

---

## 核心要点

- 随着越来越多的用户在生产环境部署 OpenTelemetry，性能影响成为关键考量因素
- 吞吐量（Throughput）：应用处理请求的速率
- 响应时间（Response Time）：请求完成所需时间
- 用户体验：性能下降可能影响终端用户
- 运营成本：可能需要增加实例数量

## 导读

随着越来越多用户希望在生产部署中使用 OpenTelemetry 插桩，一个重要考量是 OpenTelemetry 对应用性能的影响。本文将讨论近期在性能基准测试工具方面的一些改进。（全文分 4 个小节展开。）

---

## 衡量性能开销

插桩并非没有代价。它会拦截应用的操作并收集（通常是大量）数据，这会消耗额外的 CPU 和内存。这会直接影响吞吐量和响应时间，进而影响终端用户对应用的体验。它还可能影响运营成本，例如需要增加服务运行的实例数量。

> 💡 **译注**：插桩（Instrumentation）开销主要来自两部分：一是拦截操作、生成遥测数据的开销，二是数据导出（序列化与网络传输）的开销。合理的采样策略可以显著降低开销。

提供关于性能开销的通用指导本身就困难。影响性能的因素很多：应用吞吐量、应用运行的硬件环境、具体插桩了什么、OpenTelemetry SDK 如何配置、采样策略等等。最终，衡量性能的最好方式还是在具体应用的上下文中运行负载测试。

话虽如此，许多 OpenTelemetry 组件已包含性能测试，既有助于发现回归，也能在一定程度上反映其性能特征。

## OpenTelemetry Collector

[OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 在每次合并到主分支时都会运行[端到端负载测试](https://github.com/open-telemetry/opentelemetry-collector-contrib/actions/workflows/load-tests.yml)。CI 工作流最近有两项更新：

1. 测试在社区自有的裸金属机器上运行，使测试结果更加一致。
2. 测试结果自动发布：负载测试结果的一个子集见 [Collector Benchmarks](https://opentelemetry.io/docs/collector/benchmarks/)，[完整测试结果](https://open-telemetry.github.io/opentelemetry-collector-contrib/benchmarks/loadtests/)也可获取。

## 语言 SDK

多个 OpenTelemetry SDK 已经包含现有的微基准测试，例如：

- [SpanBenchmark.java](https://github.com/open-telemetry/opentelemetry-java/blob/bf3c4f3085d631b08d2cd210c1ddc3cd86182a53/sdk/trace/src/jmh/java/io/opentelemetry/sdk/trace/SpanBenchmark.java?from_branch=main)
- [test_benchmark_trace.py](https://github.com/open-telemetry/opentelemetry-python/blob/b3ab961b375298791274296099cb45136df0132f/opentelemetry-sdk/tests/performance/benchmarks/trace/test_benchmark_trace.py?from_branch=main)
- [benchmark_test.go](https://github.com/open-telemetry/opentelemetry-go/blob/80cb9097743d4fe0443cbf9465d01bf8e56cc175/sdk/trace/benchmark_test.go?from_branch=main)
- [benchmark/span.js](https://github.com/open-telemetry/opentelemetry-js/blob/e5f2d4234e2c172ec7290f140f29a39062087fe3/packages/opentelemetry-sdk-trace-base/test/performance/benchmark/span.js?from_branch=main)

过去这些测试只在需要时才运行。得益于近期的工具改进，Java 和 JavaScript 测试现在会在每次合并到主分支时自动运行，结果也公开发布，方便任何人查阅。测试同样在社区自有的裸金属机器上运行，以确保结果尽可能一致。

<figure><img src="/blog/2023/perf-testing/java-benchmark-results.png"
			alt="Sample benchmark results for Java"><figcaption>
			<p>Sample <a href="https://open-telemetry.github.io/opentelemetry-java/benchmarks/" target="_blank" rel="noopener" class="external-link">benchmark results for Java</a></p>
		</figcaption>
</figure>


<figure><img src="/blog/2023/perf-testing/js-benchmark-results.png"
			alt="Sample benchmark results for JavaScript"><figcaption>
			<p>Sample <a href="https://open-telemetry.github.io/opentelemetry-js/benchmarks/" target="_blank" rel="noopener" class="external-link">benchmark results for JavaScript</a></p>
		</figcaption>
</figure>


Python 和 Go 的同类改进正在进行中。

## 结论

性能优化常被视为事后才考虑的事，但其实不必如此。我们正在改进自动化工具和文档，为项目维护者和社区在开发过程中提供可靠的性能测试。我们作为社区的最终目标是：让终端用户在使用我们的组件时充满信心，特别是在 OpenTelemetry 插桩对其应用性能的影响方面。

---

## 总结

**关键结论**

- 随着越来越多的用户在生产环境部署 OpenTelemetry，性能影响成为关键考量因素
- 吞吐量（Throughput）：应用处理请求的速率
- 响应时间（Response Time）：请求完成所需时间

**行文脉络**

- 衡量性能开销
- OpenTelemetry Collector
- 语言 SDK
- 结论

*（本段由正文结构与核心要点自动整理。）*
