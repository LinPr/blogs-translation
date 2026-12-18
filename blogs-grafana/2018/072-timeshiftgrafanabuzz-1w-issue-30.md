# timeShift(GrafanaBuzz, 1w) 第 30 期：用 Ansible 把部署事件画进 Grafana、OpenShift 无管理员权限监控与 2 个插件更新

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 30
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-30/
> 发布日期：2018-01-20

---

## 核心要点

- 本期主题是「图突然翘起来，是不是我刚才那次部署干的」：Ansible 通过 Grafana 的 annotation 功能把每次部署打点写进时间线，让「配置变更」与「指标异动」在同一根时间轴上对齐。
- OpenShift 监控的核心问题是权限：大量文章假设你能在同一个集群里跑 Prometheus，但若你对要监控的集群没有 admin 权限，就得换一种部署位置。
- 其余三篇社区文章覆盖 Spring Boot 指标监控、用 SimpleJSON 数据源把 NetFlow（Scrutinizer）接进 Grafana、以及 Stream 支撑 3 亿终端用户的监控栈选型。
- 插件侧 2 个更新：Druid 数据源加入 Post Aggregation、`thetaSketch` 支持与查询编辑器改进；Breadcrumb 面板新增对「从文件加载的仪表盘」的支持。
- Grafana 4.6.3 仍是当期稳定版，与上期修复清单相同；GrafanaCon EU 距开幕六周，门票告急。

## 导读

这一期的三篇主文其实在回答同一个问题：当指标出现异常时，你如何知道「发生了什么」而不只是「什么坏了」。Ansible 那篇给出的答案是 annotation——把部署作为一等对象写进 Grafana 时间线；OpenShift 那篇的答案是把监控侧从「集群内」挪到「集群外」；Spring Boot 那篇则回到最基础的一步，先把 JVM 与 HTTP 指标暴露出来。此外，NetFlow 与 Stream 的监控栈分别展示了「网络流量」和「大规模 SaaS」两种截然不同的数据规模下，Grafana 处在链路的什么位置。读完这一期，你会了解 annotation 的实际用法、无管理员权限时监控 OpenShift 的取舍，以及 Druid / Breadcrumb 两个插件这次到底补了什么。

---

### 欢迎来到 TimeShift

距离下一届 GrafanaCon 只剩六周，Grafana Labs 这边已经是群情激昂。我们排了一批很棒的演讲，你不会想错过。

本期的 TimeShift 覆盖 Grafana 的 annotation 功能、用 Prometheus 做监控、把 Grafana 与 NetFlow 集成，以及一窥 Stream 的监控栈内部。请享用！

#### 最新稳定版本

```
        Grafana 4.6.3 现已发布。本次修复包括：

        Gzip：修复开启 gzip 后 Gravatar 头像图片异常的问题 #5952
        Alert list：在仪表盘上添加手动 annotation 之后，仍能正常显示告警状态变化 #99513
        Alerting：修复使用 OR 运算符、且全部条件为假时规则被判定为 firing 的问题 #93183
        Cloudwatch：CloudWatch 不再把指标的默认 alias 显示出来 #101514，感谢 @mtanda

    立即下载 Grafana 4.6.3
```

#### 博客圈

