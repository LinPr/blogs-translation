# 用 Grafana Cloud 监控家里的硬水软化器

> 原文标题：Monitoring a hard water softener at home with Grafana Cloud
> 原文链接：https://grafana.com/blog/monitoring-a-hard-water-softener-at-home-with-grafana-cloud/
> 发布日期：2022-06-25

---

## 核心要点

- 一个约 **15 美元**的硬件方案（ESP32 + JSN-SR04T 防水超声波测距模块 + 两节 18650 电池）就能替代带内置传感器的商用软化器，而后者价格明显更高。
- 盐块消耗速度约为每月 30 cm，所以完全没必要高频上报；最终选择**每 2 小时**测一次，靠深睡眠把电池寿命拉到最长。
- 数据传输走 **Influx line protocol**，用一次 HTTP POST 提交，因为该协议是纯文本、在任何语言里都极易拼装，比自己实现 OTLP/Prometheus remote write 省事得多。
- 在 Grafana 里用 PromQL 查询这个指标，并配置两条阈值线：**30 cm** 触发邮件告警（该加盐了），**35 cm** 表示盐已彻底用尽。
- 告警通过 Grafana 统一告警发邮件，把「盐快没了」从靠皮肤感知变成一条可预期的通知。

## 导读

硬水会让皮肤干燥，也会在水管和电器里积累水垢，于是作者在家里装了一台盐块软化器；麻烦在于盐块大约四周就要补一次，而人总会忘。这篇短文讲他怎么用 ESP32 加一个防水超声波传感器测出「盐面到盖子的距离」，把数据每两小时 POST 进 Grafana Cloud，再在 Grafana 里用阈值告警提醒自己加盐。重点不在硬件清单，而在两个工程取舍：为什么选纯文本的 Influx line protocol，为什么把采样间隔放到两小时。如果你也想给自己的家用设备接一条指标管道，这是个成本极低的范本。

---

