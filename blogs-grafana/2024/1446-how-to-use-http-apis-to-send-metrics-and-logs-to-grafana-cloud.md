# 如何用 HTTP API 向 Grafana Cloud 发送指标与日志

> 原文标题：How to use HTTP APIs to send metrics and logs to Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-use-http-apis-to-send-metrics-and-logs-to-grafana-cloud/
> 发布日期：2024-03-22

---


## 核心要点

- %3Aquality(90)%2F&w=3840&q=75)
- Grafana Cloud 提供了一个健壮的方案：用 agent（例如 Grafana Agent）采集指标与日志来监控你的应用
- 在这些场景中，开发者常常需要传统拉取式（pull-based）监控工具的替代方案，尤其是在基础设施短暂存在的环境里
- 通过 HTTP API 直接发送指标与日志并不只是传统 agent 的替代选项；在许多特定场景里，它往往是一种战略性的选择
- 理解何时以及为何使用这种方法，可以显著提升监控效率与系统性能

## 导读

把监控与日志集成进你的应用栈，对维持性能、增强安全性与简化故障排查至关重要。[Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-use-http-apis-to-send-metrics-and-logs-to-grafana-cloud&plcmt=in-text) 提供了一个健壮的方案：用 agent（例如 [Grafana Agent](https://grafana.com/solutions/grafana-agent/monitor/?pg=how-to-use-http-apis-to-send-metrics-and-logs-to-grafana-cloud&plcmt=in-text)）采集指标与日志来监控你的应用。但在很多环境里这并不可行。（全文分 5 个小节展开。）

---

在这些场景中，开发者常常需要传统**拉取式**（pull-based）监控工具的替代方案，尤其是在基础设施短暂存在的环境里。例如在 serverless 架构中，计算资源只是临时可用，被拉取时可能已经不存在了。同理，批处理任务可能只运行很短一段时间，拉取式工具就可能错过抓取指标的时间窗口。

这个问题的解法是把指标与日志**直接推送**到 Grafana Cloud，这样开发者就能实时洞察应用性能，而无需操心目标系统可用性带来的限制。

在本指南中，我们将展示开发者 —— 特别是那些做 serverless 架构、IoT 系统或管理批处理任务的人 —— 如何用 [HTTP API](https://grafana.com/docs/grafana/latest/developers/http_api/?pg=how-to-use-http-apis-to-send-metrics-and-logs-to-grafana-cloud&plcmt=in-text)把指标与日志直接发送到 Grafana Cloud。

## 什么时候该用 HTTP API 发送指标与日志？

通过 HTTP API 直接发送指标与日志并不只是传统 agent 的替代选项；在许多特定场景里，它往往是一种战略性的选择。理解何时以及为何使用这种方法，可以显著提升监控效率与系统性能。以下是几种用 HTTP API 发送数据格外有优势的情形。

### 1. 批处理任务

HTTP API 提供了推送式（push-based）方案，能在任务完成时立即传输指标与日志。它绕过了抓取间隔的限制，确保不会因为时序问题或批处理任务生命周期过短而错过有价值的洞察。

### 2. Serverless 环境

通过 HTTP API 发送数据能确保 serverless 函数的每次调用都被捕获。这种推送式方法与 serverless 模型相契合，让你无需依赖那些与 serverless 环境不兼容的外部 collector 或 agent，就能获得对每次执行的可见性。

### 3. IoT 设备

通过 HTTP API 直接把数据传到云端，免去了本地数据聚合或处理的需要，简化了从远程位置采集数据的流程。对于无法安装传统 Grafana Agent 的设备，这是确保数据持续、可靠流动的有效方案。

### 4. CI/CD 工作流

HTTP API 可以直接集成进 CI/CD 工作流，提供一种从每次构建或部署推送性能指标与日志的机制。这种做法让监控成为开发 pipeline 的内在部分，捕获那些拉取式监控方案本来无法获取的数据。

## 用 HTTP API 发送指标

要向 Grafana Cloud 发送指标，先获取 Grafana Cloud Metrics 所需的凭据。你可以在 Cloud Portal 里找到这些信息。

%3Aquality(90)%2F&w=3840&q=75)

点开 **Details**，你应该就能看到你的 Metrics User ID 与 Metrics URL。

%3Aquality(90)%2F&w=3840&q=75)

接下来，根据你在 Grafana Cloud portal 中的 Prometheus 卡片信息调整 endpoint URL。通用做法是把 endpoint 里的 `prometheus` 替换为 `influx`，并相应调整路径。

> **示例：**
>
> 原始：`https://prometheus-prod-03-prod-us-central-0.grafana.net/api/prom/push`
>
> 修改后：`https://influx-prod-03-prod-us-central-0.grafana.net/api/v1/push/influx/write`

