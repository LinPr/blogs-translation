# 在 Ruby 中配置 OpenTelemetry

> 原文标题：Configuring OpenTelemetry in Ruby
> 原文链接：https://www.cncf.io/blog/2022/03/29/configuring-opentelemetry-in-ruby/
> 发布日期：2022-03-29
> 原文作者：Scout APM

---

## 核心要点

- 最小可用配置只需三个 Gem（`opentelemetry-sdk`、`opentelemetry-exporter-otlp`、`opentelemetry-instrumentation-all`）加一个初始化文件，用 `OTEL_TRACES_EXPORTER=console` 就能在控制台看到 span。
- `c.use_all` 会自动装上所有可用的插桩库，共约 30 个（截至 2022 年 1 月），未使用的库会被跳过，但日志里会刷出一串 `failed to install` 警告。
- 生产配置应显式 `c.use` 逐个列出插桩，并给 `PG` 插桩传 `db_statement: :obfuscate`，避免把完整 SQL 写进 span 属性。
- `SimpleSpanProcessor` 逐条同步导出，`BatchSpanProcessor` 批量导出——几乎所有场景都该选后者。
- OTLP 端点通过 `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` 指定，本地 Collector 默认端口是 `55681`，路径为 `/v1/traces`。

## 导读

这是一篇偏实操的配置指南：在 Rails 应用里从零接上 OpenTelemetry Ruby SDK。作者按「装 Gem → 最小可用配置 → 精确控制插桩 → 补 Resource 元数据 → 配 Processor 与 Exporter」的顺序一步步推进，最后给出一份可以直接抄的完整初始化文件。读完你能自己写出一份可上生产的 `config/initializers/opentelemetry.rb`，并知道哪些默认值是必须改掉的。

---

