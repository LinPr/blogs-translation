# 用新的开源工具把 Grafana 仪表盘从 InfluxQL 自动转成 PromQL

> 原文标题：Automatically convert Grafana Dashboards from InfluxQL to PromQL with a new open source tool
> 原文链接：https://www.cncf.io/blog/2023/03/10/open-source-metrics-monitoring-with-prometheus-influxdb-and-grafana/
> 发布日期：2023-03-10
> 原文作者：Tamir Michaeli、Dotan Horovits

---

## 核心要点

- Grafana 仪表盘可以导出为 JSON，因此 InfluxQL → PromQL 的迁移绝大部分可以自动化：改 JSON 里的 `templating.query` 和 `panels[].targets`，再导入回去。
- 工具采用 importer → processor → exporter 三段式可插拔流水线，每段都支持 Grafana API 与本地目录两种来源/去向。
- 查询转换靠正则捕获组实现：把 InfluxQL 的 `select` / `measurement` / `tags` / `groupBy` 离散字段重新拼成一条 SQL，再拆解成 PromQL 的指标名、label 匹配和聚合函数。
- 聚合函数走一张预定义的映射表，例如 `non_negative_derivative` 映射为 PromQL 的 `rate()`；映射表里找不到匹配时默认落到 `avg`。
- 指标名不一致是最实际的障碍：`replace_metrics_names` 处理器支持统计匹配（`min_match_percent: 95`）和排列组合匹配（`min_filter_percent: 92`）两种策略。
- 项目基于 Aiven.io 的开源库改造，转换并非 100% 覆盖，作者明确说明 InfluxQL 的命名与语法过于灵活，仍有转换失败的场景。

## 导读

这篇文章回答一个迁移中最常见的卡点：既然 Grafana 前端可以不变，只把底下的时序库从 InfluxDB 换成 Prometheus，为什么现有仪表盘还是不能直接用？答案是每个 panel 底下都埋着一条查询，而 InfluxQL 与 PromQL 是两种语言。作者们的做法是把 Grafana 仪表盘导出的 JSON 当成转换的输入输出，中间用正则解析 + 映射表把查询逐条翻译过去，指标名不一致的部分再用统计匹配兜底。读者能拿到的是一套完整的工具使用路径：配置文件怎么写、importer/processor/exporter 各支持什么、如何跑起来，以及这套方案在什么情况下会失败。

---

### 用 Prometheus、InfluxDB 和 Grafana 做开源指标监控

又到了监控时间。我们都在从系统和应用采集指标，用来监控它们的健康度、可用性和性能。这些指标本质上是从各个端点采集来的时间序列数据，之后被存进专门的时间序列数据库，最后可视化成我们熟悉并喜爱的指标图表。

