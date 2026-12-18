# 用 Grafana 做无人机的实时追踪与管理

> 原文标题：Real-time drone tracking and management with Grafana
> 原文链接：https://grafana.com/blog/real-time-drone-tracking-and-management-with-grafana/
> 发布日期：2022-02-10

---

## 核心要点

- Grafana Live 以约 **20Hz** 的速率摄入仿真环境的传感器数据并推到面板，按 payload 大小可轻松提到约 **30Hz**。
- 遥测内容覆盖消费级/商用无人机上现成可得的那一整套：加速度计与陀螺仪、GPS 定位、旋翼转速、罗盘航向、电池与信号诊断。
- 面板分工：time series 看陀螺仪三轴角速度，Canvas（当时仍在早期开发）画 roll/pitch/yaw 姿态并承载控制按钮，Text 面板用 HTML 模式嵌实时相机画面，Geomap 显示实时位置。
- Canvas 按钮通过 remote write 下发控制指令（移动、拍照、执行特定机动），把「监督控制」也纳入可观测性栈——这是软件可观测性里没有的第四项能力。
- 硬件可观测性的「黄金三角」与软件侧近似对应：实时传感器数据 ≈ metrics，长期聚合留存 ≈ logs，阈值告警 ≈ 门限判断。

## 导读

这是一篇硬件可观测性的实验记录：Grafana Labs 的 Edge 团队用开源 3D 机器人仿真器 Webots 造了一架 DJI Mavic 2 Pro 的虚拟副本，把它的传感器数据以约 20Hz 推给 Grafana Live，再用四类面板拼出一块「能看也能动」的无人机看板。它要回答的问题是：给机器人、工业设备、IIoT 资产做观测时，软件可观测性那套 metrics/logs/traces 之外还缺什么。作者给出的答案是缺两样——实时传感器数据摄取，以及手动远程控制硬件，而后者传统上根本不属于可观测性栈。读完你能看清 Grafana 各面板在这个场景里分别承担什么，以及为什么「下行控制」是物理世界观测绕不过去的一环。

---

