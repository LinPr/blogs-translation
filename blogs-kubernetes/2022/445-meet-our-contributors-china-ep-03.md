# 认识我们的贡献者——APAC（中国区）第三期

> 原文标题：Meet Our Contributors - APAC (China region)
> 原文链接：https://kubernetes.io/blog/2022/08/15/meet-our-contributors-china-ep-03/
> 发布日期：2022-08-15
> 原文作者：Avinesh Tripathi, Debabrata Panigrahi, Jayesh Srivastava, Priyanka Saggu, Purneswar Prasad, Vedant Kakde

---

## 核心要点

- 「Meet Our Contributors」APAC 系列第三期，采访了 4 位来自中国的 upstream 贡献者：Andy Zhang、Shiming Zhang、Paco Xu、Jintao Zhang。
- 4 人分别在存储驱动、SIG Node、`kubeadm` 与 SIG Cluster Lifecycle、ingress-nginx 与 service mesh 等方向担任 reviewer、approver 或 maintainer。
- Andy Zhang 现在 Microsoft 中国上海，是 Kubernetes cloud provider 代码等多个子项目的主要贡献者，近两年通过 LFX Mentorship 带过若干学生。
- Shiming Zhang 的代表性 PR 包括修复 `watchForLockfileContention` 内存泄漏、修正 `startupProbe` 行为、为 Pod 增加 `status.hostIPs` 字段。
- Paco Xu 2018 年 3 月提交第一个 PR（未被采纳），随后从 good first issue 起步，现在是 `kubeadm` 和 SIG Node 的 reviewer。
- Jintao Zhang 是 ingress-nginx 的 maintainer，他的建议是选自己真正感兴趣的项目并「慷慨地投入时间」。

## 导读

这是一篇人物访谈，但读法可以更实用：四位受访者恰好覆盖了上游贡献的四种典型路径——公司业务直接落在某个子项目上（Andy Zhang 的存储驱动）、从 reviewer 做起逐步负责某个 KEP（Shiming Zhang）、从 good first issue 慢慢爬 reviewer 阶梯（Paco Xu）、以及在生态项目里做 maintainer（Jintao Zhang）。文中提到的具体 PR 和 KEP 都是可点击的入口，如果你想找一个「我也可以从这里开始」的点，比抽象的建议更有用。

---

大家好 👋

欢迎回到 APAC 地区「认识我们的贡献者」系列博客的第三期。

本期介绍四位来自中国的杰出贡献者，他们在 upstream Kubernetes 项目中扮演了多样的领导与社区角色。

那么话不多说，我们直接进入正文。

## [Andy Zhang](https://github.com/andyzhangx)

Andy Zhang 目前在 Microsoft 中国上海站点工作，主要关注 Kubernetes 存储驱动。他大约 5 年前开始为 Kubernetes 做贡献。

他说，由于自己在 Azure Kubernetes Service 团队工作，大部分时间都投入在 Kubernetes 社区项目中。现在他是相当多 Kubernetes 子项目的主要贡献者，例如 Kubernetes cloud provider 相关代码。

他的开源贡献主要是自我驱动的。过去两年里，他通过 LFX Mentorship 计划指导了几位学生参与 Kubernetes 贡献，其中一些学生凭借在 Kubernetes 项目上的专长与贡献找到了工作。

Andy 是中国 Kubernetes 社区的活跃成员。他补充说，Kubernetes 社区有一份很好的指引，讲清楚了如何成为 member、code reviewer、approver；当他发现有些开源项目还处在非常早期的阶段时，他就主动参与这些项目，并成为了项目 maintainer。

## [Shiming Zhang](https://github.com/wzshiming)

Shiming Zhang 是一名软件工程师，在上海的 DaoCloud 从事 Kubernetes 相关工作。

他主要作为 reviewer 参与 SIG Node。他的主要贡献是 bug 修复和特性改进，围绕一个正在推进的 [KEP](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2712-pod-priority-based-graceful-node-shutdown)，全都是 SIG Node 范围内的东西。

