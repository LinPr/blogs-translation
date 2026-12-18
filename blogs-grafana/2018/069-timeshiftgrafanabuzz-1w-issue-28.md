# timeShift(GrafanaBuzz, 1w) 第 28 期：Grafana v5.0 beta 定档、可观测性之辩与 Jfokus 议程

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 28
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-28/
> 发布日期：2018-01-06

---

## 核心要点

- **Grafana v5.0 计划在 2018 年 1 月底发布 beta**，正式版仍未定档；v5.0 的关键词是「一堆新特性 + 新布局引擎 + 打磨过的 UI」，官方继续征集反馈。
- 稳定版仍是 **Grafana 4.6.3**，四条修复与上一期相同（Gzip 下 Gravatar 失效、annotation 后的 Alert list 状态、`OR` 运算符导致的误告警、CloudWatch 默认别名）。
- **GrafanaCon EU 门票开始吃紧**，讲者名单在本期又扩了一位：Google Cloud 的 Misha Brukman 讲 **Google Bigtable**，总议题数增至近 30 场。
- 社区侧四篇文章覆盖两个方向：一是「怎么把 Grafana 装对」（Ubuntu 16.04 上配 SSL 证书 + Nginx 反向代理并收紧默认配置），二是「怎么把它接到老系统上」（IBM Informix、Glances + InfluxDB）。
- 本期还预告了两场 Jfokus 演讲（斯德哥尔摩，2018 年 2 月 5–7 日）：Carl Bergquist 讲「监控不只是 OPS 的事」，Leonard Gram 讲「DevOps 拆解」。

## 导读

新年第一期，节奏还没完全起来：产品侧只有一句可用的信息——v5.0 的 beta 定在 1 月底，这与上一期「正在全力开发 v5.0」是同一件事的进展确认；版本仍停在 4.6.3，修复项没变，所以这一期不适合找升级理由。真正有长期价值的是两处。一是 DigitalOcean 那篇 Ubuntu 16.04 部署教程，它给出了把 Grafana 暴露到公网时的最小安全配置（SSL + 反向代理 + 改默认设置），这类内容比新特性更能减少事故。二是 Jfokus 两场演讲的摘要，它们代表 2018 年初 Grafana 社区开始讨论的一个转向：监控的责任从运维团队扩散到开发者，人人都要 on-call。读完你会知道 v5.0 大概什么时候能试、Grafana 上线前该补哪些配置，以及为什么「可观测性」在那一年成了热词。

---

## 新年好

