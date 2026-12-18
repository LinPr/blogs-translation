# timeShift（GrafanaBuzz，周报）第 70 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 70
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-70/
> 发布日期：2018-12-01

---

## 核心要点

- 感恩节休刊后复刊，稳定版仍是 Grafana v5.3.4，本期不含新版本，信息重心是视频、社区文章与插件。
- 上期只放出幻灯片的 OSMC 演讲「Logging is coming to Grafana」现在有完整视频，可以看到受 Prometheus 启发的日志功能实际跑起来的样子。
- Stack Overflow 公布了 2018 版监控实践长文，是 Nick Craver 架构系列中的一篇；2016 年 Kyle Brandt 在 GrafanaCon NYC 讲的监控文化可以作为前置阅读。
- AWS re:Invent 2018 宣布了面向 IoT 应用的新 TSDB **Amazon Timestream**，Grafana Enterprise 客户可以申请该数据源插件的预览。
- 插件侧新增 **Polystat Panel**（蜂巢式多指标面板，每个六边形代表一个指标，支持把多个指标合成一个六边形），Instana 数据源 1.3.1 支持自定义图例键，Akumuli 数据源做了一批小修复。

## 导读

这是 timeShift 周报第 70 期，因为感恩节休了一期，所以内容比平时厚。这一期没有版本发布，可以当作一次「社区信号合集」来读：一段视频（Grafana 的日志功能）、一篇深度长文（Stack Overflow 的监控体系）、一次大厂背书（Epic Games 在 re:Invent 的架构演讲），以及一个值得注意的产品动向——Amazon 自研的时序数据库 Timestream 刚发布就有 Grafana 插件预览。插件部分本身也有看点：Polystat 用蜂巢布局解决「一张图看几十个指标」的密度问题。读完这期，你能大致摸到 2018 年底 Grafana 生态的三个方向：日志能力的补齐、云厂商 TSDB 的接入，以及面板层面对高密度展示的探索。

---

### 欢迎回到 TimeShift

过了感恩节假期，这周要补的东西不少，我们直接开始！本周分享「Logging is coming to Grafana」演讲的视频、一篇关于 Stack Overflow 如何做监控的文章、来自 AWS re:Invent 2018 的一次点名致谢，以及 Amazon 面向 IoT 应用的新 TSDB——Timestream 的插件预览。

有我们漏掉的文章？[联系我们](mailto:hello@grafana.com)！

```
    最新稳定版：Grafana v5.3.4
    本版更新

        Alerting：父文件夹被删除时删除其中的告警 #13322
        MySQL：修复 $__timeFilter() 应遵循本地时区的问题 #13769
        Dashboard：修复在面板中按回车键选择数据源的问题 #13932
        Graph：修复图例位于图表下方时，在 Internet Explorer 11 下图例高度错误的问题 #13903
        Dataproxy：丢弃 origin 和 referer HTTP 头 #13328 #13949，感谢 @roidelapluie

    本版还包含文件外泄漏洞的安全修复（已加入 5.3.3）
    立即下载 Grafana v5.3.4
```

#### 博客圈精选

