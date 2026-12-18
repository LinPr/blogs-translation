# timeShift（GrafanaBuzz，周报）第 69 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 69
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-69/
> 发布日期：2018-11-17

---

## 核心要点

- 本周发布 Grafana v5.3.4，核心是文件外泄漏洞（file exfiltration vulnerability）的安全修复——它在 5.3.3 已加入，影响 4.1.0 到 5.3.2 之间的所有安装，官方建议立即升级。
- 5.3.4 另修 5 处问题：删除父文件夹时残留告警、MySQL 的 `$__timeFilter()` 忽略本地时区、面板里回车键选数据源失效、IE11 下表格图例高度错乱，以及 dataproxy 会转发 origin 与 referer 头（由 @roidelapluie 贡献）。
- GrafanaCon LA 公布了第一批讲师：Kubernetes 联合创始人 Brendan Burns、Bloomberg 的 Stig Sorensen 与 Sean Hanson、DNAnexus 的 Dave Cadwallader、GitLab 的 Ben Kochie、InfluxData 的 Paul Dix。
- 插件侧有 2 个 App 更新（Kentik Connect Pro 1.3.1、GLPI App 1.3.0）和 3 个 Panel 更新（Parity Report、SVG Panel 0.2.0、Boom Table）。
- 12 月 4 日的 webinar 讲 Grafana 与 TimescaleDB / PostgreSQL 的深度集成；12 月 10–13 日 KubeCon NA 上 David Kaltschmidt 讲「Grafana 走向完整可观测性的开源之路」。

## 导读

这是 timeShift 周报第 69 期。和上一期相比，它重新有了版本内容，但这次发版的重点不是功能而是安全：5.3.4 修的是一个能让攻击者读取服务器文件的外泄漏洞，影响范围覆盖 4.1.0 之后的所有版本。除此之外，本期几乎全部版面给了生态——GrafanaCon LA 的首批讲师名单、5 个插件的更新说明，以及两场活动的详细议程。读完这期，你能搞清这次安全修复该不该升级（该）、5.3.4 随之附带修了哪些日常会碰到的 bug，以及 2018 年底 Grafana 在插件生态上覆盖了哪些垂直领域。

---

### 欢迎回到 TimeShift

本周我们发布了 Grafana v5.3.4，其中包含一个重要的安全修复，建议你今天就把实例升级掉。本期 TimeShift 还会分享第一批确认的 GrafanaCon LA 讲师，并介绍 5 个近期更新的插件。

觉得有篇文章该在这里分享？[联系我们](mailto:hello@grafana.com)！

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

