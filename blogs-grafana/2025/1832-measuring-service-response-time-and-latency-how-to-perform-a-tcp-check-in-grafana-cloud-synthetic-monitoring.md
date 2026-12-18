# 测量服务响应时间与延迟：如何在 Grafana Cloud Synthetic Monitoring 中执行 TCP 检查

> 原文标题：Measuring service response time and latency: How to perform a TCP check in Grafana Cloud Synthetic Monitoring
> 原文链接：https://grafana.com/blog/measuring-service-response-time-and-latency-how-to-perform-a-tcp-check-in-grafana-cloud-synthetic-monitoring/
> 发布日期：2025-09-09

---


## 核心要点

- 这个例子里我们选 10 秒
- 请求类型选 TCP，请求目标填 smtp.gmail.com:587
- 查询（query）是 ^220 ([^ ]+) ESMTP (.+)$，响应（response）是 EHLO prober\r
- 这个例子里我们使用 per-check alert，把「最近五分钟内 10 次执行中有 2 次失败」设为触发告警的阈值
- 全局 TCP 验证，从世界各地提供关于连接成功率、响应时间与服务可用性的宝贵洞察

## 导读

这个例子里我们选 10 秒；请求类型选 TCP，请求目标填 smtp.gmail.com:587；查询（query）是 ^220 ([^ ]+) ESMTP (.+)$，响应（response）是 EHLO prober\r。全文分 3 个小节展开。

---

## 什么是 TCP 检查？

