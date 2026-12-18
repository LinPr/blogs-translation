# 如何用 Grafana 与 Raspberry Pi 创建告警规则来监控传感器数据

> 原文标题：How to create alert rules to monitor sensor data with Grafana and Raspberry Pi
> 原文链接：https://grafana.com/blog/how-to-create-alert-rules-to-monitor-sensor-data-with-grafana-and-raspberry-pi/
> 发布日期：2024-01-04

---


## 核心要点

- 这表示只有当湿度低于 40% 或高于 65% 时告警才应触发
- git clone <https://github.com/tonypowa/sensor-data-monitoring-grafana 2. 切换到克隆仓库所在的目录
- 8. 点击 Test 检查集成是否工作
- 2. 在 dashboard 中，编辑 Temperature panel（把鼠标悬停在 panel 上，然后在键盘上按「e」）
- 1. 在 Alert condition 下，选择 WHENLastIS OUTSIDE RANGE（20 到 24）

## 导读

在监控传感器数据时（例如来自气象站、家庭安防系统或家庭自动化助手的数据），同时配上一套告警系统会很有用。通过为传感器数据设置告警，你可以在任何重要事件发生时自动收到通知。（全文分 5 个小节展开。）

---

这些告警还可以通过多种通信渠道接收，例如 email、SMS 或 webhook endpoint。

本文我们就来演示这个过程。具体来说，我们会走一遍如何用 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=how-to-create-alert-rules-to-monitor-sensor-data-with-grafana-and-raspberry-pi&plcmt=in-text) 把与温湿度水平相关的通知发送到 webhook endpoint。

## 开始之前

