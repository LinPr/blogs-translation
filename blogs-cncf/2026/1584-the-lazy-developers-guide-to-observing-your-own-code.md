# 懒开发者指南：观测自己的代码

> 原文标题：The lazy developer’s guide to observing your own code
> 原文链接：https://www.cncf.io/blog/2026/08/25/the-lazy-developers-guide-to-observing-your-own-code/
> 发布日期：2026-08-25
> 原文作者：Adriana Villela（OTel 社区经理、CNCF Ambassador）、Diana Todea（OTel 文档 Approver、CNCF Ambassador）

---

## 核心要点

- 开发者被要求「左移」到可观测性，但真正的收益方是开发者自己：调试时间下降、交付变快、上生产前就能发现慢路径与隐藏重试。
- 官方零代码（auto）插桩已覆盖 Java、.NET、Python、JavaScript、PHP、Go 六种语言；Rust 和 Elixir 仍无零代码支持，只能手写。
- 四个高频痛点都被受访开发者点名：依赖各语言 SIG 的推进速度、缺少 auto 插桩、可选方案太多（SDK / eBPF / 编译期）、公共 API 稳定性与高基数属性带来的 metrics 基数问题。
- 插桩优先顺序：先零代码，再用手写补业务语义；用 ODD（Observability-Driven Development）在写代码的当下插桩，而不是一周后回头补。
- 一个 20 行左右的 Collector 配置就能在本地看到效果：`otlp` receiver + `debug` exporter + `spanmetrics` connector，把 span 时长变成 metrics，用来定位延迟。
- 三个开源本地查看器（OTel Desktop Viewer、otel-tui、OTel Front）都用 Docker 跑，只有 OTel Front 需要以 OTLP gRPC 接入才成功，OTel Desktop Viewer 仅支持 traces。

## 导读

这篇文章回答一个很实际的问题：如果插桩看起来只是给 SRE 干活，开发者凭什么要花时间？作者是 OTel 社区和文档侧的两位维护者，她们先列出可观测性对开发者的五项直接收益，再把开发者对插桩的抱怨原样摆出来——依赖 SIG、没有 auto 插桩、选项过多、API 不稳定与基数问题——然后给出可执行的路径：先零代码、再手写补语义、边写边插、优先给「有意义的工作单元」加 span。后半篇是实操：一份最小 Collector 配置加上三个开源本地查看器，让「不想搭一整套后端」的开发者也能在本机看到 trace。

---

