# 如何用 Grafana 仪表盘可视化 IoT 智能家居气象站的实时数据

> 原文标题：How to visualize real-time data from an IoT smart home weather station with Grafana dashboards
> 原文链接：https://grafana.com/blog/how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards/
> 发布日期：2021-09-28

---

## 核心要点

- 作者用 WeatherFlow Tempest（太阳能供电的一体式 IoT 气象站）做了九个月的个人项目，最终从 1 个 Overview 仪表盘扩张到 12 个以上。
- 数据源从 Loki / Prometheus 换成了 InfluxDB，唯一原因是它支持按测量自带的时间戳写入，从而能处理延迟数据、乱序数据和「未来时间戳」的预报数据。
- 关键能力是「预报 vs 实测」对比：把未来十天的逐小时预报写进库里并持续修订同一个时间戳，就能看到预测随时间如何变化。
- 采集器重写了一次：从「每设备一个容器」改成「单容器内按 access key 运行多个自配置服务」，同时支持本地 UDP、云端 WebSocket 和 REST 三种采集方式。
- 采集器自身也被监控（CPU、内存、网络、持久化、进程数、Promtail 延迟），用来回答社区里「这台机器能跑几个 collector」这类问题。

## 导读

这是一篇很典型的「个人项目反哺产品理解」的文章：作者本来只是想看看自家后院的风有多大，结果被一个真实约束逼着换了数据源、重写了采集器、还给采集器本身建了可观测性。它的技术价值在于把 IoT 场景里几个容易被忽略的点讲透了——设备数据自带时间戳意味着必须支持乱序写入，预报数据意味着要允许写未来时间戳，而这些都是传统「当前时间采样」的监控模型不擅长的。如果你在做任何形式的设备数据接入，这篇值得细读；如果只是想抄一个漂亮的 Grafana 面板，也能拿到不少查询写法。

---

