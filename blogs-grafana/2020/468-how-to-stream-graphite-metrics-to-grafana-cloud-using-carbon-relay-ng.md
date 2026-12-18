# 如何用 carbon-relay-ng 把 Graphite 指标流式送到 Grafana Cloud

> 原文标题：How to stream Graphite metrics to Grafana Cloud using carbon-relay-ng
> 原文链接：https://grafana.com/blog/how-to-stream-graphite-metrics-to-grafana-cloud-using-carbon-relay-ng/
> 发布日期：2020-08-04

---

## 核心要点

- carbon-relay-ng 是 Go 写的高性能 carbon-relay 替代品，在你自己的机器上监听 `:2003`（plaintext）和 `:2013`（pickle），把老 Graphite 客户端的流量转成 HTTPS + API key 打到 Grafana Cloud 的 Graphite 实例。
- 配置只需改两处：`[[route]]` 段的 `addr` 与 `apikey`（格式为 `<user id>:<api key>`），以及 `schemasFile` 指向本地 `storage-schemas.conf`。
- API key 的角色必须是 `MetricsPublisher`；v0.13 起可用 `GRAFANA_NET_USER_ID` / `GRAFANA_NET_API_KEY` 环境变量注入凭证，免得把密钥写进配置文件。
- `instrumentation.graphite_interval`（默认 10000ms）必须与 `storage-schemas.conf` 里的 `10s:1d` 对齐，且 `graphite_addr` 不能留空——留空会让内部指标无限堆积直至 OOM。
- relay 起来后，任何往 `localhost:2003` 发 carbon 数据的应用（statsd、collectd、diamond）都会自动出现在 Grafana Cloud 上；建议顺手导入 dashboard 338 盯住 relay 自身的状态。

## 导读

这篇文章回答的是「已经在跑 Graphite 的团队，怎么把存量指标搬到 Grafana Cloud，而不动应用侧的埋点」。结论是中间插一层 carbon-relay-ng：客户端继续往本地 2003 端口喷 carbon 协议，relay 负责聚合并用 HTTPS 转发到云上，改造量约等于零。读完你会拿到可直接套用的两份配置文件（`carbon-relay-ng.conf` 与 `storage-schemas.conf`）、知道哪几个字段是必须改的、以及 `graphite_interval` 与 retentions 不一致时会踩什么坑。

---

