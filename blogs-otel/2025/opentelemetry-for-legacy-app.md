# 你的关键遗留应用是个黑盒？5 分钟内改变它！

> 原文标题：Your Critical Legacy App is a Black Box? Let's Change That in 5 Minutes!
> 原文链接：https://opentelemetry.io/blog/2025/opentelemetry-for-legacy-app/
> 发布日期：2025

---

## 核心要点

- 示例使用 C 应用启动 JVM 处理任务的遗留模式
- 重写或迁移需要数月甚至数年
- 需要可见性但不想冒险修改代码
- 为非云原生系统提供强大的解决方案

## 导读

几乎每家成熟企业里都有那么一个系统。它在角落里运行着，年复一年地执行着关键功能。它很可靠，但也是一个完完全全的黑盒。没有人愿意碰它，生怕把它弄坏，而最初开发者早已离去。它可能是 90 年代的核心银行账务系统、仓库里的物流路由引擎，或工厂车间的数据聚合器。你知道它能用，因为——嗯，它还没有出过故障……目前为止。（全文分 1 个小节展开。）

---

最终目标很明确：我们需要重写或将此应用迁移到现代、可扩展、可维护的平台上。但这样的项目需要数月甚至数年。在此期间我们怎么办？我们不能在黑暗中运行。

虽然 OpenTelemetry 常因其在现代云原生架构中的作用而受到赞誉，但它的价值不止于此。事实上，它为那些并非云原生的系统提供了一个强大却常被忽视的解决方案。它充当通向现代化的桥梁。通过今天就能让我们对遗留应用获得一定可见性，我们可以降低其运行风险，规划其替代方案，并为其未来构建数据驱动的业务案例。让我们用一个模拟的遗留应用来演示如何做到这一点——而且无需改变它的任何一行代码。

## OpenTelemetry：为遗留代码提供现代可观测性

为了模拟一种常见的遗留模式，我们构建了一个简单的应用。一个用 C 编写的核心可执行程序（模拟系统级进程）启动一个 Java 虚拟机（JVM）来处理特定任务，比如处理一笔交易或一条记录。

流程如下：

```bash
C 应用 (legacy_app) -> 启动 JVM -> 调用 Java 方法处理任务
```

当我们运行 ./legacy_app 时，它能工作。但我们无法回答关键问题：它能跟上业务需求吗？它是否会在日终处理时内存耗尽而崩溃？此应用的减速是否是上周客户投诉的根本原因？

让我们找出答案。

### 第一阶段：基本健康监控（系统稳定吗？）

我们的首要目标是为应用监测生命体征。我们需要查看其 CPU 和内存使用情况，确保它不会即将崩溃。我们可以通过 OpenTelemetry Java agent 来实现，只需使用 JVM 启动参数中的 `-javaagent` 标志将其附加到应用即可。在我们的示例中，可以通过 `_JAVA_OPTIONS` 环境变量来完成。

#### 步骤 1：配置环境

在终端中，我们无需触碰应用本身即可配置 agent。

```bash
# --- 第一部分：基本系统健康配置 ---

# 1. 给我们的服务起一个描述性名称
export OTEL_SERVICE_NAME=legacy-part-processor

# 2. 仅启用指标导出器
export OTEL_METRICS_EXPORTER=otlp

# 3. 将 agent 指向 Collector 的 gRPC 端点
export OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:4317

# 4. 指定 OTLP 协议
export OTEL_EXPORTER_OTLP_PROTOCOL=grpc

# 5. 为 Java 8 启用运行时指标
export OTEL_INSTRUMENTATION_RUNTIME_TELEMETRY_JAVA8_ENABLED=true

# 6. 附加 OpenTelemetry Java agent
export _JAVA_OPTIONS="-javaagent:./opentelemetry-javaagent.jar"
```

> 💡 **译注**：OTLP（OpenTelemetry Protocol）是 OpenTelemetry 的原生传输协议，用于将遥测数据从应用发送到 Collector。此处 `OTEL_EXPORTER_OTLP_PROTOCOL=grpc` 指定使用 gRPC 作为传输方式。

#### 步骤 2：运行未修改的应用并确认其正常工作

```bash
./legacy_app
```

首先，验证遗留应用正在运行。快速查看终端日志，可以看到稳定的信息流，确认进程存活且正常：

```bash
[C Wrapper] Reading new Part ID from assembly line: 3035
[Java Processor] Received Part ID 3035. Fetching processing parameters...
[Java Processor] Part ID 3035 processed successfully.
[C Wrapper] Processing request for Part ID 3035 completed successfully.

[C Wrapper] Reading new Part ID from assembly line: 3036
[Java Processor] Received Part ID 3036. Fetching processing parameters...
[Java Processor] Part ID 3036 processed successfully.
[C Wrapper] Processing request for Part ID 3036 completed successfully.

[C Wrapper] Reading new Part ID from assembly line: 3037
[Java Processor] Received Part ID 3037. Fetching processing parameters...
[Java Processor] Part ID 3037 processed successfully.
[C Wrapper] Processing request for Part ID 3037 completed successfully.
```

