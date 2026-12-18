# timeShift(GrafanaBuzz, 1w) 第 8 期：SmartThings 家庭自动化、DarkSky 天气数据与 MySQL 模板变量

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 8
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-8/
> 发布日期：2017-08-12

---

## 核心要点

- 本期是 2017-08-12 的 timeShift 周报第 8 期，收录 6 篇外部文章、2 个核心插件更新、1 位社区贡献者，另有一条版本信息。
- Grafana v4.4.3 已可下载，属于 4.4.x 维护线的小版本。
- MySQL 数据源新增 **模板变量**（Template Variables）支持：先落在 nightly 构建里，下一个大版本正式发布；同一改动还带来 key/value 型变量，下拉显示友好名、查询里替换成 id。
- Elasticsearch 数据源在 Master/Nightly 构建里新增 **Ad-Hoc filters**，可以直接从 table panel 上添加过滤条件。
- 本周 MVC（Most Valuable Contributor）是 reyjrar（Brad Lhotsky），他为 MySQL 数据源提交了宏（macro），让时间戳以 UNIX epoch 存储的表也能被查询。
- 外部文章有两条主线：一是把 SmartThings 的传感器数据存进 InfluxDB 再用 Grafana 出图，二是把 DarkSky 的实时天气并进同一块仪表盘。

## 导读

这是一封 2017 年 8 月的社区周报，回答的是「这一周 Grafana 生态里有什么值得看的东西」。八月很多人休假，但作者发现关于 Grafana 的文章反而不少，于是这期把内容分成四块：Grafana v4.4.3 的发布、六篇外部文章（家庭自动化、天气数据、Zimbra 监控、Træfik、树莓派）、两个核心插件的更新（MySQL 与 Elasticsearch），以及本周贡献者与一条推特。技术上最值得留意的是 MySQL 数据源的模板变量：它把「一份仪表盘看多台主机」这件事从面板级复制变成了查询级参数化，而 key/value 变量又解决了「显示名好看、查询要用 id」这个长期存在的别扭。读完之后你能判断要不要为这条能力去装 nightly 构建。

---

八月很多人选择休假，趁秋天到来之前享受好天气；但让我意外的是，这一周我碰到的 Grafana 相关文章还不少。本期 timeShift 收录的内容覆盖天气追踪、家庭自动化，以及核心 Grafana 团队为几个原生插件做的更新。

#### 最新版本

