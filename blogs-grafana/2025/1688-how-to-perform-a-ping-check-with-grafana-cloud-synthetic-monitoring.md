# 如何用 Grafana Cloud Synthetic Monitoring 执行 ping 检查

> 原文标题：How to perform a ping check with Grafana Cloud Synthetic Monitoring
> 原文链接：https://grafana.com/blog/how-to-perform-a-ping-check-with-grafana-cloud-synthetic-monitoring/
> 发布日期：2025-02-28

---


## 核心要点

- 测量网络延迟：提供数据往返主机所需时间的洞察
- Job name：给检查起个名字。最佳实践是采用 service:request type 的命名，例如 MyApp:Ping
- Grafana Cloud Synthetic Monitoring 允许你对关键端点定期设置并执行 ping 检查
- 验证网络连通性：确认主机是否在线且可访问
- 发现网络中断：识别主机何时变得不可达

## 导读

合成监控（synthetic monitoring）是主动跟踪 Web 应用健康度与性能的一项关键实践。通过模拟用户交互，这种方式帮开发者在问题影响真实用户*之前*就识别出来。（全文分 4 个小节展开。）

---

合成监控最简单的一种形式就是 ping 检查，它验证某个端点是否可达。本文中，我们先细看 ping 检查是什么，然后走一遍如何用 [Grafana Cloud Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=how-to-perform-a-ping-check-with-grafana-cloud-synthetic-monitoring&plcmt=in-text)执行一次 ping 检查。你也可以通过下面的 YouTube 视频了解更多。

> 💡 **译注**：合成监控（synthetic monitoring）与真实用户监控（RUM）的区别在于：前者由受控的探针主动发起请求，数据可比、可复现；后者采集真实用户的浏览器行为。两者互补，ping 检查属于前者最基础的一档。

## 什么是 ping 检查？

ping 检查是一种基础网络诊断工具，它向指定网络地址发送一个 ICMP（Internet Control Message Protocol）echo 请求（一个小的数据包），并等待响应。

在合成监控中，ping 检查对于主动发现连通性问题、延迟与宕机至关重要。通过持续测试网络响应性，它们帮助确保最佳性能与服务可靠性。

在 Grafana Cloud Synthetic Monitoring 中——该方案帮你模拟哪怕最复杂的事务与用户旅程，以确保最佳终端用户体验——ping 检查测量从请求到响应的往返时间以及丢包率，以判定网络可达性与延迟。

这些检查有几项关键作用：

- **验证网络连通性**：确认主机是否在线且可访问。
- **发现网络中断**：识别主机何时变得不可达。
- **测量网络延迟**：提供数据往返主机所需时间的洞察。

## 执行 ping 检查

Grafana Cloud Synthetic Monitoring 允许你对关键端点定期设置并执行 ping 检查。

我们来看在 Synthetic Monitoring 中配置第一个 ping 检查的步骤：

### 1. 创建 Grafana Cloud 账号

如果你还没有，注册一个[免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。

### 2. 进入 Synthetic Monitoring

在 Grafana Cloud UI 中，进入 **Testing & synthetics** 以访问性能测试与优化工具，包括 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=how-to-perform-a-ping-check-with-grafana-cloud-synthetic-monitoring&plcmt=in-text) 与 Synthetic Monitoring 功能。

### 3. 选择 Synthetic Monitoring 并创建检查

接下来，点击 **Synthetic Monitoring** 并选择 **Create check**。把检查类型选为 **API Endpoint**。

### 4. 填写检查配置表单

现在，我们通过输入以下信息来配置 ping 检查：

- **Job name**：给检查起个名字。最佳实践是采用 ***service:request type*** 的命名，例如 ***MyApp:Ping***。
- **Request type**：指定请求类型，即 **Ping**。
- **Request target**：输入要测试的端点的 **URL** 或 **IP 地址**。

### 5. 定义可用性与监控参数

接下来，我们指定有效状态码、HTTP 版本与 SSL 选项。

频率、超时设置以及其他相关选项会自动配置，但你可以修改以定制期望的每月执行次数。

### 6. 设置告警

选择你的**告警敏感度（alert sensitivity）**。Synthetic Monitoring 与 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=how-to-perform-a-ping-check-with-grafana-cloud-synthetic-monitoring&plcmt=in-text) 集成，可基于测试结果触发自定义告警。

