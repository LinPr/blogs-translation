# 如何在 Grafana Cloud 中配置 OpenTelemetry .NET 自动插桩

> 原文标题：How to configure OpenTelemetry .NET Automatic Instrumentation with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-configure-opentelemetry-net-automatic-instrumentation-with-grafana-cloud/
> 发布日期：2023-11-01

---


## 核心要点

- 所给配置让 Grafana Agent 监听默认 OTLP 端口 4317（gRPC）与 4318（HTTP），用于指标、日志与 trace
- 默认情况下，.NET 自动插桩通过 HTTP 把 OTLP 数据发到 4318 端口
- %3Aquality(90)%2F&w=3840&q=75)
- 下载 OpenTelemetry .NET 自动插桩 1.0.2 版本的安装脚本后，把环境变量 OTEL_DOTNET_AUTO_HOME 设为期望的安装目录，并调用安装脚本
- 这允许你指定默认之外的 OTLP 端点、关闭某些插桩，或启用额外的日志与调试输出

## 导读

对 OpenTelemetry 经验有限的人来说，给 .NET 应用做插桩可能会让人望而生畏。但 OpenTelemetry 社区用 [.NET 自动插桩的第一个稳定版本](https://opentelemetry.io/blog/2023/otel-dotnet-auto-instrumentation/)提供了一条友好的捷径。它简化了从 .NET 应用收集指标、日志与 trace 的过程，无需改动源码，也无需向 OSS 项目添加任何依赖。（全文分 3 个小节展开。）

---

当你的代码库庞大、手工为每个组件插桩不现实时，.NET 应用的自动插桩尤其有优势。当你想在项目里试试 OpenTelemetry 时它同样有用，因为配置几乎不费力，对现有基础设施的影响也极小。

本文带你为运行在 Linux 上的 .NET 6.0 应用配置 OpenTelemetry 自动插桩。我们还会演示如何通过 Flow 模式的 Grafana Agent 把 OpenTelemetry 数据发送到 Grafana Cloud。

*注意：其他场景建议使用 Grafana Cloud 的 .NET 集成，它会带你走完针对不同操作系统与不同 .NET 版本的必要步骤。要访问 .NET 集成，请[按这些步骤在 Grafana Cloud 中安装集成](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/install-and-manage-integrations/?pg=how-to-configure-opentelemetry-net-automatic-instrumentation-with-grafana-cloud&plcmt=in-text#install-an-integration)并选择 ***.NET*** 集成。选好操作系统与 .NET 版本后，你会得到精确的配置说明。*

## 为 .NET 应用配置 OpenTelemetry 自动插桩

### 第 1 步：配置 Grafana Agent

OpenTelemetry .NET 自动插桩通过 OTLP（OpenTelemetry Protocol）发出全部遥测数据；因此我们会以 Flow 模式配置 Grafana Agent，用来接收指标、日志与 trace 的 OTLP 入站数据。

*如果你已经配置了本地端点来监听标准 OTLP 端口并把数据转发到 Grafana Cloud（无论通过 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt) 还是 [OpenTelemetry Collector](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/setup/collector/opentelemetry-collector/?pg=blog&plcmt=body-txt)），那么可以跳过这一步。*

按[这些说明](https://grafana.com/docs/agent/latest/flow/setup/install/linux/?pg=blog&plcmt=body-txt)以 Flow 模式安装 Grafana Agent 之后，.NET 集成支持生成相应的 Grafana Agent 配置。输入 API token 名称后，会生成一个新的 API token，以及一份使用该 API token 的 Grafana Agent 配置，从而把 OTLP 数据发送给 Agent。

%3Aquality(90)%2F&w=3840&q=75)

把 Grafana Agent 配置保存为 `/etc/grafana-agent-flow.river`，然后[触发配置重载](https://grafana.com/docs/agent/latest/flow/setup/configure/configure-linux/?pg=blog&plcmt=body-txt)：


```bash
sudo systemctl reload grafana-agent-flow
```

所给配置让 Grafana Agent 监听[默认 OTLP 端口](https://opentelemetry.io/docs/specs/otel/protocol/exporter/#configuration-options) 4317（gRPC）与 4318（HTTP），用于指标、日志与 trace。默认情况下，.NET 自动插桩通过 HTTP 把 OTLP 数据发到 4318 端口。

### 第 2 步：安装并调用 OpenTelemetry 自动插桩包

一个安装脚本可以轻松安装所需的软件包、脚本与配置文件。下载 OpenTelemetry .NET 自动插桩 [1.0.2 版本的安装脚本](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/releases/download/v1.0.0/otel-dotnet-auto-install.sh)后，把环境变量 `OTEL_DOTNET_AUTO_HOME` 设为期望的安装目录，并调用安装脚本：


```bash
wget
https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/releases/download/v1.0.2/otel-dotnet-auto-install.sh
export OTEL_DOTNET_AUTO_HOME="$HOME/.otel-dotnet-auto"
sh otel-dotnet-auto-install.sh
```

此外，我们给 `instrument.sh` 脚本设置执行权限，下一步会用到：


```bash
chmod +x $OTEL_DOTNET_AUTO_HOME/instrument.sh
```

`instrument.sh` 脚本会设置应用启动时初始化自动插桩所需的全部环境变量。下面这条命令假设当前工作目录就是我们要运行的可执行 .NET 包的根目录：


```bash
$OTEL_DOTNET_AUTO_HOME/instrument.sh dotnet run
```

把应用的调用命令作为参数传入时，脚本会在一个已设置好所有必要变量、自动插桩可以初始化的环境中启动应用。

# .NET 应用不再需要手动插桩！

不再需要任何进一步的插桩，不需要向应用添加任何包，也不需要重新编译。.NET 自动插桩组合使用[启动钩子（startup hook）](https://github.com/dotnet/runtime/blob/main/docs/design/features/host-startup-hook.md)、[profiler 钩子](https://learn.microsoft.com/en-us/dotnet/framework/unmanaged-api/profiling/profiling-overview)与[字节码改写（bytecode manipulation）](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/blob/main/docs/design.md#bytecode-instrumentation)来注入并初始化已有的插桩库。

自动插桩可以通过[大量环境变量](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/blob/main/docs/config.md)来配置与定制。这允许你指定默认之外的 OTLP 端点、关闭某些插桩，或启用额外的日志与调试输出。

不过，基于前几步的搭建，默认配置已足以把数据发送到 Grafana Agent。

## 在 Grafana Cloud 中可视化 .NET 应用遥测数据

按上述方式启动应用后，我们应该能在 Grafana Cloud stack 中看到指标。.NET 自动插桩默认会发送大量指标，比如[进程指标](https://github.com/open-telemetry/opentelemetry-dotnet-contrib/tree/main/src/OpenTelemetry.Instrumentation.Process)与[运行时指标](https://github.com/open-telemetry/opentelemetry-dotnet-contrib/tree/main/src/OpenTelemetry.Instrumentation.Runtime)。

%3Aquality(90)%2F&w=3840&q=75)

上面的截图展示的是 [CPU 时间进程指标](https://github.com/open-telemetry/opentelemetry-dotnet-contrib/tree/main/src/OpenTelemetry.Instrumentation.Process#processcputime)，此外还有内存使用、GC 堆大小、GC 回收周期耗时、线程池大小与利用率，以及组件级指标如 HTTP 客户端与服务端请求耗时。

.NET 自动插桩还会转发所有符合所配置日志级别的日志消息，我们可以用 Grafana Cloud Logs（由开源项目 Grafana Loki 驱动）查询所有这些消息：

%3Aquality(90)%2F&w=3840&q=75)

最后，来看看 .NET 自动插桩创建的 trace。用 Grafana Cloud Traces（由开源项目 Grafana Tempo 驱动），我们能找到入站与出站 HTTP 请求的 span，以及出站数据库请求的 span：

%3Aquality(90)%2F&w=3840&q=75)

## 进一步了解 OpenTelemetry 自动插桩

用 OpenTelemetry 给应用做插桩可能因若干原因而有挑战：

- 你需要熟悉 exporter、provider builder、插桩库等基础概念。
- 你需要知道如何为你所用的后端选择并配置 exporter，以及如何为给定应用选择合适的插桩包与版本。
- 启用与排查插桩需要昂贵的重编译与部署循环。
- 很难「只是试一下」，因为配置 OpenTelemetry 很容易变成一项耗时数小时（甚至数天）的任务。

自动插桩试图消除插桩的痛苦。这些步骤不需要改动任何代码，你也能轻松把该搭建接入现有部署流程，比如接上 Grafana Cloud 以完整查看 .NET 应用的健康状态与性能。

虽然有些用户可能更偏爱[手动插桩](https://opentelemetry.io/docs/instrumentation/net/manual/)以获得完全的控制与灵活性，但 OpenTelemetry .NET 自动插桩提供了一种极佳方式，用最小投入从 .NET 应用发出高质量遥测数据。

想了解深入的技术文档与进阶用例，请参考官方的 [OpenTelemetry .NET 自动插桩文档](https://opentelemetry.io/docs/instrumentation/net/automatic/)。

下图示意这条采集链路的走向：

```
  ┌──────────────────────────────────────┐
  │  .NET 6.0 应用（源码零改动）          │
  │  dotnet run 由 instrument.sh 包装     │
  │   ├─ startup hook                    │
  │   ├─ profiler hook                   │
  │   └─ bytecode 改写 → 注入插桩库       │
  └────────────────┬─────────────────────┘
                   │ OTLP/HTTP → :4318（默认）
                   │ （也可走 gRPC :4317）
                   ▼
  ┌──────────────────────────────────────┐
  │  Grafana Agent（Flow 模式）           │
  │  /etc/grafana-agent-flow.river        │
  │  otlp receiver → 批处理 → 远端写入     │
  └────────────────┬─────────────────────┘
                   │ 携带 API token
                   ▼
  ┌──────────────────────────────────────────────────────────────┐
  │  Grafana Cloud                                               │
  │   ├─ Metrics（Prometheus 兼容）→ CPU/内存/GC/线程池指标        │
  │   ├─ Logs（Loki 驱动）→ 按日志级别的全部消息                   │
  │   └─ Traces（Tempo 驱动）→ 入站/出站 HTTP、数据库请求 span     │
  └──────────────────────────────────────────────────────────────┘
```

关键点在于应用侧「零改动」：插桩通过运行时钩子和字节码改写注入，而不是编译期依赖。

> 💡 **译注**：自动插桩（auto-instrumentation）与手动插桩不是替代关系。自动插桩只能覆盖通用框架层面的调用（HTTP、数据库、gRPC 等），业务语义（比如一次下单的关键阶段）仍需手动加 span 才能看清楚。常见做法是先用自动插桩铺底，再用手动插桩补关键业务路径。

*Grafana Cloud 是上手指标、日志、trace 与 dashboard 最省事的方式。我们有慷慨的永久免费套餐，且各种场景都有对应套餐。现在就免费注册吧！*

---

## 总结

**关键结论**

- 所给配置让 Grafana Agent 监听默认 OTLP 端口 4317（gRPC）与 4318（HTTP），用于指标、日志与 trace
- 默认情况下，.NET 自动插桩通过 HTTP 把 OTLP 数据发到 4318 端口
- %3Aquality(90)%2F&w=3840&q=75)

**行文脉络**

- 为 .NET 应用配置 OpenTelemetry 自动插桩
- 在 Grafana Cloud 中可视化 .NET 应用遥测数据
- 进一步了解 OpenTelemetry 自动插桩

*（本段由正文结构与核心要点自动整理。）*
