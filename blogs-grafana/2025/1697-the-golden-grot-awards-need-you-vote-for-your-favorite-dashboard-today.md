# Golden Grot 大奖需要你：今天就来投票选出你最喜欢的 Dashboard！

> 原文标题：The Golden Grot Awards need you: Vote for your favorite dashboard today!
> 原文链接：https://grafana.com/blog/the-golden-grot-awards-need-you-vote-for-your-favorite-dashboard-today/
> 发布日期：2025-03-13

---


## 核心要点

- Kenny Chen 开发了一个 Grafana Dashboard，监控 EA App 超过 200 个核心错误指标，实现快速、直觉式的问题检测
- 借助托管在树莓派上的 Dashboard，他跟踪 550 加仑集水系统中实时收集的雨量，提供更全面的天气洞察，并监控 LoRaWAN 传感器自身的实时网络健康
- 没错——2025 Golden Grot 大奖正在火热进行中，在 11 周的报名与两周的内部评审之后，我们很高兴公布今年的入围者
- Golden Grot 大奖的公开投票从现在开始，持续到3 月 14 日周五，所以留给你表态的时间不多了
- 每个类别的大奖得主将在 GrafanaCON 2025 的舞台上接受庆祝——这是我们一年中最大的社区活动，将于 5 月 6-8 日在西雅图举行

## 导读

又到了一年一度我们敞开大门、迎来社区中最优秀的一些 Grafana Dashboard 的时候。（全文分 2 个小节展开。）

---

