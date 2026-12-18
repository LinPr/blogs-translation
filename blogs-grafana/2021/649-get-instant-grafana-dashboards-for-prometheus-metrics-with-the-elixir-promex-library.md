# 用 Elixir 的 PromEx 库为 Prometheus 指标自动获得 Grafana 面板

> 原文标题：Get instant Grafana dashboards for Prometheus metrics with the Elixir PromEx library
> 原文链接：https://grafana.com/blog/get-instant-grafana-dashboards-for-prometheus-metrics-with-the-elixir-promex-library/
> 发布日期：2021-04-29

---

## 核心要点

- PromEx 让 Elixir 应用在 5 分钟内同时拿到 Prometheus 指标与配套 Grafana dashboard，配置单位是「插件」而不是「面板」。
- 底座是 BEAM Telemetry：截至发文，Hex.pm 上已有 134 个库统一通过 Telemetry 事件暴露内部状态，PromEx 只要挂 handler 即可采集。
- 一个 Phoenix + Ecto + Oban 应用，在 `plugins/0` 里写 5 行声明式配置就覆盖了应用级、Erlang VM、Web 框架、数据库与任务队列五类指标。
- dashboard 通过 Grafana 的 Dashboard API 在应用初始化时自动上传，因此 dashboard 进入源码版本管理、可以 code review、可以随应用一起做环境晋级。
- 实例的启动与停止通过 Annotations API 打点，直接在面板上形成生命周期标记，不需要任何手工操作。

## 导读

这篇解决的是「监控面板的生命周期该跟谁走」这个问题。作者列出手工维护 dashboard 的三个痛点：部署完再去界面上调、PromQL 无法 code review、dashboard 无法随应用从 DEV 走到 STAGING 再到 PROD。PromEx 的答案是让 dashboard 成为应用发布物的一部分——随包发布 JSON，应用启动时通过 Grafana 的 HTTP API 自动上传并用 Annotation 标记实例生命周期。读完你会知道 PromEx 依赖的 Telemetry 抽象是怎么把 134 个 Elixir 库的内部事件统一成指标、五个插件如何组装成一份面板、以及这套「声明式上报 dashboard」的模式为什么可以平移到其他语言生态。

---