[**实战演示：在 Grafana 里盯住你的 Ansible 部署！**](https://blog.octo.com/en/walkthrough-watch-your-ansible-deployments-in-grafana/)：图开始翘起来，平台行为变得不正常。是不是某次部署改了配置导致的？这篇文章讲 Grafana 新增的 annotation 功能，具体说是如何通过 Ansible playbook 创建部署 annotation。

[**在 OpenShift 中用 Prometheus 和 Grafana 做应用监控**](https://labs.consol.de/development/2018/01/19/openshift_application_monitoring.html)：有很多文章讲如何在同一个集群里跑 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-30&plcmt=in-text) 来监控 OpenShift，但如果你对需要监控的那个集群没有管理员权限呢？

[**用 Prometheus 与 Grafana 监控 Spring Boot 指标**](https://aboullaite.me/spring-boot-monitoring-prometheus-grafana/)：顾名思义，这篇文章带你配置 Prometheus 和 Grafana，来监控 Spring Boot 应用的指标。

[**如何把 Grafana 与 NetFlow 集成**](https://www.plixer.com/blog/configuration/netflow-to-grafana/)：了解如何用 Grafana 的 SimpleJSON 数据源监控来自 [Scrutinizer](https://www.plixer.com/products/scrutinizer/free-edition/) 的 NetFlow。

[**Stream & Go：为超过 3 亿终端用户提供新闻流**](https://stackshare.io/stream/stream-and-go-news-feeds-for-over-300-million-end-users)：[Stream](https://getstream.io/?ref=stackshare) 让你通过他们的 API 构建可扩展的新闻流与活动流，其服务被超过 3 亿终端用户使用。这篇文章讨论了他们的监控栈，以及为什么选择了某些组件和技术。

在「部署事件」与「指标曲线」之间建立对应关系，本身就是一种数据流：部署工具产生事件，事件被写入 Grafana 的 annotation 存储，面板刷新时再把事件渲染成时间轴上的竖线与标记。

![一次部署如何变成一个面板上的竖线：Ansible 在 task 执行时 POST 打点，annotation 存下时间戳与 tag，面板刷新时按当前时间范围取回事件，与指标曲线画在同一根时间轴上。](/images/posts/grafana/072-timeshiftgrafanabuzz-1w-issue-30/01-annotation-flow.svg)

> 💡 **译注**：annotation 之所以比「在聊天群里喊一声我发布了」有用，关键在于它存的是**时间戳**而不是文字。Grafana 在渲染面板时把 annotation 当作与指标并列的时间序列查询，按当前时间范围取回区间内的所有事件，再画成贯穿整个面板高度的竖线——因此它天然能跨多个 panel 对齐同一个时刻。反过来说，annotation 也有明确的边界：它不参与告警计算，也不能做聚合，本质上只是一个「带标签的时间点」。所以那篇 Ansible 文章真正有价值的部分不是 `POST` 这个动作，而是如何在 playbook 的哪个 task 上打点（部署开始还是结束）、以及如何让 annotation 带上足够区分环境的 tag（`tags` 字段），否则一次误发就会让时间轴糊成一片。

```
    GrafanaCon EU 门票卖得很快！

        距离 GrafanaCon EU 开幕还有六周！来听 Google、Bloomberg、Tinder、eBay 等的演讲！
        你不会想错过在阿姆斯特丹举行的这两天开源监控演讲与乐趣。
        趁门票售罄前拿下它！

        立即购票
```

#### Grafana 插件

这一周有两个插件更新要分享，都加了新功能或做了改进。更新插件很简单：自建 Grafana 用 `grafana-cli` 工具，Hosted Grafana 上一键即可更新。

```
            插件已更新

            Druid Data Source - 这次更新塞满了新特性。值得注意的增强包括：

                Post Aggregation 功能
                支持 thetaSketch
                查询编辑器改进

            立即更新

            插件已更新

            Breadcrumb Panel - Breadcrumb 面板是一个可以放进仪表盘的小面板，
            它会记录你访问过的其他仪表盘——让你能轻松回到之前看过的仪表盘。
            最新版本新增了对「从文件加载的仪表盘」的支持。

            立即更新
```

> 💡 **译注**：Druid 这次的三个更新指向同一个方向——把计算下推到数据源。`Post Aggregation` 是 Druid 原生查询里的概念：在数据节点完成聚合之后再对聚合结果做一次运算（比如两个聚合值相除得到比率），而不是把原始序列拉回 Grafana 再算；`thetaSketch` 则是 Druid 对近似去重计数的支持（类似 HyperLogLog），可以在不传输全部明细的前提下得到 UV 之类的基数指标。这两项都需要数据源插件认识对应的 JSON 结构，普通 SQL 数据源做不到。理解这一点，就能明白为什么「数据源插件」的能力边界往往决定了 Grafana 能问出多复杂的问题。

#### 即将举行的活动

在写代码的间隙，我们喜欢去各种会议和 meetup 上演讲、赞助和参会。我们也乐于把世界各地其他与 Grafana 相关的活动列出来。如果你正在组织这样的活动，告诉我们，我们会把它列在这里。

**SnowCamp 2018：Yves Brissaud —— 用 Prometheus 和 Grafana 做应用指标**｜法国格勒诺布尔，2018 年 1 月 24 日

我们会看看 Prometheus、Grafana 再加一点代码，如何让我们取得时间维度的数据，用来可视化应用状态，并为开发与调试提供帮助。

立即报名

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

#### 本周推文

我们每周都会在 Twitter 上翻找有意思、好看的仪表盘并展示出来！#monitoringLove

> 偶然发现 @grafana 支持 #emoji……让监控重新变得有趣起来：
>
> 😊 配绿色 - 一切正常
> 🤕 配橙色 - 有点不对劲……
> 😱 配红色 - 你最好快跑！！！
>
> [pic.twitter.com/IrKk37mmUV](http://pic.twitter.com/IrKk37mmUV)
>
> —— Victor Martin Garcia (@victormartin) 2018 年 1 月 15 日

就像我们对饼图说的那样：emoji 也要谨慎使用 ;)

#### Grafana Labs 在招人！

我们热爱开源软件，也享受攻克复杂挑战、构建未来的过程。我们的代码从全球各个角落发出，并且乐于与社区协作。如果这些让你心动，那你运气不错——我们在招人！

查看我们的开放职位

#### 我们做得怎么样？

以上就是第 30 期 TimeShift。你怎么看？还有别的类型的内容希望在这里看到吗？可以在下方本文评论区留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_30&pg=timeshiftgrafanabuzz-1w-issue-30&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_30&pg=timeshiftgrafanabuzz-1w-issue-30&plcmt=in-text)。

---

## 总结

- **annotation 补的是「因果」而不是「状态」**：指标只能告诉你系统现在怎么样，annotation 把「人做了什么操作」写进同一条时间轴，排障时才能把「图翘起来」和「十分钟前的部署」直接连线。它的边界也很清楚：只记时间点，不参与计算。
- **OpenShift 那篇的核心是权限模型**：集群内跑 Prometheus 是最简单的方案，但它要求 admin 权限；没有管理员权限时，只能靠集群外采集或委托给平台方，这是组织边界而非技术选型问题。
- **Spring Boot + Prometheus 是最标准的入门路径**：暴露 `/actuator/prometheus`、配置抓取、在 Grafana 里建面板，三步就能拿到 JVM、HTTP 请求与连接池指标——这也是绝大多数「Grafana 入门」教程的起点。
- **SimpleJSON 是接非标准数据源的后门**：NetFlow 这类既不是时序库也不讲 PromQL 的系统，用 SimpleJSON 自己写一个 HTTP 小服务把数据翻译成 Grafana 认识的格式，比等官方插件更快。
- **Druid 的更新说明「下推计算」是数据源插件的竞争力所在**：Post Aggregation 与 thetaSketch 都把计算留在数据节点，减少回传数据量，代价是查询表达能力被绑定在特定后端上。
- 一句话：这一期在教人回答一个非常具体的问题——「这次的异常，是不是我改的？」
