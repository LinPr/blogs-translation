# Grafana Cloud 合成监控（synthetic monitoring）快速上手

> 原文标题：How to get started quickly with the new synthetic monitoring feature in Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-get-started-quickly-with-the-new-synthetic-monitoring-feature-in-grafana-cloud/
> 发布日期：2021-01-28

---

## 核心要点

- 合成监控是 worldPing 的下一代实现，底层是 Prometheus blackbox exporter，所有 Grafana Cloud 用户（含免费套餐）都能用。
- 检查结果直接写进你已有的托管 Prometheus 与 Loki，因此可以用 PromQL / LogQL 自由查询，也能和其他数据放进同一个面板。
- 支持 6 种检查类型：PING、DNS、HTTP[S]、TCP、Traceroute、MultiHTTP；后两种是在 blackbox exporter 之外新增的。
- 检查由分布在全球的探针执行，位置可选 Atlanta、New York、Paris 等，也支持自建私有探针。
- 告警就是 Prometheus 告警规则，目前用 Grafana Cloud alerting 的文本框编辑器编写，之后会在合成监控 UI 里提供告警 tab。
- 文中示例故意把目标写成 `grafna.net` 演示排障：检查失败后，错误日志会明确写出 `no such host`。

## 导读

监控通常从「内部视角」出发——看服务自己的指标和日志；但用户感知到的可用性取决于「外部能不能访问到」，这正是合成监控要回答的问题。这篇文章介绍 Grafana Cloud 新版合成监控相对 worldPing 的改进：配置与总览拆开、结果落进你已有的 Prometheus 和 Loki、告警复用 Prometheus 规则。随后用一个故意写错域名的 ping 检查，完整走一遍「建检查 → 看总览 → 读错误日志 → 改目标 → 看到六个探针的数据」的闭环，并列出全部 6 种检查类型各自能配什么。

---