*Alex Koutmos 目前是 [Whoosh.io](http://Whoosh.io) 的 Founding Engineer。他在 2015 年读了 Saša Jurić 的《Elixir in Action》之后迷上 BEAM，自 2016 年起专业从事 Elixir 开发。Alex 还在 <https://akoutmos.com> 发布 Elixir 博客，在 Twitter 上以 #MyElixirStatus 标签分享 Elixir 技巧。不在 [BeamRadio](https://www.beamrad.io) 播客上时，他在 [Hex.pm](http://Hex.pm) 维护几个 Elixir 库。*

我用 Grafana 已经快四年了，这段时间它成了我做应用可观测性的首选工具。尤其在 Grafana 也能查看日志与 trace 之后，可观测性的三大支柱可以很容易地都在 Grafana 里呈现。因此，当我开始做 [Elixir PromEx](https://github.com/akoutmos/prom_ex) 这个库时，让 Grafana 成为指标面板的最终目标就很自然。简而言之，PromEx 致力于为众多流行的 Elixir 生态库同时提供 Prometheus 指标与 Grafana dashboard，配置时间不到 5 分钟。为了看清 PromEx 如何利用 Grafana，我们来剖析一下它的架构，看看它用到了 Grafana HTTP API 的哪些部分。

下图是从库内部事件到 Grafana 面板的完整指标链路：

![PromEx 的指标链路：各库通过 :telemetry.execute 抛事件，PromEx 插件挂 handler 并把事件聚合成 Prometheus 指标暴露在 /metrics，再由 Grafana 抓取渲染。](/images/posts/grafana/649-get-instant-grafana-dashboards-for-prometheus-metrics-with-the-elixir-promex-library/01-metrics-pipeline.svg)

## PromEx 的内部实现

虽然 Grafana 与 Prometheus 并不绑定任何特定语言或生态，但我认为，没有 [BEAM Telemetry GitHub 组织](https://github.com/beam-telemetry)里那些 Erlang 与 Elixir 社区工具，PromEx 是不可能做出来的。这个组织里的工具，为 Erlang 与 Elixir 社区的库作者提供了一套一致的接口，让他们能把库内部事件暴露出来。这些 [Telemetry](https://github.com/beam-telemetry/telemetry) 事件随后可以被用来构造结构化日志、采集 Prometheus 指标，甚至作为 OpenTelemetry trace 的基础。库使用者要做的只是给这些 Telemetry 事件挂 handler，之后每当事件被触发，用户的回调就会被调用，并收到与该事件相关的 measurements 和 metadata。下面这段 Elixir 代码演示了这一点（摘自 [Broadway](https://github.com/dashbitco/broadway) 库）：

```
# Libraries publish metrics like so:
defp emit_start_event(name, start_time, messages) do
  metadata = %{name: name, messages: messages}
  measurements = %{time: start_time}
  :telemetry.execute([:broadway, :processor, :start], measurements, metadata)
end

# And you can attach to arbitrary events like so:
:telemetry.attach(
  "handler_id",
  [:broadway, :processor, :start],
  fn _event_name, event_measurement, metadata, _config ->
    IO.inspect("#{metadata.name} started processing a message at #{measurements.time}")
  end,
  nil
)
```

> 💡 **译注**：Telemetry 的价值在于把「埋点」和「消费」彻底解耦。库作者只负责在关键位置 `:telemetry.execute` 一次，事件里带哪些 measurement（数值，如耗时）与 metadata（标签，如操作名）由库自己定；而究竟是打日志、算 Prometheus 直方图，还是生成 OTel span，完全由应用侧挂的 handler 决定。正因如此，PromEx 才能在完全不改上游库代码的前提下，一次性给 134 个库产出指标——这也是它和「每个库自己做一套 Prometheus exporter」的根本区别。

截至撰写本文时，Hex.pm 上已有 [134 个库](https://hex.pm/packages/telemetry)使用 Telemetry 与上述工具。这意味着这 134 个库都以统一、易于消费的格式暴露内部事件。有了这个一致的基础，PromEx 提供了插件式的框架，让你可以按需把 Prometheus 指标采集器挂到这些 Telemetry 事件上。举例来说，假设我们有一个 [Phoenix](https://www.phoenixframework.org/) Web 应用，它通过 [Ecto](https://github.com/elixir-ecto/ecto) 使用 Postgres，并且用了任务处理库 [Oban](https://github.com/sorentwo/oban)。用 PromEx，我们可以写一个配置模块，按需为这些库暴露的 Telemetry 事件挂上 handler（具体挂哪些由 plugins 函数定义）：

```
defmodule MyCoolApp.PromEx do
  use PromEx, otp_app: :web_app

  @impl true
  def plugins do
    [
      PromEx.Plugins.Application,
      PromEx.Plugins.Beam,
      {PromEx.Plugins.Phoenix, router: MyCoolAppWeb.Router},
      {PromEx.Plugins.Ecto, repos: [MyCoolApp.Repo]},
      {PromEx.Plugins.Oban, oban_supervisors: [Oban]}
    ]
  end

  @impl true
  def dashboard_assigns do
    [
      datasource_id: "prometheus"
    ]
  end

  @impl true
  def dashboards do
    [
      {:prom_ex, "application.json"},
      {:prom_ex, "beam.json"},
      {:prom_ex, "phoenix.json"},
      {:prom_ex, "ecto.json"},
      {:prom_ex, "oban.json"}
    ]
  end
end
```

仅仅在 plugins 函数里写了五行代码，我们就获得了应用本身（依赖、运行时长等）、Erlang 虚拟机、Phoenix（Web 框架）、Ecto（数据库库）与 Oban（任务处理库）的 Prometheus 指标。那么 Grafana 在其中扮演什么角色？下一节讨论 dashboards 函数时我们会展开说明。

## 利用 Grafana HTTP API

我在使用各种监控方案时最大的痛点之一，就是 dashboard 的开发与部署。流程永远是：应用部署完成之后，手工进到我的 Grafana 实例里，调整已有的可视化、再加上新的可视化。此外，dashboard 从来不在任何源码管理系统中，所以你无法对可视化里的 PromQL 查询做 code review，也就无法确认自己可视化的东西是否正确。最后，当应用从 DEV 走到 STAGING 再到 PROD 时，也从来没有任何把 Grafana dashboard 在环境间晋级（promote）的流程。在我看来，既然 dashboard 呈现的是某个特定版本应用的指标，它的生命周期就应该和应用的生命周期对齐。

为了修补这些痛点，PromEx 随包提供对应的 Grafana dashboard，用来可视化每个插件采集到的指标（你也可以自己写插件与 dashboard，用与官方插件、官方 dashboard 完全相同的方式来复用 PromEx）。于是，随着 PromEx 发布新版本，你会自动获得新的 Prometheus 指标与 Grafana dashboard，什么都不用做。实现上，PromEx 利用 Grafana 的 [Dashboard API](https://grafana.com/docs/grafana/latest/http_api/dashboard/) 在应用初始化时上传 dashboard，这样你永远不必再操心上传或编辑 dashboard。此外，通过 [Annotations API](https://grafana.com/docs/grafana/latest/http_api/annotations/)，PromEx 还会给 dashboard 打注解，让你能拿到应用实例启动与停止的生命周期标记。这意味着你可以完全不投入精力，就得到这样的 dashboard。（原文此处配有一张成品 dashboard 的截图，抓取时丢失。）

下图是这套自动部署逻辑用到的两个 API 入口：

![应用启动时 PromEx 同时调用两个接口：Dashboard API 上传或覆盖面板定义，Annotations API 写入实例启动/停止标记。](/images/posts/grafana/649-get-instant-grafana-dashboards-for-prometheus-metrics-with-the-elixir-promex-library/02-grafana-http-api.svg)

## PromEx 的下一步

目前 PromEx 的计划里有几件事，包括：

- 可选地把 [Grafana Agent](https://github.com/grafana/agent) 打包并由 PromEx 监管，这样指标可以直接从应用通过 remote_write 推送到远端的 Prometheus 实例。
- 增加更多库插件。PromEx 目前有 6 个官方插件，而使用 Telemetry 的社区库有 134 个，还有相当多的工作要做。
- 与 OpenTelemetry Erlang/Elixir 项目集成，并提供对 [exemplar](https://grafana.com/blog/2021/03/31/intro-to-exemplars-which-enable-grafana-tempos-distributed-tracing-at-massive-scale/) 的支持。

> 💡 **译注**：把 dashboard JSON 当发布物、启动时用 API 覆盖上传，本质上是把 Grafana 当成「可视化的运行时」而不是「配置中心」。这个思路的代价要注意：`POST /api/dashboards/db` 默认是覆盖同名 dashboard，多个实例同时启动会互相覆盖同一个 uid；生产上通常要配合 `overwrite` 语义、固定 uid，或者干脆每个环境一套独立的 Grafana 与固定 `datasource_id`（也就是上面 `dashboard_assigns` 的作用）。这也是为什么作者强调 dashboard 应该跟应用版本一起晋级，而不是在共享实例上被多版本反复改写。

## 结论

虽然 PromEx 是专为 Erlang/Elixir 生态打造的，但我相信这里用到的模式适用于许多其他语言与生态。Grafana HTTP API 功能丰富，确实让你可以把 Grafana 当作一个 dashboard 托管工具来用，从而对 dashboard 如何部署获得细粒度的控制。另一个好处是，当 Grafana 跑在你自己的机器上时，你可以在开发阶段随着新功能的加入不断更新 dashboard，并且确信它们会在该上线的时候上线。

---

## 总结

- **把 dashboard 纳入发布物是关键一步**：一旦 dashboard JSON 跟应用代码同仓同版本，PromQL 就能被 review、能被回滚，环境晋级也不再靠人肉复制。
- **Telemetry 式的统一事件层是规模化的前提**：134 个库共用一套事件约定，才让「一个库产出 134 份指标」成为可能；否则插件框架再优雅也无米下炊。
- **声明式配置的边界在插件**：`plugins/0` 五个条目换来五类指标，但插件未覆盖的库仍需自己写插件——这是它当前最大的缺口，也是路线图里「6 到 134」那件事。
- **自动上传要处理多实例冲突**：默认覆盖语义加上多实例启动，容易互相覆盖同一份 dashboard，需靠固定 uid、`overwrite` 语义或按环境隔离来规避。
- 一句话：PromEx 真正示范的不是某个 Elixir 库，而是「监控面板应该和它监控的进程有同一个生命周期」这个可迁移的原则。
