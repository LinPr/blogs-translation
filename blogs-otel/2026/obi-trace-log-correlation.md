# 用 OBI 实现零代码的 trace-log 关联

> 原文标题：Zero-code trace-log correlation with OBI
> 原文链接：<https://opentelemetry.io/blog/2026/obi-trace-log-correlation/>
> 发布日期：2026-10-06

---

## 核心要点

- Trace 与 log 的关联通常需要改代码——在日志里手动打印 trace_id
- 这是有意为之的设计——保持日志主体不变，只在尾部附加，最大程度降低对现有日志解析规则的破坏
- 这是一个性能优化：直接原地写入比「判断是否要写、再决定写什么」更快
- Trace context 是线程/协程本地的信息
- 如果等到日志离开进程再注入，上下文已经丢失

## 导读

你被叫醒处理告警。一条 trace 显示某个服务里的请求失败了，你知道答案就在日志里——但哪些日志行属于**这个**请求？如果该服务从未采用带 trace context 的结构化日志，诚实的回答是：按时间戳去 grep，然后祈祷。（全文分 5 个小节展开。）

---

[OpenTelemetry eBPF Instrumentation（OBI）](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation)现在可以为你服务已经在写的日志补上缺失的 trace context。应用不需要任何改动：不用接 SDK，不用配置日志库，也不用重新构建或重新部署。

先把边界说清楚：它适用于写入 stdout 或 stderr 的日志——也就是容器运行时捕获的那两个流——并且只有当 OBI 在写入发生的那一刻持有该请求的活跃 trace context 时，这一行才会被标注。你需要上线的内容是：一处 OBI 配置变更，以及日志管道里的一行过滤规则。

在底层，OBI 通过 eBPF 已经知道每个线程在写下日志行的时刻正在服务哪个请求；这就是全部的诀窍。关联字段在容器日志管道收到这一行之前就已经加好了。本文余下部分会讲实践中有哪些变化、这个特性对环境有什么要求，以及如何启用它。

> 💡 **译注**：这里要区分两个组件的分工。**OBI（eBPF Instrumentation）是一个独立的零代码插桩 agent**，它加载 eBPF 程序挂到内核的 syscall / socket 等钩子上，从旁观察用户态进程的系统调用，从而推导出 HTTP/gRPC 请求、数据库调用、消息收发，并据此生成 span 和 metric——整个过程不需要进程加载任何 OTel SDK。**Collector 则是一个数据管道**，负责接收、处理（batch、filter、transform、采样）、导出遥测数据，它不了解你的业务进程内部。典型部署是 OBI 在被观测节点上产出 OTLP 数据，再交给 Collector 统一处理，两者是「采集」与「管道」的关系，而不是替代关系。

## 故障期间会发生什么变化

你的应用写入这样一行：

```json
{ "level": "INFO", "message": "payment authorized", "amount": 42 }
```

容器日志里最终变成这样：

```json
{
  "level": "INFO",
  "message": "payment authorized",
  "amount": 42,
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "span_id": "00f067aa0ba902b7"
}
```

这些 ID 与 OBI 为该请求上报的 span 上的 ID 是同一套，因此关联是双向的：把失败 trace 里的 `trace_id` 粘到日志搜索中，就能精确得到该请求的日志行；或者把可疑日志行里的 `trace_id` 复制到 trace 后端，就能落到它所属的那条 trace 上。

它支持 JSON 日志、NDJSON 和纯文本——自由格式的行会得到一个 `key=value` 形式的标注：

```text
payment authorized trace_id=4bf92f3577b34da6a3ce929d0e0e4736 span_id=00f067aa0ba902b7
```

如果你的 logger 已经输出了某个已配置的字段，OBI 会保留它，只补齐缺失的部分。

下图示意一行日志从应用写出到可被检索的完整路径：