我们最近发布了[合成监控（synthetic monitoring）](https://grafana.com/products/cloud/features/#synthetic-monitoring)，它通过主动监控你的服务，[帮助你理解用户体验并提升网站性能](https://grafana.com/blog/2020/10/05/intro-to-synthetic-monitoring-and-grafana-labs-new-iteration-on-worldping/)。这个功能把 [Prometheus blackbox exporter](https://github.com/prometheus/blackbox_exporter) 的强大能力呈现出来，是 worldPing 的下一代实现。

新的合成监控功能对所有 Grafana Cloud 用户开放——包括[最近公布的免费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/)用户，该套餐提供最多 10000 条 Prometheus 或 Graphite 指标的 series 以及 50GB 日志。有了 Grafana Cloud，你可以通过托管的指标、日志和追踪看清服务和系统内部正在发生什么——并在三者之间自由切换。

而要从外部视角观察你的服务和系统，就可以用合成监控来设置检查（check）。

## “worldPing 2.0”

worldPing 曾是一个很好用的工具，可以「一眼」看清基础设施的可用性；新的合成监控继承了这个理念，并把它们提升了一个数量级。

最明显的改进在合成监控的界面上。worldPing 会尝试发现一组可探测的协议（ICMP、DNS、HTTP[S] 端点），然后允许你在同一个页面上配置它们。但这会造成大量杂乱，让创建和更新检查变得笨拙。其次，worldPing 首页给出的是被检查端点列表，以及指向各协议检查仪表盘的链接，但并没有一个方便的方式「一眼」总览所有被测试的端点。

合成监控把协议检查的配置明确拆分开（并针对检查如何执行补充了大量细节），同时用一个首页立刻展示所有检查的健康状态，并按协议分组。

合成监控最值得注意的变化是：它使用你已经在 Grafana Cloud 中拥有的托管指标和日志，来存储检查产生的数据。

{{< figure src="/images/posts/grafana/583-how-to-get-started-quickly-with-the-new-synthetic-monitoring-feature-in-grafana-cloud/01-synthetic-pipeline.svg"
    caption="探针执行检查后，结果以普通 Prometheus 指标和 Loki 日志的形式写进你的托管存储，面板与告警再从这里查询。" >}}

## Prometheus 的力量

除了通过 [Loki](https://grafana.com/oss/loki/) 和 [Prometheus](https://grafana.com/oss/prometheus/) 存储日志与指标，我们的合成监控功能还有很多其他好处，这些都来自它是构建在 Prometheus blackbox exporter 之上的。

首先，Prometheus blackbox exporter（以及由此而来的合成监控）提供了创建 Ping、HTTP/HTTPS、TCP 和 DNS 检查的能力，每种检查都有大量配置选项。在 Prometheus blackbox exporter 提供的检查之外，合成监控还额外支持两种检查类型：traceroute 和 MultiHTTP。支持的检查类型详见本文最后一节。

合成监控的告警构建在 Prometheus 告警之上。目前，这些告警可以用 Grafana Cloud alerting 里的文本框编辑器编写，让你无需任何额外工具、下载或命令行就能快速写出告警。此外，我们很快会在合成监控里发布一个新的 alerts 标签页，你可以在合成监控 UI 里直接设置针对检查的告警。当然，这些告警在后端仍然会被创建为 Prometheus 告警，因此同样可以在 Grafana Cloud alerting 里编辑和查看。

最后，因为合成监控发布的是 Prometheus 指标和 Loki 日志，你可以把这些指标和日志与其他数据一起用于自定义查询和仪表盘。你可以在单个查询里引用多个 Prometheus 数据源，也可以把不同查询拉到同一个仪表盘的多个面板里。

## 安装与配置

现在我们来把合成监控装进自己的 Grafana 实例。运行合成监控有几种不同的方式，但所有方式都需要一个 Grafana Cloud 账号来存储数据并保证功能正常。

在你的 Grafana Cloud 账号里，点击左上角的汉堡按钮打开左侧导航栏，然后点击 **Observability** 分区下的 **Synthetics**。这里就是首页，可以看到各个仪表盘的直接入口，以及新建检查、查看已有检查、配置告警的选项。页面下半部分还能看到合成监控用量的汇总。

## 添加第一个检查

合成监控装进 Grafana 实例之后，就该添加一个检查了！

在合成监控首页，选择 **Create a check**。

我们要加一个新的 ping 检查（也就是 ICMP echo），用来确保 `grafana.net` 服务器在世界各地都始终可用。检查类型选择 **PING**。

在 **Job Name** 字段里输入 `Grafana-Ping`，然后把 `grafna.net` 设为 **Target**（这是故意拼错的，请先容忍一下！）。

现在我们需要选择这个检查要用的探针位置。探针（probe）是分布在全世界的一批 blackbox agent 之一，覆盖大量位置，负责对指定目标执行配置好的检查。每个探针都会把指标和日志发送到合成监控后端，其中包含目标可用性、健康状况、响应延迟等信息，然后这些信息会被渲染到合成监控仪表盘里。

现在，为将要向 `grafana.net` 主机发送 ICMP echo 包（ping）的探针选择几个不同位置。做法是在 **Probe Options** 分区里选择 **Probe Locations** 菜单。在下面的例子里，你会看到我们选了 `Atlanta`、`New York` 和 `Paris`。其他位置如 `San Francisco`、`Sao Paulo`、`Frankfurt`、`London`、`Bangalore`、`Singapore`、`Sydney` 或 `Tokyo` 也都可用。完整位置列表见[公有探针](https://grafana.com/docs/grafana-cloud/monitor-public-endpoints/probes/)文档页。

**Probe Options** 分区允许你配置检查的执行频率以及超时时间。如果 ping 检查在超时时间内没有收到 ICMP echo 响应（原文写作 IGMP，应为 ICMP——译注），该检查就会被标记为失败。

> 💡 **译注**：「合成」指的是没有真实用户流量，靠探针按固定频率模拟请求。用它判断可用性时要注意两点：一是探针到目标的网络路径与真实用户不一定相同，探针全绿不代表用户体验没问题；二是检查频率与超时共同决定了下限——60 秒一次、超时 3 秒的 ping，最多也只能发现持续一分钟以上的故障，秒级抖动它看不见。

如果展开最后一个分区 Advanced Options，你会注意到这里还有额外的配置项，可以为指标和日志设置额外的标签（之后可以在 [PromQL](https://prometheus.io/docs/prometheus/latest/querying/basics/#time-series-selectors) 或 [LogQL](https://grafana.com/docs/loki/latest/logql/#log-stream-selector) 查询中把这些标签用作标签选择器）。你还可以修改所使用的互联网协议版本（IPv4、IPv6 或两者兼用），并决定是否设置 “Don’t Fragment” 位（仅对 IPv4 有效）。

我们现在先保持默认选项，用 IPv4 测试。你的 ping 检查页面现在应该长这样：

最后，点击 **Save** 按钮。

## 检查列表

你会被带回检查列表，新检查已经注册在那里。

现在你能在检查列表里看到这个 ping 检查，说明它是启用状态。过一会儿，检查的可用率（uptime）和可达率（reachability）会显示为 0%，这说明检查正在失败！我们可以点击延迟指标正下方的 **View dashboard** 链接，跳转到这个检查专属的仪表盘。

## ping 仪表盘

点进去之后，我们的 ping 检查仪表盘就打开了，看起来是这样：

注意仪表盘顶部有三个可选的仪表盘变量：**probe**、**job** 和 **instance**。**probe** 变量让你选定单个探针，查看它返回的更详细指标（默认选的是 `All`，即对该检查配置的所有探针取平均）。**job** 是要展示信息的 ping 任务，因为目前我们只有这一个任务，它被设为 `Grafana-Ping`。最后，**instance** 变量让你能找到该目标此前所有的实例。

这里有若干有意思的面板，尽管其中几个是空的。原因你可能已经猜到了：这个检查目前正在失败。**Downtime** 面板展示了我们为这个检查添加的探针所在位置。红色表示某个探针的检查失败，绿色表示成功。还有一个统计面板，展示该检查的**平均延迟（Average Latency）**、**频率（Frequency）**（目前是 60 秒）以及检查目标的**可用率（Uptime）**。

那么检查为什么在失败？嗯，我们在配置检查时，给 `grafana.net` 服务器指定目标时确实打错了一个字母。看看 **Error logs for .: [grafna.net](http://grafna.net)** 这个面板（它的标题里就带着那个拼写错误的目标），你会看到一串反复出现的错误：

```
2021-01-22 17:52:35    

level=info target=grafna.net msg="Resolving target address" ip_protocol=ip4

2021-01-22 17:52:35    

level=info target=grafna.net msg="Beginning check" type=ping timeout_seconds=3

2021-01-22 17:52:30    

level=error target=grafna.net msg="Check failed" duration_seconds=0.000799491

2021-01-22 17:52:30    

level=warn target=grafna.net msg="Error resolving address" err="lookup grafna.net on 127.0.0.1:53: no such host"

2021-01-22 17:52:30    

level=error target=grafna.net msg="Resolution with IP protocol failed" err="lookup grafna.net on 127.0.0.1:53: no such host"
```

这说明 `grafna.net` 这个目标没有返回 ICMP echo，因为根本访问不到它（在写这篇文章的时候，这个主机并不存在）。

看清日志、判断出检查为什么失败之后，你现在可以回到这个检查的配置页面去修改它。

具体做法是回到 Synthetics 首页，选择查看已有检查，然后点击*编辑检查*选项（在延迟指标正下方，用一个铅笔图标表示）。把 **Target** 从 `grafna.net` 改成 `grafana.net`，然后在页面底部点击 **Save**。

修改目标之后不久，再回到该检查的仪表盘页面。现在你能看到检查已经正常工作了，并且正在接收全部六个探针的数据。

## 检查、检查、还是检查！

我们简要介绍了如何用合成监控创建和查看一个 ping 检查，但实际上共有六种不同的检查类型，可以用来确保你的 Web 应用可用、随时能为客户提供服务：

- PING

  - 用 ICMP echo 包测试主机的可用性，确保响应在指定的超时时间内发生。
- DNS

  - 确保 DNS 查询在指定的超时时间内完成。你可以指定返回的记录类型和所使用的 name server，并同时用期望的响应码和正则表达式来校验返回的记录。
- HTTP[S]

  - HTTP 与 HTTPS 检查包含大量配置能力，其中包括：

    - 请求所使用的 REST 方法，以及可编程的 body、header 与认证选项。
    - 响应校验条件，包括返回的状态码、HTTP 版本检查、SSL 选项，以及为返回的 body 和 header 指定正则表达式。
    - 用于指定服务端与客户端证书及私钥的 TLS 选项。
- TCP

  - TCP 专项检查，涵盖 HTTP[S] 检查中的那些配置，但面向通用的 TCP 载荷。
- Traceroute

  - 追踪一个请求在互联网上的路径，提供更多信息说明客户端与服务器之间可能在哪里存在问题。
- MultiHTTP

  - MultiHTTP 检查可以在单次检查中向不同 URL 发送多个 HTTP 请求。还可以把一个请求的结果用在后续请求里，并对每个请求做多项断言。

此外，合成监控允许你创建自己的私有探针，这样你可以把可用性检查部署到世界上任何想部署的位置。

REST API 能力。以编程方式创建检查，并把检查数据存成 Prometheus 指标和 Loki 日志。把端点可用性可视化嵌进你已有的基础设施监控仪表盘。所有这些都意味着，合成监控相较它的 worldPing 血统实现了显著升级。

在后续文章中，我们会更深入地介绍其他类型的监控检查，以及如何创建私有探针和使用 REST API。

在此期间，只要登录你的 Grafana Cloud 账号就能亲自试用合成监控。如果你目前还没有使用 Grafana Cloud，可以[注册 Pro 套餐的 14 天免费试用](https://grafana.com/auth/sign-up/create-user)，体验不限量的指标、日志和用户数、长期保留、团队协作功能等等。试用结束后，你会自动转到新的免费套餐，免费使用我们的可组合可观测性平台，包含最多 10000 条活跃 series、50GB 日志，以及指标和日志 14 天保留期。[在我们的网站上了解更多免费与 Pro 套餐的信息](https://grafana.com/products/cloud/)。

---

## 总结

- **外部视角是内部监控补不上的**：合成监控从全球探针发起主动探测，回答的是「用户能不能访问到」，与指标、日志、追踪三者互补。
- **数据落在你已有的存储里**：检查结果就是普通的 Prometheus 指标和 Loki 日志，因此 PromQL/LogQL、多数据源混查、自定义面板全部直接可用，不需要新的查询语言。
- **探针位置决定结论的代表性**：只选一两个区域会漏掉地域性故障，通常要按用户分布挑选；私有探针则用于内网或特定机房的场景。
- **失败先看错误日志**：本例的 0% 可用率不是探针问题，而是目标域名拼错，日志里 `no such host` 一句就能定性。
- **告警复用 Prometheus 规则**：好处是统一管理、和现有告警链路一致，代价是早期只能在 alerting 文本框里手写规则。
- 一句话：合成监控把「黑盒探测」做成了可查询的时序数据，让可用性从看板上的一个红点变成可以下钻、可以告警的工程对象。
