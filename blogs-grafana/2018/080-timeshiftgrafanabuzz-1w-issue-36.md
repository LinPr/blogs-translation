# timeShift（GrafanaBuzz，周报）第 36 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 36
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-36/
> 发布日期：2018-03-17

---

## 核心要点

- 在阿姆斯特丹举办的 GrafanaCon EU 2018 上，Grafana **5.0 stable** 正式发布；当时最新补丁版是 **5.0.3**。
- Grafana Labs 收购 Kausal，后者的联创 Tom 与 David 以及 Goutham 加入团队，方向是把 Prometheus 推向更广泛的用户。
- 插件生态继续扩张：本期新增 Instana、Moogsoft AIOps、USGS Water Services、Sumo Logic 四个数据源/应用插件。
- ClickHouse 数据源新增 adhoc filters 支持与 `$unescape` 宏，专门处理多值字符串变量里的单引号转义问题。
- WorldPing 每月 100 万次检查以内免费，可用于从全球多点探测 Web 应用性能。

## 导读

这是 Grafana 周报 timeShift 停更数周后回归的一期，主要任务是把 GrafanaCon EU 2018 的现场消息补上：Grafana 5.0 stable 在大会上正式发布，同期还带着 5.0.3 的补丁版本。除大会消息外，本期最有长期价值的两块内容是插件更新清单和博客圈精选——前者能看出 2018 年初 Grafana 插件生态正在从「可视化的图」往「APM/IoT/日志数据源」扩张，后者的几篇文章恰好覆盖了 v5 新增的 provisioning 能力。读完你能拿到这一周 Grafana 生态里真正发生的变化，以及一份可以直接点开读的周边文章清单。

---

### 欢迎回到 TimeShift

