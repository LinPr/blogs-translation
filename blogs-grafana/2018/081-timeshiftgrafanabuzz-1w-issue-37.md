# timeShift（GrafanaBuzz，周报）第 37 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 37
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-37/
> 发布日期：2018-03-24

---

## 核心要点

- GrafanaCon EU 的全部演讲视频已上传到 Grafana 的 YouTube 频道，演讲者幻灯片也会陆续在官网 GrafanaCon 页面提供下载。
- 当前稳定版仍是 **Grafana 5.0.3**，本期没有新补丁发布。
- 官方推荐的追踪组合是 **Zipkin + OpenTracing**：先用 OpenTracing 给 PHP 微服务打点，再把 trace 落到 Grafana dashboard 上展示。
- Google 开源的 Cloudprober 做黑盒探测，可直接对接 Prometheus + Grafana 技术栈，补上「从外部看服务是否活着」这一层。
- 唯一更新的插件是 Zabbix App，主要为 v5 兼容性、大屏下的 triggers 视图和若干 bug 修复。

## 导读

这是 Grafana 周报 timeShift 的第 37 期，属于典型的「生态速览」而非技术长文：正文的主体是五篇社区文章的导语，加一条插件更新和一条推文。它回答的问题是「这一周 Grafana 生态里发生了什么、有哪些值得读的第三方文章」。最值得留意的是两条线索：一是 GrafanaCon EU 的视频资源正式落地，意味着大会内容从现场变成了可复用的学习材料；二是 Zipkin + OpenTracing 那篇文章，把「追踪」这件事和 Grafana 的展示能力接了起来——在 2018 年，这已经是 Tempo 出现之前的主流做法。读完你能拿到一份可直接点开的阅读清单，也能看出当时 Grafana 在可观测性版图里主要扮演「展示层」的角色。

---

### 欢迎回到 TimeShift

