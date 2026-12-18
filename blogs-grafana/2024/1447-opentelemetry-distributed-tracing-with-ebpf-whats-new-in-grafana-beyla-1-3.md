# 用 eBPF 做 OpenTelemetry 分布式追踪：Grafana Beyla 1.3 新特性

> 原文标题：OpenTelemetry distributed tracing with eBPF: What’s new in Grafana Beyla 1.3
> 原文链接：https://grafana.com/blog/opentelemetry-distributed-tracing-with-ebpf-whats-new-in-grafana-beyla-1-3/
> 发布日期：2024-03-22

---


## 核心要点

- 这种自动插桩与上下文传播目前只对 Go 程序实现，且从 Beyla 1.2 版本起就可用
- 这个方法对所有 Go 应用都有效，我们已经为 HTTP(S)、HTTP2 与 gRPC 实现了这种自动上下文传播
- 既然完整的分布式追踪是生产环境里极好的调试工具，我们就在自动分布式追踪这个目标上取得了显著进展 —— 先是 Beyla 1.2，最近则是 Beyla 1.3 版本
- Beyla 1.3 在许多场景下交付了 OpenTelemetry 分布式追踪支持，而开发者侧无需任何投入
- W3C Trace Context 标准定义了 trace 信息上下文应该长什么样，如图 1 所示

## 导读

