# FAQ - Performance

本文汇总了 Envoy 官方文档中关于性能的常见问题，涵盖 Envoy 的速度特性、影响性能的关键因素，以及如何正确对 Envoy 进行基准测试。理解这些内容有助于在生产环境中合理配置和评估 Envoy 的性能表现。

---

## Envoy 到底有多快？

Envoy 的官方文档对性能数字持刻意模糊的态度。核心结论是：**Envoy 的速度高度依赖于你启用了哪些功能，以及你的部署环境**。

Envoy 的维护团队承认他们已经在关键路径（critical path）上做了大量调优工作，并相信 Envoy 的性能表现良好。但他们不发布官方基准测试数据，原因有二：

1. **准确的性能测试极其困难**，不恰当的测试方法很容易得出误导性结论。
2. **缺乏专门的资源**来持续维护公正、可重复的基准测试数据集。

因此，官方的建议是：**使用与你生产环境一致的配置，自行对 Envoy 进行基准测试**。这是获取最真实性能数据的唯一可靠方法。

---

## 为什么不能用一个数字代表 Envoy 的性能？

Envoy 是一个高度可扩展的代理，支持大量可选功能（TLS 终止、HTTP/2、gRPC 转码、限流、熔断器、可观测性统计等）。每启用一项功能都会对性能产生影响：

- **启用功能越少**，关键路径越短，延迟越低，吞吐量越高。
- **启用功能越多**（如全量统计、动态 xDS、请求 ID 生成等），性能开销随之增加。

因此，脱离具体配置谈性能数字是没有意义的。任何单一的性能指标都无法代表 Envoy 在所有场景下的表现。

---

## 如何对 Envoy 进行基准测试

对 Envoy 进行基准测试需要谨慎配置，确保测试环境与被比较系统保持一致，同时排除测量工具本身引入的误差。以下是官方推荐的最佳实践。

---

## 构建配置（Build Configuration）

测试必须使用**发布版本（release binary）**，调试版本会引入大量额外开销，无法反映真实性能。

- 使用 Bazel 以 `-c opt` 编译的发布版本：
  ```
  bazel build -c opt //source/exe:envoy-static
  ```
- 使用最新的 point release 版本，避免使用旧版本评估性能。
- 如果追踪最新进展，应紧跟 `main` 分支的 HEAD，并关注近期是否有性能回归（regression）。

---

## 运行时设置（Runtime Settings）

### 并发度（Concurrency）

通过 `--concurrency` 参数控制 Envoy 的 worker 线程数：

- 将 `--concurrency` 设置为与被比较系统相同的核数/线程数，以确保公平对比。
- 或者不设置该参数，此时 Envoy 默认为每个逻辑核心分配一个 worker 线程。

### 关闭熔断器（Circuit Breaking）

> **重要警告**：Envoy 默认的熔断器限制非常低，会导致连接和请求排队，严重影响基准测试结果。

在基准测试中应禁用熔断器，或将其阈值调高，以避免其成为人为瓶颈。

### 关闭不必要的统计与功能

以下功能在生产环境中有价值，但在性能测试中会引入额外开销，建议关闭：

- 禁用 `generate_request_id`：关闭请求 ID 的自动生成。
- 禁用 `dynamic_stats`：避免动态标签统计带来的性能消耗。
- 在测量纯代理开销时，考虑通过 `reject_all` 完全禁用所有统计指标。

---

## 配置对齐（Configuration Alignment）

在与其他代理（如 NGINX、HAProxy）进行横向对比时，配置对齐至关重要。

### 功能对等

- 确保两个系统启用的网络功能和 HTTP filter chain 是可比的。
- 不要用"功能齐全的 Envoy"与"裸配置的 NGINX"进行比较——这样的对比毫无意义。

### TLS 配置

- 使用真实的、与生产环境一致的 TLS 设置。
- 确保两个系统使用**相同的加密套件（cipher suites）**。
- 通过 listener 的 SSL 统计数据追踪 **session reuse** 的影响——TLS session 复用率直接影响握手开销。

### HTTP/2 设置

- 对齐 HTTP/2 的流量控制（flow control）参数和流并发数（stream concurrency）。
- 考虑带宽时延积（BDP, Bandwidth-Delay Product）和网络延迟对 HTTP/2 窗口大小的影响。

---

## 验证与监控（Validation and Monitoring）

基准测试期间，需要验证测试行为符合预期，避免因配置错误导致数据失真。

### 验证连接和请求分布

