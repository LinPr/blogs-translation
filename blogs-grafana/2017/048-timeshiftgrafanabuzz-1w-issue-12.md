# timeShift(GrafanaBuzz, 1w) 第 12 期：Grafana 4.5 beta 重写三个查询编辑器，六个插件同步更新

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 12
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-12/
> 发布日期：2017-09-09

---

## 核心要点

- **Grafana v4.5.0-beta1 开放下载**，这一版的重头戏是查询编辑器：Prometheus 与 MySQL 查询编辑器都重写为带语法高亮、自动补全的版本，Graphite 编辑器补齐 Graphite v1.0 函数。
- **Integrated Query Inspector** 让用户直接在 Grafana UI 里查看原始的指标请求与响应，等于把「面板图不对」这个问题的排查面从「猜」变成「看」。
- 面板侧两项改动：Table Panel 可直接生成 **Ad-hoc Filter（仅 Elasticsearch）**，表格单元格可配置成跳转到另一块 dashboard 或外部系统的链接。
- 本周共 **6 个插件更新**，其中 Status Panel 的改动最大（可关掉 OK 态的绿色背景、自选 ok/warn/crit 配色及作用位置），BT plc 的四个面板则都加上了 drilldown 链接——Trend Box / Alarm Box 是整块面板一个链接，Status Dot 是按点各配一个。
- 本周 MVC 是 **mtanda（Mitsuhiro Tanda）**，一周内被合并了 4 个 PR：[#9167](https://github.com/grafana/grafana/pull/9167)、[#9182](https://github.com/grafana/grafana/pull/9182)、[#9201](https://github.com/grafana/grafana/pull/9201)、[#9202](https://github.com/grafana/grafana/pull/9202)。
- **GrafanaCon EU 的 CFP 仍在收**，同时社区文章那边出现了一条偏门但有意思的链路：用自制的太阳能探测器 + Grafana 追踪蝙蝠。

## 导读

这是 2017 年 9 月第二周的 timeShift 周报，主线是 Grafana 4.5.0-beta1：它没有加新的存储或告警能力，而是把「写查询」和「查查询」这两件事重做了一遍——三个查询编辑器全部重写，再加上一个能看原始请求响应的 Query Inspector。剩下的篇幅给了六条插件更新和五条社区内容（四篇文章加一个演讲视频），插件部分尤其值得看一眼：Status Panel 把配色从「写死的绿」变成了可选项，BT plc 的面板则都在往 drilldown 链接上加，只是粒度不同——整块面板一个，还是每个点一个。读完你能拿到三件事：4.5 beta 里哪些功能现在就能试、六个插件各自改了什么、以及社区里那些人是怎么把 Grafana 接到 Prometheus 之外的数据上的。

---

欢迎回到新一期 timeShift。本周我们重点介绍 [Prometheus](/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-12&plcmt=in-text) 和 PromCon 2017 的视频，另外还有一堆插件更新要展示。也别忘记给 GrafanaCon EU 提交你的演讲议题，顺便看看 Grafana Labs 正在招的岗位！

#### 最新发布

**Grafana v4.5.0-beta1 已可下载。** 这个版本里有几项让人兴奋的新功能，包括：

- 新的 Prometheus 查询编辑器，带语法高亮、自动补全，函数文档直接内嵌在编辑器里。
- 可以直接从 Table Panel 添加 Ad-hoc Filter（仅 Elasticsearch）
- 表格单元格现在可以是链接，用来生成跳转到另一块 dashboard 或外部系统的 URL。
- 通过新的 Integrated Query Inspector，在 Grafana UI 内查看原始的指标请求与响应。
- 新的 MySQL 查询编辑器，带语法高亮，并支持更多数据类型！
- Graphite 查询编辑器加入 Graphite v1.0 函数

完整的 [changelog](https://community.grafana.com/t/release-notes-for-grafana-v4-5-0/2573/?utm_source=blog&utm_campaign=timeshift_8&pg=timeshiftgrafanabuzz-1w-issue-12&plcmt=in-text) 在社区站点上。

立即下载 Grafana 4.5 Beta

这六项改动看着零散，其实是两组：查询侧在重写编辑器，呈现侧在补链接和 Query Inspector。一次查询从面板发出到画出来，中间要过几道手，Query Inspector 打开的是其中最容易被怀疑的那一段。

{{< figure src="/images/posts/grafana/048-timeshiftgrafanabuzz-1w-issue-12/01-query-inspector.svg" caption="一次查询依次经过面板/编辑器、Grafana 后端（datasource proxy）、数据源；Query Inspector 同时截下面板的原始请求与数据源的原始响应。" >}}

> 💡 **译注**：为什么这一版把力气全压在查询编辑器上？因为 Grafana 自己不存数据，面板上的一切都取决于「查询能不能写对」。2017 年的 PromQL 已经有几十个函数、指标名和标签名又长又相似，没有补全时写错一个 label 的代价是「保存 → 刷新 → 看图不对 → 回去改」这一整圈；把语法高亮、补全和函数文档塞进编辑器，省掉的正是这一圈。同理，Query Inspector 解决的是另一个方向的成本：面板画出来不对时，你以前无法判断是查询发错了、数据源返回错了，还是渲染映射错了，只能逐层猜；能看见原始请求与响应，就把三段里的一段直接排除掉。

#### 博客圈

[**用 Prometheus 做监控**](https://rahulwa.com/post/monitoring-using-prometheus/)：Rahul 带我们走完搭起一套 Prometheus 监控栈所需的每个部件，并给了几个现成的 Grafana dashboard 链接，让你能尽快把这些指标画出来。

[**Wikimedia 基金会的 Web 性能团队！**](https://www.peterhedenskog.com/blog/2017/05/join-the-web-performance-team-at-wikimedia/)：几周前我们分享过 Wikimedia 的 Grafana dashboard。最近他们在找人加入 Web 性能团队。这篇文章深入讲了他们采集什么、以及为什么这些数据重要。值得一读。

[**用 Prometheus 与 Grafana 把 API 开销降低 70%**](https://blog.algorithmia.com/reducing-api-overhead-with-prometheus-and-grafana/)：Patrick 在这篇文章里讲了 Algorithmia 如何升级他们的监控栈，换来更大的灵活性和能力，同时省下搭 dashboard 和告警的时间。

[**PromCon 2017：Grafana 与 Prometheus - Carl Bergquist**](https://www.youtube.com/watch?v=PDpP1uX_orE)：前几期我们链过 Grafana Labs 开发者 Carl Bergquist 在 PromCon 2017 的幻灯片。现在所有视频都已上线，你可以看他的演讲，也能在这里找到其余的视频。

[**造一个支持 LoRaWAN 的蝙蝠探测器**](https://www.rs-online.com/designspark/building-a-lorawan-enabled-bat-detector)：最近我们在图里见过几次 Batman，但这篇讲的是追踪另一种 bat——用一台自制的太阳能蝙蝠探测器和 Grafana。

#### Grafana 插件

我们总是很乐意宣布已有插件的更新，这一周有一大堆！升级插件很简单：如果你用的是自建（on-prem）Grafana，`grafana-cli` 会负责升级；如果你用的是 Hosted Grafana，点一下一键升级按钮就行。

{{< figure src="/images/posts/grafana/048-timeshiftgrafanabuzz-1w-issue-12/02-plugin-upgrade.svg" caption="本周六款插件更新的升级路径：自建走 grafana-cli，托管点按钮；两条路都要求先导出面板 JSON 备份。" >}}

**Status Panel** —— Status Panel 在最新版本里收到大量更新，以下是其中一部分：

- 新增一个选项，可以使用 Grafana 默认背景，而不是 OK 状态的绿色。
- 修复了正则过滤的 bug
- 单位（Units of Measure）、小数位与日期格式化
- 可以自选偏好的 ok/warn/crit/disable 配色，并选择把这些颜色应用到背景、文字，或者都不用。

升级时插件使用的、保存的数据结构可能会变，因此你做的一些配置可能会被意外丢弃。为了避免这种配置丢失，升级前请把所有面板的 panel JSON 导出（通过导出面板或 dashboard）并存到安全的地方，等确认升级后一切正常再清掉。

立即安装

**Carpet Plot Panel** —— 这个插件收到一次小更新，新增对 Grafana「Override relative time」特性的支持。

立即安装

**Trend Box Panel** —— BT plc 更新了他们所有的插件。Trend Box 面板的最新版本新增了对整块面板级 drilldown 链接的支持。

立即安装

**Status Dot Panel** —— 与 BT plc 的其他面板类似，Alarm Box Panel 现在也支持为整块面板添加 drilldown 链接。

立即安装

**Alarm Box Panel** —— 对 Status Dot Panel 而言，drilldown 链接是按点（dot）生效的，你可以用该点所属序列名派生的变量来分别为每个点指定链接。

立即安装

**Peak Report Panel** —— Peak Report Panel 同样是 BT plc 的插件，也收到了更新。新版本里选项页（options tab）做了一些样式改进。

立即安装

> 💡 **译注**：原文这两条说明的正文看起来是互换了——「Status Dot Panel」那条讲的是 Alarm Box 拿到整块面板的 drilldown，「Alarm Box Panel」那条讲的是 Status Dot 按点链接。上面按原文顺序直译，读的时候把两段描述对调即可。之所以要指出来，是因为「链接作用在整块面板还是一个点上」直接决定 dashboard 里放几个跳转、变量怎么写：按错的那条去配，会发现链接点不动，或者变量取不到序列名。另外 Status Panel 那段「升级前先导出 panel JSON」不是客套——面板配置在升级时被静默重写不会报错，只会让你某天发现颜色和阈值都没了，而导出的 JSON 是唯一能对回来的凭据。

本周的 MVC（Most Valuable Contributor，最有价值贡献者）

每周我们都想感谢一位最近为 Grafana 项目做出贡献的社区成员。

**Mitsuhiro Tanda**

这一周我们又要感谢 mtanda。在过去一周里，我们合并了来自 mtanda 的 4 个 Pull Request——#9167、#9182、#9201 和 #9202。了不起的工作！

#### GrafanaCon EU

看到已经提交上来的议题我们很兴奋，也期待看到更多！

你有一个大想法想分享？想展示你的监控栈？我们在找各种时长、技术与非技术的演讲。

我想在 GrafanaCon 演讲

#### 本周推文

我们每周都会翻一遍 Twitter，找一个有意思、好看的 dashboard 展示出来！#monitoringLove

嘿看，用 Grafana 加几个户外 hue 传感器，我就能知道我家热得像地狱。#captainobvious [pic.twitter.com/k670Toocll](http://pic.twitter.com/k670Toocll)

—— Blaine Christian (@joltcola) 2017 年 9 月 1 日

希望秋天早点到你那儿！

#### Grafana Labs 正在招人！

我们热爱开源软件，也享受解决复杂挑战、构建未来的过程。我们的代码来自全球各个角落，我们喜欢和社区一起工作。如果这说的就是你，那你走运了——我们正在招人！

看看我们的开放职位

#### 你觉得怎么样？

我们一直想知道这份周报还能怎么改进。在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_12&pg=timeshiftgrafanabuzz-1w-issue-12&plcmt=in-text)发帖。帮我们把周报做得越来越好！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_12&pg=timeshiftgrafanabuzz-1w-issue-12&plcmt=in-text)。

---

## 总结

- **4.5.0-beta1 是「编辑体验」版本**：三个查询编辑器重写 + Query Inspector，改的都是「写查询、查查询」这两段人工成本，而不是数据能力；beta 阶段先在自己的 dashboard 上试，别急着推到生产。
- **Query Inspector 的价值在排除法**：面板图不对时，它把「查询/传输」这一段变成可见事实，剩下只需要怀疑数据源返回与渲染映射，排查路径从三段缩到两段。
- **Table Panel 的两个新能力有边界**：Ad-hoc Filter 只对 Elasticsearch 生效，单元格链接则是所有数据源通用的展示层功能，别把两者混成「表格变强了」。
- **插件升级前先导 panel JSON**：Status Panel 这类改动数据结构的大版本，配置可能被静默丢弃；原文特意把这条提醒写在更新说明中间，值得当成流程而不是提示。
- **BT plc 的四个面板在收敛交互**：Trend Box 与 Alarm Box 是整块面板一个链接，Status Dot 是按点一个链接，配 dashboard 时先想清楚「一个面板要跳到几个地方」。
- 一句话：这一周交付的是 beta 与六个插件，真正长期的收益是「查询出错时你能看见原因了」。
