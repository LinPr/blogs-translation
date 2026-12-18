# 用 Grafana Cloud 监控运行 Bitcoin 节点的 Umbrel 服务器

> 原文标题：How to monitor an Umbrel server running a Bitcoin node with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-monitor-an-umbrel-server-running-a-bitcoin-node-with-grafana-cloud/
> 发布日期：2022-05-26

---

## 核心要点

- 整套方案不依赖任何 exporter：一段几十行的 Python 脚本直接读 Umbrel 的三份状态 JSON，把 `memory`、`storage`、`temperature` 三个值拼成 Graphite 的批量写入格式。
- 数据经 HTTP POST 发到 Grafana Cloud 的 Graphite 后端 `/graphite/metrics`，用 Grafana Cloud 的 Bearer token 鉴权，不需要在本地跑 Prometheus 或 Agent。
- 采集频率由 cron 决定，示例里是每 10 分钟一次，脚本内的 `interval` 也写成 600 秒，两者必须对齐，否则 Graphite 会按错误的步长解释样本。
- 三个指标名分别是 `umbrel.memory`、`umbrel.storage`、`umbrel.temperature`，都是扁平命名，在 Graphite 里用点号分层就是天然的路径。
- 效果用一个现成仪表盘就能看：Grafana.com 上的 dashboard 16304（Umbrel Bitcoin full node），展示温度、存储、内存三条曲线。

## 导读

这是一篇动手教程，目标很具体：让你家客厅里那台跑 Bitcoin 全节点的 Umbrel 服务器「挂了能第一时间知道」。作者没有引入 Prometheus、node_exporter 或者 Grafana Agent，而是用一个 cron 定时执行的 Python 脚本，把 Umbrel 自己写好的状态文件读出来，直接推进 Grafana Cloud 的 Graphite 后端。文章的大部分篇幅是步骤和代码，值得留意的是两件事：一是 Graphite 的批量写入格式长什么样，二是 `interval`、cron 周期、面板步长这三者之间的对齐关系——搞错了曲线就会变形。

---

世界上大多数人熟悉法定纸币——也就是法币——以及如何通过银行网站、ATM 或手机 App 获取它。「数字货币」或加密货币（比如 Bitcoin）的概念相对来说还很新。它与法币的一个区别在于：它的计算基础设施分布在一个无需信任的点对点网络中，网络由企业和普通个人运行的服务器节点共同组成。

加密货​​币与法币有一个重大共同需求：支撑其网络的服务器必须安全、可靠、始终保持更新，这样交易才能在任何时刻发生。

