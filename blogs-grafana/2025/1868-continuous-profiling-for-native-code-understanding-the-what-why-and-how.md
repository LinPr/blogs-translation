# 面向原生代码的持续 profiling：理解它是什么、为什么需要、以及怎么做

> 原文标题：Continuous profiling for native code: Understanding the what, why, and how
> 原文链接：https://grafana.com/blog/continuous-profiling-for-native-code-understanding-the-what-why-and-how/
> 发布日期：2025-11-14

---


## 核心要点

- 2 台 c7a.2xlarge AWS 实例
- 日志从大型机时代就存在了，指标在早期 Unix 系统上成为标准，而 trace 则在 2010 年代中期随着分布式架构的兴起而被广泛采用
- 随后在 2010 年代中期，涌现出一批产品，使 profile 成为可观测性的第四种信号
- 从 v0.136 开始，OpenTelemetry Collector 通过实验性的 profiles 信号支持 continuous profiling
- 不过 continuous profiling 仍能降低 CPU 用量，从而带来更低的请求延迟、更少的容量事故可能；降低系统延迟；并且长期看减少采购新硬件的需求

## 导读

如今很难想象在没有任何可观测性的情况下部署应用。日志从大型机时代就存在了，指标在早期 Unix 系统上成为标准，而 trace 则在 2010 年代中期随着分布式架构的兴起而被广泛采用。这三种信号共同构成了我们理解和运维现代软件的基础。（全文分 3 个小节展开。）

---

作为一种调试实践，profiling 同样存在已久。随后在 2010 年代中期，涌现出一批产品，使 profile 成为可观测性的第四种信号。最初 continuous profiling 只适用于托管语言，但 eBPF 的近期进展让它变得普遍可用。

本文我们将探讨 continuous profiling 的价值，并完整走一个用它来获得原生语言代码库性能可见性的例子。

## continuous profiling 的价值

开发应用时，添加指标和日志是一种有意识的努力，需要规划与前瞻思考：开发者必须提前想好可测量的参数，并插入测量点。这虽然是好实践，但在某些情况下仍可能无法获得完整可见性，包括：