我们身边接入互联网、为各行业服务与公用设施供能的资产数量正以指数级增长。因此，对那些提供此类服务与公用设施的企业来说，拥有一套贴合物理硬件设备（这类设备通常以 [swarms](https://en.wikipedia.org/wiki/Swarm_robotics) 群体形态部署）的可观测性栈正变得至关重要。历史上，支撑这类应用的两大功能——实时传感器数据摄取与手动远程控制硬件——一直没有被 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 原生支持。但对物理可观测性应用而言，这两项能力又绝对不可或缺。

解决这个问题正是 Grafana Labs 内部 [Edge 团队](https://grafana.com/go/grafanaconline/2021/grafana-iot/?pg=blog&plcmt=body-txt) 的目标。

把视线放到[软件可观测性](https://en.wikipedia.org/wiki/Observability#Observability_in_software_systems)的世界（它的灵感来自动态机械系统里的系统[可观测性](https://en.wikipedia.org/wiki/Observability)概念），我们很容易在许多应用场景上画出它与硬件可观测性的对应关系：自主巡检无人机、配送机器人、制造产线设备、分布式电站等等。软件监控的「黄金三角」——metrics、logs、traces——在硬件类应用上大致对应实时传感器数据、长期聚合数据留存、基于阈值的告警。而另有一项截然不同的必需品：[监督控制（supervisory control）](https://en.wikipedia.org/wiki/Supervisory_control)，它在软件监控世界里传统上并不属于可观测性栈的主要部分。

> 💡 **译注**：为什么这里要强调「监督控制是额外的一项」？因为软件系统里「处置」几乎总是另走一条路——告警发到 OnCall，人再登机器改配置，观测与动作天然分属两个工具。物理设备不一样：无人机偏航 3°、机械臂卡住、阀门温度异常，看和动必须在同一块屏幕上完成，中间多一次工具切换，处置窗口就过去了。这也是为什么本文后半段要用 Canvas 面板上的按钮直接下发 remote write——它不是炫技，而是把「监督控制」补进本没有它的可观测性栈。原文把 sensor data / 长期留存 / 阈值告警类比成 metrics / logs / traces，只是帮助理解的近似对应，并非术语等价。

Edge 团队一直在做的项目之一，是把 Grafana 内部一些新特性以实验性、基于仿真的方式用起来。我们的目标是提升硬件类可观测性应用的可用性。

下面这个例子里，我会分享我们如何对一架仿真的 [DJI Mavic 2 Pro](https://www.dji.com/mavic-2) 无人机做实时监控与控制。大量功劳归于我的同事 [Nathan Marrs](https://github.com/nmarrs)——他在我们[全公司黑客松](https://grafana.com/blog/2022/01/14/all-about-the-grafana-labs-hackathon-2.0/?pg=real-time-drone-tracking-and-management-with-grafana&plcmt=in-text)期间完成了这些工作！

## 基础部分

为了仿真这架无人机，我们用了开源 3D 机器人仿真器 [Webots](https://cyberbotics.com/)。借助软件包里内置的一些基础样例模型、传感器与执行器，我们搭出了一个包含无人机和若干仿真现实物体的世界。内置物理引擎给了我们一条可靠的途径，去测试并开发一个非常基础的控制器，用于无人机的姿态控制与实时数据遥测。

![Webots 中 DJI Mavic 2 Pro 的实时仿真](https://a-us.storyblok.com/f/1022730/86515ac0af/droneimage4.png)

*DJI Mavic 2 Pro 无人机的实时仿真。*

我们用 [Grafana Live](https://grafana.com/docs/grafana/latest/live/?pg=blog&plcmt=body-txt) 摄取仿真环境中的实时传感器数据，以约 20Hz 的速率在面板上做可视化。要注意，视 payload 大小而定，这个速率可以轻松提到约 30Hz。数据包含大多数消费级与商用无人机上都现成可得的基础遥测信息，例如加速度计和陀螺仪数据、来自 GPS 的定位数据、旋翼转速、来自罗盘的航向信息、电池与信号诊断等等。

下图是这条链路的全貌：

![闭环的两条方向：遥测数据从仿真器经 Grafana Live 上行到面板，控制指令从面板上的 Canvas 按钮经 remote write 下行回到仿真器。](/images/posts/grafana/855-real-time-drone-tracking-and-management-with-grafana/01-loop.svg)

## 监控

一个简单的 [time series](https://grafana.com/docs/grafana/latest/panels/visualizations/time-series/?pg=blog&plcmt=body-txt) 面板被用来可视化机载陀螺仪的角速度数据。

![陀螺仪三轴角速度曲线](https://a-us.storyblok.com/f/1022730/7a70eb8feb/droneimage2.png)

下面你可以看到 [Canvas](https://github.com/grafana/grafana/tree/main/public/app/plugins/panel/canvas) 面板（当时仍在早期开发中！），用来可视化无人机的实时姿态遥测，并按 roll、pitch、yaw 给出对应的机身视角。

![无人机姿态遥测：三视图与 roll/pitch/yaw 角度](https://a-us.storyblok.com/f/1022730/89dfa055e6/droneimage6.png)

在这之上，我们把 [Text](https://grafana.com/docs/grafana/latest/visualizations/text-panel/?pg=blog&plcmt=body-txt) 面板切到 HTML 模式，用来显示仿真环境里的实时相机画面。新发布的 [Geomap](https://grafana.com/docs/grafana/latest/visualizations/geomap/?pg=blog&plcmt=body-txt) 面板则用来显示无人机的实时位置。

![仿真无人机的实时相机与位置画面](https://a-us.storyblok.com/f/1022730/322afb2b5b/droneimage1.png)

*来自仿真无人机的实时相机与位置画面。*

我们还通过 Canvas 面板（下图）上的按钮加上了 remote write 能力，用来控制无人机的移动。此外也能触发其他预先编好的动作，比如拍照或执行某个特定机动。

![总控按钮与状态指示灯：Take Picture、Return Home、Land Now](https://a-us.storyblok.com/f/1022730/0ab5d730c1/droneimage5.png)

![方向控制盘、高度与线速度表](https://a-us.storyblok.com/f/1022730/c84c539f25/droneimage3.png)

下面这段演示视频把我们上面这些零件拼在了一起，可以看到远端无人机追踪与管理看板的整体效果。借助基于 [template](https://grafana.com/docs/grafana/latest/variables/?pg=blog&plcmt=body-txt) 的查询与看板体系，再加上 Grafana 里那套灵活且健壮的原生 Live 能力，这套做法可以轻松扩展到无人机集群（也可以是任意数量的机器人、工业设备、IoT 资产等等）。

下图是同一份遥测流被拆到四类面板上的分工：

![传感器数据本身只有一份，四类面板各自负责一种读法：数值趋势、姿态与操控、视频画面、地理位置。](/images/posts/grafana/855-real-time-drone-tracking-and-management-with-grafana/02-panels.svg)

## 结论

这个简单的演示展示了可观测性工具在基于集群的资产追踪与管理场景中的威力。对大多数自动化、IIoT 与机器人应用而言，借助这类做法，来自物理世界的传感器洞察与预防性动作只差一次看板点击。

与这类应用相关的大部分数据从 Edge 开始就被割裂在彼此不通的系统里，因此过去很难用上任何有意义的可观测性手段。但随着 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 的出现——再加上若干社区与企业插件，以及一份不断增长的、原生面向 Edge 的 Grafana 特性清单——这件事正变得一天比一天容易。

## 总结

- **场景限定**：演示跑在 Webots 仿真环境里，不是真机；价值在于验证「实时摄取 + 远程控制」这条链路在 Grafana 里能否走通，而不是无人机飞控本身。
- **速率与成本**：约 20Hz 的可视化刷新对遥测看板已经够用，上限取决于单次 payload 大小；把频率往上堆之前，先算清楚每个点的数据量。
- **面板选型**：数值看趋势用 time series，姿态这类空间关系用 Canvas，视频流塞进 Text 的 HTML 模式，位置用 Geomap——四类面板对应四种「读数据」的方式，不是随便挑的。
- **下行控制是新增项**：软件可观测性只要求你「看见」，硬件可观测性往往还要求你「动手」，所以 remote write 与按钮式操作必须进同一块看板，否则排查与处置之间会隔着一次工具切换。
- 一句话：物理世界的可观测性 = 实时遥测 + 长期留存 + 阈值告警 + 监督控制，最后一项是它与软件可观测性最大的差别。
