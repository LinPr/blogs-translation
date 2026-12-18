# timeShift（GrafanaBuzz，周报）第 68 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 68
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-68/
> 发布日期：2018-11-10

---

## 核心要点

- 团队本周在欧洲和美国连续演讲，展示 Grafana 新功能；OSMC 2018 那场「日志即将进入 Grafana」的幻灯片已放出，视频待发布。
- 插件侧 2 新 1 更新：新增 **Consul Datasource**（把 Consul KV 数据接进 Grafana，支持 Singlestat 与 Table 面板）和 **Warp 10 Datasource**（用 WarpScript 查询传感器时序 + 位置数据，可与 Worldmap 面板配合）；**Clickhouse Datasource** 增加了两个把查询结果换算成「每区间变化率」的宏。
- 博客圈四篇：Grafana 日志功能演讲的幻灯片、在 AWS OpsWorks 里搭建高可用 Grafana 5.3 环境、Envoy service mesh + Prometheus + Grafana 的微服务监控（系列第二篇），以及一段用 Bonobo、Airflow 与 Grafana 可视化业务指标的 PyConDE 视频。
- 招聘重心转向欧洲：在斯德哥尔摩办公室招 Business Development Representative，官方把这描述为加入早期创业公司并参与搭销售体系的机会。
- KubeCon + CloudNativeCon NA 2018（12 月 10–13 日，西雅图）的演讲简介重申了把指标、日志、tracing 关联起来的做法：用 Prometheus histogram 提取请求延迟去标注 Jaeger 的 span，并让日志行带上 span/trace ID。

## 导读

这是 timeShift 周报第 68 期。和第 67 期相比，它少了发布说明，多了插件和社区内容：两个全新数据源插件（Consul、Warp 10）加上 Clickhouse 的宏更新，说明 2018 年底 Grafana 的插件生态已经开始往「非时序数据源」和「地理数据」这两个方向扩张。博客圈里的 Envoy + Prometheus 那篇是当时 service mesh 监控的标准做法，串联起 mesh、指标、可视化三层。招聘一栏从纽约/斯德哥尔摩的工程师岗变成了斯德哥尔摩的销售岗，能看出 Grafana Labs 在商业化上的推进节奏。读完这期，你能拿到两个具体插件的适用边界，也能理解 KubeCon 那场演讲里「指标、日志、链路怎么互相关联」的技术细节。

---

### 欢迎回到 TimeShift

本周团队忙着在欧洲和美国的活动上演讲，展示 Grafana 的新功能并聊接下来的计划。下面可以看你那场关于 Grafana 日志功能的演讲幻灯片，视频一有我们就分享。本期还有 2 个新插件，以及你每周固定的 Grafana 相关博客文章和视频。

觉得有篇文章该在这里分享？[联系我们](mailto:hello@grafana.com)！

```
    最新稳定版：Grafana v5.3.2
    本版更新

        InfluxDB/Graphite/Postgres：防止查询编辑器中的跨站脚本（XSS）#13667，感谢 @svenklemm
        Postgres：修复模板变量报错 #13692，感谢 @svenklemm
        Cloudwatch：修复竞态条件导致的服务 panic #13674，感谢 @mtanda
        Cloudwatch：修复无效百分位统计的检查 #13633，感谢 @apalaniuk
        Stackdriver/Cloudwatch：当 cloudwatch/stackdriver 数据源响应不含单位时，允许用户在 graph 面板中修改单位 #13718，感谢 @mtanda
        Stackdriver：多种资源类型时 stackdriver 用户指标响应重复 #13691
        Variables：修复没有默认值时 text box 模板变量工作不正常的问题 #13666
        Variables：修复使用 ${var} 格式时的变量依赖检查 #13600
        Dashboard：修复 kiosk=1 URL 参数应让 dashboard 进入 kiosk 模式 #13764
        LDAP：修复超级管理员也可以成为组织管理员的问题 #13710，感谢 @adrien-f
        Provisioning：修复删除已 provision 的 dashboard folder 时应清理 provisioning 元数据 #13280
        Docker：把 curl 加回 docker 镜像以便使用 #13794

    立即下载 Grafana v5.3.2
```