没错——[2025 Golden Grot 大奖](https://grafana.com/golden-grot-awards/?pg=blog&plcmt=body-txt)正在火热进行中，在 11 周的报名与两周的内部评审之后，我们很高兴公布今年的入围者。一如往年，我们希望你能参与进来。

Golden Grot 大奖的公开投票从现在开始，持续到**3 月 14 日周五**，所以留给你表态的时间不多了。继续往下读，了解 Personal 与 Professional 两个类别的入围者以及他们的出色作品。然后，我们希望你能为最喜欢的 Dashboard [投上一票](https://grafana.com/golden-grot-awards/?pg=blog&plcmt=body-txt)！

> 💡 **译注**：分设 Personal 与 Professional 两个类别，是因为两者的评判标尺不同：个人作品看的是用有限数据源讲清一个问题的巧思（树莓派、LoRaWAN、摩托车自带的私有 API），专业作品看的是多数据源整合、权限与可维护性、对团队决策的真实影响。混在一起比，业余作品几乎必然输在数据规模上，也就失去了让社区看到「小数据源也能做出好 Dashboard」的意义。

每个类别的大奖得主将在 [GrafanaCON 2025](https://grafana.com/events/grafanacon/?pg=blog&plcmt=body-txt) 的舞台上接受庆祝——这是我们一年中最大的社区活动，将于 5 月 6-8 日在西雅图举行。

[为 Golden Grot 大奖投票](https://grafana.com/golden-grot-awards/?pg=blog&plcmt=body-txt)

## Personal 类别入围者

### Ruben Fernandez：展示国际空间站（ISS）的实时数据

![](https://grafana.com/media/blog/2025/03/golden-grot-finalists/golden-grot-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

Ruben Fernandez 构建了一个专属于国际空间站（ISS）的交互式 Grafana Dashboard，其中包含实时位置地图、NASA 直播视频流，以及关于站上宇航员、高度、速度与对接航天器的详细信息。他用多次 API 调用、Python 与 Prometheus 采集并展示 ISS 数据，同时让用户能查询空间站在自己所在位置何时可见。

"光看着这个 Dashboard，你就能真切感受到投入其中的对太空探索的热情，"我们的一位评委说。"我很喜欢它的交互性——这正是那种我会想分享给朋友、只为说一句'看看我发现的这个酷东西'的作品！"

*Ruben 的完整 Dashboard 可在* *[这里](https://goldengrotshow.grafana.net/d/de70axx5f5ybkc/iss)* *访问（用户名是* *`goldengrotshow`*，*密码是* *`Goldengrot2025`**）。*

### Martin Ammerlaan：采集电动摩托车的指标

![](https://grafana.com/media/blog/2025/03/golden-grot-finalists/golden-grot-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

Martin Ammerlaan 为他的纯电动 Zero Motorcycles SR/S 构建了一套基于 Grafana 的完整监控系统。他的系统采集细致的能耗指标，包括行驶距离与荷电状态（state-of-charge）变化，为摩托车的效率与性能提供宝贵洞察。

评委们尤其称赞 Martin 把摩托车自身的 API 端点用作数据源。

"这个 Dashboard 真正打动我的是 Martin 如何接入摩托车的 API——其中包含的数据比 App 里能看到的要多得多，"一位评委说。"通过深挖所有这些额外信息并想出一套聪明的组织方式，Martin 造出了一个把摩托车指标转化为超级有用洞察的 Dashboard。"

### Roland：衡量空间天气条件的影响

![](https://grafana.com/media/blog/2025/03/golden-grot-finalists/golden-grot-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

Roland 开发了一个专注空间天气与业余无线电短波传播 KPI 的 Grafana Dashboard。在过去 3 年多里，这个 Dashboard 让 Roland 得以分析空间天气条件与太阳活动周期对全球短波无线电通信的影响，改善了业余无线电爱好者与专业人士的预测能力与运营效率。

"每个 panel 都塞满了有用的 tooltip，让浏览复杂数据、理解它们变得轻松，"一位评委指出。"我喜欢那些不止于展示数字的 Dashboard——它们应该引人入胜，并提供我在别处找不到的洞察。这个正好做到了，既有信息量，探索起来又令人兴奋。"

*Roland 的完整 Dashboard 可在* *[这里](https://grafana.gafner.net/d/kAZyp6bMz/solar-indices-and-ham-radio-propagation?orgId=1&from=now-7d&to=now)* *访问。*

### Nik Hawks：监控年度降雨量并提供天气洞察

![](https://grafana.com/media/blog/2025/03/golden-grot-finalists/golden-grot-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

Nik Hawks 构建了一个 Grafana Dashboard，用 LoRaWAN 传感器监控圣地亚哥的年度雨水收集情况——那是一台结合气象站与液面距离测量的传感器。借助托管在树莓派上的 Dashboard，他跟踪 550 加仑集水系统中实时收集的雨量，提供更全面的天气洞察，并监控 LoRaWAN 传感器自身的实时网络健康。

除了自己个人使用，Nik 的作品还引起了附近居民的关注，并至少激励了一位邻居去研究自家物业的雨水储存。

"这个 Dashboard 真正让我眼前一亮的是它背后的社区属性，"一位评委说。"我喜欢这样一群邻居用 Grafana 一起来监控他们所处环境的想法。这是数据把人聚在一起的好例子。"

*Nik 的完整 Dashboard 可在* *[这里](https://grafana.meteoscientific.com/public-dashboards/e6bd9074e3ad4fad935bbcacb510059b)* *访问。*

### Brian Davis：跟踪家庭能耗

![](https://grafana.com/media/blog/2025/03/golden-grot-finalists/golden-grot-5.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

Brian Davis 创建了一个 Dashboard 来监控家中的用电量、太阳能发电量以及 Tesla Powerwall 电池使用情况。他用 Home Assistant 从 Powerwall 拉取数据并导出到 Prometheus，再在 Grafana 中可视化，从而实时洞察用电模式、各电器能耗以及可提升效率的机会。

"这个 Dashboard 关于用电的信息非常密集，"一位评委说。"我喜欢 Brian 能用这些信息不仅降低能耗与开销，还建立起对能源使用本身更深入的理解。"

## Professional 类别入围者

### Grant Chase：监控实时与历史污水处理过程数据

![](https://grafana.com/media/blog/2025/03/golden-grot-finalists/golden-grot-6.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

Grant Chase 开发了一个 Grafana Dashboard，他与 Morro Bay 污水处理厂的团队用它来监控实时与历史过程数据。它整合了 SCADA 系统 PLC 采集的数百个传感器、电机与分析仪的数据，以及用于工艺控制与合规的实验室数据。该 Dashboard 还通过 MQTT 与 InfluxDB 跟踪五个厂外污水提升泵站，并动态调整数据分辨率以支持精确到秒的分析。凭借友好的界面与直觉式的组织方式，它为操作员提供实时 KPI、嵌入式显微镜视频分析，以及通往详细历史数据 Dashboard 的无缝跳转。

这个 Dashboard 已成为整个团队的关键工具，通过把多个数据源整合到单一可访问平台，提升了运营效率与合规性。

"这个 Dashboard 是 Grafana 如何高效集中数据的好例子，"一位评委说。"我也很喜欢 Grant 为各子区域做的下钻功能，以及用变量让探索更轻松。"

### Clement Poiret：展示制造工厂的设备综合效率

![](https://grafana.com/media/blog/2025/03/golden-grot-finalists/golden-grot-7.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

Clement Poiret 在 Sonceboz 开发了一个 Grafana Dashboard，用于监控制造工厂的设备综合效率（OEE），实时洞察生产线与停机情况。该 Dashboard 整合了六个数据源，包括 InfluxDB、SQL 与 REST API，提供生产性能的集中视图。它面向生产经理、技术员、工程师与高管，增强了运营可见性，让团队能快速响应问题并优化工厂绩效。

"我觉得这个非常惊艳——它实际上在监控一整座工厂，"一位评委指出。"数据源与 panel 的多样性很棒，那个实时 3D Dashboard 尤其让我印象深刻。"

### Pablo Peiretti：跟踪云基础设施与应用性能

![](https://grafana.com/media/blog/2025/03/golden-grot-finalists/golden-grot-8.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

Pablo Peiretti 开发了一套基于 Grafana 的监控框架，与公司的云生态无缝集成，自动跟踪基础设施与应用性能。该系统获取已部署资源的目录，并从 Azure Monitor 拉取实时指标，确保对公司云应用持续可见。此外，Pablo 在 Dashboard 中集成了一个 "End of Life" API，用于监控各组件的版本与支持状态，从而加强主动维护与合规。

"我很喜欢这个 Dashboard 背后的故事，"一位评委说。"尽管表面上它只是一个相对简单的云基础设施监控 Dashboard，但它是用 as-code 实践的方式开发出来的，这与 Grafana 当前的重心高度一致，而且显然已经为 Pablo 的组织带来了巨大收益。"

### Kenny Chen：为 EA App 实现问题检测

![](https://grafana.com/media/blog/2025/03/golden-grot-finalists/golden-grot-9.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

Kenny Chen 开发了一个 Grafana Dashboard，监控 EA App 超过 200 个核心错误指标，实现快速、直觉式的问题检测。该 Dashboard 把指标组织成结构化行，各 panel 展示跨 App 版本的实时错误率、历史对比与回归分析。一个关键创新是颜色编码可视化，它简化了对复杂数据的解读，让团队快速评估 App 健康度。

这个 Dashboard 显著提升了 EA 检测与响应问题的能力，把识别时间从数周缩短到数小时，同时防止严重错误触达用户。这种精简的做法培育了数据驱动决策的文化，让开发者能对线上 App 的表现负起全责。

"这是一个设计得非常好的 Dashboard，用颜色编码快速传达系统状态，"一位评委说。"即使有数百个指标，Kenny 依然让一切都保持直觉，让人一眼就能看出是不是哪里不对。"

### Brian Davis：监控 Web 门户数据库的复制延迟

![](https://grafana.com/media/blog/2025/03/golden-grot-finalists/golden-grot-10.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

Brian Davis 创建这个 Dashboard 是为了监控 Red Canary 主要 Web 门户数据库的复制延迟。这个问题可能波及整个应用，如今通过一个俏皮但实用的 UI 就能即时识别（用户看到的不是简单的"是"或"否"，而是 "Gettin' Laggy" 或 "Super Laggy" 之类的回答）。

对于需要更深洞察的人，该 Dashboard 整合了来自 Amazon CloudWatch 与两个 Prometheus 集群的数据，展示数据库负载、错误率、CPU 使用率、部署历史与 HTTP 请求速率等关键指标。通过把所有信息汇聚到单一视图，工程师能快速关联趋势、定位延迟根因——无论是 CPU 高企、I/O 增加还是最近的部署。

"我很喜欢这个 Dashboard 的做法：用大字号在顶部为非工程人员提供简单答案，告诉他们出了什么状况；下面则是更细致的指标供工程师排查，"一位评委指出。"总的来说，是一个有好故事的优秀 Dashboard。"

下图示意该 Dashboard 的信息分层思路：

```
 ┌──────────────────────────────────────────────────────┐
 │  顶部：大字号、颜色编码的结论                        │
 │   「Super Laggy」 / 「Gettin' Laggy」 / 「All Good」  │
 └──────────────────────────────────────────────────────┘
                        ▼  非工程人员看到这里就够了
 ┌──────────────────────────────────────────────────────┐
 │  中部：关键指标趋势                                  │
 │   复制延迟 │ 数据库负载 │ 错误率 │ CPU 使用率        │
 └──────────────────────────────────────────────────────┘
                        ▼  工程师从这里往下钻
 ┌──────────────────────────────────────────────────────┐
 │  底部：上下文数据                                    │
 │   CloudWatch │ Prometheus ×2 │ 部署历史 │ HTTP QPS   │
 └──────────────────────────────────────────────────────┘
```

把"结论"和"证据"分层放在同一页，是这个 Dashboard 被评委称赞的核心——它同时服务了两种完全不同的读者。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、Dashboard 等等最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- Kenny Chen 开发了一个 Grafana Dashboard，监控 EA App 超过 200 个核心错误指标，实现快速、直觉式的问题检测
- 借助托管在树莓派上的 Dashboard，他跟踪 550 加仑集水系统中实时收集的雨量，提供更全面的天气洞察，并监控 LoRaWAN 传感器自身的实时网络健康
- 没错——2025 Golden Grot 大奖正在火热进行中，在 11 周的报名与两周的内部评审之后，我们很高兴公布今年的入围者

**行文脉络**

- Personal 类别入围者
- Professional 类别入围者

*（本段由正文结构与核心要点自动整理。）*
