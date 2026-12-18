# Grafana Labs 完成 2.4 亿美元 D 轮融资，由 GIC 领投，J.P. Morgan 新入股

> 原文标题：Grafana Labs announces $240 million Series D round led by GIC and welcomes new investor J.P. Morgan
> 原文链接：https://grafana.com/blog/grafana-labs-series-d/
> 发布日期：2022-04-07

---

## 核心要点

- Grafana Labs 完成 2.4 亿美元 D 轮融资，距 2021 年 8 月的 2.2 亿美元 C 轮仅 7 个月。
- 本轮由新加坡主权财富基金 GIC 领投，GIC 早在 2020 年的 B 轮就已首次投资。
- 原有投资方 GIC、Sequoia Capital、Coatue、Lightspeed Venture Partners、Lead Edge Capital 全部跟投。
- J.P. Morgan 作为新投资方入股——它自 2018 年起就是 Grafana Labs 客户，2020 年还被列入其创新名人堂。
- 资金用途明确：加速产品路线图、继续发布开源软件、把新能力推向市场。

## 导读

这是一篇融资公告，但作者刻意淡化了金额本身，把重点放在「谁投了、为什么投」。GIC 从 B 轮跟到 D 轮并首次领投，J.P. Morgan 从用户变成股东，这两件事比 2.4 亿美元更能说明 Grafana Labs 在 2022 年的位置。文中还交代了资金的去向：Loki、Tempo、Mimir 三条开源产品线，以及「大帐篷」式的可观测性策略。读完之后你能理解，为什么这家公司把「用户自己掌控可观测性栈」当成商业叙事的一部分。

---

今天，我很高兴地告诉大家，Grafana Labs 已完成 2.4 亿美元的 D 轮融资。对我们来说，这是一个远超融资金额本身的重大里程碑。

首先，我们要感谢内部团队（我们亲切地称他们为 Grafanistas）以及我们的用户与客户社区。没有他们，我们不会有这样的机会。我们也感谢现有投资方——GIC、Sequoia Capital、Coatue、Lightspeed Venture Partners 和 Lead Edge Capital——他们在我们 [C 轮融资](https://grafana.com/about/press/2021/08/24/grafana-labs-raises-220m-to-accelerate-global-adoption-and-development-of-open-source-visualization-and-observability-platform/?pg=grafana-labs-series-d&plcmt=in-text)仅仅 7 个月之后就全部参与了本轮。对我们而言，这是他们对我们的团队、产品战略与执行力，以及我们业务的信念的一次绝佳表达。

GIC 是新加坡的主权财富基金，它在 2020 年 B 轮首次投资我们，本轮由它领投。GIC 私募股权首席投资官 Choo Yong Cheen 表示：「Grafana Labs 是一家强大的、以产品驱动的公司，它建立了忠诚的客户群，并获得了可观的采用率。我们很乐意领投本轮，尤其是因为我们亲眼见证了 Grafana Labs 将一部分免费采用转化为持续商业成果的能力。我们看到全球对 Grafana Labs 产品有着浓厚的兴趣，也期待借助 GIC 的网络支持公司的全球增长雄心，并长期深化在亚太地区的关系。」

本轮融资还标志着 J.P. Morgan 成为投资方。JPMorgan Chase 各业务线的工程师长期活跃在 Grafana 开源社区，2018 年该公司成为 Grafana Labs 的客户。自那以后，我们超越了典型的供应商关系，实现了真正的协作，并因此在 2020 年[入选 JPMorgan Chase 创新名人堂](https://grafana.com/about/press/2020/12/02/grafana-labs-inducted-into-jpmorgan-chase-hall-of-innovation/?pg=blog&plcmt=body-txt)。

J.P. Morgan 董事总经理 Elena Zislin 表示，在评估 Grafana Labs 这个投资机会时，她依托了我们与该全球银行技术团队已经建立的关系，以及「对更广泛市场、供应商格局和客户反馈的细致分析」。她补充道：「很明显，客户和潜在客户在与 Grafana Labs 合作时看到了短期和长期的成功；通过我们的投资，我们很高兴能让 Grafana Labs 继续成长与扩张。」

有了这笔资金，我们的计划很直接：积极推进产品路线图，持续发布有影响力的开源软件，把更多新能力推向市场，并不断倾听社区和客户的声音来驱动创新。我们看到 Grafana 的采用率持续增长，社区的热情也推动了新开源项目的加速诞生，包括 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)（日志）、[Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)（链路）以及最近的 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)（指标）。Grafana Mimir 代表着一项持续的重大投入与承诺：交付[世界上性能最高、可水平扩展的时间序列数据库后端](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=blog&plcmt=body-txt)。

在 Grafana Labs，「大帐篷」式的做法意味着我们始终努力在用户所在之处与他们相遇，并为他们提供技术，让他们能掌控自己的可观测性策略、可视化任何他们想要的东西。正如我们在社区里看到的，这涵盖从卫星发射到养蜂人蜂箱的一切。我们很兴奋能继续投资于把社区凝聚在一起的开源技术，以及让客户成为协作者的产品。

> 💡 **译注**：这里的「大帐篷」（big tent）不是修辞，而是 Grafana Labs 的核心商业逻辑：Grafana 本身不生产数据，它只做查询与可视化，指标可以来自 Prometheus、Mimir，日志可以来自 Loki 或 Elasticsearch，链路可以来自 Tempo 或 Jaeger。正因为不绑定后端，用户才愿意先用免费版接入，再逐步为「规模」和「运维省心」付费——这也是本轮投资人反复强调「把免费采用转化为商业成果」的原因。反过来看，一旦某个厂商把采集、存储、可视化锁成一体，这种「先免费后付费」的漏斗就不成立了。

想了解更多，请阅读 Grafana Labs D 轮融资的[新闻稿](https://grafana.com/about/press/2022/04/06/grafana-labs-announces-240-million-investment-round-led-by-gic-and-welcomes-new-investor-j.p.-morgan/?pg=blog&plcmt=body-txt)。

---

## 总结

- **7 个月融两轮、老股东全跟投**，这是比金额更强的信号：C 轮 2.2 亿美元之后仅 7 个月就完成 2.4 亿美元 D 轮，且所有现有投资方都参与。
- **GIC 从 B 轮跟到领投**，说明主权基金看重的不是短期增长，而是「免费采用 → 商业转化」这条路径的可验证性。
- **J.P. Morgan 由客户变股东**，是「开源社区 → 企业客户 → 战略投资」这条链路的完整样本，2018 年成为客户、2020 年进创新名人堂、2022 年入股。
- **钱的去向是三条开源产品线**：Loki（日志）、Tempo（链路）、Mimir（指标），加上 Grafana 本体，构成不绑定单一后端的可观测性栈。
- **对使用者的现实意义**：融资本身不改变产品行为，但它决定了 Mimir 这类「重基础设施」项目能否持续投入——10 亿活跃 series 的规模验证是要烧钱的。
