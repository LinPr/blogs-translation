# 认识 Grafana Beyla：面向应用可观测性的开源 eBPF 自动插桩

> 原文标题：Introducing Grafana Beyla: open source ebpf auto-instrumentation for application observability
> 原文链接：https://grafana.com/blog/grafana-beyla-open-source-ebpf-auto-instrumentation/
> 发布日期：2023-09-14

---


## 核心要点

- delay 会人为拉长服务响应时间。例如 curl "http://localhost:8080/bar?delay=3s" 需要 3 秒才返回响应
- 例如下面这个请求会发送 6 字节的 POST body，服务会花 200ms 才响应
- 请求速率、错误图表和耗时与入站流量图表类似，唯一区别是客户端侧把 4xx 返回码也算作错误
- 上面的 HTTP 服务会接受 8080 端口上的任何请求，并允许借助两个 query 参数改变行为
- 错误率：以 5xx HTTP 响应或非零 gRPC 响应占总请求的百分比表示，按返回码分组

## 导读

delay 会人为拉长服务响应时间。例如 curl "http://localhost:8080/bar?delay=3s" 需要 3 秒才返回响应；例如下面这个请求会发送 6 字节的 POST body，服务会花 200ms 才响应；请求速率、错误图表和耗时与入站流量图表类似，唯一区别是客户端侧把 4xx 返回码也算作错误。全文分 7 个小节展开。

---

