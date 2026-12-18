# timeShift（GrafanaBuzz，周报）第 45 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 45
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-45/
> 发布日期：2018-05-19

---

## 核心要点

- **Grafana 5.1.3** 发布，只修一件事：Firefox 下拖动滚动条时 Graph 面板图例文字跟着位移（#11830）。
- 本期首次出现跨公司规模化的监控演进叙事：Slack 从 Ganglia → Graphite → Prometheus 的完整迁移。
- Pinterest 的 Pintrace 是基于 Zipkin 的分布式追踪系统，记录从移动端到后端服务的端到端性能数据。
- 博客圈 4 篇：Azure + Grafana 监控演讲视频、MapR 预测性维护示例、cAdvisor 监控 Docker 上下篇、用 Manala 在 100 行内拉起 Telegraf + InfluxDB + Grafana。
- 招聘扩到纽约/斯德哥尔摩与远程共**四个岗位**。

## 导读

这是 timeShift 的第 45 期。版本部分只有一个 Firefox 的渲染 bug 修复，几乎可以当作「5.1 补丁线收尾」的信号。真正的信息量在活动板块：旧金山的 Metrics and Monitoring meetup 请来了 Pinterest 和 Slack 的工程师，一个讲基于 Zipkin 的分布式追踪，一个讲四年间从 Ganglia 到 Graphite 再到 Prometheus 的迁移史——这类「真实公司为什么换监控」的一手叙述，比任何工具对比文档都有价值。博客圈部分则偏教程：cAdvisor 采集容器指标、Ansible 一键拉起监控栈，适合直接照着搭环境。读完你能理解追踪系统在 2018 年是怎么落地的，也能拿到几条立刻能用的容器监控路径。

---

### 欢迎回到 TimeShift

