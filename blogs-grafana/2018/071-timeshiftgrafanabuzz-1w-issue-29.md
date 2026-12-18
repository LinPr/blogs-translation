# timeShift(GrafanaBuzz, 1w) 第 29 期：Grafana 4.6.3 修复四项、Graphite 1.1 五大新特性与 5 个插件更新

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 29
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-29/
> 发布日期：2018-01-13

---

## 核心要点

- Grafana 4.6.3 是当期稳定版，修复了四项：开启 gzip 后 Gravatar 头像异常、添加手动 annotation 后 alert list 仍能显示告警状态变化、使用 OR 运算符且全部条件为假时规则被误判为 firing、CloudWatch 不再把指标的默认 alias 当数据显示。
- Graphite 1.1 的几个大改动里有 Grafana Labs 工程师 Dan Cech 的贡献，文章总结了五项最重要的新增能力——这是本期唯一一条「自家人在上游项目里」的消息。
- 三篇实战文章分别覆盖：用 Prometheus + Grafana 给一个把 Gmail 索引进 Elasticsearch 的应用插桩、Serverless 指标可视化系列第 3 篇（Grafana 概览 → 查询 → 模板化 → 仪表盘）、用模板化仪表盘监控缺少集中管理的华为 FAT 固件 WLAN AP。
- 插件侧 1 周内 5 个更新：Clickhouse 数据源（quantile 函数修复、`$from`/`$to` 支持 round）、Zabbix App（Triggers 面板重设计、支持多数据源）、OpenHistorian（新增查询构建界面）、BT Status Dot（小 bugfix）、Carpet Plot（D3 import 修复）。
- 活动线：GrafanaCon EU 定档 2018 年 3 月 1–2 日阿姆斯特丹且门票仍在售；同期还有柏林 Women Who Go 工作坊、FOSDEM、Jfokus 两场演讲、Stockholm Metrics and Monitoring、OpenNMS 网络研讨会。

## 导读

2018 年 1 月中旬的这一期 timeShift 是一份典型的信息汇总：一个稳定版、四篇社区文章、五个插件更新、六个即将举行的活动。真正值得留意的是两条线索。第一条是「谁在改上游」——Graphite 1.1 的发布里有 Grafana Labs 的 Dan Cech 参与，说明这家公司并不只做一个前端，也在往存储与查询层伸手。第二条是「Grafana 被用在了什么奇怪的地方」——华为 FAT 固件的 AP 没有集中管理界面，于是有人用模板化仪表盘把它补了出来。读完这一期，你能拿到 4.6.3 的确切修复清单、五个插件各自补了什么，以及接下来六周 Grafana 团队会在哪些会议上出现。

---

### 欢迎来到 TimeShift

#### 最新稳定版本

```
        Grafana 4.6.3 现已发布。本次修复包括：

        Gzip：修复开启 gzip 后 Gravatar 头像图片异常的问题 #5952
        Alert list：在仪表盘上添加手动 annotation 之后，仍能正常显示告警状态变化 #99513
        Alerting：修复使用 OR 运算符、且全部条件为假时规则被判定为 firing 的问题 #93183
        Cloudwatch：CloudWatch 不再把指标的默认 alias 显示出来 #101514，感谢 @mtanda

    立即下载 Grafana 4.6.3
```

> 💡 **译注**：这条 Alerting 修复值得单独解释一句。Grafana 的多条件告警要先用 AND / OR 把每条条件的布尔结果组合起来，再决定最终状态；OR 的语义是「任一为真即触发」。当所有条件都为假时，组合结果本应是 false，但如果实现里把某个中间状态的默认值当成 true，规则就会一直停在 firing。这类 bug 的特点是面板上看曲线一切正常，只有告警状态是错的，所以定位往往靠 issue 编号而不是肉眼观察。

#### 博客圈