新年快乐！庆祝完 2017、陪完家人朋友之后，Grafana Labs 正在重新进入状态。我们正在全力推进新的 [Grafana v5.0 版本](https://grafana.com/grafana/download?utm_source=blog&utm_campaign=timeshift_28&pg=timeshiftgrafanabuzz-1w-issue-28&plcmt=in-text)（计划 1 月底发布 v5.0 beta），它包含大量新特性、一个新的布局引擎，以及打磨过的 UI。非常想听你的反馈！

> 💡 **译注**：注意这里写的是「beta 定在 1 月底」而不是「v5.0 发布」。Grafana 的发布节奏是大版本先出 beta 收集反馈、再出正式 tag，beta 阶段的接口（尤其是权限、文件夹这类会写进数据库的模型）仍可能变。所以这个时间点能做的事是：在测试环境跑 beta、验证你自己的数据源与插件兼容性，而不是排生产升级窗口。

## 最新稳定版

**Grafana 4.6.3** 已发布，最新的 bug 修复包括：

- **Gzip**：修复启用 gzip 后 Gravatar 头像失效的问题 #5952
- **Alert list**：在 dashboard 上添加手动 annotation 之后，告警面板现在仍能显示告警状态变化 #99513
- **Alerting**：修复使用 `OR` 运算符时，所有条件都为 false 却被判定为 firing 的 bug #93183
- **Cloudwatch**：CloudWatch 不再显示指标的默认别名 #101514，感谢 @mtanda

[立即下载 Grafana 4.6.3](https://grafana.com/grafana/download)

## 来自博客圈

[**为什么可观测性重要——现在与未来**](https://www.youtube.com/watch?v=yAvJfjt6sqU)：我们自己的 Carl Bergquist 与 Weaveworks 产品总监 Neil Gehani 连线，讨论如何开始监控应用与基础设施的最佳实践。视频聚焦现代容器化应用：用 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-28&plcmt=in-text) 产生指标，用 Grafana 做可视化。

[**如何在 Ubuntu 16.04 上安装并加固 Grafana**](https://www.digitalocean.com/community/tutorials/how-to-install-and-secure-grafana-on-ubuntu-16-04)：这篇教程讲如何用 SSL 证书加 Nginx 反向代理来安装并保护 Grafana，然后修改 Grafana 的默认设置以获得更严格的安全性。

[**用 Grafana 监控 Informix**](https://informixdba.wordpress.com/2018/01/03/monitoring-informix-with-grafana/)：Ben 带我们走一遍如何用 Grafana 可视化 IBM Informix 里的数据，并用 Docker 容器做了实际演示。他还谈了自己「跨团队共享 dashboard」的理念、哪些指标值得采，以及他希望怎么改进自己的监控栈。

[**用 Glances + InfluxDB + Grafana 监控你的主机**](https://www.charliejsanchez.com/2017/12/14/monitorizar-tus-hosts-con-glances-influxdb-grafana/)：Glances 是一个用 Python 写的跨平台系统监控工具。这篇文章一步步讲清这套栈的各个部件、安装与配置，并给出一个可直接用的示例 dashboard。

> 💡 **译注**：这两类教程的差别值得留意。DigitalOcean 那篇解决的是**暴露面**问题——Grafana 默认监听 3000 端口、默认管理员口令、默认允许匿名访问，直接暴露到公网是常见事故；SSL + 反向代理 + 改默认设置是三道最低限度的闸。Glances 那篇解决的是**采集链路**——Glances 本身只做本机观测，必须经 InfluxDB 持久化，Grafana 才有历史曲线可看；跳过中间这一层，Grafana 就只能看到「此刻」。

## GrafanaCon EU 门票告急

趁着还有票，锁定你的 GrafanaCon EU 席位！2018 年 3 月 1–2 日，阿姆斯特丹，两天议程围绕 Grafana 及其周边的监控生态展开：Graphite、Prometheus、InfluxData、Elasticsearch、Kubernetes 等等。

我们已经排上了来自 Google、CERN、Bloomberg、eBay、Red Hat、Tinder、Fastly、Automattic、Prometheus、InfluxData、Percona 等公司的议题，下面可以看到完整讲者名单——但票请现在就买。

[立即购票](https://grafanacon.org)

GrafanaCon EU 的议题包括：

**Google Bigtable** — Misha Brukman，Project Manager，Google Cloud / Google

| 议题 | 讲者 | 身份 | 公司 |
|------|------|------|------|
| Monitoring at Bloomberg | Stig Sorensen | Head of Telemetry | Bloomberg |
| Monitoring at Bloomberg | Sean Hanson | Software Developer | Bloomberg |
| Monitoring Tinder's Billions of Swipes with Grafana | Utkarsh Bhatnagar | Sr. Software Engineer | Tinder |
| Grafana at CERN | Borja Garrido | Project Associate | CERN |
| Monitoring the Huge Scale at Automattic | Abhishek Gahlot | Software Engineer | Automattic |
| Real-time Engagement During the 2016 US Presidential Election | Anna MacLachlan | Content Marketing Manager | Fastly |
| Real-time Engagement During the 2016 US Presidential Election | Gerlando Piro | Front End Developer | Fastly |
| Grafana v5 and the Future | Torkel Odegaard | Creator / Project Lead | Grafana |
| Prometheus for Monitoring Metrics | Brian Brazil | Founder | Robust Perception |
| What We Learned Integrating Grafana with Prometheus | Peter Zaitsev | Co-founder / CEO | Percona |
| The Biz of Grafana | Raj Dutt | Co-founder / CEO | Grafana Labs |
| What's New In Graphite | Dan Cech | Director, Platform Services | Grafana Labs |
| The Design of IFQL, the New Influx Functional Query Language | Paul Dix | Co-founder / CTO | InfluxData |
| Writing Grafana Dashboards with Jsonnet | Julien Pivotto | Open Source Consultant | Inuits |
| Monitoring AI Platform at eBay | Deepak Vasthimal | MTS-2 Software Engineer | eBay |
| Running a Power Plant with Grafana | Ryan McKinley | Developer | Natel Energy |
| Performance Metrics and User Experience: A "Tinder" Experience | Susanne Greiner | Data Scientist | Würth Phoenix S.r.l. |
| Analyzing Performance of OpenStack with Grafana Dashboards | Alex Krzos | Senior Software Engineer | Red Hat Inc. |
| Storage Monitoring at Shell Upstream | Arie Jan Kraai | Storage Engineer | Shell Technical Landscape Service |
| The RED Method: How To Instrument Your Services | Tom Wilkie | Founder | Kausal |
| Grafana Usage in the Quality Assurance Process | Andrejs Kalnacs | Lead Software Developer in Test | Evolution Gaming |
| Using Prometheus and Grafana for Monitoring my Power Usage | Erwin de Keijzer | Linux Engineer | Snow BV |
| Weather, Power & Market Forecasts with Grafana | Max von Roden | Data Scientist | Energy Weather |
| Weather, Power & Market Forecasts with Grafana | Steffen Knott | Head of IT | Energy Weather |
| Inherited Technical Debt - A Tale of Overcoming Enterprise Inertia | Jordan J. Hamel | Head of Monitoring Platforms | Amgen |
| Grafanalib: Dashboards as Code | Jonathan Lange | VP of Engineering | Weaveworks |
| The Journey of Shifting the MQTT Broker HiveMQ to Kubernetes | Arnold Bechtoldt | Senior Systems Engineer | Inovex |
| Graphs Tell Stories | Blerim Sheqa | Senior Developer | Netways |
| Graphite@Scale or How to Store Millions of Metrics per Second | Vladimir Smirnov | System Administrator | Booking.com |

感谢我们的赞助商。

## 即将举行的活动

在两次代码提交之间，我们喜欢去各类会议和 meetup 演讲、赞助和参会。我们也乐于把世界各地与 Grafana 相关的活动列出来。如果你正在办这样的活动，告诉我们，我们会加到这里。

**FOSDEM | 比利时布鲁塞尔 - 2018 年 2 月 3–4 日**：FOSDEM 是一个免费的开发者大会，成千上万名自由与开源软件的开发者聚在一起分享想法与技术。无需注册，欢迎所有人。

**Jfokus | 瑞典斯德哥尔摩 - 2018 年 2 月 5–7 日**

**Carl Bergquist — 短讲：监控？不是 OPS 的问题**

为什么要监控我们的系统？为什么我们不能再只依赖运维团队了？他们以前明明做得到。现在变的是什么？

演讲内容：

- 我们为什么要监控系统
- 以前是怎么运作的
- 现在在变什么
- 为什么需要转移关注点
- 人人都该 on-call
- 韧性才是目标（让人真正在意质量的最好办法，就是让他为此负责）

[立即报名](https://jfokus.se)

**Jfokus | 瑞典斯德哥尔摩 - 2018 年 2 月 5–7 日**

**Leonard Gram — 演讲：DevOps 拆解**

什么是 Site Reliability Engineer？这个角色和我老板想招的 DevOps 工程师有什么不同？我真的很不想 on-call，非得这样吗？Docker 是我代码该待的地方，还是直接上 Serverless 更好？以及我为什么要关心这些？

我会试着回答其中一些问题，同时看看 DevOps 到底在讲什么，以及「云」带来的服务器商品化是怎么和这一切串起来的。这是一场观点鲜明的分享，来自一个已经 on-call 了六年的开发者，他想说服你也至少试一次。

[立即报名](https://jfokus.se)

> 💡 **译注**：「人人都该 on-call」这个主张在 2018 年前后是有争议的。它的论据不是「让人受苦」，而是反馈回路：写代码的人如果不接自己服务的告警，就永远感受不到糟糕的指标、含糊的日志和缺失的上下文带来的代价，可观测性投入也就永远排在功能之后。这条逻辑后来成了 SRE 实践中「you build it, you run it」的组织版注脚。

## 本周推文

我们每周都会翻一遍 Twitter，找一个有意思、好看的 dashboard 展示出来！#monitoringLove

「昨天发现了 #Grafana :D」

> —— James L. (@Thaolia) 2017 年 12 月 23 日

太棒了！有问题尽管问——我们很乐意帮忙。我们还有一堆 screencast 帮你上手。

## Grafana Labs 正在招人！

我们热爱开源软件，也乐于迎接复杂挑战、去构建未来。我们的代码来自世界各地，我们也喜欢和社区一起工作。如果这听起来让你兴奋，那你运气不错——我们正在招人！

[查看我们的开放职位](https://grafana.com/about/careers/)

## 我们做得怎么样？

今年就到这里！告诉我们你怎么看 timeShift。在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_28&pg=timeshiftgrafanabuzz-1w-issue-28&plcmt=in-text)发帖。明年见！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_28&pg=timeshiftgrafanabuzz-1w-issue-28&plcmt=in-text)。

---

## 总结

- **唯一的新信息是 beta 时间点**：v5.0 beta 计划 2018 年 1 月底，正式版未定；4.6.3 的修复列表与上期完全一致，没有新增升级理由。
- **给公网 Grafana 加安全配置比追新版本更值**：SSL 证书、Nginx 反向代理、改掉默认监听与默认口令，这三步覆盖了绝大多数「Grafana 裸奔被打」的场景。
- **Glances 那套栈说明了采集与展示必须分层**：Glances 只提供当下快照，InfluxDB 负责持久化，Grafana 才画出趋势；省掉存储层，面板再漂亮也只有一瞬间。
- **Bigtable 议题的加入说明 Grafana 的存储后端在被拓宽**：从 Graphite、Prometheus、InfluxDB、Elasticsearch 到 GCP 的 Bigtable，Grafana 越来越像「查询与渲染层」，数据落在哪由后端决定。
- **两场 Jfokus 演讲指向组织问题而非工具问题**：监控责任从 OPS 扩散到开发者、SRE 与 DevOps 的角色边界，这些讨论在 2018 年初刚起头，也解释了为什么之后的 Grafana 会把「团队 / 文件夹 / 权限」当成 v5.0 的重点。
- 一个时间线上的小坑：本期正文里「今年就到这里」「明年见」是 2017 年底的收尾语被沿用了下来，实际发布日期已是 2018 年 1 月 6 日。