Grafana v4.4.3 已可下载。完整的[更新日志](https://community.grafana.com/t/release-notes-for-grafana-v4-4-x/1650/4?utm_source=blog&utm_campaign=timeshift_8&pg=timeshiftgrafanabuzz-1w-issue-8&plcmt=in-text)在社区站点上。

#### 博客圈

- [**SmartThings 设备数据的趋势与分析（四篇之一）**](http://blog.mike-greene.com/trending-analyzing-smartthings-devices-part-1/)：家庭自动化是个令人兴奋的领域，新技术与新协议不断出现，这些能力的消费化进程也一直很快。但有些家庭自动化平台并没有把数据用于分析与趋势呈现。Michael 利用一个周末写完了全部四篇，讲他用的是哪些传感器、如何采集数据并存入 InfluxDB、又如何在 Grafana 里搭一块仪表盘，把家庭自动化数据的价值榨出来。
- [**给你的 Grafana 家庭仪表盘加上实时天气**](http://blog.mike-greene.com/adding-weather-to-your-grafana-home-dashboard/)：Grafana 的关键特性之一，是能把来自多个数据源的数据统一到一处。这篇里 Michael 在上一系列做好的仪表盘（追踪他的 SmartThings 设备）基础上继续扩展，把 DarkSky API 提供的本地天气数据也接了进来。
- [**寻找完美仪表盘：InfluxDB + Telegraf + Grafana 第九篇（监控 Zimbra Collaboration）**](https://www.jorgedelacruz.es/2017/08/09/en-busca-del-dashboard-perfecto-influxdb-telegraf-y-grafana-parte-ix-monitorizando-zimbra-collaboration/)：Jorge 在这个十篇系列里继续寻找「完美仪表盘」。第九篇讲的是如何监控一套 Zimbra Collaboration 环境。
- [**如何用 Prometheus 监控 Træfik 反向代理**](https://www.brianchristner.io/how-to-monitor-traefik-reverse-proxy-with-prometheus/)：Træfik 是一个反向代理与负载均衡器，它会动态监听你的编排器（比如 Docker），因此每次有容器被添加、移除、杀死或升级它都知道，并能自动生成自己的配置。由于 Træfik 以 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-8&plcmt=in-text) 友好的格式暴露指标，你可以把这些数据和其他指标一起呈现在 Grafana 里。Brian 演示了具体做法。
- [**用 Grafana 监控树莓派**](https://brunch.co.kr/@sunghyunlim/27)：谁会不喜欢派呢？这篇带你在树莓派上安装 Telegraf，再配好 InfluxDB 与 Grafana 来监控这些设备。
- [**Grafana 与 InfluxDB**](https://www.bjoerns-techblog.de/2017/08/grafana-und-influxdb/)：Grafana 和 InfluxDB 都装好了，然后呢？Björn 带我们创建第一块仪表盘，并逐一介绍界面里的各个 tab，让数据既好读又好看。

#### Grafana 插件

暑假正酣，这一周社区新增与更新的 Grafana 插件明显放缓。我们有好几个插件已经接近可以发布，但还需要作者做一些修改才能上架。所以这期改为重点介绍两个最近有亮眼更新的核心插件：MySQL 数据源与 Elasticsearch 数据源。

**插件更新：MySQL 数据源**

这一周我们为 MySQL 加上了创建模板变量（Template Variables）的支持。它已经出现在 nightly 构建里，下一个大版本会正式包含。

创建模板变量之后，它会以仪表盘顶部下拉框的形式出现，你可以在查询里使用这个变量（下面的例子里，`hostname` 就是模板变量）：

```sql
SELECT
  UNIX_TIMESTAMP(atimestamp) as time_sec,
  aint as value,
  avarchar as metric
FROM my_table
WHERE $__timeFilter(atimestamp) and hostname in($hostname)
ORDER BY atimestamp ASC
```

这次改动还带来一个新能力：创建 key/value 形式的模板变量。变量下拉框里的每个选项都可以有各自的文本（text）与取值（value）。这样你就能用友好的名字当文本、用 id 当取值。举个例子，文本可以是主机名 `server1, server2`，取值则是 `1, 2`。

细节请看文档。nightly 构建可以在此下载。

下面这张图把这条链路的四个环节串起来看：

![MySQL 模板变量的取值链路：dashboard 顶部的下拉框按 text 渲染，选中后 Grafana 把 $hostname 插值成对应的 value，$__timeFilter 另被展开成时间范围条件，最终拼成发给 MySQL 的 SQL。](/images/posts/grafana/044-timeshiftgrafanabuzz-1w-issue-8/01-mysql-template-variable.svg)

> 💡 **译注**：模板变量（Template Variables）是 Grafana 里「一份面板复用多次」的核心机制，变量值会被直接做字符串替换后拼进查询语句。这里两个占位符的性质并不相同：`$hostname` 是你自己定义的变量，替换成用户在下拉框里选中的文本或 value；`$__timeFilter(atimestamp)` 则是 Grafana 内置的时间宏，会被展开成 `atimestamp > 起点 AND atimestamp < 终点` 这样的条件，从而把仪表盘右上角的时间范围选择器接到 SQL 里。key/value 分离的价值在于避免「用 hostname 查、但表里存的是 id」这类场景下再写一层 `JOIN` 或映射表——显示给人看的和发给数据库的可以是两个不同的值。

**插件更新：Elasticsearch 数据源**

这一周 Master/Nightly 构建里也为 Elasticsearch 加了一个新特性。看下面的推文可以了解 Ad-Hoc filters 的实际效果：

> Elasticsearch feature added to Master/Nightly build: Ad-Hoc filters can now be added directly from the table panel https://t.co/NzHvnHp3Df [pic.twitter.com/QAIoBRgZQG](https://t.co/QAIoBRgZQG)
>
> — Grafana (@grafana) 2017 年 8 月 8 日

细节请看对应的 feature request。nightly 构建可以在此下载。

#### 本周最有价值贡献者

本周的 MVC 恰好是一位帮助改进了 MySQL 数据源的贡献者。

**reyjrar（Brad Lhotsky）**

reyjrar 为 MySQL 数据源提交了一个关于宏（macro）的 PR，让时间戳以 UNIX epoch 形式存储的表也能被查询。谢谢你愿意花时间试用一个 alpha 阶段的特性，并把改进回馈给 Grafana！

> 💡 **译注**：原文所说的「宏」指的是 Grafana 数据源在把查询发给后端之前做的一层文本替换/改写。MySQL 数据源里时间列可能是 `DATETIME`，也可能是整数形式的 UNIX 时间戳；宏的作用就是让同一段查询模板在两种存储方式下都能生成合法的 SQL——这也是为什么上一条模板变量例子里必须写 `UNIX_TIMESTAMP(atimestamp)`，把时间列规整成 Grafana 期望的「秒级时间戳」再交给 `time_sec`。

#### 本周推文

我们每周都会在 Twitter 上翻找有意思、好看的仪表盘并展示出来！#monitoringLove

> 很高兴你把内存泄漏修好了 @tlhunter，不过哇——这张图真是让人看入迷了 :)
>
> Memory leak thwarted! #nodejs, StatsD, @grafana [pic.twitter.com/YJPheFGRsP](http://pic.twitter.com/YJPheFGRsP)
>
> — Thomas Hunter II (@tlhunter) 2017 年 8 月 7 日

#### 你怎么看？

又一期到此结束。希望这些汇总对你有用。告诉我们做得怎么样！可以在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_8&pg=timeshiftgrafanabuzz-1w-issue-8&plcmt=in-text)发帖。帮我们把它做得更好。

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_8&pg=timeshiftgrafanabuzz-1w-issue-8&plcmt=in-text)。

---

## 总结

- **MySQL 模板变量是这期真正的技术增量**：它把「多台主机共用一块仪表盘」从「复制面板改查询」变成「一个变量 + 一条 SQL」，并且 key/value 支持让显示名与查询值解耦，省掉一层映射表。
- **它当时还只在 nightly 里**：官方明确说会进「下一个大版本」，也就是说 2017 年 8 月想用就得接受非稳定构建；同一期 Elasticsearch 的 Ad-Hoc filters 也是 Master/Nightly 状态。
- **两个插件的方向一致**：MySQL 的变量、Elasticsearch 的 Ad-Hoc filter，都是把「筛选维度」从写死的查询里提到界面上，让同一块面板能被交互式地收窄范围。
- **社区贡献集中在数据源边缘地带**：这周的 MVC 修的是「时间戳存成 UNIX epoch 就查不出来」这种不起眼但卡人的问题，恰好也是把 MySQL 数据源用于真实历史表时最先撞上的坑。
- **外部文章的两条主线反映 2017 年的用法**：家庭自动化（SmartThings + InfluxDB）和多源融合（DarkSky 天气并进同一块仪表盘），都是 Grafana 在 DevOps 之外的典型落地场景。
- 一句话：这一期没有大新闻，但把「参数化查询」这条主线在两个核心数据源上同时推进了一步。
