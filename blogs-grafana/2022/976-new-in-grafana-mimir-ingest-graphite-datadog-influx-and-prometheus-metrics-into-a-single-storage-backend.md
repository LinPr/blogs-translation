# Grafana Mimir 新特性：把 Graphite、Datadog、Influx 和 Prometheus 指标写入同一个存储后端

> 原文标题：New in Grafana Mimir: Ingest Graphite, Datadog, Influx, and Prometheus metrics into a single storage backend
> 原文链接：https://grafana.com/blog/new-in-grafana-mimir-ingest-graphite-datadog-influx-and-prometheus-metrics-into-a-single-storage-backend/
> 发布日期：2022-07-26

---

## 核心要点

- Grafana Mimir 新增三个 write proxy，可原生接收 Graphite、Datadog 和 InfluxDB Line protocol 指标，统一翻译成 Prometheus time series 后经 remote write 存入 Mimir 同一个后端。
- 三个代理在开源项目里都标为 experimental：Graphite 与 Datadog 在 `grafana/mimir-proxies`，Influx 暂留在 `grafana/influx2cortex`，之后会合并到同一个仓库、抽公共框架。
- 命名映射是主要工作量：未打标签的 Graphite 指标被拆成 `__n000__`、`__n001__`、`__n002__` 位置标签、指标名固定为 `graphite_untagged`；打标签的指标统一进 `graphite_tagged`，原 tag 变 label。
- Datadog 的 tag 允许 `.`、`-`、`/`，Prometheus 不允许，所以做了字符转义：`_`→`__`、`.`→`_dot_`、`-`→`_dsh_`、`/`→`_sls_`。
- Datadog proxy 是三个里唯一有外部依赖的：host tags 存进 Prometheus、再用 memcached 缓存，才能把「分开发送的 metric 与 host tag」拼成完整序列。
- 部署门槛很低：Graphite 与 Influx proxy 是零依赖单二进制，只需指定监听端口和 Mimir 的 `/api/v1/push` 地址（默认端口 8000，同机跑多个代理要换端口）；Grafana Cloud 侧 Graphite proxy 已 GA、InfluxDB 紧随其后，OTLP 指标的原生接入官方口径是「即将到来」。

## 导读

Mimir 的目标不是「最好的 Prometheus 后端」，而是「最好的时序数据库，不管你的指标是什么格式」——这篇就是那一步的落地：三个独立进程，把 Graphite、Datadog、Influx 的原生协议翻译成 Prometheus 数据模型，再用 remote write 灌进 Mimir。真正值得读的不是「支持了三种格式」这个结论，而是**翻译放在哪一层**以及**映射规则为什么必须这样设计**：它决定了 Mimir 内核一行不改，也决定了你在 Grafana 里查这些指标时会看到什么样（有点丑）的指标名。文末还给了完整的 Graphite 代理编译与试跑命令，可以直接照着搭一遍。

---

