# timeShift（GrafanaBuzz，周报）第 71 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 71
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-71/
> 发布日期：2018-12-08

---

## 核心要点

- Grafana v5.4 成为本周主推版本：Alerting 新增 `For` 设置以抑制误报，Google Stackdriver 支持模板化查询，MySQL 有了新的查询构建器，Graph 面板可高亮时间区间，Team Preferences 让每个团队拥有自己的首页 dashboard。
- 下周（12 月 10–13 日）西雅图 KubeCon + CloudNativeCon NA 2018，Grafana Labs 既赞助也演讲，并会在展台展示一个「我们一直在做的新开源项目」——它在一周后以 Loki 之名发布。
- David Kaltschmidt 的 KubeCon 演讲主题是把指标、日志、tracing 三根支柱串起来：用 Prometheus histogram 提取请求延迟去标注 Jaeger 的 span，并让日志行带上 span/trace ID，反过来也能把日志值关联回 span。
- 博客圈六篇：v5.4 发布说明、Cassandra + Prometheus + Grafana 分步监控、用渲染 API 把面板 PNG 推送给其他服务、把 Prometheus 告警搬进 Grafana 做告警看板、Kubernetes 监控入门，以及用 Grafana 监控家用服务器功耗与电费。
- GrafanaCon LA（2019 年 2 月 25–26 日）调整第二天议程，加入聚焦 TSDB 的专场与动手 workshop；招聘岗位是斯德哥尔摩的 Business Development Representative。

## 导读

这是 timeShift 周报第 71 期，主体是「发布 + 预告」：v5.4 的五个亮点功能逐条列出，其中 `For` 设置直接影响告警质量，是本期最实用的一条。KubeCon 那一栏透露了 Grafana 从「dashboard 工具」转向「可观测性平台」的具体技术路径——用 Prometheus 的标签体系把指标、日志、链路对齐。博客圈的六篇外链覆盖了监控 Cassandra、把告警导入 Grafana、Kubernetes 监控入门等实战场景，适合按需取用。读完这期，你能知道 v5.4 改了什么、Grafana 下一步往哪走，以及社区当时在用什么姿势接 Grafana。

---

### 欢迎回到 TimeShift

下周我们将在西雅图举办的 KubeCon + CloudNativeCon NA 2018 上演讲并赞助，希望能有机会和大家聊聊。欢迎到我们的展台看看我们一直在做的一个新开源项目，也欢迎就 Grafana 和你们想看到的功能给我们反馈。

一如既往，希望你喜欢本周的 TimeShift，也请不吝告诉我们怎么把它做得更好。期待在西雅图见到你！

有我们漏掉的文章？[联系我们](mailto:hello@grafana.com)。

```
    最新稳定版：Grafana v5.4
    版本亮点

        Alerting：用新的 For 设置限制误报
        Google Stackdriver：现在支持模板化查询
        MySQL：有了新的查询构建器！
        Graph 面板：高亮时间区间，还有更多
        Team Preferences：给团队一个自己的首页 dashboard

    想了解 Grafana v5.4 的更多内容，请看发布博客。
    立即下载 Grafana v5.4
```

> 💡 **译注**：Alerting 的 `For` 设置指的是「条件持续满足多久才真正触发告警」。没有它时，一条规则只要某次评估命中就立刻发通知，抖动一两个数据点就会把人叫起来；加上 `For: 5m` 之后，只有连续 5 分钟都满足条件才触发，等于用时间维度做了一次廉价去抖（debounce），这是抑制误报最有效也最容易被忽略的一招。

#### 博客圈精选