[**视频 - Logging is Coming to Grafana**](https://www.youtube.com/watch?v=vDXAVZY7rB0)：上一期 TimeShift 我们分享了 David Kaltschmidt 在 OSMC 演讲的[幻灯片](https://speakerdeck.com/davkal/osmc-2018-logging-is-coming-to-grafana)，他展示了自己一直在做的、受 Prometheus 启发的日志功能。现在你可以看这场演讲的视频，看到它实际运行的样子。

[**视频 - AWS re:Invent 2018：Epic Games 平台总监 Chris Dyl 在 Monday Night Live 演讲**](https://www.youtube.com/watch?v=MCLrA401vHw)：我们一直很喜欢使用 Grafana 的公司提到我们，尤其是在 AWS re:Invent 2018 这样的活动上。在这场演讲中，Chris 展示了 Epic Games 那套「史诗级」的分析管道基础设施，其中就包括 Grafana。

[**专业技巧：在质量保证中使用 Grafana**](https://grafana.com/blog/2018/11/29/pro-tips-using-grafana-in-quality-assurance/?utm_source=blog&utm_campaign=timeshift_70&pg=timeshiftgrafanabuzz-1w-issue-70&plcmt=in-text)：质量保证是 Evolution Gaming——真人荷官博彩游戏领域的全球领导者——的优先事项。正如测试开发负责人 Andrejs Kalnacs 在 3 月的 GrafanaCon EU 演讲中所说，Grafana 是一个改变游戏规则的工具。

[**carbon-relay-ng v0.11.0 发布**](https://github.com/grafana/carbon-relay-ng/releases)：新版 carbon-relay-ng 已发布，包含内存泄漏修复、连接池修复、更好的日志、输入层的较大重构等。

[**Stack Overflow：我们怎么做监控 - 2018 版**](https://nickcraver.com/blog/2018/11/29/stack-overflow-how-we-do-monitoring/)：这是关于 Stack Overflow 架构的系列文章中非常全面的一篇，深入讲了他们的监控栈。2016 年 Kyle Brandt 在 GrafanaCon NYC 上讨论过 [Stack Overflow 的监控文化与现实](https://www.youtube.com/watch?v=BvFQoAF2bFo)，也值得一看。

[**视频 - 如何把 Grafana 与 AWS CloudWatch 配合使用**](https://www.youtube.com/watch?v=tuhOdtsvoNY)：一步步演示如何把 AWS CloudWatch 接到 Grafana 的视频指南。还有一篇[文字版](https://www.ceos3c.com/cloud/use-grafana-with-aws-cloudwatch-easy-fast/)可供参考。

[**在 Windows 上用 Prometheus + Grafana 监控 docker 容器**](https://medium.com/@mahesh.mahadevan/monitoring-docker-containers-on-windows-using-prometheus-grafana-c32bbb7ed04)：微软让在最新版 Windows 上安装 Docker 变得更容易了。在最新版 Docker CE 中，你现在可以通过「Enable Kubernetes」选项试用 kubectl 操作。这篇文章会展示如何把这套环境跑起来。

```
    现在就买 GrafanaCon LA 门票！
    2019 年 2 月 25–26 日来加州洛杉矶，参加为期两天、聚焦 Grafana 与开源监控生态的演讲。了解 Grafana 及其新的/即将推出的功能，以及更广泛生态里的项目，比如 Prometheus、Graphite、InfluxDB、Kubernetes 等等。
    立即注册

    来 GrafanaCon LA 了解这些内容：

        我们已确认以下优秀讲师，还会继续增加！

        Brendan Burns
        Distinguished Engineer & Kubernetes 联合创始人
        Microsoft

        Stig Sorensen
        遥测负责人（HEAD OF TELEMETRY）
        BLOOMBERG

        Sean Hanson
        软件开发工程师（SOFTWARE DEVELOPER）
        BLOOMBERG

        Dave Cadwallader
        站点可靠性架构师（Site Reliability Architect）
        DNANEXUS



        Ben Kochie
        监控团队资深后端工程师（Staff Backend Engineer, Monitor）
        GitLab

        Paul Dix
        联合创始人 | CTO
        InfluxData



    精选职位
随着 Grafana 持续成长，我们正在组建欧洲销售团队，招聘常驻斯德哥尔摩办公室的 Business Development Representative。这是一个加入早期创业公司的罕见机会，能在搭建销售职能中发挥关键作用。立即申请。
查看我们的全部开放职位
```

#### Grafana 插件更新

一个全新的付费插件、一个新的 polystat 面板插件，还有 Instana 与 Akumuli 数据源插件的若干更新。要在自建 Grafana 里更新插件，用 grafana-cli 工具；Hosted Grafana 则可以一键更新。

```
            新付费插件

            Amazon Timestream - Amazon 在 AWS re:Invent 2018 上发布了他们的新 TSDB，名为 Timestream。如果你是 Grafana Enterprise 客户，将有机会预览面向 Grafana 的 Timestream 插件。

            安装

            新插件

            Polystat Panel - 这个新面板是一个六边形（蜂巢）风格的多指标面板。每个六边形代表一个指标，用颜色表示状态，这使它成为可视化多个指标的有效方式。composite 功能让你可以把多个六边形/指标合并成一个六边形。该面板在布局、阈值设置和样式方面有大量选项。

            安装

            更新插件

            Instana Datasource - 版本 v1.3.1 增加了对修改 legend format 以调整图例显示的支持。此外，现在可以在 Graph 面板里自定义图例键。新的 Legend format 字段让你能把 Service label、Entity type 之类的变量与你自己的自定义文本组合起来。

            安装

            更新插件

            Akumuli Datasource - 这个插件做了一次常规更新，包含若干小的 bug 修复。

            安装
```

> 💡 **译注**：Polystat 这类面板解决的是「密度」问题，而它的解法不是把图画得更小，而是换一种编码方式。折线图里每条序列都要占一条线、一个图例位，几十个指标就会糊成一片；而六边形布局把每个指标压缩成一个固定面积的色块，只保留「当前值 + 是否越过阈值」这两个信息，牺牲时间维度换取一眼扫完的能力。这也是它适合放在 dashboard 顶部当「总览」、而不适合用来排查具体故障的原因——它回答的是「有没有异常」，不是「异常从什么时候开始」。阿克琉斯之踵则是它依赖阈值配置：阈值定得不合理，颜色给的信号就是错的。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

```
            用 Grafana 可视化时间序列数据 | Webinar - 2018 年 12 月 4 日，美东时间 12:00pm：
            Matt Toback 与 Diana Hsieh - 可视化是从时间序列数据中得出有意义洞察的关键环节。Grafana 作为一个开源可视化平台，非常适合希望创建可跨团队共享的动态 dashboard 的用户。在近期的版本中，Grafana 与 TimescaleDB、PostgreSQL 的集成更加紧密，其中包括一个图形化查询构建器，让你在处理复杂 SQL 查询时更容易迭代。

            在这场 webinar 中，我们会讨论可视化结合灵活的全 SQL 接口，如何驱动出既能支撑技术决策、也能支撑业务决策的有力洞察。此外，webinar 还会包含一个 demo，演示一些基础 dashboard，用户可以借此快速搭起自己内部的 visualization 系统。

        立即注册



            KubeCon + CloudNativeCon North America 2018 | 华盛顿州西雅图 - 2018 年 12 月 10–13 日：
            David Kaltschmidt：Grafana 走向完整可观测性的开源之路 —— Grafana 正在「走出墙外」。为了让它更适用于交互式调试，David 和他的团队已经集成了可观测性的两大支柱——指标和日志。他们目前正在加入 tracing，以补全故障响应体验。所有这些都为了把被 page 之后那关键几分钟的上下文切换成本降到最低。

            这场演讲会演示我们用来把数据关联起来的各种方法。[Prometheus](https://grafana.com/oss/prometheus/) 提供指标。通过它的 histogram，可以提取请求延迟，用来为来自 Jaeger 的每个 tracing span 提供信息。Grafana 还会确保你的日志聚合系统里的每一行都带上 span 和 trace ID，反过来也一样：把记录下来的值与 span 关联起来。

            David 会展示这些开源部件应如何部署，才能达成一种完整的可观测性，并带来能节省宝贵时间的、体验良好的用户界面。

            我们也很自豪赞助 Cloud Native Computing Foundation 的旗舰会议。和 Kubernetes、Prometheus、Cortex、OpenTracing、Fluentd、gRPC、containerd、rkt、CNI、Envoy、Jaeger、Notary、TUF、Vitess、CoreDNS、NATS、Linkerd 和 Helm 一起，与社区共度四天，进一步推进云原生计算的教育与发展。

        立即注册



        本周推文
        我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove
        刚做了点好玩的东西 https://t.co/vJKI44MTT8
```

没什么疯狂的，就是一个简单的应用：下载原始数据，喂给 elasticsearch，再从 grafana 取出来。听起来挺好玩吧？

除了我周五晚上的时间，花费 $0，太棒了！😎 [pic.twitter.com/VAVOXVNjvR](http://pic.twitter.com/VAVOXVNjvR)—— bluemarble.studio (@bluemarblestdo) 2018 年 11 月 24 日

```
        太棒了！也许*咳咳*NASA*咳咳*应该考虑升级一下。;)
```

#### 我们做得怎么样？

这就是本期 TimeShift 的全部内容。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_70&pg=timeshiftgrafanabuzz-1w-issue-70&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_70&pg=timeshiftgrafanabuzz-1w-issue-70&plcmt=in-text)。

## 总结

- 本期没有任何版本发布，稳定版仍是 5.3.4；休刊一期后的「补课」结构值得注意——视频、社区长文、大厂背书、插件预览拼在一起，其实反映的是 Grafana 当时靠生态而非靠发版获取注意力的状态。
- Timestream 插件的出现是个信号：云厂商自研 TSDB（Timestream、后续的 Managed Prometheus 等）一开始就把 Grafana 支持当成必备项，而 Grafana 侧则用 premium 插件 + Enterprise 预览来处理这类商业数据源，开源版与商业版的边界在数据源层就已划开。
- Polystat 的价值在总览、不在排查：它用颜色换掉时间维度，所以必须配合正确的阈值配置；阈值错了，颜色就是误导。
- Instana 1.3.1 的 legend format 看似小功能，实际解决的是一类通用痛点——从 APM 数据源出来的图例往往是一长串自动生成的键，不可读；能自定义组合变量才让 graph 面板在团队间共享得下去。
- 「Logging is coming to Grafana」补上视频这件事本身也说明，2018 年底 Grafana 的可观测性叙事已经从「指标可视化」推进到「指标 + 日志 + 即将到来的 tracing」的三支柱阶段。