```
  应用进程 (无 SDK)                  内核 / 节点                       日志后端
  ┌────────────────┐   write()   ┌──────────────────────────┐     ┌───────────┐
  │ logger.info(…) │────────────▶│ OBI eBPF 钩子            │     │  Loki /   │
  │                │             │ ① 查当前线程正在服务哪个 │     │  ES /     │
  │                │             │    请求 → trace_id/span_id│     │  Splunk   │
  └────────────────┘             │ ② 在原位置重写该行       │     └───────────┘
                                 │    原始行 → NUL 占位符    │           ▲
                                 │    增强行追加在后面       │           │
                                 └────────────┬─────────────┘           │
                                              │ 容器日志 (stdout)        │
                                              ▼                         │
                                 ┌──────────────────────────┐           │
                                 │ 日志采集器 + 过滤规则     │───────────┘
                                 │ 丢弃全 NUL 的占位行       │
                                 └──────────────────────────┘

  同一条 trace 的 span（由 OBI 上报）与日志中的 trace_id 一一对应 ⇒ 双向跳转
```

下面是一个端到端的小 demo：一个未插桩的 Go `frontend` 调用同样未插桩的 Go `backend`，每个服务每次请求写一行 JSON 日志，再加上 OBI 和 Jaeger——一共四个容器。应用代码里没有任何 OpenTelemetry SDK。

对 frontend 发起一次请求，就会在 Jaeger 中产生一条分布式 trace——OBI 还会在两个服务之间传播 trace context，因此 frontend 与 backend 的 span 会归到同一条 trace 下：

