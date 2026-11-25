# Prometheus 及其生态的未来

> 原文标题：The future of Prometheus and its ecosystem
> 原文链接：https://grafana.com/blog/the-future-of-prometheus-and-its-ecosystem/
> 发布日期：2020-07-24

---

## 核心要点

- 从 2.14 到 2.20，Prometheus 依次补上了 React UI、metadata API（2.15）、ACID 中的隔离性（2.17）、exemplars 与 OpenMetrics 支持（2.18），并在 2.19 把内存占用降低约 50%。
- 2.20 的重点不是两个新 SD（Docker Swarm、DigitalOcean），而是团队开始回头重审一批多年未动的旧决定。
- node_exporter 达到 1.0 并带 EXPERIMENTAL 的 TLS 支持，其 TLS 实现经 CNCF 赞助、由 Cure53 审计。
- 2020 年的 dev summit 改为「更短、更频繁、线上」：每次 4 小时，首场 2020-07-10，下一场大概率 2020-08-07。
- 已达成共识的事项包括：扩展 metadata、禁止对 main 分支 force-push、backfilling 支持网络导入（block 与 head 重叠需有恰当设计）、node_exporter 移除 vendoring 试水、文档重构为三部分。

## 导读

这是 PromCon 2020 演讲「The Future of Prometheus and its Ecosystem」的要点整理，回答的是「Prometheus 这一年做完了什么、接下来决定做什么」。前半段是逐版本的能力盘点，后半段是 dev summit 上白纸黑字写下来的共识条目，包括 metadata、backfilling、vendoring、沟通渠道和文档。读完你能分清哪些是已发布的能力、哪些只是达成共识但尚未实现，也能看到这个项目做技术决策的方式——把一句模糊的诉求拆成带限定词的共识句，逐字推敲。

---

在 PromCon 上，我做了一个题为「The Future of [Prometheus](/oss/prometheus/?pg=the-future-of-prometheus-and-its-ecosystem&plcmt=in-text) and its Ecosystem」的演讲。这里分享其中的关键内容。

## 回顾

自 PromCon 2019 以来，Prometheus 有不少动静。按发布时间排下来，每个版本大致补一块短板，到 2.20 开始转向重审旧决定：

{{< figure src="/images/posts/grafana/461-the-future-of-prometheus-and-its-ecosystem/02-release-timeline.svg"
    caption="2.14 到 2.20 的能力主线：UI、metadata、隔离性、exemplars、内存、服务发现依次落地，2.20 的 changelog 长度即「重新拆锈」的起点。" >}}

### 2.14

2.14 引入了基于 React 的新 UI。虽然它还没有达到与现有 UI 的功能对等，但它让我们能够重新开始改造和改进 UI。

### 2.15

2.15 很大程度上由 metadata API 定义。Prometheus 的 exposition format 早就允许 HELP、TYPE 之类的元信息，但 Prometheus 过去会直接把这些数据丢掉。现在我们保留它们，并通过 API 暴露出来；例如 Grafana 已经在利用这一点，为用户提供所操作时间序列的额外上下文。

{{< figure src="/images/posts/grafana/461-the-future-of-prometheus-and-its-ecosystem/01-metadata.svg"
    caption="metadata 的链路变化：2.15 之前在「抓取」这一步就被丢弃，之后才随 series 保留下来，并通过 `/api/v1/metadata` 供 Grafana 展示。" >}}

### 2.16

2.16 主要是各种改进与稳定性工作。不过，在 UI 里选择非 UTC 时区以及查询日志（query log）这两项功能从 2016 年就有人提，能把这些 issue 关掉是件好事。

### 2.17

