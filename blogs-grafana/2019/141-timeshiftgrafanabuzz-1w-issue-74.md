# timeShift（GrafanaBuzz，周报）第 74 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 74
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-74/
> 发布日期：2019-01-05

---

## 核心要点

- 2019 年第一期 timeShift，当期稳定版仍是 **Grafana v5.4.2**，与上一期完全相同，说明假期期间没有新版本发布。
- 头条是 David Kaltschmidt（Grafana Labs UX 总监）写的 Loki 界面设计文，讲「为什么不做分页」以及 1000 行上限的取舍。
- 博客圈另有三篇实操：`bitbucket-exporter` 把 BitBucket Server 的 PR 数据导入 Prometheus、用自定义 HTTP sender 上报 Dropwizard 指标到 Grafana Cloud、用 MicroProfile Fault Tolerance 1.1 采集容错机制的指标。
- Monitoring Weekly 的 2019 预测把 Loki 列为「高吞吐、易维护、可扩展的自建日志」这条路上的领先尝试。
- 本期推文演示了以 iOS HealthKit 为数据源、经 RabbitMQ/Redis/MySQL 中转后在 Grafana 上可视化健康指标，链路串起 iOS Shortcuts、Raspberry Pi、Node.js、Python、RabbitMQ、Redis、MySQL。

## 导读

这一期周报价值不在新闻，而在它串起来的三条工程动线：一是 Loki 的 UX 设计文，解释为什么日志界面可以不要分页；二是三个「把自家数据搬进 Prometheus/Grafana」的小项目，分别覆盖代码托管、JVM 应用和微服务容错；三是一份第三方预测，给 Loki 定了位。读完你能拿到三个可以直接照搬的指标接入套路——exporter 模式、自定义 sender、以及利用框架自带的 metrics 端点——也能看清 2019 年初 Grafana 生态里「指标靠 Prometheus、日志靠 Loki、可视化靠 Grafana」这个分工是如何被反复强化的。

---

### 欢迎回到 TimeShift

