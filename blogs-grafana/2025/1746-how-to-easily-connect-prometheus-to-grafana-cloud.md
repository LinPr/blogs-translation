# 如何轻松地把 Prometheus 连接到 Grafana Cloud

> 原文标题：How to easily connect Prometheus to Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-easily-connect-prometheus-to-grafana-cloud/
> 发布日期：2025-05-14

---


## 核心要点

- Grafana Cloud 需要一个可公开访问的 URL 才能连接你的本地 Prometheus 实例——后者默认运行在 localhost:9090
- 本指南中我们使用一台 M3 芯片的 MacBook Pro，所以选择了最新的 LTS arm64 版本
- Prometheus 现在可在 http://localhost:9090 访问
- 打开浏览器访问 http://localhost:9090，你应该能看到 Prometheus UI
- 1. 前往 grafana.com 并登录你的账号

## 导读

Prometheus 是最受欢迎的开源监控工具之一，因为它在采集时间序列指标方面具备强大的灵活性。但原始指标本身并不总是有用。（全文分 7 个小节展开。）

---

这正是 **Grafana Cloud** 的用武之地。把 Prometheus 连接到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，你就能获得丰富的可视化、告警与 dashboard，让数据变得可行动，而无需管理任何额外基础设施。

本指南中，我们将演示如何：

- 搭建本地 Prometheus 实例
- 用 Prometheus node exporter 采集机器指标
- 把这一切连接到 Grafana Cloud，获得强大的云端托管可观测性

请看下面的视频了解做法，或继续阅读开始上手。

## 步骤 1：下载 Prometheus 与 node exporter

