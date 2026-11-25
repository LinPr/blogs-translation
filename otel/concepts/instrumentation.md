# 插桩（Instrumentation）

> 原文: https://opentelemetry.io/docs/concepts/instrumentation/

要使系统具备可观测性，必须对其进行插桩——各组件必须能够发出追踪（traces）、指标（metrics）和日志（logs）等信号。

---

## 两种主要插桩方式

OpenTelemetry 提供两种主要的插桩方式，两者可以结合使用：

### 基于代码的插桩（Code-based）

基于代码的插桩使用各语言官方提供的 API 和 SDK，适用于需要**深度洞察**的场景。开发者可以直接使用 OpenTelemetry API 从应用程序内部生成遥测数据，作为零代码方案的补充。

### 零代码插桩（Zero-code）

零代码插桩适合以下场景：
- 需要快速上手时
- 无法修改目标应用代码时

它从库和运行时环境中收集遥测数据，覆盖"**应用程序边界处**发生的事情"。

---

## 额外优势

- **库的零影响依赖**：库可以将 OpenTelemetry API 作为依赖项，除非同时导入了 SDK，否则对使用该库的应用程序没有任何影响。
- **多种信号处理方式**：每种信号类型都提供多种创建、处理和导出方法。
- **内置上下文传播（Context Propagation）**：跨生成点关联信号的能力已内置其中。
- **资源与插桩范围（Resources & Instrumentation Scopes）**：通过主机、操作系统、Kubernetes 集群等实体对信号进行分组。
- **规范一致性**：每种语言实现都符合 OpenTelemetry 规范。
- **语义约定（Semantic Conventions）**：提供通用命名模式，实现跨代码库和平台的标准化。

---

## 相关页面

