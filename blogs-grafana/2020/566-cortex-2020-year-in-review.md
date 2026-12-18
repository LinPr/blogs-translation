# Cortex 2020 年度回顾

> 原文标题：Cortex 2020 year in review
> 原文链接：https://grafana.com/blog/cortex-2020-year-in-review/
> 发布日期：2020-12-24

---

## 核心要点

- 4 月发布首个大版本 1.0.0，同时引入版本兼容承诺（v1 guarantees），此后按固定六周节奏又发了六个版本，全年共九个。
- blocks storage 让长期存储只需要一个对象存储，把 Cortex 的运维成本降低 4 倍，并在年内逐步取代旧的 chunks 存储引擎。
- 8 月 Cortex 通过 CNCF TOC 投票，从 sandbox 晋升为 incubation 项目。
- 按 CNCF 统计，Cortex 的贡献量在 2020 年翻了一倍。
- blocks storage 复用 Thanos 的部分组件，两个项目因此形成双向贡献关系。
- 年底 AWS 发布 Amazon Managed Service for Prometheus，底层正是 Cortex。

## 导读

这篇是 Cortex 的年度复盘，回答的是「一个 Prometheus 的横向扩展实现，2020 年靠什么从能用变成可托付」。答案集中在两件事：一是 1.0.0 连同版本兼容承诺一起发布，把「升级会不会炸」这个最大的企业采用障碍拿掉；二是 blocks storage 换掉了对手写索引库（DynamoDB/Bigtable/Cassandra）的依赖，只留对象存储，运维成本降 4 倍。读完你会知道 blocks storage 的写入/查询路径大致长什么样、为什么它能省掉一整类运维负担，以及 Thanos 与 Cortex 的组件复用是怎么发生的。

---

