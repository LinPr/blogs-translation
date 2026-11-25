# 用这个轻量级微服务 Demo 学 OpenTelemetry 链路追踪

> 原文标题：Learn OpenTelemetry tracing with this lightweight microservices demo
> 原文链接：https://www.cncf.io/blog/2022/04/04/learn-opentelemetry-tracing-with-this-lightweight-microservices-demo/
> 发布日期：2022-04-04
> 原文作者：Ramon Guiu、John Pruitt

---

## 核心要点

- 这个 demo 是一个「过度设计」的密码生成器，切成 5 个微服务（generator、upper、lower、digit、special），可在笔记本上用 `docker-compose` 跑起来，不需要 Kubernetes。
- 它自带的观测栈由 OpenTelemetry Collector、Promscale、Jaeger 与 Grafana 组成，全部预配置好，`docker-compose up --detach` 一条命令启动。
- 单个 trace 的排查靠 Jaeger：按「耗时超过 10 秒」筛选并按最慢排序，能直接定位到 `random_digit` 里那句 `time.sleep`。
- 聚合分析靠 Promscale + SQL：6 个预置 Grafana 仪表盘覆盖吞吐、延迟、错误率、服务依赖、上游依赖、下游依赖。
- 用 `ps_trace.span` 视图把 span 表自连接就能画出服务依赖图，而这个图直接暴露出一个 bug：lower 服务莫名其妙在调 digit 服务。
- 计算「操作自身耗时」时必须减去子 span 的时长，且该方法只在所有下游操作同步时成立。

## 导读

分布式追踪的难点往往不在概念，而在「手上没有一套能随便折腾的数据」。这个 demo 就是为此造的沙盒：一个故意被拆成微服务的密码生成器，里面预埋了随机延迟、随机错误，还有一个等你去找的 bug。文章带你从架构、插桩代码、启动方式一路走到用 Jaeger 看单条 trace、用 SQL 聚合算吞吐/延迟/错误率、用递归查询画上下游依赖图。读完你得到的不是一段 Hello World，而是一套可以反复验证「这条链路到底慢在哪」的实验环境。

---

