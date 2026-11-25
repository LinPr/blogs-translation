# Kubernetes 绘本儿童指南

> 原文标题：The Illustrated Children's Guide to Kubernetes
> 原文链接：https://kubernetes.io/blog/2016/06/illustrated-childrens-guide-to-kubernetes/
> 发布日期：2016-06-09
> 原文作者：Beau Vrolyk（Deis CEO）

---

## 核心要点

- Deis 把自己的应用平台迁移到 Kubernetes 上，同时开源了 `Helm`，用于管理 Kubernetes 原生应用附带的一堆零散资源。
- 团队把架构图和 pull request 里的示意图做成有角色的故事，主角是一个叫 Phippy 的 PHP 小应用。
- 《The Illustrated Children's Guide to Kubernetes》由 Matt Butcher 构思并讲述、Bailey Beougher 绘制插画，视频发布在 YouTube。
- 这次创作被 Kubernetes 项目当作「开源不只是代码」的例证：社区可以用代码之外的创造性工作来帮助用户理解项目。
- 参与方式不止提交代码——Kubernetes 官方在征稿，邀请用户讲自己的 Kubernetes 故事。

## 导读

这是一篇社区故事而非技术文：它记录的是 Deis 如何用一本绘本解释 Kubernetes。文章回答的问题很朴素——你该怎么跟父母、朋友、同事讲清楚你整天挂在嘴边的 Kubernetes。结论是讲故事：给抽象概念一个角色和一个旅程。读完你能顺便了解 Deis 迁移平台的过程、`Helm` 的由来，以及 Kubernetes 项目当时对社区贡献形式的开放态度。

---

*Kubernetes 是一个拥有不断成长社区的开源项目。我们很喜欢看到社区在 Kubernetes 之内、之上所做的创新。Deis 就是一个很好的例子：这家公司理解强容器编排的战略影响。他们直接为项目贡献，也在相关子项目里贡献；更令人愉快的是，他们还用一项创造性的工作帮助我们用户社区更好地理解 Kubernetes 到底是什么。想为 Kubernetes 做贡献？一种方式是从[这里](https://github.com/kubernetes/kubernetes/issues?q=is%3Aopen+is%3Aissue+label%3Ahelp-wanted)参与进来，帮我们写代码。但请不要以为这是唯一的方式。Deis 带我们走的这段小小冒险，就是「开源不只是代码」的一个例子。*

*你有自己的 Kubernetes 故事想讲，[告诉我们](https://docs.google.com/a/google.com/forms/d/1cHiRdmBCEmUH9ekHY2G-KDySk5YXRzALHcMNgzwXtPM/viewform)！*
*-- @sarahnovotny Kubernetes 项目社区运营*

*本文是客座文章，作者为 Beau Vrolyk，Deis 的 CEO，Deis 是一个开源的 Kubernetes 原生 PaaS。*

在 [Deis](https://deis.com/)，我们一直忙着为 Kubernetes 构建开源工具。我们即将完成把易用的应用平台迁移到 Kubernetes 的工作，对结果非常满意。在 Kubernetes 项目里，我们不仅找到了一个不断成长、充满活力的社区，也找到了一个架构良好的系统，它吸收了多年大规模运行容器的经验。

但这还不是全部！当我们把 PaaS 拆解、移植、重生为一个 Kubernetes 上的合格公民时，我们发现需要一些工具来管理构建和运行 Kubernetes 原生应用过程中伴随而来的各种零碎东西。

> 💡 **译注**：这句话点出了「Kubernetes 原生应用」与传统 PaaS 的关键差别。传统 PaaS 只暴露「一个应用」这一个概念，平台内部替你管掉路由、进程、日志；在 Kubernetes 上，一个应用会显式地散成 Deployment、Service、ConfigMap、Secret 等多个对象，平台不再隐藏它们，于是「打包与版本化这一组对象」就成了新的空档。Helm 正是为了补这个空档而出现的。成果就是开源出来的 [Helm](https://github.com/kubernetes/helm)，我们很高兴看到它被越来越多的人采用、也看到围绕这个项目的热情不断增长。

Deis 的办公室里也有乐趣——我们喜欢给架构图和 pull request 增添一些角色感。这次是真的字面意义上的角色。来认识 Phippy——一个勇敢的小 PHP 应用——以及她前往 Kubernetes 的旅程。要跟你父母、朋友、同事讲清楚你一直念叨的 Kubernetes 这件事，还有什么比讲一小段故事更好的方式呢？我们献上《The Illustrated Children's Guide to Kubernetes》，由我们的 Matt Butcher 构思并讲述，Bailey Beougher 用心绘制插画。到 YouTube 上一起玩，并 tweet [@opendeis](https://twitter.com/Opendeis)，就有机会赢取一本属于你的书，或者一个软乎乎的 Phippy。

## 总结

- 这篇的重点在传播方式而非技术内容：把 Pod、容器、应用这些抽象概念拟人化，是让非技术听众建立心智模型的有效手段。
- `Helm` 的动机来自真实痛点——迁移到 Kubernetes 之后，一个应用会散成多种资源对象，需要工具来打包和统一管理，这正是后来 Helm chart 的出发点。
- 博客里给了社区运营层面的启示：官方明确表示「提交代码不是唯一贡献方式」，文档、故事、视频同样被计入社区贡献。
- 读这篇时不要期待技术细节；它反映的是 2016 年 Kubernetes 社区建设阶段的氛围与做法。