[**Graphite 1.1：教老狗学新把戏**](https://grafana.com/blog/2018/01/11/graphite-1.1-teaching-an-old-dog-new-tricks/?utm_source=blog&utm_campaign=graphite&pg=timeshiftgrafanabuzz-1w-issue-29&plcmt=in-text)：Grafana Labs 自家的 Dan Cech 是 Graphite 项目的贡献者，几个最新特性的落地都离不开他。这篇文章讨论了其中五项最大的新增能力、它们如何工作，以及这个项目未来可以期待什么。

[**用 Prometheus 和 Grafana 给应用插桩**](https://chrismarchbanks.com/post/instrument-app-prometheus-grafana/)：Chris 带我们走了一遍从应用里取出有用指标有多容易，以及如何借此理解瓶颈与性能表现。文中他分享了自己写的一个应用——把 Gmail 账号的内容索引进 Elasticsearch，同时把指标送到 Prometheus；随后演示如何配置 Grafana，做出有意义的图和仪表盘。

[**用 Grafana 仪表盘可视化 Serverless 指标**](http://jamesthom.as/blog/2018/01/05/visualising-metrics-with-grafana-dashboards/)：「监控 Serverless 应用指标」[系列](http://jamesthom.as/blog/2017/12/15/serverless-applications-metrics-and-monitoring/)的第 3 篇，从 Grafana 与界面概览讲起，覆盖查询与模板化，然后深入做出一些相当好看的仪表盘。该系列计划以一篇告警配置收尾。

[**在 Grafana 里看华为 FAT 模式 WLAN 接入点**](https://blog.kruyt.org/huawei-fat-wlan-access-points-in-grafana/)：华为 WLAN 接入点的 FAT 固件缺少集中管理视图。想了解自家 AP 的性能表现，为什么不干脆在 Grafana 里快速做一个模板化仪表盘？这篇文章简明地带你走完流程，并附带一份示例仪表盘。

#### Grafana 插件

这一周更新的插件不少。插件作者们经常加新功能、修 bug，让你的插件表现更好——所以保持插件最新很重要。我们把更新做得尽量简单：自建 Grafana 用 `grafana-cli` 工具，Hosted Grafana 用户一键即可更新。

```
            插件已更新

            Clickhouse Data Source - 过去几周里，Clickhouse 数据源插件做过几次小修复更新：

                修复 quantile 函数
                两个时间过滤变量 $from 和 $to 都支持 round 选项取整

            立即更新

            插件已更新

            Zabbix App - Zabbix App 发布了一个版本，重新设计了 Triggers 面板，
            同时让 Triggers 面板支持多个数据源

            立即更新

            插件已更新

            OpenHistorian Data Source - 这个数据源插件新增了几个查询构建界面，
            并改进了文档。

            立即更新

            插件已更新

            BT Status Dot Panel - 这个面板修了一个小 bug。

            立即更新

            插件已更新

            Carpet Plot Panel - 这个面板近期的更新修复了一个 D3 import 的问题。

            立即更新
```

本期这 5 个更新里，Clickhouse 与 OpenHistorian 属于数据源插件，BT Status Dot 与 Carpet Plot 属于面板插件，Zabbix App 则是把两者打包在一起的「App」。区分它们的分工，是判断一次更新值不值得装的前提：

![两类插件的分工：数据源插件把面板查询翻译成外部系统的请求，面板插件把返回的序列或表格画成图。Grafana 核心只负责调度，两头都可替换。](/images/posts/grafana/071-timeshiftgrafanabuzz-1w-issue-29/01-plugin-kinds.svg)

> 💡 **译注**：这里要分清插件的两种类型，否则评估「一个更新值不值得装」时会看错重点。**数据源插件**（Clickhouse、OpenHistorian）负责把面板发出的查询翻译成外部系统的请求，它决定 Grafana「能连什么、能查什么」；**面板插件**（BT Status Dot、Carpet Plot）只负责把查询回来的数据画成什么样的图，它决定「看得见什么」。Zabbix App 属于打包型插件，一次安装会同时带来数据源与一组预置仪表盘，所以它的更新往往同时改动查询能力和展示方式。另外，`$from` / `$to` 这类模板变量是 Grafana 在查询下发前做的字符串替换，插件必须自己做类型转换——Clickhouse 那条「支持 round 取整」就是补上了这个转换。

#### 即将举行的活动

在写代码的间隙，我们喜欢去各种会议和 meetup 上演讲、赞助和参会。我们也乐于把世界各地其他与 Grafana 相关的活动列出来。如果你正在组织这样的活动，告诉我们，我们会把它列在这里。

**Women Who Go Berlin：Go 工作坊 —— 用 Prometheus 和 Grafana 做监控与排障**｜德国柏林，2018 年 1 月 31 日

这个工作坊要讲的是让应用达到生产可用状态时最重要的主题之一：监控。我们会用你大概已经听过很多次的工具——Prometheus 和 Grafana，并用学到的东西去排查一个 bug 特别多的 Go 应用。

立即报名

**FOSDEM**｜比利时布鲁塞尔，2018 年 2 月 3–4 日

FOSDEM 是一个免费的开发者会议，成千上万名自由及开源软件的开发者聚在一起分享想法与技术。无需报名，欢迎所有人参加。

**Jfokus**｜瑞典斯德哥尔摩，2018 年 2 月 5–7 日

Carl Bergquist —— 快速演讲：监控？不是运维的问题

我们为什么要监控自己的系统？为什么不能再依赖运维团队了？他们以前是能做到的。现在正在发生什么变化？演讲内容：为什么我们要监控系统；过去是怎么运作的；正在改变的是什么；为什么需要转移关注点；每个人都应该 on-call；韧性才是目标（让人对质量负责的最好方式，就是把质量交给他负责）。

立即报名

Leonard Gram —— 演讲：DevOps 拆解

什么是 Site Reliability Engineer，这个角色和我老板想招的 DevOps 工程师有什么不同？我真的不想 on-call，我有得选吗？Docker 是我的代码该待的地方，还是我应该直接上 Serverless？以及，我为什么要关心这些？我会在梳理「DevOps 到底是什么」、以及服务器如何通过「云」被商品化的过程中，尝试回答其中一些问题。这是一场有观点的分享，来自一个已经 on-call 了六年的开发者，他想说服你也至少试一次。

立即报名

**Stockholm Metrics and Monitoring**｜瑞典斯德哥尔摩，2018 年 2 月 7 日

可观测性的三种方式 —— Logging、Metrics 与分布式追踪

来聊聊那些经常被混淆的遥测工具：Logging、Metrics 和分布式追踪。我们会展示如何用每一种工具捕获延迟，以及它们的工作方式有何不同。通过示例与讨论，我们会指出某些工具在特定边界场景下更具优势。讲完之后，我们会更清楚 Logging、Metrics 和分布式追踪各自以什么方式帮助我们理解应用。

立即报名

**OpenNMS —— 「Grafana」入门**｜网络研讨会，2018 年 2 月 21 日

IT 监控能在硬件损坏或性能瓶颈造成实际业务损失或中断之前就发现问题。强大的开源软件 OpenNMS 可以监控网络，包括所有接入设备，并记录各类数据供分析与规划使用。在 2018 年 2 月 21 日的下一场 OpenNMS 网络研讨会上，我们会介绍「Grafana」——一个基于 Web、可从多种数据源创建并展示仪表盘的工具，它可以和 OpenNMS 完美组合。

立即报名

**GrafanaCon EU**｜荷兰阿姆斯特丹，2018 年 3 月 1–2 日

趁门票还有余量，赶紧锁定 GrafanaCon EU 的座位！2018 年 3 月 1–2 日来阿姆斯特丹，参加为期两天、围绕 Grafana 及周边监控生态（包括 Graphite、Prometheus、InfluxData、Elasticsearch、Kubernetes 等）的演讲。

我们已经排好了一批令人兴奋的演讲，来自 Google、CERN、Bloomberg、eBay、Red Hat、Tinder、Automattic、Prometheus、InfluxData、Percona 等。门票售罄前记得下手。

了解更多

#### 本周推文

我们每周都会在 Twitter 上翻找有意思、好看的仪表盘并展示出来！#monitoringLove

> 于是我把 Maschine MK3 黑成了能控制 @grafana 的控制器 \o/ https://t.co/kgZP9koQ3w
>
> —— Felicia 竜の歯 (✿◠‿◠) (@Drachenkatze) 2017 年 12 月 29 日

干得漂亮！我懂那种一边打碟一边还想瞄一眼服务器请求数的心情。;)

#### Grafana Labs 在招人！

我们热爱开源软件，也享受攻克复杂挑战、构建未来的过程。我们的代码从全球各个角落发出，并且乐于与社区协作。如果这些让你心动，那你运气不错——我们在招人！

查看我们的开放职位

#### 我们做得怎么样？

感谢阅读本期的 timeShift。告诉我们你的想法！可以在下方本文评论区留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_29&pg=timeshiftgrafanabuzz-1w-issue-29&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_29&pg=timeshiftgrafanabuzz-1w-issue-29&plcmt=in-text)。

---

## 总结

- **4.6.3 是纯修复版本**：四条修复里三条是「显示不对/状态不对」，一条是 CloudWatch 的 alias 泄漏，说明这一阶段 Grafana 的迭代重心在把 4.6 的边角磨平，而不是加功能——大动作留给了三周后要发的 v5。
- **Graphite 1.1 这一条是战略信号**：Grafana Labs 的工程师直接参与上游存储项目的特性开发，意味着「把旧监控栈接进来」不只是写个数据源插件，还包括让旧栈本身变得更能用。
- **三篇社区文章对应三种「数据从哪来」**：应用自身埋点（Prometheus 客户端库）、平台层事件（Serverless 函数）、网络设备（WLAN AP 的 SNMP / 厂商接口）。共同点仍然是同一个：先把数据变成时间序列，再交给 Grafana 画。
- **插件更新要学会分级看**：quantile 函数修复、D3 import 修复属于「装了就该更」的正确性修复；Zabbix Triggers 面板重设计和多数据源支持属于「值得为它升级」的能力变更。
- **容易踩的坑**：带 `$from` / `$to` 的查询里做数值计算（比如取整）必须确认插件是否支持，否则模板变量会以字符串形式参与运算而报错；gzip + Gravatar 这类组合问题则提醒我们，反向代理层的开关会改变前端资源的加载行为。
- 一句话：这一周没有新版本号以外的产品变化，但「Grafana 生态往哪长」的三条线——上游项目、设备侧接入、插件能力——都各有一笔记录。