OpenTelemetry 是一个开源的观测框架，用于云原生服务与基础设施的插桩，由[云原生计算基金会](https://www.cncf.io/)（CNCF）托管。它已经积聚了巨大的动能，来自所有主流云厂商（AWS、Google、Microsoft）以及可观测性厂商（包括 Timescale）的贡献，使其成为[活跃度](https://all.devstats.cncf.io/d/1/activity-repository-groups?orgId=1)与贡献者数量仅次于 Kubernetes 的第二大项目。

去年十月，我们为 [Promscale](https://www.timescale.com/promscale)——一个由 SQL 驱动的可观测性后端——添加了[对 OpenTelemetry trace 的 beta 支持](https://twitter.com/ramonguiu/status/1447552147592261638)。一条 trace（或分布式 trace）是对「为完成单个请求而在所有相关微服务上执行的操作序列」的连通表示。其中每个操作用一个 span 表示。每个 span 都包含对父 span 的引用，第一个 span 除外，它被称为根 span。因此，一条 trace 就是一棵 span 树。我们在[这篇博文](https://blog.timescale.com/blog/what-are-traces-and-how-sql-yes-sql-and-opentelemetry-can-help-us-get-more-value-out-of-traces-to-build-better-software/)里把 OpenTelemetry trace 讲透了。

不过，边做边学效果更好。在讨论 OpenTelemetry trace 和 Promscale 时，我们经常希望手边有一个用 OpenTelemetry 插桩的微服务 demo 应用，这样用户就能把玩它、直接体验追踪的潜力。比如在[前面提到的那篇博文](https://www.timescale.com/blog/what-are-traces-and-how-sql-yes-sql-and-opentelemetry-can-help-us-get-more-value-out-of-traces-to-build-better-software/)里，我们用了 [Honeycomb 对 Google 微服务 demo 的 fork](https://github.com/honeycombio/microservices-demo)，它给那些服务加上了 OpenTelemetry 插桩。但虽然它是一个很好的微服务环境 demo，我们觉得它太重、太占资源，不适合在笔记本上运行来把玩 OpenTelemetry——它需要一个 4 核、4 GB 可用内存的 Kubernetes 集群。

这促使我们构建了一个更易上手、更轻量的 OpenTelemetry demo 应用：

<https://github.com/timescale/opentelemetry-demo/>

本文会介绍这个 demo——它本质是一个被过度设计成微服务应用的密码生成器。我们会深入它的架构，解释我们如何给代码插桩以产生 OpenTelemetry trace，如何在几分钟内把 demo 跑在你的电脑上，以及如何用 Jaeger、Grafana、Promscale 和 SQL 分析这些 trace，从而理解系统行为并排查问题。

但还不止这些：文章后半部分，我们会带你过一遍[随 demo 附带的](https://github.com/timescale/opentelemetry-demo/#examples)六个（没错，六个！）预置 Grafana 仪表盘。这些仪表盘很强大，通过监控吞吐量、延迟和错误率，能让你对系统有深入理解。你也能借此理解服务之间的上游与下游依赖。

尽管我们做这个 demo 是为了让用户更容易试用 Promscale，但这个 demo 应用并不是 Promscale 专属的。它可以很方便地配置成把生成的遥测数据发到任何兼容 OpenTelemetry 的后端，我们希望更广泛的社区（哪怕不使用 Promscale 的人）也会觉得它有用。

想了解 Promscale，可以看我们的[网站](https://www.timescale.com/promscale)。如果你开始使用，[加入我们 Slack 社区的 #promscale 频道](https://slack.timescale.com/)，和我们聊可观测性、Promscale 以及任何相关话题——可观测性团队在 #promscale 里非常活跃！另外，我们刚刚上线了 [Timescale 社区论坛](https://www.timescale.com/forum/)，也欢迎在那里向我们提技术问题。

## Demo 架构

这个[示例应用](https://github.com/timescale/opentelemetry-demo)是一个被过度设计成微服务应用的密码生成器。它包含五个微服务：

- **generator 服务**是「生成新密码」请求的入口。它调用其他所有服务来拼出一个随机密码。
- **upper 服务**返回随机大写字母（A-Z）。
- **lower 服务**返回随机小写字母（a-z）。
- **digit 服务**返回随机数字（0-9）。
- **special 服务**返回随机特殊字符。

除了这些微服务，demo 还部署了一套预配置的 OpenTelemetry 观测栈，由 OpenTelemetry Collector、Promscale、Jaeger 和 Grafana 组成。

显然，这是个荒唐的设计——你绝不会这样设计一个密码生成器。但我们之所以选这个应用，是因为它非常容易理解（每个人都熟悉生成安全密码这件事）、代码简单、而且非常轻量，所以你能轻松地用 Docker 在一台电脑上跑起来（不需要 Kubernetes）。

为了让产生的 trace 更有意思，服务的代码里引入了随机等待时间和随机错误。其中一个服务的代码里还有一个 bug（给你留的彩蛋 👀，自己去找找看）。

所有服务都用 Python 编写，只有 lower 服务用 Ruby。demo 还包含一个压测生成器（load generator），它向 generator 服务发请求来创建新密码；这个压测生成器会起三个实例。

下图是 demo 的组件构成：

{{< figure src="/images/posts/cncf/203-learn-opentelemetry-tracing-with-this-lightweight-microservices-demo/01-architecture.svg"
    caption="generator 扇出调用四个字符服务，五个服务的 span 经 OTLP 汇入 Collector，再由 Promscale 落库供 Jaeger 与 Grafana 查询。" >}}

## 插桩

要开始看清各个微服务的性能与行为，第一步是用 OpenTelemetry 给代码插桩以产生 trace。demo 里的五个微服务已经插好桩了；不过这一节会解释我们是怎么做的，以防你想学着自己插桩。

OpenTelemetry 提供各种语言的 SDK 和库来给代码插桩。SDK 让你可以手动给服务插桩；在撰写本文时，OpenTelemetry 项目为 12 种语言提供了 SDK（C++、.NET、Erlang/Elixir、Go、Java、Javascript、PHP、Python、Ruby、Rust 和 Swift）。不过这些 SDK 的成熟度各不相同——详见 [OpenTelemetry 插桩文档](https://opentelemetry.io/docs/instrumentation/)。

此外，OpenTelemetry 还为多种语言中的许多库提供了自动插桩，比如 [Python](https://opentelemetry.io/docs/instrumentation/python/automatic/)、[Ruby](https://opentelemetry.io/docs/instrumentation/ruby/automatic/)、[Java](https://opentelemetry.io/docs/instrumentation/java/automatic/)、[Javascript](https://opentelemetry.io/docs/instrumentation/js/getting-started/nodejs/#instrumentation-modules) 或 .[NET](https://opentelemetry.io/docs/instrumentation/net/automatic/)。自动插桩通常通过库钩子或对库代码做 monkey-patching 来实现。它能让你用极少的功夫获得大量可见性，大幅降低开始用分布式追踪改进应用所需投入。

对于用 Python 编写的服务，你可以直接利用自动插桩，一行代码都不用改。例如对 generator 服务，先把 `OTEL_EXPORTER_OTLP_ENDPOINT` 环境变量设成你希望数据发往的 OTLP 端点 URL（比如 OpenTelemetry Collector），然后运行下面这条命令即可自动插桩：

```
opentelemetry-instrument --traces_exporter otlp python generator.py
```

如前所述，我们已经给密码生成器 demo 里各个微服务的代码插好桩了。在我们的例子里，我们选择手动插桩，一方面是为了展示怎么做，另一方面是为了加一些额外的埋点——但这不是必需的。

要给 Python 服务插桩，首先我们导入一批 OpenTelemetry 库：

```
from opentelemetry import trace
from opentelemetry.trace import StatusCode, Status
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
```

然后初始化并配置该服务的追踪插桩，其中包括设置 Flask 与 HTTP 的自动插桩：

```
trace.set_tracer_provider(TracerProvider(resource=Resource.create({"service.name": "generator"})))
span_exporter = OTLPSpanExporter(endpoint="collector:4317")
trace.get_tracer_provider().add_span_processor(BatchSpanProcessor(span_exporter))
FlaskInstrumentor().instrument_app(app)
RequestsInstrumentor().instrument()
tracer = trace.get_tracer(__name__)
```

最后，我们用 `tracer.start_as_current_span(name)` 为每个操作添加了一些手动 span，并用 `span.add_event(name)` 添加了一些事件：

```
def uppers() -> Iterable[str]:
    with tracer.start_as_current_span("generator.uppers") as span:
        x = []
        for i in range(random.randint(0, 3)):
            span.add_event(f"iteration_{i}", {'iteration': i})
            try:
                response = requests.get("http://upper:5000/")
                c = response.json()['char']
            except Exception as e:
                e = Exception(f"FAILED to fetch a upper char")
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise e
            x.append(c)
        return x
```

完整的例子可以看 generator、upper、digit 或 special 服务的代码。

对 Ruby 服务，我们做了类似的事。细节请见 [lower 服务的代码](https://github.com/timescale/opentelemetry-demo/blob/main/lower/lower.rb)！

## 运行 demo

demo 用 `docker-compose` 把所有组件跑在你的电脑上。因此运行之前，你需要先安装 [Docker Engine](https://docs.docker.com/engine/install/) 和 [Docker Compose](https://docs.docker.com/compose/install/) 作为前置条件。我们已经在较新版本的 MacOS（Intel 与 M1 处理器）、Linux（在 Ubuntu 上测过）和 Windows 上测试过这个 demo。

[opentelemetry-demo GitHub 仓库](https://github.com/timescale/opentelemetry-demo)包含运行 demo 所需的一切。首先克隆仓库：

```
git clone https://github.com/timescale/opentelemetry-demo.git
```

或者如果你更愿意，直接[下载](https://github.com/timescale/opentelemetry-demo/archive/refs/heads/main.zip)并解压。

接下来进入 opentelemetry-demo 目录（如果你用下载方式，则是 opentelemetry-demo-main）：

```
cd opentelemetry-demo
```

然后运行：

```
docker-compose up --detach
```

*注意：在 Linux 系统上，默认安装只给 root 用户连 Docker Engine 的权限，上一条命令会报权限错误。用 `sudo docker-compose up --detach` 以 root 身份运行可解决权限问题，但你可能更愿意[给你的用户账号授予管理 Docker 的权限](https://docs.docker.com/engine/install/linux-postinstall/#manage-docker-as-a-non-root-user)。*

这会执行 [docker-compose.yaml](https://github.com/timescale/opentelemetry-demo/blob/main/docker-compose.yaml) 里的指令，为每个服务构建 Docker 镜像，可能要花几分钟。然后它会启动 demo 环境的所有组件。`docker-compose` 完成后，你应该会看到类似下面的输出。

就这样。恭喜！你现在有一个用 OpenTelemetry 插桩、并把 trace 发送到 OpenTelemetry 观测栈的微服务应用了。

如果任何时候你想停掉 demo，只需运行 `docker-compose down`。

我们会在后面几节里详细讲 Jaeger 和 Grafana，这里先简单提一句：Jaeger 跑在 http://localhost:16686/，Grafana 跑在 <http://localhost:3000/>。Grafana 首次登录需要凭据：用户名用 `admin`，密码也用 `admin`，登录后可以立即修改。

## 用 Jaeger 查看单条 trace

现在整个 demo 都跑起来了，包括密码生成器微服务和预配置的 OpenTelemetry 观测栈，你可以开始把玩生成的 trace 了。

如前所述，trace 表示为了完成一个请求而按顺序执行的一系列操作，通常跨越多个服务。每个操作对应 trace 中的一个 span。trace 呈树状结构，因此大多数可视化 trace 的工具都会提供一棵树状视图，展示构成一条 trace 的所有 span。

Jaeger 是最知名的开源单条 trace 可视化工具。实际上 Jaeger 不只是可视化：它还提供给代码做 trace 插桩的库（[这些库很快会废弃，改用 OpenTelemetry](https://medium.com/jaegertracing/migrating-from-jaeger-client-to-opentelemetry-sdk-bd337d796759)）、一个摄取这些 trace 的后端服务，以及内存与本地磁盘存储。Jaeger 还提供了插件机制和 gRPC API，用于对接外部存储系统。（Promscale 就实现了这样的 gRPC API 来与 Jaeger 集成；实际上这个实现是 Promscale 团队[贡献给该项目的](https://github.com/jaegertracing/jaeger/pull/3383)！）

当你已经知道系统出了问题、并且有足够信息把搜索范围缩小到特定一批请求时，Jaeger 特别有用。例如，如果你知道应用的一些用户在请求某个特定 API 时体验非常慢，你可以搜索那个 API 里耗时超过 X 秒的请求，然后逐个查看若干条 trace，找出瓶颈在哪个服务的哪个操作上的规律。

让我们回到这个简单的 demo 应用来举个例子。如果你已经跑起了 demo，可以在这里访问 Jaeger。

现在，假设我们知道有一些生成密码的请求耗时超过 10 秒。要找到这些有问题的请求，我们可以在 Jaeger 里把 trace 过滤到 generator 服务中耗时超过 10 秒的那些，并按「Longest First」排序。

在我们这个例子里，看到一条有 200 个 span、耗时超过 30 秒的请求。打开这条 trace 看看为什么这么慢。

仔细检查之后，我们可以看到 digit 服务里的 `random_digit` 操作每次运行都要花 1 秒以上，而其他操作通常只需几微秒或几毫秒。回到 trace 列表再打开另一条慢 trace，会发现它又指向同一个问题。

有了这些信息，我们就可以去看 digit 服务里 `random_digit` 操作的代码，问题随之暴露：

```
def random_digit() -> str:
    with tracer.start_as_current_span("random_digit") as span:
        work(0.0003, 0.0001)

        # slowness varies with the minute of the hour
        time.sleep(sin(time.localtime().tm_min) + 1.0)

        c = random.choice(string.digits)
        span.set_attribute('char', c)
        return c
```

现在能看出这个操作为什么给我们添麻烦了：代码调用了 `time.sleep`，把它拖慢了！

除了 trace 可视化，Jaeger 还会根据 trace 数据生成你的微服务架构的服务地图。这对总览服务依赖很有用，能帮你发现意外的依赖，也能帮你找到简化或优化应用架构的方向。例如下面这张图展示了 generator 服务如何调用其他所有服务。

## 用 Grafana 和 SQL 分析应用的性能与行为

Jaeger 是理解单条 trace 的绝佳工具，但它没有提供查询语言来按需分析和聚合数据。trace 里蕴含大量信息，能帮你更好地理解系统如何运行、如何表现——前提是你能对数据执行任意查询。例如，用 Jaeger 算不出服务的吞吐量、延迟和错误率。

这正是 Promscale 的用武之地。密码生成器 demo 部署的观测栈，通过其实现了 [OpenTelemetry Protocol](https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/protocol/otlp.md)（OTLP）的端点，把所有 OpenTelemetry trace 存进 Promscale。而由于 Promscale 构建在 TimescaleDB 和 PostgreSQL 之上，它允许你执行完整的 SQL 来分析数据。

{{< figure src="/images/posts/cncf/203-learn-opentelemetry-tracing-with-this-lightweight-microservices-demo/02-observability-stack.svg"
    caption="同一份 trace 数据落进 Promscale 后有两种消费方式：Jaeger 按树状结构看单条，Grafana 用 SQL 做跨 trace 聚合。" >}}

这一节我们会讲如何用 Grafana 配合一组预定义仪表盘，通过 SQL 查询 Promscale 中的数据来分析 trace。这些仪表盘让你能监控衡量应用性能常用的三个黄金信号：吞吐量、延迟和错误率。我们还构建了一些仪表盘帮你理解上游与下游的服务依赖。

我们做了六个预定义仪表盘用于不同分析，[全部包含在我们的微服务 demo 里](https://github.com/timescale/opentelemetry-demo/#examples)：

1. 请求速率或吞吐量
2. 请求时长或延迟
3. 错误率
4. 服务依赖
5. 上游依赖
6. 下游依赖

我们逐个来看。

### 请求速率

如果能像用 SQL 那样查询并聚合 trace，就有可能从 trace 中算出服务的吞吐量。但在展示怎么做之前，有个重要前提：这要求所有 trace 数据都被存储下来，否则结果不准确。为了降低计算与存储开销，只保留有代表性的一部分 trace（降采样）并不罕见，但一旦采样，算出来的请求速率就不精确了。

在我们的 demo 中，[Request Rate 仪表盘](http://localhost:3000/d/QoZDH91nk/01-request-rate?orgId=1)展示了吞吐量（即请求速率）随时间的变化。它有两张图：第一张用一分钟的时间桶计算每秒请求数（分辨率较低，等价于每分钟的平均每秒请求数），另一张用一秒的时间桶。

要生成用一秒时间桶的每秒请求数（下面那张图），我们用了如下 SQL 查询：

```
SELECT
    time_bucket('1 second, start_time) as time,
    count(*) as req_per_sec
FROM ps_trace.span s
WHERE $__timeFilter(start_time)
AND parent_span_id is null -- just the root spans
GROUP BY 1
ORDER BY 1
```

该查询遵循众所周知的 `SELECT`、`FROM`、`WHERE` 结构。Promscale 提供了 `ps_trace.span` 视图，让你访问数据库中存储的所有 span。如果你不熟悉 SQL 视图，从查询的角度可以简单地把它们当成关系表。

这个查询只是在选定的时间窗口内（`$__timeFilter(start_time)`），按一秒的时间桶（`time_bucket('1 second, start_time)`）统计所有 span（`count(*)`），条件是根 span（`parent_span_id is null`）。根 span 是没有父 span 的 span：它们是整条 trace 的第一个 span。因此这个条件实际上过滤掉了密码生成器各微服务之间的内部请求，只保留来自系统外部的请求——也就是用户对应用发起的真实请求。

如果你想在 Grafana 之外运行这个查询，把 `$__timeFilter(start_time)` 替换成对应的 `start_time` 条件即可。例如把查询限制在最近 30 分钟，就把 `$__timeFilter(start_time)` 换成 `start_time < NOW() - INTERVAL '30 minutes'`。

### 请求时长

延迟同样是判断应用是否响应迅速、用户体验是否良好的关键。看延迟最常用的方式是直方图和分位数。直方图展示分布，分位数帮你理解有多大比例的请求耗时不超过 X。常见的分位数有 99 分位、95 分位和 50 分位，后者通常称为中位数。

[Request Durations 仪表盘](http://localhost:3000/d/GkrS6rJ7z/03-request-durations?orgId=1&viewPanel=6)使用了若干不同的 Grafana 面板来分析密码生成器 demo 的请求延迟。

我们是怎么做的？展示直方图最简单的方式，是用 Grafana 的 Histogram 面板，配一个返回所选时间窗口内每次请求耗时的查询：

```
SELECT duration_ms
FROM ps_trace.span
WHERE $__timeFilter(start_time)
AND parent_span_id is null
```

直方图视图显示大多数用户请求耗时不到一秒。但有一条长尾，有些请求耗时很长，最长达 30 秒——对一个密码生成器来说这是极差的用户体验。

如果你有大量请求，上面那个查询效率不高。更优化的做法是用 TimescaleDB 的 [histogram](https://docs.timescale.com/api/latest/hyperfunctions/histogram/) 函数，在数据库里就算好直方图的桶：

```
SELECT histogram(duration_ms, 100, 10000, 20)
FROM ps_trace.span
WHERE $__timeFilter(start_time)
AND parent_span_id is null
```

上面的查询会针对 `duration_ms` 列生成一个直方图，下界 100 ms、上界 10,000 ms（即 10 秒）、共 20 个桶。该查询的输出大致是这样：

```
{7,98,202,90,33,23,21,20,15,16,9,10,11,11,8,5,5,4,5,6,4,91}
```

其中每个值对应直方图里的一个桶。遗憾的是，没有开箱即用的 Grafana 面板能直接用这种输入画图。不过借助一点 SQL 魔法，可以把它转换成能轻松在 Grafana 面板里展示的形式。

> 💡 **译注**：这里的关键差异在于「桶是在写入时定死还是在查询时计算」。用 metrics 插桩时，直方图的桶在你定义指标时就必须确定，之后对已存数据无法更改；而 trace 的直方图是查询时从原始 span 现算的，因此你可以事后决定「下界设成 10 ms 是不是更合适」，也可以针对特定标签的子集（比如某个客户）单独出直方图——代价是每次查询都要扫描更多原始数据。

用 metrics 插桩而不是 trace 插桩时，你必须在最初定义指标时就定好桶，因此无法对已经存下来的数据更改直方图桶。举例来说，想象你设了下界 100 ms，后来排查问题时才发现，要是有个 10 ms 的下界会非常有价值。

但用 trace，你可以按需改变直方图的结构，因为它们是查询时计算的。此外，你还能灵活地过滤直方图，只展示带有特定标签的请求的延迟——比如某个特定客户发起的请求的延迟。

TimescaleDB 还提供了[计算分位数的函数](https://docs.timescale.com/api/latest/hyperfunctions/percentile-approximation/approx_percentile/)。下面的查询可用于观察不同分位数随时间的变化：

```
SELECT
    time_bucket('1 minute', start_time) as time,
    ROUND(approx_percentile(0.99, percentile_agg(duration_ms))::numeric, 3) as duration_p99,
    ROUND(approx_percentile(0.95, percentile_agg(duration_ms))::numeric, 3) as duration_p95,
    ROUND(approx_percentile(0.90, percentile_agg(duration_ms))::numeric, 3) as duration_p90,
    ROUND(approx_percentile(0.50, percentile_agg(duration_ms))::numeric, 3) as duration_p50
FROM span
WHERE
    $__timeFilter(start_time)
    AND parent_span_id is null
GROUP BY time
ORDER BY time
```

最后，你还可以用 SQL 直接返回所有 trace 里最慢的那些请求——当 trace 量很大时，这在 Jaeger 里其实做不到。Jaeger 限制最多只能取回 1,500 条 trace，且排序是在 UI 里完成的。因此如果在选定的时间范围内匹配的 trace 超过 1,500 条，你无法保证真的看到最慢的那些。

用 Promscale 和 SQL，无论有多少 trace，你都能确定拿到最慢的那些，因为排序是在数据库里执行的：

```
SELECT
  trace_id,
  start_time,
  duration_ms
FROM ps_trace.span
WHERE $__timeFilter(start_time)
AND parent_span_id is null
ORDER BY duration_ms DESC
LIMIT 10;
```

还有一件有意思的事。在 [Request Durations 仪表盘](http://localhost:3000/d/GkrS6rJ7z/03-request-durations?orgId=1&viewPanel=6)里，我们用的查询略有不同：

```
SELECT
  replace(trace_id::text, '-'::text, ''::text) as trace_id,
  start_time,
  duration_ms
FROM ps_trace.span
WHERE $__timeFilter(start_time)
AND parent_span_id is null
ORDER BY duration_ms DESC
LIMIT 10;
```

区别在于我们去掉了 trace id 里的「-」。这样做是因为我们按 OpenTelemetry 上报的原始 trace id 存储，但在仪表盘里做了个小技巧，把 trace id 直接链接到 Grafana UI，从而可以可视化对应的 trace（Grafana 期望的 trace id 是去掉「-」的）。

想亲眼看看效果，可以打开[这个仪表盘](http://localhost:3000/d/GkrS6rJ7z/03-request-durations?orgId=1)并点击一个 trace id。这相当酷，它能工作要归功于 Grafana 提供的丰富仪表盘定制选项。给 Grafana 团队点个赞！

### 错误率

错误率是衡量应用与服务性能的第三个黄金信号。当一个请求里的某个操作未能成功完成时，OpenTelemetry 会把对应的 span 标记为错误状态。在 Promscale 中，出错的 span 由 `status_code = STATUS_CODE_ERROR` 表示。

要在 Grafana 中计算选定时间窗口内每个操作的错误率，你会执行如下查询：

```
SELECT
    x.service_name,
    x.span_name,
    x.num_err::numeric / x.num_total as err_rate
FROM
(
    SELECT
        service_name,
        span_name,
        count(*) filter (where status_code = 'STATUS_CODE_ERROR') as num_err,
        count(*) as num_total
    FROM ps_trace.span
    WHERE $__timeFilter(start_time)
    GROUP BY 1, 2
) x
ORDER BY err_rate desc
```

所有 OpenTelemetry span 都包含一个 `service_name`，表示执行该 span 所代表操作的服务的名字；还包含一个 `span_name`，用于标识具体操作。

### 服务依赖

到目前为止我们学会了如何跨所有服务、按服务、按操作分析数据，来算出三个黄金信号：吞吐量、延迟和错误率。接下来三节，我们要利用 trace 里的信息来了解服务之间如何通信，从而理解系统的行为。

我们看到 Jaeger 可以基于摄入的 trace 展示服务地图。而实际上用 SQL 和 Grafana，你可以从同一批 trace 数据里得到有价值得多的洞察。使用 [Grafana node graph](https://grafana.com/docs/grafana/latest/visualizations/node-graph/) 面板，我们可以生成一张类似 Jaeger 提供的服务地图，而且还会标出服务之间的请求数量。

这张依赖图已经告诉我们有些不对劲：我们看到 lower 服务在调用 digit 服务——这完全说不通！如果仔细检查代码，就会发现有个 bug，导致它每次收到「生成一个小写字母」的请求时都无缘无故调一次 digit 服务。问题解决！

node graph 面板需要两个输入来构建这个可视化：第一个查询返回节点列表，第二个查询返回连接这些节点的边。

服务地图中的节点是应用里的服务。下面的查询会取出选定时间范围内出现在 span 中的所有不同 `service_name`。node graph 面板要求每个节点有一个 id 和一个 title，我们在这里让两者取相同的值：

```
SELECT 
   service_name as id,
   service_name as title
FROM ps_trace.span
WHERE $__timeFilter(start_time)
GROUP BY service_name
```

接着，我们需要一个查询来获取边的列表。边表示服务之间的依赖关系，即服务 A 调用服务 B。

```
SELECT
    p.service_name || '->' || k.service_name || ':' || k.span_name as id,
    p.service_name as source,
    k.service_name as target,
    k.span_name as "mainStat",
    count(*) as "secondaryStat"
FROM ps_trace.span p
INNER JOIN ps_trace.span k
ON (p.trace_id = k.trace_id
AND p.span_id = k.parent_span_id
AND p.service_name != k.service_name)
WHERE $__timeFilter(p.start_time)
GROUP BY 1, 2, 3, 4
```

这个查询把 span 视图与自身连接，因为单个 span 除了父 span id 之外并不包含关于父 span 的任何信息。因此我们需要按父 span id 做连接，才能识别跨服务的调用（即该 span 与其父 span 由不同服务产生）：

```
p.trace_id = k.trace_id
AND p.span_id = k.parent_span_id
AND p.service_name != k.service_name
```

node graph 面板要求一个 id、一个源节点、一个目标节点，还可以选择性地给一个主统计值和一个次统计值用于展示。查询里生成的 id 是我们定义的任意字符串，包含发起请求的服务、接收请求的服务，以及父服务调用的是哪个操作。

这样一来，如果服务 A 调用了服务 B 的多个不同操作，服务地图就会展示多条箭头（每个操作一条），而不是只一条，有助于你更细致地理解服务间依赖。demo 环境里不是这种情况（每个服务只调用另一个服务的一个操作），但在其他场景下可能有用。而如果你更愿意把所有操作合并展示，只需把查询 id 里的 `k.span_name` 去掉即可。

这就是用 SQL 做这一切的威力：你拥有完全的灵活性去获取你关心的信息！

还有一点：你可以算出更多统计量来进一步理解服务如何交互。比如你可能不只想看一个服务调用了另一个服务多少次，还想看接收方在这些调用上总共花了多少时间，以及每次调用的平均值（你还可以算中位数、p99，或者任何你想要的东西）。

上面那张表是用 Grafana 的 table 面板配下面的查询生成的，同样是 span 视图自连接：

```
SELECT
    p.service_name as source,
    k.service_name as target,
    k.span_name,
    count(*) as calls,
    sum(k.duration_ms) as total_exec_ms,
    avg(k.duration_ms) as avg_exec_ms
FROM ps_trace.span p
INNER JOIN ps_trace.span k
ON (p.trace_id = k.trace_id
AND p.span_id = k.parent_span_id
AND p.service_name != k.service_name)
WHERE $__timeFilter(p.start_time)
GROUP BY 1, 2, 3
ORDER BY total_exec_ms DESC
```

### 排查上游依赖

当你排查某个微服务的问题时，理解「是谁在调用这个服务」往往非常有帮助。想象你看到某个微服务的某个操作吞吐量突然上升：你会想弄清楚是什么导致了这次吞吐上升——也就是哪个上游服务的哪个操作开始大量请求这个微服务操作。

这个问题比依赖图问题更复杂，因为我们需要分析所有代表「对该微服务操作的请求」的 span；然后取出调用它们的服务；然后对那些服务再做同样的事……如此重复。基本上，我们需要递归地遍历 span 树来提取所有这些依赖关系。

为了可视化这些依赖，我们还是会用 node graph 面板，它需要一个返回节点列表的查询和一个返回边列表的查询。这些查询不像依赖图里那么直白，因为我们只想展示位于特定服务和操作的上游链条上的服务。我们需要一种方式，能针对那个服务和操作反向遍历 span 树。

幸运的是，我们有 Postgres 的 SQL 超能力：可以用[递归查询](https://www.postgresql.org/docs/13/queries-with.html)来实现！

PostgreSQL 中递归查询的结构如下：

```
WITH RECURSIVE table_name AS (

     initial_query

     UNION [ALL]
     recursive_query
)
final_query
```

我们来拆解一下：

- `initial_query`：返回基础结果集的查询，这个结果集将被用于执行递归查询。
- `recursive_query`：针对 `table_name` 的查询，最初在 `initial_query` 的结果集上执行。该查询的结果会再次作为 `recursive_query` 的输入，然后那个结果集再次作为 `recursive_query` 的输入，如此反复，直到递归查询返回的结果集为空。
- `final_query`：`initial_query` 的执行结果与后续 `recursive_query` 的执行结果会被合并（如果用 `UNION` 而非 `UNION ALL`，重复行会被丢弃）。也就是说，`initial_query` 的所有结果和后续各次 `recursive_query` 执行的所有结果会被放入一张工作表，然后对 `final_query` 执行，生成数据库最终返回的查询结果。

给定一个服务和操作，下面这个查询用 PostgreSQL 的 `WITH RECURSIVE` 语句返回所有上游服务与操作：

```
WITH RECURSIVE x AS
(
    SELECT
        trace_id,
        span_id,
        parent_span_id,
        service_name,
        span_name
    FROM ps_trace.span
    WHERE $__timeFilter(start_time)
    AND service_name = '${service}'
    AND span_name = '${operation}'
    UNION ALL
    SELECT
        s.trace_id,
        s.span_id,
        s.parent_span_id,
        s.service_name,
        s.span_name
    FROM x
    INNER JOIN ps_trace.span s
    ON (x.trace_id = s.trace_id
    AND x.parent_span_id = s.span_id)
)
SELECT
    md5(service_name || '-' || span_name) as id,
    span_name as title,
    service_name as "subTitle",
    count(distinct span_id) as "mainStat"
FROM x
GROUP BY service_name, span_name
```

`recursive_query` 中的条件 `x.parent_span_id = s.span_id` 保证了只返回父 span。

每个节点表示一个特定的服务与操作。然后对每个节点，这个查询会展示对应操作的执行次数（`count(distinct span_id) as "mainStat"`）。

`${service}` 和 `${operation}` 是在仪表盘顶部定义的 Grafana 变量，用来指定我们想为哪个服务和操作展示上游服务与操作。

边的查询与节点的查询类似：

```
WITH RECURSIVE x AS
(
    SELECT
        trace_id,
        span_id,
        parent_span_id,
        service_name,
        span_name,
        null::text as id,
        null::text as target,
        null::text as source
    FROM ps_trace.span
    WHERE $__timeFilter(start_time)
    AND service_name = '${service}'
    AND span_name = '${operation}'
    UNION ALL
    SELECT
        s.trace_id,
        s.span_id,
        s.parent_span_id,
        s.service_name,
        s.span_name,
        md5(s.service_name || '-' || s.span_name || '-' || x.service_name || '-' || x.span_name) as id,
        md5(x.service_name || '-' || x.span_name) as target,
        md5(s.service_name || '-' || s.span_name) as source
    FROM x
    INNER JOIN ps_trace.span s
    ON (x.trace_id = s.trace_id
    AND x.parent_span_id = s.span_id)
)
SELECT DISTINCT
    x.id,
    x.target,
    x.source 
FROM x
WHERE id is not null
```

在这个例子里，我们在 `initial_query` 中把 `id`、`target`、`source` 设为 null，因为这些列并不存在于 `ps_trace.span` 视图中。但我们需要定义这些列，才能与定义了它们的 `recursive_query` 做 `UNION`（两个查询的 `SELECT` 子句列必须一致）。在最终查询里，我们只保留 id 不为 null 的行。

最终效果就是这样。例如我们可以看到，digit 服务从 lower 服务收到的请求数，与从 generator 服务收到的请求数相近。

### 排查下游依赖

在考虑如何改善某个特定服务操作的性能时，了解所有参与执行该服务操作的下游服务与操作是非常有用的。

要用 Promscale 里的 trace 创建下游依赖地图，我们采用与上游服务相同的方法：用 node graph 面板配递归 SQL 查询。查询与上游依赖所用的相同，只把 `recursive_query` 里的条件 `x.parent_span_id = s.span_id` 换成 `x.span_id = s.parent_span_id`，以返回子 span 而不是父 span。

如果在仪表盘里选择 `Service: generator` 和 `Operation: /`，我们基本上就得到了服务交互的完整地图，因为那个服务和操作是密码生成器应用唯一的入口。

通过分析下游依赖，我们还能做其他极有价值的分析，比如看哪个下游服务操作消耗了所选服务操作执行时间的大部分。举例来说，如果我们想改善某个服务操作的性能，这对于决定从哪里下手非常有帮助。

不过，这个计算不能直接用每个 span 的时长来做，因为它包含了子 span 的时长——因此层级越高的 span 总会显示为执行时间最长。为解决这个问题，我们要从每个 span 的时长里减去花在子 span 上的时间。

看一个具体例子来说明这个问题。下图展示了一条包含四个 span 的 trace，代表不同的操作。`Operation A` 实际消耗的时间是 `t1 + t3 + t6`，换个说法，就是 `Operation A` 的 span 时长减去 `Operation B` 的 span 时长、再减去 `Operation C` 的 span 时长。`Operation B` 实际消耗的时间是 `t2`，`Operation C` 是 `t4`，`Operation D` 是 `t5`。在这个例子里，`Operation C` 是这条 trace 中耗时最多的操作。

要对所有以特定服务和操作开头的 trace 聚合执行这个计算，我们可以运行如下递归查询：

```
WITH RECURSIVE x AS
(
    SELECT
        s.trace_id,
        s.span_id,
        s.parent_span_id,
        s.service_name,
        s.span_name,
        s.duration_ms - coalesce(
        (
            SELECT sum(z.duration_ms)
            FROM ps_trace.span z
            WHERE s.trace_id = z.trace_id
            AND s.span_id = z.parent_span_id
        ), 0.0) as duration_ms
    FROM ps_trace.span s
    WHERE $__timeFilter(s.start_time)
    AND s.service_name = '${service}'
    AND s.span_name = '${operation}'
    UNION ALL
    SELECT
        s.trace_id,
        s.span_id,
        s.parent_span_id,
        s.service_name,
        s.span_name,
        s.duration_ms - coalesce(
        (
            SELECT sum(z.duration_ms)
            FROM ps_trace.span z
            WHERE s.trace_id = z.trace_id
            AND s.span_id = z.parent_span_id
        ), 0.0) as duration_ms
    FROM x
    INNER JOIN ps_trace.span s
    ON (x.trace_id = s.trace_id
    AND x.span_id = s.parent_span_id)
)
SELECT
    service_name,
    span_name,
    sum(duration_ms) as total_exec_time
FROM x
GROUP BY 1, 2
ORDER BY 3 DESC
```

这个查询与我们用来获取下游依赖 node graph 边列表的查询非常相似，只是它多了「有效耗时」的计算：从每个 span 的时长里减去其所有子 span 的时长。

我们是用 SQL 的另一个很酷的特性——[子查询](https://www.postgresql.org/docs/8.1/functions-subquery.html)——来实现的。

```
s.duration_ms - coalesce(
(
    SELECT sum(z.duration_ms)
    FROM ps_trace.span z
    WHERE s.trace_id = z.trace_id
    AND s.span_id = z.parent_span_id
), 0.0) as duration_ms
```

如果子查询没有结果（也就是该 span 没有任何子 span），`coalesce` 会返回 `0.0`。这种情况下，对应操作的有效耗时就是该 span 的总时长。

在 generator 服务的 `/` 操作这个例子里，87% 的时间花在 digit 服务的 `random_digit` 操作上。检查[代码](https://github.com/timescale/opentelemetry-demo/blob/main/digit/digit.py#L35)就能明白原因；这个问题正是我们在 Jaeger 里查看慢 trace 时已经识别出的那段 sleep 代码造成的。

请记住，这种计算操作有效耗时的方法只在所有下游操作都是同步的情况下成立。如果你的系统使用了异步操作，且这些操作也被记录为子 span，那么计算结果很可能是错的，因为子 span 可能发生在父 span 的时间边界之外。

## 小结

有了这个轻量的 OpenTelemetry demo，你能在几分钟内得到一个易于部署的微服务环境，外加一套完整的 OpenTelemetry 观测栈，全部跑在你自己的电脑上。

这能帮你上手 Jaeger 这类分布式追踪可视化工具——它们易于使用，而且当你已经知道要找什么时，能让你深入具体某条 trace 去排查问题。

借助 Promscale、Grafana 和 SQL，你可以更进一步，以任何你需要的方式审问 trace 数据。这将让你快速从分布式系统中得出新洞察，帮你发现其他工具找不到、或者需要大量人工才能发现的问题。

想进一步了解 Promscale，可以看我们的[网站](https://www.timescale.com/promscale)和[文档](https://docs.timescale.com/promscale/latest/)。如果你开始使用，别忘了加入我们的[社区 Slack](http://slack.timescale.com/) 里的 #promscale 频道，直接与打造这个产品的团队交流。你也可以在我们新的[社区论坛](https://www.timescale.com/forum/)里提任何技术问题。

## 总结

- 这套 demo 的价值在于「可折腾」：五个很小的服务 + 预埋的延迟、错误与 bug，让 trace 上出现的异常都有明确的可解释原因，适合反复验证你的查询与看板。
- 排查路径应该是双向的：Jaeger 适合「已知有问题、要找具体是哪条链路」的单条下钻；Promscale + SQL 适合「不知道问题在哪、要按维度聚合找规律」的批量统计。
- 服务依赖图不需要额外的探针或网格，把 `ps_trace.span` 按 `trace_id` + `parent_span_id` 自连接就能重建，而且能直接暴露「本不该存在的调用」这类架构级问题。
- 递归查询是分析上下游依赖的核心：`x.parent_span_id = s.span_id` 向上追溯，`x.span_id = s.parent_span_id` 向下展开，一个条件之差就是两个方向。
- 计算「操作自身耗时」必须减去子 span 时长，否则越靠近根的操作永远显得最慢；而这个减法只在同步调用下成立——有异步子 span 时结论会失真。
- 容易踩的坑：吞吐量统计依赖全量 trace，一旦做过降采样，算出的请求速率只是近似值，不能当作准确计量使用。
