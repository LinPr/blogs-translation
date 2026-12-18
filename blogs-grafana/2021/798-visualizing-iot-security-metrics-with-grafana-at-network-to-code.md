# 在 Network to Code，用 Grafana 可视化 IoT 安全指标

> 原文标题：Visualizing IoT security metrics with Grafana at Network to Code
> 原文链接：https://grafana.com/blog/visualizing-iot-security-metrics-with-grafana-at-network-to-code/
> 发布日期：2021-11-24

---

## 核心要点

- IoT 设备（摄像头、打印机、智能插座）为赶上市时间普遍缺乏安全能力，而安全指标本身难以度量，两者叠加让 IoT 安全追踪格外困难。
- Network to Code 的 Xenia Mountrouidou 博士用开源方案 **IoT Spy** 解决这个问题：一套 tcpdump 流式采集 + 可视化 IoT 安全指标的工具。
- IoT Spy 基于 Telegraf–InfluxDB–Grafana（TIG）栈，采集 tcpdump 数据、按 MAC 地址生成元数据、写入 InfluxDB，再由 Grafana 仪表盘呈现。
- 跟踪的指标只有四类：入向连接数、出向连接数、活跃服务数（开放端口）、以及每台设备的数据包统计。
- 仪表盘组合使用概率 CDF、直方图、时序图和透视表，对应探索性数据分析框架的「找模式、提关键变量、检测异常」三步。
- 可视化最终产出的是**每台设备的被入侵概率分数**；后续工作聚焦 Z 分数（偏离均值的程度）与把实现泛化成 Telegraf 插件。

## 导读

IoT 安全的尴尬之处在于：设备出厂就带着一堆开放端口，而「安全」又不是系统里的某个单一特性，很难像 CPU 使用率那样直接量出来。这篇短文介绍了 Network to Code 的 Dr. X 如何把这个问题转化为可测量的指标——连接数、开放端口、包统计——再用 Telegraf、InfluxDB 与 Grafana 串成一条从 tcpdump 到概率分数的链路。读完你能理解「用流量侧数据推断设备是否失陷」这套思路的构造方式，也能看清它当前的能力边界。

---

随着家庭、办公室和工业网络中的联网设备数量呈指数级增长，保障 IoT 设备安全已成为我们日常生活的重要组成部分。然而，我们的网络摄像头、打印机和智能插座往往因为上市节奏太快而缺少安全特性，使它们格外容易受到攻击。而由于安全指标本身就难以评估，追踪 IoT 设备的安全状况正变得越来越有挑战性。