Bitcoin 爱好者中流行的一个工具是 [Umbrel](https://github.com/getumbrel/umbrel)，它是一台可以在家里运行的个人服务器，让用户跑自己的节点。借助 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)、Graphite 和 Python，你可以监控 Umbrel 服务器的存储、内存和温度指标，让你的节点始终在线、随时可以处理交易。

下面我就来一步步演示怎么做，不过先聊几句 Bitcoin 的基础知识。

## 关于「钱」这件事

一百年前，人们通常当面用硬币或纸币完成一次交换；今天，转账大多在电脑上以电子方式完成。过去十年里，虚拟交换变得更加普遍，数字货币越来越被定义为「由去中心化计算机网络审计加密货币供应量与交易」。

当一个人通过数字方式使用传统法币时，他必须信任并使用某家私有银行的服务器。在这些传统场景中，银行部署自己的计算机来记录所有客户账户余额和交易。归根结底，客户接触不到背后的服务器。

而在数字货币中，每个网络服务器节点都是平等的参与者，可以验证网络上任何活动的参与情况，并且运行单个节点的负担很轻。一个 Bitcoin 节点可以在普通消费级硬件上正常运行，比如个人笔记本或 Raspberry Pi。

现在进入搭建环节……

## 把 Umbrel 接入 Grafana Cloud

以下步骤假设你在一台运行 Debian 的 Raspberry Pi 4 上运行 Umbrel 服务器。

读完本教程，你应该能够把 Umbrel 的内存、存储和温度指标发送到 [Grafana Cloud 的 Graphite](https://grafana.com/oss/graphite/?pg=blog&plcmt=body-txt) 指标后端。

下图是整个过程的数据流向：

![Umbrel 指标路径：cron 每 10 分钟触发一次 Python 脚本，脚本读取本地状态文件后把三个指标 POST 到 Grafana Cloud 的 Graphite 后端，再由 Explore 或预置仪表盘查询。](/images/posts/grafana/933-how-to-monitor-an-umbrel-server-running-a-bitcoin-node-with-grafana-cloud/01-metrics-path.svg)

### 操作步骤

**Step 1：** SSH 登录你的 Umbrel 服务器，进入它的文件系统：

`ssh umbrel@<lan-ip-of-your-umbrel-server>`

**Step 2：** 为 Grafana 监控脚本新建一个目录：

`mkdir grafana`

**Step 3：** 进入这个新目录：

`cd grafana`

**Step 4：** 新建一个 Python 文件，用来抓取节点的指标：

`touch umbrel-metrics.py`

**Step 5：** 安装编辑和运行该 Python 脚本所需的依赖：

`sudo apt install vim`

`sudo apt-get install python-requests`

`sudo apt-get install python-json`

**Step 6：** 把下面的脚本复制粘贴进该 Python 文件：

`vim umbrel-metrics.py`

```
# Import necessary libraries
import requests
import json
import time

# Initialize metric variables
int_metric_timestamp_seconds = int(time.time())
int_metric_interval_seconds = 600
float_metric_memory_value = 0
float_metric_storage_value = 0
float_metric_temperature_value = 0

# Read metric values
with open('/home/umbrel/umbrel/statuses/memory-status.json') as status:
    json_status = json.load(status)
    int_metric_memory_value = float(json_status['used'])

with open('/home/umbrel/umbrel/statuses/storage-status.json') as status:
    json_status = json.load(status)
    int_metric_storage_value = float(json_status['used'])

with open('/home/umbrel/umbrel/statuses/temperature-status.json') as status:
    int_metric_temperature_value = float(status.read().rstrip())

# Prep metric data
array_metrics = [['umbrel.memory',int_metric_memory_value],
                 ['umbrel.storage',int_metric_storage_value],
                 ['umbrel.temperature',int_metric_temperature_value]]
array_request_data = []

for metric in array_metrics:
  metric_data = {
     "name": metric[0],
     "interval": int_metric_interval_seconds,
     "value": metric[1],
     "time": int_metric_timestamp_seconds
  }
  array_request_data.append(metric_data)

json_request_data = json.dumps(array_request_data)
string_request_data = str(json_request_data)

# Emit HTTP POST request to Grafana Cloud
request_headers = {
  'Content-Type': 'application/json',
  'Authorization': 'Bearer :'
}

string_request_url = '/graphite/metrics'

try:
  response = requests.post(string_request_url,
                           headers = request_headers,
                           data = string_request_data)
  response.raise_for_status()
except requests.exceptions.HTTPError as error:
  print(error)
```

在运行脚本之前，务必替换 Grafana Cloud Graphite 指标端点以及 header 里的 Authorization 值。

这个脚本会从你的 Umbrel 服务器取出最新的内存、存储和温度值，并把数据发送到 Grafana Cloud 托管的 Graphite 服务。

**Step 7：** 编辑 Raspberry Pi 的 crontab 配置，每 10 分钟向 Grafana Cloud 发送一次指标：

`vim crontab -e`

`\*/10 \* \* \* * cd /home/umbrel/grafana && python umbrel-metrics.py`

**Step 8：** 用你的 Grafana Cloud 实例探索 Umbrel 服务器的指标。点击 Explore 图标，或在浏览器中访问 `/explore` 路径进入 Explore 页面。

下面是一个[仪表盘](https://grafana.com/grafana/dashboards/16304?pg=blog&plcmt=body-txt)示例，展示了温度、存储和内存指标。

就这样！你还可以更进一步：创建自定义仪表盘、增加新的指标或告警、邀请亲友一起看服务器的活动，等等。玩得开心！

> 💡 **译注**：这里没有用 Prometheus 或 Grafana Agent，是因为 Umbrel 本身就定期把状态写成 JSON 文件，而 Graphite 的写入协议极简——一个 POST 带上 `name`/`value`/`time`/`interval` 就能落库。注意脚本里的 `interval: 600` 与 crontab 的 `*/10` 是同一个 600 秒：Graphite 用 `interval` 来判断样本之间的空隙该怎么解释，两者不一致会让曲线在聚合时出现锯齿或空洞。另外 `time` 字段是字符串化的整数时间戳，这也是 Graphite 的怪癖之一。（原文脚本中的 `string_request_url` 只写了路径，实际运行时需要补上你自己的 Graphite 写入端点。）

*Grafana Cloud 是上手指标、日志、traces 和仪表盘最省事的方式。我们提供慷慨的永久免费额度，以及适配各种场景的套餐。[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

## 总结

- **这套方案的本质是「文件 → 脚本 → HTTP」。** 没有 agent、没有服务发现、没有抓取配置，只有一个 cron 任务和一段几十行的 Python 脚本，因此很适合家用单机；但也意味着它没有重试、没有本地缓冲，脚本失败一次就丢一个数据点。
- **Graphite 的写入格式值得记住。** 一次 POST 发送的是一个数组，每个元素是 `{name, interval, value, time}`，指标名用点号分层（`umbrel.memory`），这就是为什么后面能用 `umbrel.*` 一次查出全部指标。
- **三个数值的时间对齐要对。** `interval=600` 必须和 cron 的 10 分钟一致，`time` 用当前 Unix 秒；步长不匹配是 Graphite 绘图出现锯齿、空洞最常见的原因。
- **凭据要自己填。** 脚本里的 `string_request_url` 只是路径占位，`Authorization: Bearer :` 也是占位，运行前必须换成你 Grafana Cloud 实例的 Graphite 写入端点和 token，否则请求会直接 4xx。
- **它监控的是「节点还活着」。** 内存、存储、温度这三项对应家用硬件最典型的三种故障诱因：磁盘写满导致 Bitcoin Core 停摆、内存不足触发 OOM、散热不良触发降频。要监控 Bitcoin 节点自身的同步状态，还得另外接它的 RPC 或指标端点。

一句话概括：用最小的组件数，把一台家用服务器的「体温、饭量、余量」搬上 Grafana Cloud，这活儿一个 cron 加一段 Python 就够了。
