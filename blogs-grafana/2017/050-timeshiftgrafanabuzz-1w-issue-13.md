# timeShift(GrafanaBuzz, 1w) 第 13 期：Grafana 4.5 发布，Prometheus / Elasticsearch / MySQL 查询编辑器大改

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 13
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-13/
> 发布日期：2017-09-16

---

## 核心要点

- **Grafana 4.5 正式发布**，重点不在面板而在查询编辑器：Prometheus、Elasticsearch、MySQL 三个数据源的查询编辑体验被大幅重写。
- 新增 **Simple Annotations 插件**：不依赖数据源的 annotation 能力，任何数据源都能在图上线标注。
- **Gnocchi 数据源插件**升级，支持 `reaggregation`——Gnocchi 已预聚合的时序可以换一个粒度重新聚合查询。
- **GrafanaCon EU 的 CFP 仍开放**，技术与非技术、长短不限；同周 Percona 采访了 Grafana Labs 开发者 Daniel Lee，谈「数据如何驱动决策」。
- 社区侧本周的高频主题是**树莓派**与 **ESXi 实验室**里的 Grafana：前者讲安装配置与「为什么监控」，后者讲攻防演练环境中的可观测性。

## 导读

这是 2017 年 9 月中旬的一期周报，主线是 Grafana 4.5 的正式发布。这个版本很有意思的地方在于：它不是加了多少新面板，而是把三个最常用的数据源的查询编辑器重新做了一遍——查询怎么写、字段怎么选、结果怎么预览，都在这一版里变了。对当时的用户来说，这意味着升级之后「画图的手感」会明显不同，尤其是 Elasticsearch 和 MySQL 这类非时序数据源的查询体验。本周的另一条线是插件：一个让「任何数据源都能加标注」的插件，和一个让预聚合数据能被二次聚合的 Gnocchi 更新。读完你能知道 4.5 值不值得马上升级、这两个插件各自解决什么具体问题，以及这周社区在用 Grafana 折腾什么。

---

这一周 Grafana Labs 相当忙——**Grafana 4.5 已经可以下载了**！这个版本做了大量增强、也加了不少新功能，建议看看发布博客里的完整 changelog。另外 **GrafanaCon EU 的 CFP 已经正式开放**，别忘了提交你的议题——技术类、非技术类、长短不限，我们都想要。

#### 最新发布

```
    Grafana v4.5 现已开放下载。新的 Grafana 4.5 版本对 Prometheus、
    Elasticsearch 和 MySQL 的查询编辑器做了重大改进。
    查看 changelog。

    立即下载 Grafana 4.5
```

之所以说「重点在查询编辑器」，是因为 Grafana 的取数路径是这样的：面板刷新时，Grafana 把你在编辑器里写的东西拼成一条查询发给数据源，拿回时序再画。所以编辑器决定了「你能多容易地表达想要的查询」，而面板只决定「拿回来的数据长什么样」。

{{< figure src="/images/posts/grafana/050-timeshiftgrafanabuzz-1w-issue-13/01-query-path.svg" caption="Grafana 的取数路径：查询编辑器负责把人的意图翻译成数据源的原生查询，后端按时间范围聚合后返回，面板只做渲染。4.5 改的是链路最左端那一格。" >}}

> 💡 **译注**：为什么「查询编辑器」比「新面板」更值得升级？因为 Grafana 本身不存指标，它每次刷新都要向数据源现场查询——查询写不出来，再多可视化选项也没用。而 Prometheus、Elasticsearch、MySQL 三者的查询语言完全不同（PromQL / Lucene+DSL / SQL），编辑器要把同一套「选指标、选聚合、选分组」的交互映射到三种语法上，这也是每改一次就要小心回归的地方。所以 4.5 的改动实质上是把「跨数据源的一致性」往前推了一步：你在一个数据源里学会的查询写法，换到另一个数据源时不用从头学。

#### 博客圈