除了每周例行的 Grafana 相关文章汇总与活动预告，我们很高兴地宣布 **Grafana v5.1.3 已发布**！另外——**我们正在招人！** 记得看看我们的[开放职位](https://grafana.com/about/hiring?utm_source=blog&utm_campaign=timeshift_45&pg=timeshiftgrafanabuzz-1w-issue-45&plcmt=in-text)。

#### 最新版本：Grafana 5.1.3

这个补丁版本修复了 Firefox 上的一个滚动问题：在 Graph 面板里，图例文字会随着每次拖动滚动条而位移（#11830）。看看 Grafana v5.1 还有什么新东西。

**立即下载 Grafana 5.1.3**

#### 博客圈精选

[**[视频] 用 Azure 与 Grafana 做监控**](https://youtu.be/GjDzwEcpC4o)：Grafana 核心团队的 Daniel Lee 最近在斯德哥尔摩的 .NET 开发者大会 Swetugg 上做了演讲。在这场演讲里，Daniel 讨论了 whitebox monitoring（白盒监控）、现场演示了 Azure Monitor 插件，并展示了如何自建自定义的 Grafana 集成。

[**MapR 的预测性维护**](https://github.com/mapr-demos/predictive-maintenance)：这个项目演示了如何在 MapR 上构建预测性维护应用，用来监控工厂 IoT 设备的实时状态。教程部分详细写了工具的安装与配置步骤，还附带一份示例数据集帮你上手。

[**如何用 cAdvisor 监控 Docker 容器**](https://www.neteye-blog.com/2018/04/how-to-monitor-docker-containers-using-cadvisor-part-1/) – **[第 1 篇](https://www.neteye-blog.com/2018/04/how-to-monitor-docker-containers-using-cadvisor-part-1/)** **|** **[第 2 篇](https://www.neteye-blog.com/2018/05/how-to-monitor-docker-containers-using-cadvisor-part-2/)****：** 两篇文章教你安装与配置 cAdvisor，从宿主机以及其上运行的容器采集性能数据，并用 Grafana 把指标可视化。

[**用 Manala 简单地置备一套 Telegraf + InfluxDB + Grafana 监控栈**](https://teke42.wordpress.com/2018/05/11/provisionner-simplement-une-stack-de-monitoring-telegraf-influxdb-grafana-avec-manala/)：Manala 是一套旨在简化服务器环境安装与配置的 Ansible 工具集。这篇文章展示了如何用 Manala 在不到 100 行配置里轻松拉起一套监控栈。

> 💡 **译注**：5.1.3 这条修复看着只是像素级的小 bug，但它暴露的是「图例与滚动条共享同一段布局」这个设计约束：Graph 面板的图例位置是相对绘图区计算的，而滚动容器变化会触发重排，若图例宽度参与布局计算，每滚一格就会把文字推一下。这类问题的判断标准很直接——新功能（5.1 引入的可滚动图例）在特定浏览器（Firefox）的滚动事件模型下出现偏差，说明只在滚动事件语义有差异的引擎上才会复现。排查这类「只在一个浏览器里抖」的问题时，先怀疑事件触发的时机与频率，而不是 CSS 本身。

#### 我们正在招人！

我们在纽约/斯德哥尔摩以及远程共有四个开放岗位在招工程师！你对开源软件有热情吗？你喜欢攻克复杂挑战来构建未来吗？想和很棒的人一起工作吗？来做我们团队的下一位成员。

查看我们的开放职位

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**Innovate Everywhere: Choosing the Right Tools when Building your SRE Toolchain | Webinar - 2018 年 5 月 30 日 13:00 EDT**

Leonard Gram —— 一起看看 SRE 团队可以搭起哪些关键工具，来驱动创新与可用性的文化。

听众可以了解到：

- 行业对服务可靠性与可用性的预期
- 如何为组织里每个人创建简单、轻量的系统表达
- VictorOps、Grafana 和 InfluxData 如何协同，构成一套 engagement system（参与体系）

**San Francisco Metrics and Monitoring | 2018 年 5 月 30 日**

*Slack 与 Pinterest 的监控与分布式追踪*

Naoman Abbas，Pinterest —— 在 Pinterest，我们部署了 Pintrace，一个基于 Zipkin 的分布式追踪系统。Pintrace 记录请求执行路径上的端到端性能数据，范围从移动应用一直到后端服务。随着使用者发现新的数据需求、以及新的子系统接入我们的追踪体系，Pintrace 也在持续演进。

George Luon，Slack —— 过去四年里，随着需求演进，Slack 实现过多种监控方案。最初是 Ganglia，然后是迁往 Graphite 的大迁移，现在轮到 Prometheus 了。来听我们复述遇到的挑战、得到的发现以及取得的成功。

**Monitorama 2018 PDX | 俄勒冈州波特兰 - 2018 年 6 月 4–6 日**

再次加入我们，听行业专家与社区领袖讨论监控与可观测性的最新方法。了解世界上一些最大的 Web 架构正在使用哪些工具与技巧。

**TimeSeries Boston | 2018 年 7 月 17 日**

Jacob Lisi：*Kubernetes 长什么样？用 Grafana 做性能监控与可视化* —— 监控 Kubernetes 对理解集群的健康与性能至关重要，但哪些指标才最该放进 dashboard、最该用来告警？Jacob 会讲如何用 Grafana Kubernetes 插件和 PromQL 最有效地监控与可视化你的 Kubernetes 集群。讨论的话题包括：(1) 监控 Kubernetes 时该采什么、怎么采；(2) 如何把 Kubernetes 当数据源，让你的 Grafana dashboard 上一个台阶；(3) 管理多个集群时该怎么办。这些话题都会讲到，帮大家把 Kubernetes 监控做到最好。

**2018 Sensu Summit | 俄勒冈州波特兰 - 2018 年 8 月 22–23 日**

我们是今年 Sensu Summit 的自豪赞助商！夏天来波特兰玩，顺便从监控领域最锐利的运维工程师那里学到一大堆东西！

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 这个更好！— Dan Bond (@danbondd) 2018 年 5 月 16 日

除了监控，Grafana 现在还能用来画两点透视的建筑图。

#### 感谢阅读

你希望在这里看到什么？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_45&pg=timeshiftgrafanabuzz-1w-issue-45&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_45&pg=timeshiftgrafanabuzz-1w-issue-45&plcmt=in-text)。

## 总结

- 5.1.3 只是一个 Firefox 渲染修复，说明 5.1 补丁线已进入收尾；这类「单一 bug 补丁」通常意味着主干的注意力已经转向下一个特性版本。
- Slack 的 Ganglia → Graphite → Prometheus 三段式迁移不是工具偏好问题，而是每一代都撞上了上一代的天花板（采集模型、查询能力、运维成本依次成为瓶颈）。
- Pinterest 的 Pintrace 说明 2018 年的分布式追踪落点仍是「自建 + Zipkin 生态」，端到端路径要覆盖移动端，跨端上下文传递才是真正的难点。
- 容器监控的入口始终是 cAdvisor：它从宿主机采集容器级 CPU/内存/网络，再交给 Prometheus 抓取——这两篇教程的价值在于把「采什么」和「怎么画」串起来了。
- 会议日期、招聘岗位信息时效性很强，只在该时间窗内有效。