在这个领域里，有一些[开源方案](https://horovits.medium.com/open-source-for-better-observability-8c65b5630561)已经相当流行。在存储侧，[Prometheus](https://logz.io/blog/devops/prometheus-architecture-at-scale/) 和 [InfluxDB](https://logz.io/blog/monitoring-kubernetes-grafana-influxdb/) 都是很受欢迎的时间序列数据库。*Prometheus* 是 Cloud Native Computing Foundation（CNCF）下的毕业开源项目，已经成为云原生工作负载相当常见的标准，市面上也有许多兼容 Prometheus 的方案，比如 M3DB、Thanos 和 Cortex。*InfluxDB* 开源项目则由 InfluxData 维护。这两个数据库各有自己的时序数据查询语言：Prometheus 用 *PromQL*，InfluxDB 用 *InfluxQL*。想了解 Prometheus 与 InfluxDB 的对比，可以看[这篇文章](https://logz.io/blog/prometheus-influxdb/)。

在可视化侧，Grafana Labs 的 *Grafana* 开源项目一直是相当流行的界面，用来可视化[各种数据源](https://logz.io/blog/grafana-templates-elasticsearch-prometheus-influxdb/)的指标数据，其中包括 InfluxDB 与 Prometheus，以及它们各自的查询语言。与 Prometheus 类似，也有多个方案提供与开源 Grafana 的兼容。

## InfluxQL 与 PromQL：查询时序数据的两种语言

随着 Prometheus 越来越流行，许多用户选择把指标监控从 InfluxDB 迁移到 Prometheus。由于 Grafana 同时支持这两种数据源类型，在底层迁移时序数据库的同时保持同一个前端（Grafana）是很有吸引力的。然而，这件事并没有你想的那么顺滑。

每个 *Panel*（Grafana 仪表盘中的一个单独可视化）底下都有一条查询，定义了要被可视化的数据集。而由于 InfluxDB 和 Prometheus 使用不同的查询语言，要迁移现有仪表盘，就必须把这些查询翻译过去。

差别有多大？我们看一条查询在两种语言里的写法：

**PromQL：**

```
max_over_time(disk_used_percent{host=~\"$host\",path=~\"$paths\"}[$__interval]
```

**InfluxQL：**

```
SELECT "used_percent" FROM "disk" WHERE ($timeFilter AND "host"=~$host$ AND "path"=~$paths$) GROUP BY time($_interval),"host","path"
```

可以看到，PromQL 是函数式语法的单一字符串，而 InfluxQL 是类 SQL 的声明式语法。这两个例子也演示了变量的用法（带 `$` 符号的那些）。后面讲转换如何工作时，我们还会回到这个例子。

我们看到这种需求在不断增长，于是决定把 Grafana 仪表盘从 InfluxQL 到 PromQL 的迁移过程自动化，以帮助我们的用户和更广泛的社区。新的开源 influxql-to-promql-converter 工具由此诞生。Grafana 仪表盘可以导出为 JSON 文件，而这个 JSON 可以被程序自动改写，完成转换，产出一个可以导入开源 Grafana 或任何兼容服务的新 JSON。本文将介绍这个工具如何工作，以及如何开始使用。

> 💡 **译注**：为什么选「改 JSON」这条路，而不是写个插件在 Grafana 里实时翻译查询？因为迁移往往发生在割接那一刻：数据源要换、历史仪表盘要保留、团队不想重画几十个 panel。把仪表盘当作「可以离线编译的产物」，转换就变成一次批处理，可以反复跑、可以 review diff、也可以先转到测试 Grafana 里验证再上线——这是运维视角的稳妥做法，代价是必须正确处理 JSON 模型里的所有边角字段。

注意：这个项目基于 [Aiven.io](https://aiven.io/) 的 Markus Stenberg 和 Rauli Ikonen 开发的一个开源[库](https://github.com/aiven/influxql-to-m3-dashboard-converter)。

## Grafana 仪表盘里的 InfluxQL 与 PromQL

Grafana 的仪表盘 JSON 模型让编辑和修改变得很容易。仪表盘转换过程会处理以下字段：

- **Templating** —— 这个字段包含模板变量数组，以及它们已保存的值和其他元数据。
- **Panels** —— 这个字段包含数据源查询、图表类型、别名等。具体来说，我们要处理的是 **target** 字段，它里面装着源查询。

关于仪表盘 JSON 模型的更多信息，可以看项目[文档](https://grafana.com/docs/grafana/latest/dashboards/json-model/)。

仪表盘转换的核心在于转换查询。在 PromQL 里，查询是每个 panel 的 "targets" 元素中的单一字符串；而在 InfluxQL 里，它是多个以 JSON 格式表示查询各组成部分（如 "select"、"groupBy" 和 "measurement"）的对象，同样位于每个 panel 的 "targets" 元素中。工具需要从这些分散的元素里重建出 InfluxQL 查询，再把它转成 PromQL。我们看一个例子：

**基于 PromQL 的 Grafana panel targets 示例：**

```
{
  "expr": "avg_over_time(JVM_HeapMemoryUsage_used{Environment=\"Prod\",host=~\"$host\"}[$__interval]) ",
  "format": "time_series",
  "instant": false,
  "intervalFactor": 1,
  "legendFormat": "{{ jolokia_name }} p1003",
  "refId": "A"
}
```

**基于 InfluxQL 的 Grafana panel targets 示例：**

```
{
  "alias": "$tag_host",
  "dsType": "influxdb",
  "groupBy": [
    {
      "params": [
        "$_interval"
      ],
      "type": "time"
    },
    {
      "params": [
        "host"
      ],
      "type": "tag"
    },
    {
      "params": [
        "null"
      ],
      "type": "fill"
    }
  ],
  "measurement": "mem",
  "orderByTime": "ASC",
  "policy": "15d",
  "refId": "A",
  "resultFormat": "time_series",
  "select": [
    [
      {
        "params": [
          "used"
        ],
        "type": "field"
      },
      {
        "params": [],
        "type": "max"
      }
    ]
  ],
  "tags": [
    {
      "key": "host",
      "operator": "=~",
      "value": "/^$host$/"
    }
  ]
}
```

现在我们已经理解了仪表盘 JSON 的结构，接下来看如何转换它。

## 把 Grafana 仪表盘从 InfluxQL 转成 PromQL

这个工具大量使用正则捕获组来解析 InfluxQL 字符串、抽取相关元素，再用这些元素拼出等价的 PromQL 字符串。

转换过程分两步：

1. 转换仪表盘的 "templating" 元素。
2. 构造 InfluxQL 查询字符串，并将其转换为 PromQL。

我们来看每一步具体怎么做：

### 1. 转换 templating

Templating 是 Grafana 非常重要的一个特性，它通过定义变量（以及其他特性）让仪表盘更具交互性与动态性。主要的转换发生在 "query" 元素上，它定义了所定义变量的 key 与 value。

我们看一个 InfluxQL 仪表盘里的 templating 查询示例：

```
"SHOW TAG VALUES FROM "disk" WITH KEY = "host\""
```

工具从查询里抽出 *key* 和 *tag*（在我们的例子里是 `disk` 和 `host`），并构造出等价的 PromQL templating 查询：

```
"label_values(disk,host)"
```

### 2. 转换查询与 targets

每个 panel 的 target 元素包含数据库查询，以及影响查询结果在仪表盘上呈现方式的其他字段。

我们再看一次前面那个示例查询：

**InfluxQL：**

```
SELECT "used_percent" FROM "disk" WHERE ($timeFilter AND "host"=~$host$ AND "path"=~$paths$) GROUP BY time($_interval),"host","path"
```

**PromQL：**

```
max_over_time(disk_used_percent{host=~\"$host\",path=~\"$paths\"}[$__interval]
```

工具在解析 InfluxQL 查询、构造等价 PromQL 时会处理几个元素：

**指标名与序列名**。在我们的例子里，抽取 `disk` 和 `used_percent`，拼成 PromQL 中完整的指标名 `disk_used_percent`。

**Label 及其取值**。在我们的例子里，抽取 `("host", ^$host$), ("path", ^$paths$)`，构造出对应的 PromQL：`(host, “$host”) , (path, “$paths”)`。

**聚合（Aggregations）**。在 InfluxQL 里，主要聚合出现在 SELECT 语句之后。我们最初的例子没有用聚合，所以看一个新的带聚合的例子，以及它等价的 PromQL：

InfluxQL：

```
SELECT non_negative_derivative("ClientRequest.Read.Latency_Count", $interval) FROM "cassandra" WHERE ($timeFilter AND "host"=~$host$) GROUP BY time($__interval)
```

PromQL：

```
rate(cassandra_ClientRequest_Read_Latency_Count{host=~\"$host\"}[$__rate_interval])
```

这个 InfluxQL 查询里含有 `non_negative_deravative` 聚合。工具用一张预定义的 InfluxQL 聚合到 PromQL 等价的映射表来完成映射。在我们的例子里，`non_negative_deravative` 会被转成 PromQL 的 `rate` 聚合函数。如果映射表里找不到匹配，就默认用 `avg`。

这里只列出了工具中这套精细查询转换逻辑的一部分。我们还没有覆盖 InfluxQL 中的 `GROUP BY` 语句（它可以包含 fill 或时间间隔）以及聚合等元素，工具也会仔细拆解它们。

工具还能识别查询中是否含有子查询，如果含有，每个子查询都会按上面同样的逻辑处理。在 InfluxQL 里，子查询看起来大概是这样的：

`SELECT “used percent” FROM (SELECT “used percent” ..)`

查询转换完成后，工具会把新查询包进 PromQL 仪表盘新 JSON 的一个 `target` 对象里。

需要强调的是，InfluxQL 在命名和语法（比如 templating 语法）上非常灵活，因此会出现转换不生效的情况。我们在持续改进转换算法，也欢迎社区的反馈与贡献，帮助我们把它做得更好。

把上面这些步骤串起来，单条查询的转换就是一条固定的链路：

{{< figure src="/images/posts/cncf/333-open-source-metrics-monitoring-with-prometheus-influxdb-and-grafana/02-query-conversion.svg"
    caption="单条查询的转换步骤：先把离散的 JSON 字段重新拼成一条 InfluxQL，再用正则捕获组抽出指标名、label 和聚合，最后按映射表拼成 PromQL 表达式。" >}}

## 导入、处理、导出仪表盘的可插拔方案

为了让脚本不仅对开发者可用、也能服务更广泛的用户，我们需要在它周围加上一些额外组件，把它变成一个具备可配置导入、处理与导出能力的运维工具。

我们按模块化的数据流水线架构来构建这个工具，思路类似 [OpenTelemetry](https://logz.io/learn/opentelemetry-guide/) 和 [Telegraf](https://logz.io/blog/metricbeat-vs-telegraf/) 等项目采用的做法。这种方式带来了模块化、可扩展性和可维护性，同时也提供了运维上的灵活度，并让运行结果以终端用户可读的格式呈现。

整套工具的三段式结构如下：

{{< figure src="/images/posts/cncf/333-open-source-metrics-monitoring-with-prometheus-influxdb-and-grafana/01-pipeline.svg"
    caption="转换工具的处理流水线：importer 取回仪表盘 JSON，processor 改写指标名，exporter 把结果推到目标 Grafana 或本地目录；三段都可替换、可单独配置。" >}}

### 示例配置

我们来看一个示例：从互联网上的 Grafana 仓库导入一个 InfluxQL 仪表盘，转换它，并把产出的仪表盘 JSON 导出到一个远端目标——在我们的例子里是 Logz.io 的[基础设施监控服务](https://logz.io/platform/infrastructure-monitoring/)。示例源码可以在 GitHub 仓库的 examples 目录里找到，里面还有一个使用本地自建 Prometheus 与 Grafana 实例的类似示例，方便你不想走托管服务而是在本地跑。

我们将用下面这个仪表盘 JSON 作为示例。

克隆仓库：

```
Git clone https://github.com/logzio/influxql-to-m3-dashboard-converter.git
```

### 第 1 步：配置导入、处理器与导出

在我们的场景里，希望 InfluxQL 仪表盘从 Grafana 取出来、经过转换，并用可用的处理器做处理以获得对指标命名变化的最高覆盖率，然后导出到我们的 Logz.io 账号。接下来的步骤会展示如何编辑 config.yaml 配置文件来完成设置。

**InfluxQL 源仪表盘导入配置**

我们先定义想要的数据源和日志级别：

```
log_level: DEBUG
datasource: Prod Env metrics
```

接着定义 importer，从我们的 Grafana 实例抽取仪表盘：

```
importer:
 grafana:
   endpoint: https://myusername.grafana.net
   api_token: <<grafana_api_token - redacted>>
```

Grafana API token 可以在 Settings 里的 API Keys 窗口中创建。

除了 Grafana API 端点，工具目前也支持从本地目录导入。

#### 指标名处理器的配置项

接下来添加处理器的配置。处理器是一个非常强大的组件，可以在 InfluxQL 与 PromQL 使用不同命名体系时转换指标名。转换既可以显式写在处理器配置里，也可以自动推断：查询我们时序数据库中已有的指标（使用标准 Prometheus API），再与导入仪表盘里的指标做比对。自动匹配可以通过检查指标名的各种排列组合来完成，也可以使用统计匹配算法。

在我们的例子里，将使用 `replace_metrics_names` 处理器，把已有仪表盘的指标与传入仪表盘的指标做比对，用高统计匹配度替换指标（以克服不同采集器带来的命名差异），并用排列组合匹配替换命名相近的指标。

我们将使用 Logz.io 作为托管的、与 Prometheus 和 Grafana 兼容的实例。如果你还没有账号，可以[在这里](https://logz.io/freetrial/)获取一个免费账号。

也可以通过相应配置 endpoint 与 header，使用其他托管或自建的 Prometheus 与 Grafana 实例。

```
processor:
 find_metrics_names:
   metrics_db_endpoint: https://api.logz.io/v1/metrics/prometheus/api/v1
   metrics_db_header:
     key: X-API-TOKEN
     value: <<logzio_prometheus_api-token - redacted>>
   replace_strategy:
     strategies: ['statistic_combination' , 'permutation']
     min_match_percent: 95
     min_filter_percent: 92
```

注意，Logz.io 的 Prometheus API token 也可以通过支持聊天提供。

#### 产出 PromQL 仪表盘的导出配置

配置的最后一部分，我们添加导出目标。目前工具支持 Grafana API 端点或本地目录。在这个例子里，我们把转换后的仪表盘导出到本地目录，同时也导出到我们的 Logz.io 账号：

```
exporter:
 grafana:
   endpoint: https://api.logz.io/v1/grafana/api
   auth_header:
     key: X-API-TOKEN
     value: <<logzio_grafana_api_token - redacted>>
 folder:
   path: "disk_test_promql"
```

注意，Logz.io 的 Grafana API token 可以在 Logz.io 应用里导航到 Settings，再到 API Tokens 标签页下的 Manage Tokens 区域获取。

### 第 2 步：运行转换器

安装依赖，并用更新后的配置运行转换器。

```
pip install -r requirements.txt && python3 main.py
```

### 第 3 步：查看产出的 Grafana 仪表盘

现在该检视转换后的仪表盘了。我们在 Logz.io 账号里打开它：

## 小结

Prometheus 是当今领先的指标监控工具，很多人都想转过来用，但他们在现有仪表盘上投入的积累让他们卡住了。

这个新的开源 [influxql-to-promql-converter](https://github.com/logzio/influxql-to-promql-converter) 工具提供了一种轻量、可插拔的方式：从各种来源（本地或远端）导入 Grafana 仪表盘，自动把指标名和查询从 InfluxQL 转成 PromQL，再把产出的仪表盘导出到你选定的 Grafana 兼容目标。

试用这个工具并在 GitHub 仓库里分享你的反馈，更好的是参与进来帮我们把它做得更好。关于把仪表盘导入 Logz.io，可以在[这里](https://docs.logz.io/user-guide/infrastructure-monitoring/prometheus-importing-dashbds.html)找到详细说明。

想进一步了解哪些指标最值得监控、以及用哪种可视化最合适，可以观看网络研讨会 [First Steps to Building the Ultimate Monitoring Dashboards in Logz.io](https://logz.io/blog/build-monitoring-dashboards-first-steps/)，我们在其中深入探讨了如何用 [Logz.io](http://logz.io/) 的 [Open 360 平台](https://logz.io/platform/) 把云基础设施监控数据可视化做到你想要的程度。

---

## 总结

- **仪表盘迁移的瓶颈是查询语言，不是前端**：Grafana 不变、底下换库听起来平滑，但每个 panel 的查询都得重写，这是必须自动化的那部分工作。
- **以 JSON 为转换载体是这套方案最关键的选择**：离线批处理意味着可反复执行、可 diff、可先在测试实例验证，比在 Grafana 里做实时翻译更符合割接场景。
- **转换精度取决于映射表的覆盖度**：聚合函数靠预定义映射（`non_negative_derivative` → `rate`），找不到就退化成 `avg`——这类静默兜底在迁移后必须人工抽查，否则图表只会「看起来正常」。
- **指标名对齐往往比查询语法更难**：不同采集器的命名不同，`statistic_combination` + `permutation` 两级匹配（阈值 95% / 92%）是把这一步自动化的现实手段。
- **可插拔的 importer/processor/exporter 让它不只是开发者脚本**：Grafana API 与本地目录都支持，意味着可以在 CI 里跑、也可以给非开发者用。
- **明确承认不覆盖所有情况**：InfluxQL 的命名和 templating 语法过于灵活，转换失败是预期内的，工具的价值在于把 80% 的机械劳动消掉，剩下的仍需人工确认。
