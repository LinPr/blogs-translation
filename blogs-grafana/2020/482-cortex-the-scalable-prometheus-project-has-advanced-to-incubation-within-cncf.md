# 可扩展的 Prometheus 项目 Cortex 在 CNCF 内晋升为孵化项目

> 原文标题：Cortex, the scalable Prometheus project, has advanced to incubation within CNCF
> 原文链接：https://grafana.com/blog/cortex-the-scalable-prometheus-project-has-advanced-to-incubation-within-cncf/
> 发布日期：2020-08-21

---

## 核心要点

- 2020 年 8 月 21 日，Cortex 经 CNCF TOC 投票从 sandbox 晋升为 incubation 项目，下一阶段也是最后阶段是 graduation。
- 晋升意味着项目成熟度被认可：采用者不再只是创新者，也开始出现企业级早期采用者；CNCF 的尽职调查会考核采用度与社区活跃度。
- Cortex 已有 79 家公司、93 位个人贡献者、3k+ GitHub stars；8 位 maintainer 来自 4 家公司（Grafana Labs、Weaveworks、Microsoft、Splunk），其中 5 位在 Grafana Labs。
- 被点名的企业用户包括 Digital Ocean、Electronic Arts、REWE digital、Gojek、Aspen Mesh、MayaData 和 Platform9，选择理由集中在中心化架构与原生多租户。
- Grafana Cloud Metrics 跑在 Cortex 上；Cortex 2020 年 4 月发布的 1.0 版本已提供稳定性与兼容性保证。
- 与 Thanos 的双向协作已落地：Cortex 借来对象存储上的 block storage 以降低依赖数与 TCO，Thanos 反向吸收了 Cortex 的查询并行化、缓存技术与集成测试框架。

## 导读

这篇是 Cortex 从 CNCF sandbox 进入 incubation 的官方公告，作者是 Cortex 的共同发起人之一。它要回答的是「这次晋升到底说明了什么」：不是性能又提升了，而是项目在采用广度、贡献者结构和治理上达到了 CNCF 的孵化门槛。文章顺带盘点了 Cortex 的现状——谁在用、谁在维护、1.0 意味着什么——以及与 Thanos 那种互相借代码的关系。读完你能拿到一份 2020 年中 Cortex 生态的准确快照，也能区分「晋升孵化」和「毕业」在 CNCF 流程里的位置。

---

