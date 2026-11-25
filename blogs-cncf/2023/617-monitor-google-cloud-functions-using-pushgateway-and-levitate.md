# 用 Pushgateway 与 Levitate 监控 Google Cloud Functions

> 原文标题：Monitor Google Cloud Functions using Pushgateway and Levitate
> 原文链接：https://www.cncf.io/blog/2023/11/27/monitor-google-cloud-functions-using-pushgateway-and-levitate/
> 发布日期：2023-11-27
> 原文作者：Aniket Rao

---

## 核心要点

- Serverless 函数「跑完即退」，pull 模型抓不到它，因此这类工作负载必须改用 push 模型：函数执行完主动 POST 指标到 Pushgateway。
- 完整链路是 4 段：`GCP Cloud Function` →（HTTP POST）→ `Pushgateway` →（Prometheus scrape `/metrics`）→ `Prometheus` →（remote write）→ `Levitate`。
- Pushgateway 本质是**指标缓存**，不是数据库：它把瞬时任务的最后一次指标留存到 Prometheus 下一次抓取为止。
- Prometheus 侧只需一个 `job_name: pushgateway` 的 scrape 配置，且必须开 `honor_labels: true`，否则函数自带的 label 会被 Prometheus 的 target label 覆盖。
- 入库代码只有三行：`CollectorRegistry()` 建独立 registry、`Gauge`/`Counter` 打点、`push_to_gateway(url, job='...', registry=...)` 推送。
- 整套方案与 FaaS 厂商无关，示例仓库 `last9/faas-monitoring` 用 docker-compose 同时跑起了函数、Pushgateway 与 Vmagent。

## 导读

这篇文章回答一个很具体的问题：Prometheus 天生是 pull 模型，而 Google Cloud Functions 是异步、间歇、跑完就退的工作负载，抓取时刻大概率函数根本没在跑，那指标怎么进 Prometheus？作者的答案是插入一层 Pushgateway 做缓存，再让 Prometheus 照常去抓 Pushgateway。文章按链路顺序拆解了四个环节，给出了 Python 打点与推送的完整代码、Pushgateway 的 Docker 启动命令、Prometheus 的 scrape 配置，最后用 remote write 把数据转存到长期存储。适合正在给 FaaS / 批处理任务补监控的人按图索骥。

---

如何用 Prometheus Pushgateway 和 Levitate，以 push 模型监控 Google Cloud Functions 上的 serverless 异步任务。

这是一篇关于用 Prometheus 生态监控 Google Cloud Functions 的详细文章。我们讨论指标数据从 Google Cloud Platform（GCP）Cloud Functions 到 Prometheus Pushgateway、再到 Prometheus scrape job、最终到具备更高可用性与持久性的 remote write 指标存储的完整数据流。

## 监控 Google Cloud Functions

传统上，基于 Prometheus 的系统会周期性地抓取（scrape）目标、拉取（pull）指标。但这个策略在 Google Cloud Functions 上并不奏效。Google Cloud Function 的工作负载是异步的——它们周期性运行，或在特定条件满足时被调用。对这类工作负载，抓取指标这种 pull 模型是徒劳的：考虑到抓取频率，指标数据是否存在根本没有保证。因此，push 模型更适合这类工作负载。

下图是整条链路：

{{< figure src="/images/posts/cncf/617-monitor-google-cloud-functions-using-pushgateway-and-levitate/01-push-flow.svg"
    caption="函数执行完主动把指标 POST 给 Pushgateway，Prometheus 照常 scrape Pushgateway 的 /metrics，再通过 remote write 转存到 Levitate。" >}}

