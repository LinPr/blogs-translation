# 观察汇率：如何在夏季旅行季盯住各种货币

> 原文标题：Observing exchange rates: How to keep tabs on currencies during the summer travel season
> 原文链接：https://grafana.com/blog/observing-exchange-rates-how-to-keep-tabs-on-currencies-during-the-summer-travel-season/
> 发布日期：2024-07-12

---


## 核心要点

- 2. 在 <https://openexchangerates.org/signup 注册免费方案并创建一个新的 APP_ID——记下来，后面会用到
- 这里我使用了第 4 步的 remote write 配置，并添加了一个抓取目标，也就是正在运行的 forex exporter 容器
- 3. 现在你应该能在 Grafana Cloud 中看到指标了
- 4. 现在你就可以基于汇率执行查询、制作仪表盘、设置告警了
- 1. 在 Grafana OnCall 中与旅伴一起定义一个轮值表（rotation），这样当汇率好到足以捡个假期便宜时你就能收到通知

## 导读

北半球正值夏季，对许多人来说这也意味着旅行季。但在出发去梦想假期之前，别忘了必备之物：护照、行李箱，以及……Grafana？（全文分 2 个小节展开。）

---

没错。如果你要去另一个国家，到了那里大概率要用另一种货币。而你可以用 Grafana 跟踪汇率变化，让每一分钱都花得更值。

汇率由[外汇市场](https://en.wikipedia.org/wiki/Foreign_exchange_market)（又称 forex 或 FX）决定，这是一个全球性的去中心化货币交易市场。任何货币在该市场上的价值，都由它与另一种货币的汇率决定。举例来说，完全有可能在上午 9 点用 0.7 英镑（GBP）买入 1,000 美元（USD），并在当天稍晚以 £0.708 卖出，从而赚到高达 8 美元（未计任何手续费或佣金）——给自己点个赞，用这笔收益在礼品店多买点小东西吧！

本篇博文中，我们不会深入探讨这些波动的成因。相反，我们会展示如何监控它们，以便你随时掌握情况，并在汇率对你有利时采取行动。本文余下部分将走一遍如何用 Prometheus 与 [Grafana Cloud](https://grafana.com/products/cloud/?pg=observing-exchange-rates-how-to-keep-tabs-on-currencies-during-the-summer-travel-season&plcmt=in-text) 来：

1. 从 [openexchangerates.org](http://openexchangerates.org) 获取最新外汇牌价，并把它们暴露为 Prometheus 指标
2. 用 [Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=observing-exchange-rates-how-to-keep-tabs-on-currencies-during-the-summer-travel-season&plcmt=in-text) 抓取这些汇率指标并转发到 Grafana Cloud
3. 可视化汇率变化
4. 定义告警，即使我们没在看仪表盘也能收到汇率变化的通知

## 如何用 Grafana Cloud 监控汇率

开始之前，请按以下步骤操作：

1. 登录 Grafana Cloud。如果你还没有账号，可以[立即注册一个永久免费账号](https://grafana.com/auth/sign-up/create-user?pg=observing-exchange-rates-how-to-keep-tabs-on-currencies-during-the-summer-travel-season&plcmt=in-text)。
2. 在 <https://openexchangerates.org/signup> 注册免费方案并创建一个新的 APP_ID——记下来，后面会用到。
3. 在你的本机上以 Docker 容器方式运行 [forex Prometheus exporter](https://hub.docker.com/r/danelifitzgerald/forex)。
4. 进入你的 Grafana Cloud 管理面板。在 Prometheus 部分点击 **Send Metrics**，然后找到 Remote Write Configuration 区域，生成一个新 token，并复制生成的配置。

「Send Metrics」按钮

1. 根据你的操作系统[安装 Grafana Alloy](https://grafana.com/docs/alloy/latest/get-started/install/?pg=observing-exchange-rates-how-to-keep-tabs-on-currencies-during-the-summer-travel-season&plcmt=in-text)——我们提供的厂商中立的 OpenTelemetry（OTel）Collector 发行版。
2. 编辑 Grafana Alloy 配置文件，抓取 forex Prometheus exporter 暴露的 `/metrics` 端点。这里我使用了第 4 步的 remote write 配置，并添加了一个抓取目标，也就是正在运行的 forex exporter 容器。配置文件编辑完成后，需要重启 Alloy 才能让配置生效。
3. 现在你应该能在 Grafana Cloud 中看到指标了。前往你的 Grafana Cloud 实例进入 Explore 验证是否生效——你应该能看到一个名为 `fx_rate` 的指标。
4. 现在你就可以基于汇率执行查询、制作仪表盘、设置告警了。下面我会给出一些示例供你参考。

下图示意这条汇率监控链路：

```
  ┌──────────────────┐            ┌──────────────────────┐
  │ openexchangerates│            │ forex Prometheus     │
  │ .org（APP_ID）   │───────────▶│ exporter（Docker）   │
  └──────────────────┘   拉取汇率  │ 暴露 /metrics        │
                                  └──────────┬───────────┘
                                             │ scrape
                                             ▼
                                  ┌──────────────────────┐
                                  │ Grafana Alloy        │
                                  │  scrape → remote_write│
                                  └──────────┬───────────┘
                                             │
                                             ▼
                                  ┌──────────────────────┐
                                  │ Grafana Cloud        │
                                  │ 指标 fx_rate         │
                                  │ → Explore / 仪表盘   │
                                  │ → Alerting / OnCall  │
                                  └──────────────────────┘
```

## 可以进一步探索的方向

希望这篇汇率监控指南对你有帮助。如果你想把这个练习做得更深——无论是更紧密地盯着汇率，还是单纯想更熟练地使用 Grafana Cloud——可以试试下面这些：

1. 在 [Grafana OnCall](https://grafana.com/products/cloud/oncall/?pg=observing-exchange-rates-how-to-keep-tabs-on-currencies-during-the-summer-travel-season&plcmt=in-text) 中与旅伴一起定义一个轮值表（rotation），这样当汇率好到足以捡个假期便宜时你就能收到通知。
2. 使用[蜡烛图（candlestick）可视化](https://www.youtube.com/watch?v=IOFKBgbf3aM)，它在外汇汇率可视化中很常用。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

> 💡 **译注**：这篇是个「小用例讲通用链路」的典型：**exporter 暴露 `/metrics` → Alloy scrape → remote_write 到云端 → 告警**。任何自建监控都可以套用这个形状，只要把中间的 forex exporter 换成你自己的 exporter。另外注意文中「$8 收益」这个例子刻意选得很小——它提醒你**外汇点差与手续费很容易吃掉这类微小套利**，文中也明确写了「未计任何手续费或佣金」。

---

## 总结

**关键结论**

- 2. 在 <https://openexchangerates.org/signup 注册免费方案并创建一个新的 APP_ID——记下来，后面会用到
- 这里我使用了第 4 步的 remote write 配置，并添加了一个抓取目标，也就是正在运行的 forex exporter 容器
- 3. 现在你应该能在 Grafana Cloud 中看到指标了

**行文脉络**

- 如何用 Grafana Cloud 监控汇率
- 可以进一步探索的方向

*（本段由正文结构与核心要点自动整理。）*
