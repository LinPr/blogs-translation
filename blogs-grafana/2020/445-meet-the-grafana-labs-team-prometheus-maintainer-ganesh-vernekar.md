# 认识 Grafana Labs 团队：Prometheus maintainer Ganesh Vernekar

> 原文标题：Meet the Grafana Labs team: Prometheus maintainer Ganesh Vernekar
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-prometheus-maintainer-ganesh-vernekar/
> 发布日期：2020-06-27

---

## 核心要点

- Ganesh Vernekar 在 Grafana Labs 的职责就是给 Prometheus 和 Cortex 两个 OSS 项目做贡献，日常是全职维护而非「顺手参与」。
- 他在 Prometheus v2.19.0 里落地了 head block 全量 chunk 的 m-mapping（内存映射），把内存占用最多压掉 40%。
- 紧接着的下一步是「关机时对 head chunks 做快照」（PR #7229），目标是让 Prometheus 重启更快；同时他还在做 Cortex 的新 blocks storage。
- 他给开源项目的贡献顺序是 Prometheus > Cortex > Thanos，Thanos 属于偶尔参与。
- 加入理由是「公司很小但增长潜力大、且在 Prometheus 上投入很重」——这也是 2020 年 Grafana Labs 招人的典型叙事。

## 导读

这是一篇团队人物速写，不是技术文章。它回答的是「维护 Prometheus 这种顶级项目的人长什么样、在做什么」。信息量集中在两处：一是他 2020 年年中的具体工作清单（head chunks 内存映射、关机快照、Cortex blocks storage），二是 Grafana Labs 用「小团队 + 重投入 OSS」吸引工程师的逻辑。读完你能知道 Prometheus 2.19 那个「内存降 40%」的改动出自谁手，以及重启慢这个老问题在当时正被怎么解。

---

随着 Grafana Labs 不断壮大，我们希望你能认识我们的团队成员。这是最新一期周五团队档案。

## 认识 Ganesh！

**姓名：** Ganesh Vernekar

```
    Software Engineer Ganesh Vernekar
```

**当前所在地 / 时区**

我在印度工作，GMT+0530。说得再具体点，是 Karnataka 邦一个叫 Dharwad 的小镇。

**你在 Grafana Labs 做什么？**

我的工作内容就是给 [Prometheus](https://grafana.com/oss/prometheus/) 和 Cortex OSS 做贡献。Grafana Labs 当时非常小，而我一出校门就能和一群很棒的人共事、看到指数级增长的巨大潜力。另外，它在 Prometheus 领域的投入很重。所以加入这个团队、继续我的 Prometheus 之旅，对我来说是自然而然的选择。:)

**你为哪些开源项目做贡献？**

主要是 Prometheus 和 Cortex，偶尔也有 Thanos。最近我在 Prometheus 里加了 [head chunks 的内存映射](https://grafana.com/blog/2020/06/10/new-in-prometheus-v2.19.0-memory-mapping-of-full-chunks-of-the-head-block-reduces-memory-usage-by-as-much-as-40/)。顺着这个方向，我正在做 Prometheus 的 [关机时 head chunks 快照](https://github.com/prometheus/prometheus/pull/7229)，目的是让重启更快。我同时也在做 Cortex 新的 blocks storage，这项工作包含对上游 Prometheus 的许多优化。:)

> 💡 **译注**：「head chunks 内存映射」解决的是 Prometheus 内存占用的一个结构性浪费：最新两小时的 head block 数据在内存里要有一份、在 WAL 里还要落一份磁盘副本，同一个 chunk 被存了两遍。改成 mmap 之后，内存里的那份变成对 WAL 文件的映射，页缓存由内核统一管理，进程的 RSS 直接降下来——这就是「最多 40%」的来源。而他要做的下一件事（关机时快照）针对的是另一个痛点：Prometheus 重启必须把整个 WAL 重放一遍才能恢复 head，WAL 越大启动越慢；先在关机时把 head 落成快照，重启时读快照加少量 WAL 重放，就能把这段等待砍掉。

**你的 GitHub 和 Twitter 账号？**

GitHub 上是 [codesome](https://github.com/codesome)，Twitter 上是 [@\_codesome](https://twitter.com/_codesome)。

**空闲时你喜欢做什么？**

这个一直在变。摄影实验（[早期的（高中时）](https://www.flickr.com/photos/ganesh_vernekar/sets/72157641909794894)、[近期的](https://www.instagram.com/ganeshvernekar/)、[最得意的一张](https://www.instagram.com/p/ByKPHH4n9gp/)），看电影（封城无聊），读点书（算不上读书人，正在尝试），“什么都不做”，研究些有趣的话题，等等。有机会的话还去旅行。:)

**工作时你靠什么进入「心流」？**

大声的音乐（但不刺耳），尤其是偏 EDM 的。

**你工作中最棒的部分是什么？**

全部？:) 很棒的人、开源、有挑战的问题、全球互联、超级弹性的工时。

**你最近一次刷完的剧是什么？**

最近刚把 8 部 *Harry Potter* 全部重看了一遍。:)

## 总结

- **这是一份「维护者工作清单」，不是教程**：能带走的具体信息只有三条——2.19 的 head chunks mmap、PR #7229 的关机快照、Cortex blocks storage。
- **40% 是上限，不是平均值**：原文措辞是「as much as 40%」，实际收益取决于 head block 里 chunk 的量与访问模式，别把它当成通用容量规划依据。
- **两个改动解决两个不同问题**：mmap 降的是常驻内存，关机快照降的是重启恢复时间，不要混为一谈。
- **Thanos 只是「sometimes」**：如果你在找 Thanos 侧的维护资源，这篇帮不上忙。
- 一句话：像读 release note 的脚注一样读这篇——人名背后是 Prometheus 存储层在 2020 年的两条优化主线。