关于用 Influx Telegraf 把指标推送到 Grafana Cloud 的更多信息，请参考[这份文档](https://grafana.com/docs/grafana-cloud/send-data/metrics/metrics-influxdb/push-from-telegraf/?pg=how-to-use-http-apis-to-send-metrics-and-logs-to-grafana-cloud&plcmt=in-text)。

为简化流程，我们来看看在几种适合本文所述用例的流行编程语言里怎么做。

### Curl


```
curl -X  POST -H  "Authorization: Bearer <METRICS_USERID>:<API_KEY>" -H  "Content-Type: text/plain" "" -d "test,bar_label=abc,source=grafana_cloud_docs metric=35.2"
```

*注意：把 `<API_KEY>` 换成你的 Cloud Access Token 密钥；把 `<METRICS_USERID>` 换成你 Grafana Cloud Metrics 实例的 user ID；把 `<URL>` 换成你修改后的 metrics endpoint。*

### Python


```
import requests

response = requests.post('<URL>',
                         headers = {'Content-Type': 'text/plain'},
                         data = 'test,bar_label=abc,source=grafana_cloud_docs metric=35.2',
                         auth = ("<METRICS_USERID>", "<API_KEY>")
)
```

*注意：把 `<API_KEY>` 换成你的 Cloud Access Token；把 `<METRICS_USERID>` 换成你 Grafana Cloud Metrics 实例的 user ID；把 `<URL>` 换成你修改后的 metrics endpoint。*

### Go


```
package main
import (
    "fmt"
    "bytes"
    "net/http"
 )

 func main() {
   API_KEY := "<METRICS_USERID>:<API_KEY>"
   URL := ""
     BODY := "test,bar_label=abc,source=grafana_cloud_docs metric=35.2"
     var bearer = "Bearer " + API_KEY
   var byteStr = []byte(BODY)

     req, err := http.NewRequest("POST", URL, bytes.NewBuffer(byteStr))
     req.Header.Set("Content-Type", "text/plain")
     req.Header.Set("Authorization", bearer)
     client := &http.Client{}
     resp, err := client.Do(req)

     if err != nil {
         panic(err)
     }
     defer resp.Body.Close()

     fmt.Println("response Status:", resp.Status)
     fmt.Println("body", resp.Body)
 }
```

*注意：把 `<API_KEY>` 换成你的 Cloud Access Token；把 `<METRICS_USERID>` 换成你 Grafana Cloud Metrics 实例的 user ID；把 `<URL>` 换成你修改后的 metrics endpoint。*

## 用 HTTP API 发送日志

你可以用 Grafana Loki 的 HTTP API 向 [Grafana Cloud Logs](https://grafana.com/products/cloud/logs/?pg=how-to-use-http-apis-to-send-metrics-and-logs-to-grafana-cloud&plcmt=in-text) 发送日志。（Grafana Cloud Logs 由 Loki 驱动。）整个过程很直接，就是把表示日志条目的 JSON payload POST 过去。

要获取 Grafana Cloud Logs 所需的凭据，你可以在 Cloud Portal 里找到这些信息。

%3Aquality(90)%2F&w=3840&q=75)

### Curl


```
curl -X POST -H "Content-Type: application/json" -H "Authorization: Bearer <LOGS_USERID>:<API_KEY>" -d '{"streams": [{"stream": {"Language": "Curl", "source": "Shell"},"values": [["'"$(($(date +%s)*1000000000))"'", "This is my log line"]]}]}'
```

*注意：把 `<API_KEY>` 换成你的 Cloud Access Token；把 `<LOGS_USERID>` 换成你 Grafana Cloud Logs 实例的 user ID；把 `<URL>` 换成你的 logs endpoint。*

### Python


```
import requests
import time

logs = {"streams": [{"stream": {"Language": "Python", "source": "Code"}, "values": [[str(int(time.time()) * 1000000000), "This is my log line", ]]}]}

requests.post(url = "<URL>",
              auth=("<LOGS_USERID>", "<API_KEY>"),
              json=logs,
              headers={"Content-Type": "application/json"},
)
```

*注意：把 `<API_KEY>` 换成你的 Cloud Access Token；把 `<LOGS_USERID>` 换成你 Grafana Cloud Logs 实例的 user ID；把 `<URL>` 换成你的 logs endpoint。*

### Go


```
package main

import (
  "bytes"
  "net/http"
  "fmt"
  "strconv"
  "time"
)

func main() {
  logs := []byte(fmt.Sprintf("{"streams": [{"stream": {"Language": "Go", "source": "Code" }, "values": [["%s", "This is my log line"]]}]}", strconv.FormatInt(time.Now().UnixNano(), 10)))

  http.Post("https://<LOGS_USERID>:<API_KEY>@", "application/json", bytes.NewBuffer(logs))
}
```

*注意：把 `<API_KEY>` 换成你的 Cloud Access Token；把 `<LOGS_USERID>` 换成你 Grafana Cloud Logs 实例的 user ID；把 `<URL>` 换成你的 logs endpoint。*

### 日志库


```
npm i @miketako3/cloki
```

把 logger 加进你的应用，然后就开始把日志推送到 Grafana Cloud！


```
  import {Cloki} from '@miketako3/cloki'

  const logger = getLokiLogger({
    lokiHost: ,
    lokiUser: <LOGS_USERID>,
    lokiToken: "<API_KEY>"
  });

  await logger.info({message: "Hello World!"});

  await logger.error({message: "Hello World!", error: error});

  // with additional labels
  await logger.info({message: "Hello World!"}, {foo: "bar"});
```

*注意：把 `<API_KEY>` 换成你的 Cloud Access Token；把 `<LOGS_USERID>` 换成你 Grafana Cloud Logs 实例的 user ID；把 `<URL>` 换成你的 logs endpoint。*

## 什么情况下不该用这个方法？

虽然直接走 HTTP API 向 Grafana Cloud 发送指标与日志，为 serverless 架构、批处理任务与 IoT 环境提供了宝贵的灵活性，但它并不是万能方案。如果你的环境允许稳定部署 agent，或可以使用 Prometheus 的拉取式体系，那么这些传统工具可能提供更全面的监控方案 —— 它们能发挥更广的功能集与可扩展性，对于稳定、长期运行且可观测性需求复杂的系统也更高效。

## 下一步

想进一步推进你的监控与日志实践，可以探索在你 Grafana Cloud 实例里可用的 `HTTP Metrics` 或 `HTTP Logs` 连接。这些连接旨在通过更细致、更全面地呈现系统健康与性能，来强化你的可观测性策略。

用上这些连接，你就朝着实现完整可观测性迈出了重要一步 —— 而且是以一种不仅强大、对任何规模的团队也足够简单易上手的方式。它也会让这场对话继续下去，并为更有依据的决策与更顺畅的运维流程打下基础。

下图对比两种发送方式各自适合的场景：

```
   拉取式（Prometheus scrape / Agent）        推送式（HTTP API 直发）
 ┌───────────────────────────────────┐   ┌───────────────────────────────────┐
 │  Collector ──scrape──▶ 目标        │   │  应用/任务 ──POST──▶ Grafana Cloud │
 │       │                           │   │                                   │
 │       └──▶ remote write ──▶ Cloud │   │  无需采集侧组件                     │
 └───────────────────────────────────┘   └───────────────────────────────────┘
   前提：目标在抓取时刻「还活着」            前提：应用能发 HTTPS 请求
   优势：功能全、集中管理、可复用            优势：不受生命周期限制
   适合：长期稳定运行的服务                  适合：批处理 / serverless / IoT / CI

 决策线：
   目标长期存在？ ── 是 ──▶ 拉取式（更全面）
                 └─ 否 ──▶ 推送式（HTTP API）
```

关键不在于哪种「更先进」，而在于目标的生命周期是否允许被抓取。

> 💡 **译注**：几个实操要点。第一，metrics 这条路径实际用的是 **Influx line protocol**（把 `/api/prom/push` 换成 `/api/v1/push/influx/write`），不是 Prometheus remote write 的 protobuf 格式 —— 因此示例里的 body 是 `test,bar_label=abc,source=grafana_cloud_docs metric=35.2` 这种「measurement,tag=value field=value」的纯文本。第二，Loki 的推送 API 里时间戳单位是**纳秒**，所以示例都用 `time.time() * 1000000000`；写成秒会导致数据落到 1970 年或直接被拒。第三，Go 与 JS 的示例里有几处代码本身就不完整（例如 `URL := ""`、`lokiHost: ,`、`getLokiLogger` 未定义、`http.Post` 的 URL 是残缺的认证串），这是原文就如此，属于示意片段，不要直接复制运行。第四，凭据用的是 **Cloud Access Policy token**，user ID 与 token 以 `user:token` 的形式做 Basic/Bearer 认证。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- %3Aquality(90)%2F&w=3840&q=75)
- Grafana Cloud 提供了一个健壮的方案：用 agent（例如 Grafana Agent）采集指标与日志来监控你的应用
- 在这些场景中，开发者常常需要传统拉取式（pull-based）监控工具的替代方案，尤其是在基础设施短暂存在的环境里

**行文脉络**

- 什么时候该用 HTTP API 发送指标与日志？
- 用 HTTP API 发送指标
- 用 HTTP API 发送日志
- 什么情况下不该用这个方法？
- 下一步

*（本段由正文结构与核心要点自动整理。）*
