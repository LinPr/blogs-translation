# 用 Grafana 与 Grafana Loki 监控智慧城市 IoT 设备：Fuelics 可观测性栈内幕

> 原文标题：Monitoring smart city IoT devices with Grafana and Grafana Loki: Inside the Fuelics observability stack
> 原文链接：https://grafana.com/blog/monitoring-smart-city-iot-devices-with-grafana-and-grafana-loki-inside-the-fuelics-observability-stack/
> 发布日期：2022-08-09

---

## 核心要点

- Fuelics 用电池供电的窄带 IoT（NB-IoT）传感器在边缘采集燃油、水位、垃圾与停车位容量，单次智慧城市部署的传感器数量可达数千台。
- 除测量值外，团队还采集设备健康、网络状态等可观测性数据——没有这些，数千台无人值守设备等于黑盒。
- 数据在传感器内采集、由固件处理、经窄带网络送上云，由 Grafana Loki 的 pipeline 在传输过程中解析。
- 因为链路高度异步，团队利用了 Loki 可调整数据时间戳的能力，保证数据按正确的时间序列顺序落库。
- 解析时只保留数据流必需字段，用尽可能低的 cardinality 来优化存储成本。
- Grafana dashboard 上大量使用正则表达式与 transformation 构造可视化所需结构；跨 panel 的事件关联则用来在数据发给客户前校验测量正确性。

## 导读

这是一篇 GrafanaCONline 2022 的用户案例，讲的是希腊公司 Fuelics 如何给部署在沙漠油罐、地下井盖这类「难接近、没电源」位置的传感器建立可观测性。真正值得看的是他们在 Loki 上做的两个取舍：一是因为边缘到云的链路是异步的，必须靠调整时间戳把乱序的数据点按正确顺序落库；二是解析时只用最低 cardinality，避免为每个传感器开一条数据流把存储成本炸掉。最后 dashboard 承担的角色也不只是「看数」，而是用 panel 之间的事件关联系做测量结果的交叉校验。

---