应用的数据遵循标准路径：OTel agent 将指标发送到 OpenTelemetry Collector，然后由 Prometheus 抓取并存储。我们再用 Grafana 连接到 Prometheus 进行数据可视化。由于这是一种常见且有完善文档的设置，我们跳过具体配置文件，直接看看这种可见性让我们能看到什么。

#### 步骤 3：构建基本监控仪表板

一切都汇聚到这一刻。我们现在可以前往 Grafana，仅用三个简单查询，就能立即构建第一个仪表板。就这样，我们有了应用的基本监控，涵盖平均 CPU 利用率、平均内存消耗和垃圾回收耗时。

![基本监控仪表板](https://opentelemetry.io/blog/2025/opentelemetry-for-legacy-app/basic-monitoring.png)

结果：获得遗留应用的基础健康指标！

仅此一项更改，我们就建立了可观测性的基础层。关键 JVM 指标立即开始流向后端，提供回答关键运维问题所需的数据：

- **内存使用**：应用是否在泄漏内存？是否会在业务高峰期崩溃？
- **CPU 负载**：进程是否在高量时段跟不上？
- **垃圾回收**：应用中频繁的"暂停"是否导致其他服务的级联超时？

我们已从完完全全的黑盒转变为拥有实时健康仪表板。

### 第二阶段：性能指标（系统高效吗？）

健康是一回事，性能是另一回事。审查代码后，可以看到应用的核心逻辑在 `processTransaction()` 方法中。但静态代码无法回答动态问题。在真实负载下执行需要多长时间？它是瓶颈吗？

#### 步骤 1：更新环境

我们添加更多环境变量，告诉 agent 专门测量此方法。对于无法修改应用源代码的场景，OpenTelemetry 的 Java agent 提供了一个强大的解决方案：[otel.instrumentation.methods.include](https://opentelemetry.io/docs/zero-code/java/agent/annotations/#creating-spans-around-methods-with-otelinstrumentationmethodsinclude)。此设置允许你指示 agent 自动在特定方法周围创建 span。

```bash
# --- 第二部分：应用性能配置 ---

# 1. 启用追踪导出器
export OTEL_TRACES_EXPORTER=otlp

# 2. 告诉 agent 插桩哪个方法
export OTEL_INSTRUMENTATION_METHODS_INCLUDE="LegacyJavaProcessor[processData]"
```

> 💡 **译注**：Span 是分布式追踪的基本单元，代表一个操作的开始和结束。通过让 agent 自动在指定方法周围创建 span，无需修改代码即可获得该方法的执行时间等性能数据。

#### 步骤 2：运行应用并修改现有仪表板

我们现在收集的追踪 span 是更丰富仪表板的原始素材。我们的 OTel Collector 已配置为分析这些 span 并生成应用监控的"黄金信号"。让我们回到 Grafana，为三个核心指标添加图表：每分钟调用数、平均响应时间和每分钟错误数。

![扩展监控仪表板](https://opentelemetry.io/blog/2025/opentelemetry-for-legacy-app/extended-monitoring.png)

结果：获得遗留应用的核心业务 KPI！

OpenTelemetry agent 现在测量每一笔交易。使用带有 spanmetrics 连接器的 OTel Collector，我们获得了关键性能指标：

- **延迟（处理时间）**：我们终于知道处理一笔交易需要多长时间。够快吗？我们是否满足 SLO？
- **吞吐量（每分钟调用数）**：可以看到每分钟处理多少笔交易。系统是否跟得上需求？能应对峰值负载吗？
- **错误率（工作质量）**：我们现在可以追踪业务逻辑本身的健康状况。失败率是多少？能否在问题升级前发现？

### 总结与行动号召

有时，即使是有限的可见性也远比完全盲目好得多。只需几个环境变量和 OpenTelemetry agent 对遗留黑盒进行插桩，你就能获得可操作的洞察——无需冒险修改代码或进行昂贵的全面改造。这不仅仅是技术上的胜利——更是战略上的前进。凭借真实数据，你可以做出更明智的决策，主动解决潜在问题，并在规划未来时建立信心。

即使你最初觉得应用太老旧而不适合使用 OpenTelemetry，也始终值得验证你的技术栈。通常都有办法对其进行插桩——即使是零代码修改。生态系统在不断发展，许多框架和平台现在支持基于 agent 或 sidecar 的插桩，使得从最古老的系统中提取有价值的遥测数据比以往更容易。

记住：今天获得的每一分可见性，都会为你争取时间、弹性和安心——直到你的现代化之旅完成。