在 Grafana Labs 担任高级解决方案工程师的第一年里，我最享受的经历之一，就是从社区和客户那里了解他们各自的 Grafana 之旅。有些仪表盘让我印象深刻：家庭自动化、个人健康数据可视化、家里的 Minecraft 统计、用电量项目。同时，我也看到网络性能管理团队分享他们对 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text) 的喜爱，运维团队则欣赏他们能以多快的速度摄入并搜索 PB 级的实时日志——用 [Grafana Enterprise Logs](https://grafana.com/products/enterprise/logs/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text)。每个人都有自己的可观测性故事，下面是我的一个……

今年年初，我发现了 [WeatherFlow Tempest](https://weatherflow.com/tempest-weather-system/)——一个无线、太阳能供电、一体式的 IoT 智能家居气象站。它提供实时气象遥测数据，传感器可测量温度、风速、降雨等。我从小就是个气象站迷，看到 Tempest 功能丰富、家用安装又灵活，就买了一个。此后，我用 Grafana 收集和可视化 Tempest 实时数据的热情变成了一种痴迷。

以下是过去九个月里我学到的一些东西：

- 我有多[热爱 Loki](https://grafana.com/blog/2021/03/23/how-i-fell-in-love-with-logs-thanks-to-grafana-loki/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text)（Import/Export、CLI、logs to metrics）。
- 一个仪表盘可以变成十几个。
- 在同一套出色的 UI 下，我可以有多种灵活的数据源选择。
- 把可观测性内建到自己的项目里有什么价值。

## 起步

对大多数 WeatherFlow 用户来说，手机 App 是查看 Tempest 气象数据的主要方式。但我开始探索通过本地 UDP API 收集和可视化气象数据的各种办法。一开始我只是用 Loki 做[日志转指标](https://labs.lux4rd0.com/2021/02/weatherflow-tempest-log-collector/)。通过收集局域网里的原始 JSON 数据，我很快就搭起了 Grafana 仪表盘。没多久，我就在看实时的超本地化天气状况了——不只是温度，还有风况和雷击。用我自己圣路易斯后院里正在发生的事去可视化一段时间内的天气事件，这相当令人兴奋！

我那张「雨与闪电」仪表盘展示了降水率和累计降水，以及按距离和时间排布的雷击次数热力图。（原文此处为该仪表盘截图，抓取时丢失。）

我觉得特别棒的一点是，本地数据能直接从 Tempest 流转出来，而且数据格式有良好文档、结构化、易于处理。随着我花更多时间学习如何给本地数据采集器增加能力，我开始探索 WeatherFlow 提供的其他一些 API。具体来说，当我的设备连接到 WeatherFlow 云平台时，我想抓取派生的指标和增强的雷击检测事件数据。

作为学习如何为 Tempest 构建采集器的一部分，我加入了这个很有帮助的 WeatherFlow 社区。我得到了极好的帮助和反馈，于是想开始回馈，分享我这个正在成形的采集器与仪表盘项目。

我很快意识到，要构建一个能分享给社区的采集器和仪表盘，就必须理解别人会怎么使用同样的数据。有几位 WeatherFlow 社区成员拥有多台设备，而当同一个账号下有多台设备时，采集数据会稍微复杂一些。既然玩 Tempest 玩得这么开心，我就又买了一台，这样既能比较多个设备之间的天气状况，也有办法做更通用的仪表盘。

幸好我认识一个人，她对天气的热爱不亚于我：我往密苏里州中部我妈妈家里寄了一台 WeatherFlow Tempest。

（原文此处为我妈妈在密苏里州中部的院子日落照片，以及第二台 WeatherFlow Tempest 的照片，抓取时丢失。）

第二台 Tempest 在我妈妈家部署好之后，几个短板很快显现出来：

- 我没有可靠的办法部署本地采集器去抓取 Tempest 通过 UDP 流式发出的数据。
- 那个地方的网络连接时断时续，而且历史上带宽就很差。

这两个因素都让我的采集器更复杂了一点。我现在不仅要从本地网络收数据，还需要从 WeatherFlow Cloud 收数据。此外还得考虑数据延迟和乱序问题。

幸运的是，WeatherFlow Cloud 提供了几种办法来帮我。不同的 API 方法可以借助云端取数据——WebSocket 或 REST API。WebSocket 的方式和我最初的 UDP 监听器非常接近，复用起来相对直接。REST API 则提供派生指标，还能选择数据的时间范围，这非常适合单个「当前详情」请求，或者导入历史气象数据。REST API 里还藏着拉取我所在位置超本地预报数据的能力。这让我好奇：有没有办法把多天的预报信息画在一条有趣的时间轴上？我想看到预测了什么、什么时候预测的，以及它和实测指标相比如何。最后，我还需要一种办法，用每次测量自带的时间戳，而不是当前时间戳。

下图是这套数据路径：

![Tempest 本地走 UDP，云端走 WebSocket 或 REST；采集器统一把数据写进时序库，Grafana 这层只换查询语言就能复用同一套面板。](/images/posts/grafana/753-how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards/01-data-path.svg)

我之前一直用 [Grafana Loki](https://grafana.com/oss/loki/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text) 或 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text) 作数据源，但考虑到我想做和需要做的所有事情，我换成了 InfluxDB。这个转变让我能够：

- 使用每条指标记录自带的时间戳，从而写入延迟和乱序的测量数据。
- 构建预报仪表盘，复用未来的时间戳（未来十天逐小时的测量），同时修订已有指标对应的测量值。举个例子：假设我在看三天后下午 2 点的逐小时温度预报变化，而我每小时轮询一次，那我需要仪表盘用那些之前已测量、带时间戳的数据点来更新。
- 导入历史数据（包括在线和离线的数据存储，有些记录了好几年的数据）。
- 把不符合预定义轮询间隔的流式 socket 数据当作事件使用（包括每三秒一次的快速风速采集，或者可能随时发生、数量众多的雷击检测）。

> 💡 **译注**：这里说「换成 InfluxDB」的原因值得展开一层。Prometheus 的模型是「抓取时刻即样本时刻」——你写一个值时，时间戳只能由服务端决定（remote write 可以带时间戳，但默认部署里往往不这么做），所以「补一条昨天 14:00 的观测」是不自然的。InfluxDB 的 line protocol 则在写请求里显式带上 `timestamp` 字段，同一 measurement + tag 组合 + 同一时间戳再写一次就是覆盖。这个「按业务时间写入」的能力，才让乱序补数和「改写未来时间戳的预报」成为可能——换句话说，作者换的不是数据库，而是时间语义。

## 一个仪表盘变成十几个（还在增加）

除了监测温度、湿度、气压、太阳辐射、UV 指数、风速和闪电，我还想在仪表盘上看一些从风推导出来的指标，比如热指数、风寒指数、体感温度和空气密度。（有些 WeatherFlow 社区成员有多年数据，把它们做成表格可视化更好，因为表格能导出成 CSV 或 Excel 文件。）

随着面向历史、当前和未来测量的多种数据源陆续到位，我用来展示气象指标的就不再是单一一个 Overview 仪表盘了，现在有十几个。

怎么就变成这么多了？因为我想用灵活的布局观察长周期上的趋势。看几天的数据和看几个月、几年的数据，可视化需求是不一样的。

（原文此处为展示数月气象数据的仪表盘截图，抓取时丢失。）

我还想给「雨与闪电」单独做一个仪表盘，用[热力图](https://grafana.com/docs/grafana/latest/visualizations/heatmap/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text)展示雷击次数与距离。我建了一个「当前状况」页面，把尽可能多的测量结果合理地摆在一处。现在我最喜欢的新仪表盘里有两个：一个是可下钻、可交互的多日预报仪表盘，另一个是能对比多日预报与实际观测的仪表盘。（如果这些数据教会了我一件事，那就是预判天气真的很难！）

（原文此处为 Ten-Day Forecast 仪表盘截图，抓取时丢失。）

有了这么多相互关联的仪表盘，我还需要一种办法把它们串起来。我在 Grafana 里建了一个 Overview 仪表盘，使用 [Dashboard List](https://grafana.com/docs/grafana/next/visualizations/dashboard-list-panel/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text) 可视化面板，作为一个入口，方便我连接并下钻到每一个仪表盘。每个仪表盘也充分使用了[仪表盘链接](https://grafana.com/docs/grafana/latest/linking/dashboard-links/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text)把它们串在一起，整体用户体验更好。

随着我开始和更多 WeatherFlow 社区成员打交道，我很快意识到用户账号和设备配置的种类相当多。除了我最熟悉的最新 Tempest 设备，还有更早的 WeatherFlow Air 和 Sky；有些情况下，用户还有多个 hub 和多个位置。

我的第一版采集器，是为每台设备和每种 API 采集类型各建一个 Docker 容器。对只有一台 WeatherFlow 设备、只需要本地网络采集的场景来说，这还能用；但要管理多台设备、还要为不同 API 采集器提供灵活性，就变得极其复杂。我需要一种办法简化 WeatherFlow Collector 的部署并让它更易维护。最终我基于单个 access key 重写了整个采集器，在单个 Docker 实例里运行多个可自配置的采集服务。这次重写也让我能刷新自己使用 Grafana Loki 的方式。

我最初用的是 [Grafana Loki](https://grafana.com/oss/loki/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text) 配合第一个本地网络 WeatherFlow 采集器来收集和存储原始 IoT 设备日志，并做了我最初那版「日志转指标」仪表盘[（我在个人博客上写过）](https://labs.lux4rd0.com/2021/02/weatherflow-tempest-log-collector/)。现在我会给这些 JSON 日志补充额外的元信息，同时应用更合适的 Loki labels。这样采集器就能重放处理日志，而不需要访问原始的 WeatherFlow Cloud 账号信息。

用 Loki 的命令行工具 [logcli](https://grafana.com/docs/loki/latest/getting-started/logcli/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text)「重放」日志，让我有灵活性给采集器加上新更新或新的转换，并且能很快作用到更老的数据上。（WeatherFlow Cloud 里并非所有数据都能按历史取回——大部分只能实时获取。）

## 多种后端选项，同一套出色的 UI

尽管我把后端数据存储换成了 InfluxDB，但那些技术理由大多与我的预报仪表盘和日志重放有关。对那些想用我的采集器但不需要这些功能的 WeatherFlow 用户来说，发布到其他时序后端的能力依然保留。例如，只要提供 User ID 和 API key，就支持把指标和日志发布到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text)。Grafana 的 [Influx2Cortex](https://github.com/grafana/influx2cortex) 代理服务则让你能发送 InfluxDB line protocol 格式的指标，同时用 PromQL 查询复用一套大致等价的面板。

理解每种查询语言怎么用，能帮我理解「要把每个仪表盘的可视化呈现成等价效果」需要哪些相同点与不同点。例如，下面是用各类数据源展示「气温」所需的查询：

**LogQL (Loki)：**

`max_over_time({app="weatherflow-collector"} |= "obs_st" | json air_temperature="[0].obs[0][7]" | unwrap air_temperature | __error__="" [$__interval]) * 9/5 + 32`

**InfluxQL (InfluxDB)：**

`SELECT mean("air_temperature") * 9/5 + 32 FROM "weatherflow_obs" WHERE ("collector_type" =~ /^$collector_type$/ AND "station_name" =~ /^$station_name$/) AND $timeFilter GROUP BY time($__interval) fill(null) tz('$tz')`

**PromQL (Prometheus)：**

`max_over_time(weatherflow_obs_air_temperature{station_name="$station_name", collector_type="$collector_type"} [$__interval]) * 9/5 + 32`

> 💡 **译注**：三条查询做的是同一件事——取区间内的最大值，再把华氏度换过来——但差异很能说明问题。LogQL 从日志行里用 `json` 解析器把第 8 个字段抽成 air_temperature 再 `unwrap`，所以它依赖日志结构稳定（数组下标硬编码在查询里，字段一变就得改查询）；InfluxQL 直接按 measurement + tag 过滤，`GROUP BY time($__interval)` 自己切桶；PromQL 则把 station 和 collector 做成 label，指标名里就带上了字段名。这就是「同一套面板、不同查询语言」的实际成本：可视化长得一样，但每次换后端都要重写查询，而且日志派的查询比指标派的脆。

## 把可观测性内建到我的采集器里

我有很多想法想做成有价值的功能，但同时也想一路上持续增强自己的排障能力。我意识到需要搭建更多可观测性框架，来理解采集器的行为。

当其他 WeatherFlow 社区成员开始询问性能要求、如何最小化资源占用、安装协助或排障时，可观测性变得更加重要。我也想理解采集器不同部分的性能表现，并比较不同用户平台上的细节。举个例子：对我的多核 x86_64 虚拟机来说合理的配置，在一台 Raspberry Pi ARM7 上可能更慢或者表现不同。我需要客观的性能测量。

我从给采集器每个不同函数的处理间隔和耗时打点开始。但很快这就扩展到了 CPU 与内存占用、网络连接、数据持久化、进程数量，再加上进程事件信息、采集器进程可用性和 Loki 日志细节。这些新增的仪表盘帮我观察长期趋势并寻找可关联的机会。而且由于这些采集器按特定但可配置的间隔运行（比如每 60 秒轮询一次 WeatherFlow 派生指标或预报更新），知道轮询周期之间还剩多少时间有助于调整采集频率。这些对比很快让我理解了每个数据采集器消耗了多少资源。

（原文此处为 Observability 仪表盘截图，抓取时丢失。）

现在我可以借助应用与性能可见性，回答社区成员提出的问题，比如「某种硬件上能跑多少个采集器？」「还有多少余量留给其他应用？」（社区成员的硬件可能有限，运行 Docker 的经验也各不相同。）我建了一个 System Stats 仪表盘，用来观察关键应用方法和服务器性能统计。对使用 Grafana Loki 的用户，System Stats 仪表盘里还有摄入日志数量、按采集器类型和设备位置划分的日志体积，以及 Promtail 持久化延迟等概览信息。

## 面向任何经验水平的仪表盘灵活性

我最初做采集器是为了享受直接的 IoT 数据，但我一直想把这些成果分享给 WeatherFlow 社区。于是我决定提供两种使用仪表盘的方式：

一种是独立的 [WeatherFlow Collector](https://github.com/lux4rd0/weatherflow-collector)，配一套能在现有用户环境里工作的 Grafana 仪表盘。它最适合已经了解 Grafana、并且有运行各种后端 TSDB 和日志系统经验的人。

对可能刚开始用 Grafana Stack 的新成员，我做了 [WeatherFlow Dashboard AIO](https://github.com/lux4rd0/weatherflow-dashboards-aio)（All-In-One）。这套 AIO 系统部署三个 Docker 容器。第一个是预构建的 Grafana OSS 基础镜像，预先配好插件、已供应的数据源，以及一套带版本号的 WeatherFlow 仪表盘。第二个容器提供预配置的 InfluxDB。第三个容器是我的 WeatherFlow Collector，预配置为把指标发布到 InfluxDB。

![AIO 的三个容器：采集器写字，InfluxDB 存字，Grafana 展示；三者都用预配置镜像，用户不需要手写任何配置。](/images/posts/grafana/753-how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards/02-aio-containers.svg)

为了让这套仪表盘能在任意数量的 WeatherFlow 设备和部署上工作，我的采集器和仪表盘使用了 labels 和 tags。Grafana 的[变量](https://grafana.com/docs/grafana/latest/variables/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text)让多设备能动态切换，并且用站名而不是难分辨的设备 ID。附带采集器 key 和主机运行环境，可以追踪每个 Docker 容器部署在哪里。

AIO 的目标，是让它成为 WeatherFlow 社区成员的「Easy 按钮」——面向那些刚开始可视化自己的数据、刚刚接触 Grafana 和时序数据库的人。

## 我学到了什么，以及接下来做什么

随着我从更多设备收集更多数据，我总会去寻找各种不同而有趣的、可视化数据与趋势的方式。Grafana 每天都让我印象深刻，一路上的每一步都是，因为它让一切都如此易用。它的灵活性让我能访问自己选择的数据源、创建展示任何我想要内容的仪表盘，并让可观测性变得相关且有趣。

在整个 WeatherFlow 项目里，我不断打磨自己利用所收集数据的技能，也更熟悉了 Grafana 一些有用的特性，比如[转换](https://grafana.com/docs/grafana/latest/panels/transformations/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text)、[链式变量](https://grafana.com/docs/grafana/latest/variables/variable-types/chained-variables/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text)、[数据链接](https://grafana.com/docs/grafana/latest/linking/data-links/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text)和强大的[字段覆盖](https://grafana.com/docs/grafana/latest/panels/field-overrides/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text)。（我在 GrafanaCONline 上做过一个 lightning talk，用了一些 WeatherFlow 仪表盘的例子，可以[在这里](https://grafana.com/go/grafanaconline/2021/advanced-grafana/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text)观看。）

我发现自己的「下一步待办」列表增长得比预想快得多！我已经开始做另一套 WeatherFlow 仪表盘，以 [kiosk 模式](https://grafana.com/blog/2019/05/02/grafana-tutorial-how-to-create-kiosks-to-display-dashboards-on-a-tv/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text)运行、用[播放列表](https://grafana.com/docs/grafana/latest/dashboards/playlist/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text)在专用 Android 平板上轮播。

（原文此处为作者正在做的 Android 平板 kiosk 仪表盘截图，抓取时丢失。）

我还在做另一套仪表盘，让社区成员可以在公制和英制单位之间选择。最后，还有用 [Marcus Olsson](https://grafana.com/author/marcusolsson/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text) 那款出色的 [JSON API](https://grafana.com/grafana/plugins/marcusolsson-json-datasource/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text) 数据源插件做的 WeatherFlow 仪表盘。

现在是时候开始把 Grafana WeatherFlow 告警接入我的家庭自动化系统，「看」着雷暴滚滚而来了……

*想进一步了解 Grafana 现在如何支持工业 / IoT 场景？看看 GrafanaCONline 2021 的[这个演讲](https://grafana.com/go/grafanaconline/2021/grafana-iot/?pg=how-to-visualize-real-time-data-from-an-iot-smart-home-weather-station-with-grafana-dashboards&plcmt=in-text)。*

---

## 总结

- **选时序库要先想清楚「时间戳归谁定」。** 如果数据的所有测量都带自己的业务时间（IoT 设备几乎都是如此），那就需要写入方能指定 timestamp 的存储；否则延迟上报、离线补数、乱序到达这三类问题会一直缠着你。作者从 Loki/Prometheus 换到 InfluxDB，本质是换掉了「采样时刻」这个隐含假设。
- **预报是「可被反复覆盖的未来数据」。** 把未来十天的逐小时预报按目标时间戳写入，每次轮询再覆盖同一批时间戳，就得到了「预测如何随时间演化」的历史——这是普通监控面板完全看不到的视角，也是预报 vs 实测对比面板能成立的前提。
- **采集器的复杂度来自「设备形态的多样性」，不是数据量。** 从「每设备一个容器」到「单容器按 access key 跑多个自配置服务」，降低的是运维单元数量；同时把三种采集通道（UDP / WebSocket / REST）收进同一个进程，才好统一处理延迟与乱序。
- **给采集器本身建可观测性，是把个人项目变成社区工具的分水岭。** 只有先量出自己的 CPU、内存、网络、持久化、轮询间隔余量，才能回答「这机器能跑几个 collector」这类问题；否则所有性能建议都是猜的。
- **一套面板适配多种后端，代价在查询而不是可视化。** LogQL、InfluxQL、PromQL 三条查询能产出同一张图，但可维护性差别很大：日志派查询依赖日志结构，字段一改就断；指标派查询依赖 label 设计，更稳。
- 一句话概括：这个项目的真正产出不是十几个漂亮面板，而是一套「让不可控的野外设备数据变得可查询」的数据管道。
