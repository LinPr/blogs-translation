# 用 Prometheus Exporter 监控 Cloudflare Workers

> 原文标题：Monitor Cloudflare workers using Prometheus Exporter
> 原文链接：https://www.cncf.io/blog/2024/02/21/monitor-cloudflare-workers-using-prometheus-exporter/
> 发布日期：2024-02-21

---

## 核心要点

- Cloudflare Workers 是 serverless 运行时，只在被调用时存在，传统 Prometheus 的「周期抓取静态 target」模型对它天然失效。
- 解法是 [cloudflare-exporter](https://github.com/lablabs/cloudflare-exporter)：它用 Cloudflare API Key 主动查询 Monitoring API，把结果重新暴露在 `/metrics` 上，供 Prometheus 抓取。
- 一条完整链路是 `Cloudflare 账户 → exporter → Prometheus Agent → remote write → Levitate` 这类长期存储，抓取间隔示例为 `1m`、超时 `30s`。
- 关键的四个 Worker 指标是 `cloudflare_worker_cpu_time`、`cloudflare_worker_duration`、`cloudflare_worker_errors_count`、`cloudflare_worker_requests_count`，均按 script name 维度聚合。
- exporter 支持容器与 `systemctl` 二进制两种部署形态，Kubernetes 下另有 Helm Chart；配套 Grafana 面板沿用社区现成的 13133 号 dashboard。

## 导读

Prometheus 的世界观是「我去抓你」，而 Cloudflare Workers 的世界观是「你调用我，我才运行」——这两套模型正好对不上。这篇文章给出的答案是插入一个转换层：让 exporter 代替 Prometheus 去「问」Cloudflare，再让 Prometheus 用熟悉的方式抓 exporter。读完之后你能拿到完整的抓取配置、需要打开的 API 权限、四个核心 Worker 指标的名字，以及把数据落到长期存储的 remote write 路径。如果你正在用 serverless 但监控栈仍然是 Prometheus，这篇就是那条最短的桥。

---

*本文为成员投稿，原载于 [Last9 的博客](https://last9.io/blog/monitor-cloudflare-workers-using-prometheus-exporter/)，作者 Aniket Rao。*

下面是关于用 Prometheus Exporter 监控 [Cloudflare Workers](https://workers.cloudflare.com/) 的详细讲解。我们会讨论 [Prometheus Cloudflare Exporter](https://github.com/lablabs/cloudflare-exporter) 如何从你的 Cloudflare 账户拉取指标的数据流；随后通过对 exporter 的抓取，我们把指标 remote write 到 Levitate 这样的长期指标存储里。

## 监控 Cloudflare Workers

传统上，基于 Prometheus 的监控系统会周期性地抓取（scrape）目标并拉取指标。然而这套策略在 Cloudflare Workers 上并不好使。Cloudflare Workers 是 serverless 的，意味着它们只在被调用时才运行，和 Functions as a Service 非常类似。

> 我写过一篇关于[用 Prometheus 监控 Google Cloud Functions](https://last9.io/blog/monitor-google-cloud-functions-using-prometheus-and-pushgateway/) 的文章。

Cloudflare Workers 发布的指标并不是 Prometheus 格式，所以我们需要一个 [Prometheus exporter](https://last9.io/blog/best-practices-using-and-writing-prometheus-exporters/) 把它们转换成 Prometheus 格式，然后再去抓取。

下图展示了这条数据流。

{{< figure src="/images/posts/cncf/724-monitor-cloudflare-workers-using-prometheus-exporter/01-data-flow.svg"
    caption="Cloudflare Workers 指标数据流：exporter 把只能经 API 查询的 push 型数据翻译成标准 `/metrics` 端点，Prometheus 抓取后再 remote write 到长期存储。" >}}

### Cloudflare Prometheus Exporter

由于 Cloudflare Workers 属于 Cloudflare 的基础设施，它们会把自己的指标发布到对应的客户账户下。这些指标可以用 Cloudflare Monitoring API 查询，而 [Cloudflare Exporter](https://github.com/lablabs/cloudflare-exporter) 做的正是这件事。这个 exporter 会频繁地向你的 Cloudflare 账户查询指标，具体返回哪些指标及其取值，取决于你的 Cloudflare Worker 用量。和任何 Prometheus exporter 一样，采集到的指标会暴露在 `/metrics` 端点上，并使用一个默认端口，供任意抓取器抓取。

exporter 需要 Cloudflare API Key 才能执行这些查询操作。完整的配置选项列表见[这里](https://github.com/lablabs/cloudflare-exporter#configuration)。

> 💡 **译注**：为什么非要中间加一个 exporter，而不能让 Prometheus 直连 Cloudflare？因为 Prometheus 的抓取模型要求「目标有一个稳定的地址，且该地址自己愿意在任何时刻被拉取」；而 Cloudflare 的指标是按账户、按时间段聚合的查询结果，没有长期存活的进程，也没有「当前值」这种概念。exporter 的作用是把「按需查询」变成「常驻端点」，代价是引入了它自己的抓取周期与 API 限流——所以 `scrape_interval` 设得过短，实际压力落在 Cloudflare API 上，而不是 Worker 上。

### 安装

Cloudflare Exporter 既可以作为容器化工作负载部署，也可以作为二进制、以 `systemctl` 服务的形式跑在虚拟机上。可以按照[文档](https://github.com/lablabs/cloudflare-exporter#docker)里的说明操作。

### Prometheus 抓取任务

我们可以配置 [Prometheus Agent](https://docs.last9.io/docs/levitate-integrations-prometheus) 从目标（也就是已部署的 Cloudflare Exporter 实例）抓取指标。当 Prometheus 执行抓取时，它会向 exporter 的 `/metrics` 端点发送一个 HTTP 请求，该端点返回当前全部指标数据。

下面是一个抓取配置示例。

```
global:
  scrape_interval: 1m
  scrape_timeout: 30s

scrape_configs:
  - job_name: "cloudflare-exporter"
    static_configs:
      - targets: ["<internal-ip-cloudflare-exporter-vm>:9090"]
```

如果你在 Kubernetes 里运行，可以使用这个 [Helm Chart](https://github.com/lablabs/cloudflare-exporter#helm-chart-repository)。

### Remote Write 指标

Prometheus 有一个叫 [「remote write」](https://last9.io/blog/what-is-prometheus-remote-write) 的特性，允许它把采集到的指标数据发送到远程数据存储；在本例中我们用的是 [Levitate](https://last9.io/levitate-tsdb/)。

> 按照文档操作即可[用 Prometheus Agent 发送指标](https://docs.last9.io/docs/levitate-integrations-prometheus)。

## 有哪些可用指标？

你可以参考 [Cloudflare Exporter](https://github.com/lablabs/cloudflare-exporter#list-of-available-metrics) 的 GitHub 仓库，那里维护着可用指标的清单。下面是一些与 Cloudflare Worker 相关的指标。

```
# CPU time quantiles by script name
cloudflare_worker_cpu_time

# Duration quantiles by script name (GB*s)
cloudflare_worker_duration

# Number of errors by script name
cloudflare_worker_errors_count

# Number of requests sent to worker by script name
cloudflare_worker_requests_count
```

完整的指标列表见[这里](https://github.com/lablabs/cloudflare-exporter#list-of-available-metrics)。

## Grafana 面板

构建 Cloudflare Prometheus Exporter 的那群好心人也发布了一个 Grafana 面板。可以从[这里](https://grafana.com/grafana/dashboards/13133-cloudflare-zone-analytics/)下载。

## 结论

借助 Cloudflare Prometheus exporter，你可以监控自己的 Cloudflare Workers。你也可以把它们推送到 [Levitate](https://last9.io/levitate-tsdb) 这样的长期存储，以获得持久化和长期分析能力。

## 总结

- **模型冲突是问题根源**：pull 型抓取遇上 push 型 serverless，缺的不是权限而是「可被抓取的常驻端点」，exporter 就是补这个位。
- **抓取周期是最容易设错的参数**：`scrape_interval: 1m` 意味着每分钟一次 Cloudflare API 调用；调小不会让数据更精确，只会更快撞上限流。
- **exporter 的指标维度是 script name**：CPU 时间与持续时间都是分位数，所以看的是分布而非均值；`cloudflare_worker_duration` 的单位是 GB·s，理解这一点才能正确设阈值。
- **落地只差三样东西**：一个带 API Key 的 exporter 实例、一段 `static_configs` 抓取配置、一个 remote write 目标；Kubernetes 场景可以直接用 Helm Chart 省掉前两步。
- **面板不用自造**：社区现成的 Grafana dashboard（13133）覆盖了 zone 级分析，接上数据源即可先看起来，再按需裁剪。
- 一句话：能在 Cloudflare 上查到的指标，都能被 Prometheus 抓到——只要你愿意在中间放一个翻译官。