我们都知道 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 有很多有意思的用法：[监控一台 Tesla](https://grafana.com/blog/2022/06/02/how-to-monitor-a-tesla-with-grafana-cloud/?pg=blog&plcmt=body-txt)、[照看一株牛油果](https://grafana.com/blog/2021/03/08/how-i-built-a-monitoring-system-for-my-avocado-plant-with-arduino-and-grafana-cloud/?pg=blog&plcmt=body-txt)，等等。但你知道它还能帮你避免皮肤干燥、顺带避免管道损坏吗？

让我解释一下……

最近搬进新房子之后，我们发现这个地区的水极硬。这很麻烦：它不仅会让皮肤干燥，时间一长还会让家电里堆积水垢（降低效率、缩短寿命），并造成管道堵塞。补救办法是装一台水软化器——一个装满盐块的罐子——来减少矿物质沉积，避免日后昂贵的维修。软化器通过离子交换过程去除供水中的镁和钙，把硬水变成无害的软化水。

问题在于，盐块通常每四周左右就要更换一次，也就是说得持续盯着。我经常忘记补盐块，结果就是我们又用了一两周硬水，直到我想起来。（一个信号：我的皮肤会重新感受到影响。）

市面上有带内置传感器的软化器，但价格比不带传感器的基础款高出一大截。我的爱好之一是电子制作——同时我也是 Grafana Labs 的一名高级解决方案工程师——这给了我一个想法。过去我的很多电子项目都用到了著名的 ESP32 微控制器（它集成了 Wi-Fi 和双模蓝牙，靠电池能跑很长时间），以及各种可以插到通用输入输出（GPIO）引脚上的传感器。我想：为什么不用它做一个小传感器，检测软化器里还剩多少盐块，并在需要补充时告诉我呢？我可以用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 摄取数据，每两小时更新一次，并按时间画成图。更进一步，还能利用 Grafana 的监控能力盯住测得的盐位，当它到达某个阈值时发出告警，提示该加盐了。

下面就是我把这一切做出来的过程。

## 起步

这是我那台基础款软化器原来的样子。红线表示该换新盐块了。

在电子这块，有几个问题需要处理：ESP32 微控制器跑不了完整的操作系统，也跑不了 Grafana agent。我还得顾及电池续航，这意味着控制器不需要每 60 秒就上报一次。剩余盐位变化没那么快（大约一个月下降 30 cm），所以哪怕一天测一次都够。测试阶段我决定每两小时更新一次。

为了电池寿命最优，你要把代码写成一个紧凑的循环，让设备尽可能长时间处于睡眠状态：

- 从低功耗模式唤醒，测量盐位
- 用 Influx line protocol 把指标发给 Grafana Cloud
- 再次睡两小时，重复上述过程

## 硬件与设计

做这个设备相当简单。我用到了：

- 1 个 ESP32 微控制器
- 2 节 3.7V 18650 锂离子充电电池
- 1 个防水超声波模块 JSN-SR04T 距离传感器
- 1 个 3D 打印外壳，把东西装在一起

总成本：约 15 美元

设计在这里可以看到。当测得的距离达到 30 cm，就该补新盐块了。

下面是我组装好的电路、传感器、电池座和导线。

还有组装完成的设备，用胶粘在软化器盖子上。（安装时要把它翻过来。）

在一个月的时间里，传感器以恒定的两小时间隔采集数据，如下图所示。曲线缓慢向上，直到距离达到约 30 cm（橙色阈值线），此时 Grafana 开始发出告警邮件。到 35 cm（红色阈值线）时盐就彻底用完了。

整条链路很短，但每一跳都有取舍：

![盐位数据的完整链路：ESP32 每两小时唤醒一次，用 Influx line protocol 把一行文本 POST 给 Grafana Cloud Metrics，再由 Grafana 用 PromQL 查询并触发阈值告警。](/images/posts/grafana/957-monitoring-a-hard-water-softener-at-home-with-grafana-cloud/01-data-path.svg)

设备端只负责「测一个数、发一条文本、继续睡」，聚合、存储、查询和告警全部交给 Grafana Cloud。这样 15 美元的硬件就能当一台正经的传感器用。

## 摄取指标

[Grafana Cloud Metrics](https://grafana.com/products/cloud/features/?pg=monitoring-a-hard-water-softener-at-home-with-grafana-cloud&plcmt=in-text#cloud-metrics?pg=blog&plcmt=body-txt) 支持多种摄取指标的协议：

- [Prometheus 的 remote\_write](https://grafana.com/docs/grafana-cloud/metrics-prometheus/?pg=blog&plcmt=body-txt)
- [Graphite](https://grafana.com/docs/grafana-cloud/metrics-graphite/?pg=blog&plcmt=body-txt)
- [Datadog](https://grafana.com/docs/grafana-cloud/metrics-datadog/?pg=blog&plcmt=body-txt)
- [Influx line protocol](https://grafana.com/docs/grafana-cloud/metrics-influxdb/push-from-telegraf/?pg=blog&plcmt=body-txt)

在与 RESTful API 打交道时，一种对文本友好、能用 POST 请求提交的协议，在任何语言里都容易开发。在这个项目里我因此选了 Influx line protocol，因为它用代码拼装起来实在太简单。

基本的 Influx line protocol 可以这样解释：

```
watersoftner,deviceid=water-softner ping_distance=30 1653427945200300600

  |          -------- --------------- —---------------   |
  |             |                            |           |
  |             |                            |           |
+-----------+--------+------------------+---------+--+---------+
|measurement|,tag_set|                  |field_set|  |timestamp|
+-----------+--------+------------------+---------+--+---------+
```

在代码里可以这样表达：

```
text = "watersoftner,deviceid=water-softner ping_distance=" + String(measured_cm);
httpResponseCode = http_grafana.POST(text);
```

（源代码和 3D 设计可以在[这个 GitHub 仓库](https://github.com/willie-engelbrecht/ESP32-watersoftner)里找到。）

我用这个指标在 Grafana 里做查询，用的是 PromQL 语言：

下面是我如何配置它在测量值超过 30 cm 时发出告警：

这就是告警触发后出现在我收件箱里的内容：

> 💡 **译注**：这里有个容易被忽略的细节——写入用 Influx line protocol，查询却用 PromQL。原因是 Grafana Cloud Metrics 在入口层做了协议转换，把各条写入源统一落到同一种时序存储上，对外再暴露 Prometheus 兼容的查询接口。所以「用 Influx 协议写、用 PromQL 读」完全合法，而且往往是嵌入式设备最省事的选择：设备端只要能拼字符串发 HTTP 就行，不必实现 remote write 的 protobuf 与 snappy 压缩。

## 成功！

多亏了 Grafana Cloud，我再也不会忘记及时换盐了。我家人的皮肤、我们的管道和电器都很感激，而且我以后也不用担心为硬水损坏掏维修费。我很享受研究和搭建这个项目的过程。它让我看到了 ESP32 社区的价值，也看到了与 Grafana Cloud 集成有多简单。我已经在琢磨下一个项目了：统计我家狗一天里进出狗门多少次。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 和看板最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **采样频率应由物理过程决定，而不是由工具能力决定**：盐位一个月才走 30 cm，两小时一采已经远超需求；把间隔定得比这更密，只是无谓地烧电池。
- **深睡眠循环是电池类传感器项目的基本结构**：唤醒→测量→上报→睡眠，单次在线的时长决定了功耗，而不是上报频率本身。
- **协议选择看设备端成本**：Influx line protocol 是一行字符串，MCU 上不需要 protobuf/snappy；Prometheus remote write 更标准，但对 15 美元的设备来说过重。
- **阈值线要画在「还来得及」的位置**：30 cm 告警、35 cm 见底，中间留出的 5 cm 就是补救窗口。
- **可观测性栈的复用价值**：同一套 Grafana Cloud + 统一告警，既能监控集群也能监控盐罐，差别只在指标从哪来。
