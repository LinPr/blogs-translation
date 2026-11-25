# Obirdability：如何为鸟鸣构建一套可观测系统 🎶

> 原文标题：Obirdability: How to build an observability system for bird songs 🎶
> 原文链接：https://grafana.com/blog/obirdability-how-to-build-an-observability-system-for-bird-songs/
> 发布日期：2024-07-13

---


## 核心要点

- 在本例中，我们可以有约 40% 的把握认为录到的音频是欧洲金翅雀（European Greenfinch）
- 麦克风我们用的是 Amazon 上一支约 30 欧元的便宜货，搭配一根较长的 USB Type-C 线
- 这根线接到 Raspberry Pi 4
- 录下的音频留在系统本地，它能识别 6,000 多个物种，主要覆盖北美与欧洲
- 以及一个 0 到 1 之间的百分比数值

## 导读

我醒来时听到的是些什么鸟？我花园里最常见的鸟是哪一种？正是这类问题，再加上我们对周围世界普遍的好奇心，促使我们为鸟鸣构建了一套可观测系统——你也可以在家里复刻这套系统，来更了解自家后院那些甜美的啾鸣！（全文分 4 个小节展开。）

---

本篇博文中，我们将演示如何利用 BirdNET、Prometheus、Grafana Loki 与 Grafana 等开源工具来监控并分析鸟鸣——事实证明，这[对你的心理健康也有好处](https://www.mpg.de/19373671/1017-bild-pm-2022-october-149835-x#:~:text=When%20you%20next%20hear%20cheerful,in%20the%20journal%20Scientific%20Reports.)。

虽然我们聚焦于鸟类的可观测性，但这里分享的洞察与技术对更广泛的领域同样有宝贵借鉴意义。我们将探讨如何选择并获取重要数据、如何用漂亮的仪表盘呈现它、如何做临时探查，以及如何让数据变得可行动。

跟我们一起踏上这趟旅程，揭开鸟鸣的秘密与可观测性的力量。

## 配置 Raspberry Pi、BirdNET 与 Grafana Alloy

首先，我们需要搭建硬件，用来录制鸟鸣、在本地分析它们，并发送到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 存储与可视化。

麦克风我们用的是 Amazon 上一支[约 30 欧元的便宜货](https://www.amazon.de/-/en/Microphone-Condenser-Podcasting-Compatible-TC30/dp/B08CVP2HXP)，搭配一根较长的 USB Type-C 线。这根线接到 [Raspberry Pi 4](https://www.raspberrypi.com/products/raspberry-pi-4-model-b/)。（对我们来说基础麦克风就够了，但如果你想用更好的，可以参考这个[推荐讨论帖](https://github.com/mcguirepr89/BirdNET-Pi/discussions/39)。）

接下来我们需要让系统能够录制鸟鸣并识别不同物种。幸运的是，有一个开源应用正好做这件事。这个系统叫 **BirdNET**，是一个开源的、AI 驱动的鸟声识别框架。录下的音频留在系统本地，它能识别 6,000 多个物种，主要覆盖北美与欧洲。

BirdNET 最有名的工具是他们的移动应用。在手机上一装，录一段鸟叫，就能了解你刚听到的是什么物种。除了移动应用之外，BirdNET 的开源识别框架还可用于各种应用，比如本篇博文中我们要讲的那套。

> **你知道吗？** BirdNET 有一张实时提交地图，展示世界各地的观测记录。访问 <https://birdnet.cornell.edu/map> 即可查看你所在区域的提交情况。
>
> 如果你想进一步了解 BirdNET 如何工作，可以看看我们在 GrafanaCON 2024 的演讲：
>
> 

在把硬件放到合适位置之前，我们需要先配置 Raspberry Pi。我们会在 Raspberry Pi 上用 BirdNET 在本地分析鸟声，并用 **Grafana Alloy** 把遥测数据推送到 **Grafana Cloud**。所幸 BirdNET 以一种很方便的方式记录了所有识别结果：

```
Mar 15 10:44:15 birdnetpi birdnet_analysis.sh[919681]: 18.0;21.0-('Chloris chloris_European Greenfinch', 0.4028826)
```

我们可以看到识别时间、物种名称（拉丁名与英文名），以及一个 0 到 1 之间的百分比数值。这个值表示 BirdNET 准确识别该物种的置信度。在本例中，我们可以有约 40% 的把握认为录到的音频是[欧洲金翅雀（European Greenfinch）](https://en.wikipedia.org/wiki/European_greenfinch)。

为了便捷地在 Raspberry Pi 上跑起 BirdNET，我们使用这个 [BirdNET-Pi 仓库](https://github.com/mcguirepr89/BirdNET-Pi)。该仓库基于 BirdNET 框架构建，提供了简单易懂的[安装指南](https://github.com/mcguirepr89/BirdNET-Pi/wiki/Installation-Guide)。

为了存储遥测数据并免去自己托管 Grafana OSS，我们使用 Grafana Cloud。Grafana Cloud 提供[免费服务](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)，不仅包含一个 Grafana 实例，还免费提供日志、指标、trace 与 profile 的存储。

要把上述日志送到 Grafana Cloud Logs（由 Loki 驱动）实例，我们使用 [Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt)。要在 Raspberry Pi 上安装它，按 [Linux 安装说明](https://grafana.com/docs/alloy/latest/get-started/install/linux/?pg=obirdability-how-to-build-an-observability-system-for-bird-songs&plcmt=in-text)操作即可。配置方面，我们使用下面这份 `/etc/alloy/config.alloy` 文件：

```alloy
loki.source.journal "read" {
    relabel_rules = loki.relabel.journal.rules
    forward_to = [loki.process.local.receiver]
}

loki.relabel "journal" {
    forward_to = []
    rule {
        source_labels = ["__journal__systemd_unit"]
        target_label = "unit"
    }
}

loki.process "local" {
    stage.match {
        selector = "{unit=\"birdnet_analysis.service\"}"

        stage.regex {
            expression = ".+\\('(?P<species_latin>.+?)_(?P.+?)', (?P.+?)\\)"
        }

        stage.labels {
            values = {
                species = "",
                species_latin = "",
                confidence = "",
            }
        }
    }
    stage.match {
        selector = "{unit=\"birdnet_analysis.service\"} |= \", 0.5\""

        stage.static_labels {
            values = {
                confidence_interval = "0.5",
            }
        }
    }
    stage.match {
        selector = "{unit=\"birdnet_analysis.service\"} |= \", 0.6\""

        stage.static_labels {
            values = {
                confidence_interval = "0.6",
            }
        }
    }
    stage.match {
        selector = "{unit=\"birdnet_analysis.service\"} |= \", 0.7\""

        stage.static_labels {
            values = {
                confidence_interval = "0.7",
            }
        }
    }
    stage.match {
        selector = "{unit=\"birdnet_analysis.service\"} |= \", 0.8\""

        stage.static_labels {
            values = {
                confidence_interval = "0.8",
            }
        }
    }
    stage.match {
        selector = "{unit=\"birdnet_analysis.service\"} |= \", 0.9\""

        stage.static_labels {
            values = {
                confidence_interval = "0.9",
            }
        }
    }
    stage.match {
        selector = "{unit=\"birdnet_analysis.service\"} |= \", 1.\""

        stage.static_labels {
            values = {
                confidence_interval = "1",
            }
        }
    }
    stage.match {
      selector = "{unit=\"birdnet_analysis.service\"}"

      stage.pack {
            labels = ["confidence"]
        }
    }

    forward_to = [loki.write.cloud.receiver]
}

loki.write "cloud" {
    endpoint {
        url = "URL_FROM_GRAFANACLOUD"
        basic_auth {
            username = "USERNAME_FROM_GRAFANACLOUD"
            password = "PASSWORD_FROM_GRAFANACLOUD"
        }
    }
}
```

其中 `URL_FROM_GRAFANACLOUD`、`USERNAME_FROM_GRAFANACLOUD` 与 `PASSWORD_FROM_GRAFANACLOUD` 的取值来自 [https://grafana.com/orgs/YOUR\_ORG\_SLUG](https://grafana.com/orgs/YOUR_ORG_SLUG?pg=obirdability-how-to-build-an-observability-system-for-bird-songs&plcmt=in-text) 的 Grafana Cloud 配置页面。

这份配置会：

1. 从 `birdnet_analysis.service` 读取日志
2. 用 `regex` stage 解析两种语言的物种名与置信度，并把这些值定义为 label
3. 通过添加 `confidence_interval` label 对置信度值做分组，该 label 会把置信度四舍五入到最近的小数位
4. 使用 [pack stage](https://grafana.com/docs/loki/latest/send-data/promtail/stages/pack/?pg=obirdability-how-to-build-an-observability-system-for-bird-songs&plcmt=in-text) 避免创建基基数过高的 label
5. 把日志推送到 Grafana Cloud Logs 实例

用[这个仪表盘](https://grafana.com/grafana/dashboards/21215?pg=obirdability-how-to-build-an-observability-system-for-bird-songs&plcmt=in-text)即可概览你家花园里能听到、能看到的物种。

## 为 BirdNET 数据补充上下文

现在我们已经有了以鸟鸣 🎶 形式存在的主数据，可以开始看其他能提供额外上下文的数据了。

使用 Grafana 最棒的一点是，你不需要把所有数据放在一处。数据可以来自各种来源，而你可以轻松地在 Grafana 仪表盘中、甚至在单个面板里把它们关联起来。我们在互联网上搜寻了能为鸟鸣提供上下文的数据，以下是我们找到的。

### 鸟类物种信息

我们用 [Wikipedia API](https://www.mediawiki.org/wiki/API:Main_page) 获取每个鸟种的简短描述、图片以及鸟鸣音频片段。然后用 [Dynamic Text 面板](https://grafana.com/grafana/plugins/marcusolsson-dynamictext-panel/?tab=overview&pg=obirdability-how-to-build-an-observability-system-for-bird-songs&plcmt=in-text)以偏好的格式展示它们，例如音频控件、图片或信息卡片。查询 Wikipedia 时我们使用 [Infinity 数据源](https://grafana.com/grafana/plugins/yesoreyeram-infinity-datasource/?pg=blog&plcmt=body-txt)，它让我们可以查询各种 API 并按需转换结果。在这个场景下不需要配置认证，因为 Wikipedia 查询数据无需任何 API key。我们使用下面这些 GET API 请求，其中 `$species` 是实际的鸟种（例如 Canada Goose）：

1. 获取并展示该鸟类的缩略图

   [https://en.wikipedia.org/api/rest\_v1/page/summary/$species?action=query&prop=pageimages|pageprops&format=json&piprop=thumbnail&pithumbsize=300](https://en.wikipedia.org/api/rest_v1/page/summary/$species?action=query&prop=pageimages%7Cpageprops&format=json&piprop=thumbnail&pithumbsize=300)
2. 获取并展示该鸟种的简短描述

   <https://en.wikipedia.org/api/rest_v1/page/summary/$species>
3. 添加与该鸟种关联的音频片段

   [https://en.wikipedia.org/w/api.php?action=query&titles=$species&generator=images&prop=imageinfo&iiprop=mediatype|url&format=json&redirects=true](https://en.wikipedia.org/w/api.php?action=query&titles=$species&generator=images&prop=imageinfo&iiprop=mediatype%7Curl&format=json&redirects=true)

然后我们用 Dynamic Text 面板展示收到的数据，把文本数据转换为偏好的格式——例如音频控件、图片或信息卡片。

要为每一只被识别出的鸟展示其物种信息，我们使用重复行（repeated rows）。关于如何使用重复行的更多信息，可以看我们的教程《[学 Grafana：如何在动态仪表盘中自动重复行与面板](https://grafana.com/blog/2020/06/09/learn-grafana-how-to-automatically-repeat-rows-and-panels-in-dynamic-dashboards/?pg=obirdability-how-to-build-an-observability-system-for-bird-songs&plcmt=in-text)》。

### 天气信息

关于天气信息——例如温度、湿度、风速、日照时长或降水——我们使用 [Open-Meteo](https://open-meteo.com/) 的数据，因为它提供准确的天气数据，而且免费易用。这有助于我们理解录制鸟鸣时可能影响鸟类的天气因素。查询 Open-Meteo 同样可以用之前配好的 Infinity 数据源，因为 Open-Meteo 查询数据也不需要任何 API key。

Open-Meteo 提供多种类型的数据，可按不同频率查询，例如每小时或每天。举例来说，要获取日均温度数据，可以用下面这个 API 请求作为起点——把 `$lat`、`$long`*与*`$tz` 替换成你实际的纬度、经度与时区：

```
https://archive-api.open-meteo.com/v1/era5?latitude=$lat&timezone=$tz&longitude=$long&daily=temperature_2m_mean&start_date=${__from:date:YYYY-MM-DD}&end_date=${__to:date:YYYY-MM-DD}
```

更多选项与细节见 [Open-Meteo 文档](https://open-meteo.com/en/docs)。

要在同一个面板里把天气数据与鸟鸣数据一起呈现，我们使用[混合数据源（Mixed data sources）](https://grafana.com/docs/grafana/latest/datasources/?pg=obirdability-how-to-build-an-observability-system-for-bird-songs&plcmt=in-text#mixed)，它允许你运行来自不同数据源的查询。数据随后展示在[时间序列面板](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/time-series/?pg=blog&plcmt=body-txt)中。

### 用 WAQI 获取污染数据

污染数据我们使用世界空气质量指数（WAQI），它免费提供全球实时空气质量数据。要查询 WAQI，我们需要先[创建一个 API token](https://aqicn.org/data-platform/token/)。拿到 API key 之后，我们可以新建一个 Infinity 数据源并配置认证。

做法是选择 **API Key Value pair** 认证选项，把「token」作为 key、把拿到的 API key 作为 value。在「Add to」选项中选择 **Query Param**，然后在「Allowed hosts」下填入「<https://api.waqi.info>」。配置好之后，就可以按 [API 文档](https://aqicn.org/json-api/doc/)获取 PM10、PM2.5 与 AQI 数据。

遗憾的是，WAQI 只免费提供最近三天的污染数据，而我们的仪表盘每天都需要。为了绕过这个限制，我们使用 Grafana 的一个特性：[recorded queries](https://grafana.com/docs/grafana/latest/administration/recorded-queries/?pg=blog&plcmt=body-txt)。借助 recorded queries，Grafana 每小时向 WAQI 网站发起一次查询，并把结果存入由 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 驱动的 Grafana Cloud Metrics。之后我们用 Mimir 数据源查询空气污染数据。

你可以用下面这个 API 请求作为 recorded query 的起点——把 `$city` 替换成实际 token 与你的城市。

```
https://api.waqi.info/feed/$city
```

点击 **Recording queries** 按钮，用上面截图中的查询创建一条 recorded query。

点击 **Start recording query** 之后，你的查询就设置好了，取值会保存到 Mimir。接着你就可以查询 Grafana Cloud Metrics 数据源来可视化空气污染数据。

### 用 Google Sheets 记录本地观察

有时候会有一些临时性因素，除了自己记录之外很难用其他方式跟踪。例如施工、花园派对、烟花或火灾。为了记录所有这些，我们用了简单的 Google Sheets 表格。

然后我们用 [Google Sheets 数据源](https://grafana.com/grafana/plugins/grafana-googlesheets-datasource/?pg=blog&plcmt=body-txt)查询这张表，把这些事件以[注解（annotation）](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/annotate-visualizations/?pg=blog&plcmt=body-txt)的形式可视化，从而清楚看出何时发生了何事，以及它是否对鸟鸣产生了显著影响。

要做可视化，你可以自建仪表盘，也可以导入下面这个现成的仪表盘：[Obirdability：鸟鸣监控](https://grafana.com/grafana/dashboards/21232?pg=blog&plcmt=body-txt)。

下图示意整套系统的数据来源与汇合方式：

```
  ┌──────────────┐  journald   ┌───────────────────────────┐
  │ BirdNET-Pi   │────────────▶│ Grafana Alloy             │
  │ + 麦克风     │  日志        │  loki.source.journal      │
  │ (RPi 4)      │             │  → regex / labels / pack  │
  └──────────────┘             │  → loki.write（Cloud）    │
                               └─────────────┬─────────────┘
                                             │
   外部上下文数据                            ▼
  ┌──────────────┐            ┌──────────────────────────────┐
  │ Wikipedia API│──┐         │ Grafana Cloud                │
  ├──────────────┤  │ Infinity│  ┌────────────────────────┐  │
  │ Open-Meteo   │──┤ 数据源  │  │ Loki（鸟鸣日志）       │  │
  ├──────────────┤  ├────────▶│  ├────────────────────────┤  │
  │ WAQI         │──┤         │  │ Mimir（recorded query  │  │
  │ (recorded    │  │         │  │  落库的污染数据）      │  │
  │  query→Mimir)│  │         │  ├────────────────────────┤  │
  ├──────────────┤  │         │  │ Google Sheets 注解     │  │
  │ Google Sheets│──┘         │  └────────────────────────┘  │
  └──────────────┘            │  → Grafana 仪表盘 + 告警     │
                              └──────────────────────────────┘
```

## 用 Grafana 与 Pushover 接收鸟类告警

现在仪表盘已经就绪，我们可以通过告警让数据变得可行动。例如，可以为最喜欢的鸟设置一个告警，收到关于它的通知。为此我们使用 Grafana Alerting。

### Contact points

先从设置 contact point 开始——它就是我们接收告警通知的方式。进入 **Home** > **Alerts & IRM** > **Alerting** > **Contact points**，点击 **+ Add contact point**。选择并填写通知方式，然后保存。最简单的方式是 **「Email」**，只需填入一串以逗号分隔的邮箱，告警触发时它们会收到通知。不过我们推荐使用「Pushover」方式，它让你可以在手机或智能手表上收到推送通知。

#### Pushover

要使用推送通知，你需要拿到 **Pushover user key** 与 **API token**。

1. 前往 [Pushover 注册页](https://pushover.net/signup)创建新账号。随后你会拿到自己的 **user key**。
2. 点击 Create New Application/API Token，给它起个名字，点击 **Create Application**。随后你会拿到一个 **API token**。

回到 Grafana，把 user key 与 API token 填入相应字段并保存。

接下来，把 Pushover 应用下载到手机上并登录。

### 设置告警规则

在 Grafana Alerting 中，第一步是设置告警规则。例如，下面这条告警查询用于在出现[北极海鹦（Atlantic Puffin）](https://www.allaboutbirds.org/guide/Atlantic_Puffin/overview#)时通知我们：

```logql
sum by (species) (count_over_time({unit="birdnet_analysis.service", species="Atlantic Puffin"} | unpack | confidence > 0.75 | __error__=`` [$__auto]))
```

接着，我们为「需要录到多少声鸟鸣才触发告警」设置一个 **Threshold**。在我们的场景里，任何大于 0 的值都应触发告警。**Pending period** 设为 0s，因为我们希望尽快收到通知。

在「Notifications」区域，选择刚创建的 Pushover 通知作为 contact point 并保存。现在，只要设置好的告警被触发，你就会在手机上收到通知，从而去看看那只鸟！

## 我们爱听鸟鸣，但我们也想听听你的故事！

希望你在搭建自己的「obirdability」系统时玩得开心（had a hoot）。如果你想更深入，别错过关于它的 [GrafanaCON 2024 演讲](https://www.youtube.com/watch?v=mInRa1salmY)。但最重要的是：与我们分享你的鸟类故事！你在后院发现了哪位「羽」坛名人？在 X 上 [@svennergr](https://x.com/svennergr) 与 [@ivanahuckova](https://x.com/ivanahuckova) 发推告诉我们，别忘了标注 [@grafana](https://x.com/grafana)——能用双关鸟梗的额外加分！🐦🎉

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

> 💡 **译注**：这套配置里最值得学习的是**用 label 设计控制基数**的手法。置信度是一个 0 到 1 之间的浮点数，如果直接作为 label，几乎每次识别都会产生新值，label 基数会爆炸；作者的解法是先用 `stage.match` + `stage.static_labels` 把置信度分桶到 `0.5`/`0.6`/…/`1` 这样的 `confidence_interval` label，再用 `stage.pack` 把原始浮点值打包进日志行而不是变成 label。另外 `waqi` 只保留三天数据、用 **recorded queries** 每小时落库到 Mimir 的做法，是「把只提供短期查询的外部 API 变成自己的长期时序」这一常见模式的教科书示例。

---

## 总结

**关键结论**

- 在本例中，我们可以有约 40% 的把握认为录到的音频是欧洲金翅雀（European Greenfinch）
- 麦克风我们用的是 Amazon 上一支约 30 欧元的便宜货，搭配一根较长的 USB Type-C 线
- 这根线接到 Raspberry Pi 4

**行文脉络**

- 配置 Raspberry Pi、BirdNET 与 Grafana Alloy
- 为 BirdNET 数据补充上下文
- 用 Grafana 与 Pushover 接收鸟类告警
- 我们爱听鸟鸣，但我们也想听听你的故事！

*（本段由正文结构与核心要点自动整理。）*