我很高兴地宣布，GrafanaCon EU 的所有演讲都可以在我们的 [YouTube 频道](https://www.youtube.com/playlist?list=PLDGkOdUX1UjpXR6BexaDoOIc0ksE2MzFI) 上看到了！我也会把这些视频嵌入官网的 [GrafanaCon 页面](https://grafana.com/grafanacon?pg=timeshiftgrafanabuzz-1w-issue-37&plcmt=in-text)，并陆续补上所有演讲者幻灯片的下载链接。我还在整理这次活动的几百张照片，之后会搭一个相册，让你看看大家在 GrafanaCon 上玩得多开心。希望你喜欢本周的文章与更新清单！

#### 最新稳定版本

Grafana **5.0.3** 现已可用。查看完整的 release notes 了解 Grafana v5.0.3 的特性与修复。

**立即下载 Grafana 5.0.3**

#### 博客圈精选

[**GrafanaCon EU：设计与可观测性**](https://victorops.com/blog/grafanacon-eu-design-and-observability)：VictorOps 今年作为金牌赞助商参与了 GrafanaCon EU，我们很高兴他们参与其中。在一次以设计为中心的对话之后，Hannah 开始思考：为什么设计对数据驱动的团队如此重要？监控、数据与设计领域的专家恰好都聚在一处，GrafanaCon 正是提出这个问题的完美场合。

[**Cloudprober：开源的黑盒监控软件**](https://opensource.googleblog.com/2018/03/cloudprober-open-source-black-box.html)：Google Open Source 刚刚发布了关于他们黑盒监控项目 [Cloudprober](http://github.com/google/cloudprober) 的文章。Cloudprober 提供了一种简单的方式，与你的 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-37&plcmt=in-text) 和 Grafana 技术栈集成。

[**用 Zipkin 和 OpenTracing 追踪你的微服务应用**](https://www.cncf.io/blog/2018/03/19/trace-your-microservices-application-with-zipkin-and-opentracing/)：在第一次 CNCF Italy Meetup 上，Walter 分享了他用 Zipkin 和 OpenTracing 给一个 PHP 微服务环境做插桩的经验。他讨论了追踪的重要性与价值，并展示了一些漂亮的 Grafana dashboard。文章底部附有视频。

[**vCloud Director 的 Grafana Dashboard**](https://mycloudrevolution.com/en/2018/03/18/grafana-dashboard-for-vcloud-director/)：Markus 想更深入地了解 Grafana，于是想到可视化他的 vCloud Director 数据。在这篇文章里，他一步步走完整个流程，描述了技术栈的每个组成部分，并展示了搭建自己的监控栈有多容易。他还提到了我们曾在 timeShift 里推荐过的另一篇[文章](https://jorgedelacruz.uk/2017/07/26/looking-perfect-dashboard-influxdb-telegraf-grafana-part-viii-monitoring-veeam-using-veeam-enterprise-manager/)，那时他从中学到了不少。

> 💡 **译注**：这篇 Zipkin + OpenTracing 的文章值得单独说一下为什么在当时重要。2018 年初，metrics 有 Prometheus、日志有 Loki 之前的各种方案，但 traces 还处在「有工具、没共识」的阶段：OpenTracing 只定义 API（怎么打点），Zipkin 只负责收集与存储（trace 落到哪），两者之间没有强绑定，所以你能看到有人用 Jaeger 配 OpenTracing、也有人用 Zipkin 配 OpenTracing。Grafana 在这个组合里的位置很明确——它不存 trace，只做展示，这也是后来 Grafana 自己去做 Tempo 的动机：展示层有了，存储层却一直捏在别人手里。

[**如何用 Kubernetes 搭建 NetApp Harvest（使用预构建容器镜像）**](http://www.dburkland.com/how-to-setup-netapp-harvest-using-kubernetes-using-pre-built-container-image/) 与 [**如何用 Docker 搭建 NetApp Harvest（使用预构建容器镜像）**](http://www.dburkland.com/how-to-setup-netapp-harvest-using-docker-using-pre-built-container-image/)：我们有两篇文章帮你搭好 NetApp Harvest。如果你不熟悉 NetApp Harvest，可以看看 GrafanaCon NYC 上的[两场](https://www.youtube.com/watch?v=lUxch3sxSJs)[演讲](https://www.youtube.com/watch?v=Wnclqc2rVf8)，它们提供了一些背景与洞察。

#### Grafana 插件

随着 Grafana 5 的发布，很多插件作者会想用上新特性，并更新插件的外观与体验。我预计未来几周会有大量新增和更新的插件，而我们已经让安装与更新变得很简单——自建 Grafana 用顺手的 grafana-cli 工具，用 Hosted Grafana 的话一键更新。

**插件更新**

- **Zabbix App** —— Grafana 的 Zabbix 应用本周更新，增加了 v5 兼容性、改善了在大屏上的 triggers 视图，并包含若干 bug 修复与改进。

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 我的 @surface Book 2 上贴着 @circleci @travisci @chocolateynuget @cakebuildnet @github @gitlab @digitalocean @PowerShell_Team @waffleio @grafana @InfluxDB @VictorOps @torproject @startupfndtn @dotnet（还有空位能再贴几个）—— Jan De Dobbeleer (@jan_joris) 2018 年 3 月 12 日
>
> 很荣幸能多次出现在你的 Surface Book 2 上。把地址发给我们，我们再给你贴一个 Grafana logo ;)

#### Grafana Labs 正在招人！

我们对开源软件充满热情，也乐于攻克复杂挑战来构建未来。我们的代码从全球各个角落发出，并且热爱与社区协作。如果你觉得这很带劲，那你运气不错——我们正在招人！

查看我们的开放职位。

#### 我们做得怎么样？

好了，这一期又结束了。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_37&pg=timeshiftgrafanabuzz-1w-issue-37&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_37&pg=timeshiftgrafanabuzz-1w-issue-37&plcmt=in-text)。

## 总结

- 本期没有新版本，稳定版停在 5.0.3；周报的价值在于「资源汇总」，尤其是 GrafanaCon EU 视频上线，让大会内容从一次性事件变成可查阅材料。
- Cloudprober 补的是黑盒监控：它从外部发起探测、把结果变成 Prometheus 指标，与「应用自己上报指标」的白盒方式互补，两者组合才是完整的可用性视图。
- Zipkin + OpenTracing 的组合反映了 2018 年 trace 生态的分工：OpenTracing 管 API，Zipkin 管存储，Grafana 管展示；三者的边界清晰，但也意味着 Grafana 在 trace 上尚无自己的存储方案。
- 插件更新只有 Zabbix App 一条，说明 v5 发布初期的插件适配还在进行中——每逢大版本，插件的兼容性跟进总是滞后于核心。
- 阅读这类周报要注意它的时间语境：文中提到的工具与做法在当年是主流，但其中一部分（如 OpenTracing）后来已被 OpenTelemetry 取代，别把当时的选型当成今天的默认答案。