Grafana Cloud Synthetic Monitoring 让你能从遍布全球的[公有与私有 probe](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/public-probes/?pg=blog&plcmt=body-txt) 主动监控应用与服务的性能。它支持配置多种 *check*，包括 [ping check](https://grafana.com/blog/2025/02/27/how-to-perform-a-ping-check-with-grafana-cloud-synthetic-monitoring/?pg=measuring-service-response-time-and-latency-how-to-perform-a-tcp-check-in-grafana-cloud-synthetic-monitoring&plcmt=in-text)、[browser check](https://grafana.com/blog/2025/06/03/optimizing-the-end-user-experience-how-to-perform-a-browser-check-in-grafana-cloud-synthetic-monitoring/?pg=measuring-service-response-time-and-latency-how-to-perform-a-tcp-check-in-grafana-cloud-synthetic-monitoring&plcmt=in-text)、[scripted check](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/checks/k6/?pg=blog&plcmt=body-txt)、[DNS check](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/checks/dns/?pg=blog&plcmt=body-txt) 以及 TCP check。

TCP check 会连接指定 hostname、IP 地址与端口上的端点，验证服务器是否接受连接。与聚焦于 Web 服务的 HTTP check 不同，TCP check 工作在**传输层**，因此非常适合监控任何通过 TCP 通信的服务。TCP check 的主要好处包括：

- 实时监控，快速诊断网络连通性问题
- 安全性监控，检测异常的端口行为
- 全局 TCP 验证，从世界各地提供关于连接成功率、响应时间与服务可用性的宝贵洞察

## 设置你的第一个 TCP 检查

### 运行一次 TCP 检查

我们来走一遍 TCP check 的设置流程。这个过程包含几个关键的配置步骤。

#### 1. 创建一个 Grafana Cloud 账号

如果你还没有，注册一个[免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/?pg=blog&plcmt=body-txt)。

#### 2. 进入 Synthetic Monitoring

在 Grafana Cloud UI 中，前往 **Testing & synthetics**，访问用于性能测试与优化的工具。

#### 3. 选择 Synthetic Monitoring 并创建检查

接着点 **Synthetics**，选 **Create check**。把 **API Endpoint** 选为 check 类型。HTTP、Ping、DNS、TCP 与 Traceroute check 都在这里。

#### 4. 添加一个请求

接着，给一个 job 名。我们就用 **Example:TCP**。请求类型选 **TCP**，请求目标填 `smtp.gmail.com:587`。指定请求目标时，你还可以附带其它选项，例如 [TLS config](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/checks/tcp/?pg=blog&plcmt=body-txt#tls-config)。

#### 5. 设置超时

TCP check 加好后，点 **Add query/response** 按钮。查询（query）是 `^220 ([^ ]+) ESMTP (.+)$`，响应（response）是 `EHLO prober\r`。

我们还要指定这个 check 的最大执行时间。如果 check 运行时间超过这个时长，就会被标记为失败。这个例子里我们选 10 秒。

#### 6. 添加 label

**Label** 帮你组织和过滤 check。加一个 label，以后就更容易按环境或用例切分结果。这个例子里我们用 `env:test`。

#### 7. 选择 probe 位置

Grafana Cloud 提供 20 多个全球分布的 [probe 位置](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/public-probes/?pg=blog&plcmt=body-txt)。这个例子里我们选 **Calgary, Canada** 与 **Stockholm, Sweden**。我们建议选择最靠近你的用户或基础设施的位置，以便最好地反映他们的体验。

#### 8. 设置测试频率

决定你希望这个 TCP check 多久跑一次。我们选的是一分钟间隔，所以 check 每分钟执行一次。

#### 9. 创建告警

告警是 synthetic monitoring 的核心组成。当指标偏离预期性能时，告警是基于这些指标触发必要动作的最有效方式。这个例子里我们使用 [per-check alert](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/configure-alerts/configure-per-check-alerts/?pg=blog&plcmt=body-txt)，把「最近五分钟内 10 次执行中有 2 次失败」设为触发告警的阈值。

#### 10. 保存并运行检查

点 **Save** 启动这个 TCP check。Grafana Cloud 会根据你的配置开始执行。你也可以先点 **Test** 按钮，在保存前验证这个 check。

### 可视化检查结果

让 TCP check 跑上几个小时，就该看结果了。[Grafana Cloud Synthetic Monitoring](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/viewing-data/view-results/?pg=blog&plcmt=body-txt) 为每个 check 提供预配置的 dashboard，给出评估性能的关键洞察。在这个 dashboard 上，你会看到 uptime、reachability、平均延迟、SSL Chain Expiry 与频率等重要指标。

![一个 Grafana Cloud Synthetic Monitoring dashboard，展示随时间变化的错误率、可达性与延迟等网络性能指标。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x1364%2Fed29b35314%2Fexample-dashboard_tcp-checks.jpg&w=3840&q=75)

当你向下滚动这个 dashboard，会看到提供更深可见性的其它图表，包括**按 probe 位置划分的响应延迟**。所有数据与可视化都随测试持续运行实时更新，从而支持持续的性能监控与更快的问题发现。

## 小结

TCP check 能为你的非 HTTP 服务提供关于连通性与性能的额外可见性。借助 Grafana Cloud Synthetic Monitoring，你可以毫不费力地实施与管理 TCP check，确保最关键的后端服务的可靠性。

想进一步了解 Grafana Cloud 中的 Synthetic Monitoring，请参考我们的[技术文档](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/?pg=blog&plcmt=body-txt)。你也可以看看 [Grafana Play 上的这个 dashboard](https://grafana.com/grafana/dashboard/script/dashboardLoader.js?dashboardURL=https://grafana.com/api/dashboards/23693/revisions/1/download)，里面有示例 check。

若想超越 TCP check、理解真实用户如何体验你的应用，可以探索 [Grafana Cloud Frontend Observability](https://grafana.com/products/cloud/frontend-observability/?pg=blog&plcmt=body-txt)，这是一个 real user monitoring 服务，能提供关于性能、错误与用户旅程的实时、可执行的洞察。想了解更多，请参考[技术文档](https://grafana.com/docs/grafana-cloud/observe/frontend-observability/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是开始使用 synthetic monitoring 的最简单方式。我们有一个慷慨的免费套餐，包含每月 100k 次测试执行等等。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

下图示意一次 TCP check 从 probe 到结果可视化的完整链路：

```
  Probe 侧（任意地理位置）                       目标侧
  ┌──────────────────────────┐               ┌──────────────────────┐
  │ ① TCP 三次握手            │               │ smtp.gmail.com:587   │
  │    srcip:port ────────▶  │──── SYN ─────▶│                      │
  │                ◀── SYN/ACK ─              │  220 xxx ESMTP ...   │
  │                          │               │                      │
  │ ② 读到 banner 后匹配 query │               │                      │
  │    ^220 ([^ ]+) ESMTP    │               │  等待 EHLO           │
  │    (.+)$                  │               │                      │
  │                          │               │                      │
  │ ③ 发送 response           │── EHLO ──────▶│                      │
  │    EHLO prober\r          │               │                      │
  │                          │               │                      │
  │ ④ 判定成功/失败            │               │                      │
  │    超过 10s → failed      │               │                      │
  └──────────┬───────────────┘               └──────────────────────┘
             ▼
  每 1 分钟执行一次，结果上报
             ▼
  Grafana Cloud
  ┌──────────────────────────────────────────────────────────────┐
  │ 预配置 dashboard：uptime / reachability / 平均延迟 /           │
  │                    SSL Chain Expiry / 频率                    │
  │ 按 probe 位置拆分的响应延迟曲线                                  │
  │ 分位/趋势 → per-check alert：5 分钟内 10 次中 2 次失败即告警     │
  └──────────────────────────────────────────────────────────────┘
```

注意：**「连接能建立」和「服务能用」是两件不同的事**——query/response 这一步才是真正在验证应用层协议是否在正常工作。

> 💡 **译注**：**先搞清楚 TCP check 与 HTTP check 到底差在哪一层，这决定了你什么时候该用它**。HTTP check 做的是「发一个 HTTP 请求，看响应码与内容」——它隐含地要求对方是一个 Web 服务，且你必须知道 URL 路径、方法、header。**TCP check 只做传输层的事：能不能在指定 hostname/port 上建立连接**。文中举的例子很能说明问题：`smtp.gmail.com:587`。**SMTP 不是 HTTP 服务**，你没法用 HTTP check 去测它；但你可以用 TCP check 验证 587 端口是否接受连接、以及能否收到 `220 ... ESMTP` 这个 banner。**同类场景还有一大堆**：MySQL/PostgreSQL 的 3306/5432、Redis 的 6379、Kafka 的 9092、MQTT 的 1883。**这些服务的共同点是"没有 HTTP 接口，但你非常想知道它活着没"**。**额外的价值在"安全监控"那条**——文中提到「detect unusual port behavior」，意思是如果你没打算开放的端口突然开始接受连接，那是一个值得警觉的信号（可能是误配置暴露了管理端口，也可能是入侵）。**这类检测用 HTTP check 是做不到的**，因为你根本不知道该发什么 HTTP 请求给一个不该存在的端口。

> 💡 **译注**：**第 5 步的「query / response」是本文最容易被跳过、但含金量最高的配置项，值得单独讲清楚**。很多人会以为 TCP check 就是「能连上就算成功」，那样的话配置到第 4 步（填 host:port）其实就结束了。**但文中还要求填 query 与 response**：query 是 `^220 ([^ ]+) ESMTP (.+)$`（一个正则），response 是 `EHLO prober\r`（要发出去的内容）。**这个机制的含义是：TCP check 会先建立连接、读取服务端主动发来的 banner，用正则去匹配它；匹配上了，再发送 response 指定的内容**。**这已经把检测从"端口开着"升级成了"协议在正常工作"**。**为什么这个区别至关重要**：端口开着可能意味着很多事——进程挂了但 socket 还在、服务在启动中还没就绪、或者中间有个负载均衡器接了连接但后端全死了（这在实际故障里非常常见，LB 接住 TCP 连接，后端 502）。**只有走一遍协议层的问候（banner 交换），才能确认对方真的是一个能对话的 SMTP 服务**。**实践建议**：能加 query/response 就加上，它是把「TCP 层可用性」提升为「应用层可用性」的唯一手段，成本只是写一行正则。

> 💡 **译注**：**「按 probe 位置拆分的响应延迟」这张图是 TCP check 最有诊断价值的部分，比总体平均延迟有用得多**。文中把这条放在 dashboard 滚动区域的强调位置，是有原因的。**总体平均延迟会掩盖地理性故障**：假设你在 Calgary、Stockholm、São Paulo、Singapore 各放一个 probe，其中 São Paulo 到目标的延迟突然从 40ms 涨到 400ms——**如果只看平均，10 个 probe 里 1 个恶化 10 倍，平均值只涨了不到一倍，很可能在噪声里看不出来**。**但按 probe 位置拆开看，那条曲线会立刻跳起来**。**这个"分维度看"的思维可以推广**：延迟问题永远要按「来源位置」「目标位置」「运营商」拆开看，因为**网络问题的本质几乎总是"某条路径坏了"，而不是"整体变慢了"**。**顺便说一个实际用途**：如果你有多个区域部署，按 probe 位置的延迟分布能直接告诉你「哪个区域的用户正在受罪」，这是决定要不要做多区域部署、或者查 CDN/DNS 调度是否正确的第一手依据。**这也呼应了第 7 步的建议「选最靠近用户或基础设施的位置」**——probe 位置选错了，你测的是"从机房到机房"的延迟，而不是"从用户到服务"的延迟。

> 💡 **译注**：**第 9 步的告警阈值 `2 of 10 in 5 minutes` 是个很值得学的默认值，它体现了 synthetic monitoring 的一个核心难题：如何区分"真故障"和"网络抖动"**。如果设成「1 次失败就告警」，那你会被大量误报淹没——**公网探测天然有噪声**，一个 probe 偶尔超时、一次 TCP 重传，都会产生单次失败。**但反过来，如果设成"10 次全失败才告警"，那你要等 5 分钟（如果 1 分钟一次）才知道出事**，对关键服务的探测来说太慢。**`2 of 10` 是在这两者之间的一个平衡点**：它容忍了单次抖动（1 次失败不告警），但只要有 2 次失败就说明"这不是偶发"。**更重要的一个设计细节是：这个阈值是「per-check」的**——也就是说你可以针对不同的 check 设不同的容忍度。**对核心支付链路，可能设 `2 of 3`；对边缘的内部服务，设 `5 of 10` 都合理**。**这个"按重要性差异化 SLA 阈值"的思路，比用一个全局统一的告警规则要成熟得多**，因为不同服务的可用性要求本来就不同。**另外一个实践提醒**：文中说的是「10 次执行中有 2 次失败」而不是「连续 2 次失败」——**前者会在 5 分钟窗口内累计，后者要求连续**。两者对"间歇性故障"的敏感度不同：**累计计数能抓到"每隔几分钟失败一次"的间歇性问题，连续要求则会漏掉它**。选哪种，取决于你在防的是"彻底宕机"还是"间歇性劣化"。

---

## 总结

**关键结论**

- 这个例子里我们选 10 秒
- 请求类型选 TCP，请求目标填 smtp.gmail.com:587
- 查询（query）是 ^220 ([^ ]+) ESMTP (.+)$，响应（response）是 EHLO prober\r

**行文脉络**

- 什么是 TCP 检查？
- 设置你的第一个 TCP 检查
- 小结

*（本段由正文结构与核心要点自动整理。）*
