# 5 秒内跑起可观测性：回顾 grafana/otel-lgtm 的一年

> 原文标题：Observability in under 5 seconds: Reflecting on a year of grafana/otel-lgtm
> 原文链接：https://grafana.com/blog/observability-in-under-5-seconds-reflecting-on-a-year-of-grafana-otel-lgtm/
> 发布日期：2025-07-09

---


## 核心要点

- 其中 1.15 秒花在 "roll" 函数上，而后者又是由 Go 标准库的 "Since" 函数导致的
- 把 Prometheus 健康检查的抓取间隔从 1 分钟降到 1 秒
- 在过去一年里，grafana/otel-lgtm 简化了可观测性环境的搭建，帮助开发者在 5 秒内跑起一套完整的 OpenTelemetry 技术栈
- tm 全都讲清楚，从如何上手到过去 15 个月里的变化
- 在上面的示例火焰图中，可以看到 "rolldice" 完成需要 1.2 秒

## 导读

有了 `grafana/otel-lgtm`，可观测性只差一条 Docker 命令。（全文分 5 个小节展开。）

---

在过去一年里，[`grafana/otel-lgtm`](http://github.com/grafana/docker-otel-lgtm) 简化了可观测性环境的搭建，帮助开发者在 5 秒内跑起一套完整的 OpenTelemetry 技术栈。它集成了指标、日志、Trace，现在还通过 Grafana Pyroscope 支持 Profile，已成为演示、开发和测试的首选方案——不断增长的社区（GitHub 上 1k star，而且还在涨）和众多知名采用者就是证明。

本文会把你需要了解的 `grafana/otel-lgtm` 全都讲清楚，从如何上手到过去 15 个月里的变化。

## `grafana/otel-lgtm` 是什么？

`grafana/otel-lgtm` 是一个 Docker 镜像，通过打包若干关键工具，提供一套完整的开源 OpenTelemetry 可观测性解决方案：

- [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/)：接收并把遥测信号转发到可观测性后端。
- [Prometheus](https://github.com/prometheus/prometheus)：存储与查询应用的指标（如请求速率、错误数、系统健康度）。
- [Grafana Loki](https://github.com/grafana/loki/)：存储与查询应用的日志。
- [Grafana Tempo](https://github.com/grafana/tempo/)：存储与查询 Trace，展示一个请求穿越各个服务的路径。
- [Grafana Pyroscope](https://github.com/grafana/pyroscope)：存储与查询 Profile，帮你理解代码中哪些部分消耗了最多资源（如 CPU 时间或内存）。
- [Grafana](https://github.com/grafana/grafana)：把所有这些数据可视化成 dashboard，让你在一个地方看到指标、日志、Trace 和 Profile。

## 快速上手

上手很简单。OpenTelemetry Collector 在 4317（gRPC）与 4318（HTTP）端口接收信号，然后转发：

- 指标 → Prometheus
- 日志 → Loki
- Trace → Tempo
- Profile → Pyroscope

Grafana 已预配置好这四个数据源，并在 3000 端口暴露 Web UI。只需按以下步骤操作：

1. 运行下面这条命令启动技术栈：

`docker run --name lgtm -p 3000:3000 -p 4317:4317 -p 4318:4318 --rm -ti grafana/otel-lgtm`

2. 等待日志出现 `The OpenTelemetry collector and the Grafana LGTM stack are up and running.`，或者等 `/tmp/ready` 文件出现——只需几秒钟。
3. 启动你那个[会导出 OpenTelemetry 数据的应用](https://opentelemetry.io/docs/zero-code/)。示例应用可在[仓库](https://github.com/grafana/docker-otel-lgtm/tree/main/examples)里找到。
4. 在浏览器打开 <http://localhost:3000/> 查看指标、日志、Trace 和 Profile。

关于 `grafana/otel-lgtm` 的更多用法，可以读去年的[发布公告博客](https://grafana.com/blog/2024/03/13/an-opentelemetry-backend-in-a-docker-image-introducing-grafana/otel-lgtm/?pg=observability-in-under-5-seconds-reflecting-on-a-year-of-grafana-otel-lgtm&plcmt=in-text)。

> `grafana/otel-lgtm` Docker 镜像用于开发、演示和测试。生产环境请参考 [Grafana Cloud Application Observability](https://grafana.com/products/cloud/application-observability/?pg=blog&plcmt=body-txt)。

## 一年之后

`grafana/otel-lgtm` 让项目更容易搭建可观测性演示环境。一些值得注意的采用者包括：

- [Deno](https://docs.deno.com/runtime/fundamentals/open_telemetry/)（JavaScript）
- [Quarkus](https://quarkus.io/guides/observability-devservices-lgtm)（Java，支持编程式端到端测试）
- [Bootzooka](https://github.com/softwaremill/bootzooka/blob/d4241fd705a287d5b7504b86b744176e26089fbf/docker-compose.yml#L31)（Scala）
- [Roadster](https://github.com/roadster-rs/roadster/blob/main/book/src/features/observability/otel.md#grafana)（Rust）
- [Embrace Observability](https://github.com/embrace-io/react-otel-sample/blob/main/backend/grafana.Dockerfile)（Kotlin）

甚至连[阿尔托大学的一门免费课程](https://csfoundations.cs.aalto.fi/en/courses/designing-and-building-scalable-web-applications/part-6/3-lgtm-stack)都把 LGTM 技术栈列进了课程内容。

非常感谢社区贡献，例如：

- [@GhassenRjab](https://github.com/GhassenRjab) 贡献的 [Node.js 示例](https://github.com/grafana/docker-otel-lgtm/pull/284)
- [@tebeco](https://github.com/tebeco) 贡献的 [PowerShell 支持](https://github.com/grafana/docker-otel-lgtm/pull/275)
- [@Rajpratik71](https://github.com/Rajpratik71) 贡献的[发布到 GitHub Registry](https://github.com/grafana/docker-otel-lgtm/pull/160)
- ……以及[全部 34 位贡献者](https://github.com/grafana/docker-otel-lgtm/graphs/contributors)

> 快速启动时间不仅对演示和手动排障有帮助，对自动化测试同样有价值。为此我们做了 [OATs](https://github.com/grafana/oats)——一个基于 `grafana/otel-lgtm` 的无代码测试框架，用 YAML 来测试你的应用。例如：
>
> ```
> expected:
> traces:
>   - traceql: '{ span.http.route = "/rolldice/{player?}" }'
>     spans:
>       - name: "GET /rolldice/{player?}"
>         attributes:
>           otel.library.name: Microsoft.AspNetCore
> ```

## 新变化

我们目前到了 0.11.5 版本，为 `grafana/otel-lgtm` 做了大量改进。以下是[2024 年 3 月首次发布](https://grafana.com/blog/2024/03/13/an-opentelemetry-backend-in-a-docker-image-introducing-grafana/otel-lgtm/?pg=observability-in-under-5-seconds-reflecting-on-a-year-of-grafana-otel-lgtm&plcmt=in-text)以来的部分改动。

### 更快的启动时间

呼声最高的需求是更快的启动。我们通过几个关键改进把启动时间从约 60 秒降到 5 秒以内：

- 把 Prometheus 健康检查的抓取间隔从 1 分钟降到 1 秒。
- 使用[健康检查扩展](https://github.com/grafana/docker-otel-lgtm/blob/main/docker/otelcol-config.yaml)以更快判断就绪。
- 优化数据库配置中的 DNS 查询与就绪判断。

这些改动是为**快速启动**优化的，不是为了高可扩展性。

### Grafana Pyroscope 集成

Profiling 是[最新的 OpenTelemetry 信号](https://opentelemetry.io/blog/2024/state-profiling/)，我们加入了 [Grafana Pyroscope](https://github.com/grafana/pyroscope) 作为第四个数据库。Profiling 帮你理解代码中哪些部分消耗了最多资源（如 CPU 时间或内存），这对找出性能瓶颈、优化应用至关重要。这也让你能把 Trace 与 Profile 无缝结合，来优化关键路径。

想试 [eBPF profiler 示例](https://github.com/grafana/docker-otel-lgtm/tree/main/examples/ebpf-profiler)：

1. 进入示例目录：`cd examples/ebpf-profiler`
2. 启动技术栈：`docker compose up --remove-orphans --build`
3. 在 Grafana 中打开 [Profiles Drilldown](http://localhost:3000/a/grafana-pyroscope-app/explore)。
4. 按 `process_executable_name = rolldice` 过滤，探索火焰图。

> Profiles Drilldown 提供了直观的界面来探索 profile 数据，查看服务性能、优化流程、诊断问题。[在此了解更多](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/profiles/?pg=blog&plcmt=body-txt)。

在上面的示例火焰图中，可以看到 "rolldice" 完成需要 1.2 秒。其中 1.15 秒花在 "roll" 函数上，而后者又是由 Go 标准库的 "Since" 函数导致的。由于 "Since" 本应很快，值得检查这段代码——在这个例子里，它被刻意改慢用以演示。

```
start := time.Now()
for time.Since(start) < 1*time.Second {
  // busy wait
}
```

## 今天就开始

Grafana Labs 始终致力于 OpenTelemetry 项目，持续改进 `grafana/otel-lgtm` 和其它工具，助力用户的可观测性之旅。

今天就来试试 [`grafana/docker-otel-lgtm`](https://github.com/grafana/docker-otel-lgtm/)。如果你想让这个项目继续成长，欢迎随时加入贡献！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

下图示意这个单容器内部的信号流向：

```
                         ┌──────────────────── grafana/otel-lgtm（单容器）─────────────────────┐
                         │                                                                   │
 你的应用                │   OpenTelemetry Collector                                         │
┌──────────────┐   OTLP  │   ┌────────────────────────────────────────────┐                  │
│ SDK / Agent  │────────▶│   │ receiver          exporter                 │                  │
│              │ :4317   │   │  otlp(gRPC) ─┐                             │                  │
│ metrics      │ :4318   │   │  otlp(HTTP) ─┴─┬─▶ :9090  Prometheus  (metrics) │              │
│ logs         │         │   │                ├─▶ :3100  Loki        (logs)    │              │
│ traces       │         │   │                ├─▶ :3200  Tempo       (traces)  │              │
│ profiles     │         │   │                └─▶ :4040  Pyroscope   (profiles)│              │
└──────────────┘         │   └────────────────────────────────────────────┘                  │
                         │                                                                   │
                         │   Grafana :3000  ← 四个数据源已预配置，开箱即用                     │
                         └───────────────────────────────────────────────────────────────────┘
                                              │
                                              ▼
                                    http://localhost:3000

 一年间的关键变化：
   · 启动时间  ~60s  ──▶  < 5s   （健康检查抓取 1m→1s + healthcheck extension）
   · 信号       metrics/logs/traces  ──▶  + profiles（Pyroscope 作为第四个库）
   · 用途       demo/手动排障  ──▶  + 自动化测试（OATs：用 YAML 断言 TraceQL）
```

> 💡 **译注**：**LGTM** 是 Loki + Grafana + Tempo + Mimir 的缩写，但这里的镜像实际用的是 **Prometheus** 而不是 Mimir。原因很实际：Mimir 是分布式多租户架构，启动需要对象存储和多个组件，做不到"5 秒起来"；Prometheus 单进程、本地 TSDB，才是演示场景的正确选择。所以 `otel-lgtm` 里的"LGTM"更多是**心智模型上的叫法**，不是严格的组件清单。

> 💡 **译注**：启动时间从 60 秒降到 5 秒的三个手段都值得学习：(1) **缩短健康检查间隔**——Prometheus 默认 1 分钟抓一次，实际上"能抓到"和"抓到了"是两回事；(2) **healthcheck extension**——Collector 自己的扩展可以主动报告 pipeline 是否就绪，比外部探测更准确；(3) **数据库的 DNS 与就绪配置**。这三条的共同点是：**"启动慢"往往不是真的慢，而是"判断就绪"的信号太迟**。这个洞察对所有容器化服务都适用。

> 💡 **译注**：作者明确写了"这些改动是为快速启动优化的，不是为了高可扩展性"——这句话很重要。1 秒的抓取间隔在演示环境完全没问题，但在生产会有持续压力；单进程的 Prometheus 也不适合大规模。**为某个目标做的优化，往往会在另一个目标上付出代价**，镜像的定位决定了它能接受什么取舍。

> 💡 **译注**：**OATs（OpenTelemetry Acceptance Tests）** 是个很有启发的项目：它把这个镜像的"快速启动"从"演示便利"升级成"测试基础设施"。逻辑是：端到端可观测性测试需要一个真实后端，而传统做法要起一整套栈、等几分钟，测试就变得昂贵；5 秒启动让"每个测试用例起一套新后端"变得可行。而且断言写在 YAML 里（用 TraceQL 表达"我期望存在这样的 span"），业务团队不需要写测试代码。

> 💡 **译注**：火焰图示例里的那段 `for time.Since(start) < 1*time.Second {}` 是**故意写的忙等待**，用来演示 profiler 如何抓到"耗时异常"。看火焰图的关键是**读调用栈的宽度**：宽度代表占比。"roll" 占了 1.15s/1.2s 说明它几乎全程在跑，"Since" 又占了 "roll" 的绝大部分——但 "Since" 本身是纳秒级的系统调用，这种"耗时与函数复杂度严重不匹配"就是最典型的性能问题信号。

---

## 总结

**关键结论**

- 其中 1.15 秒花在 "roll" 函数上，而后者又是由 Go 标准库的 "Since" 函数导致的
- 把 Prometheus 健康检查的抓取间隔从 1 分钟降到 1 秒
- 在过去一年里，grafana/otel-lgtm 简化了可观测性环境的搭建，帮助开发者在 5 秒内跑起一套完整的 OpenTelemetry 技术栈

**行文脉络**

- `grafana/otel-lgtm` 是什么？
- 快速上手
- 一年之后
- 新变化
- 今天就开始

*（本段由正文结构与核心要点自动整理。）*