- **多个系统变更的相互作用：** 系统中不同部分同时发生的改动，单独看可能都不影响性能，但叠加起来会产生[意料之外的影响](https://jenkov.com/tutorials/java-concurrency/false-sharing.html)。
- **需求变化：** 某个函数突然或逐渐被广泛使用。
- **被广泛使用但不值得手工埋点的问题** —— 例如，虽然存在 [Hash DoS 攻击](https://www.f5.com/glossary/hash-dos-attack)，但在代码里给每一处 HashMap 使用都加指标并不现实。
- **开发者压根没想到的东西。**

与手工往代码里加日志消息和应用级指标不同，continuous profiling 基于采样，能在不引入高成本的前提下，把性能上的"未知的未知"暴露出来。

团队能从 continuous profiling 中获得哪些实际收益？我们来看几种可能：

### 主动发现问题

通过在生产环境持续采样性能，可以主动发现性能问题，降低与性能相关的 SLI 影响。

### 差分性能分析

把实时性能采样与 A/B 测试或蓝绿部署等技术结合起来，就可以近实时地分析代码/配置改动的影响，在性能退化时把影响面和支撑开销降到最低。

### 云部署的成本节省

即使在云环境中享有持续使用折扣，CPU 用量也直接转化为成本。深入洞察 CPU 支出——并高亮具体目标——能同时推动短期与长期成本节省。

### 本地环境中的 SLI 改进

对于已经采购好的服务器，在本地环境中实现短期成本节省要稍难一些。不过 continuous profiling 仍能降低 CPU 用量，从而带来更低的请求延迟、更少的容量事故可能；降低系统延迟；并且长期看减少采购新硬件的需求。

### 识别"未知的未知"

最重要的是，profiling 不对代码的结构或执行方式做任何假设。它提供对 CPU 资源消耗的客观量化，把那些因各种原因未被预测到的低效之处挖出来。

下图示意 continuous profiling 的采样与上报链路：

```
   目标进程                  内核 / eBPF             后端
  ┌────────────┐            ┌──────────────┐       ┌──────────────┐
  │ DuckDB /   │  周期性     │ ebpf-profiler│       │ Pyroscope    │
  │ 任意原生   │  采样栈     │ · 栈展开      │──────▶│ (Profiles)   │
  │ 二进制     │◀───────────│ · 符号解析    │ OTLP  │              │
  └────────────┘            └──────────────┘       └──────┬───────┘
                                                          │
                                                          ▼
                                                    ┌──────────┐
                                                    │ Grafana  │
                                                    └──────────┘
```

采样在内核侧完成，被采样进程几乎无需改动，也不承担插桩开销。

## 面向原生代码的 continuous profiling

虽然 Profiler、Perfmon 这类工具让托管语言的运行时插桩变得相对简单，但要让原生代码获得同样的可见性，一直是个挑战。

开发和维护对性能敏感的代码库本就需要更多投入，这也让开发团队完全可以理解地对在生产环境运行 profiling 工具心存疑虑。一个常见担忧是：加入 profiling 会如何影响性能，更重要的，会如何影响被观测程序的正确性。

幸运的是，eBPF 近期被广泛采纳为 profiling 的趁手工具，有助于缓解这些风险。由于 eBPF 程序在内核空间执行，对被 profile 的应用的性能影响极小；同时，带内建正确性检查的 [JIT 编译](https://en.wikipedia.org/wiki/Just-in-time_compilation)确保 profiling hook 不会对目标程序产生意外影响。因此，现在可以在对性能影响与"跑在容器里"相当的前提下 profile 原生应用。

从 v0.136 开始，[OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 通过[实验性的 profiles 信号](https://opentelemetry.io/blog/2024/state-profiling/)支持 continuous profiling。该实现位于 [ebpf-profiler](https://github.com/open-telemetry/opentelemetry-ebpf-profiler/) 仓库。目前只支持 amd64/arm64 的 Linux 目标；不过这已覆盖了本地/云部署中的大多数使用场景。

[Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt) 是 Grafana Labs 的 OpenTelemetry Collector 发行版，内建 Prometheus pipeline，并支持 metrics、logs、traces 和 profiles；它在此基础上进一步提供了原生栈展开以及 C++/Rust 函数名 demangle 能力。

接下来我们会同时用上这两个特性。

## 分步示例：profile 一个现成的原生应用的 CPU 用量

用底层语言做的比较有挑战的应用之一是数据库开发，它既需要对编码纪律的长期坚持，也需要很强的性能文化。

在这个例子中，我们会用现成的工具来洞察一个开源 C++ 应用的性能，不引入依赖、不修改代码。

### 环境准备

为了做这个实验，我们会用到：

- 2 台 c7a.2xlarge AWS 实例
- 在其中一台服务器上以 root 运行安装好的 Grafana Alloy
- [Grafana Cloud Profiles](https://grafana.com/products/cloud/profiles/?pg=blog&plcmt=body-txt)，由 Grafana Pyroscope 驱动的托管 continuous profiling 工具
- 一个用 C++ 构建的数据库可执行文件。我选了 [DuckDB](https://duckdb.org/)，因为它容易从源码构建也容易做基准测试。

生成数据集之后，我们可以在两台服务器上都安装 DuckDB，生成 TPC-H 数据集，并在其中一台机器上用下面这份相当简单的文件配置 Alloy：

```hcl
discovery.process "all" {}

discovery.relabel "service" {
  targets = discovery.process.all.targets
  
  rule {
    action        = "replace"
    source_labels = ["__meta_process_exe"]
    regex         = ".*/([^/]+)$"
    target_label  = "service_name"
    replacement   = "$1"
  }
}

pyroscope.ebpf "process" {
  demangle = "templates"
  sample_rate = 20
  forward_to = [pyroscope.write.remote.receiver]
  targets = discovery.relabel.service.output
}

pyroscope.write "remote" {
  endpoint {
    url = "....."

    basic_auth {
      username = "...."
      password = env("GRAFANA_TOKEN")
    }
  }
  external_labels = {
    "instance" = env("HOSTNAME")
  }
}
```

> 💡 **译注**：Alloy 的 `pyroscope.ebpf` 组件就是基于 OpenTelemetry eBPF profiler；`demangle = "templates"` 让 C++ 模板符号能还原成可读函数名，而 `sample_rate = 20` 表示每秒每 CPU 采样 20 次（即 50ms 一次），这是精度与开销之间的常用折中。

---

## 总结

**关键结论**

- 2 台 c7a.2xlarge AWS 实例
- 日志从大型机时代就存在了，指标在早期 Unix 系统上成为标准，而 trace 则在 2010 年代中期随着分布式架构的兴起而被广泛采用
- 随后在 2010 年代中期，涌现出一批产品，使 profile 成为可观测性的第四种信号

**行文脉络**

- continuous profiling 的价值
- 面向原生代码的 continuous profiling
- 分步示例：profile 一个现成的原生应用的 CPU 用量

*（本段由正文结构与核心要点自动整理。）*
