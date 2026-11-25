# Kubestronaut in Orbit：Dmitri Telinov

> 原文标题：Kubestronaut in Orbit: Dmitri Telinov
> 原文链接：https://www.cncf.io/blog/2024/11/19/kubestronaut-in-orbit-dmitri-telinov/
> 发布日期：2024-11-19

---

## 核心要点

- Dmitri Telinov 是摩尔多瓦基希讷乌的 Senior DevOps Engineer，2017 年接触 Kubernetes，2019 年起在工作中大规模使用。
- 他日常主力使用的四个 CNCF 项目是 Helm、Argo CD、Kubernetes、Prometheus。
- 他认为认证的价值不在证书本身，而在备考过程逼出来的动手经验，这些经验直接推进了他在职项目。
- 他推荐的系统学习路径是 KodeKloud、O'Reilly、Packt 三个平台，而不是零散博客。
- 他自己踩过的最大的坑是一上手就啃 Kubernetes the Hard Way，建议新人从简单、可动手的例子起步。
- 下一个目标是考 LFCS（Linux Foundation Certified System Administrator），并学 NodeJS 准备相应认证。

## 导读

这是 CNCF「Kubestronaut in Orbit」人物访谈系列的一期，受访者是来自摩尔多瓦的 Dmitri Telinov。他三年前还自认是 Kubernetes 的「完全新手」，如今已是 Senior DevOps Engineer，并把备考认证当成日常学习的主线。访谈只有七问七答，信息密度却很高：他列出了自己真正在用的四个项目、认证到底帮到他什么、以及「别从 Hard Way 开始」这条用血泪换来的建议。对刚起步考 Kubernetes 认证的人，这篇可以直接当路线图看。

---

## 认识 Dmitri

本周的 Kubestronaut in Orbit 是 Dmitri Telinov——摩尔多瓦基希讷乌的一位 Senior DevOps Engineer。他好奇心强、学习欲旺盛，而就在三年前，他还认为自己在 Kubernetes 上是个彻底的新手。工作之外，他喜欢跟着教程和课程走，持续扩充自己的 DevOps 知识。

如果你想成为像 Dmitri 一样的 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面了解详情。

> 💡 **译注**：Kubestronaut 是 CNCF 给「考完 Kubernetes 认证全家桶」的人发的称号，要求 KCNA、CKAD、CKA、CKS、KCSA 五张证书同时有效；「in Orbit」是这个访谈子系列的固定后缀。CNCF 之所以持续做这类访谈，是因为认证大纲只告诉你考什么，而一个和你背景相近的人「先考哪张、用什么练、踩过哪些坑」的口述，才真正决定你能不能坚持下来。

### 你是什么时候开始接触 Kubernetes 和云原生的？第一个项目是什么？

我第一次了解 Kubernetes 是在 2017 年，2019 年开始在工作中大量使用它。

### 你今天主要使用或参与哪些 CNCF 项目？职业生涯里最喜欢哪些？

- [Helm](https://www.cncf.io/projects/helm/)
- [Argo CD](https://www.cncf.io/projects/argo/)
- [Kubernetes](https://www.cncf.io/projects/kubernetes/)
- [Prometheus](https://www.cncf.io/projects/prometheus/)

### 这些认证或 CNCF 对你的职业发展有什么帮助？

准备认证考试的过程让我学到了很多东西。备考里也包含大量的动手实践，这些实践帮我把工作上的项目往前推进了不少。

### 对于想上手 k8s 的人，你推荐哪些书 / 网站 / 课程？

我主要用这几个学习平台：KodeKloud、[O'Reilly](https://www.oreilly.com/) 和 [Packt Publishing](https://www.packtpub.com/)，在上面找到了不少好课程。

### 空闲时间你会做什么？

我喜欢做自由职业项目，也喜欢学习，并把学到的东西分享在我的日常博客 <https://www.qwerty.md/> 上。

### 对刚刚开始 Kubernetes 认证之路的人，你有什么建议或技巧？

从简单、能动手的例子开始。我犯过的最大错误，是一上手就去啃 Kubernetes the Hard Way，结果花了不少时间才把概念理顺。

> 💡 **译注**：Kubernetes the Hard Way 是 Kelsey Hightower 那份著名的「手工搭建集群」教程，它故意不给脚本，让你一步步手写证书、配置 kubelet、搭 etcd。它的定位是「理解内部机制」而不是「入门第一课」——没有基本概念打底就去跟着做，很容易卡在证书和网络细节上，把学习动力耗光。Dmitri 的建议本质上是：先建立能跑通的正反馈，再回头补底层原理。

### 今天云原生生态早已不止 Kubernetes。你打算考 CNCF 的其他云原生认证吗？

我打算先把 Linux 方向的认证补齐——比如我想拿到 [Linux Foundation Certified System Administrator（LFCS）](https://training.linuxfoundation.org/certification/linux-foundation-certified-sysadmin-lfcs/)，然后开始学 [NodeJS](https://nodejs.org/en)，并为它准备相应的认证。

---

## 总结

- **三年从零到 Senior**：Dmitri 的时间线是 2017 年接触、2019 年重度使用、2024 年成为 Kubestronaut，说明 Kubernetes 的入门曲线虽陡，但三四年足够走完从新手到骨干的距离。
- **工具栈极简**：Helm（打包）+ Argo CD（交付）+ Kubernetes（运行）+ Prometheus（观测），四件套覆盖了部署与运维的主干，不需要一上来就摊开十几个项目。
- **认证的真正产出是动手经验**：他把备考描述为「学到了很多」，落点是项目推进，而不是简历上多一行。
- **别从 Hard Way 起步**：这是全文最有操作价值的一条——先跑通、再拆解，顺序反了会浪费时间。
- **横向扩展的判断**：在 Kubernetes 之后他选的是 Linux 基础（LFCS）与应用层语言（NodeJS），说明云原生深水区的瓶颈往往在操作系统与编程基本功，而非又一个编排工具。
