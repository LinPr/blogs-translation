# 日本航天机构如何用 Grafana 实时监控其首次登月

> 原文标题：How Japan’s space agency used Grafana to monitor its first moon landing in real time
> 原文链接：https://grafana.com/blog/how-japans-space-agency-used-grafana-to-monitor-its-first-moon-landing-in-real-time/
> 发布日期：2024-08-02

---


## 核心要点

- SLIM 大约有 50 个加热器，它们自主控制，但监控其占空比（duty cycle）很重要，Nakahira 解释道
- Nakahira 说 SLIM 有两个主推进器与 12 个较小的推进器，仪表盘左侧的布局就反映了这种结构
- 当日本航天机构 JAXA 在 1 月着手实现其首次月球着陆时，目标不只是把 SLIM（Smart Lander for Investigating Moon）探测器送上月面
- JAXA 这个双重历史性时刻发生在 2024 年 1 月 19 日，日本成为第五个把探测器送上月球的国家
- 计划还要求它落在预定目标 100 米范围之内——这将是全球首次「精准」月球着陆

## 导读

当日本航天机构 JAXA 在 1 月着手实现其首次月球着陆时，目标不只是把 [SLIM（Smart Lander for Investigating Moon）](https://global.jaxa.jp/projects/sas/slim/)探测器送上月面。计划还要求它落在预定目标 100 米范围之内——这将是全球首次「精准」月球着陆。（全文分 3 个小节展开。）

---

JAXA 这个双重历史性时刻发生在 2024 年 1 月 19 日，日本成为第五个把探测器送上月球的国家。在地球上，该机构的研究人员与工程师用 [Grafana 仪表盘](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=body-txt)实时监控了整个操作，追踪 SLIM 的关键功能，包括导航、加热器状态与着陆机动。

在[一场 GrafanaCON 2024 演讲](https://grafana.com/events/grafanacon/2024/grafana-used-to-monitor-japan-slim-moon-lander/?pg=how-japans-space-agency-used-grafana-to-monitor-its-first-moon-landing-in-real-time&plcmt=in-text)中，JAXA 宇宙科学研究所（ISAS）副主任研究员 Satoshi Nakahira 重点介绍了该机构的部分工作，讨论了其可观测性系统，并分享了月球着陆期间所用仪表盘的示例。

他说，Grafana「在我们的任务中扮演了重要角色」。

*说明：JAXA 在 GrafanaCON 2024 的演讲现已可点播观看。你可以在下方 YouTube 上查看完整演讲。*

## 助推器已点火

JAXA 用一个内部工具观察数据，Nakahira 说该工具有几个问题。「字符太多了，找某个特定参数并不容易，」他说。此外，它是以单体软件方式构建的，因此维护或新增功能都很困难。

引入 Grafana 帮助 JAXA 观察 SLIM 科学探测设备采集的各类遥测数据。

Nakahira 把数据分成两类：

- **Housekeeping 数据（内务数据）**：涵盖监控航天器实时健康与功能的基本指标，例如电压、电流、温度、姿态、位置、速度、加速度、状态标志与计数。
- **科学数据（Scientific data）**：包括图像、频谱图与突发式时间序列，这些数据在更慢的时间尺度上分析。

Nakahira 说内务数据「类似于你在 IoT 设备中看到的东西」，但有一个关键区别：IoT 系统从大量设备采集少量遥测，而 JAXA 的探测设备从一台大型设备采集海量遥测。

「数据内容仍然相似，所以受 IoT 启发，我们把 Grafana 集成到空间探测器运营中，以增强可观测性，」他说。

JAXA 在 Grafana 中使用 InfluxDB 作为数据源，并使用一个 API 来完成图像生成所需的计算。在 InfluxDB 前面，团队用 Python 写了一个数据接收器。「我们相当轻松地搭起了整套系统，可视化能力从简单图表到细致图表都非常广，」他补充道。

## JAXA 的一大步——以及其查询能力

配合 Quick Look System，JAXA 构建并使用了 10 多个 Grafana 仪表盘来监控 SLIM 的各个子系统（例如电源与导航），以及针对三个主要阶段的独立仪表盘：发射、运行与巡航。

总体而言，Nakahira 说 Grafana 为 JAXA 提供了宽广的[可视化能力](https://grafana.com/docs/grafana/latest/panels-visualizations/?pg=blog&plcmt=body-txt)，从简单的 gauge 到 xy 图、时间序列面板与柱状图都有。他补充说，该机构团队创建的仪表盘「很受好评、视觉上也令人印象深刻」。Nakahira 还表示，编辑仪表盘「很直接——甚至在任务执行期间也能做」。

他解释说，对团队而言真正的「游戏规则改变者」是 Grafana 的变量（variable）特性。它让他们能在采集到的成千上万条时间序列中轻松定位并展示特定遥测数据。他们使用参数与两种查询变量——**textbox** 与 **query**——来在 Grafana 中跨多个图表过滤数据。

## 超凡脱俗的仪表盘

Nakahira 分享了 SLIM 月球着陆前夕 JAXA 控制室内部的视频，指出其中使用 Grafana 仪表盘的位置。例如在下图所见的墙上，一台显示器展示着实时 Grafana 仪表盘，该画面在任务期间于 YouTube 上直播。「在这个关键阶段，控制室与 YouTube 观众在同一时间看着同一个 Grafana 仪表盘，」Nakahira 说。

以下是帮助 JAXA 团队创造历史的部分仪表盘：

### 巡航阶段的导航系统

Nakahira 说这个仪表盘通过把 InfluxDB 与 Grafana 相连就轻松搭起来了。各面板监控：

- 系统状态
- 错误或警告状态
- 地面处理产生的日志消息
- 姿态（在空间中的朝向）、大气变化与太阳角度

### 加热器状态

Nakahira 说这个仪表盘很重要，「因为仪器可能被太空中的极低温度损坏」。

它是可滚动的，在他展示的内容下方还有好几页信息。该仪表盘让团队成员能观察与电源相关的指标，例如发电量与用电量。他说左上角的堆叠图「为每个组件的总功耗提供了清晰视图」。

SLIM 大约有 50 个加热器，它们自主控制，但监控其占空比（duty cycle）很重要，Nakahira 解释道。他说状态时间线（state timeline）面板（中右侧）让这项任务变得容易，因为它能让团队成员把它与上文截图中间那些监控温度的表图做对比。

### 推进器与机动

Nakahira 说 SLIM 有两个主推进器与 12 个较小的推进器，仪表盘左侧的布局就反映了这种结构。右上角的 gauge 显示 SLIM 推进器与电池的剩余燃料。其下方，3D 图像监控 SLIM 相对太阳与地球的姿态。「它由 Python API 实现，图像通过 [trimesh](https://trimesh.org/) 或 [pyrender](https://pyrender.readthedocs.io/en/latest/) 库做离线渲染生成，」他说。

### 着陆

下面是月球着陆期间实时仪表盘的样子（Nakahira 的演讲中数据是动态变化的）。它与上图类似，但右下角的面板不同。那张新图横轴为距离、纵轴为姿态。飞行线是 SLIM 实际规划轨迹，红色部分高亮显示过去五分钟内的实际轨迹。

在下方右侧的面板中，JAXA 团队能够观察 SLIM 接近并着陆月面的过程。

想了解更多关于 JAXA 未来任务、发射与其他项目，请访问该机构的[官方网站](https://global.jaxa.jp/)。

想把你的 Grafana 故事与仪表盘分享给社区？给我们写信：stories@grafana.com。

下图示意 JAXA 这套监控系统的数据链路与两类数据分流：

```
   SLIM 探测器 / 科学探测设备
   ┌──────────────────────────────────────────────┐
   │ telemetry                                    │
   │  ┌────────────────────┐ ┌──────────────────┐ │
   │  │ Housekeeping 数据  │ │ 科学数据         │ │
   │  │ 电压/电流/温度     │ │ 图像/频谱图      │ │
   │  │ 姿态/位置/速度     │ │ 突发时间序列     │ │
   │  │ 状态标志/计数      │ │ （慢时间尺度）   │ │
   │  └─────────┬──────────┘ └────────┬─────────┘ │
   └────────────┼─────────────────────┼───────────┘
                │ 少量设备 × 海量遥测  │
                ▼                     ▼
      ┌──────────────────┐   ┌──────────────────┐
      │ Python 数据接收器│   │ 离线分析         │
      └────────┬─────────┘   └──────────────────┘
               ▼
      ┌──────────────────┐         ┌────────────────────┐
      │ InfluxDB         │◀────────┤ Python API         │
      │ （Grafana 数据源）│         │ 轨迹/3D 姿态计算   │
      └────────┬─────────┘         │ trimesh/pyrender   │
               │                   └─────────┬──────────┘
               ▼                             │
      ┌──────────────────────────────────────▼──────┐
      │ Grafana（Quick Look System）                │
      │  10+ 仪表盘：发射 / 巡航 / 运行             │
      │  子系统：电源、导航、加热器、推进器         │
      │  变量：textbox + query 过滤上万条 series    │
      └──────────────────┬──────────────────────────┘
                         ▼
        ┌────────────────────────────────────┐
        │ 控制室大屏  +  YouTube 直播观众    │
        │ （同一时刻看同一个仪表盘）         │
        └────────────────────────────────────┘
```

> 💡 **译注**：这篇最有意思的技术点是 Nakahira 对「IoT 类比」的修正：IoT 是**多设备、少遥测**，而探测器是**单设备、海量遥测**。这个差异直接决定了查询设计——不是按设备维度筛选，而是在成千上万条 series 中按参数名精确捞取，所以文中把 Grafana 的变量特性称为「game-changer」，而不是图表类型。另外「仪表盘编辑可在任务期间进行」这点在航天场景下比看起来更重要：飞行阶段无法停机，能在线改面板而不中断监控是硬需求。

---

## 总结

**关键结论**

- SLIM 大约有 50 个加热器，它们自主控制，但监控其占空比（duty cycle）很重要，Nakahira 解释道
- Nakahira 说 SLIM 有两个主推进器与 12 个较小的推进器，仪表盘左侧的布局就反映了这种结构
- 当日本航天机构 JAXA 在 1 月着手实现其首次月球着陆时，目标不只是把 SLIM（Smart Lander for Investigating Moon）探测器送上月面

**行文脉络**

- 助推器已点火
- JAXA 的一大步——以及其查询能力
- 超凡脱俗的仪表盘

*（本段由正文结构与核心要点自动整理。）*
