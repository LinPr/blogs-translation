# Grafana Cloud 中的 Prometheus native histogram：更精确、更易用、兼容性更好

> 原文标题：Prometheus native histograms in Grafana Cloud: More precise, easier to use, and better compatibility
> 原文链接：https://grafana.com/blog/prometheus-native-histograms-in-grafana-cloud-more-precise-easier-to-use-and-better-compatibility/
> 发布日期：2025-05-06

---


## 核心要点

- 而要拿到 90% 分位数，你必须写
- 要拿到 90% 分位数，你会写
- 可以看到，系统处理了大约 1000 个落在 0 到 0.005 秒（即 5ms）之间的响应
- native histogram于 2022 年引入 Prometheus，是一种旨在最终取代经典直方图的数据类型
- 换句话说，0 到 0.005 这个 bucket 的计数是 1000

## 导读

直方图（histogram）帮你监控并可视化关键指标的取值分布，例如服务的响应时间或请求大小。它们常被用来洞察数据模式、异常与趋势，是重要的可观测性工具。（全文分 4 个小节展开。）

---

我们希望确保你从可视化中获得最大价值，因此很高兴宣布 Grafana Cloud 中 Prometheus native histogram 进入 [public preview](https://grafana.com/docs/release-life-cycle/?pg=blog&plcmt=body-txt#public-preview)。（它们在 Grafana Mimir OSS 与 Grafana Enterprise Metrics 中也作为实验性特性提供。）相比经典 Prometheus 直方图，Prometheus native histogram（简称 native histogram）提供更高的分辨率与精度；插桩也更简单，而且你可以在查询中与 Grafana 里对它们做合并与运算。

此外，native histogram 还能与其它格式兼容，例如 OpenTelemetry exponential histogram 与 Datadog distribution。要讲的内容很多，我们逐一走一遍在 Grafana Cloud 中上手 Prometheus native histogram 需要知道的东西。

## Prometheus 直方图：native 与 classic

[native histogram](https://prometheus.io/docs/specs/native_histograms/)于 2022 年引入 Prometheus，是一种旨在最终取代经典直方图的数据类型。为说明它们在 Grafana 中可视化方式的差异，下图展示了一个真实应用响应时间的 heatmap 与 histogram——这是 native histogram 的效果。

![](https://grafana.com/media/blog/2025/05/native-histograms/native-histograms-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

再看同一个应用用经典直方图呈现的效果：

![](https://grafana.com/media/blog/2025/05/native-histograms/native-histograms-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 用例

native histogram 提供两种模式：一种是兼容模式，称为“带自定义 bucket 的 native histogram”（详见[未来开发](https://grafana.com/blog/2025/05/06/prometheus-native-histograms-in-grafana-cloud-more-precise-easier-to-use-and-better-compatibility/?pg=prometheus-native-histograms-in-grafana-cloud-more-precise-easier-to-use-and-better-compatibility&plcmt=in-text#future-development)一节），另一种是“带标准指数 bucket 的 native histogram”，也是本文的重点。

你可以在以下场景中使用带标准指数 bucket 的 native histogram：

- 你不确定取值分布是什么样，也不想花时间挑选 bucket。
- 你想抓住离群值与长尾分布取值。
- 你想对不同直方图指标做加减。
- 你想避免经典直方图由多条独立时间序列表示所导致的一致性（consistency）问题。

不过，相比经典直方图，使用 native histogram 也有一些取舍：

- 用某个阈值比较标准指数 bucket（例如在告警中）会包含近似——这与阈值未正好落在自定义 bucket 边界上的情况同理。
- 替换现有经典直方图时需要做迁移，包括改动插桩方式以及查询数据的方式。

为带标准指数 bucket 的 native histogram 做插桩时，产生的时间序列长这样：

```
request_duration_seconds{}
```

由于所有信息都在单条序列中，查询数据的方式与查询经典直方图不同。要拿到直方图整体计数的变化率，你会写这样的 PromQL 表达式：

```
histogram_count(sum(rate(request_duration_seconds[$__rate_interval])))
```

要拿到 90% 分位数，你会写：

```
histogram_quantile(0.9, sum(rate(request_duration_seconds[$__rate_interval])))
```

关于语法及与经典直方图的差异，详见我们的文档：[可视化 native histogram](https://grafana.com/docs/mimir/latest/visualize/native-histograms/?pg=blog&plcmt=body-txt)。你也可以[从经典直方图迁移](https://grafana.com/docs/mimir/latest/send/native-histograms/?pg=blog&plcmt=body-txt#migrate-from-classic-histograms)到 native histogram。

### 与经典直方图对比

作为对比，我们回到之前展示的经典直方图可视化：

![](https://grafana.com/media/blog/2025/05/native-histograms/native-histograms-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

可以看到，系统处理了大约 1000 个落在 0 到 0.005 秒（即 5ms）之间的响应。换句话说，0 到 0.005 这个 bucket 的计数是 1000。对经典直方图来说，bucket 边界必须在应用设计阶段就定义好，因此边界可能会按用例做定制。这个例子里，自定义 bucket 边界定义产生了这些时间序列：

```
request_duration_seconds_count{}
request_duration_seconds_sum{}
request_duration_seconds_bucket{le="0.005"}
request_duration_seconds_bucket{le="0.01"}
...
```

这些彼此独立的序列意味着：要拿到直方图整体计数的变化率，你可以写：

```
sum(rate(request_duration_seconds_count[$__rate_interval]))
```

而要拿到 90% 分位数，你必须写：

```
histogram_quantile(0.9, sum by (le) (rate(request_duration_seconds_bucket[$__rate_interval])))
```

## 在 Grafana Cloud 中上手 native histogram

有几种方式可以在 Grafana Cloud 中试用 native histogram。

如果你只是想在不引入太多依赖的情况下往 Grafana Cloud 发几条 native histogram，可以像下面这样 POST 一些 JSON 样本。或者，如果你熟悉 OpenTelemetry 或 Prometheus，可以直接跳到对应小节。

### POST JSON

你可以用任意 HTTP 测试工具（例如 curl）把 [OpenTelemetry exponential histogram](https://opentelemetry.io/docs/specs/otel/metrics/data-model/#exponentialhistogram)（它与带标准指数 bucket 的 native histogram 兼容）发送到 Grafana Cloud。本示例使用一个脚本，假定你运行在 Unix/Linux 上并已安装 Bash 与 curl。

要发送样本，你需要一些属于你 Grafana Cloud stack 的信息：

- 登录你的 Grafana 实例。（如果还没有，可以今天注册[永久免费账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。）
- 在左侧菜单进入 **Home** 页面。
- 页面中部有一个 **Account** 区块，点击右侧的 **Stacks**，这会带你进入 Grafana Cloud 门户。
- 在 **Overview** 区块中，选择或点击 **Launch** 打开一个 Grafana Cloud stack。
- 你也可以直接用账号登录 [grafana.com](https://grafana.com/?pg=prometheus-native-histograms-in-grafana-cloud-more-precise-easier-to-use-and-better-compatibility&plcmt=in-text) 到达这一步。
- 选中 stack 后，从 **OpenTelemetry** 磁贴点击 **Configure**。
- 记下 **OTLP Endpoint** 信息：URL、instance ID（只是数字）与 API token。
- 在运行所提供的脚本之前，把若干环境变量设为以下值：

```
export URL="https://..."
export INSTANCEID="..."
export APITOKEN="..."
```

脚本会创建名为 `blog_request_duration_seconds` 的指标。万一你已经有同名指标，可以通过设置 `PREFIX` 来改掉第一个单词。

```
export PREFIX="blog"
```

然后，把下面的脚本复制到名为 `generate.sh` 的文件中：

```
#!/usr/bin/env bash

if [[ "${INSTANCEID}" == "" ]]; then
   echo "INSTANCEID for you Grafana Cloud instance is not set"
   exit 1
fi

if [[ "${APITOKEN}" == "" ]]; then
   echo "APITOKEN is not set"
   exit 1
fi

if [[ "${URL}" == "" ]]; then
   echo "URL for the OTLP endpoint is not set"
   exit 1
fi

PREFIX=${PREFIX:-blog}
# Default to 10 minutes
TIMETRAVEL=${TIMETRAVEL:-600}
# Emulated scrape interval 15s
SCRAPE=15

GAUSS=("2" "3" "4" "5" "7" "9" "12" "15" "19" "24" "31" "38" "47" "57" "70" "85" "103" "123" "147" "174" "205" "241" "281" "327" "377" "433" "494" "561" "634" "712" "795" "884" "977" "1074" "1174" "1277" "1381" "1486" "1590" "1692" "1790" "1885" "1973" "2055" "2129" "2193" "2247" "2290" "2321" "2340" "2346" "2340" "2321" "2290" "2247" "2193" "2129" "2055" "1973" "1885" "1790" "1692" "1590" "1486" "1381" "1277" "1174" "1074" "977" "884" "795" "712" "634" "561" "494" "433" "377" "327" "281" "241" "205" "174" "147" "123" "103" "85" "70" "57" "47" "38" "31" "24" "19" "15" "12" "9" "7" "5" "4" "3")

steps=$((TIMETRAVEL/SCRAPE))
mins=$((TIMETRAVEL/60))
echo "Writing ${steps} histograms for the past ${mins} minutes at ${SCRAPE}s intervals"

timestampS=$(date +%s)
timestampNanoS=$(date +%N)
timestampS=$((timestampS-TIMETRAVEL))

values=("${GAUSS[@]}")
for i in $(seq 1 ${steps}) ; do
   echo "Step: ${i} of ${steps}"

   bucketCounts=""
   count=0
   first="true"

   for g in "${!GAUSS[@]}" ; do
       inc=$(($RANDOM%${GAUSS[$g]}))
       values[$g]=$((${values[$g]}+inc))
       count=$((count+${values[$g]}))
       if [[ "${first}" == "true" ]]; then
           first="false"
       else
           bucketCounts+=","
       fi
       bucketCounts+="${values[$g]}"
   done
   # echo "BucketCounts: ${bucketCounts}"
   # echo "Count: ${count}"

curl -f -X POST -H "Authorization: Bearer ${INSTANCEID}:${APITOKEN}" -H "Content-Type: application/json" -d @- "${URL}/v1/metrics" <<EOF
```

> 说明：原文在此处省略了脚本剩余部分（内联的 JSON payload 与收尾代码）。

### 计费

> 自 2025 年 5 月 1 日起，native histogram 的计费方式与常规时间序列不同，会影响 6 月到期的账单。一条 native histogram 序列会被计为多条活跃序列，数量等于活跃 bucket 数乘以 0.25。
>
> 例如，假设你有一个含 10 个 bucket 的经典直方图。它会被计为 12 条活跃序列，因为每个 bucket 都是独立的时间序列——即便该 bucket 的计数为零——此外总量 count 与 sum 还各是一条独立序列。
>
> 对 native histogram 而言，空 bucket（或“计数等于零”的 bucket）不计费，`sum` 与总量也不计费。例如，一个 native histogram 使用 40 个 bucket，会计为 40 * 0.25，即 10 条可计费活跃序列。这意味着同样的成本下你能获得更好的分辨率，也就是更高的性价比。
>
> 更多信息请参阅[理解 Grafana Cloud Metrics 账单](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/understand-your-invoice/metrics-invoice/?pg=prometheus-native-histograms-in-grafana-cloud-more-precise-easier-to-use-and-better-compatibility&plcmt=in-text)的文档。

## 未来开发

我们正在为 native histogram 开发一种新模式：“带自定义 bucket 的 native histogram”。用这种模式，你可以把经典直方图直接存入 native histogram，并保留你规定的精确 bucket 边界。

带自定义 bucket 的 native histogram 有以下好处：

- 带标准指数 bucket 与带自定义 bucket 的 native histogram 在查询中使用同一套语法。
- 两者都能避免经典直方图存于多条独立时间序列所导致的一致性问题。
- 你可以把 OpenTelemetry（显式）直方图转换成带自定义 bucket 的 native histogram，进一步提升与 OpenTelemetry 的兼容性。
- 使用带自定义 bucket 的 native histogram 不需要改动插桩，因此该特性对遗留应用同样可用。

唯一的不便可能是需要迁移那些使用现有经典直方图的查询与 dashboard。

鉴于这些好处，可以预期 native histogram 未来将完全取代经典直方图。

## 有问题或反馈？

欢迎通过支持工单或我们的社区渠道联系我们，例如 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=prometheus-native-histograms-in-grafana-cloud-more-precise-easier-to-use-and-better-compatibility&plcmt=in-text) 工作区中的 #mimir 频道。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*！*

---

下图示意经典直方图与 native histogram 在"一条指标对应几条时间序列"上的根本差异：

```
 经典直方图（classic）                        native histogram
 ┌────────────────────────────────┐      ┌────────────────────────────────┐
 │ request_duration_seconds_count │      │ request_duration_seconds{}     │
 │ request_duration_seconds_sum   │      │                                │
 │ ..._bucket{le="0.005"}         │      │  一条序列内含全部 bucket       │
 │ ..._bucket{le="0.01"}          │      │  （指数分桶，边界自动生成）    │
 │ ..._bucket{le="0.025"}         │      │                                │
 │ ..._bucket{le="0.05"}  ← N 条  │      │  查询用 histogram_count()      │
 │ （含计数为 0 的 bucket 也占一条）│     │  histogram_quantile()          │
 └────────────────────────────────┘      └────────────────────────────────┘
        │                                        │
        ▼                                        ▼
  计费 = N + 2 条活跃序列                 计费 = 活跃 bucket × 0.25
  边界写死在代码里                         边界由采集端自动决定
  计数/分位需 sum by (le)                  直接对单条序列运算

  一致性隐患：N 条序列各自独立采集，
  部分抓取失败就会得到自相矛盾的直方图
```

> 💡 **译注**：native histogram 最容易被忽略的好处是**一致性**。经典直方图的 `_count`、`_sum` 与每个 `_bucket` 是各自独立的序列，抓取时若某条失败或被 remote write 丢弃，就会出现"各 bucket 之和 ≠ count"的自相矛盾数据，`histogram_quantile` 便算出诡异结果。native histogram 把所有 bucket 打包进一条样本，从根本上消除了这类不一致。

> 💡 **译注**：计费那段值得算一遍。经典直方图 10 个 bucket = 12 条活跃序列（10 bucket + count + sum），且**空 bucket 也计费**；native histogram 40 个 bucket = 10 条可计费序列，且**空 bucket 不计费**。所以"从 10 个自定义 bucket 换成 40 个指数 bucket"这个动作，在成本不涨的情况下把分辨率提高了 4 倍——这就是文中说的"性价比"。

> 💡 **译注**：`$__rate_interval` 是 Grafana 内置变量，会按 panel 时间范围与抓取间隔自动挑一个合适的 rate 窗口（至少包含 4 个抓取点），避免手写 `rate(...[5m])` 在大时间范围下取点过少或过密。本文两种写法的对比也说明：native histogram 去掉了 `sum by (le)` 这一步，查询更短也更不容易写错。

---

## 总结

**关键结论**

- 而要拿到 90% 分位数，你必须写
- 要拿到 90% 分位数，你会写
- 可以看到，系统处理了大约 1000 个落在 0 到 0.005 秒（即 5ms）之间的响应

**行文脉络**

- Prometheus 直方图：native 与 classic
- 在 Grafana Cloud 中上手 native histogram
- 未来开发
- 有问题或反馈？

*（本段由正文结构与核心要点自动整理。）*