[Network to Code](https://www.networktocode.com/) 的网络自动化工程师 Xenia Mountrouidou 博士（大家叫她 Dr. X）在她的工作中大量思考的正是这个问题。作为工作的一部分，Dr. X 为客户设计用 Python 和 Ansible 自动化网络工作流的方案。这些客户非常希望保护自己网络中的 IoT 设备——于是，IoT Spy 诞生了。

## 「安全是一个移动的目标」

IoT Spy 是一个开源的 tcpdump 流式解决方案，用于采集和可视化 IoT 安全指标。在 ObservabilityCon 2021 上题为[「IoT spy：用 Telegraf、InfluxDB 和 Grafana 为智能设备做安全指标」](https://grafana.com/go/observabilitycon/2021/security-metrics-smart-devices/?pg=blog&plcmt=in-text)的演讲中，Dr. X 分享了她这套开源方案里的 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=in-text) 仪表盘，如何让以全新方式可视化 IoT 安全指标成为可能。

安全指标之所以难以度量，是因为它本质上是在试图度量未知。「安全是一个移动的目标，它还是一组属性。它不是我们系统里的某个单一特性，」Dr. X 说。

> 💡 **译注**：为什么「安全指标难度量」不是一句托辞？传统监控指标（CPU、延迟、错误率）都有明确的物理量与正向语义——越低越好或越高越糟。而安全是**对抗性**的：攻击者会主动规避你的度量口径，指标一旦公开就会失效；同时「没有被入侵」既无法证伪也无法通过单点采样观测到。这就迫使实践者退一步，用**代理指标（proxy metric）**——异常连接数、非预期开放端口、包长/时序分布偏移——来间接推断风险。代价是这些指标天然带误报，因此 Dr. X 的做法是以概率分数而非布尔判定输出结论。

为绕开这些挑战，她找出了一组新颖的可跟踪安全指标。IoT Spy 可视化每台 IoT 设备的入向连接数、出向连接数、活跃服务数（开放端口）以及数据包统计。这能让监控团队较好地判断：某台 IoT 设备是在正常行为、已经成为安全入侵的受害者、还是正遭受入侵尝试。

## IoT Spy 如何工作

利用 Telegraf–InfluxDB–Grafana（TIG）栈，[IoT Spy 提供了一整套开箱即用的方案](https://github.com/mundruid/iot_spy)：采集 tcpdump 数据、基于 MAC 地址生成元数据、并把数据输出到 InfluxDB。随后这些安全指标被灌入高信息密度的 Grafana 仪表盘，其中包含概率 CDF、直方图、时序图和透视表。

下图是这条数据链路：

![IoT Spy 的 TIG 链路：tcpdump 抓包，Telegraf 解析并按 MAC 补齐设备元数据，InfluxDB 存时序指标，Grafana 出 CDF、直方图与透视表。](/images/posts/grafana/798-visualizing-iot-security-metrics-with-grafana-at-network-to-code/01-tig-flow.svg)

这些图表全部对齐到探索性数据分析框架——发现模式、提取重要变量、检测异常。

「可视化的核心是时序图。Grafana 能非常好地可视化这些时间序列，把模式展示给我们，」Dr. X 说。「表格可以展示对应框架中某些部分的变量，而概率图则是概率分布函数与累积分布函数。」

借助这些可视化，Dr. X 可以为每台设备产出概率分数，指示该设备已被入侵的可能性有多大。

*在她的演示里，一张 Grafana 仪表盘专门展示发往 IoT 设备的入向调用，用来量化安全风险。*

在演讲中，Dr. X 完整演示了她测试床中安全数据的可视化流程，测试床里放着打印机、手机、网络摄像头、音箱和智能灯这类常见的 IoT 设备。

展望未来，Network to Code 团队将聚焦于用 Z 分数展示相对均值的偏离程度，并把实现泛化为一个 Telegraf 插件——这一切都是为了让更多智能设备保持安全。Dr. X 说：「未来的工作会围绕用这些指标做更好的异常检测。」

*想进一步了解 IoT Spy 项目，并查看 Dr. X 为监控联网设备安全而创建的所有 Grafana 仪表盘，请[观看完整场次](https://grafana.com/go/observabilitycon/2021/security-metrics-smart-devices/?pg=visualizing-iot-security-metrics-with-grafana-at-network-to-code&plcmt=in-text)。我们在 [ObservabilityCON 2021](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 上的所有场次现已可点播观看。*

---

## 总结

- **思路的价值大于工具链本身。** tcpdump + Telegraf + InfluxDB + Grafana 都是常见组件，Dr. X 真正做的是把「设备是否安全」翻译成四类可采集的流量指标：入向连接、出向连接、开放端口、包统计。
- **输出是概率而非结论。** 因为安全指标只能间接推断风险，方案给的是每台设备的被入侵概率分数，配合探索性数据分析（找模式、提变量、检异常）由人做判断。
- **图表的选型跟着问题走。** 时序图看趋势与模式、CDF 与直方图看分布偏移、透视表看变量之间的对照关系——这三类图分别对应框架里的三个动作，不是随手堆的。
- **适用边界：** 方案面向可抓取流量的实验网段与内部网络，基于 MAC 地址做设备识别意味着它在设备随机化 MAC、加密流量或大规模跨网段场景下会退化；测试床规模也远小于生产 IoT 网络。
- **容易踩的坑：** 把概率分数当成告警阈值直接接入，会产生大量误报——原文强调的是辅助判断，而不是自动化处置；此外 tcpdump 全量抓包在高吞吐网段的存储与性能开销需要提前评估。