| 页面 | 说明 |
|------|------|
| [零代码插桩](#零代码插桩zero-code) | 无需编写代码即可添加可观测性 |
| [基于代码的插桩](#基于代码的插桩code-based) | 基于代码插桩的关键配置步骤 |
| [库插桩](#库插桩libraries) | 为库添加原生插桩 |

---

# 基于代码的插桩（Code-based）

> 原文: https://opentelemetry.io/docs/concepts/instrumentation/code-based/

配置 OTel 基于代码的插桩涉及四个主要阶段：

## 第一步：导入 API 和/或 SDK

是否只需要 API，还是同时需要 API 和 SDK，取决于你正在构建的内容：

- **库（Libraries）**：仅使用 API
- **独立服务（Standalone services）**：需要同时使用 API 和 SDK

> 详细信息请参阅 OTel 规范。

## 第二步：配置 API

在创建任何遥测数据之前，需要先创建 tracer（追踪器）和/或 meter（指标收集器）提供者（provider）：

- 推荐模式是使用**单一默认提供者**
- 从提供者中获取具名的 tracer 或 meter
- 名称应反映正在被插桩的内容（例如库名）
- 同时建议提供版本字符串，例如 `"semver:1.0.0"`

## 第三步：配置 SDK

对于服务进程，必须将 SDK 指向分析后端：

- 建议通过**配置文件**或类似机制以编程方式处理配置
- 每种语言都有对应的调优选项

## 第四步：创建并导出遥测数据

完成配置后，使用 tracer/meter 对象生成 span 和指标事件：

- 对于依赖项，优先使用 OTel 注册表中已有的**插桩库（Instrumentation Libraries）**

### 导出方式

**进程内导出（In-process）：**
- 导入将 OTel 对象转换为 Jaeger 或 Prometheus 等格式的导出器
- 使用 `OTLP`（所有 OTel SDK 支持的有线协议）

**通过 Collector 导出（Via Collector）：**
- 通过 OpenTelemetry Collector 代理数据，它是一个"可作为代理或 sidecar 运行的独立二进制进程"
- Collector 再将数据转发到所选后端

> 除开源后端外，许多厂商也支持直接接收 OTel 数据。

---

# 零代码插桩（Zero-code）

> 原文: https://opentelemetry.io/docs/concepts/instrumentation/zero-code/

本节介绍如何在不修改源代码的情况下为应用程序添加可观测性，适合需要在不接触应用逻辑的情况下获取可见性的运维团队。

## 什么是零代码插桩

零代码插桩将 OpenTelemetry API 和 SDK **注入**到你的应用程序中，"通常以 agent 或类 agent 的安装方式"实现。底层机制因语言而异，包括：

| 机制 | 说明 |
|------|------|
| 字节码操作（Bytecode manipulation） | 在运行时修改已编译的字节码（主要用于 JVM 语言） |
| 猴子补丁（Monkey patching） | 运行时替换或扩展函数/方法（常用于 Python、JavaScript） |
| eBPF | 内核级观测，无需修改应用程序（常用于 Go 等语言） |

## 覆盖范围

零代码插桩对应用程序**使用的库**进行插桩，涵盖：

- HTTP 请求/响应
- 数据库调用
- 消息队列交互

> **注意**：你自己的应用程序代码**不在**覆盖范围内；覆盖应用代码需要使用基于代码的插桩。

## 配置方式

配置通过**环境变量**和语言特定机制（系统属性、初始化方法参数）完成。

**最低要求配置：**

```bash
OTEL_SERVICE_NAME=my-service
```

**其他可配置项：**

| 配置类别 | 说明 |
|---------|------|
| 数据源配置（Data source configuration） | 配置各信号类型的采集行为 |
| 导出器配置（Exporter configuration） | 配置数据导出目标和格式 |
| 传播器配置（Propagator configuration） | 配置上下文传播方式 |
| 资源配置（Resource configuration） | 配置标识服务实体的资源属性 |

还可以配置加载哪些**插桩库（Instrumentation Libraries）**和导出器。

## 支持的语言

| 语言 | 支持状态 |
|------|---------|
| .NET | 支持 |
| Go | 支持 |
| Java | 支持 |
| JavaScript | 支持 |
| PHP | 支持 |
| Python | 支持 |

> 本节主要面向运维角色，希望在不直接使用完整 OpenTelemetry API 的情况下"快速为服务获取一定的可观测性"。

---

# 库插桩（Libraries）

> 原文: https://opentelemetry.io/docs/concepts/instrumentation/libraries/

本节介绍如何直接在库中添加原生插桩，而不是依赖外部插桩库。

## 为什么要进行原生库插桩

原生插桩能够：

- **关联追踪、日志和指标**：实现库代码与应用代码之间的信号关联
- **一致的遥测数据**：通过语义约定确保标准化
- **替代自定义日志钩子**：用标准 OTel API 替代自定义日志/追踪回调

## 语义约定（Semantic Conventions）

遵循已有的语义约定来命名 span、设置属性，并正确设置 `schema_url`。

- 如果你的库尚无对应的约定，请将其**贡献到上游**

## 何时不需要插桩

在以下情况下可以跳过插桩：

- 你的库是一个**薄代理层（thin proxy）**
- OTel **已经**涵盖了底层网络调用
- 没有相关的语义约定可遵循

## API vs SDK 的选择

> **重要原则**：库只应依赖 OTel **API**，而非 SDK。

```
"Unless your application imports the OpenTelemetry SDK,
your instrumentation does nothing"
— 默认情况下是无操作（no-op）
```

这意味着：
- 库使用 OTel API 编写插桩代码
- 如果应用程序未导入 SDK，所有插桩调用都是无操作，**不会产生任何性能开销**
- 应用程序通过导入 SDK 来激活插桩

## 应插桩哪些内容

优先插桩以下位置：

| 插桩目标 | 说明 |
|---------|------|
| 发起网络调用的公共方法 | HTTP 客户端、数据库驱动等 |
| 执行重要 I/O 的公共方法 | 文件操作、消息队列等 |
| 请求/消息处理器 | 服务端接收请求的入口 |

**最佳实践**：对于序列化等活动，优先使用 **span 事件（span events）**，而非创建额外的 span。

## 上下文传播（Context Propagation）

### 入站调用（Incoming calls）

```
1. 通过 Propagator API 提取上下文
2. 将提取到的上下文设置为父 span
```

### 出站调用（Outgoing calls）

```
1. 将当前上下文注入出站消息中（HTTP headers、消息属性等）
```

### 进程内传播（In-process）

- 将 span 设置为活跃（active），以便与日志和嵌套自动插桩关联
- 跨线程/回调时，**显式传播上下文**

## 性能优化

在计算开销较大的属性之前，先检查 span 是否正在记录：

```python
# 示例：避免不必要的计算
if span.is_recording():
    span.set_attribute("expensive.attribute", compute_expensive_value())
```

> 已被采样器丢弃（sampled-out）的 span 不会记录属性，提前判断可以避免无谓的计算开销。

## 错误处理

OTel API 的设计原则：

- **永不抛出异常**
- **吞噬所有异常**

这意味着插桩中的 bug **不会导致应用崩溃**——但这也使得问题在运行时被隐藏。务必进行充分测试。

## 测试建议

| 测试方式 | 说明 |
|---------|------|
| `SpanExporter` Mock | 用于单元测试中捕获导出的 span |
| `SpanProcessor` Mock | 用于验证 span 处理逻辑 |
| 断言导出的 span | 验证 span 的属性、名称、父子关系是否符合预期 |

---

## 总结对比

| 特性 | 零代码插桩 | 基于代码的插桩 | 原生库插桩 |
|------|-----------|--------------|-----------|
| 是否需要修改代码 | 否 | 是 | 是（库内部） |
| 适用对象 | 运维团队 | 开发者 | 库作者 |
| 覆盖范围 | 库和运行时边界 | 应用程序全部代码 | 库本身 |
| 配置方式 | 环境变量 | 代码 + 配置文件 | 代码 |
| 深度 | 较浅（边界级别） | 深（业务逻辑级别） | 深（库内部） |
| API 依赖 | 无需直接使用 | API + SDK | 仅 API |