[**Grafana 5.3.3 与 4.6.5 发布，包含重要安全修复**](https://grafana.com/blog/2018/11/13/grafana-5.3.3-and-4.6.5-released-with-important-security-fix/?utm_source=blog&utm_campaign=timeshift_69&pg=timeshiftgrafanabuzz-1w-issue-69&plcmt=in-text)：Grafana 5.3.3 本周发布，其中包含针对 4.1.0 到 5.3.2 之间所有 Grafana 安装的重要安全修复。在博客文章里了解修复详情，今天就升级。

[**用 Prometheus 与 Grafana 做云原生监控**](https://blog.kubernauts.io/cloud-native-monitoring-with-prometheus-and-grafana-9c8003ab9c7)：随着容器化的到来，传统的应用监控方式迅速过时。这篇文章带你走一遍现代监控栈的组件与配置。

[**用 Grafana 创建 QA dashboard（第二部分）**](http://softwaretester.info/create-qa-dashboards-with-grafana-part-2/)：这篇快速演练让你熟悉如何在 Grafana 里添加数据源并构建第一个 dashboard。本系列的[第一部分](http://softwaretester.info/create-qa-dashboards-with-grafana-part-1/)会带你完成环境搭建。

[**如何在 CentOS 7 上搭建 Grafana**](https://blog.vpscheap.net/how-to-setup-grafana-in-centos-7/)：顾名思义，你会学到如何在 CentOS 7 上安装并配置 Grafana，还会学到如何添加一个 MySQL 数据源。

```
    GrafanaCon LA
```

普通票现已开售！2019 年 2 月 25–26 日来加州洛杉矶，参加为期两天、聚焦 Grafana 与开源监控生态的演讲。了解 Grafana 及其新的/即将推出的功能，以及更广泛生态里的项目，比如 Prometheus、Graphite、InfluxDB、Kubernetes 等等。立即购票。

```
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

本周有 2 个 App 插件更新，以及若干 Panel 插件更新。要在自建 Grafana 里更新插件，用 grafana-cli 工具；Hosted Grafana 则可以一键更新。

```
            更新插件

            Kentik Connect Pro - 版本 1.3.1 修复了 Filter 操作符与 Group By 操作符不匹配的问题。

            安装

            更新插件

            GLPI App - 版本 1.3.0 的更新包括：

                在 readme 中补充 Apache / NGINX 配置
                在 readme 中补充更多关于在 GLPI 中配置 API 的说明
                在 readme 中添加用户 dashboard 的链接
                在 readme 中添加以 server 模式使用数据源时所需的 GLPI 补丁
                修复数据源中的 PHP 时区问题
                更新依赖（并因此修复了一些漏洞）
                修复 singlestat 面板中显示的数字元素的一个 bug

            安装

            更新插件

            Parity Report Panel - 这个面板插件的一次小的依赖包更新。

            安装

            更新插件

            SVG Panel - SVG Panel v0.2.0 的更新包括：

                实现了对 table 格式的支持：MarcusCalidus/marcuscalidus-svg-panel@3b09fef
                在获取新数据前清空 series 和 table：MarcusCalidus/marcuscalidus-svg-panel@239c794
                依赖包更新

            安装

            更新插件

            Boom Table Panel - Boom Table 是一个 table / multi stat 插件，为 Graphite、InfluxDB、Prometheus、Azure Monitor 提供多列展示。

                表格单元格支持图标，并可用表格充当 heatmap
                可隐藏第一列和表头
                可按数值隐藏指标
                表格每个单元格都有 tooltip

            安装
```

> 💡 **译注**：Dataproxy 这一条容易被当成小改动略过，其实它是本期除安全补丁外最值得注意的一项。Grafana 后端代理数据源请求时，浏览器会把 `Origin`、`Referer` 一并带上，代理再原样转发给后端；这意味着你 Grafana 实例的地址、甚至所在内网路径，会被传给你所查询的每个上游数据源。丢掉这两个头，一是避免把内部拓扑信息泄露给外部服务，二是避免某些对 `Origin` 做白名单校验的上游（例如部分 Elasticsearch / InfluxDB 部署）因为代理转发而拒绝请求。同一逻辑也解释了为什么 5.3.4 的更新列表里安全修复和 dataproxy 修复并排出现——它们都属于「不该流出去的东西流了出去」这一类问题。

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
```

#### 我们做得怎么样？

这就是本期 TimeShift 的全部内容。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_69&pg=timeshiftgrafanabuzz-1w-issue-69&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_69&pg=timeshiftgrafanabuzz-1w-issue-69&plcmt=in-text)。

## 总结

- 5.3.4 是一次以安全为主轴的补丁版：文件外泄漏洞自 5.3.3 起已带修复，覆盖 4.1.0–5.3.2 全区间，升级属于「今天就该做」而不是「下次发版顺手做」的级别。
- 附带修复里的 dataproxy 丢弃 `Origin` / `Referer` 同样值得关注：它缩小的是信息暴露面，而不只是修一个显示问题。
- 两个 App 插件（Kentik Connect Pro、GLPI）的更新都偏向可用性与依赖安全，说明第三方 App 插件的维护节奏主要跟着上游安全公告走；GLPI 那条「以 server 模式使用数据源时的打补丁说明」还提示：部分 App 插件依赖对目标系统本身打补丁，不能只装插件了事。
- Boom Table 和 SVG Panel 代表 2018 年社区面板插件的两条扩展路线——一条往「表格即 heatmap、按值隐藏」的密集展示走，一条往「用 SVG 自由排版」的定制化走，二者都超出了原生 Graph 面板的表达能力。
- GrafanaCon LA 的讲师名单里出现了 Kubernetes 联合创始人和两家重度 telemetry 用户（Bloomberg、GitLab），说明这时 Grafana 的会议定位已经从「可视化工具用户聚会」转向「可观测性工程实践交流」。