前往 [prometheus.io/download](http://prometheus.io/download)，下载适合你操作系统的最新稳定版。本指南中我们使用一台 M3 芯片的 MacBook Pro，所以选择了最新的 LTS **arm64** 版本。

在那里同时下载 node exporter——这个工具负责收集 CPU、内存、磁盘空间等机器指标。

## 步骤 2：解压并运行

下载完成后，我们需要运行 node exporter 来暴露机器指标，并让 Prometheus 抓取这些指标。

```bash
tar xvf prometheus-*.tar.gz
tar xvf node_exporter-*.tar.gz
```

现在你应该有两个目录：一个用于 Prometheus，一个用于 node exporter。

### 步骤 2a：运行 node exporter

进入 node exporter 目录并运行：

```bash
./node_exporter
```

### 步骤 2b：运行 Prometheus

首先修改 `prometheus.yml` 配置，为 node exporter 添加抓取任务：

```yaml
scrape_configs:
  - job_name: 'node'
    static_configs:
      - targets: ['localhost:9100']
```

然后从其目录运行 Prometheus：

```bash
./prometheus --config.file=prometheus.yml
```

Prometheus 现在可在 `http://localhost:9090` 访问。

## 步骤 3：验证指标

打开浏览器访问 `http://localhost:9090`，你应该能看到 Prometheus UI。在查询栏输入 `node_cpu_seconds_total`——如果看到结果，说明 node exporter 已被成功抓取。

## 步骤 4：连接到 Grafana Cloud

现在把这些指标送进 Grafana Cloud。

1. 前往 [grafana.com](https://grafana.com/?pg=blog&plcmt=body-txt) 并登录你的账号。如果还没有账号，[免费额度](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)很慷慨且易于配置。
2. 启动你的 Grafana Cloud 技术栈，然后进入 **Connections** > **Add Data Source**。
3. 选择 **Prometheus**，并在两者之间做选择：

- 把指标发送到 Grafana Cloud（通过 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt) 或 [OTLP](https://opentelemetry.io/docs/specs/otel/protocol/)），
- 或者连接你现有的本地 Prometheus 实例。

就本文而言，我们选择连接本地 Prometheus 实例。

## 步骤 5：用 ngrok 通过安全隧道暴露 Prometheus 实例

Grafana Cloud 需要一个可公开访问的 URL 才能连接你的本地 Prometheus 实例——后者默认运行在 `localhost:9090`。由于该地址无法从互联网访问，你需要用安全隧道工具把 Prometheus 暴露给 Grafana Cloud。

这里我们使用 [ngrok](https://ngrok.com/)：

```bash
ngrok http 9090
```

这会给你一个安全的公网 URL，形如 `https://something.ngrok.io`。把它复制下来。

现在回到 Grafana Cloud 的 Prometheus 连接设置，粘贴 ngrok URL 并保存数据源；如果你是在本地运行，不需要鉴权。

## 步骤 6：加载预置 dashboard

想以优雅的方式可视化系统指标？

1. 访问 [https://grafana.com/grafana/dashboards/1860-node-exporter-full/](https://grafana.com/grafana/dashboards/1860-node-exporter-full/?pg=how-to-easily-connect-prometheus-to-grafana-cloud&plcmt=in-text)
2. 下载 JSON
3. 进入 **Dashboards** > **New** > **Import**。
4. 搜索或上传 **Node Exporter Full** dashboard 的 JSON。
5. 导入它——就这样，你会看到 CPU、内存、磁盘使用率等等，全部来自你的本地机器，并在 Grafana Cloud 中可视化。

## 就到这里

短短几分钟，你已经：

- 在本地搭好了 Prometheus 与 node exporter
- 配置它们采集与抓取指标
- 用 ngrok 暴露了本地 Prometheus
- 把一切接入了 Grafana Cloud
- 加载了 dashboard，让数据大放光彩

如果你想继续学习如何最大化利用 Prometheus 与 Grafana Cloud，请看我们近期关于[用 Prometheus 在规模化场景下检测异常](https://grafana.com/blog/2024/10/03/how-to-use-prometheus-to-efficiently-detect-anomalies-at-scale/?pg=how-to-easily-connect-prometheus-to-grafana-cloud&plcmt=in-text)的博客。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*！*

---

下图示意本地 Prometheus 通过隧道被云端抓取的链路：

```
 本机                                   公网                         Grafana Cloud
 ┌───────────────┐   scrape    ┌──────────────────┐   拉取    ┌──────────────────┐
 │ node_exporter │◀────────────│ Prometheus       │           │ Prometheus 数据源 │
 │  :9100        │             │  :9090           │           │ （粘贴 ngrok URL）│
 │  CPU/内存/磁盘│             │  prometheus.yml  │           │        │         │
 └───────────────┘             └────────┬─────────┘           └────────┼─────────┘
                                        │                              ▼
                                ┌───────▼─────────┐            ┌──────────────────┐
                                │ ngrok http 9090 │───────────▶│ Dashboard        │
                                │ → 公网 HTTPS URL │  安全隧道  │ Node Exporter    │
                                └─────────────────┘            │ Full (ID 1860)   │
                                                               └──────────────────┘
```

> 💡 **译注**：注意这里**数据流向是反的**。通常 Grafana 是"客户端"，去查询数据源；但本文这种"连接现有 Prometheus"的方案里，是 Grafana Cloud 主动去**拉**你本地的 `/api/v1/query`，所以本地地址必须能从公网访问——这才需要 ngrok。如果你的 Prometheus 在内网、又不希望暴露，正确做法不是打隧道，而是改用 Remote Write 或 Alloy **把数据推上去**（也就是步骤 4 里的第一个选项）。

> 💡 **译注**：`node exporter` 暴露的 `node_cpu_seconds_total` 是**计数器**（counter），单调递增，不能直接看值，要用 `rate(node_cpu_seconds_total[5m])` 之类的函数看变化率。文中只用它验证"抓取是否成功"，这没问题；但如果你照着在自己的 dashboard 里直接画这个指标，看到的会是一条一直往上爬的斜线。

> 💡 **译注**：ngrok 的免费版每次重启域名都会变，所以一旦隧道重启，Grafana Cloud 里保存的数据源 URL 就失效了——表现为查询报连接错误。生产场景应改用固定域名的隧道服务，或直接走推送模式，避免这种脆弱依赖。

---

## 总结

**关键结论**

- Grafana Cloud 需要一个可公开访问的 URL 才能连接你的本地 Prometheus 实例——后者默认运行在 localhost:9090
- 本指南中我们使用一台 M3 芯片的 MacBook Pro，所以选择了最新的 LTS arm64 版本
- Prometheus 现在可在 http://localhost:9090 访问

**行文脉络**

- 步骤 1：下载 Prometheus 与 node exporter
- 步骤 2：解压并运行
- 步骤 3：验证指标
- 步骤 4：连接到 Grafana Cloud
- 步骤 5：用 ngrok 通过安全隧道暴露 Prometheus 实例
- 步骤 6：加载预置 dashboard
- 就到这里

*（本段由正文结构与核心要点自动整理。）*