[**Grafana v5.4 稳定版发布！**](https://grafana.com/blog/2018/12/03/grafana-v5.4-released/?utm_source=blog&utm_campaign=timeshift_71&pg=timeshiftgrafanabuzz-1w-issue-71&plcmt=in-text)：这篇发布博客重点介绍了 Grafana v5.4 包含的主要增强，以及新功能该怎么用。

[**用 Prometheus 和 Grafana 一步步监控 Cassandra**](https://blog.pythian.com/step-step-monitoring-cassandra-prometheus-grafana/)：这份分步指南讲的是如何在虚拟机上用 Prometheus 和 Grafana 监控 Cassandra 集群。

[**Grafana 里你可能错过的几个酷功能**](https://medium.com/@hirzani/cool-features-in-grafana-that-you-might-missed-d7f904139dda)：Fairuz 在文中讲了他如何用 Grafana 的渲染 API，把 graph 面板的 PNG 快照推送到他的各个服务里。

[**如何把告警从 Prometheus 导出到 Grafana**](https://medium.com/@rdavix/how-to-export-alerts-from-prometheus-to-grafana-8f1de059a8c8)：David 在这篇文章里深入告警，分享了他认为最成功的做法：用 Prometheus 在 Grafana 里搭一个告警 dashboard。

[**Kubernetes 监控入门**](https://rancher.com/blog/2018/2018-10-18-monitoring-kubernetes/)：这篇文章探讨了在 Kubernetes 里应该监控什么，以及如何用 Rancher、Prometheus 和 Grafana 落地。

[**用 Grafana 监控服务器功耗与成本 | 以及如何画出这些图**](https://www.youtube.com/watch?v=yf74W-C5xsM)：做一个有效的 dashboard 既是科学也是艺术。这篇内容展示了如何监控家里实验室服务器的功耗和成本，以及如何自建 Grafana dashboard 来跟踪它。

> 💡 **译注**：Grafana 的渲染 API（`/render/d-solo/...`）会启动一个无头浏览器在服务端把面板画成图片，所以它既能把面板塞进邮件/IM 通知，也能给不方便直接访问 Grafana 的内部系统提供「图表即图片」的接口。代价是要额外跑一个 image-renderer 组件，且渲染是 CPU 密集型操作，不适合高频调用。

```
    GrafanaCon - 第二天我们有大动作！
    你们提意见，我们照做。基于大家的反馈，我们在第二天的议程里加入了聚焦 TSDB 的专场和动手 workshop，让你有机会跟着构建和维护这些最流行开源监控工具的专家，深入那些细枝末节。

    课堂将覆盖这些主题：

    余票不多，抓紧！
    2019 年 2 月 25-26 日来加州洛杉矶，参加为期两天、关于 Grafana 与开源监控生态的演讲和深度 workshop。了解 Grafana 及其新的/即将推出的功能，以及更广泛生态里的项目，比如 Prometheus、Graphite、InfluxDB、Kubernetes 等等。
    立即注册
```

#### 近期活动

在写代码之余，我们喜欢在各种会议和 meetup 上演讲、赞助和参会。我们也乐于把世界各地其他与 Grafana 相关的活动列出来。如果你正在办这样的活动，告诉我们，我们会把它列在这里。

```
            KubeCon + CloudNativeCon North America 2018 | 华盛顿州西雅图 - 2018 年 12 月 10-13 日：
            David Kaltschmidt：用 Grafana 走完通向完整可观测性的 OSS 之路 - Grafana 正在“走下墙头”。为了让它更适合交互式调试，David 和他的团队已经集成了可观测性的两根支柱——指标和日志。他们目前正在加入 tracing，以补全故障响应的完整体验。所有这些，都是为了在被 paged 之后那关键的几分钟里，把上下文切换的成本降到最低。

            这场演讲会演示我们用来把数据关联起来的各种方法。[Prometheus](https://grafana.com/oss/prometheus/) 提供指标。借助它的 histogram，可以提取出请求延迟，用来标注来自 Jaeger 的每一个 tracing span。Grafana 还会确保日志聚合系统里的日志行带上 span 和 trace ID，反过来也一样：把记录下来的值关联到 span 上。

            David 会展示这些 OSS 组件应该怎样部署，才能在一场好用的交互体验里实现完整可观测性，从而省下宝贵的时间。

            我们也是云原生计算基金会旗舰会议的骄傲赞助商。和 Kubernetes、Prometheus、Cortex、OpenTracing、Fluentd、gRPC、containerd、rkt、CNI、Envoy、Jaeger、Notary、TUF、Vitess、CoreDNS、NATS、Linkerd 和 Helm 一起，等社区聚在一起用四天时间推动云原生计算的普及与进步。

        立即注册

  

    精选职位
随着 Grafana 持续成长，我们正在组建欧洲销售团队，招聘常驻斯德哥尔摩办公室的 Business Development Representative。这是一个加入早期创业公司的罕见机会，能在搭建销售职能中发挥关键作用。立即申请。
查看我们的全部开放职位

        本周 Tweet
        我们每周扫一遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove
        在 Grafana 图表上高亮不同时间区间真的很酷！#grafana https://t.co/tpSRoNUDg5 https://t.co/We0hBsCTGW&mdash; Peter Zaitsev (@PeterZaitsev) 2018 年 12 月 3 日

        谢谢 Peter！这是一个呼声很高的功能请求，我们很高兴它进了这个版本。
```

#### 我们做得怎么样？

又一期 TimeShift 到此结束。你觉得怎么样？还有别的类型的内容想在这里看到吗？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_71&pg=timeshiftgrafanabuzz-1w-issue-71&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上给我们点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_71&pg=timeshiftgrafanabuzz-1w-issue-71&plcmt=in-text)。

## 总结

- v5.4 的五个亮点里，`For` 设置和 MySQL 查询构建器是日常运维最直接受益的两项，前者解决告警抖动，后者降低写 SQL 的门槛。
- Stackdriver 支持模板化查询意味着云厂商指标可以像 Prometheus 一样用变量切换 project/资源，多环境 dashboard 不必再复制粘贴。
- KubeCon 演讲里「用 Prometheus histogram 给 Jaeger span 打延迟、用 span/trace ID 给日志行打标」是当时最务实的关联方案，它的前提是三套系统共享同一套标签语义。
- 展台预告的「新开源项目」就是次周发布的 Loki，本期可以看作 Loki 的伏笔，读第 72 期时能对上。
- 周报里的外链质量参差不齐，Cassandra 与 Kubernetes 那两篇偏入门教程，渲染 API 那篇才是真正会被复用的技巧。