本文建立在[用 Grafana 与 Raspberry Pi 监控温湿度教程](https://grafana.com/blog/2023/10/23/monitor-temperature-and-humidity-with-grafana-and-raspberry-pi/?pg=how-to-create-alert-rules-to-monitor-sensor-data-with-grafana-and-raspberry-pi&plcmt=in-text)之上。在那篇教程里，我们安装了一个温湿度传感器，用 Python 应用导出传感器数据，用 Prometheus 收集并存储，再用 Grafana 可视化数据。如果你已经熟悉如何用 Prometheus 与 Grafana 拉取传感器数据、并且只对为它构建告警感兴趣，那就继续往下读！否则，先暂停一下、参考之前那篇教程，然后再回来可能更好。

### 搭建 Grafana stack

为了演示用 Grafana stack 观测数据，请下载并运行以下文件。如何运行这个项目的详细说明请见下面的仓库。

1. 克隆[教程环境仓库](https://github.com/tonypowa/sensor-data-monitoring-grafana)：

   git clone <https://github.com/tonypowa/sensor-data-monitoring-grafana>
2. 切换到克隆仓库所在的目录：

   cd sensor-data-monitoring-grafana
3. 运行 Grafana stack：

   docker compose build
4. 启动容器：

   docker compose up -d

## 用 Grafana Alerting 监控传感器数据

使用 [Grafana 托管的告警规则](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-grafana-managed-rule/?pg=how-to-create-alert-rules-to-monitor-sensor-data-with-grafana-and-raspberry-pi&plcmt=in-text)时，你会查询数据源、变换返回的数据，然后设定告警应该触发的条件。于是，当告警触发或恢复时，你会收到通知。如果你把告警关联到一个可视化，还能以 annotation 的形式在图上看到被告警的事件。

除了创建告警规则，我们还需要创建一个 **contact point**，用来发送通知。

既然我们已经回顾了这些与 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=how-to-create-alert-rules-to-monitor-sensor-data-with-grafana-and-raspberry-pi&plcmt=in-text) 相关的关键概念，那就来创建一条告警规则，去查询我们的数据库并为传感器数据建立告警规则。

## 对传感器数据告警：一个实用场景

为了说明告警规则如何工作，我们看一个真实场景 —— 在这种场景下，为温湿度传感器配告警通知会很有用。

假设我们想在房间温度与湿度高于或低于某个水平时收到告警通知。用 Grafana，我们不仅能以图表形式看到温湿度水平在何时、持续多久、多频繁地高于或低于某个点，还能在告警规则触发时收到通知。这个通知让我们能采取某些措施，比如调高暖气或打开加湿器，让房间保持舒适。

指标可以用 Prometheus 分别查询和测量。而且，由于我们希望在温度和湿度落在不同区间之外时分别触发告警规则，我们应该为每个指标和区间各创建一条独立的告警规则。

## 添加 contact point

在创建告警规则之前，我们先定义通知发到哪里。这个例子里我们添加一个 webhook endpoint 作为 contact point：

1. 在另一个标签页里，打开 [Webhook.site](https://webhook.site/)。
2. 复制你的唯一 URL。
3. 回到 Grafana。在 Grafana 侧边栏中，把鼠标悬停在 **Alerting**（铃铛）图标上，然后点击 **Contact points**。
4. 点击 **+ Create contact point.**
5. 在 **Name** 中填 Webhook。
6. 在 **Integration** 中选择 **Webhook.**
7. 在 **URL** 中粘贴你的 webhook endpoint 地址。
8. 点击 **Test** 检查集成是否工作。你应该会收到一条测试通知。
9. 点击 **Save contact point.**

## 创建告警规则

创建告警规则有两种方式：从 Alerting 菜单创建，以及从受支持的可视化创建。这里我们从测量传感器数据的 time-series panel 创建告警规则。此外，把可视化与告警规则关联起来后，当告警规则状态变化时，panel 上会添加一条 annotation。

%3Aquality(90)%2F&w=3840&q=75)

### 用于监控温度的告警规则

为了演示这个实用场景，你可以用 ID 导入一个示例 dashboard。

1. 在 Grafana 中，进入 **Home > Dashboards > Import**，输入 ID `22406`，然后点击 **Load**。*注：这个 dashboard 是针对 DHT 温湿度传感器制作的。你可以查看* *[用 Grafana 与 Raspberry Pi 监控温湿度教程](https://grafana.com/blog/2023/10/23/monitor-temperature-and-humidity-with-grafana-and-raspberry-pi/?pg=how-to-create-alert-rules-to-monitor-sensor-data-with-grafana-and-raspberry-pi&plcmt=in-text)** 了解如何搭建。*
2. 在 dashboard 中，编辑 Temperature panel（把鼠标悬停在 panel 上，然后在键盘上按「**e**」）。
3. 点击图表下方的 **Alert** 标签页。
4. 点击 **New alert rule.**

注意 panel 的名称、查询和时间区间已经被带进来了。

#### 定义查询与告警规则条件

1. 在 **Alert condition** 下，选择 `WHEN``Last`**IS OUTSIDE RANGE**（20 到 24）。这表示只有当温度低于 20C 或高于 24C 时，告警规则才应触发。
2. 点击 **Preview alert rule condition**。

%3Aquality(90)%2F&w=3840&q=75)

此时，我们的告警实例应该是可用的（它应处于*[Firing 或 Normal](https://grafana.com/docs/grafana/latest/alerting/manage-notifications/view-state-health/?pg=how-to-create-alert-rules-to-monitor-sensor-data-with-grafana-and-raspberry-pi&plcmt=in-text#alert-rule-state)* 状态）。如果返回错误，请按错误信息中的说明操作。如果返回「No data」，请从 Metrics browser 重新选择指标。如果仍然卡住，非常欢迎你向[仓库](https://github.com/tonypowa/sensor-data-monitoring-grafana)提交 issue。

#### 设置评估行为

1. 在 **Folder** 中点击 **+ New folder** 并输入名字。例如：*sensor-alerts*。这个文件夹用来存放我们的告警规则。
2. 在 **Evaluation group** 中重复上一步创建一个新的评估组。命名为 *room-sensor-group*。
3. 选择一个 **Evaluation interval**（告警规则多久被评估一次）。例如每 `1m`（1 分钟）。
4. 设置 **pending****period**（也就是「for」时长）。这是条件必须满足多长时间之后，告警实例才进入 Firing 状态并发送通知。把 pending period 设为 `0s`（零秒），这样条件一满足告警规则就立即触发。

#### 配置 labels 与通知

选择你想要接收告警通知的 contact point。

在 **Contact point** 下，从下拉菜单中选择 **Webhook**。

#### 配置通知消息

在这一节，我们可以给告警通知加上一小段摘要，说明发生了什么以及为什么。摘要 annotation 可以混合纯文本与模板代码，模板会在告警规则触发时求值。我们通过[模板](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/templates/?pg=how-to-create-alert-rules-to-monitor-sensor-data-with-grafana-and-raspberry-pi&plcmt=in-text)来实现这一点。

下面是一个使用 labels 与 values 插值出告警规则实际细节的 **Summary** 示例：

1. 把下面的模板粘贴到 **Summary** 字段中。

   the temperature in the room is {{ index $values "B" }}

第一条告警规则就到此为止。点击 **Save rule and exit.**

### 用于监控湿度的告警规则

第二条告警基本上重复上面的步骤，只有以下差异：

1. 从 dashboard 中编辑 Humidity panel。
2. 导航到 **Alert** 标签并点击 **New alert rule.**
3. 在 **Alert condition** 下选择 `WHEN``Last`**IS OUTSIDE RANGE**（40 到 65）。这表示只有当湿度低于 40% 或高于 65% 时告警才应触发。
4. 把下面的模板粘贴到 **Summary** 字段中：

   the humidity in the room is {{ index $values "B" }}
5. 点击 **Save rule and exit.**

你已经从各自的 panel 完成了两条告警规则的创建。

### 接收告警通知

一旦告警规则条件满足，你应该会收到一条告警通知。注意当前温度的实际值已经被动态加到摘要 annotation 里了。

%3Aquality(90)%2F&w=3840&q=75)

告警通知除了我们写的 annotation 摘要之外，还带有额外信息，例如用于执行某些操作的链接，比如[静默](https://grafana.com/docs/grafana/latest/alerting/manage-notifications/create-silence/?pg=how-to-create-alert-rules-to-monitor-sensor-data-with-grafana-and-raspberry-pi&plcmt=in-text)你的告警规则，或者访问告警规则所关联的 panel。

一旦告警规则变为「Resolved」，也会发送一条带更新的通知。

就这些！恭喜你成功创建并配置了告警规则。

下图把从传感器读数到 webhook 收到通知的链路画出来：

```
  DHT 传感器          Raspberry Pi            Prometheus          Grafana
  ┌────────┐        ┌────────────┐          ┌──────────┐      ┌───────────┐
  │ 温度/湿度│──────▶│ Python app │──/metrics▶│ 抓取存储  │◀─────│ 查询 + 评估 │
  └────────┘        └────────────┘          └──────────┘      └─────┬─────┘
                                                                     │
                                          Alert rule 条件判断         │
                                          温度 ∉ [20, 24]            │
                                          湿度 ∉ [40, 65]            │
                                                                     ▼
                                                             ┌───────────────┐
                                                             │ contact point │
                                                             │  type=Webhook │
                                                             └───────┬───────┘
                                                                     │ HTTP POST
                                                                     ▼
                                                             ┌───────────────┐
                                                             │  Webhook.site │
                                                             └───────────────┘
```

两条规则各自独立评估，因为温度和湿度的「正常区间」完全不同，把它们塞进同一条规则里没法表达两个不同的阈值。

> 💡 **译注**：文中把 pending period 设为 `0s` 是个有意的选择 —— 默认情况下 Grafana 会要求条件持续满足一段时间才真正触发，用来过滤瞬时抖动。设为 0 意味着「一超出区间就立刻告警」，在温湿度这类变化缓慢的传感器数据上通常可以接受，但如果数据本身噪声很大，就容易产生告警风暴。另外，Summary 里的 `{{ index $values "B" }}` 是在引用查询结果中的某个具体值字段（Grafana 会用字母 A、B、C… 标记多个查询/表达式），所以你在自己的环境里可能要换成对应的标签。

*Grafana Alerting 可用于 Grafana OSS、Grafana Enterprise 或 Grafana Cloud。上手最省事的方式是使用 Grafana Cloud 慷慨的永久免费套餐。* *[现在就免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 这表示只有当湿度低于 40% 或高于 65% 时告警才应触发
- git clone <https://github.com/tonypowa/sensor-data-monitoring-grafana 2. 切换到克隆仓库所在的目录
- 8. 点击 Test 检查集成是否工作

**行文脉络**

- 开始之前
- 用 Grafana Alerting 监控传感器数据
- 对传感器数据告警：一个实用场景
- 添加 contact point
- 创建告警规则

*（本段由正文结构与核心要点自动整理。）*