面向未来的智慧城市，监控燃油、水位这类基础设施指标对优化运营至关重要。[Fuelics PC](https://www.fuelics.com/) 设计并部署电池供电的窄带 IoT（NB-IoT）传感器，在边缘侧监测燃油、水、垃圾乃至停车位容量，然后把数据传到云端，便于查看与监控。

在最近一场 GrafanaCONline 2022 演讲[「用 Grafana 与 Grafana Loki 监控电池供电的 NB-IoT 传感器」](https://grafana.com/go/grafanaconline/2022/monitoring-battery-operated-nbiot-sensors-use-case/?pg=blog&plcmt=body-txt)（现已[可点播观看](https://grafana.com/go/grafanaconline/2022/monitoring-battery-operated-nbiot-sensors-use-case/?pg=blog&plcmt=body-txt)）中，Fuelics 合伙人兼云与平台负责人 Ioannis Nikolau 与运维工程师 Marios Klavdianos 分享了他们的团队如何用 Grafana Loki 汇集来自 NB-IoT 传感器的可观测性数据，并用 Grafana dashboard 把这些数据、以及面向客户的测量洞察可视化出来。

### 用 Grafana Loki 取回 IoT 可观测性数据

Fuelics 的传感器在边缘提供可靠、灵活的数据采集能力。它们可以部署在难以接近或没有供电的区域——比如沙漠里的一个油罐，或者地下井里的水位记录仪。除了采集每台传感器的测量数据，这支位于希腊的团队还采集用于监控设备健康、网络状态与测量过程的数据。「这是我们必须掌握的关键信息，用来监控设备；在一次智慧城市部署中，这类设备的数量可能多达数千台，」Nikolau 说。

数据在传感器内被捕获，由固件处理，再通过窄带网络送到云端。「我们想找一种与部署方式无关的办法来汇集所有这些信息，主要目的是可观测性，同时还要保留能支撑我们所有项目业务需求的灵活性，」Nikolau 说。这把他们引向了 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)。

借助 Grafana Loki 的 pipeline，Fuelics 团队可以在数据从边缘传向云端的过程中解析每台传感器产生的日志。这个过程高度异步，因此他们利用了 Grafana Loki 可以调整数据时间戳的能力，确保数据按正确的时间序列顺序写入。为了优化数据存储，他们在解析时使用尽可能低的 cardinality，只把数据流必需的信息纳入进来。「而在 [Grafana dashboard](https://grafana.com/blog/2022/06/06/grafana-dashboards-a-complete-guide-to-all-the-different-types-you-can-build/?pg=blog&plcmt=body-txt) 这一层，我们大量使用正则表达式和 transformation 来构造 dashboard 可视化所需的结构，」Nikolau 说。

下图是这条链路：传感器负责产生与处理数据，Loki 在数据入云的过程中完成解析与时间戳校正，dashboard 再做结构转换与呈现。

![Fuelics 的数据流：NB-IoT 传感器在边缘采集并预处理，经窄带网络上云后进入 Loki pipeline，在那里解析字段、校正时间戳并按低 cardinality 归入数据流，最后由 Grafana dashboard 用正则与 transformation 重塑结构。](/images/posts/grafana/984-monitoring-smart-city-iot-devices-with-grafana-and-grafana-loki-inside-the-fuelics-observability-stack/01-data-flow.svg)

这一切让团队能够高效地从边缘数千台传感器汇集可观测性数据，并把它们汇聚到云中，通过 Grafana dashboard 可视化。

> 💡 **译注**：为什么「异步链路」必须配上「可调整时间戳」？Loki 默认用日志到达（ingest）的时间做索引，而 NB-IoT 的传输延迟、重连、批量补传会让同一台传感器的数据点乱序到达。如果按到达时间落库，同一个传感器的时间线会被打散，LogQL 的 `rate()`、range 查询和 dashboard 上的折线就会抖动甚至断点。允许写入方显式指定时间戳，等价于把「事件发生时间」而不是「事件被我看到的时间」作为时间轴，这在边缘设备场景里是正确性前提，而不只是体验优化。

### 用 Grafana dashboard 统一可观测性数据

Fuelics 团队使用各式各样的 [Grafana dashboard](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=body-txt) 来可视化测量值、跟踪电池寿命与容量这类设备指标，并交叉核对事件，以确保准确性并监控传感器健康。

这些 Grafana dashboard 最有价值的能力之一，是可以在 panel 之间交叉关联事件。举例来说，如果运动检测告警 panel 出现尖峰，他们可以把这条信息与燃油液位这样的另一个数据点关联起来，从而确认油罐确实被重新加注过。「我们就是这样在数据被发送到 web 应用、供客户查看之前，复核校准参数是否被正确实施、测量是否准确的，」Klavdianos 说。

因为能通过 Grafana Loki 采集到如此多的数据，每个 dashboard 都能为单台传感器展示 7 天时间窗口内的许多数据点。随后数据会被简化，通过一个 web 应用分享给客户，提供准确的测量值以及关于所跟踪资源的洞察。Klavdianos 说，Grafana「是我们频繁检查测量正确性、准确性以及总体监控每台传感器行为的一个非常有用的方式」。

*[观看完整场次](https://grafana.com/go/grafanaconline/2022/monitoring-battery-operated-nbiot-sensors-use-case/?pg=blog&plcmt=body-txt)，了解 Fuelics 如何用 Grafana dashboard 管理大规模传感器部署。我们 [GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt) 的所有场次现在都可点播观看。*

---

## 总结

- **边缘可观测性是「设备 + 网络 + 测量」三件事**：Fuelics 采集的不只是油量水位，还包括设备健康与网络状态。数千台无人值守设备如果只看测量值，出问题时会无从判断是传感器坏了、网络断了，还是真的没油了。
- **Loki 在这里被当作通用数据通道用**：它接收的不是「应用日志」，而是传感器固件产生的结构化日志。pipeline 负责解析，时间戳可调负责保序，低 cardinality 负责控成本——这三件事凑齐，Loki 才能当 IoT 数据总线。
- **cardinality 是成本阀门**：解析时只把数据流必需字段做成 label，其余留在日志行里。否则「每台传感器一条流」会让流数量随设备数线性膨胀。
- **dashboard 不只是展示层，也是校验层**：用 panel 之间的事件关联（运动检测尖峰 vs 燃油液位上升）来反推「油罐被加注过」，这是在数据交付给客户之前的一道人工质检。
- **适用边界**：这套方案适合「点位分散、更新频率不高、以趋势和事件为核心」的场景。如果要求秒级高频采样或强一致时序，NB-IoT 的带宽与异步特性本身就会成为瓶颈。
