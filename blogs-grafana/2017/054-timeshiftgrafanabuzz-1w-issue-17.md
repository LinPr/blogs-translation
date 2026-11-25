# timeShift(GrafanaBuzz, 1w) 第 17 期：Grafana 4.6-beta-1 带来 Postgres 数据源、CloudWatch 告警与图上直接标注

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 17
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-17/
> 发布日期：2017-10-14

---

## 核心要点

- **Grafana 4.6.0-beta-1 发布**，三个重点：Annotations、Cloudwatch、Prometheus 均有增强，并首次支持把 **Postgres 同时当作 metric 与 table 数据源**。
- 4.6 让人可以在 graph 面板上直接加 annotation，并支持拖出一段时间范围——本期推文用一张动图演示了这个「区间标注」。
- 新增 **Prometheus Alertmanager Data Source** 插件：把 Alertmanager 当前的告警状态拉进 Grafana，只能以 **Table** 或 **SingleStat** 呈现。
- **WorldMap Panel** 出了紧急修复：修掉 4.5.0 的破坏性变更导致的 geohash 地图失效，并新增「以最后一个 geohash 为地图中心」的实时追踪能力。
- **GLPI App** 更新到兼容 **GLPI 9.2**，另修了时间范围自动填充、hover tooltip 取值等 5 个问题。
- 本周贡献者是 **Matt Bostock**：两个 TLS 相关 PR 让 Grafana 默认校验数据源 HTTP 请求的证书；同周 **GrafanaCon EU 早鸟票**开卖，征稿持续到 10 月底。

## 导读

这是 2017 年 10 月中旬的一期周报，主线是「4.6 到底改了什么」。产品侧的答案是三件事：标注（annotation）从「只能在 dashboard 的设置里加」变成「在图上直接画」，CloudWatch 补上告警，Postgres 正式成为一个可选的数据源——而这三件事分别落在可视化、告警和取数三个不同环节上。插件侧则补了一个容易被误解的东西：Alertmanager 数据源查的不是指标，是「此刻有哪些告警在烧」，因此它只能出表格和单值，画不出曲线。读完你能判断 4.6-beta 值不值得先上手试，也能理解为什么 geohash 地图会在 4.5.0 之后集体坏掉一次，以及默认校验 TLS 对自签证书环境意味着什么。

---

这一周 Grafana Labs 相当忙。纽约办公室在筹备 GrafanaCon EU，斯德哥尔摩办公室则一直在赶 **Grafana 4.6-beta-1** 的发布。我们对这个版本很兴奋，也期待你们对新功能的反馈。

#### 最新发布

```
    Grafana 4.6-beta-1 现已可用！Grafana v4.6 对 Annotations、Cloudwatch 和
    Prometheus 做了大量增强，同时还新增了把 Postgres 作为 metric 与 table
    数据源的支持！

    想看新版本里到底有什么，请看 release notes。

    立即下载 Grafana 4.6.0-beta-1
```

#### 博客圈