- 检查 listener 和 cluster 的统计数据，确认流（stream）数量、连接数、错误数与预期一致。
- 理解负载生成器的连接如何分配到 Envoy 的 worker 线程上：

  > **关键机制**：Envoy 会将给定连接的**所有流（streams）分配给单个 worker 线程**处理。这意味着如果负载生成器的连接数少于 worker 线程数，部分线程将处于空闲状态，导致测试结果偏低。

### 检查负载生成器行为

- 检查负载生成器的请求时序，排查意外的 jitter（抖动）或批处理（batching）行为。
- 理解连接复用模式：Envoy 支持 MRU（最近最常使用）、随机、LRU（最近最少使用）等连接选择策略，不同策略对性能有不同影响。

---

## 测量方法（Measurement Best Practices）

### 使用合适的负载生成器

官方推荐使用 **[Nighthawk](https://github.com/envoyproxy/nighthawk)** 作为负载生成器，它是专为 Envoy 设计的，支持：

- **开环（open-loop）模式**：按固定速率发送请求，不受响应速度影响，更能反映真实场景下的延迟分布。
- **闭环（closed-loop）模式**：等待响应后再发下一个请求，可能掩盖真实延迟。

> **最佳实践**：优先使用**开环（open-loop）**负载生成器，而非闭环（closed-loop）。闭环模式会因为 Envoy 处理变慢而自动降低请求速率，无法准确测量高负载下的延迟。

### 在正确的工作点测量延迟

- **不要在最大 QPS 处测量延迟**。在接近饱和点（knee of the QPS-latency curve，即 QPS-延迟曲线的拐点）以下测量，才能反映正常工作负载下的延迟特性。
- 在最大负载下，队列效应（queueing effects）会导致延迟急剧上升，不代表正常运行状态。

### 工具灵敏度

- 确保测量工具对小延迟（< 1ms）有足够的精度和灵敏度。
- 部分高层次的测量工具分辨率不足，无法准确捕捉毫秒级以下的延迟差异。

### 性能剖析

- 在基准测试运行期间，使用 `perf` 工具采集性能数据并生成**火焰图（flame graphs）**。
- 火焰图能够直观展示 CPU 时间的分布，帮助识别性能瓶颈所在。

---

## 配置审查

> **重要建议**：对 bootstrap 配置和 xDS 配置的每一行都要进行批判性评估。

任何看似无害的配置项都可能对性能产生意想不到的影响。在基准测试前，逐行检查配置，确保：

- 没有启用不必要的 filter。
- 统计数据收集范围合理，不会引入过多开销。
- 各项超时和限制参数符合测试场景的预期。

---

## 重要注意事项与警告

| 注意事项 | 说明 |
|----------|------|
| 默认熔断器阈值过低 | 会导致连接/请求排队，使基准测试结果严重偏低 |
| 连接与线程亲和性 | 同一连接的所有流绑定到同一 worker，连接数需大于线程数 |
| 闭环 vs 开环 | 闭环模式会掩盖真实延迟，应优先使用开环模式 |
| 勿在饱和点测量 | 应在 QPS-延迟曲线拐点以下测量，以获得有效数据 |
| 必须使用 release binary | 调试版本不能用于性能测试 |
| 配置必须对等 | 跨系统比较时功能和配置必须对齐 |

---

## 总结

Envoy 的性能评估没有捷径。官方不提供单一性能数字，是因为性能与具体配置和场景强相关。正确的做法是：

1. 使用与生产一致的配置。
2. 使用 release 版本构建。
3. 使用 Nighthawk 等专业工具以开环模式生成负载。
4. 验证连接分布、禁用不必要的功能（熔断器、动态统计等）。
5. 在 QPS-延迟曲线的线性区间内测量延迟。
6. 结合 `perf` 火焰图分析 CPU 热点。

只有遵循这些规范，才能得到可靠、可复现的性能数据，为生产部署决策提供真实依据。

---

## 相关主题

- [Envoy 基准测试最佳实践](https://www.envoyproxy.io/docs/envoy/latest/faq/performance/how_to_benchmark_envoy)
- [Envoy 性能速度说明](https://www.envoyproxy.io/docs/envoy/latest/faq/performance/how_fast_is_envoy)
- [Nighthawk 负载测试工具](https://github.com/envoyproxy/nighthawk)
- [Envoy 统计数据（Statistics）](https://www.envoyproxy.io/docs/envoy/latest/operations/stats_overview)
- [熔断器配置（Circuit Breaking）](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/circuit_breaking)
- [HTTP/2 配置](https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/core/v3/protocol.proto#envoy-v3-api-msg-config-core-v3-http2protocoloptions)
- [Worker 线程模型](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/intro/threading_model)
- [TLS 配置](https://www.envoyproxy.io/docs/envoy/latest/api-v3/extensions/transport_sockets/tls/v3/tls.proto)