新年快乐！希望你的假期过得放松又平安，不过现在该回来干活了！本周我们分享 Loki 的 UX 设计、把 BitBucket 的 pull request 数据可视化、2019 年的监控与可观测性预测，以及更多内容！另外，接下来几天我们会公布 GrafanaCon 的一些激动人心的消息，请保持关注，并[现在就买票](https://grafanacon.org)！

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

[**细看 Grafana 为 Loki 打造的用户界面**](https://grafana.com/blog/2019/01/02/closer-look-at-grafanas-user-interface-for-loki/?utm_source=blog&utm_campaign=timeshift_74&pg=timeshiftgrafanabuzz-1w-issue-74&plcmt=in-text)：Grafana Labs 的 UX 总监 David Kaltschmidt 撰文说明我们为什么做 Loki——我们新的、受 Prometheus 启发的开源日志项目——并概述了我们为「更简单、更快速地把日志交付出去」定下的 UX 目标。

[**认识 bitbucket-exporter**](https://blog.sharebear.co.uk/2019/01/meet-bitbucket-exporter/)：Jonathan 想了解自己那些开源项目在 BitBucket 上的状态，于是他写了一个 exporter，把 BitBucket Server 里 pull request 的指标抓进 Prometheus，再在 Grafana dashboard 里可视化。

[**2019 年监控与可观测性预测**](https://monitoring.love/articles/2019-predictions/)：我们的朋友、[Monitoring Weekly](https://monitoring.love) 的 Mike 分享了他对趋势的看法，并提到 [Loki](https://grafana.com/loki?pg=timeshiftgrafanabuzz-1w-issue-74&plcmt=in-text) 正走在前列，尝试解决「高吞吐、易维护、可扩展、可自建」的日志难题。

[**Grafana Cloud 的 Dropwizard Metrics Reporter**](https://www.stubbornjava.com/posts/grafana-cloud-dropwizard-metrics-reporter)：[StubbornJava](https://www.stubbornjava.com) 的几位讲了他们如何用一个自定义 HTTP sender，把指标送进自己的公开 Grafana Cloud 实例。可以看他们的总览 dashboard [这里](https://stubbornjava.grafana.net/d/sYu06dviz/stubbornjava-overview)。

[**[视频] 用 MicroProfile 监控弹性行为**](https://blog.sebastian-daschner.com/entries/microprofile-fault-tolerance-metrics)：Sebastian 分享了一段视频，讲如何用 MicroProfile Fault Tolerance 1.1 轻松拿到弹性机制的技术指标，并用 Prometheus 与 Grafana 可视化。

**[GrafanaCon LA](https://grafanacon.org)** 将于 2019 年 2 月 25–26 日举行，**第二天**将排满 **TSDB 主题 track 与动手 workshop**。你将学到如何把 Grafana 用到位、如何扩展 Grafana 的可视化能力，并得到专家的亲自指导。我们还在筹备一场 IoT 专场，可以动手把传感器数据可视化出来。这会很热闹，[抢票](https://www.grafanacon.org/)要趁早！

```
    课程将涵盖这些主题：

    门票售完即止！
    2019 年 2 月 25–26 日，来加州洛杉矶参加为期 2 天的演讲与深度 workshop，主题覆盖 Grafana
    与开源监控生态。了解 Grafana 及其新特性/即将推出的项目（*咳咳* Grafana Loki *咳咳*），
    以及 Prometheus、Graphite、InfluxDB、Kubernetes 等更广泛的生态。
    注册 GrafanaCon

    我们在招人
你热爱开源软件吗？你享受攻克复杂挑战、构建未来吗？想和一群很棒的人共事吗？来做下一个加入我们团队的人吧！
查看我们的全部开放职位

        本周推文
        我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove
        用 Grafana 在 iOS HealthKit 之上搭了个应用，把健康指标可视化。它从健康 app 里导出、抽取并分析数据，使其在 Grafana 里容易成图。用了 #iOS #shortcuts #raspberry #pi #nodejs、#python #rabbitmq #redis #mysql、#grafana pic.twitter.com/xQbTp0rvDE&mdash; Erich Radstake (@ErichRadstake) December 28, 2018

        这个很漂亮，恭喜进展！
```

#### 我们做得怎么样？

2019 年你想在这里看到什么？发邮件、发推，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_74&pg=timeshiftgrafanabuzz-1w-issue-74&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_74&pg=timeshiftgrafanabuzz-1w-issue-74&plcmt=in-text)。

> 💡 **译注**：这一期里三篇实操文章看似无关，其实都是同一个模式的不同变体：**把「本来只能人工看」的状态转成数值型时间序列**。BitBucket 的 PR 页面本身是个 UI，`bitbucket-exporter` 把它变成 Prometheus 能抓的 `/metrics`；Dropwizard 应用本来只把指标打在日志里，自定义 sender 把它推给 Grafana Cloud；MicroProfile Fault Tolerance 的熔断器本来只在触发时打一行日志，它的 metrics 端点把「成功/失败/超时/重试」变成计数器。共同前提是：只要一个状态能被表示成「随时间变化的数值」，它就能被 Grafana 画出来并告警——这也是 exporter 生态在 2019 年爆发的原因。

## 总结

- 假期这一周没有新版本，稳定版仍是 5.4.2；读周报时要注意「本期没有新版本」本身也是信息，不必去翻不存在的 changelog。
- `bitbucket-exporter` 是 exporter 模式的典型样本：目标系统没有 metrics 端点，就写一个进程定期调它的 API、把结果转成 Prometheus 格式暴露出来，代价是抓取延迟与 API 速率限制。
- StubbornJava 的自定义 HTTP sender 走的是另一条路——不需要 Prometheus 主动抓，而是应用直接 push 到 Grafana Cloud 的远端写入端点，适合无法被 Prometheus 访问到的网络环境。
- MicroProfile Fault Tolerance 的指标值得单独关注：熔断、重试、超时这些弹性机制平时不可见，只有它们的计数器被画出来，你才能区分「服务很稳」和「熔断器一直在拦」。
- 第三方预测把 Loki 定位在「高吞吐、易维护、可扩展、可自建」四者的交集上，这个定位决定了它不会去和全文索引型日志系统比查询能力，读 Loki 相关材料时用这把尺子量最准。