想了解更多关于 Synthetic Monitoring 告警的内容，请查看我们的[技术文档](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/configure-alerts/synthetic-monitoring-alerting/?pg=how-to-perform-a-ping-check-with-grafana-cloud-synthetic-monitoring&plcmt=in-text)。

### 7. 选择执行探针

在 Grafana Cloud Synthetic Monitoring 中，*probe*（探针）是模拟用户与你的 Web 应用或服务交互的监控代理。这些代理定期向预定义 URL 发送请求并记录响应以衡量性能。

这一步，我们要选择一个或多个 **probe location** 来执行 ping 检查。可选地，为内部网络监控设置 **private probes**。

想了解更多关于 Synthetic Monitoring 探针的内容，请参考[我们的文档](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/public-probes/?pg=how-to-perform-a-ping-check-with-grafana-cloud-synthetic-monitoring&plcmt=in-text)。

### 8. 保存并运行检查

点击 **Save**，Grafana Cloud 就会开始对你指定的端点执行 ping 检查。

## 可视化 ping 检查结果

Grafana Cloud Synthetic Monitoring 通过一个开箱即用的 Dashboard 展示你的 ping 检查结果，显示以下关键指标：

- **Uptime**：成功检查的百分比。
- **Reachability**：端点是否持续可访问。
- **Average latency**：数据包往返所需时间。
- **Check frequency**：执行 ping 检查的时间间隔。

这些洞察帮你快速发现网络问题并采取纠正措施，例如确保网络设置已针对性能优化。

下图示意 ping 检查的数据流：

```
  探针（全球多个 location）           Grafana Cloud
 ┌────────────────────┐          ┌──────────────────────────┐
 │ probe: us-east     │──ICMP──▶ │ Synthetic Monitoring     │
 │ probe: eu-west     │──echo──▶ │  ├ uptime / reachability │
 │ probe: private-vpc │──请求──▶ │  ├ latency（往返 RTT）   │
 └────────────────────┘          │  └ packet loss           │
         │                       └────────────┬─────────────┘
         ▼ ICMP echo reply                    │
   目标端点（URL / IP）                       ▼
                                    Mimir（指标）+ Grafana（可视化）
                                    └─▶ Grafana Alerting（告警）
```

探针越多、分布越广，越能区分"目标真的挂了"和"某个区域到目标的路由有问题"。

## 小结

ping 检查是合成监控必不可少的组成部分，为网络性能与可用性提供宝贵可见性。借助 Grafana Cloud Synthetic Monitoring，你可以毫不费力地实施与管理 ping 检查，确保最关键服务的可靠性。

想了解更多 Grafana Cloud 中 Synthetic Monitoring 的内容，请参考我们的[技术文档](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/?pg=how-to-perform-a-ping-check-with-grafana-cloud-synthetic-monitoring&plcmt=in-text)。你也可以在 [Grafana Play 上探索这个 Dashboard](https://play.grafana.org/a/grafana-synthetic-monitoring-app/home?var-region=$__all&var-probe=$__all&var-check_type=$__all)，其中有示例检查。

如果想超越 ping 检查、理解真实用户如何体验你的应用，可以探索 [Grafana Cloud Frontend Observability](https://grafana.com/products/cloud/frontend-observability/?src=ggl-s&mdm=cpc&camp=nb-frontend-monitoring&cnt=193617327783&trm=frontend%20monitoring&device=c&gad_campaignid=23700538005&gbraid=0AAAAADkOfqupEFuDjTZZMtUS4Q_uF7o6f&pg=how-to-perform-a-ping-check-with-grafana-cloud-synthetic-monitoring&plcmt=in-text)——一项真实用户监控服务，提供针对性能、错误与用户旅程的实时、可执行洞察。想了解更多，请参考[技术文档](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/?pg=how-to-perform-a-ping-check-with-grafana-cloud-synthetic-monitoring&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手合成监控最简便的方式。我们提供慷慨的永久免费套餐，包含每月 10 万次测试执行等。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=plugins&plcmt=grafana-synthetic-monitoring-app)**！*

---

## 总结

**关键结论**

- 测量网络延迟：提供数据往返主机所需时间的洞察
- Job name：给检查起个名字。最佳实践是采用 service:request type 的命名，例如 MyApp:Ping
- Grafana Cloud Synthetic Monitoring 允许你对关键端点定期设置并执行 ping 检查

**行文脉络**

- 什么是 ping 检查？
- 执行 ping 检查
- 可视化 ping 检查结果
- 小结

*（本段由正文结构与核心要点自动整理。）*