我很高兴地报告，今天 [Cortex 项目](https://cortexmetrics.io/)经 CNCF 技术监督委员会（TOC）投票，从 sandbox 晋升为 Cloud Native Computing Foundation 内的 incubation 项目。TOC 的决定是一个信号：Cortex 的成熟度已经上了一个台阶，吸引到的不只是创新者，还包括企业中的早期采用者。[要达到 incubation](https://www.cncf.io/projects/)，CNCF 项目需要经过尽职调查，并证明自己具备健康的采用水平与社区活跃度。下一个也是最后一个阶段是 graduation——与 Kubernetes、Prometheus、Envoy 这些成熟项目并列。

四年前我和 Julius Volz 一起启动 Cortex 时，目标就是做一个可扩展、高可用的「集群版」[Prometheus](https://grafana.com/oss/prometheus/?pg=cortex-the-scalable-prometheus-project-has-advanced-to-incubation-within-cncf&plcmt=in-text)。那之后发生了太多事。Cortex 已被[世界各地的大型企业采用](https://github.com/cortexproject/cortex/blob/master/ADOPTERS.md)——比如 Digital Ocean、Electronic Arts、[REWE digital](https://grafana.com/success/rewedigital/?pg=cortex-the-scalable-prometheus-project-has-advanced-to-incubation-within-cncf&plcmt=in-text)、[Gojek](https://grafana.com/success/gojek/?pg=cortex-the-scalable-prometheus-project-has-advanced-to-incubation-within-cncf&plcmt=in-text)、Aspen Mesh、MayaData 和 Platform9——它们认为 Cortex 的中心化架构和原生多租户很适合应对大规模运行 Prometheus 的挑战。

在 Grafana Labs，我们用 Cortex 支撑 [Grafana Cloud](https://grafana.com/products/cloud/?pg=cortex-the-scalable-prometheus-project-has-advanced-to-incubation-within-cncf&plcmt=in-text) Metrics，也就是我们兼容 Prometheus 的指标与告警服务。Grafana Cloud 是上手 Prometheus 最简单、最具扩展性也最快的方式。对于世界上一些最大的公司，我们也为其自托管的 Cortex 安装提供支持。

Cortex 团队[最近达成了 1.0 发布](https://grafana.com/blog/2020/04/02/cortex-v1.0-released-the-highly-scalable-fast-prometheus-implementation-is-generally-available-for-production-use/?pg=cortex-the-scalable-prometheus-project-has-advanced-to-incubation-within-cncf&plcmt=in-text)，标志着更广泛的采用、稳定性、易用性与兼容性保证。Cortex 有来自超过 [79 家公司](https://cortex.devstats.cncf.io/d/5/companies-table?orgId=1)和 [93 位个人](https://cortex.devstats.cncf.io/d/22/prs-authors-table?orgId=1)的贡献，以及 [3k+ GitHub stars](https://star-history.t9t.io/#cortexproject/cortex)。它的 8 位 maintainer 代表 4 家公司（Grafana Labs、Weaveworks、Microsoft 和 Splunk）；其中 Grafana Labs 雇用了 5 位（Goutham Veeramachaneni、Jacob Lisi、Marco Pracucci、Peter Štibraný 和我）。

> 💡 **译注**：CNCF 的 sandbox → incubation → graduation 三级阶梯，考的其实不是代码质量，而是「有多少组织在依赖它」。incubation 的门槛是尽职调查（due diligence）加上可验证的采用度与贡献者多样性——这也是为什么公告要用 79 家公司、93 位贡献者、8 位 maintainer 跨 4 家公司这些数字，而不是拿 QPS 或压测结果说事。反过来说，maintainer 集中在单一公司（此处 8 位里 5 位来自 Grafana Labs）在孵化评审中通常是会被追问的风险点，Cortex 后续走向毕业的过程里，治理分散度一直是核心议题。

项目还在持续演进和成长。最近与 Thanos 项目（它同样刚刚晋升为 CNCF incubation）的协作，把 Thanos 基于对象的 [block storage 带进了 Cortex](https://grafana.com/blog/2020/07/29/how-blocks-storage-in-cortex-reduces-operational-complexity-for-running-prometheus-at-massive-scale/?pg=cortex-the-scalable-prometheus-project-has-advanced-to-incubation-within-cncf&plcmt=in-text)，减少了依赖数量与 TCO。作为协作的一部分，Cortex 的 maintainer 把缓存与性能改进做进了 Thanos。

[这种协作是双向的](https://grafana.com/blog/2020/07/16/how-the-cortex-and-thanos-projects-collaborate-to-make-scaling-prometheus-better-for-all/?pg=cortex-the-scalable-prometheus-project-has-advanced-to-incubation-within-cncf&plcmt=in-text)，Thanos 现在也在利用 Cortex 的查询并行化、缓存技术和集成测试框架。我们期待与 Thanos 团队进一步协作。同时是 Cortex 与 Thanos maintainer 的 [Marco Pracucci](https://grafana.com/author/marco/?pg=cortex-the-scalable-prometheus-project-has-advanced-to-incubation-within-cncf&plcmt=in-text)，本周在 KubeCon + CloudNativeCon EU Virtual 上与来自 HashiCorp 的 Thor Hansen [做了一场关于这次协作的演讲](https://grafana.com/blog/2020/08/19/kubecon--cloudnativecon-eu-recap-getting-some-thanos-into-cortex-while-scaling-prometheus/?pg=cortex-the-scalable-prometheus-project-has-advanced-to-incubation-within-cncf&plcmt=in-text)。

Cortex [前景光明](https://grafana.com/blog/2020/01/21/the-future-of-cortex-into-the-next-decade/?pg=cortex-the-scalable-prometheus-project-has-advanced-to-incubation-within-cncf&plcmt=in-text)，有许多有意思的新特性正在开发中，包括降采样（downsampling）与可变保留期（variable retention）、改进可扩展性与隔离性、对 exemplars 的支持，以及[更多](https://cortexmetrics.io/docs/roadmap/)。

如果你有兴趣在自己的组织里试用 Cortex，[注册 30 天免费的 Grafana Cloud 试用](https://grafana.com/products/cloud/?pg=cortex-the-scalable-prometheus-project-has-advanced-to-incubation-within-cncf&plcmt=in-text)。

---

## 总结

- **晋升孵化 ≠ 毕业**：Cortex 此时处于三级阶梯的中间一级，graduation 才是与 Kubernetes、Prometheus、Envoy 并列的那一步，公告里对此的表述是明确的。
- **1.0 是采用的前提，不是晋升的原因**：2020 年 4 月的 1.0 给出了稳定性与兼容性保证，才让「企业早期采用者」这一档用户敢进来，进而满足 CNCF 对采用度的要求。
- **maintainer 集中度是要留意的风险**：8 位 maintainer 里 5 位来自同一家公司，这在孵化评审中是典型的治理关切点。
- **Cortex 与 Thanos 不是二选一**：两者在同一时期互相 backport——Cortex 拿 block storage，Thanos 拿查询并行化与缓存，选型时应按多租户与部署形态判断，而不是按「谁的存储更先进」判断。
- 一句话：这次晋升是对「中心化 + 多租户的 Prometheus」这条路线的一次治理层面的背书。