开发者被越来越多地要求「左移」，这早已不是秘密。好像总有新东西需要左移。现在，开发者被要求把可观测性也左移。这意味着除了其他所有必须做的事之外，他们还得多走一步：用 [OpenTelemetry](https://opentelemetry.io/) 给自己的应用代码插桩，让它变得可观测。

这看起来没有必要，是额外的工作。[开发者为什么要在意可观测性](https://www.dynatrace.com/news/blog/observability-is-a-team-sport/)？毕竟，可观测性不是 SRE 的地盘吗？而且，如果给应用代码加插桩只是让 SRE 受益，那又有什么意义？

*开发者能得到什么？*

## 可观测性对开发者有什么好处？

如果被要求给代码插桩，你大概会想：*这会给工作量增加多少时间*？毕竟应用插桩意味着往代码里加 traces、logs、metrics，让它更可观测——也就是更多要维护的代码，随之而来的是复杂度、bug 和技术债。

这话没错，但先看看可观测性能给开发者带来什么。

#### 1. 缩短调试时间

没人喜欢花上好几个小时去追一个恶心的 bug。

#### 2. 加速开发与部署

调试更快，意味着功能能更快写完、更快上线。

#### 3. 提升代码质量

插桩会暴露慢路径、隐藏的重试和奇怪的边界情况，这些都能在代码上生产**之前**处理掉。

#### 4. 帮助理解分布式系统

微服务*无处不在*，与它们打交道就意味着面对许多活动部件，行为往往不可预测。可观测性帮助开发者看清服务内部以及服务之间到底发生了什么。

#### 5. 帮我们看懂 vibe coding 出来的应用

不管你喜不喜欢，AI 正在被用于软件开发，而它产出的代码质量参差不齐（翻译一下：其中一部分完全是垃圾）。让代码可观测，有助于理清这团不太优秀的代码织成的网。

理解可观测性如何帮到开发者只是第一步。接下来是[插桩](https://opentelemetry.io/docs/concepts/instrumentation/)，也就是把「值得记录的事情」翻译成遥测信号的过程。

## 插桩的痛点

开发者天生「懒」，而这是好事——正是这种懒驱动他们去自动化，去为棘手问题发明新解法。但开发者手上的事已经够多了，他们就是不愿意再承担给应用代码插桩带来的额外工作和开销。

我们和几位开发者聊了聊插桩，他们分享了一些痛点。

#### 痛点 #1

*「取决于那个 SDK 社区各自的投入」*

OpenTelemetry 支持的每种语言都有一个[专项兴趣小组（SIG）](https://en.wikipedia.org/wiki/Special_interest_group)，对应语言专属 API 和 SDK 的开发。Java 的人做 Java API 和 SDK，Python 的人做 Python API 和 SDK，以此类推。有的 SIG 贡献者多，有的少；有的人能投入的时间也比别人多。此外，一个问题被解决所需的时间也因 SIG 而异。

#### 痛点 #2

「如果没有 auto 插桩，开发者手动插桩会很痛苦」

OpenTelemetry 为[部分语言提供了零代码（auto）插桩](https://opentelemetry.io/docs/zero-code/)。而 Rust、Elixir 这类语言没有零代码插桩支持，开发者只能从零开始，插桩的难度因此陡增。后文还会更详细地谈零代码插桩。

#### 痛点 #3

「插桩选项太多：SDK、eBPF、编译期。而且这些项目还不够成熟。」

OpenTelemetry 生态非常庞大，活动部件很多。而且并非所有部件都以同样的速度前进，开发者很难跟上。

#### 痛点 #4

「公共 API 稳定性、升级项目依赖很痛苦、插桩太啰嗦、高基数属性带来的 metrics 基数是大问题」

OpenTelemetry 这些年确实经历了成长的烦恼：项目依赖方面有挑战，从零开始插桩也有挑战。

### 也有好消息！

但事情并不全是灰暗的。抛开挑战不谈，OpenTelemetry 有两大优势。第一是灵活性：它高度可定制、可扩展，因而面向未来。

第二大优势是社区。它得到了大多数主流可观测性厂商（包括我们各自的雇主）的支持。有人日复一日地在 OpenTelemetry 上工作，收集终端用户反馈，持续改进项目。事实上，项目里专门有 [OpenTelemetry Developer Experience](https://cloud-native.slack.com/archives/C01S42U83B2) 和 [OpenTelemetry Contributor Experience](https://cloud-native.slack.com/archives/C06TMJ2R0SK) 两个小组，目的就是让 OpenTelemetry 用起来更顺手。

## 让 OpenTelemetry 插桩真正为你所用

如果 OpenTelemetry 和可观测性对你来说都是新东西，一上来就用 OpenTelemetry 给应用插桩确实很容易被淹没。下面这些事，开发者现在就可以做，而不至于感到不堪重负。

### 插桩建议

先从一些好实践讲起。

#### 1- 从零代码插桩开始

零代码插桩不需要开发者改自己的源码。它用 shim 或字节码插桩 agent，在运行时或编译期拦截应用调用的常见第三方库和框架，从而加上插桩。截至本文写作时，零代码插桩支持 [Java](https://opentelemetry.io/docs/zero-code/java/)、[.NET](https://opentelemetry.io/docs/zero-code/dotnet/)、[Python](https://opentelemetry.io/docs/zero-code/python/)、[JavaScript](https://opentelemetry.io/docs/zero-code/js/)、[PHP](https://opentelemetry.io/docs/zero-code/php/) 和 [Go](https://opentelemetry.io/docs/zero-code/go/)。

零代码插桩并不完美，仍然需要[基于代码（手动）的插桩](https://opentelemetry.io/docs/concepts/instrumentation/code-based/)去补洞，但它是很好的起点——尤其是在你根本不知道*从哪里、怎么*开始的时候。

#### 2- 用手动插桩补齐缺口

如果你的语言有零代码插桩，那它是很好的起点。但仅有它不够：零代码插桩覆盖不到对*你的*应用重要的东西。这正是[基于代码（手动）插桩](https://opentelemetry.io/docs/concepts/instrumentation/code-based/)补位的地方。基于代码的插桩要求开发者往自己的代码里加 traces、metrics、logs、上下文传播、属性等等。

#### 3- 实践可观测性驱动开发（ODD）

可观测性驱动开发（Observability-Driven Development，ODD）是指：写新代码的同时就把它插桩。

趁代码还在脑子里的时候插桩，更容易判断到底什么需要被观测。对开发者来说这一点很关键——隔一天或一周再回头插桩，很多东西已经不新鲜了。

#### 4- 别怕用 AI 辅助插桩！

AI 是个改变游戏规则的东西，用对了能实打实省时间。稍后会细说。

## 该插桩什么

准备好动手之后，到底*该*插什么？从 traces 开始。

#### 1- 给有意义的工作单元加 span

从 A 点到 B 点之间发生了什么？traces 通过讲述一次请求的故事来回答这个问题。一条 trace 由 span 组成，span 代表工作单元。刚开始插桩时，很容易想给每一个微小的方法调用都加 span，结果是一堆噪音，反而漏掉重点。应当聚焦在「有意义的工作单元」上，例如：

- 入站请求，如 HTTP 调用
- 到 DB 缓存、API、消息队列的出站调用
- 业务关键操作

#### 2- 在 logs 里记录重要事件

traces 讲的是服务内部和跨服务发生的整体故事，而 logs 帮我们理解某个具体时刻发生的具体事情，为开发者提供额外上下文。基于这一点，开发者写 log 时应该解释*为什么*某件事发生了，包括记录：

- 错误
- 校验失败
- 重试与降级路径
- 安全相关事件，例如认证失败、权限被拒

#### 3- 记录延迟 metrics

写出高性能代码对开发者很重要。在终端用户期望应用即时响应、并且会毫不犹豫地关掉卡顿应用和网站的时代，这一点尤其重要。比如你写购物车功能，「加入购物车并结算」体验里每一步的响应时间都应该是毫秒级而不是秒级。这就是记录延迟 metrics 的意义：它能帮你定位某个请求为什么比平常更慢。

#### 4- 给自研框架和库插桩

你的大部分代码大概率都会经过它们，所以覆盖度会相当不错。

#### 5- 不要慌

OpenTelemetry 项目我们最喜欢的一点，是有一个庞大的实践社区可供使用：[官方文档](https://opentelemetry.io/)、[OpenTelemetry YouTube 频道](https://youtube.com/@otel-official)、厂商博客、个人博客、[newsletter](https://o11y.news/)。[CNCF Slack](https://communityinviter.com/apps/cloud-native/cncf) 上还有一个活跃繁荣的 [OpenTelemetry 社区](https://opentelemetry.io/community/)……而且大家都很友好，愿意帮忙。

## AI 辅助插桩

前面说过，AI 可以也应该被用来帮我们给代码插桩。

Adriana 做了 16 年 Java 开发者，2001 年入行，远早于 AI 助手的年代。那些年如果有个 AI 编码助手，绝对是件好事！

Diana 则是 SRE 背景。她发现，动手试不同的 SDK，对真正理解插桩在底层怎么工作至关重要。许多语言的 API/SDK 仍在演进，在 OpenTelemetry 特性支持上[处于不同的成熟阶段](https://opentelemetry.io/docs/languages/)。在她的 OpenTelemetry 插桩学习过程中，AI 辅助插桩在加速探索、减少摩擦方面特别有帮助。她试过的更多细节和示例可以在她的 [GitHub 仓库](https://github.com/didiViking/OTel-Devoxx-demos)里找到。

从我们两个不同视角可以看出，用 AI 帮你给代码插桩确实是个改变游戏规则的做法，无论你是在实践 ODD 还是在给遗留代码插桩，它都能让整个插桩旅程少很多压力。前提是……用得对。

以下是使用 AI 编码助手辅助 OpenTelemetry 插桩时值得记住的几点。

#### 1- 指令要具体

尽可能提供完整上下文，包括：

- **角色**：你（编码助手）是一名 Java 软件开发者
- **目标**：我已经加了一些零代码 OpenTelemetry 插桩。请给这段代码补充一些手写插桩
- **输入**：代码在 X 目录。代码用 Y 语言插桩。附上相关文档和/或代码示例的链接
- **输出**：用 X 语言写的手动 OpenTelemetry 插桩（traces、logs、metrics）

#### 2- 挑战你的 AI agent

- 让它解释自己的决定和推理。
- 建一个 [LLM-as-judge](https://en.wikipedia.org/wiki/LLM-as-a-Judge) agent，去挑战插桩 agent 做出的决定。
- 如果可能，给「judge」agent 换一个不同的模型。

#### 3- 迭代

编码一直是迭代过程，和 AI 一起编码也不例外。不要害怕尝试不同的做法。把有效的部分打磨好，把无效的丢掉。

## 面向开发者的可观测性工具

有一条清晰的插桩路径只是一半。同样重要的是有工具帮开发者解读遥测数据。

### 面向开发者的 OpenTelemetry Collector

从 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 开始。OpenTelemetry Collector 是一个厂商中立的 agent，用于从多个来源接收 OpenTelemetry 信号（traces、logs、metrics）、按需处理数据，并导出到一个或多个目的地。

作为开发者，你可能会想：我为什么要自己搭一个 Collector 实例？平台工程团队通过自助工具给我配好不就行了？话虽如此，我们强烈认为开发者有必要在较高层面理解 Collector 怎么工作、怎么配置，因为它是 OpenTelemetry 生态里太关键的组件。而且，老话说得好：知识就是力量。

Collector 由以下组件构成：

- **Receivers**：接收应用和基础设施遥测。
- **Processors**：可以增删属性、脱敏、采样等。
- **Exporters**：可以同时把遥测数据发送到一个或多个目的地。

Pipeline 通过把 receiver、processor、exporter 连接起来，定义数据在 Collector 内如何流动。traces、logs、metrics 各自需要一条 pipeline。虽然可以有多条 traces / logs / metrics pipeline，但开发用途上每种一条就够。

此外，Collector 还有 **connectors**，用于「连接」两条 pipeline：在一条 pipeline 里当 receiver，在另一条里当 exporter。

在非开发场景里，Collector 的配置可以玩得非常花。但对开发用途，我们只关心两件事：

- 接收应用遥测
- 导出应用遥测

我们不需要任何 processor。不过我们想要一个 connector，稍后细说。

下面是一份简单的、对开发者友好的 Collector 配置：

```
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

exporters:
  debug:
    verbosity: detailed

connectors:
  spanmetrics:

service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [debug, spanmetrics]

    metrics:
      receivers: [otlp, spanmetrics]
      exporters: [debug]

    logs:
      receivers: [otlp]
      exporters: [debug]
```

重要组件：

- [**OTLP Receiver**](https://github.com/open-telemetry/opentelemetry-collector/blob/main/receiver/otlpreceiver/README.md)：通过 gRPC 或 HTTP 接收应用遥测数据
- [**Debug Exporter**](https://github.com/open-telemetry/opentelemetry-collector/blob/main/exporter/debugexporter/README.md)：把遥测数据输出到 Collector 的控制台（stdout）
- [**SpanMetrics Connector**](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/connector/spanmetricsconnector)：在 traces pipeline 里当 exporter，计算 OpenTelemetry span 的时长；然后在 metrics pipeline 里当 receiver，把这些 span 时长送出去。如果某个 span 突然比平常慢，它就能帮开发者发现延迟问题
- [**Pipelines**](https://opentelemetry.io/docs/collector/architecture/#pipelines)：traces、logs、metrics 各一条独立 pipeline

用 debug exporter 把遥测送到 Collector 的问题是，你得到的是这样的文本输出：

> 原文此处为截图：用 OpenTelemetry Collector 的 Debug Exporter 输出的遥测。

这类纯文本输出让排障变得困难，尤其是当你习惯了用 IDE 插件辅助调试的时候。如果有个本地工具能把 OpenTelemetry 信号可视化，是不是更好？

幸运的是，我们找到了三个这样的工具，全部开源，下面逐一探索：

- [OTel Desktop Viewer](https://github.com/CtrlSpice/otel-desktop-viewer)
- [otel-tui](https://github.com/ymtdzzz/otel-tui)
- [OTel Front](https://github.com/mesaglio/otel-front)

在逐个展开之前，可以先看这张对比表，建立整体印象：

|  |  |  |
| --- | --- | --- |
| **工具名** | **支持的信号** | **功能** |
| OTel Desktop Viewer | 仅 traces | 仅 traces，Web UI |
| otel-tui | traces、logs、metrics | traces、logs、metrics，服务地图，文本 UI |
| OTel Front | traces、logs、metrics | traces、logs、metrics，概览页（不可点击），Web UI |

如果你想自己更深入地试这些工具，可以看[我们的 GitHub 仓库](https://github.com/avillela/otel-for-devs)，里面用一个简单的 [Java 客户端/服务端应用](https://opentelemetry.io/docs/languages/java/getting-started/)（加了些额外的东西）来产生遥测。

由于 OpenTelemetry Collector 和我们探索的这三个桌面可视化工具都能用 Docker 运行，我们用 [Docker Compose](https://docs.docker.com/compose/) 来管理并配置它们。

下面是三个工具合并后的 Docker Compose：

```
services:
  otel-collector:
    image: otel/opentelemetry-collector-contrib:0.149.0
    container_name: otelcol
    ports:
      - "4317:4317"
      - "4318:4318"
    volumes:
      - ./otel-collector/otelcol-config.yaml:/etc/otelcol-config.yaml
    command: ["--config=/etc/otelcol-config.yaml"]
    networks:
      - otel-network

  otel-desktop-viewer:
    image: ghcr.io/ctrlspice/otel-desktop-viewer:v0.2.5-arm64
    container_name: otel-desktop-viewer
    ports:
      - "8000:8000"
      - "4418:4318"
    networks:
      - otel-network

  otel-tui:
    image: ymtdzzz/otel-tui:latest
    container_name: otel-tui
    stdin_open: true
    tty: true
    entrypoint: ["/otel-tui"]
    ports:
      - "4518:4318"
    networks:
      - otel-network

  otel-front:
    image: ghcr.io/mesaglio/otel-front:latest
    container_name: otel-front
    ports:
      - "8001:8000"
      - "4618:4318"
      - "4617:4317"
    networks:
      - otel-network

networks:
  otel-network:
    driver: bridge
```

以及对应的 OTel Collector `config.yaml`：

```
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

exporters:
  debug:
    verbosity: detailed
  otlphttp/otel-desktop-viewer:
    endpoint: http://otel-desktop-viewer:4318
  otlphttp/otel-tui:
    endpoint: http://otel-tui:4318
  otlp/otel-front:
    endpoint: http://otel-front:4317
    tls:
      insecure: true
    compression: none

connectors:
  spanmetrics:

service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [debug, spanmetrics, otlphttp/otel-desktop-viewer, otlphttp/otel-tui, otlp/otel-front]

    metrics:
      receivers: [otlp, spanmetrics]
      exporters: [debug, otlphttp/otel-tui, otlp/otel-front]

    logs:
      receivers: [otlp]
      exporters: [debug, otlphttp/otel-tui, otlp/otel-front]
```

{{< figure src="/images/posts/cncf/1584-the-lazy-developers-guide-to-observing-your-own-code/01-pipeline.svg"
    caption="开发用最小配置：应用只发 OTLP，traces pipeline 上挂 debug exporter 与 spanmetrics connector，span 时长被转成 metrics 后进入独立的 metrics pipeline。" >}}

### OTel Desktop Viewer

[OTel Desktop Viewer](https://github.com/CtrlSpice/otel-desktop-viewer) 是一个查看 OpenTelemetry traces 的桌面工具，项目始于 2022 年 10 月。

下面是运行 OTel Desktop Viewer 的 docker-compose.yaml 片段：

```
services:
  otel-desktop-viewer:
    image: ghcr.io/ctrlspice/otel-desktop-viewer:v0.2.5-arm64
    container_name: otel-desktop-viewer
    ports:
      - "8000:8000"
```

注意：

- OTel Desktop Viewer 运行在 `8000` 端口，可通过 `http://localhost:8000` 访问。
- OTel Desktop Viewer 在容器端口 `4318` 上接收遥测数据。
- 如果你在 AMD64 机器上运行，把 `otel-desktop-viewer.image` 的版本改成 `v0.2.5-amd64`。

接下来，按下面代码片段，在 Collector 的 `config.yaml` 里为 OTel Desktop Viewer 加一个 [OTLP HTTP exporter](https://github.com/open-telemetry/opentelemetry-collector/blob/main/exporter/otlphttpexporter/README.md)，其中 `otel-desktop-viewer` 是该工具的 Docker 容器名。

```
exporters:
  otlphttp/otel-desktop-viewer:
    endpoint: http://otel-desktop-viewer:4318

service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [debug, spanmetrics, otlphttp/otel-desktop-viewer]
```

注意：

- `otlphttp/otel-desktop-viewer` 只加到了 traces pipeline。这是因为它只支持 traces；如果加到 metrics 或 logs pipeline，它会启动失败。

下面是 OTel Desktop Viewer 的一条示例 trace 输出：

> 原文此处为截图：OTel Desktop Viewer 的 span 视图。

点击某个 span 会展开各种 span 属性和 span 事件（如果有）。

### otel-tui

[otel-tui](https://github.com/ymtdzzz/otel-tui) 是一个终端里的 OpenTelemetry 查看器，灵感来自 OTel Desktop Viewer，项目始于 2024 年 3 月。

下面是运行 otel-tui 的 `docker-compose.yaml` 片段：

```
services:
  otel-tui:
    image: ymtdzzz/otel-tui:latest
    container_name: otel-tui
    stdin_open: true
    tty: true
    entrypoint: ["/otel-tui"]
    ports:
      - "4518:4318"
    networks:
      - otel-network
```

注意：

- 运行 otel-tui 必须执行以下命令：

```
docker compose up otel-tui -d (run as a daemon process)
docker compose attach otel-tui (start the tool)
```

- otel-tui 在容器端口 `4318` 上接收遥测数据。

接下来，按下面片段，在 Collector 的 `config.yaml` 里为 otel-tui 加一个 [OTLP HTTP exporter](https://github.com/open-telemetry/opentelemetry-collector/blob/main/exporter/otlphttpexporter/README.md)，其中 `otel-tui` 是该工具的 Docker 容器名。

```
exporters:
  otlphttp/otel-tui:
    endpoint: http://otel-tui:4318

service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [debug, spanmetrics, otlphttp/otel-tui]

    metrics:
      receivers: [otlp, spanmetrics]
      exporters: [debug, otlphttp/otel-tui]

    logs:
      receivers: [otlp]
      exporters: [debug, otlphttp/otel-tui]
```

与 OTel Desktop Viewer 不同，otel-tui 支持 traces、logs 和 metrics。它还有一个 Topology 视图，展示各 OpenTelemetry 服务之间的关系。界面看起来像一个图形化命令行工具，靠键盘导航。

导航方式：

- 用 tab 在 traces、logs、metrics 视图之间切换
- 在每个视图内用上下方向键查看具体遥测
- 用 d 在对应视图里查看某条 trace、log 或 metric 的详情

Traces 视图：

> 原文此处为截图：otel-tui 的 span 视图。

Logs 视图：

> 原文此处为截图：otel-tui 的 logs 视图。

Metrics 视图：

> 原文此处为截图：otel-tui 的 metrics 视图。

Topology 视图：

> 原文此处为截图：otel-tui 的拓扑视图。

### OTel Front

[OTel Front](https://github.com/mesaglio/otel-front) 是一个查看 OpenTelemetry traces、logs、metrics 的桌面工具，项目始于 2025 年 11 月。

下面是运行 OTel Front 的 `docker-compose.yaml` 片段：

```
services:
  otel-front:
    image: ghcr.io/mesaglio/otel-front:latest
    container_name: otel-front
    ports:
      - "8001:8000"
      - "4618:4318"
      - "4617:4317"
    networks:
      - otel-network
```

注意：

- OTel Front 在容器端口 `8000` 上运行，映射到宿主机端口 `8001`，以避免与同时运行的 OTel Desktop Viewer 冲突。可通过 `http://localhost:8001` 访问。
- OTel Front 用容器端口 `4317`（HTTP）和 `4318`（gRPC）接收遥测数据。

接下来，按下面片段，在 Collector 的 `config.yaml` 里为 OTel Front 加一个 [OTLP gRPC exporter](https://github.com/open-telemetry/opentelemetry-collector/blob/main/exporter/otlpexporter/README.md)，其中 `otel-front` 是该工具的 Docker 容器名。

```
exporters:
  otlp/otel-front:
    endpoint: http://otel-front:4317
    tls:
      insecure: true
    compression: none

service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [debug, spanmetrics, otlp/otel-front]

    metrics:
      receivers: [otlp, spanmetrics]
      exporters: [debug, otlp/otel-front]

    logs:
      receivers: [otlp]
      exporters: [debug, otlp/otel-front]
```

注意：

- 根据项目 README，[OTel Front 应该同时接受 gRPC 和 HTTP 的遥测数据](https://github.com/mesaglio/otel-front#quick-start)；但我们只让它通过 gRPC 跑通了，所以才用了 OTLP gRPC exporter。
- 与 OTel Desktop Viewer 不同，OTel Front 支持 traces、logs 和 metrics。

下面是 trace 视图，会展示关联的 logs、span 事件和 span 属性：

> 原文此处为截图：OTel Front 的 traces 视图。

下面是 logs 视图：

> 原文此处为截图：OTel Front 的 logs 视图。

下面是 metrics 视图：

> 原文此处为截图：OTel Front 的 metrics 视图。

它还有一个 dashboard 视图：

> 原文此处为截图：OTel Front 的 dashboard 视图。

遗憾的是，dashboard 不可点击——你不能点一个最近的 trace 跳到 traces 视图。

{{< figure src="/images/posts/cncf/1584-the-lazy-developers-guide-to-observing-your-own-code/02-viewers.svg"
    caption="一份 Collector 配置同时扇出到三个本地查看器：前两者走 OTLP HTTP，OTel Front 走 OTLP gRPC，各自的端口与支持的信号不同。" >}}

> 💡 **译注**：为什么本地查看器值得单独占一节？因为「有没有反馈」决定了插桩会不会被坚持下来——把遥测发到一个 SaaS 后端，等于把调试回路拉长到「发版 → 等数据 → 登后台查」，而 debug exporter 的 stdout 文本又基本没法读。这三个工具把「Collector 里流过的信号」直接摊在本机，插桩改一行就能立刻看到 span 长什么样、属性有没有丢，这是零代码插桩之后最省力的一次正反馈。

## 面向开发者的 OpenTelemetry 工具仍有挑战

市面上有这么多 OpenTelemetry 桌面工具（而且都是开源的），我们觉得非常好。但在使用过程中也确实遇到了一些挑战：

**易用性与搭建**：这些工具的搭建有点麻烦。由于我们已经比较熟悉 OpenTelemetry Collector 和 Docker，很快就能跨过这些坎。如果你对这两者不熟，可能会更棘手一些……不过[我们的 GitHub 仓库应该能帮上忙](https://github.com/avillela/otel-for-devs)！

**第三方工具**：由于它们是第三方开源工具，你只能依赖别人维护。或者，如果你足够有胆量，就自己贡献：加新特性或者修 bug，想让问题及时解决就得自己动手。

**OpenTelemetry 特性对齐**：这些工具也未必跟上了 OpenTelemetry API 和 SDK 的最新版本，所以行为可能不完全符合预期。

话虽如此，这些工具存在并且还在被持续开发，说明确实有需求和市场。连 JetBrains 都入场了，为 [Rider](https://www.jetbrains.com/rider/) 提供了 [JetBrains OTel 插件](https://plugins.jetbrains.com/plugin/27488-opentelemetry)。遗憾的是 Rider 是 .NET IDE，[所以除非你是 .NET 开发者，否则用不上](https://plugins.jetbrains.com/plugin/27488-opentelemetry/reviews#128864)。

如果这些桌面工具不合你口味，也可以直接使用 [OpenTelemetry Demo App 所用的那些开源可观测性工具](https://opentelemetry.io/docs/demo/screenshots/)。问题在于 demo app 对 traces、logs、metrics 用的是不同工具，把这些工具配好、并把 Collector 配置调对可能要花不少时间。（不过你可以把 [GitHub 上的 OpenTelemetry Demo App 仓库](https://github.com/open-telemetry/opentelemetry-demo)当指南。）好消息是，配好一次之后就不用再配了。

另一个选择是走 SaaS 厂商路线。如果你的公司已经在生产环境用 OpenTelemetry，很可能已经买了[某个 OpenTelemetry 兼容厂商](https://opentelemetry.io/ecosystem/vendors/)的 license，也就是说你可以向经理申请一个。这条路线的挑战是：

- 取决于 license 协议，你可能申请不到
- 大厂工具的学习曲线更陡

不过，你是有选择的。

## 最后几点想法

我们毫不怀疑，开发者应该用 OpenTelemetry 给应用插桩，以便排查自己的代码。如前面所说，用 OpenTelemetry 插桩：

- 缩短调试时间
- 加速开发与部署
- 提升代码质量
- 帮助理解分布式系统
- 帮我们看懂 vibe coding 出来的应用

但最重要的是，这件事*一直*都重要。仔细想想，开发者早就在做可观测性了——用 logs、stack trace、profiling 工具。只是我们那时候不这么叫它。

---

## 总结

- **插桩的受益方首先是写代码的人**。调试时间、交付速度、代码质量、分布式系统的可理解性，这四件事都直接落在开发者自己的日常里；把它当成「帮 SRE 干活」是认知错位。
- **路径要分层**：先零代码插桩拿到框架和库的免费覆盖（Java、.NET、Python、JavaScript、PHP、Go），再用手写插桩补业务语义；Rust、Elixir 没有零代码支持，只能从手写开始，这属于语言生态的现实差异而不是个人能力问题。
- **插桩的粒度比数量重要**。给每个小方法加 span 只会制造噪音，真正该覆盖的是入站请求、出站调用（DB / 缓存 / API / 消息队列）和业务关键操作；log 应该回答「为什么发生」，所以错误、校验失败、重试降级、安全事件是首选。
- **AI 辅助插桩的关键在用法**：把角色、目标、输入、输出四段上下文写清楚，再用另一个模型做 judge 挑战它的决定，然后迭代。把它当「一键生成」用，产出的大概率是看起来对但属性全错的插桩。
- **本地闭环能显著降低坚持成本**：一份约 20 行的 Collector 配置（`otlp` receiver + `debug` exporter + `spanmetrics` connector）就足以在本机看到 trace 并得到延迟 metrics；三个开源查看器各有取舍——OTel Desktop Viewer 只支持 traces，otel-tui 是终端 UI 带拓扑视图，OTel Front 是 Web UI 但 dashboard 不可点击，且实测只能用 OTLP gRPC 接入。
- **一句话**：可观测性不是新工作，只是给「用日志和 stack trace 排查自己代码」这件事起了个名字，并把它提前到了写代码的那一刻。