[**Percona Live Europe 精选演讲：用 Grafana 可视化你的数据，嘉宾 Daniel Lee**](https://www.percona.com/blog/2017/09/13/percona-live-europe-featured-talks-visualize-data-grafana-daniel-lee/)：Percona 的同事和 Grafana Labs 软件开发者 Daniel Lee 聊了聊他即将在都柏林 PerconaLive Europe 2017 上的演讲，以及数据如何帮助业务做出更好的决策。现在就可以买票，用优惠码 `SeeMeSpeakPLE17` 可以打九折！

[**用 ELK / Grafana 做性能监控**](https://blog.netapsys.fr/performance-monitoring-de-base-avec-elk-grafana/)：这篇文章带你搭起 ELK stack 来监控网页加载时间，但把 Kibana 换成了 Grafana——这样你就能把来自其他数据源的数据和这份性能数据摆在一起看。

[**ESXi 实验室系列**](https://www.youtube.com/watch?v=sua5WryY9a8)：Aaron 做了一套视频小系列，讲如何在 ESXi 实验环境里同时实现攻击面与防御面的安全。第四、五集重点是用 Grafana 做监控，但建议你从第一集开始看。

[**用 Grafana 监控树莓派**](https://developer-blog.net/raspberry-pi-monitoring-mit-grafana-2/)：看到越来越多树莓派用户写 Grafana 的文章，我们非常高兴。这篇帮你安装并配置 Grafana，同时也聊了监控是什么、为什么重要。

#### Grafana 插件

这一周我们忙着给新版本做最后的收尾，但仍然有一个 Gnocchi 数据源插件的更新要宣布，以及一个新的、可配合任意数据源使用的 annotation 插件。自建实例可以用 `grafana-cli` 安装或更新插件，Hosted Grafana 上则一键即可。

```
            新插件

            Simple Annotations —— 受够了数据源不支持 annotation？
            这是给 Grafana 用的简易 annotation 插件，任何数据源都能配合使用！

            立即安装

            插件更新

            Gnocchi Data Source —— 最新版本增加了 reaggregation 功能。
            Gnocchi 可以预计算时序的聚合结果（例如把 1 年的数据按每 10 分钟求均值聚合）。
            由于存储下来的时序已经是聚合过的，这个功能让你能对它们（重新）聚合。
            特别感谢 sileht 为 Gnocchi 插件添加这些新特性。

            立即更新
```

Gnocchi 的这个更新值得单独说清楚，因为「reaggregation」很容易被理解成「把数据还原回原始精度再算」——它做不到，也无意于此。下图是 Gnocchi 的两段聚合：

{{< figure src="/images/posts/grafana/050-timeshiftgrafanabuzz-1w-issue-13/02-gnocchi-reaggregation.svg" caption="Gnocchi 写入时按 archive policy 预聚合，落到存储里的已经是聚合结果；reaggregation 是在这层粗粒度数据上再聚一次，而不是回到原始点重算。" >}}

> 💡 **译注**：两段聚合的差别在于「可交换性」。均值可以再求均值，但前提是各段权重一致——把 1 年的 10 分钟均值和 1 小时的 10 分钟均值直接平均，得到的是「各时段等权」的结果，不是「全年等权」。这就是预聚合的代价：省掉了存储和写入计算，代价是精度和权重信息一并丢失，查询时只能在已有粒度上做二次聚合。所以面对 Gnocchi 这类预聚合后端，筛选查范围时要优先选那些能从粗粒度直接答出来的问题。

#### GrafanaCon EU 征稿中

```
    有个大想法想分享？还是有短演讲、demo 想展示？
    技术类与非技术类、长短不限，我们都要。

    我想在 GrafanaCon 上演讲
```

#### 本周推文

我们每周都会翻一遍 Twitter，找一张有趣／好看的 dashboard 展示出来！#monitoringLove

> 搞定啦！:D ……好吧只是个图好玩的原型，但我保证至少会做出 v1.0 #dataviz #DataVisualizations #monitoring — GBrian (@CBGBrian) 2017 年 9 月 14 日

太棒了——非常期待看到你做到 1.0 之后的更新！

#### 我们需要你的帮助

我们正在做一个实验，需要你的帮助。你手上有没有一张图，是因为数据本身漂亮、或者因为它提供了有意思的信息而让你喜欢？请联系我们。发推或者发邮件附上截图，我们会把实验的内容告诉你。

```
    加入这个实验
```

#### Grafana Labs 在招人！

我们热爱开源软件，也乐于挑战复杂问题去构建未来。我们的代码从世界各地发出，并且热爱与社区协作。如果这听起来让你兴奋，那你运气不错——我们正在招人！

```
    查看开放职位
```

#### 你怎么看？

我们一直在琢磨怎么把这本周报做得更好。欢迎在本文下方留言，或者去我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_13&pg=timeshiftgrafanabuzz-1w-issue-13&plcmt=in-text)发帖。帮我们把这本周报越做越好！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，加入 [Grafana Labs 社区](/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_13&pg=timeshiftgrafanabuzz-1w-issue-13&plcmt=in-text)。

## 总结

- **4.5 的核心是查询编辑器**：Prometheus、Elasticsearch、MySQL 三个数据源的查询写法被统一重做，升级后最直观的变化在「怎么写查询」而不是「怎么摆面板」。
- **Simple Annotations 的价值在「解耦」**：annotation 不再要求数据源本身支持，任何数据源都能叠加标注，代价是标注数据要另找地方存。
- **Gnocchi 的 reaggregation 是「在粗粒度上换粒度」**：预聚合省了存储和计算，但也意味着原始精度已经丢了，reaggregation 只能在已有粒度上做二次聚合，别指望它还原细节。
- 这期周报属于「发布 + 社区合集」，没有需要立刻动手的迁移动作；4.5 的升级风险主要落在自定义查询模板与旧版查询编辑器的行为差异上。
