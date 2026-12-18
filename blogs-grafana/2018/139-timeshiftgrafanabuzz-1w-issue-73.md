# timeShift（GrafanaBuzz，周报）第 73 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 73
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-73/
> 发布日期：2018-12-21

---

## 核心要点

- 这是 timeShift 周报 2018 年的收官一期，也是第 73 期；下一期要等到 2019 年。
- 当期稳定版是 **Grafana v5.4.2**，属补丁版：修同名数据源无法新建（#14467）、OAuth 自动登录设置改用环境变量（#14435）、tags 下拉筛选搜不到标签三项。
- GrafanaCon LA 定于 2019 年 2 月 25–26 日举行，第二天全天是 TSDB 主题 track 与动手 workshop，另有一场 IoT 传感器数据可视化专场。
- 博客圈五篇的核心信号是 Loki：KubeCon 演讲视频、Cortex 架构文、以及 Jaxenter 的科普文都在围绕它展开，Loki 当时还只是「先睹为快」的新项目，尚未 GA。
- 插件侧只有一条更新：Kentik Connect Pro 升到 1.3.2，把 API 报错从静默失败改成页面上的 alert-box 与诊断面板里的对话框。
- 本期推文透露 Grafana v6.0 的面板编辑 UX 已进 master：可直接切换 visualization 类型，稳定版要到 2 月。

## 导读

这一期周报本身没有大新闻，但它是观察 2018 年底 Grafana 产品节奏的一个切片：5.4 已经进入纯补丁阶段，6.0 的新面板编辑体验只在 nightly build 里，而对外内容几乎都在为刚发布的 Loki 造势。三条看起来不相关的推送——KubeCon 的 Loki 演讲、Cortex 的架构长文、Jaxenter 的科普——其实指向同一条技术路线：把 Prometheus 的标签模型搬到日志上，用「少索引、多扫描」换低成本。读完你能知道 5.4.2 该不该升、Loki 在 2018 年底处于什么成熟度，以及 Grafana v6 的改动方向。这也是理解后续 Explore 功能与 Loki 查询体验的起点。

---

### 欢迎回到 TimeShift

2018 年临近尾声，感谢所有读者的支持与反馈。我们期待 2019 年回归，分享更多关于 Grafana 与开源监控社区的文章。

