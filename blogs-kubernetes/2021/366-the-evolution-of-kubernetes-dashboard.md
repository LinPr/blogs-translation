# Kubernetes Dashboard 的演进之路

> 原文标题：The Evolution of Kubernetes Dashboard
> 原文链接：https://kubernetes.io/blog/2021/03/09/the-evolution-of-kubernetes-dashboard/
> 发布日期：2021-03-09
> 原文作者：Marcin Maciaszczyk（Kubermatic）、Sebastian Florek（Kubermatic）

---

## 核心要点

- Kubernetes Dashboard 于 2020 年 10 月满五岁：首个 commit 由 Google 的 Filip Grządkowski 在 2015 年 10 月 16 日提交，比 Kubernetes 仓库的初始 commit 只晚几个月。
- 2018 年初到 2020 年 4 月是一次代价巨大的迁移：AngularJS 生命周期将尽，被迫重写整个前端，2019 年 7 月发布首个 beta（v2.0.0-beta1），2020 年 4 月发布 v2.0.0。
- 版本策略因人力有限而收敛：只保证支持发布当时最新的 Kubernetes 版本，当前 v2.2.0 对应 Kubernetes v1.20。
- 数字上它仍是主流入口：v2 发布以来 Docker Hub 拉取超 1 亿次、GitHub 9000+ star、3360+ 已关闭 PR、237 000+ 行代码、8 种语言受支持（波斯语、俄语在做）。
- 下一步的重心是把 API 改成 gRPC + shared informers，从而支持来自 Kubernetes 的**实时更新**——这是社区呼声最高的功能；同时把应用拆成 UI 与 API 两个容器。

## 导读

这是一篇由现任维护者写的项目回忆录，但里面藏着两条对使用者更有用的信息。第一，Dashboard 的版本支持策略是「只跟最新的 Kubernetes」，不是「向后兼容若干个版本」，所以集群升级后 Dashboard 打不开通常不是 bug 而是策略。第二，社区呼声最高的能力是实时更新，而它要等 API 换成 gRPC + shared informers 才可能实现——也就是说，一个五年的项目还在等一次架构重写。读完你会了解这五年里发生过哪两次真正的转折，以及为什么一个五年的项目仍然在等一次 API 重写。

---

2020 年 10 月，Kubernetes Dashboard 正式满五岁。作为项目的主要维护者，我们几乎难以相信距我们最初向项目提交代码已经过去了这么久。然而，带着一丝怀旧回顾，我们意识到从那时起发生了很多事情。现在，是时候用一篇简短的回顾来庆祝「我们的孩子」了。

## 一切是如何开始的

Kubernetes Dashboard 项目最初的想法是为 Kubernetes 提供一个 Web 界面。我们想通过直观的 Web UI 来反映 kubectl 的功能。使用 UI 的主要好处是能快速看到不正常工作的东西（监控与排障）。此外，对于刚接触 Kubernetes 生态的用户来说，Kubernetes Dashboard 也是一个很好的起点。

