# timeShift(GrafanaBuzz, 1w) 第 1 期：Grafana 周报开刊

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 1
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-1/
> 发布日期：2017-06-24

---

## 核心要点

- Grafana 官方新开周报栏目 timeShift（GrafanaBuzz, 1w），每周五下午发一期，专门收录社区里围绕 Grafana 的链接与文章，创刊号于 2017-06-24 发布。
- 创刊号收录 6 篇外部文章：4 篇讲监控栈搭建与仪表盘制作（含 InfluxDB、Prometheus、Docker Swarm），2 篇是 Grafana 的「非运维」用法（加密货币行情、Arduino 气象站）。
- Grafana v3 引入可插拔架构后，插件累计安装量已超过 100,000 次，自建实例与 Hosted Grafana 都可以直接从官网浏览和安装插件。
- 本期插件动态三条：新增 **Carpet plot** 面板（heatmap 的变体，多一组显示选项）、新增 **DalmatinerDB** 数据源；**Gnocchi** 插件已改名，老用户必须先卸载旧版再装新版。
- 首期 MVC（Most Valuable Contributor）授予 [thuck](https://github.com/thuck)（Denis Doria），感谢他提交的一批 PR。

## 导读

这是 timeShift 周报的创刊号，回答的是「Grafana 社区这一周有什么值得读的东西」。栏目结构从第一期就定下来了：博客圈、插件与仪表盘、本周贡献者、读者反馈，此后的几十期基本沿用。创刊号的价值不只在推荐了哪几篇文章，更在于它记录了 2017 年年中的生态状态——Grafana 3 的插件机制刚落地、安装量破十万，社区已经从「怎么搭监控栈」扩展到拿 Grafana 看加密货币行情和自家气象站。读完你能拿到两份清单：一份是入门监控栈的阅读顺序，一份是当时可以马上装上的插件。

---

## timeShift 是什么

TimeShift 是我们新开的一个博客系列，每周整理一份围绕 Grafana 以及不断壮大的 Grafana 社区精选出来的链接与文章。每周我们都会看到一些很好的文章：有人写自己怎么用 Grafana，有人写怎么做出好用的仪表盘，还有大量关于开源监控现状的讨论。我们想把这些信息集中到一处，于是决定每周五下午发一篇文章，挑出其中一些精彩内容。

> 💡 **译注**：栏目名里的「1w」是 one week 的意思，即周刊节奏。这种「官方出面做聚合」的做法在 2017 年的开源监控圈里很关键——当时没有成熟的中文或英文周报，社区讨论散落在 Medium、个人博客和各家公司的技术博客里，官方周报相当于给生态建了一个索引。想追 Grafana 这几年的演进脉络，把 timeShift 从第 1 期顺着读下去，比读 release notes 更直观。

## 来自博客圈

- [**开源监控实践第二篇：在 Grafana 里做出第一块仪表盘**](https://medium.com/@SergeyNuzhdin/going-open-source-in-monitoring-part-ii-creating-the-first-dashboard-in-grafana-ada59a4ced2e?__s=me1qpmgt4arywa7zdfsa)：三篇系列中的第二篇，讲怎么把一套开源监控栈拼起来。可以先看[第一篇](https://medium.com/@SergeyNuzhdin/going-open-source-in-monitoring-part-0-intro-dffa2b40665f)。
- [**从 InfluxDB 到 Grafana：实时可视化时间序列数据**](https://www.codementor.io/ashish1dev/influxdb-to-grafana-visualizing-time-series-data-in-real-time-5hxhaq0uj)：一篇面向入门的文章，介绍时间序列、InfluxDB 与 Grafana，带你一步步做出第一块仪表盘。
- [**用 cAdvisor、InfluxDB 和 Grafana 监控 Docker Swarm**](https://botleg.com/stories/monitoring-docker-swarm-with-cadvisor-influxdb-and-grafana/)：搭一套可扩展的 Docker Swarm 监控方案，自动监控 swarm 中运行的所有主机与容器。
- [**用 Grafana 和 Prometheus 做自动化监控**](https://serradev.wordpress.com/2017/06/12/automated-monitoring-with-grafana-and-prometheus/)：Fabio 做了一个 Docker 镜像，帮他把 Grafana 仪表盘在各个环境之间保持同步。

我们看到的很多文章都在讲监控的 devops 那一面，但看大家把 Grafana 用到别的场景里同样有意思。

- [**监控加密货币数据**](https://steemit.com/monitoring/@masterofnoneds/monitoring-cryptocurrency-data-with-grafana-dashboard)：Masterofnoneds 正在为 [Coinmarketcap.com](http://Coinmarketcap.com) 上按市值排名的前 25 种加密货币做一块仪表盘。我们希望不久能在[仪表盘仓库](https://grafana.com/dashboards?utm_source=blog&utm_campaign=timeshift&pg=timeshiftgrafanabuzz-1w-issue-1&plcmt=in-text)里看到它。
- [**用 InfluxDB 和 Grafana 监控天气（外加一堆 Arduino）**](https://dzone.com/articles/monitoring-the-weather-with-influxdb-and-grafana-a)：IoT 时代，为什么不自己做一个联网气象站，而非要花钱买现成的呢？

> 💡 **译注**：这几篇推荐其实隐含了一条 2017 年的典型技术栈：采集端用 cAdvisor / Arduino / exporter，存储端用 InfluxDB（当时 Prometheus 还是新选项），展示端用 Grafana。第三篇里 cAdvisor 已经在做容器级指标，第四篇里 Prometheus 开始被拿来和 InfluxDB 对比——这两条路线后来分出了 Prometheus + Grafana 的主流组合与 InfluxDB 2.x 的自成一派。创刊号这一页，正好是一个转向点上的快照。

## 插件与仪表盘

我们很高兴地看到，自从 Grafana v3 推出新的可插拔架构以来，插件安装量已经超过 100,000 次。你可以在自己的自建环境或 Hosted Grafana 实例里，从[官网](https://grafana.com/plugins?utm_source=blog&utm_campaign=timeshift&pg=timeshiftgrafanabuzz-1w-issue-1&plcmt=in-text)发现并安装插件。下面是一些最近新增和更新的插件。

- **Carpet plot**：heatmap 图表面板的一个变体，多了一组显示选项。
- **DalmatinerDB**：一个不搞花活、专为指标场景打造的数据库。
- **Gnocchi**：这个插件改名了。用户应当先卸载旧版本，再安装这个新版本。

下图示意 v3 之后插件是怎么进入一个 Grafana 实例、又分别挂到哪些扩展点上的：

![Grafana 3 的插件路径：插件从 grafana.com 注册表装进实例，panel 插件挂到前端的可视化类型上并直接影响浏览器里的 dashboard 渲染，datasource 插件则在服务端把查询翻译成时序后端的原生协议。](/images/posts/grafana/036-timeshiftgrafanabuzz-1w-issue-1/01-plugin-arch.svg)

> 💡 **译注**：Grafana 3.0 的插件机制把扩展点分成几类，最常见的是 panel 与 datasource。panel 插件是纯前端资源，注册一种新的可视化类型，装完刷新浏览器就能在图表类型里选到；datasource 插件则要处理后端查询——3.0 初期仍以 HTTP 转发为主，后续版本才把数据源插件拆出真正的后端插件（backend plugin）形态，以便在服务端做查询下推与流式返回。这也解释了为什么 Gnocchi 这种改名的插件必须「先卸载再安装」：插件 id 变了，旧版的 `plugin.json` 与面板里保存的引用不会自动迁移。

## 本周 MVC（Most Valuable Contributor）

每周我们会表彰一位 Grafana 贡献者，感谢他提交的所有 PR、bug 报告与反馈。绝大多数的修复和改进都来自我们出色的社区！

### [thuck](https://github.com/thuck)（Denis Doria）

感谢你提交的所有 PR！

## 你怎么看

这一系列文章里有什么你特别想看到的内容吗？太长？太短？无聊得要命？告诉我们。可以在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift&pg=timeshiftgrafanabuzz-1w-issue-1&plcmt=in-text)发帖。有你的帮助，我们才能把它做成一份真正有用的资源。

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift&pg=timeshiftgrafanabuzz-1w-issue-1&plcmt=in-text)。

---

## 总结

- **这是一份「索引」，不是教程**：timeShift 每期把散落在各处的 Grafana 相关文章收拢成一个列表，价值在于筛选与编排；想动手还是得点进原文。
- **创刊号记录了一个转折点**：一边是 InfluxDB 为主流的监控栈教程，一边是 Prometheus 开始出现在标题里，2017 年年中正是两条时间序列路线并行、尚未分出胜负的时候。
- **插件生态是这一期的隐含主线**：10 万次安装说明 v3 的可插拔架构被接受了，而 Gnocchi 改名的处理方式也提醒使用者——插件身份（id）一旦变化，卸载重装是唯一安全的升级路径。
- **周报的栏目结构从第 1 期就定型**：博客圈 / 插件与仪表盘 / 本周贡献者 / 读者反馈，这个骨架后来沿用了数十期，读任意一期都能快速定位到自己关心的部分。
- 一句话：2017 年 6 月的一个周五下午，Grafana 官方开始用「每周一封简报」的方式，把社区的声音收进同一个频道。