这篇文章会演示如何用 [carbon-relay-ng](https://github.com/grafana/carbon-relay-ng) 把现有的 Graphite 指标轻松送到 Grafana 的托管指标服务。

carbon-relay-ng 是一个用 Go 写的、性能很高的 carbon-relay 替代品，可以方便地对 Graphite 指标做聚合、过滤和路由。本文假设你本地已经有 `carbon-relay-ng` 二进制文件。可以从 [releases 页面](https://github.com/grafana/carbon-relay-ng/releases)下载 carbon-relay-ng 的二进制，关于 Docker 镜像、Linux 软件包以及如何自行构建的文档在[这里](https://github.com/grafana/carbon-relay-ng/blob/master/docs/installation-building.md)。

Grafana Cloud 是 Grafana Labs 提供的一整套托管服务，包括指标（Graphite 和 Prometheus 都支持）、日志（通过 [Loki](https://grafana.com/oss/loki/?pg=how-to-stream-graphite-metrics-to-grafana-cloud-using-carbon-relay-ng&plcmt=in-text)），当然还有用于可视化和告警的 Grafana。

## 创建一个 Grafana Cloud 实例

如果你还没在用 Grafana Cloud，可以[注册免费试用](https://grafana.com/products/cloud/?pg=blog&cta=graphite-metrics-tutorial&plcmt=in-text)。

**1. 在 [Grafana Cloud 页面](https://grafana.com/products/cloud/?pg=how-to-stream-graphite-metrics-to-grafana-cloud-using-carbon-relay-ng&plcmt=in-text)上点击「Start your free trial」。**

**2. 为你的实例取个名字。**

**3. 如果还没登录，先登录 [grafana.net](http://grafana.net)。**

**4. 填信用卡信息。30 天试用期内不会产生费用。**

**5. 实例配置完成，点击「Take me to my Grafana Cloud」按钮就能看到它。**

**6. 接下来只需要生成一个角色为 `MetricsPublisher` 的 API key，然后就可以去配置 carbon-relay-ng 了。操作路径是 Security -> API Keys，点击「+ Add API Key」。**

## 配置 carbon-relay-ng

现在你已经有了一台跑着 Graphite 数据源的实例，也拿到了发布用的凭证，可以配置本地 carbon-relay-ng 开始向 Grafana Cloud 推送指标了。

指标实例的配置页面里提供了可以直接拿来当初始配置的 carbon-relay-ng 配置样例。查看路径是 Grafana Cloud -> Metrics -> 你的 Graphite 实例的 Details。

`carbon-relay-ng.conf`

```
## Global settings ##
# instance id's distinguish stats of multiple relays.
# do not run multiple relays with the same instance id.
# supported variables:
#  ${HOST} : hostname
instance = "${HOST}"

## System ##
# this setting can be used to override the default GOMAXPROCS logic
# it is ignored if the GOMAXPROCS environment variable is set
max_procs = 2
pid_file = "carbon-relay-ng.pid"
# directory for spool files
spool_dir = "spool"

## Logging ##
# one of trace debug info warn error fatal panic
# see docs/logging.md for level descriptions
# note: if you used to use "notice", you should now use "info".
log_level = "info"

## Inputs ##
### plaintext Carbon ###
listen_addr = "0.0.0.0:2003"
# close inbound plaintext connections if they've been idle for this long ("0s" to disable)
plain_read_timeout = "2m"
### Pickle Carbon ###
pickle_addr = "0.0.0.0:2013"
# close inbound pickle connections if they've been idle for this long ("0s" to disable)
pickle_read_timeout = "2m"

## Validation of inputs ##
# you can also validate that each series has increasing timestamps
validate_order = false

# How long to keep track of invalid metrics seen
# Useful time units are "s", "m", "h"
bad_metrics_max_age = "24h"

[[route]]
key = 'grafanaNet'
type = 'grafanaNet'
addr = 'https://graphite-us-central1.grafana.net/metrics'
apikey = '<user id>:<api key>'
schemasFile = '/etc/carbon-relay-ng/storage-schemas.conf'

## Instrumentation ##
[instrumentation]
# in addition to serving internal metrics via expvar, you can send them to graphite/carbon
# IMPORTANT: setting this to "" will disable flushing, and metrics will pile up and lead to OOM
# see https://github.com/grafana/carbon-relay-ng/issues/50
# so for now you MUST send them somewhere. sorry.
# (Also, the interval here must correspond to your setting in storage-schemas.conf if you use Grafana Cloud)
graphite_addr = "localhost:2003"
graphite_interval = 10000  # in ms
```

`storage-schemas.conf`

```
[default]
  pattern = .*
  retentions = 10s:1d

#Note that if you update the carbon-relay-ng 'graphite_interval' parameter to something other than the default of 10,000ms (10s),
#you should set that new value here as well
[crng-service]
  pattern = ^service_is_carbon-relay-ng
  retentions = 10s:1d
[crng-stats]
  pattern = carbon-relay-ng.stats
  retentions = 10s:1d
```

配置里最需要改动的是把用户 ID 和生成的 API key 填进去，并确保 `schemasFile` 属性指向你的 `storage-schemas.conf` 文件。

如果你不想把 Grafana Cloud 凭证写进 `carbon-relay-ng.conf`，0.13 及以后版本支持通过 `GRAFANA_NET_USER_ID` 和 `GRAFANA_NET_API_KEY` 环境变量配置凭证。做法是把 `[[route]]` 段里的这一行改成：`apikey = '${GRAFANA_NET_USER_ID}:${GRAFANA_NET_API_KEY}'`。

现在可以启动 carbon-relay-ng 了，它会立刻开始把自身的自监控指标推送到你的 Grafana Cloud Graphite 实例。用本地二进制的话，命令是 `./carbon-relay-ng carbon-relay-ng.conf`；如果你是用别的方式安装的，也可以用 systemd 之类的 init 系统来启动。

此后，任何往这个 socket（监听在 `localhost:2003`）发送 carbon 数据的应用（比如 statsd、collectd、diamond），其数据都会同样出现在 Grafana Cloud 上。

> 💡 **译注**：这里的关键在于「不动客户端」——statsd、collectd、diamond 这些老采集器只会讲 plaintext 或 pickle 的 carbon 协议，既不支持 TLS 也不支持 HTTP 鉴权，直接改成往云端发几乎不可能。carbon-relay-ng 的价值就是做协议与信任边界的中转站：对内保持 2003/2013 两个原始端口不变，对外把数据重新编码成 HTTPS 请求、带上 user id + API key 打到 `graphite-us-central1.grafana.net/metrics`。代价是多了一个必须自己运维的进程，所以文中后面才专门提 HA 与多实例部署——它一旦挂掉，指标链路就整条断了。

关于 carbon-relay-ng 的更多配置细节见[配置文档](https://github.com/grafana/carbon-relay-ng#documentation)，里面还讲了如何丢弃（drop）、重命名（rename）、聚合指标，以及如何把数据同时发到 Kafka 或 Amazon Cloudwatch 等其它目的地。

如果 carbon-relay-ng 开始出现扩展性问题，或者你需要确保 carbon-relay-ng 实例是高可用的，可以在 [Grafana Cloud Graphite 文档的数据接入页面](https://grafana.com/docs/grafana-cloud/metrics/graphite/data-ingestion/?pg=how-to-stream-graphite-metrics-to-grafana-cloud-using-carbon-relay-ng&plcmt=in-text)找到多实例与高可用部署的管理方法。

## 查询指标

指标已经在往 Grafana Cloud 里流了，接下来就该查询它们了。

虽然你可以从本地 Grafana 实例查询，但这里假设你想用 Grafana Cloud 上的 Grafana 实例。

如果你按[创建 Grafana Cloud 实例](#创建一个-grafana-cloud-实例)一节的注册流程走下来，Grafana 实例已经建好了。从你的个人页面点击 Grafana Cloud -> Grafana -> 实例的 Log In 按钮即可进入。

最后，点击侧边栏的指南针图标进入 Explore 视图，选择新建的 Graphite 数据源，就能查询指标了。

现在你可以往 relay 发更多数据、[创建](https://grafana.com/docs/grafana/latest/features/dashboard/dashboards/?pg=how-to-stream-graphite-metrics-to-grafana-cloud-using-carbon-relay-ng&plcmt=in-text)（或[导入](https://grafana.com/docs/grafana/latest/reference/export_import/?pg=how-to-stream-graphite-metrics-to-grafana-cloud-using-carbon-relay-ng&plcmt=in-text)）Grafana dashboard，以及[创建告警规则](https://grafana.com/docs/grafana/latest/alerting/create-alerts/?pg=how-to-stream-graphite-metrics-to-grafana-cloud-using-carbon-relay-ng&plcmt=in-text)了。

最后一点建议：我会推荐把 [Carbon-relay-ng dashboard](https://grafana.com/grafana/dashboards/338?pg=how-to-stream-graphite-metrics-to-grafana-cloud-using-carbon-relay-ng&plcmt=in-text) 导入你的 Grafana 实例，看看 carbon-relay-ng 自己跑得怎么样。

![数据流：应用继续用 plaintext/pickle carbon 协议发到本地 :2003/:2013，carbon-relay-ng 换成 HTTPS + API key 推到 Grafana Cloud，再由 Grafana 的 Graphite 数据源查询。](/images/posts/grafana/468-how-to-stream-graphite-metrics-to-grafana-cloud-using-carbon-relay-ng/01-flow.svg)

## 总结

- **迁移的关键是协议中转，不是改埋点**：客户端仍然说 carbon，relay 负责加密与鉴权。只要把 `[[route]]` 的 `addr` / `apikey` 填对，存量指标就能平移到 Grafana Cloud。
- **`graphite_interval` 与 retentions 是绑定关系**：默认 10s:1d 对应 10000ms；改了其中一边就必须同步改另一边，否则 relay 自身指标的时间戳对不上存储粒度，图上会出现空隙或异常聚合。
- **`graphite_addr` 不要清空**：注释里已经明说留空会关闭 flush，内部指标越堆越多最终 OOM，这是 carbon-relay-ng 一个已知的历史问题。
- **凭证尽量别落在文件里**：0.13+ 的 `GRAFANA_NET_USER_ID` / `GRAFANA_NET_API_KEY` 更符合容器与配置管理的习惯；无论哪种方式，key 的角色必须是 `MetricsPublisher`。
- **relay 自己也要被监控**：dashboard 338 用来盯 relay 的接收速率、丢弃数和转发延迟；它通常是链路上唯一的单点，HA 方案要提前看文档而不是出事再补。
- 一句话：carbon-relay-ng 让「用着 Graphite 但想要托管服务」这件事变成改两个字段的问题。