OpenTelemetry 正在推动[可观测性数据](https://ter.li/c1xwt6)采集与传输方式的一场革命。关于为什么这是可观测性领域的一个重要拐点，可以看我们那篇 What Is OpenTelemetry 的文章。

本文会带你在一个 Rails 应用里配置 [OpenTelemetry](https://ter.li/726tm9) 的各个 Gem。想进一步了解 OpenTelemetry 与可观测性？[注册](https://ter.li/c1xwt6)成为 Scout 新可观测性产品的 beta 测试者！

## 安装与配置 SDK

第一步是安装 OpenTelemetry 的 Gem：

Gemfile.rb：

```
gem 'opentelemetry-sdk'
gem 'opentelemetry-exporter-otlp'
gem 'opentelemetry-instrumentation-all'
```

config/initializers/opentelemetry.rb：

```
require 'opentelemetry/sdk'
require 'opentelemetry/instrumentation/all'
```

SDK 提供了你与 OpenTelemetry 插桩 Gem、导出器 Gem 交互的接口。Ruby SDK 的 GitHub 仓库在[这里](https://github.com/open-telemetry/opentelemetry-ruby)。

插桩 Gem 提供的代码负责测量你应用中用到的那些流行 Gem 的函数。Ruby OpenTelemetry 插桩的 GitHub 仓库可以在这里找到。截至 2022 年 1 月，大约有 30 个库有开箱即用的插桩。

如果只想在本地控制台看到插桩产生的原始 trace，所需的绝对最小配置是：

config/initializers/opentelemetry.rb：

```
ENV['OTEL_TRACES_EXPORTER'] = 'console'
OpenTelemetry::SDK.configure do |c|
  c.use_all
end
```

这会应用所有可用的插桩库，并跳过你应用中没有使用的库。启动 Rails 应用并发一个请求过去，你就会在控制台看到 OpenTelemetry 记录下来的、格式化（pretty-print）后的 Trace 与 Span。

当然，除了验证插桩与链路追踪是否工作，这并不太实用。你还会注意到，日志里有不少关于插桩失败的告警信息：

```
*** Disabling caching for development environment
=> Booting Puma
=> Rails 6.0.4.4 application starting in development
=> Run `rails server --help` for more startup options
I, [2022-02-01T10:37:28.663031 #1170243]  INFO -- : Instrumentation: OpenTelemetry::Instrumentation::Rack was successfully installed
I, [2022-02-01T10:37:28.677835 #1170243]  INFO -- : Instrumentation: OpenTelemetry::Instrumentation::ActionPack was successfully installed
I, [2022-02-01T10:37:28.678653 #1170243]  INFO -- : Instrumentation: OpenTelemetry::Instrumentation::ActionView was successfully installed
I, [2022-02-01T10:37:28.679446 #1170243]  INFO -- : Instrumentation: OpenTelemetry::Instrumentation::ActiveJob was successfully installed
I, [2022-02-01T10:37:28.685357 #1170243]  INFO -- : Instrumentation: OpenTelemetry::Instrumentation::ActiveRecord was successfully installed
W, [2022-02-01T10:37:28.685425 #1170243]  WARN -- : Instrumentation: OpenTelemetry::Instrumentation::Bunny failed to install
W, [2022-02-01T10:37:28.685469 #1170243]  WARN -- : Instrumentation: OpenTelemetry::Instrumentation::LMDB failed to install
W, [2022-02-01T10:37:28.685489 #1170243]  WARN -- : Instrumentation: OpenTelemetry::Instrumentation::HTTP failed to install
W, [2022-02-01T10:37:28.685504 #1170243]  WARN -- : Instrumentation: OpenTelemetry::Instrumentation::Koala failed to install
...<snip>...
```

## 精确的插桩配置

让我们把插桩配置整理干净，显式列出希望启用哪些插桩。同时给 Postgres 插桩 Gem 传一个配置项：

config/initializers/opentelemetry.rb：

```
OpenTelemetry::SDK.configure do |c|
  ##### Instruments
  c.use 'OpenTelemetry::Instrumentation::Rack'
  c.use 'OpenTelemetry::Instrumentation::ActionPack'
  c.use 'OpenTelemetry::Instrumentation::ActionView'
  c.use 'OpenTelemetry::Instrumentation::ActiveJob'
  c.use 'OpenTelemetry::Instrumentation::ActiveRecord'
  c.use 'OpenTelemetry::Instrumentation::ConcurrentRuby'
  c.use 'OpenTelemetry::Instrumentation::Faraday'
  c.use 'OpenTelemetry::Instrumentation::HttpClient'
  c.use 'OpenTelemetry::Instrumentation::Net::HTTP'
  c.use 'OpenTelemetry::Instrumentation::PG', {
    # By default, this instrumentation includes the executed SQL as the `db.statement`
    # semantic attribute. Optionally, you may disable the inclusion of this attribute entirely by
    # setting this option to :omit or sanitize the attribute by setting to :obfuscate
    db_statement: :obfuscate,
  }
  c.use 'OpenTelemetry::Instrumentation::Rails'
  c.use 'OpenTelemetry::Instrumentation::Redis'
  c.use 'OpenTelemetry::Instrumentation::RestClient'
  c.use 'OpenTelemetry::Instrumentation::RubyKafka'
  c.use 'OpenTelemetry::Instrumentation::Sidekiq'
end
```

注意我们在指定了类名 `OpenTelemetry::Instrumentation::PG` 之后，在 `c.use` 方法的块里设置了 `db_statement: :obfuscate`。有些插桩库有这类配置项，具体选项请查阅对应 Gem 的 Readme。在这个例子里，我们是在对插桩记录并上报到 OpenTelemetry 载荷里的数据库查询语句做脱敏处理：

```
"db.statement"=>
    "SELECT 1 AS one FROM "widget" WHERE "widget"."thingy_id" = $1 AND "widget"."kind" = $2 AND "widget"."deleted_at" IS NULL LIMIT $3"
```

> 💡 **译注**：`db.statement` 之所以要脱敏，是因为它常常直接把用户输入拼进 SQL——一旦其中有邮箱、身份证号一类的字面量，这些数据就会随 trace 一起被转发到后端并被长期留存。`:obfuscate` 保留语句结构但替换字面量，`:omit` 则整个字段不报，权衡点在于「能不能查到慢查询的具体 SQL」与「有没有把敏感数据搬出生产环境」。

## Resource 配置

按 [OpenTelemetry 规范](https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/overview.md#resources)的定义，Resource 是：

*Resource 捕获被记录遥测数据的那个实体的信息。例如，某个 Kubernetes 容器暴露的指标可以关联到一个 Resource，该 Resource 指明了集群、命名空间、Pod 与容器名。*

*Resource 可以捕获完整的实体标识层级。它既可以描述云上的主机，也可以描述具体的容器或进程中运行的应用。*

换句话说，附加在 trace 上的 Resource 属性提供了元数据，用来标识这条 trace 从哪里产生，以及任何其他有用的上下文，让检索 trace 的用户能按属性值过滤和下钻。比如「给我看这样的 trace」：

- 云厂商 = AWS
- 且 region = us-west-1
- 且 instance_id = i-12334567
- 且 service_name = rails-production
- 且 version = 5.9.8

config/initializers/opentelemetry.rb：

```
OpenTelemetry::SDK.configure do |c|
  ##### Resource configuration
  # These can also be set via ENV var. E.g.
  # env OTEL_RESOURCE_ATTRIBUTES="foo=bar,baz=quux"
  #
  # Some, like SERVICE_NAME are common enough to have their own shortcut setters
  # env OTEL_SERVICE_NAME=rails
  # c.service_name = 'rails' # Shortcut setter alternative below
  c.resource = OpenTelemetry::SDK::Resources::Resource.create({
    OpenTelemetry::SemanticConventions::Resource::SERVICE_NAMESPACE => 'scout_apm',
    OpenTelemetry::SemanticConventions::Resource::SERVICE_NAME => 'rails',
    OpenTelemetry::SemanticConventions::Resource::SERVICE_INSTANCE_ID => Socket.gethostname,
    OpenTelemetry::SemanticConventions::Resource::SERVICE_VERSION => "5.9.8",
    "scout.id" => "my_scout_auth_id",
    "scout.key" => "my_scout_auth_key",
  })

  ##### Instruments
...<snip>...
end
```

在 OpenTelemetry 中，Semantic Conventions 是在规范里被正式化的 Resource 属性。其中有些要求必须由 SDK 设置，有些是可选的；但一个属性被定义为 Semantic Convention，意味着这个属性键或值在 OpenTelemetry 里足够常用，已被正式写进规范，从而能在任何使用 OpenTelemetry 的系统中一致地应用。

在上面的例子里可以看到，在 Rails 应用里给 Semantic Conventions 赋值有多种方式。

### 环境变量

对某些 Semantic Convention 属性，有专门的环境变量可以定义其值，例如 `OTEL_SERVICE_NAME=rails-production`。

还有一个能一次设置多个 Resource 属性的兜底环境变量：`OTEL_RESOURCE_ATTRIBUTES="service_name=rails-production,service_namespace=scout_apm"`。

### 在代码里设置

在 `OpenTelemetry::SDK.configure` 块里：

config/initializers/opentelemetry.rb：

```
OpenTelemetry::SDK.configure do |c|
  c.resource = OpenTelemetry::SDK::Resources::Resource.create(
    OpenTelemetry::SemanticConventions::Resource::SERVICE_NAME => 'rails-production',
    "scout.id" => "my_scout_auth_id"
end
```

`OpenTelemetry::SemanticConventions::Resource::SERVICE_NAME` 这个常量最终解析出来的就是 `service_name`。你也可以用字符串形式指定任意 Resource 属性键，就像我们处理 `scout.id` 那样。

## Processor 与 Exporter

当 trace 结束时，我们总得对它做点什么。Processor 与 Exporter 就是为此存在的。

config/initializers/opentelemetry.rb：

```
require 'opentelemetry/exporter/otlp'

# The OTLP endpoint is specified by ENV var on boot.
# Local development: env OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=http://localhost:55681/v1/traces bundle exec ...

##### Exporter and Processor configuration
otel_exporter = OpenTelemetry::Exporter::OTLP::Exporter.new
processor = OpenTelemetry::SDK::Trace::Export::BatchSpanProcessor.new(otel_exporter)

OpenTelemetry::SDK.configure do |c|
  ##### Exporter and Processor configuration
  c.add_span_processor(processor)

  ##### Resource configuration
...<snip>...
end
```

注意我们新增了一行 `require 'opentelemetry/exporter/otlp'`。

Processor 负责在 trace 结束后处理这些 trace。默认情况下，Ruby OpenTelemetry SDK 使用 `SimpleSpanProcessor`，它把每条 trace 逐个送给 exporter。

你很可能想换成 `BatchSpanProcessor`，它把 span 批量处理，从而更高效地导出这些 trace。

Exporter 负责把 trace 或 trace 批次发送到另一个目的地。OpenTelemetry 有自己的数据传输协议，叫 OTLP。在上面的例子里，我们用 OTLP 协议把 trace 批次发给 Collector，或发给像 Scout 这样的 SaaS 服务。此外也有可用于 Zipkin 和 Jaeger 的 exporter。

要指定 OTLP 端点，你需要使用环境变量。如果你本地跑着 OpenTelemetry Collector 并监听 `55681` 端口，就按这样设置：`OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=http://localhost:55681/v1/traces`。如果想通过 OTLP 直连 SaaS 服务，只需把本地 Collector 示例里的 URL 换成你的服务商提供的 URL。

下图是这几个组件在数据链路上的位置：

{{< figure src="/images/posts/cncf/201-configuring-opentelemetry-in-ruby/01-sdk-pipeline.svg"
    caption="插桩产生 span，SpanProcessor 决定同步还是批量，Exporter 用 OTLP 发往 Collector 或直连 SaaS 后端。" >}}

## 最终配置

完整配置现在看起来是这样：

```
require 'opentelemetry/sdk'
require 'opentelemetry/exporter/otlp'
require 'opentelemetry/instrumentation/all'

##### Exporter and Processor configuration
otel_exporter = OpenTelemetry::Exporter::OTLP::Exporter.new
processor = OpenTelemetry::SDK::Trace::Export::BatchSpanProcessor.new(otel_exporter)

OpenTelemetry::SDK.configure do |c|
  ##### Exporter and Processor configuration
  c.add_span_processor(processor) # Created above this SDK.configure block

  ##### Resource configuration
  c.resource = OpenTelemetry::SDK::Resources::Resource.create({
    OpenTelemetry::SemanticConventions::Resource::SERVICE_NAMESPACE => 'scout_apm',
    OpenTelemetry::SemanticConventions::Resource::SERVICE_NAME => 'rails',
    OpenTelemetry::SemanticConventions::Resource::SERVICE_INSTANCE_ID => Socket.gethostname,
    OpenTelemetry::SemanticConventions::Resource::SERVICE_VERSION => "0.0.0",
    "scout.id" => "my_scout_auth_id",
    "scout.key" => "my_scout_auth_key",
  })

  ##### Instruments
  c.use 'OpenTelemetry::Instrumentation::Rack'
  c.use 'OpenTelemetry::Instrumentation::ActionPack'
  c.use 'OpenTelemetry::Instrumentation::ActionView'
  c.use 'OpenTelemetry::Instrumentation::ActiveJob'
  c.use 'OpenTelemetry::Instrumentation::ActiveRecord'
  c.use 'OpenTelemetry::Instrumentation::ConcurrentRuby'
  c.use 'OpenTelemetry::Instrumentation::Faraday'
  c.use 'OpenTelemetry::Instrumentation::HttpClient'
  c.use 'OpenTelemetry::Instrumentation::Net::HTTP'
  c.use 'OpenTelemetry::Instrumentation::PG', {
    db_statement: :obfuscate,
  }
  c.use 'OpenTelemetry::Instrumentation::Rails'
  c.use 'OpenTelemetry::Instrumentation::Redis'
  c.use 'OpenTelemetry::Instrumentation::RestClient'
  c.use 'OpenTelemetry::Instrumentation::RubyKafka'
  c.use 'OpenTelemetry::Instrumentation::Sidekiq'
end
```

现在你可以在本地启动 Rails 应用，并指定 trace 要发往的 OTLP 端点：

```
env OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=http://localhost:55681/v1/traces bundle exec rails s
```

## 分布式追踪与 Collector

本文我们把 OpenTelemetry 接进了后端 Rails 代码。[在下一篇里](https://ter.li/eg86ql)，我们会讲如何把 OpenTelemetry 接到前端、启用分布式追踪，并演示如何把这些数据发给一个 OpenTelemetry Collector。

感谢阅读！想进一步了解开源 OpenTelemetry 项目，可以访问我们的[可观测性页面](https://ter.li/c1xwt6)，或者[注册](https://ter.li/c1xwt6)成为 Scout 全新可观测性产品的 beta 测试者。

## 总结

- 三个 Gem 的分工要分清：`opentelemetry-sdk` 是 API 与运行时，`opentelemetry-exporter-otlp` 负责发数据，`opentelemetry-instrumentation-all` 只是把所有插桩库一次性拉进来。
- 开发阶段用 `OTEL_TRACES_EXPORTER=console` 快速验证链路是否通了；上线前必须换成显式 `c.use` 列表，否则每次启动都会被无关库的 `failed to install` 告警淹掉。
- 涉及数据库的插桩要主动决定 `db.statement` 的处理策略（`:obfuscate` 或 `:omit`），默认值会把完整 SQL 写进 span。
- Resource 决定你日后能不能按 `service_name`、`service_version`、`service_instance_id` 这些维度筛选和聚合，建议同时用环境变量兜底，便于同一份镜像在不同环境复用。
- 容易踩的坑：`SimpleSpanProcessor` 是同步逐条导出，会阻塞请求路径；`BatchSpanProcessor` 必须显式 `add_span_processor` 才会替换默认行为，且端点写错时通常表现为静默丢弃而不是报错。