Kubernetes Dashboard 的[第一个 commit](https://github.com/kubernetes/dashboard/commit/5861187fa807ac1cc2d9b2ac786afeced065076c) 由来自 Google 的 Filip Grządkowski 于 2015 年 10 月 16 日提交——距 Kubernetes 仓库的初始 commit 只过了几个月。我们最初的提交可以追溯到 2015 年 11 月（[Sebastian 于 2015 年 11 月 16 日提交](https://github.com/kubernetes/dashboard/commit/09e65b6bb08c49b926253de3621a73da05e400fd)；[Marcin 于 2015 年 11 月 23 日提交](https://github.com/kubernetes/dashboard/commit/1da4b1c25ef040818072c734f71333f9b4733f55)）。从那时起，我们成为了项目的常规贡献者。在接下来的两年里，我们与 Google 的同事紧密合作，最终自己也成为了项目的主要维护者。

*（原文此处依次贴了三张界面截图，图注分别为「第一版用户界面」「新用户界面的原型」「当前用户界面」；抓取到的正文只保留了图注、没有图片资源，故此处从略。）*

如你所见，项目最初的外观和感觉与现在完全不同。我们多次更改了设计。代码本身也是如此。

## 成长——那次大迁移

在[2018 年初](https://github.com/kubernetes/dashboard/pull/2727)，我们到了一个节点：AngularJS 正接近生命周期终点，而新的 Angular 版本发布得相当频繁。我们使用的许多库和模块也在跟随这一趋势。这迫使我们花大量时间重写项目的前端部分，以使其在新技术上可用。

这次迁移带来了许多好处，例如能够重构大量代码、引入设计模式、降低代码复杂度、受益于新模块。然而，你可以想象迁移的规模有多大。幸运的是，社区提供了大量贡献，帮助支持资源、支持新的 Kubernetes 版本、国际化等等。经过许多个长日和长夜，我们终于在 2019 年 7 月发布了[第一个 beta 版本](https://github.com/kubernetes/dashboard/releases/tag/v2.0.0-beta1)，随后在 2020 年 4 月发布了 [2.0 版本](https://github.com/kubernetes/dashboard/releases/tag/v2.0.0)——我们的孩子长大了。

## 2021 年我们的处境

由于资源有限，遗憾的是我们无法为许多不同的 Kubernetes 版本提供广泛支持。因此我们决定，始终尽力支持 Kubernetes Dashboard 发布当时可用的最新 Kubernetes 版本。最新的发布版 [Dashboard v2.2.0](https://github.com/kubernetes/dashboard/releases/tag/v2.2.0) 提供对 Kubernetes v1.20 的支持。

除此之外，我们在[改进资源支持](https://github.com/kubernetes/dashboard/issues/5232)上投入了大量精力。同时，我们确实支持大多数 Kubernetes 资源。此外，Kubernetes Dashboard 支持多种语言：英语、德语、法语、日语、韩语、中文（繁体、简体、繁体香港）。波斯语和俄语本地化正在进行中。另外，我们正在做第三方主题支持以及应用整体设计的支持工作。如你所见，有相当多的事情在进行中。

幸运的是，我们确实有具备领域知识的常规贡献者在照看项目，更新 Helm charts、翻译、Go 模块等等。但一如既往，人手永远不嫌多。所以如果你正在考虑为 Kubernetes 做贡献，记得考虑我们 ；)

{{< figure src="/images/posts/kubernetes/366-the-evolution-of-kubernetes-dashboard/01-timeline.svg"
    caption="五年里的关键节点：2018 年初启动的前端重写是唯一一次大手术，2021 年的 gRPC + shared informers 重写则还没开始。" >}}

## 接下来是什么

Kubernetes Dashboard 已经成长和繁荣了五年多。它为社区提供了直观的 Web UI，从而降低了 Kubernetes 的复杂度、提升了新社区成员的可及性。我们为项目迄今取得的成就感到自豪，但这远不是终点。以下是我们未来的优先级：

- 继续为新 Kubernetes 版本提供支持
- 继续改进对现有资源的支持
- 继续推进认证系统的改进
- [把 API 重写为使用 gRPC 和 shared informers](https://github.com/kubernetes/dashboard/pull/5449)：这将让我们能够改进应用性能，但最重要的是支持来自 Kubernetes 项目的实时更新。这是社区呼声最高的特性之一。
- 把应用拆成两个容器，一个跑 UI，另一个跑 API。

## 用数字看 Kubernetes Dashboard

- 初始 commit 于 2015 年 10 月 16 日提交
- v2 发布以来从 Docker Hub 拉取超过 1 亿次
- 支持 8 种语言，另有 2 种正在进行中
- 关闭的 PR 超过 3360 个
- 关闭的 issue 超过 2260 个
- 对受支持的核心 Kubernetes 资源实现 100% 覆盖
- GitHub 上超过 9000 个 star
- 超过 237 000 行代码

> 💡 **译注**：为什么「支持最新的 Kubernetes 版本」会变成硬策略而不是懈怠？因为 Dashboard 深度依赖 Kubernetes 的 API 与认证机制：资源字段会随版本增删，`TokenReview`/`SubjectAccessReview`、ServiceAccount 的权限模型也在演进。维护一份跨多版本的兼容层，成本远高于只跟最新版；而这个项目长期只有少数几位有领域知识的贡献者。对使用者的实际含义是：集群升到 1.21 而 Dashboard 还停在 v2.2.0 时，出现空白页或资源列不出来属于预期行为，正确做法是同步升级 Dashboard，而不是去开 issue。

## 加入我们

如前所述，我们目前正在寻找更多人来帮助我们进一步开发和壮大项目。我们对多个领域的贡献都是开放的，例如[带 help wanted 标签的 issue](https://github.com/kubernetes/dashboard/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22)。欢迎通过 GitHub 或 [Kubernetes Slack](https://slack.k8s.io/) 的 #sig-ui 频道联系我们。

## 总结

- **五年里最大的一次手术是 2018–2020 的前端重写**：AngularJS 退役逼出来的迁移从 2018 年初持续到 2020 年 4 月的 v2.0.0，中间靠社区贡献（资源支持、版本支持、i18n）才得以完成。
- **版本支持是「跟最新」而非「兼容一片」**：v2.2.0 只承诺支持 Kubernetes v1.20。集群升级后务必同步升级 Dashboard，否则遇到的是策略性不兼容，不是 bug。
- **下一个目标是实时更新**：维护者把「API 改为 gRPC + shared informers」列为优先级，理由正是它能支持来自 Kubernetes 的实时更新，而这是社区呼声最高的特性之一。
- **架构方向是 UI 与 API 拆成两个容器**：与 gRPC 重写并列的另一项优先级，目标是把界面与后端 API 从同一个进程里分开。
- **五年积累下来的规模**：1 亿次 Docker Hub 拉取、9000+ star、2260 多个已关闭 issue，说明它仍是多数人接触集群的第一入口——即便只覆盖核心资源，覆盖面也已经做到 100%。
