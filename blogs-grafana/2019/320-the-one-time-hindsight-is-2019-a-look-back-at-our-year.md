# 唯一一次 hindsight 是 2019：年度回顾

> 原文标题：The One Time Hindsight is 2019: A Look Back at Our Year
> 原文链接：https://grafana.com/blog/the-one-time-hindsight-is-2019-a-look-back-at-our-year/
> 发布日期：2019-12-31

---

## 核心要点

- Grafana 的活跃安装量在 2019 年**翻倍以上**，达到 **482,000**。
- 团队从 **37 人**增长到 **105 人**，分布国家从 11 个扩到 **22 个**。
- 完成 **2400 万美元** Series A 融资，目标是把 logs、metrics、traces 三大支柱汇聚到以 Grafana 为中心的单一体验里。
- Loki 在推出不到一年后随 **v1.0.0** 达到 GA。
- 全年发布 **177 篇**博客，团队在 **28 场**活动上演讲，并在 PromCon、KubeCon NA、AWS re:Invent 用碳抵消的形式替代传统周边。

## 导读

这是 Grafana Labs 的 2019 年度总结，回答的是「这一年我们走到了哪」。九条数字构成的主线很清楚：用户量翻倍、团队规模近三倍、拿到 A 轮融资，同时 Loki 完成从发布到 GA 的闭环。读完你能快速建立起 2019 年这个时间点的坐标——尤其是理解「开放、可组合的可观测性平台」这个后来被反复提及的定位，是在这一年的融资节点上正式说出来的。

---

Grafana Labs 这一年过得相当热闹。随着 2019 年走向尾声，这里做一次回顾。

### 1. 我们[庆祝了 Grafana Labs 的 5 周年](https://grafana.com/blog/2019/10/04/grafana-labs-at-5-how-we-got-here-and-where-were-going/?pg=the-one-time-hindsight-is-2019-a-look-back-at-our-year&plcmt=in-text)。

### 2. Grafana 的活跃安装量翻倍以上，达到 482,000。

### 3. 我们的团队从 37 人成长到 105 人，分布在 22 个国家（此前是 11 个）。

### 4. 我们[完成了 2400 万美元的 Series A 融资](https://grafana.com/blog/2019/10/24/what-24-million-means-for-our-open-source-community/?pg=the-one-time-hindsight-is-2019-a-look-back-at-our-year&plcmt=in-text)，这笔资金将支撑我们的愿景：构建一个开放、可组合的可观测性平台，把可观测性的三大支柱——logs、metrics、traces——汇聚到以 Grafana 为中心的单一体验中。

### 5. 我们新增了三位关键团队成员：[Douglas Hanna](https://grafana.com/blog/2019/10/25/meet-the-grafana-labs-team-douglas-hanna/?pg=the-one-time-hindsight-is-2019-a-look-back-at-our-year&plcmt=in-text)，Chief Operating Officer；[Dave Kranowitz](https://grafana.com/blog/2019/11/01/meet-the-grafana-labs-team-dave-kranowitz/?pg=the-one-time-hindsight-is-2019-a-look-back-at-our-year&plcmt=in-text)，Vice President of Global Sales；以及 Ryan McKinley，Vice President of Applications。

### 6. 在我们推出它不到一年后，[Loki 随 v1.0.0 达到 GA](https://grafana.com/blog/2019/11/20/loki-reaches-ga-with-v1.0.0-release/?pg=the-one-time-hindsight-is-2019-a-look-back-at-our-year&plcmt=in-text)。

### 7. 团队成员在 28 场活动上做了演讲，包括 [KubeCon EU 的一场 keynote](https://grafana.com/blog/2019/05/27/grafana-labs-at-kubecon-what-is-the-future-of-observability/?pg=the-one-time-hindsight-is-2019-a-look-back-at-our-year&plcmt=in-text)以及 [KubeCon NA 的 6 场演讲](https://grafana.com/blog/2019/11/29/icymi-find-all-the-grafana-labs-talks-at-kubecon-here/?pg=the-one-time-hindsight-is-2019-a-look-back-at-our-year&plcmt=in-text)。

### 8. 我们发布了 177 篇博客文章，涵盖工程实践、操作指南、团队成员介绍，甚至展示了我们的工作空间。

### 9. 在 PromCon、KubeCon NA 和 AWS re:Invent 上，我们推出了[以碳抵消形式实现的可持续周边](https://grafana.com/blog/2019/11/07/why-we-offset-200-of-carbon-emissions-for-all-promcon-attendees/?pg=the-one-time-hindsight-is-2019-a-look-back-at-our-year&plcmt=in-text)。

敬同样精彩的 2020！

> 💡 **译注**：这份年表的真正信息量在第 4 条和第 6 条的组合上。2400 万美元 A 轮在 2019 年 10 月宣布，同月正好是 Grafana Labs 五周年，而 Loki 在 11 月 GA——融资、产品线扩张、社区叙事这三件事挤在同一个季度，解释了为什么「开放、可组合的可观测性平台」这个定位是在此刻提出的，而不是更早：在此之前 Grafana 只是「一个 dashboard 工具」，把 logs（Loki）、metrics（Prometheus/Cortex）、traces（后续的 Tempo）三条线整合成平台，需要先有资金与独立的开源项目才有说服力。所谓 hindsight，看的就是这种「几个数字恰好排在一起」的时刻。

---

## 总结

- **规模信号**：482,000 次活跃安装与 105 人团队说明 2019 年是 Grafana 从「热门工具」转向「平台公司」的一年。
- **定位在这一年定型**：logs + metrics + traces 三支柱、以 Grafana 为中心的「开放、可组合」平台叙述，是随 A 轮融资正式对外说出的。
- **Loki 的节奏值得记住**：从推出到 v1.0.0 GA 不到一年，这个速度是后面 Tempo、Pyroscope 等项目的参照系。
- **别把年度回顾当技术文档**：这里没有任何架构或配置信息，它只提供时间线坐标，用来对齐其他文章里出现的版本与事件。
- 一句话：一份九条数字的年度快照，记住「翻倍的装机量、三倍的团队、A 轮、Loki GA」四件事就够了。
