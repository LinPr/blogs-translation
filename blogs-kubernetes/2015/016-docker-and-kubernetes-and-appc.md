# Docker、Kubernetes 与 AppC

> 原文标题：Docker and Kubernetes and AppC
> 原文链接：https://kubernetes.io/blog/2015/05/docker-and-kubernetes-and-appc/
> 发布日期：2015-05-00

---

## 核心要点

- 官方澄清：支持 appc/rkt 不是要抛弃 Docker，Google 会无限期支持 Docker 项目、产品与公司。
- Google 曾主动淡化自研的 LMCTFY，把重心转向 Docker，并派出两名工程师担任 LibContainer 的活跃维护者。
- 当时的 GKE 与 GAE 只支持 Docker 一个运行时；Docker 下载量超过 4 亿次，已生产可用近一年。
- 公告的真实意图是让 Kubernetes 成为容器世界的中立土壤，让运行时按技术优劣被选择，而不是被站队绑架。

## 导读

上一篇文章宣布 Kubernetes 支持 appc 与 rkt 后，社区把它读成"Google 要转向、要放弃 Docker"。这篇是官方澄清。它给出的结论很明确：Docker 是且仍将是默认且被无限期支持的运行时，appc 支持只是为了让 Kubernetes 保持中立。读完之后你能看到一场典型的技术公关误读是怎样发生的，以及"支持 A 是不是等于反对 B"这个问题在平台型项目里为什么必须提前讲清楚。文中关于 LMCTFY、LibContainer、4 亿次下载量的事实，也是理解 Google 与 Docker 关系的关键背景。

---

本文原文发表于 2015 年，已超过一年，内容可能已过时。请在阅读时确认页面信息是否仍然正确。

> 原文作者：Craig McLuckie（Google）
> 原文日期：2015 年 5 月 18 日，星期一

最近我们宣布，我们的开源集群管理器 Kubernetes 打算支持 AppC 与 RKT——这是由 CoreOS 主导、多家公司（包括 Google）参与贡献的另一种容器格式。这个公告引出了出乎意料多的议论，并被解读为 Google 要从支持 Docker 转向支持 AppC。很多人把它当成 Google 正在远离 Docker 的信号。我想花点时间澄清 Google 在这个问题上的立场。

Google 一直坚定地支持 Docker 这项事业，并在 Docker 上投入巨大。在容器的早期，我们决定淡化自家的开源方案（LMCTFY），转而把重心放在 Docker 上。也正因为如此，我们有两位工程师是 LibContainer 的活跃维护者——那是 Docker 生态里非常关键的一块——并且正与 Docker 紧密合作，添加大量新特性与能力。Docker 目前是 GKE（Google Container Engine，我们的商业容器产品）与 GAE（Google App Engine，我们的 PaaS 产品）中唯一被支持的运行时。

虽然未来某个时点我们可能根据客户需求把 AppC 支持引入 GKE，但我们打算无限期地继续支持 Docker 项目和 Docker 产品，以及 Docker 这家公司。迄今为止，Docker 是市场上成熟度最高、使用最广泛的容器方案，下载量超过 4 亿次。它投入生产可用已经接近一年，在业界被广泛使用，在 Google 内部也是如此。

除了 Docker 在市场上显而易见的势头之外，Docker 近期一系列开放项目的举措也让我们感到鼓舞——支持"开箱即用，但栈上各层都可替换"的选项，并且我们认识到它为刚接触容器世界的工程师提供了很好的开发者体验。例如，Docker Machine 与 Swarm 两个项目从核心运行时中分离出来，就让我们很受鼓舞；我们也很高兴看到 Google Compute Engine 上出现了对 Docker Machine 的支持。

我们发布 AppC 与 RKT 支持公告的意图，是让 Kubernetes（我们的开源项目）成为容器世界中的一片中立土壤。客户应当能够纯粹基于技术优劣来挑选自己的容器运行时与格式，而随着技术成熟，我们确实认为 AppC 具备一些合理的潜在优势。不知怎的，这被曲解成了一次"a 对 b"的站队选择，而这根本不是事实。世界几乎总是因为有了选择而变得更好，不同的工具服务于不同的目的，这再自然不过。

稍微退一步看，必须承认 Docker 在让容器技术民主化、让所有人都能用上容器这件事上做了了不起的工作。我们相信，对于想使用容器的开发者，Docker 会持续带来出色的体验，我们也计划无限期地支持这项技术及其蓬勃发展的社区。单说我们自己，就很期待即将到来的 DockerCon——Kubernetes 联合创始人 Brendan Burns 将在那里谈论 Docker 在现代分布式系统设计中的角色。

> 💡 **译注**：为什么一句"支持 appc"会被读成"抛弃 Docker"？因为在 2015 年，容器格式与运行时是绑死的：选 appc 就等于选 rkt、等于不选 Docker，而 Docker 当时几乎是容器的同义词，于是"多支持一个运行时"在观感上就成了"分流"。这也解释了文章为什么要把 LMCTFY、LibContainer、GKE/GAE、4 亿次下载这些事实逐条摆出来——它要证明的是投入没有减少，而不是新增了投入。更深一层的背景是：Google 真正想要的是"编排层不与任何运行时绑定"，这个诉求后来由 CRI（v1.5 引入）实现，而 dockershim 在 v1.24 被移除，说明"中立"最终是靠接口而不是靠"同时支持两种实现"达成的。

- [←上一篇](https://kubernetes.io/blog/2015/05/weekly-kubernetes-community-hangout_18/)
- [下一篇→](https://kubernetes.io/blog/2015/05/kubernetes-on-openstack/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

- **"支持 A"不等于"反对 B"**。作者的澄清对象是叙事而非代码：改动只是在运行时列表里多了一项，默认项没变。
- **用投入证明立场**。LMCTFY 被主动淡化、两名工程师常驻 LibContainer、GKE 与 GAE 只支持 Docker——这些都是"没有转向"的硬证据。
- **中立性是平台型项目的长期资产**。原文说的"中立土壤"在当时靠"同时支持"来实现，后来靠 CRI 这样的接口来实现；前者易被误读，后者更彻底。
- **容易踩的坑**：把基础设施层的技术选型当成厂商站队来解读，会把"增加可选项"误判成"替换默认项"，进而做出错误的迁移决策。