休息了几周忙碌的日子之后回来真好，我们有很多更新和文章要分享。在阿姆斯特丹举办的 GrafanaCon EU 2018 期间，我们正式发布了 [Grafana 5.0 stable](https://grafana.com/grafana/download?utm_source=blog&utm_campaign=timeshift_36&pg=timeshiftgrafanabuzz-1w-issue-36&plcmt=in-text)！尽管「东方野兽」（Beast from the East）风暴横扫欧洲、让两位演讲者滞留途中，大会依然售罄，我们为这场活动深感自豪。我们正在为下一届 GrafanaCon 征集选址建议（想想看：某个**温暖**的地方）。

感谢所有演讲者、赞助商和参会者，让 GrafanaCon 如此成功。我们被收到的正面反馈淹没，也很自豪能成为这样一个活跃而热忱的开源社区的一部分。很快你就可以在 [grafana.com](https://grafana.com/grafanacon?pg=timeshiftgrafanabuzz-1w-issue-36&plcmt=in-text) 上查看每场演讲的视频、下载演示幻灯片；在它们准备好之前，[直播回放](http://youtube.com/grafana) 仍然可以看。

从下面这张照片你能看出来，Grafana Labs 团队正在疯狂扩张（而且我们正在[招人](https://grafana.com/about/hiring?utm_source=blog&utm_campaign=timeshift_36&pg=timeshiftgrafanabuzz-1w-issue-36&plcmt=in-text)）。我们很高兴欢迎来自 [Kausal](http://kausal.co) 的 Tom 和 David，以及 [Goutham](https://twitter.com/putadent) 成为团队最新成员。下次我们得换个更大的舞台了！

#### 最新稳定版本

Grafana **5.0.3** 现已可用。查看完整的 release notes 了解 Grafana v5.0.3 的特性与修复。

**立即下载 Grafana 5.0.3**

#### 博客圈精选

[**Kausal 加入 Grafana Labs，把 Prometheus 带给大众**](https://kausal.co/blog/grafana-labs-to-acquire-kausal/)：如前所述，Grafana Labs 已收购 Kausal，双方同样对开源软件充满热情。这篇文章提供了关于这次收购以及我们未来计划的更多细节。

[**Instana 发布 Grafana 插件，实现无缝集成、可定制 dashboard 与多数据源**](https://www.instana.com/press-releases/instana-releases-grafana-plugin-to-enable-seamless-integrations-customizable-dashboards-and-multiple-data-sources/)：我们很高兴把 [Instana 数据源](https://grafana.com/plugins/instana-datasource?pg=timeshiftgrafanabuzz-1w-issue-36&plcmt=in-text) 加入不断增长的插件列表。这个新插件让你可以可视化来自 Instana「面向动态应用的 AI 驱动 APM」的应用、服务与网站性能指标。

[**用 worldPing 监控你的网站状态**](https://www.elarraydejota.com/monitoriza-el-estado-de-tu-web-con-worldping-grafana/)：WorldPing 是我们自家的网络性能监控产品。[WorldPing](https://grafana.com/cloud/worldping?pg=timeshiftgrafanabuzz-1w-issue-36&plcmt=in-text) 让你从全球不同位置监控 Web 应用的性能，每月最多 100 万次检查免费。Jota 写了一篇上手指南，展示安装并开始监控应用性能有多简单。

[**自动又神奇地 provisioning Grafana 数据源与 Dashboard**](https://medium.com/56kcloud/provisioning-grafana-data-sources-and-dashboards-auto-magically-e27155d20652)：Grafana 5 的新特性之一是通过配置文件 provisioning dashboard 与数据源。这篇文章带你过一遍这个新功能。

[**用 Prometheus 做监控**](https://kjanshair.github.io/2018/02/20/prometheus-monitoring/)：Grafana 是 Prometheus 的推荐可视化工具，而这个项目的采纳率高得惊人。这篇文章讲了 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-36&plcmt=in-text) 的基础、这套技术栈的组件，以及如何用 Grafana 可视化你的数据。

[**用 Zabbix 和 Grafana 监控伦敦地铁线路**](http://www.communig8.com/articles/67-technical/156-using-zabbix-to-monitor-tfl-underground-rail-lines)：一篇关于监控伦敦地铁状态的短文。我只能想象看到纽约 MTA 数据的 dashboard 会是什么样——满眼都是红色。

[**用 Conectric 的 IoT 传感器、Elasticsearch 与 Grafana 可视化房间气候数据**](https://medium.com/conectric-networks/visualizing-room-climate-data-with-conectrics-iot-sensors-elasticsearch-grafana-3254265bf35a)：Conectric 的同事们写了一篇 walkthrough，讲如何在 Grafana 里可视化他们传感器的数据。他们还附了一段视频演示，带你走完整个过程。

> 💡 **译注**：这一期的文章清单里藏着一条很关键的技术脉络。上面那篇讲 provisioning 的文章之所以值得单独点出来，是因为它讨论的正是 v5.0 刚刚落地的能力：dashboard 与数据源从「在 GUI 里点出来的对象」变成「可以提交进 Git 的文件」。这件事的意义不在省几次点击，而在于它让 dashboard 的定义第一次可以被 review、被回滚、被多环境复用——在此之前，要在 dev / staging / prod 之间同步一套 dashboard，只能靠导出 JSON 再手动导入。

#### Grafana 插件

我们忙着把 Grafana 5.0 发出去的时候，没太多时间审阅新增和更新的插件。这一周我们有一大堆要分享。安装插件并保持更新很容易——自建 Grafana 用顺手的 grafana-cli 工具，用 Hosted Grafana 的话一键就能更新。

**新插件**

- **Instana Data Source** —— Instana 是一个监控微服务的 APM。它使用 Dynamic Focus 查询在 Grafana 里展示指标。
- **Moogsoft AIOps App** —— Moogsoft AIOps 应用提供丰富的报表与 dashboard 功能，可以直接在 AIOps 内部访问。
- **USGS Water Services Data Source** —— 这个来自 Natel Energy 的新数据源是一个很好的例子，说明你可以用 Grafana 可视化各种开放数据。这个数据源让你能方便地浏览 USGS Water Services 的实时传感器数据。期待看到更多这类插件！
- **Sumo Logic Data Source** —— 有了 Sumo Logic 的新数据源，你可以查看来自 Search Job API 的指标与表格数据。

**插件更新**

- **Clickhouse Data Source** —— 这个数据源有一次很亮眼的更新，带来两个新特性：
  - 支持 adhoc filters
  - 新增 `$unescape` 宏。它通过去掉单引号来反转义一个变量的值，用于多值字符串变量。
- **Plotly Panel** —— 这个面板的更新包括：
  - 只加单个指标时行为更合理
  - 支持单个 table 查询
  - 改用 TypeScript 编写
- **D3 Gauge Panel** —— 更新以兼容 Grafana v5.0。
- **DataTable Panel** —— 同样更新以兼容 Grafana v5.0。

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 展示出来！#monitoringLove

> 我们的「带轮子的视频墙」在 @klaviyo 办公室大受欢迎，在黑色星期五这类活动上用来展示我们的 Grafana dashboard。这是 @jordantrundy 的实现方式 —— Andrew Kenney (@syrneus) 2018 年 3 月 9 日
>
> 非常酷 —— 我很喜欢这种移动的「Grafana 墙」的想法！

#### Grafana Labs 正在招人！

我们对开源软件充满热情，也乐于攻克复杂挑战来构建未来。我们的代码从全球各个角落发出，并且热爱与社区协作。如果你觉得这很带劲，那你运气不错——我们正在招人！

查看我们的开放职位。

#### 我们做得怎么样？

好了，这一期又结束了。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_36&pg=timeshiftgrafanabuzz-1w-issue-36&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_36&pg=timeshiftgrafanabuzz-1w-issue-36&plcmt=in-text)。

## 总结

- Grafana 5.0 stable 的发布时间点可以直接锚定在 GrafanaCon EU 2018（阿姆斯特丹），周报 36 期是官方渠道里最早的一手确认之一，同期补丁版为 5.0.3。
- 收购 Kausal 是 Grafana Labs 围绕 Prometheus 生态布局的一步，团队由此补进了三位核心成员。
- 本期四个新插件里，USGS Water Services 最能说明 Grafana 数据源模型的通用性：它接的不是监控指标，而是公开的传感器数据，却复用同一套 dashboard 能力。
- `$unescape` 宏解决的是多值变量里的引号转义问题——这是模板变量从「单个值」扩展到「一组值」时才会暴露的细节坑，写 ClickHouse 查询时容易忽略。
- 周报本身的定位是「生态雷达」而非技术深度文：真正的技术细节要去点开它链接的第三方文章，插件更新也通常只有一句话摘要。
