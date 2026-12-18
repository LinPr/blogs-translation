# timeShift（GrafanaBuzz，周报）第 72 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 72
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-72/
> 发布日期：2018-12-15

---

## 核心要点

- 本期主线是 Loki 在西雅图 KubeCon + CloudNativeCon NA 2018 上的正式亮相，官方称社区反响「超出预期」，并引导读者到本地或云端试用并反馈。
- Grafana v5.4.2 是补丁版：修复同名数据源重复创建（#14467）、OAuth 自动登录设置可用环境变量配置（#14435），以及 tags 筛选下拉框里的标签搜索。
- 插件更新只有一个：Statusmap 面板去掉离散色彩模式的全部按钮、新增 Solarized 预设、修复 null 值显示为 0、卡片横纵间距分离，并为 y 轴标签提供三种排序模式。
- 博客圈六篇：Loki 架构长文、David Kaltschmidt 的 KubeCon 幻灯片（讲如何用 Prometheus + Jaeger 给应用插桩、如何调试，以及 Loki 发布）、The New Stack 对 Tom Wilkie 的访谈，以及 CrateDB on Kubernetes、TimescaleDB + Grafana + Plotly 和 ShiftLeft 的时序数据库实践。
- GrafanaCon LA（2019 年 2 月 25–26 日）继续宣传第二天的 TSDB 专场与 workshop；本周没有 KubeCon 演讲预告栏，也没有「精选职位」的详细描述，招聘改为一句号召。

## 导读

第 72 期是典型的「发布周后续」：上期还在卖关子的新项目已经落地成 Loki，所以本期的重心从产品更新转到了内容分发——一篇架构长文、一份幻灯片、一段媒体访谈，三种载体讲同一件事。产品侧只有 v5.4.2 的四个小修复，说明这一周工程资源基本都投在了 Loki 上。如果你只想取一样东西，David 的幻灯片比博文更适合入门「三支柱如何互相跳转」；如果你想看商业视角，Tom Wilkie 的访谈值得一读。读完这期你能理清 Loki 发布首周的完整信息面，也能知道 v5.4.2 到底修了哪几个具体 issue。

---

### 欢迎回到 TimeShift