另外，**[GrafanaCon LA](https://grafanacon.org)** 将于 2019 年 2 月 25–26 日举行，我们很高兴地宣布**第二天**将排满 **TSDB 主题 track 与动手 workshop**。你将学到如何把 Grafana 用到位、如何扩展 Grafana 的可视化能力，并得到专家的亲自指导。我们还在筹备一场 IoT 专场，可以动手把传感器数据可视化出来。这会很热闹，[抢票](https://www.grafanacon.org/)要趁早！

```
    课程将涵盖这些主题：

    门票售完即止！
    2019 年 2 月 25–26 日，来加州洛杉矶参加为期 2 天的演讲与深度 workshop，主题覆盖 Grafana
    与开源监控生态。了解 Grafana 及其新特性/即将推出的项目（*咳咳* Grafana Loki *咳咳*），
    以及 Prometheus、Graphite、InfluxDB、Kubernetes 等更广泛的生态。
    注册 GrafanaCon
```

看到我们漏掉的文章？[联系我们](mailto:hello@grafana.com)。

```
    最新稳定版：Grafana v5.4.2
    发布亮点

        数据源管理：修复同名数据源已存在时无法新建的问题 #14467
        OAuth：修复 oauth 自动登录设置，现在可以用环境变量配置 #14435
        Dashboard 搜索：修复 tags 筛选下拉框中搜索标签的问题。

    立即下载 Grafana v5.4.2
```

#### 博客圈精选

[**[视频] 用开源软件走向完整可观测性（以及 Loki 的发布）**](https://www.youtube.com/watch?v=U7C5SpRtK74)：David Kaltschmidt 在 KubeCon 2018 的演讲视频已上线。学习如何用 Prometheus 与 Jaeger 给应用做插桩、如何调试应用，并先睹为快我们新的、受 Prometheus 启发的开源日志项目 Grafana Loki。

[**Cortex：多租户、可水平扩展的 Prometheus-as-a-Service**](https://www.cncf.io/blog/2018/12/18/cortex-a-multi-tenant-horizontally-scalable-prometheus-as-a-service/)：深入了解 Cortex——支撑 Grafana Cloud 的开源 Prometheus-as-a-Service 平台。了解项目历史、架构、它填补的空白，以及常见用例。

[**惊叹于 Grafana Loki：开源日志后端的 Prometheus**](https://jaxenter.com/grafana-loki-log-aggregation-streams-153520.html)：Jane Elizabeth 把我们已经公开的 Loki 资料浓缩成一篇回顾：Loki 是什么、能做什么、今天怎么试用。她还顺手提了几句那位爱恶作剧的北欧神和漫威电影宇宙。

[**如何在 Grafana 里画出 IDRAC 的温度、功耗与风扇转速**](https://www.lahilabs.com/2018/12/15/how-to-graph-idrac-temperature-power-usage-and-fan-speed-measurements-in-grafana/)：20 分钟内把 Idrac 传感器指标接进 Grafana，把温度、功耗、风扇转速可视化出来。

[**[Cosmos] 如何搭建自己的网络监控 dashboard**](https://medium.com/cypher-core/cosmos-how-to-set-up-your-own-network-monitoring-dashboard-fe49c63a8271)：一份快速操作指南，讲如何安装配置 Grafana 与 Prometheus，来监控并可视化 Cosmos 网络上的数据。

#### Grafana 插件更新

Kentik Connect Pro app 本周更新，以更好地展示 API 错误。详情与安装方式见下。自建 Grafana 用 grafana-cli 工具更新插件，Grafana Cloud 上一键更新。

```
            插件更新

            Kentik Connect Pro - Kentik Connect Pro App 发布 1.3.2 版本，更新内容：

                配置 app 时更容易排障：API 错误现在会显示在 alert-box 里。
                面板遇到 API 查询错误时，现在会显示在左上角诊断面板的对话框中。

            安装

    我们在招人
你热爱开源软件吗？你享受攻克复杂挑战、构建未来吗？想和一群很棒的人共事吗？来做下一个加入我们团队的人吧！
查看我们的全部开放职位

        本周推文
        我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove
        Grafana v6 预览：新的面板编辑 UX 刚刚进入 master！现在你可以轻松切换 visualization 类型。接下来几周还会继续打磨，但现在就可以在 nightly build 里试用！pic.twitter.com/p0k40Hyo55&mdash; Grafana (@grafana) December 17, 2018

        我们为 Grafana v6.0 里的这些新增强和 UX 调整感到兴奋——它们都为了让 Grafana 更直观、更好用。v6.0 稳定版要到 2 月才就绪，但你现在就可以在 nightly build 里试这些新功能。
```

#### 我们做得怎么样？

2018 年的 TimeShift 到此收官。希望你喜欢我们的周报。2019 年你想在这里看到什么？发邮件、发推，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_73&pg=timeshiftgrafanabuzz-1w-issue-73&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_73&pg=timeshiftgrafanabuzz-1w-issue-73&plcmt=in-text)。

> 💡 **译注**：这两条修复都指向同一个工程痛点——**配置的可重复性**。「同名数据源无法新建（#14467）」的根源在于数据源名称曾被当作唯一标识，于是删掉一个数据源后想用同样的名字重建会被拦住；这类「名字即主键」的设计在 Terraform/Ansible 这类声明式运维脚本里最容易踩，脚本跑第二遍就失败。「OAuth 自动登录改用环境变量（#14435）」则把原本只能落在 `grafana.ini` 里的开关搬到了环境变量上（命名沿用 Grafana 的 `GF_` 前缀约定），使容器与 Kubernetes 部署不必再维护配置文件模板。两条合起来看，都是让「同一份配置能在任何环境下重建」。

## 总结

- 5.4.2 是纯补丁版本，没有新特性；升级收益在于三个具体 bug 的修复，风险低，可以随常规维护窗口推进。
- 三条修复中两条与「配置如何注入」有关（OAuth 环境变量、数据源命名），说明这一年 Grafana 正在把更多配置从静态文件搬到环境变量，为容器化部署让路。
- Loki 在这期周报里出现了三次却始终以「预览」「即将推出」出现：KubeCon 演讲、Cortex 架构、Jaxenter 科普，产品成熟度与舆论热度明显不同步，阅读时要区分。
- GrafanaCon LA 第二天的定位是 TSDB track 而非 Grafana 本身，反映出当时 Grafana Labs 的业务重心在存储层（Cortex 支撑的 Grafana Cloud）。
- 推文里的面板编辑 UX 属于 master 分支，2 月才有稳定版；把它当成「即将到来」而不是「现在能用」，是读周报类内容时最容易犯的错。