![Jaeger 展示同一条 trace 中 frontend 与 backend 的 span](<https://opentelemetry.io/blog/2026/obi-trace-log-correlation/jaeger-trace.png)

两个服务都只写了不含任何 trace 字段的普通 JSON；OBI 注入了匹配的 context——两个服务里是同一个 `trace_id`，各自带自己的 `span_id`：

![两个服务被增强后的日志携带同一个 trace ID](<https://opentelemetry.io/blog/2026/obi-trace-log-correlation/logs-and-trace.png)

用任意一行日志里的 `trace_id` 去 Jaeger 中搜索，都会精确落到上图那条 trace。

## 它适合你的环境吗？

在规划上线之前，请逐项确认：

- **日志去向。** 增强只覆盖写入 stdout 或 stderr、并由容器运行时捕获的日志。直接写入文件、或由进程内 appender 通过网络发送的日志不在覆盖范围内。
- **活跃的 trace context。** 只有当这一行是在 OBI 正在追踪该服务上的某个请求时写入的——一个进行中的 HTTP 或 gRPC 请求、客户端调用或数据库操作——它才会被增强。启动日志和后台任务日志会原样通过。
- **内核与权限。** OBI 的 log enricher 需要 `CAP_SYS_ADMIN`，且内核不能处于 lockdown 模式。增强常见的 `write()` 路径需要 Linux 6.0 或更高版本；在更老的内核上只有基于 `writev()` 的写入会被增强，因此覆盖率取决于你运行时的 logger 怎么写。
- **同步日志。** 日志行与请求之间的关联依赖于「写入发生在服务该请求的那个线程上」。Go、Java 和 Ruby 的 logger 默认如此。Node.js 的 stdout 在由管道支撑时是异步的——而容器里默认就是管道——因此在写背压下偶发的日志行可能漏掉标注或带上过期的 context。Python 需要设置 `PYTHONUNBUFFERED=1`；.NET 需要同步的 console writer。[Java 虚拟线程目前还不被增强](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/issues/2284)；使用平台线程的负载不受影响。
- **已用 OTel SDK 插桩的服务。** 在这些服务上增强同样有效，并且在 SDK 只导出 traces、不导出 logs 时很有用：OBI 只注入 `trace_id`，因为 OBI 生成的 span ID 与 SDK 的不一致——而错误的 span 关联比没有关联更糟。你仍然可以按 trace ID 在日志中找到那次事务。

## 启用它

该 enricher 是 opt-in 的。使用 version 2 配置时，在 `extensions.obi.correlation.log_trace_annotation` 下启用它。它的 `match` 列表接受与 `capture` 规则相同的 match 子句，用于选择哪些被捕获的负载需要标注。它必须选中至少一个负载，而未被 `capture` 选中的负载永远不会被标注：

```yaml
extensions:
  obi:
    version: '2.0'
    capture:
      policy:
        default_action: exclude
      rules:
        - action: include
          match:
            process:
              exe_path_glob:
                - /frontend
                - /backend
    correlation:
      log_trace_annotation:
        enabled: true
        match:
          - process:
              exe_path_glob:
                - /frontend
                - /backend
        plain_text:
          enabled: true
          placement: suffix
          multiline: first_line
```

`plain_text` 块控制 `key=value` 标注在非 JSON 日志中的位置，以及多行写入时哪一行会获得标注。注入的字段名默认是 `trace_id` 和 `span_id`，可通过 `field_names` 配置，使输出与你日志管道已有的预期相符。

使用 version 1 配置时，同样的选择位于 `ebpf.log_enricher.services` 下——详见 [trace-log 关联文档](https://opentelemetry.io/docs/zero-code/obi/trace-log-correlation/)。

还需要一处管道改动：对于每一行被增强的日志，容器日志中原本未增强的那一行会被替换为空白占位符（NUL 字节），增强后的行则追加到它的位置。请在日志采集器里加一条过滤规则，丢弃这些空白占位行——一条能匹配全 NUL 记录的规则即可。

## 在生产环境启用之前

上线计划中需要考虑到这些行为：

- **大写入会被拆分。** 单次超过 8 KiB 的 `write()` 或 `writev()` 不会被完整增强：被捕获的前缀会带上 trace context 重新发出，而剩余部分会单独进入日志流且不带增强——一条逻辑记录可能变成两条。如果你的服务经常输出超长日志行，启用前请先测量。
- **增量上线。** 先在 `match` 中放一个低风险服务，然后在日志后端确认两件事：占位空白行已被你的过滤规则丢弃，日志行只出现一次——既没有重复，也没有被拆分。然后再往 `match` 里加入更多服务。未被列入 `match` 的服务仍然会被追踪；只是它们的日志保持不变。回滚就是把某个服务从 `match` 中移除，或设置 `enabled: false` 对全部服务关闭标注；两个方向上应用都无需改动。

## 试一试

trace-log 关联已随 OBI 发布。把它指向一个服务，给你的日志采集器加上占位符过滤规则，你现有的日志——无需重新构建或重新部署应用——就会开始携带上次故障时你急需的那些 trace ID。

- 亲手跑一遍本文的 demo：[docker compose 示例](https://gist.github.com/mmat11/f3f23707e7bc9c94bce144f56276251d)
- [OBI 文档](https://opentelemetry.io/docs/zero-code/obi/)
- [OBI 仓库](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation)
- 好奇它在底层如何工作？eBPF 内部细节见[开发者文档](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/blob/6a9df076223faff5bb94ea75f15a8e24c7a1ca0d/devdocs/trace-log-correlation.md)
- 有问题或反馈：CNCF Slack 上的 [#otel-ebpf-instrumentation](https://cloud-native.slack.com/archives/C06DQ7S2YEP) 频道

---

## 总结

**关键结论**

- Trace 与 log 的关联通常需要改代码——在日志里手动打印 trace_id
- 这是有意为之的设计——保持日志主体不变，只在尾部附加，最大程度降低对现有日志解析规则的破坏
- 这是一个性能优化：直接原地写入比「判断是否要写、再决定写什么」更快

**行文脉络**

- 故障期间会发生什么变化
- 它适合你的环境吗？
- 启用它
- 在生产环境启用之前
- 试一试

*（本段由正文结构与核心要点自动整理。）*