> 更新：在 2023 年 11 月 14 日 ObservabilityCON 2023 的开场主题演讲中，我们宣布随着 Beyla 1.0 的发布，Grafana Beyla 正式 GA。想了解这个开源 eBPF 自动插桩工具的最新增强与功能，请查看我们[最新的博客](https://grafana.com/blog/2023/11/14/grafana-beyla-1.0-release-zero-code-instrumentation-for-application-telemetry-using-ebpf/?pg=blog&plcmt=body-txt)。
>
> 想试试 Grafana 的应用可观测性，但又没时间为应用做适配？

要正确地给应用插桩，通常你得在部署或打包时加入语言 agent。而在 Go 这样的语言里，正经的插桩还意味着要手动添加 tracepoint。无论哪种方式，加完插桩后你都得重新部署到预发或生产环境。

自动插桩（auto-instrumentation）把应用可观测性的采用曲线压平了。正因如此，我们很自豪地介绍 [Grafana Beyla](https://github.com/grafana/beyla) —— 一个开源的 eBPF 自动插桩工具，目前处于 public preview。Beyla 能为 Linux 上的 HTTP/S 与 gRPC 服务上报基础事务的 span 信息，以及 [RED 指标](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/?pg=grafana-beyla-open-source-ebpf-auto-instrumentation&plcmt=in-text)（Rate-Errors-Duration）—— 而且完全不需要修改代码手动插入探针。

本文将走一遍如何为更好的应用可观测性而搭建并配置 Grafana Beyla 与 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)。此外我们还会分享 Beyla 路线图的下一步愿景。

> ### 为什么叫 Beyla？
>
> 与我们许多开源项目一样，我们从斯堪的纳维亚的根出发，从北欧神话中取了 [Beyla](https://en.wikipedia.org/wiki/Beyla) 这个名字。

## 什么是 eBPF？

[eBPF](https://ebpf.io/what-is-ebpf/) 全称 Extended Berkeley Packet Filter，它允许你把自写的程序挂到 Linux 内核的不同位置。eBPF 程序以特权模式运行，因此可以检视内核各个部分的运行时信息：系统调用、网络栈，甚至能在用户空间程序里插入探针。

eBPF 程序是安全的，因为它们是为自己的[虚拟机指令集](https://docs.kernel.org/bpf/instruction-set.html)编译的，随后在一个沙箱环境中运行 —— 每个被加载的程序都会预先校验内存访问是否安全、执行时间是否有限。与早期的原生编译 Kprobes、Uprobes 等技术不同，写得很糟糕的探针没机会把你的内核搞挂。

校验通过后，eBPF 二进制会被 JIT（Just-In-Time）编译成宿主原生架构（x86-64、ARM64 等），从而高效快速执行。

eBPF 代码由用户空间中的普通程序加载，内核与用户空间程序可以通过 eBPF 规范提供的一整套通信机制交换信息：ring buffer、array、hash map 等。

%3Aquality(90)%2F&w=3840&q=75)

下图示意 Beyla 借助 eBPF 观测应用的基本原理：

```
  用户空间                   内核空间
  ┌──────────────────┐      ┌───────────────────────────┐
  │  Go HTTP 服务    │      │  eBPF 探针                 │
  │  :8080           │◀─────│  · socket / syscall 层    │
  └──────────────────┘      │  · 抓取请求与响应元数据   │
                            └───────────┬───────────────┘
                                        │ ring buffer
  ┌──────────────────┐                  ▼
  │  Beyla 进程      │◀─────────────────┘
  │  （需 CAP_SYS_ADMIN）              │
  │   ┌────────────┐ │                  │
  │   │ 聚合 RED   │ │                  │
  │   └─────┬──────┘ │                  │
  └─────────┼────────┘                  │
            ▼                           │
   /metrics (:8999)  ──▶ Prometheus 抓取 ┘
```

Beyla 在内核侧采集网络请求的事实，在用户侧聚合成 RED 指标；应用本身对此一无所知，因此无需重新编译。

## 如何准备一个待插桩的服务

要运行 Grafana Beyla，首先需要一个待插桩的服务。在本快速上手教程中，我们建议对任何使用以下库的 HTTP、HTTPS 或 gRPC Go 服务做插桩：

- 标准库 `net/http`
- [Gorilla Mux](https://github.com/gorilla/mux)
- [Gin](https://gin-gonic.com/)
- [gRPC-Go](https://github.com/grpc/grpc-go)

此外，你也可以对其他语言编写的 HTTP 与 HTTPS 服务插桩：NodeJS、Python、Rust、Ruby、Java（仅 HTTP）等。

如果你此刻没有可插桩的具体可执行文件，可以创建个简单服务用于测试。新建一个纯文本文件 `server.go`，在编辑器中打开并粘贴以下代码：


```go
package main

import (
    "net/http"
    "strconv"
    "time"
)

func handleRequest(rw http.ResponseWriter, req *http.Request) {
    status := 200
    for k, v := range req.URL.Query() {
        if len(v) == 0 {
            continue
        }
        switch k {
        case "status":
            if s, err := strconv.Atoi(v[0]); err == nil {
                status = s
            }
        case "delay":
            if d, err := time.ParseDuration(v[0]); err == nil {
                time.Sleep(d)
            }
        }
    }
    rw.WriteHeader(status)
}

func main() {
    http.ListenAndServe(":8080",
                 http.HandlerFunc(handleRequest))
}
```

上面的 HTTP 服务会接受 8080 端口上的任何请求，并允许借助两个 query 参数改变行为：

- `status` 会覆盖返回的 HTTP 状态码（默认 200）。例如 `curl -v "http://localhost:8080/foo?status=404"` 会返回 404 状态码。
- `delay` 会人为拉长服务响应时间。例如 `curl "http://localhost:8080/bar?delay=3s"` 需要 3 秒才返回响应。

你可以下载本教程的 server.go 文件，然后这样运行：


```bash
$ go run server.go
```

## 下载 Grafana Beyla

ℹ️ *为简单起见，本教程演示如何把 Beyla 当作普通操作系统进程来手动运行。其他运行方式可参阅文档：[把 Beyla 作为 Docker 容器运行](https://grafana.com/docs/beyla/v1.0.x/setup/?pg=blog&plcmt=body-txt)或[在 Kubernetes 中部署 Beyla](https://grafana.com/docs/beyla/v1.0.x/setup/kubernetes/?pg=blog&plcmt=body-txt)。*

你可以从代码仓库的 [Beyla releases 页面](https://github.com/grafana/beyla/releases/tag/v1.0.1)下载 Beyla 可执行文件。确保选择与你的处理器架构兼容的版本。更多信息请参阅[以独立进程运行 Beyla](https://grafana.com/docs/beyla/v1.0.x/setup/standalone/?pg=grafana-beyla-open-source-ebpf-auto-instrumentation&plcmt=in-text) 文档。

或者，你也可以直接用 `go install` 下载 Grafana Beyla 可执行文件：


```bash
go install github.com/grafana/beyla/cmd/beyla@latest
```

## 插桩一个运行中的服务

Beyla 运行至少需要两个配置项：

- **待插桩可执行文件的选择器。**你可以按可执行文件名选择（`EXECUTABLE_NAME` 环境变量），或按它开放的端口选择（`OPEN_PORT` 环境变量）。
- **指标 exporter。**本教程中，自动插桩的指标通过一个 [Prometheus](https://prometheus.io/) 抓取端点导出（`BEYLA_PROMETHEUS_PORT` 环境变量），部分 trace 则输出到标准输出（设置 `PRINT_TRACES=true` 环境变量）。

想了解如何配置其他 exporter（例如 [OpenTelemetry](https://opentelemetry.io/) 的 trace 与 metric），以及更多配置项，请查阅 [Beyla 文档的配置章节](https://grafana.com/docs/beyla/v1.0.x/configure/options/?pg=blog&plcmt=body-txt)。

上一节的服务运行起来之后，我们就可以执行前面「下载」一节拿到的 `beyla` 命令来插桩它。

我们把 Beyla 配置为插桩占用 8080 端口的可执行文件，通过标准输出打印 trace，并在 `localhost:8999/metrics` HTTP 端点暴露 RED 指标。

记住，运行插桩进程需要管理员权限：


```bash
$ BEYLA_PROMETHEUS_PORT=8999 PRINT_TRACES=true OPEN_PORT=8080 sudo -E beyla
```

现在可以在另一个终端里测试被插桩的服务：


```bash
$ curl "http://localhost:8080/hello"
$ curl "http://localhost:8080/bye"
```

在若干日志之后，`beyla` 的标准输出应当会显示上述请求的 trace 信息：


```log
2023-04-19 13:49:04 (15.22ms[689.9µs]) 200 GET /hello [::1]->[localhost:8080] size:0B
2023-04-19 13:49:07 (2.74ms[135.9µs]) 200 GET /bye [::1]->[localhost:8080] size:0B
```

格式为：


```
Request_time (response_duration) status_code http_method path source->destination request_size
```

你可以试着玩弄 `curl` 命令，看看它如何影响 trace。例如下面这个请求会发送 6 字节的 POST body，服务会花 200ms 才响应：


```bash
$ curl -X POST -d "abcdef" "http://localhost:8080/post?delay=200ms"
```

Beyla 的标准输出会显示：


```log
2023-04-19 15:17:54 (210.91ms[203.28ms]) 200 POST /post [::1]->[localhost:8080] size:6B
```

另一个选择是，你甚至可以在后台另开一个终端制造一些人工负载：


```bash
$ while true; do curl "http://localhost:8080/service?delay=1s"; done
```

在 8080 端口的服务上玩了一会儿之后，你可以查询暴露在 `8999` 端口上的 Prometheus 指标：


```bash
$ curl http://localhost:8999/metrics
# HELP http_server_duration_seconds duration of HTTP service calls from the server side, in milliseconds
# TYPE http_server_duration_seconds histogram
http_server_duration_seconds_bucket{http_method="GET",http_status_code="200",service_name="testserver",le="0.005"} 1
http_server_duration_seconds_bucket{http_method="GET",http_status_code="200",service_name="testserver",le="0.005"} 1
http_server_duration_seconds_bucket{http_method="GET",http_status_code="200",service_name="testserver",le="0.01"} 1

(... 为节省篇幅此处省略 ...)
```

Beyla 可导出指标的完整清单请见 [Beyla 导出指标文档](https://grafana.com/docs/beyla/v1.0.x/metrics/?pg=blog&plcmt=body-txt)。

## 把数据发往 Grafana Cloud

确认应用已被正确插桩之后，我们可以加一个 Prometheus 采集器，读取自动插桩的指标并转发到 Grafana Cloud。（如果你还没有 Grafana Cloud 账号，可以[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！）读取指标并转发到 Grafana Cloud 有两种方式：

- [在主机上安装 Prometheus](https://grafana.com/docs/grafana-cloud/quickstart/noagent_linuxnode/?pg=blog&plcmt=body-txt#install-prometheus-on-the-node)，配置抓取与 remote write 来读取并转发指标。
- 使用 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt)，本教程演示这种方式。

### 下载并配置 Grafana Agent

⚠️ *本节简要说明如何在手动试验环境中下载与配置 Grafana Agent。Grafana Agent 安装配置流程的完整说明与推荐模式，请参阅[以 Flow 模式安装 Grafana Agent 的文档](https://grafana.com/docs/agent/latest/flow/setup/install/?pg=blog&plcmt=body-txt)。*

Grafana Agent 是一个 telemetry 采集器，可以帮你完成「采集 Beyla 导出的 Prometheus 指标并提交给 Grafana」这件事。

1. 在 GitHub 上找到最新的 [Grafana Agent 发布版本](https://github.com/grafana/agent/releases/)。
2. 对最新版本，挑选你偏好的包格式与所需架构。例如下载适用于 Intel/AMD 64 位架构的 0.34.3 压缩包：

   $ wget <https://github.com/grafana/agent/releases/download/v0.34.3/grafana-agent-linux-amd64.zip>

   $ unzip grafana-agent-linux-amd64.zip
3. 新建一个纯文本文件，例如命名为 `ebpf-tutorial.river`，把下面的内容拷进去 —— 它会告诉 Grafana Agent 从 Beyla 抓取 Prometheus 指标并转发到 Grafana Cloud。

   prometheus.scrape "default" { targets = [{"**address**" = "localhost:8999"}] forward\_to = [prometheus.remote\_write.mimir.receiver] } prometheus.remote\_write "mimir" { endpoint { url = env("MIMIR\_ENDPOINT") basic\_auth { username = env("MIMIR\_USER") password = env("GRAFANA\_API\_KEY") } } }
4. 注意它被配置为抓取 `localhost:8999` 地址上的指标，与上一节 `BEYLA_PROMETHEUS_PORT` 变量的值相同。另外，连接 Grafana Cloud 的详情（endpoint 与认证）将通过环境变量提供。

### 用你的 Grafana 凭证运行 Grafana Agent

在 Grafana Cloud 门户中，点击 **Prometheus** 区块里的 **Details** 按钮。然后拿到你的 Grafana Prometheus（Mimir）Remote Write endpoint、用户名，并生成一个具有指标写入权限的 Grafana API Key 复制下来：

%3Aquality(90)%2F&w=3840&q=75)

现在用上面的信息填充 `MIMIR_ENDPOINT`、`MIMIR_USER` 和 `GRAFANA_API_KEY` 环境变量来运行 Grafana Agent：


```bash
$ export MIMIR_ENDPOINT="https://prometheus-prod-01-eu-west-0.grafana.net/api/prom/push"
$ export MIMIR_USER="123456"
$ export GRAFANA_API_KEY="your api key here"
$ AGENT_MODE=flow ./grafana-agent-linux-amd64 run ebpf-tutorial.river

ts=2023-06-29T08:02:58.761420514Z level=info msg="now listening for http traffic" addr=127.0.0.1:12345
ts=2023-06-29T08:02:58.761546307Z level=info trace_id=359c08a12e833f29bf21457d95c09a08 msg="starting complete graph evaluation"
(更多日志....)
```

要验证指标是否被 Grafana 正确接收，可以到左侧面板选择 **Explore** 标签，在 Prometheus 数据源的 **Metrics Browser** 输入框中敲入 `http_`。在制造一些 HTTP 负载之后（例如像前面那样用 `curl`），你应该能在自动补全弹窗中看到新的指标名。要确保 Beyla 仍作为独立于 Grafana Agent 的进程在运行。

%3Aquality(90)%2F&w=3840&q=75)

### 添加 eBPF RED 指标看板

现在你可以开始编写 PromQL 查询，更好地可视化自动插桩的 RED 指标了，但为了省时间，我们提供了一个[包含基础信息的公开看板](https://grafana.com/grafana/dashboards/19923-beyla-red-metrics/?pg=blog&plcmt=body-txt)。

要把看板导入你的 Grafana 实例，在 Grafana 左侧面板选择 **Dashboards**。然后在 **Dashboards** 页面点击 **New** 下拉框，选择 **Import**：

%3Aquality(90)%2F&w=3840&q=75)

在 **Import via [grafana.com](https://grafana.com/?pg=grafana-beyla-open-source-ebpf-auto-instrumentation&plcmt=in-text)** 字段中，填入 Beyla RED 指标看板的 Grafana ID：`19077`。

按你的喜好重命名、选择文件夹，最重要的是，在底部 `prometheus-data-source` 弹窗里选好数据源。

*瞧*！你就能看到自己的 RED 指标了：

%3Aquality(90)%2F&w=3840&q=75)

该看板包含以下几部分：

- **所有被插桩服务中最慢的 HTTP 路由。**由于你只有一个服务，这里只出现一条。如果你把自动插桩配置为上报 HTTP 路由，可能会出现很多条目 —— 例如服务里每个 HTTP 路径一条。
- **最慢的 gRPC 方法。**由于本教程的测试服务只提供 HTTP，这张表是空的。
- **每个被插桩服务的入站（server）流量 RED 指标列表。**包括：

  - 请求速率：每秒请求数，按 HTTP 或 gRPC 返回码分组。
  - 错误率：以 5xx HTTP 响应或非零 gRPC 响应占总请求的百分比表示，按返回码分组。
  - 耗时：HTTP 与 gRPC 流量的平均值与高分位。
- **每个被插桩服务的出站（client）流量 RED 指标列表。**在上面的截图中它们是空的，因为测试服务并没有对其它服务发起 HTTP 或 gRPC 调用。

  - 请求速率、错误图表和耗时与入站流量图表类似，唯一区别是客户端侧把 4xx 返回码也算作错误。

在图表顶部，你可以用 **Service** 下拉框过滤想看的服务。

## 为什么用 Grafana Beyla 做应用可观测性

eBPF 已被证明是观察服务基础指标的快速、安全且可靠的方式。Grafana Beyla 不会取代你的语言 agent，但它会缩短你在应用中启用可观测性所需的时间 —— 因为它不需要任何修改、重新编译或重新打包。只需与服务一起运行，就能拿到指标。

eBPF 还能让你看到手工插桩看不到的东西。例如，Beyla 能展示一个请求从连接建立、进入队列，到其代码真正被执行之间花了多少时间。（这需要导出 OpenTelemetry trace，本教程未涉及该功能。）

Grafana Beyla 也有其局限。由于它提供的是通用指标与简单的 span 信息（还不是分布式 trace），我们仍然建议配合语言 agent 和手工插桩，这样你可以指定代码中各部分的插桩粒度，把重心放在关键业务上。

另一个需要考虑的限制是，Beyla 需要以提权方式运行；实际上不需要 root 用户，但至少要有 `CAP_SYS_ADMIN` capability。如果以容器方式运行（Docker、Kubernetes 等），它必须是 privileged，或者你为它加上 `CAP_SYS_ADMIN` capability。

## Grafana Beyla 的下一步

Grafana Beyla 目前处于 public preview。未来我们计划为其他成熟协议添加指标，例如数据库或消息队列连接。

此外，推进分布式 trace 也很重要 —— 这样你得到的不再是孤立的 span，而是能把它们与其他服务的请求（如 Web、数据库、消息）关联起来。这件事很复杂，因为要能够重写客户端侧的 header 并与服务端请求放进同一个 context，但我们计划以迭代方式、小步推进分布式 trace。

另一个未来任务是缩小需要管理员权限的代码面：用一个以 root 或 `CAP_SYS_ADMIN` 权限运行的极小的 eBPF loader，其余数据处理与暴露则以普通用户权限运行。

想了解更多，可以在 GitHub 上找到 [Grafana Beyla](https://github.com/grafana/beyla)，并查阅 [Grafana Beyla 文档](https://grafana.com/docs/beyla/v1.0.x/?pg=blog&plcmt=body-txt)，其中包含[在 Kubernetes 中部署 Beyla](https://grafana.com/docs/beyla/v1.0.x/setup/kubernetes/?pg=blog&plcmt=body-txt) 等指南。

> 💡 **译注**：Beyla 的「自动」来自它观测的是**网络协议的字节流**而非应用内部状态：它在内核 socket 层截获请求/响应，按协议（HTTP/gRPC）解析出方法、路径、状态码与耗时。这带来零侵入的好处，代价是拿不到业务语义级的 span 属性（例如 SQL 语句、消息队列的 topic 语义），也无法自动跨服务传递 context —— 所以分布式 trace 才是它最难的一步。

---

## 总结

**关键结论**

- delay 会人为拉长服务响应时间。例如 curl "http://localhost:8080/bar?delay=3s" 需要 3 秒才返回响应
- 例如下面这个请求会发送 6 字节的 POST body，服务会花 200ms 才响应
- 请求速率、错误图表和耗时与入站流量图表类似，唯一区别是客户端侧把 4xx 返回码也算作错误

**行文脉络**

- 什么是 eBPF？
- 如何准备一个待插桩的服务
- 下载 Grafana Beyla
- 插桩一个运行中的服务
- 把数据发往 Grafana Cloud
- 为什么用 Grafana Beyla 做应用可观测性
- Grafana Beyla 的下一步

*（本段由正文结构与核心要点自动整理。）*