2020 年即将结束，我们可以肯定地说，对 [Cortex](https://grafana.com/oss/cortex/?pg=cortex-2020-year-in-review&plcmt=in-text) 来说这是了不起的一年。我甚至敢说，这是迄今为止最好的一年！

这一年，项目立下了若干重大里程碑。我们在 4 月发布了[首个大版本 1.0.0](https://grafana.com/blog/2020/04/02/cortex-v1.0-released-the-highly-scalable-fast-prometheus-implementation-is-generally-available-for-production-use/?pg=cortex-2020-year-in-review&plcmt=in-text)，同时引入了一些[版本规则](https://cortexmetrics.io/docs/configuration/v1guarantees/)以避免对用户造成破坏性变更。之后又发布了六个版本，全年共九个 Cortex 版本，保持固定六周的节奏，带来了无数功能、改进、优化，以及全新的[文档](https://cortexmetrics.io/docs/)。

8 月，在 CNCF 技术监督委员会（TOC）投票之后，[Cortex 在云原生计算基金会内从 sandbox 晋升为 incubation](https://grafana.com/blog/2020/08/20/cortex-the-scalable-prometheus-project-has-advanced-to-incubation-within-cncf/?pg=cortex-2020-year-in-review&plcmt=in-text)。TOC 的决定是一个信号：Cortex 的成熟度上了一个台阶，不仅吸引了创新者，也吸引了企业内部的早期采用者。

2020 年也是 [Cortex blocks storage](https://cortexmetrics.io/docs/blocks-storage/) 的一年——这是 Cortex 的新长期存储引擎，只需要一个对象存储，就能把 Cortex 的运维成本降低 4 倍。新的 blocks storage 是一项庞大的工作，涉及 Cortex 与 Thanos 社区的多位成员，如今它正在接管此前的存储引擎（chunks）。

下图是 blocks storage 的写入路径——注意整条链路上没有任何外部索引库：

![blocks storage 的写入路径：distributor 按租户与序列哈希分片，ingester 在内存里缓冲、写满后刷成 block 上传对象存储，全程不需要 DynamoDB / Bigtable / Cassandra 这类外部索引库。](/images/posts/grafana/566-cortex-2020-year-in-review/01-write-path.svg)

查询侧则是另一条链路，store-gateway 承担了「把远端索引搬到本地」的角色：

![blocks storage 的查询路径：querier 切分 PromQL 后向 store-gateway 请求序列，store-gateway 用常驻内存的 block 索引定位 chunk，再从对象存储拉取。](/images/posts/grafana/566-cortex-2020-year-in-review/02-read-path.svg)

> 💡 **译注**：blocks storage 之所以能把运维成本砍到四分之一，关键在于「把有状态的东西删掉」。旧的 chunks 引擎需要一套外部索引（DynamoDB、Bigtable 或 Cassandra）来记录「哪段日志/序列在哪个 chunk 里」，这套索引库要单独扩容、单独备份、单独调参，而且它和对象存储的一致性永远对不齐。blocks storage 改成把索引和数据一起写进对象存储里的 block（Thanos 的 TSDB block 格式），索引随 block 一起不可变、一起过期。于是运维清单上少了一整类组件，扩缩容也退化成「加对象存储桶容量」这种无状态问题。

我们还看到围绕 Cortex 的兴趣日益增长，贡献也越来越多——从功能、bug 修复到文档与支持。根据 [CNCF 统计](https://cortex.devstats.cncf.io/)，Cortex 的贡献量翻了一倍。如果 2019 年底有人这么预测，我们是不信的！

今年 Cortex 与兄弟项目 [Thanos](https://thanos.io/) 建立了更紧密的关系。新的 Cortex blocks storage 基于 Thanos 的一些组件，这也给了我们向 Thanos 贡献改进与功能的机会。在 PromCon 2020 上，Bartek Plotka 和我也有机会讲述了这两个项目[合作背后的故事](https://grafana.com/blog/2020/07/16/how-the-cortex-and-thanos-projects-collaborate-to-make-scaling-prometheus-better-for-all/?pg=cortex-2020-year-in-review&plcmt=in-text)。

但如果没有项目背后与周围那些出色的人，这些成功都不会是现在这个样子。我们看到对「易运维、可扩展、极速」的指标存储与查询方案的需求持续增长，而 Cortex 近期的进展帮助提升了认知度、推动了采用。

我们与几位新采用者紧密合作，了解更多他们走向 Cortex 的幕后细节，并发布了来自 [Buoyant](https://cortexmetrics.io/docs/case-studies/buoyant-cloud/)（[Linkerd](https://linkerd.io/) 的创造者）、[REWE Digital](https://cortexmetrics.io/docs/case-studies/rewe-digital/) 和 [Gojek](https://cortexmetrics.io/docs/case-studies/gojek/) 的案例研究。

为了给这一年画上惊叹号，AWS 宣布了新的 [Amazon Managed Service for Prometheus](https://grafana.com/blog/2020/12/15/announcing-amazon-managed-service-for-grafana/?pg=cortex-2020-year-in-review&plcmt=in-text)，它构建在 [Cortex](https://grafana.com/oss/cortex/?pg=cortex-2020-year-in-review&plcmt=in-text) 项目之上，用于大规模运行 [Prometheus](https://grafana.com/oss/prometheus/?pg=cortex-2020-year-in-review&plcmt=in-text)。这项服务可以补足 Amazon Managed Service for Grafana——一个[可扩展的托管服务](https://aws.amazon.com/grafana/)，为 AWS 客户提供了在 AWS 内部、与其他 AWS 服务并列原生运行 Grafana 的方式。

总而言之，2020 年对 Cortex 来说是极好的一年。我们非常感谢社区给予的所有关爱，并承诺继续打磨 Cortex，让它成为存储和查询海量 Prometheus 指标时最具扩展性、最具成本效益的方案。

期待更好的 2021！敬请关注！

## Cortex 资源

**演讲与网络研讨会**

[KubeCon + CloudNativeCon EU 回顾：在扩展 Prometheus 的同时把一些 Thanos 带进 Cortex](https://grafana.com/blog/2020/08/19/kubecon--cloudnativecon-eu-recap-getting-some-thanos-into-cortex-while-scaling-prometheus/?pg=cortex-2020-year-in-review&plcmt=in-text)

[PromCon Online：“分享即关怀：借助开源改进 Cortex 与 Thanos”](https://grafana.com/blog/2020/07/16/how-the-cortex-and-thanos-projects-collaborate-to-make-scaling-prometheus-better-for-all/?pg=cortex-2020-year-in-review&plcmt=in-text)

**博客文章**

[Cortex 与 Thanos 项目如何协作，让扩展 Prometheus 对所有人更好](https://grafana.com/blog/2020/07/16/how-the-cortex-and-thanos-projects-collaborate-to-make-scaling-prometheus-better-for-all/?pg=cortex-2020-year-in-review&plcmt=in-text)

[Cortex 的 blocks storage 如何降低大规模运行 Prometheus 的运维复杂度](https://grafana.com/blog/2020/07/29/how-blocks-storage-in-cortex-reduces-operational-complexity-for-running-prometheus-at-massive-scale/?pg=cortex-2020-year-in-review&plcmt=in-text)

[扩展 Prometheus：我们如何把 Cortex blocks storage 推到极限乃至超越](https://grafana.com/blog/2020/08/12/scaling-prometheus-how-were-pushing-cortex-blocks-storage-to-its-limit-and-beyond/?pg=cortex-2020-year-in-review&plcmt=in-text)

[现已 GA：用 Cortex blocks storage 大规模运行 Prometheus，同时降低运维复杂度](https://grafana.com/blog/2020/10/06/now-ga-cortex-blocks-storage-for-running-prometheus-at-scale-with-reduced-operational-complexity/?pg=cortex-2020-year-in-review&plcmt=in-text)

[如何把 Cortex 从 chunks 切到 blocks storage（以及为什么你不会想回头）](https://grafana.com/blog/2020/10/19/how-to-switch-cortex-from-chunks-to-blocks-storage-and-why-you-wont-look-back/?pg=cortex-2020-year-in-review&plcmt=in-text)

[Cortex 这个可扩展的 Prometheus 项目已晋升为 CNCF incubation 项目](https://grafana.com/blog/2020/08/20/cortex-the-scalable-prometheus-project-has-advanced-to-incubation-within-cncf/?pg=cortex-2020-year-in-review&plcmt=in-text)

[Cortex v1.1 发布，可靠性与性能均有改进](https://grafana.com/blog/2020/05/21/cortex-v1.1-released-with-improved-reliability-and-performance/?pg=cortex-2020-year-in-review&plcmt=in-text)

[Cortex v1.0 发布：这个高度可扩展、快速的 Prometheus 实现已可用于生产](https://grafana.com/blog/2020/04/02/cortex-v1.0-released-the-highly-scalable-fast-prometheus-implementation-is-generally-available-for-production-use/?pg=cortex-2020-year-in-review&plcmt=in-text)

[我们如何用 gossip 提升 Cortex 与 Loki 的可用性](https://grafana.com/blog/2020/03/25/how-were-using-gossip-to-improve-cortex-and-loki-availability/?pg=cortex-2020-year-in-review&plcmt=in-text)

[Cortex 的未来：进入下一个十年](https://grafana.com/blog/2020/01/21/the-future-of-cortex-into-the-next-decade/?pg=cortex-2020-year-in-review&plcmt=in-text)

---

## 总结

- **1.0.0 + 版本兼容承诺，才是这一年真正的转折点**：功能再强，企业也不敢在生产上跟一个每六周就可能改配置格式的项目。把「不破坏性变更」写进承诺之后，采用讨论才从「能不能用」变成「怎么用」。
- **blocks storage 的收益主要来自「删组件」**：省下的不是磁盘钱，而是外部索引库那套有状态组的扩容、备份、一致性排查成本。原文的「4 倍」应理解为整体运维成本量级，而非单一资源项。
- **与 Thanos 的复用是双向的**：Cortex 用 Thanos 的 block 格式与部分组件，同时把改进回馈上游。两个项目解的是同一个问题的不同侧面——Thanos 偏「多个 Prometheus 联邦查询」，Cortex 偏「多租户托管写入」。
- **CNCF incubation 与 AWS 托管服务的意义要分开看**：前者是治理与中立的信号，后者是「有云厂商愿意把它做成商品」的商业验证。两者合起来才解释了 2020 年贡献量翻倍的原因。
- **六周一个版本的节奏有代价**：升级频繁意味着配置项与默认值也在动，实际运维中应固定版本并读 changelog，而不是跟着 latest 走。
- 一句话：Cortex 在 2020 年完成了从「可扩展实现」到「可托付基础设施」的身份转变。