他的主要 PR 包括[修复 watchForLockfileContention 的内存泄漏](https://github.com/kubernetes/kubernetes/pull/100326)、[修复 startupProbe 的行为](https://github.com/kubernetes/kubernetes/pull/101093)、[为 Pod 增加字段 status.hostIPs](https://github.com/kubernetes/enhancements/pull/2661)。

## [Paco Xu](https://github.com/pacoxu)

Paco Xu 在 DaoCloud 工作，这是一家总部位于上海的云原生公司。他在基础设施与开源团队工作，聚焦基于 Kubernetes 的企业级云原生平台。

他在 2017 年初开始接触 Kubernetes，第一次贡献是在 2018 年 3 月。他从自己发现的一个 bug 入手，但当时的解决方案不够优雅，没有被采纳。之后他从一些 good first issue 开始，这对他帮助很大。除此之外，2016 到 2017 年间他也对 Docker 做过一些小的贡献。

目前，Paco 是 `kubeadm`（SIG Cluster Lifecycle 的一个产物）和 SIG Node 的 reviewer。

Paco 说，你应该为你正在使用的开源项目做贡献。对他而言，一个开源项目就像一本可以学习的书，通过和项目维护者讨论获得启发。

> 在我看来，对我来说最好的方式是学习 owner 们是如何推进这个项目的。

## [Jintao Zhang](https://github.com/tao12345666333)

Jintao Zhang 目前就职于 API7，专注于 ingress 与 service mesh。

2017 年，他遇到一个问题，引发了社区讨论，他也由此开始了对 Kubernetes 的贡献。在参与 Kubernetes 之前，Jintao 长期为 Docker 相关的开源项目做贡献。

目前 Jintao 是 [ingress-nginx](https://kubernetes.github.io/ingress-nginx/) 项目的 maintainer。

他建议关注开源公司的工作机会，这样你就能找到一份允许你全职做贡献的工作。对新人，Jintao 说：如果谁想对开源项目做出有分量的贡献，那就应该基于自己的兴趣选择合适的项目，并且慷慨地投入时间。

> 💡 **译注**：为什么四位受访者反复提到 reviewer / approver 这条「阶梯」？因为 Kubernetes 的权限模型把「能评论」和「能合入」分开：member 只是拿到 org 成员身份，reviewer 的 `/lgtm` 表示代码方向没问题，approver 的 `/approve` 才是最终放行。这套分离让新人可以从 review 别人的 PR 起步而不承担合并风险，也让 maintainer 的产生有一个可观察、可预期的过程，而不是靠内部指定。Paco Xu 说的「从 good first issue 起步」之所以有效，是因为它同时练了流程（CLA、sign-off、CI）和领域知识。

---

如果你有推荐的下一期采访对象，请在 Kubernetes Slack 的 [#sig-contribex 频道](https://kubernetes.slack.com/archives/C1TU9EB9S)告诉我们。非常欢迎你的建议。我们很高兴能有更多人协助我们接触社区里更多优秀的成员。

我们下期再见。在那之前，祝大家贡献愉快！👋

本文是[原文](https://www.kubernetes.dev/blog/2022/08/15/meet-our-contributors-chn-ep-03/)的镜像。

---

## 总结

- **四条不同的进入路径**：业务驱动的深度贡献（Andy Zhang）、从 reviewer 到 KEP owner（Shiming Zhang）、从 good first issue 爬阶梯（Paco Xu）、生态项目 maintainer（Jintao Zhang）。没有唯一正确的起点。
- **动机多是自发的**：Andy Zhang 明确说贡献「mainly self-motivated」，并通过 LFX Mentorship 把这种投入传递下去——mentorship 是比个人英雄主义更可持续的贡献方式。
- **「修 bug 没被采纳」是常态**：Paco Xu 的第一个 PR 就因为方案不够优雅被拒，他转向 good first issue 才真正起步。这一点对新人最有参考价值。
- **贡献对象应该是你在用的东西**：Paco 的建议是给正在使用的项目做贡献，因为需求真实、反馈及时、学习曲线最短。
- **兴趣 + 时间投入**：Jintao Zhang 的两条建议——选感兴趣的项目、愿意投入时间——是所有受访者经验的公约数。