说到长期诉求，2.17 终于给了我们 [ACID 数据库](https://en.wikipedia.org/wiki/ACID)里的那个 I：[隔离性（isolation）](https://en.wikipedia.org/wiki/Isolation_(database_systems))。

> 💡 **译注**：Prometheus 一直是「单机数据库但不保证隔离」的典型：后台 compaction 会把多个 block 合并成一个、并按保留策略删掉旧 block，而一条长时间运行的查询可能正好横跨这次合并，于是它读到的可能是「一半来自旧 block、一半来自新 block」的数据，甚至引用了已经被删掉的文件。2.17 的隔离性就是给查询一个固定快照，让整个查询生命周期内看到的是同一份 block 集合——代价是需要维持引用计数，让 compaction 不能立刻回收正被查询使用的 block。

### 2.18

2.18 改进了 tracing，并支持 exposition format 里的 exemplars。exemplars 是 [OpenMetrics](https://openmetrics.io/) 对 Prometheus 产生的第一个用户可见的影响。把这两者和 Grafana 结合起来，你就能从一个只显示聚合数值的面板，跳到那条具体 trace 的详情页。

> 💡 **译注**：exemplar 是挂在某个时间点、某个 bucket 上的一个「样本实例」，带一组 label（通常是 trace_id）和一个值；查询时它跟着 histogram 的桶一起返回，所以面板上的尖峰能直接点进那条请求的 trace。原文用两张截图展示跳转前后的对比。

### 2.19

2.19 把内存占用降低了足足 50%。Prometheus 已经如此高效，却还有这么大的优化空间，这既令人兴奋也令人不安。

### 2.20

2.20 的 changelog 是自 2.6 以来最长的一份（！）。最亮眼的功能大概是对 Docker Swarm 和 DigitalOcean 服务发现的原生支持。但比「我们支持了两种随机的 SD 机制」更重要的是：我们正在拆掉 Prometheus 里的一些「锈」，重新审视许多旧决定和旧的共识立场。世界变了——可以说是我们改变了世界——我们必须在这一点以及其他地方把变化考虑进去。

### node_exporter

回顾的最后是 [node_exporter](https://github.com/prometheus/node_exporter)：它达到了 1.0，并包含 EXPERIMENTAL 的 TLS 支持。CNCF 赞助了 Cure53 对 node_exporter（尤其是我们的 TLS 实现）的审计。这笔投入有两份回报：不仅我们在把 TLS 复制到其他 exporter 之前就先覆盖了它，而且 node_exporter 一向是我们默认的试验性 exporter，其他模式也正是从它复制出去的。

## 未来

我有时会觉得，我们作为一个项目正在吃老本。一段时间前，我在 Grafana 内部发起了一次头脑风暴，口号是「Prometheus 还没有 feature-complete」，并请 Red Hat 也做同样的事。我们把这些内容丢进了一份 Prometheus 团队范围内、范围极广的头脑风暴文档，涵盖所有事情。它充当讨论的基础，其中具体的议题一旦成熟，就会被拆成 dev summit 的讨论点。

### Dev summit

去年我们开了两次 dev summit：一次在 KubeCon EU 之后，一次在 PromCon 之后。我本打算 2020 年照办，但新冠疫情来了。今年我们还没开过，而我想我们找到了解法：更短、更频繁、搬到线上。我们把 dev summit 做成 4 小时的时段，而不是一次开满一到两天。第一次是在 2020-07-10，下一次大概率在 2020-08-07。我们会一直开下去，直到 backlog 清空；而随着我们不断从头脑风暴文档里加进新条目，backlog 还在不断变长。

现在我想做两件事：

1. 我想带你把我们已经达成一致的内容过一遍。我觉得把还在头脑风暴中的内容也过一遍既没什么用，也不公平。下面的顺序就是我们讨论议题的顺序。这个顺序由我们快速给所有议题投票、先聊得票最高的那些来决定。
2. 第二，我想分享一点我主持这些会议的背景，以及背后的一些考量；事实上，我大概很快就会写一两篇关于如何主持工作会议的博客。

#### Metadata

Metadata 在 Prometheus 里开始变得有用了（见上面的 2.15）。我们需要在 metadata 上做更多事，例如让它通过 remote read-write 传递。下面的共识没有覆盖到的一些有意思的问题是：如果 metadata 发生变化／来回抖动该怎么办，以及它被当作攻击向量滥用时该怎么办。

```
CONSENSUS: 我们希望支持更多 metadata。工作将在 design doc 中推进。
CONSENSUS: https://github.com/prometheus/prometheus/pull/6815 作为 EXPERIMENTAL 的过渡方案可以接受。到 3.x 时很可能会变。
```

#### 工作流改动与 s/master/main/

围绕工作流的那些杂务不用多解释，但措辞清理可能就需要了。我们是认真要带头做措辞清理的；虽然这不是我们能做的最重要的事，但它是我们力所能及的事。我们在等 GitHub 提供工具，一旦就绪，我们会尝试通过 Community Bridge 把这项工作提供给一位带薪实习生。我正在和 Linux Foundation 以及 CNCF 沟通，看能否在所有项目范围内推行。这项工作会接触到大量项目、大量不同的工具链，并认识很多人——对于想进入这个领域的人来说是个绝佳机会。感兴趣的话联系我：[@TwitchiH](https://twitter.com/TwitchiH) 的私信开着，或者发到 richih at [thiswebsite.com](http://thiswebsite.com)。

```
CONSENSUS: 在所有 prometheus/… 仓库上设置「合并前必须通过状态检查」（即 GitHub 分支保护中的 required status checks）。
是否阻止直接推送到 main 分支？是否阻止 force-push 到 main 分支？
CONSENSUS: 禁止对所有 main 分支的 force-push。
CONSENSUS: 默认允许推送到 main 分支，但对某些「重要」仓库（如 prometheus/prometheus）应由维护者自行决定关闭。
```

#### Backfilling

这是最古老的 feature request 之一，也是「如何谨慎地达成共识」的一个好例子。在这件事上 Prometheus 团队内部有很多不同意见，很难找到共同点。我的做法是写下一个范围很有限、非常具体的共识立场：「我们希望至少支持通过网络、以不与 head block 重叠的 block 形式做 backfilling」——这句话带了三个限定词。在一轮又一轮的来回、以及我一次又一次试图重新找到共识立场之后，很明显我们没法立刻达成一致。于是我发起了一次「非共识」表决，内容是：「我们希望至少支持通过网络、以不与 head block 重叠的 stream 形式做 backfilling」。只有逼每个人对这条明确表态之后，我们才最终达成：「在恰当设计的前提下，我们愿意支持通过网络、以与 head block 重叠的 block 形式做 backfilling」。这里的每一个词都经过了极其仔细的斟酌，用来表达共识的精确范围与边界。

```
CONSENSUS: 我们希望支持 Prometheus text exposition format 和 OpenMetrics，以及一种明确定义的 CSV 格式用于导入数据。
CONSENSUS: 我们希望至少支持通过网络、以不与 head block 重叠的 block 形式做 backfilling。
NOT CONSENSUS: 我们希望至少支持通过网络、以不与 head block 重叠的 stream 形式做 backfilling。
CONSENSUS: 在恰当设计的前提下，我们愿意支持通过网络、以与 head block 重叠的 block 形式做 backfilling。
```

> 💡 **译注**：这三个限定词各有各的现实约束，不是文字游戏。「over the network」意味着要走远程写接口，而不是只支持本地 `promtool` 那种离线导入；「blocks」意味着数据以不可变的块形式落盘，可以跳过索引重建的大部分工作，而「streams」是持续写入，会不断和 head block 抢同一个索引；「不与 head block 重叠」是最关键的一条——head block 是可变的、还在被实时写入和查询，往里插历史数据要处理乱序样本、重叠时间窗和查询可见性，所以最终共识把它降级成「得有恰当设计才行」。反过来说，只要你的历史数据落在 head block 覆盖范围之前，技术上就是「拼接 block」，没有这些麻烦。

#### Vendoring

又是一个更偏杂务的话题。顺带一提，这也是我对 Go 的批评之一：它被设计在一个「单一 monorepo 是常态」的世界里。Google 把全部或大部分通用代码放在一个仓库里，这有很多好处，但没法很好地映射到真实世界。Go 正在缓慢而确定地摆脱这份历史包袱。

但这里还有另一件事。我在讨论几乎刚开始时就写下了下面这条共识立场。很明显我们至少会试一试；很明显 Ben Kochie 会自愿报名；也很明显我们会在 node_exporter 里试。我们通常会尝试工作流改进，每次都是 Ben 自愿，而 node_exporter 是我们复制到其他 exporter 的模板。然而，让讨论持续一段时间、让人自己得出这个结论，而不是把一条已经写好的立场摆到他们面前，仍然很重要。

```
CONSENSUS: 在 node_exporter 里移除它，看看我们喜不喜欢。
```

#### 邮件列表与 IRC

Google 在中国被封锁，而我们的邮件列表跑在 Google 上。我们同意尝试确保人们能通过邮件订阅。我事后测试过，[prometheus-users+subscribe@googlegroups.com](mailto:prometheus-users+subscribe@googlegroups.com) 是有效的。如果需要归档，可以看 <https://www.mail-archive.com/prometheus-users@googlegroups.com/maillist.html>。

另外，我们确保你可以通过 Matrix 使用 IRC，因为我们中有一些人违反了 [xkcd 1782](https://xkcd.com/1782/)。

```
CONSENSUS:
研究一下能否在没有 Google 账号的情况下订阅我们的邮件列表，并启用它；发帖仍然要求订阅。
在文档/社区章节链接到公开的邮件列表归档，并说明如何在没有 Google 账号的情况下订阅。
关闭 IRC 频道的身份识别要求，以便更容易地使用 Matrix；如果出现任何攻击，就回退。
```

#### 文档

让我引用自己在 dev summit 上说的话：「2015 年我第一件不喜欢 Prometheus 的地方就是文档；到了 2020 年，我厌恶它。它对人类不友好，而且如果你不是已经知道自己在干什么、或者至少掌握了所有概念，它几乎没用。」长话短说，我们会努力改进：

```
CONSENSUS:
我们会把文档重构为三个部分。
User manual，默认部分，贡献门槛低。
Reference，即我们目前已有的内容，附上带输入/输出示例的 PromQL 例子。
Guides，最好以模块化的方式组织。
我们会请 Diana Payton 为所有文档提供风格指南与整体构想。
我们会尽量不破坏链接，除非真的有道理。
```

如果你愿意参与这件事，我们目前正在[为 Grafana Cloud 招聘一位技术文档工程师](https://apply.workable.com/grafana-labs/j/0DF1338E28)，他同时也会参与官方的上游 Prometheus 文档工作。毕竟，我们是认真对待社区承诺的。

和往常一样，我们会公开 dev summit 的记录。你可以阅读 [2020-1 dev notes](https://docs.google.com/document/d/1yuaPKLDvhJNXMF1ubsOOm5kE2_6dvCxHowBQIDs0KdU/) 以及[完整的历史概览](https://prometheus.io/community/)。

## 总结

- **区分「已发布」与「已共识」**：2.14–2.20 与 node_exporter 1.0 是既成事实，而 metadata 扩展、backfilling、文档重构都还停在共识与 design doc 阶段，不能当作可用功能。
- **exemplars 是 OpenMetrics 的第一个用户可见产物**（2.18），它把指标和 trace 串起来；但前提是客户端在 exposition 里带上 exemplar，否则 Grafana 那边跳不过去。
- **2.19 的内存降幅是多项改进的合计**，不要把它归因到单一 PR；这也解释了为什么作者说「已经这么高效却还有空间」。
- **共识句里的限定词决定实现难度**：backfilling 的「block vs stream」「是否与 head 重叠」直接对应索引重建和乱序写入的复杂度，读这类记录时别跳过限定词。
- **dev summit 的形式变化本身就是决策**：4 小时线上分块比连开两天更容易持续，但也意味着议题要提前投票排序，否则会散。
- 一句话：这篇是 Prometheus 从「补功能」转向「重审旧决定」的转折点记录。