本周 Grafana Labs 团队齐聚西雅图参加 KubeCon + CloudNativeCon NA 2018，并在会上公布了我们一直在做的、受 Prometheus 启发的开源日志项目 Loki。过去几天里它的热烈反响和由此引发的讨论让我们受宠若惊。请[在本地或云端](https://grafana.com/loki?pg=timeshiftgrafanabuzz-1w-issue-72&plcmt=in-text)试一试，并给我们反馈。你可以在下面的博客圈里读到更多关于这个项目的内容、我们的动机，并查看那份演讲。

有我们漏掉的文章？[联系我们](mailto:hello@grafana.com)。

```
    最新稳定版：Grafana v5.4.2
    版本亮点

        数据源管理：修复同名数据源已存在时创建新数据源失败的问题 #14467
        OAuth：修复 oauth 自动登录设置，现在可以用环境变量配置 #14435
        Dashboard 搜索：修复 tags 筛选下拉框中的标签搜索。

    立即下载 Grafana v5.4.2
```

#### 博客圈精选

[**Loki：受 Prometheus 启发、面向云原生的开源日志系统**](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/?utm_source=blog&utm_campaign=timeshift_72&pg=timeshiftgrafanabuzz-1w-issue-72&plcmt=in-text)：一篇深入介绍 Grafana Loki 的动机、架构，以及 Grafana 中日志未来的文章。

[**[演讲幻灯片] 用 OSS 走完通向完整可观测性之路（暨 Loki 发布）**](https://speakerdeck.com/davkal/on-the-path-to-full-observability-with-oss-and-launch-of-loki)：David Kaltschmidt 在 KubeCon 2018 上讲了如何用 Prometheus 和 Jaeger 给应用插桩、如何调试应用，以及 Grafana 新的日志聚合方案 Loki。视频一旦可用我们会分享出来。

[**TNS Context：Grafana Loki 与 KubeCon 见闻**](https://thenewstack.io/tns-context-grafana-loki-and-kubecon-takeaways/)：Grafana Labs 产品副总裁 Tom Wilkie 在 KubeCon + CloudNativeCon NA 2018 现场接受了 The New Stack 的采访，补充了一些关于 Grafana Loki 的信息，回答了关于 Prometheus 的问题，并分享了他对这场门票售罄的活动的观察。

[**在 Kubernetes 上用 Prometheus 和 Grafana 监控 CrateDB**](https://crate.io/a/monitoring-cratedb-on-kubernetes-with-prometheus-and-grafana/)：学习如何为 CrateDB 配置 Prometheus 和 Grafana，从而监控 CPU、内存、磁盘使用率以及 CrateDB 自身的指标。

[**用 TimescaleDB、Grafana 与 Plotly 做时序分析**](https://corpglory.com/s/timescaledb-grafana-plotly-time-series-analysis/)：在这篇文章里，CorpGlory 的人描述了如何用 TimescaleDB 和 Grafana 做时序分析，以及他们在处理真实世界时序数据时克服的挑战。

[**ShiftLeft 的时序实践**](https://blog.shiftleft.io/time-series-at-shiftleft-e1f98196909b)：来自 ShiftLeft 的 Preetam Jinka 介绍了他们的需求、他们偏好的 TSDB，以及他们为管理基础设施而开发的工具链。

> 💡 **译注**：这里三篇外部文章的差别其实代表三类时序落地场景。CrateDB 那篇是「把已有业务数据库当指标源」，TimescaleDB 那篇是「用 PostgreSQL 生态做时序分析」，ShiftLeft 那篇是「在自研/选型层面权衡 TSDB」。选型时真正决定成败的不是压缩比，而是基数（cardinality）增长后索引与查询的退化曲线，以及你是否需要保留原始高精度数据。

```
    GrafanaCon - 第二天我们有大动作！
    你们提意见，我们照做。基于大家的反馈，我们在第二天的议程里加入了聚焦 TSDB 的专场和动手 workshop，让你有机会跟着构建和维护这些最流行开源监控工具的专家，深入那些细枝末节。

    课堂将覆盖这些主题：

    余票不多，抓紧！
    2019 年 2 月 25-26 日来加州洛杉矶，参加为期两天、关于 Grafana 与开源监控生态的演讲和深度 workshop。了解 Grafana 及其新的/即将推出的功能，以及更广泛生态里的项目，比如 Prometheus、Graphite、InfluxDB、Kubernetes 等等。
    立即注册
```

#### Grafana 插件更新

本周我们分享一个面板插件的更新，它新增了若干可视化选项。要在自建 Grafana 里更新插件，用 grafana-cli 工具；Hosted Grafana 则可以一键更新。

```
            插件更新

            Statusmap Panel - Statusmap 面板收到一次新更新，加入了很多新的可视化选项：

                移除离散色彩模式下的所有按钮。
                离散色彩模式新增 Solarized 预设。
                修复 null 值显示为 0 的问题。
                卡片的垂直与水平间距现在可以分别设置。
                y 轴标签提供三种排序模式（按指标、按名称升序、按名称降序）。

            安装

    我们在招人
你喜欢开源软件吗？你喜欢通过解决复杂挑战来构建未来吗？想和一群很棒的人一起工作吗？成为下一个加入我们团队的人！
查看我们的全部开放职位

        本周 Tweet
        我们每周扫一遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove
        我的 grafana 图表更酷。不过还是谢谢这条广告。pic.twitter.com/LUO6gOP9lU&mdash; Greg Furstenwerth (@Stealthwater) 2018 年 12 月 14 日

        漂亮！
```

#### 我们做得怎么样？

又一期 TimeShift 到此结束。你觉得怎么样？还有别的类型的内容想在这里看到吗？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_72&pg=timeshiftgrafanabuzz-1w-issue-72&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上给我们点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_72&pg=timeshiftgrafanabuzz-1w-issue-72&plcmt=in-text)。

## 总结

- v5.4.2 是纯修复版本，四个条目里只有「OAuth 自动登录可用环境变量配置」对容器化/自动化部署有实际意义，其余属于体验修补。
- Statusmap 的更新方向值得注意：去掉离散模式的按钮、加 Solarized 预设、分离卡片横纵间距，说明社区对「图要好看且可控」的需求在推动面板粒度越来越细。
- Loki 发布首周的内容矩阵是「一篇长文 + 一份幻灯片 + 一段访谈」，其中幻灯片比博文更适合快速理解三支柱之间的跳转关系。
- Tom Wilkie 的访谈是理解 Grafana 当时对 Prometheus 定位（不取代、做长尾存储与查询体验）的最佳窗口。
- 周报的招聘栏从具体 JD 缩成一句号召，配合上一期还在招 BD，可以侧面看出这周的人事节奏在放缓。