Grafana Beyla 是一个开源的 eBPF 自动插桩工具，自从我们[推出这个项目](https://grafana.com/blog/2023/09/13/grafana-beyla-open-source-ebpf-auto-instrumentation/?pg=opentelemetry-distributed-tracing-with-ebpf-whats-new-in-grafana-beyla-1-3&plcmt=in-text)以来，它就能产生 [OpenTelemetry](https://grafana.com/opentelemetry-report/?pg=opentelemetry-distributed-tracing-with-ebpf-whats-new-in-grafana-beyla-1-3&plcmt=in-text) trace span。然而早期版本的 Grafana Beyla 产生的 trace 是单 span 的 OpenTelemetry trace —— 也就是说，trace 上下文信息局限于单个服务的视角。Beyla 能接收传递给被插桩服务的 TraceID，但无法把它向上游传播到其他服务。（全文分 3 个小节展开。）

---

既然完整的分布式追踪是生产环境里极好的调试工具，我们就在自动分布式追踪这个目标上取得了显著进展 —— 先是 [Beyla 1.2](https://grafana.com/blog/2024/01/24/grafana-beyla-1.2-release-ebpf-auto-instrumentation-with-full-kubernetes-support/?pg=opentelemetry-distributed-tracing-with-ebpf-whats-new-in-grafana-beyla-1-3&plcmt=in-text)，最近则是 [Beyla 1.3](https://github.com/grafana/beyla/releases/tag/v1.3.1) 版本。我们用了两种不同的方法 —— 自动 header 注入与黑盒上下文传播 —— 让它们协同工作，尽可能提供完整的分布式追踪能力。

本文会概述这两种方法：它们如何工作、当前有什么限制，以及将来会如何演进。

## 方法 1：通过自动 header 注入传播 trace 上下文

任何用 OpenTelemetry SDK 给服务做过插桩的人都应该对这个方法不陌生。总体思路是：插桩拦截进来的请求，读取请求中携带的任何 trace 信息，并把这份 trace 信息存进[请求上下文（request context）](https://opentelemetry.io/docs/languages/js/context/)。随后，这个请求上下文会被注入到应用发往上游服务的出站调用中。[W3C Trace Context 标准](https://www.w3.org/TR/trace-context/)定义了 trace 信息上下文应该长什么样，如图 1 所示。

按 W3C 标准，图 1 里的 trace 信息通过 HTTP/HTTP2/gRPC 请求 header 传播。它包含一个唯一的 TraceID，用来标识属于该 trace 的所有 [trace span](https://opentelemetry.io/docs/concepts/signals/traces/#spans)。trace 里的每个单独请求都有一个唯一的 SpanID，它被用作 Parent SpanID，从而在 trace 中建立客户端-服务端的父子关系。图 2 里的伪代码展示了这件事通常怎么做。

%3Aquality(90)%2F&w=3840&q=75)

Beyla 用的就是上面这套方法，只不过它用的是被小心注入的 eBPF 探针，来读取入站的 trace 信息、并在出站调用里注入 trace header。这种自动插桩与上下文传播目前只对 Go 程序实现，且从 Beyla 1.2 版本起就可用。

Beyla 理解 Go 的内部机制，会跟踪 Go `goroutine` 的创建，从而把入站请求的上下文传播到任何出站调用。这种跟踪即使对异步请求也有效，因为 Beyla 能跟踪 `goroutine` 的父子关系与生命周期。图 3 展示了图 2 中手工插桩的等价做法 —— 但由 Beyla 自动完成。

%3Aquality(90)%2F&w=3840&q=75)

这个方法对所有 Go 应用都有效，我们已经为 HTTP(S)、HTTP2 与 gRPC 实现了这种自动上下文传播。不过有一个限制：我们用来把 header 信息写入出站请求的 eBPF helper，在 Linux 内核处于 lockdown 模式时是被保护的。这通常发生在内核启用了安全启动（secure boot），或被人为配置成 `integrity` 或 `security` lockdown 模式时。虽然这种锁定配置在云 VM/容器环境中不常见，但我们仍会自动检测内核是否允许使用该 helper，并据此启用传播支持。

我们计划在未来的 Beyla 版本里把自动 header 注入支持扩展到更多语言。

## 方法 2：黑盒上下文传播

黑盒上下文传播的思路非常简单。如果单个 Beyla 实例监控着两个或更多互相通信的服务，我们就可以用 TCP 连接元组（connection tuple）来唯一标识每一个连接请求。本质上，Beyla 不需要在 HTTP/gRPC header 里传播上下文；它可以针对某个连接元组「记住」上下文，并在另一端收到请求时查回来。

图 4 展示了这种连接跟踪如何工作。

%3Aquality(90)%2F&w=3840&q=75)

这个方法对所有编程语言都一样，因此无论应用用什么语言写，这种上下文传播都能工作。由于「记住」上下文的那部分是在 Beyla 本地存储的 eBPF map 里完成的，这个方法目前仅限于单个节点。把 Beyla 接到外部存储可以消除这个限制，我们在考虑将来支持这一点。

虽然我们解释了黑盒上下文传播特性中服务之间的连接如何跟踪，但在**服务内部**把入站请求与出站请求关联起来，我们还得再多做一点工作。当入站请求与之后任何出站调用由同一线程处理时，请求跟踪很直接 —— 我们用线程 ID 把入站请求与出站请求连起来。

但对异步请求，我们必须做更精细的跟踪。对 Go 应用，我们已经能跟踪 `goroutine` 的生命周期与父子关系；对其他编程语言，我们加入了对 `sys_clone` 调用的跟踪。通过跟踪 `sys_clone`，我们跟踪请求线程的父子关系，思路与跟踪 `goroutine` 类似。这在一定程度上很有效 —— 具体来说，它对使用出站客户端线程池的应用不管用。线程池通常预先创建好线程，异步交接客户端请求的过程不会被 `sys_clone` 跟踪捕获。我们计划在未来的 Beyla 版本里加入更多库/语言特定的请求跟踪，来缓解这个约束。

## 下一步

Beyla 1.3 在许多场景下交付了 OpenTelemetry 分布式追踪支持，而开发者侧无需任何投入。我们相信，在未来版本里改进当前这些限制后，Beyla 提供的分布式追踪能力将达到甚至超过手工插桩所能达到的水平。

我们也很想听听你自己使用 Grafana Beyla 的经验。欢迎加入我们 [Community Slack](https://slack.grafana.com/?pg=opentelemetry-distributed-tracing-with-ebpf-whats-new-in-grafana-beyla-1-3&plcmt=in-text) 的 #beyla 频道。我们每月第二个周三还会举办 Beyla 社区电话会议，详情见 [Grafana Community Calendar](https://calendar.google.com/calendar/u/0/embed?src=grafana.com_n57lluqpn4h4edroeje6199o00@group.calendar.google.com)。

下图对比两种上下文传播方式的覆盖范围与边界：

```
 ┌────────────────────────────────────┬────────────────────────────────────┐
 │ 方法 1：自动 header 注入            │ 方法 2：黑盒上下文传播               │
 ├────────────────────────────────────┼────────────────────────────────────┤
 │ 机制：eBPF 探针读入站 header，       │ 机制：用 TCP 连接元组在本地 eBPF map │
 │       在出站调用里写回 header        │       中「记住」并查回上下文          │
 ├────────────────────────────────────┼────────────────────────────────────┤
 │ 语言：目前仅 Go                     │ 语言：任意（与语言无关）             │
 │ 协议：HTTP(S) / HTTP2 / gRPC        │ 协议：跟 TCP 连接走                   │
 │ 范围：可跨节点（header 随请求走）     │ 范围：仅单节点（本地 map）            │
 │ 阻碍：内核 lockdown 时 helper 不可用 │ 阻碍：出站客户端线程池无法被         │
 │                                     │       sys_clone 跟踪捕获             │
 └────────────────────────────────────┴────────────────────────────────────┘

 服务内「入站 → 出站」关联：
   同步：按线程 ID 直接关联
   异步：Go → 跟踪 goroutine 生命周期与父子关系
         其他语言 → 跟踪 sys_clone 线程父子关系（线程池例外）
```

两种方法的短板不同，所以它们能互补：header 注入跨节点但挑语言，黑盒传播不挑语言但被困在单节点。

> 💡 **译注**：几个关键点。第一，**单 span trace** 的问题不在于「只有一个 span」，而在于无法把多个服务的 span 串成一条链 —— 于是你看到的永远是「某个服务自己」，而不是「一次用户请求经过了谁」，这才是分布式追踪的价值所在。第二，**lockdown 模式**是内核的一种安全姿态：`integrity` 防止内核被篡改，`security` 更进一步限制用户态对内核的访问；eBPF 中能改写用户内存的 helper（如 `bpf_probe_write_user`）在这两种模式下都会受限，所以 Beyla 选择检测后自动降级而不是报错退出。第三，**黑盒传播**之所以只需单节点，是因为映射表存在 Beyla 的 eBPF map（内核态内存）里 —— 换节点就没有这张表了。第四，**sys_clone** 是 Linux 创建线程/进程的系统调用（pthread_create 底层也走它），跟踪它相当于间接画出线程家谱；但线程池里的线程是提前创建、之后被复用的，真正「交接任务」的动作不经过 sys_clone，所以这条链会断。

*想了解更多 Grafana Beyla 的分布式追踪，请看我们的[技术文档](https://grafana.com/docs/beyla/latest/distributed-traces/?pg=blog&plcmt=body-txt)。想获得 Beyla 上手的逐步指引，可以参考这份[教程](https://grafana.com/docs/beyla/latest/tutorial/getting-started/?pg=blog&plcmt=body-txt)。*

---

## 总结

**关键结论**

- 这种自动插桩与上下文传播目前只对 Go 程序实现，且从 Beyla 1.2 版本起就可用
- 这个方法对所有 Go 应用都有效，我们已经为 HTTP(S)、HTTP2 与 gRPC 实现了这种自动上下文传播
- 既然完整的分布式追踪是生产环境里极好的调试工具，我们就在自动分布式追踪这个目标上取得了显著进展 —— 先是 Beyla 1.2，最近则是 Beyla 1.3 版本

**行文脉络**

- 方法 1：通过自动 header 注入传播 trace 上下文
- 方法 2：黑盒上下文传播
- 下一步

*（本段由正文结构与核心要点自动整理。）*