2022 年 3 月，Grafana Labs [发布了 Grafana Mimir](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=blog&plcmt=body-txt)，这是世界上最可扩展、性能最好的开源时序数据库。Mimir 能撑起极大的规模——[10 亿活跃序列乃至更多](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/?pg=blog&plcmt=body-txt)——同时具备[易部署](https://grafana.com/docs/mimir/latest/operators-guide/getting-started/?pg=blog&plcmt=body-txt)、多租户、持久化存储、高可用，以及[极快的查询性能](https://grafana.com/blog/2022/07/20/how-we-improved-grafana-mimir-query-performance-by-up-to-10x/?pg=blog&plcmt=body-txt)。

自发布起，[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 就能原生消费 Prometheus 指标。但 Mimir 的愿景并不止于做最好的、最可扩展的 Prometheus 后端，而是要做最好的、最可扩展的时序数据库——无论指标来自哪种格式。用户不该为了把指标送到 Mimir 而改自己的代码。

所以今天，我们把三个 Mimir write proxy 开源出来：它们可以原生接入 Graphite、Datadog 和 InfluxDB 的指标，并把这些指标存进 Mimir。这些代理在[开源项目](https://github.com/grafana/mimir)中被标记为 experimental，能让用户用现有监控设施快速、简单地接入指标——同时也为 Mimir 接入任何系统的指标打下了基础。

对 Grafana Cloud 用户来说，Graphite proxy 已经正式可用（GA），InfluxDB 也会很快跟上。（还没有 Grafana Cloud 账号？今天就可以[注册一个免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！）

## 什么是 Grafana Mimir 的 write proxy？

作为 Grafana Labs「大帐篷」（big tent）理念的一部分，我们希望让用户尽可能简单地从尽可能多的来源接入数据。就像 Grafana 是可视化你所有数据的那一个工具，我们正在把 Mimir 做成存储你所有指标的那一个工具。

下图示意这三种原生协议进入 Mimir 的路径：翻译全部发生在 write proxy 这一层，Mimir 只看到标准的 remote write 请求。

![三种原生协议各自由一个 write proxy 翻译成 Prometheus time series，再以 remote write 写入同一个 Mimir 后端。](/images/posts/grafana/976-new-in-grafana-mimir-ingest-graphite-datadog-influx-and-prometheus-metrics-into-a-single-storage-backend/01-write-path.svg)

这是 Mimir 架构中的一个关键组件。为了实现这一点，write proxy 让用户能够原生接入来自 Graphite、Datadog 的指标，以及 Influx Line protocol 的指标。只要把 proxy 加为采集 agent（Datadog Agent、Carbon-Relay-NG 等）的一个额外 endpoint，任何指标都会被翻译成 Prometheus time series，并以 Prometheus remote write 格式发出去，最终存进 Mimir。

这些代理托管在 GitHub 上，目前仍被视为 experimental。欢迎试用并反馈！

- [Graphite 与 Datadog 指标](https://github.com/grafana/mimir-proxies)
- [Influx Line protocol](https://github.com/grafana/influx2cortex/)

对 OpenTelemetry OTLP 指标的原生接入即将到来。

> 💡 **译注**：为什么一定要先翻译成 Prometheus time series，而不能让 Mimir 直接吃 Graphite / Influx 的原始格式？因为 Mimir 的索引、压缩、查询这条主干完全是按 Prometheus 数据模型（metric name + label set + 时间戳样本）设计的。如果为每种协议单独实现一条写入与索引路径，就要把倒排索引、chunk 编码、查询下推这些逻辑复制三份，维护成本无法收敛。把翻译压到 proxy 这一层，Mimir 内核一行不用改，代价是：映射必然有损（位置信息变成 `__n000__` 这类标签、指标名被规整化），而且每接一种新协议就要单独维护一套命名规则。

## Grafana Mimir 代理的工作方式

每个 proxy 的输入，都是以该协议原生格式发来的指标（Graphite 指标、Datadog 指标，或 Influx Line protocol）。

### Graphite 指标

Graphite write proxy 接收写入请求（通常经由 [Carbon-Relay-NG](https://github.com/grafana/carbon-relay-ng)），然后把收到的 Graphite 指标翻译成 Prometheus 指标。Graphite→Prometheus 的翻译区分未打标签的 Graphite 指标和打标签的 Graphite 指标，我们的 proxy 两种都支持。两种情况的命名映射如下：

#### 未打标签的 Graphite 指标

Graphite 指标：`some.test.metric`

在 Prometheus 中：`graphite_untagged{__n000__="some", __n001__="test", __n002__="metric"}`

#### 打标签的 Graphite 指标

Graphite 指标：`some.test.metric;my_tag=my_value;another_tag=another_value`

在 Prometheus 中：`graphite_tagged{name="some.test.metric", my_tag="my_value", another_tag="another_value"}`

下图对比这两种映射：未打标签的指标只能把命名层级降级成带序号的标签，打标签的指标则能把语义完整的 name 保留在一个 label 里。这也是为什么接入前建议先把 Graphite 指标「加标签」，否则查起来全是 `__n000__`。

![Graphite 两种命名形态到 Prometheus 标签模型的映射：层级路径被打散成位置标签，命名标签则被收进单个 name 标签。](/images/posts/grafana/976-new-in-grafana-mimir-ingest-graphite-datadog-influx-and-prometheus-metrics-into-a-single-storage-backend/02-graphite-mapping.svg)

> **依赖**：Graphite write proxy 以独立二进制运行，没有其他依赖。

### Datadog 指标

Datadog write proxy 会翻译收到的 Datadog 指标，并把它们与 host tags（Datadog Agent 会单独发送）合并，生成可以转发给 Mimir 的 Prometheus 序列。为了便于合并 metric tag 与 host tag，Datadog write proxy 用 Prometheus 本身作为 host tags 的持久化存储，背后再由一个 memcached 实例提供性能保障。

典型的部署方式是用 `DD_ADDITIONAL_ENDPOINTS` 环境变量，告诉 Datadog Agent 在把指标发给原有目标之外，也发给 Datadog write proxy。要把 Datadog 指标转发到 Grafana Cloud，[使用文档里给出的配置](https://grafana.com/docs/grafana-cloud/metrics-datadog/?pg=new-in-grafana-mimir-ingest-graphite-datadog-influx-and-prometheus-metrics-into-a-single-storage-backend&plcmt=in-text)。

支持以下 Datadog endpoint：

- `/api/v1/series`
- `/api/v1/check_run`
- `/intake`

Datadog 指标：`rack_fans_speed.1{rack:0x13,shelf:04,pos:FL,pos:RR}, type = GAUGE`

在 Prometheus 中：`rack__fans__speed_dot_1{rack="'0x13'",shelf="'04'",pos="'FL','RR'", _dot_internal_dot_dd__type="gauge"}`

Mimir 与 Datadog 对 tag/label 名称允许的字符存在轻微不兼容，需要做一些转换。Prometheus 的指标名和标签必须匹配正则：`[a-zA-Z_:][a-zA-Z0-9_:]*`

但 Datadog 允许在 tag/label 名称里使用句点（`.`）这类字符，Prometheus 不允许。Datadog write proxy 对指标名和 tag 采用如下转换规则（指标名只应用前两条规则）：

- 任何下划线（`_`）字符替换为双下划线 `__`
- 任何句点（`.`）字符替换为字符串 `_dot_`
- 任何短横线（`-`）字符替换为字符串 `_dsh_`
- 任何斜杠（`/`）字符替换为字符串 `_sls_`

> 💡 **译注**：为什么这里非要一个 memcached？因为 Datadog 的 metric 和 host tag 是分两条通道、分两个时刻到达的：指标里带的是 host 名，tag 得另外查。proxy 要把「先到的 tag」暂存起来，等「后到的指标」来的时候再拼——这是状态，而 proxy 本身设计成无状态可水平扩展，所以状态只能外置。作者把 tag 存进 Prometheus（持久、可用已有的 remote write 通道），再用 memcached 挡住高频读取，本质是拿现成的 TSDB 当 KV 用，省一套存储组件。

> **依赖**：Datadog write proxy 以独立二进制运行，但运行需要能访问 memcached 服务器。

## InfluxDB Line protocol

最初的 InfluxDB Line protocol proxy 由 Grafana Labs 的 Goutham Veeramachaneni 开发，现在正在并入 Mimir 项目。最初它会留在现有的 [GitHub 仓库](https://github.com/grafana/influx2cortex/) 里，之后会被移到 [Mimir Proxies 仓库](https://github.com/grafana/mimir-proxies)，与 Graphite、Datadog write proxy 放在一起。

Influx Line Protocol 指标：

`weather,location=us-midwest temperature=82 1465839830100400200`

在 Prometheus 中：

`weather_temperature{location="us-midwest",__proxy_source__="influx"}`

> **依赖**：Influx write proxy 以独立二进制运行，没有其他依赖。

## 示例部署：把 Graphite 指标写入 Grafana Mimir

下面我们走一遍如何配置并运行 Graphite write proxy，让它与一个已经在 localhost 的 9090 端口上运行的 Mimir 安装通信。如果没有可用的 Mimir 安装，或者想快速装一个测试环境，可以按 [Grafana Mimir 入门文档](https://grafana.com/docs/mimir/latest/operators-guide/getting-started/?pg=new-in-grafana-mimir-ingest-graphite-datadog-influx-and-prometheus-metrics-into-a-single-storage-backend&plcmt=in-text) 操作。

### 收集所需信息

要配置一个 write proxy，你需要知道两件事：

- write proxy 应该监听的 TCP 端口
- Mimir 内部用于 remote write 的 endpoint

write proxy 的默认 TCP 端口是 8000；不过最好挑一个非默认的唯一端口，尤其是当你打算在同一台机器上跑多个 write proxy（Graphite、Datadog、Influx 等）时。

如果 Mimir 配置为监听 localhost 的 9009 端口，那么 remote write endpoint 就是 <http://localhost:9009/api/v1/push>。

### 下载并构建

（注意：预编译二进制和 Docker 镜像还在我们的待办清单上。）

克隆 <https://github.com/grafana/mimir-proxies> 仓库并构建（需要 Go 开发环境）：

- go mod tidy
- make build
- make test

假设一切顺利，测试应该通过，你会在 dist 子目录里得到一个 graphite-proxy-writes 二进制。

### 运行 Graphite write proxy

现在可以用上面收集到的信息运行 Graphite write proxy 了：

```
dist/graphite-proxy-writes \
  -auth.enable=false \
  -server.http-listen-address 127.0.0.1 \
  -server.http-listen-port 8008 \
  -write-endpoint http://localhost:9009/api/v1/push
```

### 发送一条示例指标

可以用下面的命令向 Graphite write proxy 发送一条示例指标：

```
curl -H "Content-Type: application/json" "http://localhost:8008/graphite/metrics" -d '[{"Name": "AMetricName","Metric": "AMetricName.Foo.Bar","Interval": 10,"Value": 1000.123,"Unit": "unknown","Time": 1657179807,"Mtype": "gauge","interval": 10}]'
```

你可以用 Grafana 的 Explore 确认指标是否已经进了 Mimir。

对 Graphite write proxy，你还可以用 [Carbon-Relay-NG](https://github.com/grafana/carbon-relay-ng) 来接受更广泛的 Graphite 格式（包括基于 TCP 的 plaintext）。Graphite write proxy 更详细的安装/使用说明见 [GitHub](https://github.com/grafana/mimir-proxies/blob/main/README.md)。

## Grafana Mimir 的下一步

这是 Graphite、Datadog、Influx 三个 write proxy 的首次 experimental（也就是「as is」）发布，所以发布在两个不同的 GitHub 仓库里。假以时日，Influx write proxy 会从它最初（也是当前的）位置迁移过来，合并进 [Mimir proxies](https://github.com/grafana/mimir-proxies) 仓库。

我们计划做大量工作：重构现有代理，并开发一套公共框架，让将来新增 write proxy 时重复代码更少、样板代码更多。现有代理是不同团队各自在内部开发的，所以在合并过程中，我们会为未来的 write proxy 采纳这三者中最好的做法。我们把这部分视为技术债，不希望它停滞或腐烂。

接下来在日志、追踪、测试、可维护性等多个方面都会持续改进，敬请关注！毕竟，我们的目标是成为存储你所有指标的唯一工具。

如果你对新增代理、格式或协议有任何建议或贡献，欢迎在 [Mimir proxies GitHub 仓库](https://github.com/grafana/mimir-proxies) 提 issue 或 PR。

如果这些内容让你感兴趣，并且你想帮助打造一个真正无处不在的指标引擎，[我们正在招人！](https://grafana.com/about/careers/?pg=new-in-grafana-mimir-ingest-graphite-datadog-influx-and-prometheus-metrics-into-a-single-storage-backend&plcmt=in-text)

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、追踪和 dashboard 最简单的方式。我们提供慷慨的永久免费额度和适配各种场景的方案。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

## 总结

- **架构选择比功能列表更重要**：Mimir 只认 Prometheus 数据模型，多格式支持全部收在 write proxy 这一层。好处是内核零改动、每种协议可以独立演进；代价是翻译有损，且每接一种格式就要维护一套命名规则。
- **接入前先给指标「加标签」**：Graphite 未打标签的指标会被降级成 `graphite_untagged{__n000__="some", __n001__="test", ...}`，位置语义全丢，写 PromQL 时非常难受；打标签的形态（`graphite_tagged{name="..."}`）可读性好得多。
- **Datadog 接入是唯一有状态依赖的**：需要 memcached，因为 metric 与 host tag 分开发送、到达时间不同，必须暂存再拼接。这意味着它比另外两个代理更难做「纯无状态横向扩展」，部署时要认真规划 memcached 的可用性。
- **字符转义规则要背下来**：`_`→`__`、`.`→`_dot_`、`-`→`_dsh_`、`/`→`_sls_`。你从 Datadog 迁过来的指标名在 Prometheus 里会变样，仪表盘和告警里的表达式必须同步改写，否则会静默查不到数据。
- **现状是 experimental，别直接押生产**：预编译二进制和 Docker 镜像都还没有，需要 Go 环境自行构建；Influx proxy 还留在旧仓库，公共框架尚未抽出来。适合先做 PoC，把命名映射和查询可用性验证清楚再谈迁移。
