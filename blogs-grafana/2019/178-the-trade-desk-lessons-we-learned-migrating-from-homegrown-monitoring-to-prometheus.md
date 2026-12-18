# The Trade Desk：从自研监控迁移到 Prometheus 的经验教训

> 原文标题：The Trade Desk: Lessons We Learned Migrating from Homegrown Monitoring to Prometheus
> 原文链接：https://grafana.com/blog/the-trade-desk-lessons-we-learned-migrating-from-homegrown-monitoring-to-prometheus/
> 发布日期：2019-04-25

---

## 核心要点

- The Trade Desk（TTD）把基于 Nagios、Graphite 加若干自研组件的旧监控体系换成了以 Prometheus 为核心的标准化方案，规模到达每秒 1100 万请求。
- 迁移告警时 90% 都很容易搬，真正吃掉工期的 10% 是 Nagios 里那种「一个 Python 脚本里干很多事」的复合检查。
- 遵守「指标名通用化、元数据放进 label」的教条会翻车：按此实践，他们把 200 万个指标挤进单个 namespace 只用了约 30 秒就撑爆。
- 结论是反教条：可以在指标名里嵌入一部分元数据，先算基数再做设计。
- 组织层面三条：找几个内部布道者、建一个专职团队、参与社区；PromQL 能力必须有人真正成为专家。

## 导读

这篇是 TTD 的 SRE Patrick O'Brien 在 GrafanaCon 上分享的迁移复盘，回答的是「一个已有十年自研监控积累的团队，换成 Prometheus 时会在哪里卡住」。结论有机会成本的味道：技术选型不是主要难点，告警迁移的长尾、基数设计上的教条、以及人的推广方式才是。读完你能拿到六条可操作的经验，其中最值得记的是第 3 条——它直接反驳了当时被广泛复述的「指标名要通用、元数据全进 label」，并给出了一个很具体的失败数字。

---

[The Trade Desk](https://www.thetradedesk.com/) 为在线广告的买方提供一个自助式的云平台。自 2009 年成立以来，TTD 已成长为一家上市公司，拥有 900 多名员工、88.9 亿美元市值。

这家公司最近把基于 Nagios、Graphite 以及若干自研软件的旧监控系统，换成了更标准化的、基于 Prometheus 的方案。SRE Patrick O'Brien [在 GrafanaCon 上做了一场演讲](https://www.youtube.com/watch?v=uAIZ6AsqWL8&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr&index=18)，讲他们一路走到「用 Prometheus 处理每秒 1100 万请求」的过程中学到了什么。

**1. 想清楚你的（硬）告警。**

O'Brien 说，把旧告警系统里定义的告警迁移到新系统时，「其中 90% 搬起来会简单到离谱。难的是剩下的 10%。」他的建议是：花时间弄清楚哪些告警在新系统里依然有用，以及你究竟打算怎么迁移它们。「经常遇到的情况是，尤其是从 Nagios 迁过来的，我们会有一个 Python 脚本，在单个脚本里干很多不同的事，用来判断到底有没有出问题，」他说。「这些就是难啃的，也是整个项目拖得最长的尾巴。」

**2. [Prometheus](https://grafana.com/oss/prometheus/?pg=the-trade-desk-lessons-we-learned-migrating-from-homegrown-monitoring-to-prometheus&plcmt=in-text) 的文档风格很「临床」。**

「我现在特别高兴听到我们可以帮忙把文档写得更好，」O'Brien 说。「你开始大规模铺开 Prometheus 时会收到一大堆 PromQL 问题，最好的办法是尽量让自己成为这方面的专家。」

**3. 动手算一算。**

「我们立刻就撞上了基数问题，因为主机太多了，」O'Brien 解释道。当时的用户被告知要让指标名保持通用、不要往里面嵌任何元数据，而是改用 label 承载。「结果我们大概 30 秒就把 200 万个指标塞进了同一个 namespace，」他说。「那太糟糕了，过程非常痛苦……所以，或许可以往指标名里嵌一点元数据。」

**4. 找几个内部布道者。**

O'Brien 特别感谢了 TTD 的一位工程师 Nathan，他「认识的开发者比我多得多，所以他能和这些人一起工作，在代码里演示它是怎么跑的、有什么好处，触达范围比我广得多。这太棒了。」

**5. 建一个专职团队。**

「关于一件事该怎么做，意见越多越好，」他说。

**6. 参与社区。**

「这条本身就很说明问题了，」O'Brien 说。「你会更了解这个产品、更了解这个项目，而且你也能帮到其他所有人。」

> 💡 **译注**：第 3 条值得展开，因为它今天依然是最高频的踩坑点。Prometheus 的每个「指标名 + label 组合」都是一条独立的时间序列，指标基数 ≈ 指标名数量 × 各 label 取值组合的乘积。当时社区流行「指标名保持通用、维度全交给 label」的指导，这在主机数量成千上万时会失控：一个通用名 `cpu_usage` 配 `host`、`core`、`mode` 几个 label，组合数就是三者基数相乘。TTD 把 200 万条序列压进一个 namespace，等于让 Prometheus 用一份内存索引去扛全部数据，写入侧直接过载。反向做法——把 `host` 这类高基数信息的一部分编进指标名——虽然违反「规范化」直觉，却能显著缩小单个指标名的组合爆炸面，是那个规模下的务实取舍。

想了解 [GrafanaCon 2019](https://grafana.com/blog/2019/03/19/grafanacon-l.a.-recap-grafana-6-0-lgtm-and-more/?utm_source=blog&utm_campaign=timeshift_82&pg=the-trade-desk-lessons-we-learned-migrating-from-homegrown-monitoring-to-prometheus&plcmt=in-text) 的更多内容，可以在 [YouTube](https://www.youtube.com/watch?v=EsU8558QQIw&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr) 上观看全部演讲。

## 总结

- 告警迁移的成本分布极端不均：90% 是机械劳动，10% 的复合脚本式检查决定了项目尾期长度，必须在排期时单独立项。
- 基数要在设计阶段算，而不是出事之后再补；当时流行的「指标名通用化」教条在主机规模大时会直接反噬。
- PromQL 必须有人成为团队内的专家，否则大规模铺开后的问题会堆在同一个瓶颈上。
- 推广靠人而不靠文档：内部布道者的触达效率远高于 SRE 自己逐个团队去讲。
- 适用边界：这套经验来自「自研监控 + 大规模主机」的场景，小规模或已有成熟标准的团队未必需要专职团队这一层投入。