[Pushgateway](https://prometheus.io/docs/practices/pushing/) 是 Prometheus 生态中的一个组件，正好可以用在这个场景里接收推送的指标。

### 从 GCP Cloud Function 到 Pushgateway

流程从 Google Cloud Functions 开始。这些小块代码由事件触发、在云上运行。最好给这些函数加上插桩（instrumentation）来采集指标（比如函数执行耗时、错误率等）。函数被触发并执行完成后，把它的指标发送给 Prometheus Pushgateway——通过 HTTP POST 请求完成，指标数据放在请求体里。

### Pushgateway

Prometheus Pushgateway 是一个指标缓存。它的主要用例是收集那些间歇运行、无法被实时抓取的 job 的指标（比如批处理 job，或者本文这种 serverless 函数）。Pushgateway 会保存这些指标，直到 Prometheus 来抓取它们。

> 💡 **译注**：Pushgateway 常被误当成「时序数据库」用，其实它只保留每个 grouping key（`job` + 自定义 label 组合）的**最后一次推送**，不带时间序列历史，也不做去重或合并。所以它适合「任务结束时打个终态快照」，不适合「持续上报采样值」——后者会丢掉中间过程，而且在 Prometheus 侧看到的时间戳永远是最近一次 push 的时间。另外它不会主动清空数据，任务下线后残留的 stale 指标需要手动 `DELETE` 或重启。

### Prometheus 抓取任务

Prometheus 被配置为按固定周期从各个来源抓取指标。在这个场景里，其中一个来源就是 Pushgateway。Prometheus 执行 scrape 时，会对 Pushgateway 的 `/metrics` 端点发起 HTTP 请求，该端点返回当前全部指标数据。

### 从 Prometheus 到 remote write 存储

Prometheus 有一个叫 [remote write](https://last9.io/blog/what-is-prometheus-remote-write) 的特性，允许它把采集到的指标数据发送到远端数据存储，也就是 Levitate。当 Prometheus 向另一个存储 remote write 时，它会把收集到的全部数据发出去，其中就包括从 Pushgateway 抓到的指标。

数据流如下：

```
GCP Cloud Function -> (HTTP POST) -> Pushgateway -> (Prometheus Scrape) -> Prometheus -> (Prometheus Remote Write) -> Remote Write Data Store
```

这条链路的每一段都可以加监控和日志以获得更多可见性，每个组件也都可以通过网络规则和访问控制做安全加固，以保证指标数据的安全与完整性。

## 如何给 Google Cloud Functions 加插桩

给 Google Cloud Functions 加插桩、把指标推送到 Prometheus Pushgateway，做法是在函数代码里使用 Prometheus client 库。

### 引入 Prometheus client 库

首先，为你选用的编程语言引入对应的 Prometheus client 库。完整列表可以在[这里](https://prometheus.io/docs/instrumenting/clientlibs/)找到。

### 注册指标

在代码中定义并注册 Prometheus 指标。指标类型包括 counter、gauge、histogram 和 summary。例如在 Python 里，可以这样创建一个 gauge 指标：

```
from prometheus_client import CollectorRegistry, Gauge, push_to_gateway

# Create Prometheus metrics
registry = CollectorRegistry()

# Gauge for account balance with 'account_id' label
balance = Gauge('bank_account_balance', 'Current account balance', ['account_id'], registry=registry)

# Counter for successful auto-debit transactions
successful_debits = Counter('bank_auto_debit_successful', 'Successful auto-debit transactions', registry=registry)

# Counter for failed auto-debit transactions
failed_debits = Counter('bank_auto_debit_failed', 'Failed auto-debit transactions', registry=registry)
```

### 在函数中更新指标

在函数内部，根据应用行为更新指标值。例如递增一个 counter，或设置一个 gauge 的值：

```
balance.labels(account_id=account_id).set(amount) # Set gauge value
successful_debits.inc() # Increment counter
```

根据应用的行为或性能表现更新指标。需要多少指标就创建、更新多少指标。

### 把指标推送到 Prometheus Pushgateway

定期把采集到的指标推送到 Prometheus Pushgateway。下面是在 Python 中推送指标的写法：

```
# Push metrics to Prometheus Pushgateway
  try:
    push_to_gateway(pushgateway_url, job='bank_auto_debit', registry=registry)
    print(f"Metrics pushed to Prometheus Pushgateway: {pushgateway_url}")
  except Exception as e:
    print(f"Failed to push metrics: {e}")
```

Pushgateway 会保存这些指标，直到 Prometheus 来抓取它们。

## 如何搭建 Pushgateway

搭建 Prometheus Pushgateway 有两种方式：使用预构建的 Docker 镜像，或直接下载并运行二进制。

下面是两种方式的简要说明。

### 使用 Docker

如果你已经装了 Docker，可以用预构建镜像启动一个 Pushgateway 实例：

```
docker run -d -p 9091:9091 prom/pushgateway
```

`-d` 参数让 Docker 在后台运行容器；`-p 9091:9091` 把容器内的 9091 端口映射到宿主机的 9091 端口。

执行这些命令后，你应该能通过 `http://localhost:9091` 访问 Pushgateway。

## 用 Prometheus Agent 从 Pushgateway 抓取指标

和任何 [Prometheus exporter](https://last9.io/blog/best-practices-using-and-writing-prometheus-exporters/) 一样，Pushgateway 同样在 `/metrics` 端点暴露指标。根据你运行的 Pushgateway 实例数量，需要在 Prometheus 的 scrape 配置中把它们声明为 target。

scrape 配置示例：

```
scrape_configs:
  - job_name: 'pushgateway'
    honor_labels: true
    static_configs:
      - targets: ['<pushgateway-address>:9091']
```

> 💡 **译注**：`honor_labels: true` 这一行不能省。默认情况下，Prometheus 发现目标时会给自己抓来的样本打上 `job`、`instance` 等 label；如果抓到的指标里已经有同名 label（Pushgateway 会带上推送时指定的 `job`），默认行为是给抓来的那个改名成 `exported_job`，于是你的 `job="bank_auto_debit"` 就变成了 `exported_job`，所有按 `job` 聚合的查询会静默地落空。`honor_labels: true` 表示「冲突时保留指标自带的，丢掉 target 上的」，这正是 Pushgateway 场景需要的。

## 通过 remote write 把数据写入 Levitate

与其把指标存在本地，不如把它们发送到像 [Levitate](https://last9.io/levitate-tsdb) 这样的长期存储做进一步分析。

这里最后一步是声明远端 TSDB 端点，由它接收 Prometheus agent 写入的全部指标数据。本例中我们把 Levitate 作为远端 TSDB 的首选。如何向 Levitate remote write 的文档见[这里](https://docs.last9.io/docs/levitate-integrations-prometheus)。

## 示例配置

这个仓库里有一套 docker-compose 配置，把一个用 prometheus client 库插桩的 Python 函数作为服务运行，同时跑起 Pushgateway 和 [Vmagent](https://docs.last9.io/docs/levitate-integrations-vmagent)，由 Vmagent 负责采集、抓取并把指标运送到 Levitate。这套配置与任何 FaaS 厂商无关。仓库地址：<https://github.com/last9/faas-monitoring>。

## 结语

通过给 serverless 函数加插桩，你可以采集指标并推送到 Prometheus Pushgateway，让这些指标可被监控与分析。你还可以把它们推送到像 [Levitate](https://last9.io/levitate-tsdb) 这样的长期存储。

---

## 总结

- **push 是手段，不是目的**：真正的原因是「抓取时刻函数不一定存在」。判断要不要引入 Pushgateway，只需问一句：这个工作负载的存活时间是否远短于 scrape interval？如果是，pull 就注定丢数据。
- **Pushgateway 是指标缓存，不是存储**：它只保留每个 grouping key 的最后一次推送，没有历史、不会自动过期。想要历史必须靠 Prometheus 抓走后 remote write 到长期存储（本例的 Levitate）。
- **`honor_labels: true` 是配置里的必选项**：不开会把你推送时的 `job` 标签改名成 `exported_job`，导致所有按 `job` 的查询静默失效，这是这类方案最常见的踩坑点。
- **插桩成本很低**：用官方 client 库，三件事——建独立 `CollectorRegistry`、打点、`push_to_gateway`。用独立 registry 而非默认 registry，可以避免把进程自带的内建指标一起推上去。
- **方案与 FaaS 厂商无关**：示例里换成 Vmagent 采集同样成立，Pushgateway 只要求「能发 HTTP POST」，不绑定 GCP。
