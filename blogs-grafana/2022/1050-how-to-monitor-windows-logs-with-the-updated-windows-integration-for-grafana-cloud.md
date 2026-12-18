# 如何用更新后的 Windows 集成监控 Windows 日志

> 原文标题：How to monitor Windows logs with the updated Windows integration for Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-monitor-windows-logs-with-the-updated-windows-integration-for-grafana-cloud/
> 发布日期：2022-11-08

---

## 核心要点

- Grafana Cloud 的 Windows 集成从「只采指标」扩展为「指标 + 日志」，所有 Grafana Cloud 用户（含免费 forever tier）立即可用。
- 日志采集不依赖新组件：由 Grafana Agent 内置的 **promtail** 模块抓取 Windows Event Log 完成。
- 集成安装后自动带入两块预置 dashboard：**Windows overview**（指标）与 **Windows logs**（日志），开箱即用。
- 日志可按四个标签过滤：**Job**、**Hostname**、**Channel**（system / application）、**Source**（产生事件的应用程序或服务名）。
- 日志 dashboard 直接给出事件总量、error / warning 数量与占比、日志体积，以及按级别过滤后的原始事件。
- 部署只走三步：装集成、在 Windows 机器上装 Grafana Agent、等数据上报。

## 导读

Windows 在桌面市场的份额超过 70%，这让它成为 Grafana Cloud 里使用量最高的集成之一——而此前这个集成只覆盖指标。2022 年 11 月的这次更新把日志补齐了：借助 Grafana Agent 里已经内置的 promtail 模块抓取 Windows Event Log，不需要再单独部署一个日志采集器。文章的实操部分很短，三步就能接上数据；真正值得记的是两块预置 dashboard 提供的视角，以及日志被解析成 Job / Hostname / Channel / Source 四个标签之后能做什么样的切片。如果你手上有一批 Windows 服务器要纳管，这篇是那条最短路径的说明。

---

众所周知，Windows 是世界上最流行的操作系统之一。它在桌面电脑市场占据主导地位，超过 70% 的机器运行着这个操作系统。既然如此，[Windows 集成](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-windows?pg=blog&plcmt=body-txt)同样是 [Grafana Cloud](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 中使用最多、最受欢迎的集成之一，也就顺理成章了。

我们很高兴地宣布，我们对 [Grafana Cloud](https://grafana.com/docs/grafana-cloud/?pg=blog&plcmt=body-txt) 的 Windows 集成做了一些更新，现在所有 Grafana Cloud 用户都可以使用，包括[永久免费套餐](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)的用户。除了监控 Windows 指标之外，该集成现在还支持通过 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt) 中内置 [promtail](https://grafana.com/docs/agent/latest/configuration/logs-config/?pg=blog&plcmt=body-txt) 模块的事件日志抓取能力来监控 Windows 日志。

下面我们快速走一遍如何创建一个 Grafana Cloud 账号，好让你开始监控自己的 Windows 机器！

数据从 Windows 机器到 dashboard 走的是这样一条链路：

![Windows 集成链路：Grafana Agent 同时抓取指标与 Event Log，指标走 remote_write、日志走 Loki push（promtail），最终落到两块预置 dashboard。](/images/posts/grafana/1050-how-to-monitor-windows-logs-with-the-updated-windows-integration-for-grafana-cloud/01-flow.svg)

## 在 Grafana Cloud 中开始使用 Windows 集成

在 Grafana Cloud 中配置 Windows 集成只需三步：

1. 打开你的 Grafana Cloud 账号。（使用该集成需要 Grafana Cloud，如果你还没有用过，[现在注册一个免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。）
2. 在你的 Grafana 实例中，点击 **Integrations and Connections**（找那个闪电图标），然后点击 Windows 卡片来安装该集成。
3. 按步骤在你的 Windows 机器上安装并配置 Grafana Agent，开始把指标和日志发送到你的 Grafana Cloud 实例。

## 用 Grafana 监控 Windows

Windows 集成安装完成后，你会看到两块专门为监控 Windows 指标与日志而设计的预置 dashboard。

### 用于 Windows 概览指标的 Grafana dashboard

Windows overview dashboard 提供 Windows 机器指标的总体概览。

在下拉菜单中，你可以按以下标签对 Windows 指标进行过滤：

- **Job：** 为 Windows 集成设置的 job 名称
- **Hostname：** 被 Grafana Agent 抓取的服务器主机名

该 dashboard 展示 Windows 机器上报的重要指标，例如：

- 系统 uptime
- CPU 统计
- 内存统计
- 磁盘使用
- 操作系统信息
- 网络使用

当同时监控多台机器时，上报的指标也可以做聚合。

### 用于 Windows 日志的 Grafana dashboard

Windows logs dashboard 提供已采集 Windows 日志事件的聚合统计，也可以用来查看单条 Windows 日志事件。Grafana Agent 使用内置的 promtail 模块抓取 Windows 事件日志，并对其进行解析，根据日志事件中存在的不同字段生成标签。

在下拉菜单中，你可以按以下标签对 Windows 日志进行过滤：

- **Job：** 为 Windows 集成设置的 job 名称
- **Hostname：** 被 Grafana Agent 抓取的服务器主机名
- **Channel：** Windows 事件日志的通道——system 或 application
- **Source：** 产生该条日志事件的来源，通常是应用程序名或服务名

Windows 日志的 Grafana dashboard 包含关于已采集日志事件的有用信息，例如：

- 日志事件总数
- error 数量及占比
- warning 数量及占比
- 已采集日志事件的总体积
- 按 error 与 warning 过滤后的原始日志事件，以及全部日志事件

> 💡 **译注**：这里的关键是「事件日志（Event Log）不是文件」。Windows 把系统与应用的运行记录写进一组结构化的通道（Channel），比如 `System`、`Application`、`Security`，每条事件自带 Event ID、Level（Information / Warning / Error）、Provider 等字段。promtail 模块读的是这些通道，而不是 `C:\Windows\System32\winevt\Logs\*.evtx` 文件，因此能在事件产生时近实时地流出去；文中说的「按字段生成标签」，指的就是把 Event ID、Level、Provider 这些字段提成 Loki 的 label，dashboard 上的过滤与聚合全靠它们。

## 进一步了解 Grafana Cloud 的 Windows 集成

更多信息请查阅 [Windows 集成文档](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-windows?pg=blog&plcmt=body-txt)。如果你试用了这个集成，欢迎告诉我们你的想法！你可以在 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #Integrations 频道找到团队。

*Grafana Cloud 是上手 metrics、logs、traces 与 dashboard 最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **这次更新的本质是「补一条采集链路」，不是新造一个集成。** Windows 集成原本只有指标，现在把 Grafana Agent 里现成的 promtail 日志模块接了上去，用户侧没有新增部署单元。
- **门槛低到三步。** 装集成、在目标机器上装 Agent、等数据上报；免费 forever tier 同样可用，适合先小范围验证。
- **两块 dashboard 分工明确。** overview 看机器健康（uptime、CPU、内存、磁盘、网络），logs 看事件分布（总量、error / warning 占比、日志体积、原始事件）。
- **标签设计决定了可切片性。** Job / Hostname 用来区分「哪套集成、哪台机器」，Channel / Source 用来区分「哪个通道、谁产生的」，排障时的下钻路径基本就是这两个维度的组合。
- **适用边界**：该集成面向 Grafana Cloud，需要 Agent 部署在 Windows 机器上；它采集的是 Event Log，不覆盖任意文本日志文件的自定义解析。