#### 博客圈精选

[**日志即将进入 Grafana**](https://speakerdeck.com/davkal/osmc-2018-logging-is-coming-to-grafana)：本周 Grafana Labs 的 UX 总监 David Kaltschmidt 在纽伦堡的 OSMC 上演讲，简要介绍了 Grafana、梳理 v5 以来的新功能、讨论了新的 explore UI 与日志功能，还预告了几个正在开发的新特性。

[**如何在 AWS OpsWorks 里创建一个高可用的 Grafana 5.3 环境**](https://ulyaoth.com/tutorials/how-to-create-a-high-availability-grafana-5-3-environment-in-aws-opsworks/)：这篇教程会告诉你，在 AWS OpsWorks 里搭建 Grafana 需要知道的一切。

[**用 Envoy service mesh、Prometheus 与 Grafana 做微服务监控**](https://hackernoon.com/microservices-monitoring-with-envoy-service-mesh-prometheus-grafana-a1c26a8595fc)：这是 *Observability with Envoy service mesh* 系列的第二篇。第一篇讲分布式追踪的可以看[这里](https://medium.com/@dnivra26/distributed-tracing-with-envoy-service-mesh-jaeger-c365b6191592)。这篇文章解释了 Envoy service mesh 做了什么，以及如何把 Envoy 的指标送进 Prometheus、再在 Grafana 里可视化。

[**[视频] 用 Bonobo、Airflow 与 Grafana 可视化你的业务**](https://www.youtube.com/watch?v=UUrk1K45Euw)：在 PyConDE 上，Romain Dorgueil 演示了如何用几个不同的工具搭出有价值的 dashboard 来监控业务指标，以及让他走向成功的几个步骤：1. 计划，2. 实现，3. 监控，4. 迭代。

```
    GrafanaCon LA
```

普通票现已开售！2019 年 2 月 25–26 日来加州洛杉矶，参加为期两天、聚焦 Grafana 与开源监控生态的演讲。了解 Grafana 及其新的/即将推出的功能，以及更广泛生态里的项目，比如 Prometheus、Graphite、InfluxDB、Kubernetes 等等。我们已经公布了第一批讲师，很快会继续增加，请持续关注 [grafanacon.org](http://grafanacon.org)。立即购票。

```
    精选职位
随着 Grafana 持续成长，我们正在组建欧洲销售团队，招聘常驻斯德哥尔摩办公室的 Business Development Representative。这是一个加入早期创业公司的罕见机会，能在搭建销售职能中发挥关键作用。立即申请。
查看我们的全部开放职位
```

#### Grafana 插件更新

本周有 2 个新插件要分享，另外 Clickhouse 数据源插件有一个更新。要在自建 Grafana 里更新插件，用 grafana-cli 工具；Hosted Grafana 则可以一键更新。

```
            新插件

            Consul Datasource - Consul 是一个分布式 service mesh，这个新数据源把 Consul 的 KV（键值）数据集成进 Grafana。它可以用在 Singlestat 和 Table 面板里。

            安装

            新插件

            Warp 10 Datasource - Warp 10 平台用于采集、存储和处理传感器数据（时间序列数据与位置数据的结合）。新的 Warp 10 数据源插件让你能用 WarpScript 查询语言查询 Warp 10 数据库，并在 Grafana 里可视化结果。它还能和 Worldmap 面板插件很好地配合。

            安装

            更新插件

            Clickhouse Datasource - 这个最新版本新增了两个宏，可以把查询结果换算成类 Counter（只增长）指标的「每区间变化率」。

            安装
```

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

```
            KubeCon + CloudNativeCon North America 2018 | 华盛顿州西雅图 - 2018 年 12 月 10–13 日：
            David Kaltschmidt：Grafana 走向完整可观测性的开源之路 —— Grafana 正在「走出墙外」。为了让它更适用于交互式调试，David 和他的团队已经集成了可观测性的两大支柱——指标和日志。他们目前正在加入 tracing，以补全故障响应体验。所有这些都为了把被 page 之后那关键几分钟的上下文切换成本降到最低。

            这场演讲会演示我们用来把数据关联起来的各种方法。[Prometheus](https://grafana.com/oss/prometheus/) 提供指标。通过它的 histogram，可以提取请求延迟，用来为来自 Jaeger 的每个 tracing span 提供信息。Grafana 还会确保你的日志聚合系统里的每一行都带上 span 和 trace ID，反过来也一样：把记录下来的值与 span 关联起来。

            David 会展示这些开源部件应如何部署，才能达成一种完整的可观测性，并带来能节省宝贵时间的、体验良好的用户界面。

            我们也很自豪赞助 Cloud Native Computing Foundation 的旗舰会议。和 Kubernetes、Prometheus、Cortex、OpenTracing、Fluentd、gRPC、containerd、rkt、CNI、Envoy、Jaeger、Notary、TUF、Vitess、CoreDNS、NATS、Linkerd 和 Helm 一起，与社区共度四天，进一步推进云原生计算的教育与发展。

        立即注册


        本周推文
        我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove
        🤩 我要在 #GrafanaCon 2019 演讲了！🤩
```

像跟五岁小孩解释一样——我教儿子用 @Grafana 学到的东西

他已经掌握了观察温度随时间变化的技巧。现在我们还有三个月时间，给一张蹦床装上仪表来统计每分钟的跳跃次数！📈 <https://t.co/WfFdGFBbpH>[pic.twitter.com/4pcUSgOyFT](http://pic.twitter.com/4pcUSgOyFT)—— Dave Cadwallader (@geek\_dave) 2018 年 11 月 2 日

```
        太棒了 Dave！我们很高兴你要在 GrafanaCon LA 演讲，也很期待了解更多关于这个蹦床实验的事！
```

> 💡 **译注**：这期新上的两个插件指向两个不同方向。Consul Datasource 把 KV 存储当成数据源读——它读的不是时间序列，而是服务的健康状态、配置键值这类「当前状态的快照」，所以只能在 Singlestat 和 Table 里用，画不成曲线：没有时间维度，就没有 x 轴。Warp 10 则相反，它是有时间维度的，特色在于每条数据可以同时带地理位置，因此能配合 Worldmap 面板画地图。这两个插件合起来说明 Grafana 的数据源抽象并不假设「一切都是时序」，但面板类型必须匹配数据形态；选错面板，再正确的数据也画不出来。同一期 Clickhouse 插件新增的「每区间变化率」宏也是同一个道理——把累计型的 Counter 数据转换成可读的速率，这个换算本来每个用户都要自己写 SQL 做一遍。

#### 我们做得怎么样？

这就是本期 TimeShift 的全部内容。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_68&pg=timeshiftgrafanabuzz-1w-issue-68&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_68&pg=timeshiftgrafanabuzz-1w-issue-68&plcmt=in-text)。

## 总结

- 本期没有新版本，稳定版仍是 5.3.2；信息重心转移到插件生态与社区活动，属于典型的「无发布周」周报结构。
- Consul Datasource 只能配 Singlestat / Table，因为它提供的是当前状态而非时间序列；选面板前先确认数据有没有时间维度。
- Warp 10 的定位是「时序 + 位置」的传感器数据，配合 Worldmap 面板才能发挥价值，纯时序场景用不上它。
- Clickhouse 新增的「每区间变化率」宏解决的是 Counter 类指标的通病：存储里是累计值，人想看的是速率，这个换算不该由每个用户重复实现。
- KubeCon 那场演讲的简介把可观测性三支柱的关联方式讲得很具体：Prometheus histogram 出延迟、Jaeger span 承载单次请求、日志行携带 span/trace ID 双向跳转——这是 2018 年 Grafana 对「统一故障响应界面」的完整构想。