[**用 Kafka 和 Grafana 监控气象条件**](http://blog.scottlogic.com/2017/10/13/MetOfficeKafka.html)：Oliver 想追踪英国各地山区的历史气象状况，但手头只有最近 24 小时的数据。这看起来正是 Kafka 的活。这篇文章讲了如何非常轻松地把 Kafka 跑起来、把数据存进 Graphite，再用 Grafana 做可视化。

[**你的 Syslog 服务器该配什么 Web 界面 —— 一份综述**](https://www.balabit.com/blog/web-interfaces-for-your-syslog-server-an-overview/)：系统管理员往往更愿意用命令行，但把日志索引进数据库、再配一个 Web 界面之后，复杂查询能快得多。这篇文章盘点了一圈可用于 syslog 服务器的 GUI 工具。

[**用 JMeter、Prometheus 和 Grafana 做 JEE 性能测试：从零开始的完整项目**](http://highcohesionloosecoupling.com/index.php/2017/10/08/jee-performance-jmeter-prometheus-grafana-complete-project-scratch/)：这篇长文带你一步步搭起 JEE 应用的性能监控。从做技术选型开始，接着是怎么采集数据、可视化与 dashboard 怎么配，最后落到告警。系好安全带——文章很长，信息量极大。

这三篇看起来互不相干，但把链路摊开就会发现形状完全不同：前两篇的终点都是「能被 Grafana 查询的时序库」，第三篇讲的是日志系统自带的 GUI，从头到尾没有 Grafana 参与。

{{< figure src="/images/posts/grafana/054-timeshiftgrafanabuzz-1w-issue-17/01-three-pipelines.svg" caption="本期三篇文章的取数链路：气象数据经 Kafka 落到 Graphite、JMeter 指标经 Prometheus 落到 Grafana，而 syslog 那篇止步于日志系统自己的查询界面。" >}}

> 💡 **译注**：第一篇的关键不在 Grafana，而在「只有最近 24 小时的数据」这个约束。源系统只保留一个滑动窗口，窗口一过数据就没了，所以要先把它接进 Kafka——Kafka 在这里不是数据库，而是一段可重放、可多消费者并行读取的缓冲：消费者按自己的节奏读，写进 Graphite 之后就变成了任意时间范围都能查的历史，落库慢一点也不会丢数据。这也解释了为什么这三篇文章里 Grafana 的配置部分总是很短：真正决定「能看什么」的是图左边那几格，Grafana 只负责在面板刷新时把查询发给数据源，本身不存任何指标。

```
    GrafanaCon EU 早鸟票现已开卖

        早鸟票卖得很快，趁折扣还在赶紧下手！接下来一周我们会公布第一批讲师。

        演讲征稿还开着，我们会一直收到 10 月底。技术与非技术、长短不限。
        提交你的 CFP。

        立即购买早鸟票
```

#### Grafana 插件

这一周我们给不断增长的插件列表添了一个 [Prometheus](/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-17&plcmt=in-text) Alertmanager Data Source，GLPI 数据源有一堆更新，WorldMap Panel 则有一个紧急 bugfix。要从自建 Grafana 更新插件，用 `grafana-cli` 工具；如果你用的是 Hosted Grafana，一键即可。

```
            新插件

            Prometheus Alertmanager Data Source —— 这个新数据源让你可以在
            Grafana 里展示来自 Prometheus Alertmanager 的数据。Alertmanager
            负责处理 Prometheus 服务器这类客户端应用发来的告警。借助这个数据
            源，你可以把数据以 Table 形式或 SingleStat 形式展示。

            立即安装

            更新插件

            WorldMap Panel —— 新版本包含一个针对 Elasticsearch 用户的紧急
            修复：

                修复 Grafana 4.5.0 的破坏性变更之后失效的 Geohash 地图
                Last Geohash as center for the map —— 把地图中心定在最后
                收到的那个 geohash 位置上。对实时追踪很有用（在 Grafana 里
                打开自动刷新）。

            立即更新

            更新插件

            GLPI App —— 新版本修了一大批问题：

                兼容 GLPI 9.2
                根据查询自动填充时间范围字段
                新增查询时默认给一个 ticket 查询，而不是 undefined
                修正 hover tooltip 里的取值
                面板直方图可以按一天中的小时统计元素数量

            立即更新
```

这一周的三个动作补的是不同的东西：Alertmanager 是新的数据源插件，决定「能不能查、查出什么」；WorldMap 是面板插件，决定同一份查询结果画成什么样；GLPI App 则是一个把数据源、面板、dashboard 打包在一起的 app 插件。

{{< figure src="/images/posts/grafana/054-timeshiftgrafanabuzz-1w-issue-17/02-alertmanager-datasource.svg" caption="Alertmanager 数据源的数据流：Grafana 后端去问 Alertmanager「现在有哪些告警」，拿回状态列表后交给 Table 或 SingleStat 渲染，全程没有时间序列参与。" >}}

> 💡 **译注**：为什么这个数据源「只能」出表格和单值？因为 Alertmanager 根本不是时序数据库。它维护的是每条告警此刻的状态、标签、以及它被归到了哪个分组里，随着告警触发与恢复不断变化，但不会按固定间隔采样留下序列。没有序列就没有横轴，折线和柱状图无从画起，能表达的只有「现在这一屏上有哪些告警」。如果你的问题不是「现在有哪些告警」，而是「过去一周告警什么时候开始、持续了多久」，那要看的是 Prometheus 自己生成的 `ALERTS` 指标——它才是被采样的时间序列。

{{< figure src="/images/posts/grafana/054-timeshiftgrafanabuzz-1w-issue-17/03-worldmap-last-geohash.svg" caption="WorldMap 的「以最后一个 geohash 为中心」：每次刷新都取最近收到的那个 geohash 当地图中心，配合自动刷新就能把移动中的目标一直留在视野里。" >}}

> 💡 **译注**：geohash 就是把经纬度编成一段短字符串，前缀越长精度越高，而且前缀相同就表示位置相近——所以「最后一个 geohash」实际上是拿字符串顺序当时间顺序用。这个技巧成立的前提很具体：写入方向是按时间递增的，且最新一条就是目标的当前位置。一旦你的文档里有乱序写入、或者地图上同时在追多个目标，中心点就会飘。4.5.0 之所以能把 geohash 地图搞坏，是因为面板依赖的字段格式在那次发布里变了，而这类「字段即契约」的耦合在插件体系里非常常见：核心一改，插件就得跟着发补丁。

#### 本周贡献者

每周我们会挑出一些来自我们这个了不起的开源社区的重要贡献。谢谢你们让 Grafana 变得更好！

```
                    mattbostock

                    感谢 Matt Bostock 提交的 TLS 相关 PR，它们让 Grafana 默认更安全：

                        让数据源的 HTTP 请求默认校验 TLS
                        除非明确另有要求，否则始终校验 TLS
```

> 💡 **译注**：这两条 PR 改的是默认值，而不是新增开关，所以升级时值得留意：如果你的数据源用的是自签证书、或者内网里那台 Prometheus 只有一张自签 CA，之前能连上的配置在升级后会直接报证书错误。正确的做法是把那张 CA 配进去，而不是顺手打开 `tlsSkipVerify` —— 后者会把这条链路打回明文的信任模型。

#### Grafana Labs 正在招人！

我们热爱开源软件，也乐于硬碰复杂挑战去构建未来。我们的代码来自世界各地，我们喜欢和社区一起工作。如果你觉得这事儿有意思，那你有福了——**我们正在招人！**

看看我们的开放职位。

#### 本周推文：直接在图上加标注

> Grafana 4.6-beta1 发布！Cloudwatch 告警、Postgres 数据源，以及直接在 graph 上添加标注 等等
> [https://t.co/MGqLJiWPPB](https://t.co/MGqLJiWPPB)
>
> —— Grafana (@grafana) 2017 年 10 月 13 日

除了能在 graph 面板里轻松加标注之外，你还可以像上面演示的那样拖出一段时间范围来做区间标注。试试 4.6.0-beta-1，然后把反馈告诉我们。

#### 我们需要你的帮助！

你有没有一张图，是因为数据本身漂亮、或者因为它提供了有意思的信息而让你特别喜欢？请联系我们。把截图发推特或发邮件给我们，我们会跟你讲讲这个好玩的实验。

了解更多。

#### 你觉得怎么样？

我们希望这些文章一直有意思、有相关性，所以请告诉我们做得如何。在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_17&pg=timeshiftgrafanabuzz-1w-issue-17&plcmt=in-text)发帖。帮我们把这些周报做得更好！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_16&pg=timeshiftgrafanabuzz-1w-issue-17&plcmt=in-text)。

---

## 总结

- **4.6 的三件事落在三个不同环节**：annotation 改的是「看图时能不能就地留痕」，CloudWatch 告警补的是「看完了能不能报警」，Postgres 数据源改的是「数据从哪来」。评估一次升级时按这三个环节拆开看，比对着 changelog 逐条读更有用。
- **Postgres 作为 metric 数据源是个信号**：它意味着 Grafana 承认「指标不一定存在时序库里」——业务表里的数字、按天聚合的统计结果，都可以直接查出来画。代价是这类查询的时间语义要靠 SQL 自己保证，不像 PromQL 那样由引擎兜底。
- **Alertmanager 数据源不要当指标源用**：它给的是告警的当前快照，出不了曲线。要历史就得看 Prometheus 的 `ALERTS` 指标。
- **geohash 地图的坑来自耦合**：面板依赖字段格式，核心在 4.5.0 改动后插件集体失效，这类问题只能靠「升核心前先看插件有没有跟进版本」来规避。
- **默认校验 TLS 是一次静默的行为变更**：不报错、不提示，只是原本能连的数据源开始失败。升级前把自签 CA 配好，别用 `tlsSkipVerify` 一把关掉。
- 一句话：这一期是 4.6 的预告片——可视化、告警、取数各补一刀，而插件生态同时暴露了它对核心变更有多敏感。
