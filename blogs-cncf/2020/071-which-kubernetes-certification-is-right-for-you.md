# 哪个 Kubernetes 认证适合你？

> 原文标题：Which Kubernetes certification is right for you?
> 原文链接：https://www.cncf.io/blog/2020/07/20/which-kubernetes-certification-is-right-for-you/
> 发布日期：2020-07-20
> 原文作者：Isaac Eldridge（New Relic 技术内容编辑，原文发布于 New Relic 博客）

---

## 核心要点

- CNCF 一共提供四种认证：两种面向个人（CKA、CKAD），两种面向公司（KCSP、Certified Kubernetes Conformance Program），本文只讨论前两种。
- CKA 是 3 小时在线监考实操考试，费用 $375，覆盖调度、日志与监控、应用生命周期管理、集群维护、安全、存储、排障、网络、安装与配置、验证十类任务。
- CKAD 是 2 小时、同样 $375 的实操考试，题目比 CKA 更多但时间少一小时，考核心概念、配置、多容器 pod、可观测性、pod 设计、服务与网络、状态持久化。
- 通过的关键是**效率与时间管理**，不是知识量：3 小时/2 小时都不足以让一个临时查文档的人做完题，练习测试的作用是校准每类任务该花多久。
- 练习环境不必花钱：`kind` 可以在本地起集群，避免为练习支付云服务器费用。
- 公司类认证的门槛是可量化的：KCSP 要求至少 3 名通过 CKA 的工程师、支持企业最终用户的商业模式（含驻场）、以及 CNCF 会员资格。

## 导读

这篇回答的是「Kubernetes 认证有哪几种、我该考哪一个、怎么准备」。作者先给出需求侧的数字（78% 的企业在生产中用 Kubernetes、LinkedIn 上 4.7 万余个相关职位、平均薪资 11.5 万至 14.7 万美元），再逐一拆解 CKA 与 CKAD 的考试形式、费用和考点，最后附上 KCSP 与 Conformance 两种公司级认证的准入条件。文章还采访了 New Relic 一位通过 CKAD 的 SRE，给出关于练习强度的直接建议。读完你能判断自己该考哪个，也能知道备考的重心应该放在「熟练度」而不是「背知识点」上。

---

自 2014 年被 Google 开源以来，Kubernetes 的人气一飞冲天。如今它已是[云原生计算基金会（CNCF）](https://www.cncf.io/)的毕业项目，在市场上占据主导地位——78% 的企业[表示](https://www.infoworld.com/article/3530379/the-secret-to-kubernetes-success.html)他们在生产中使用它来编排容器化工作负载与服务。

在这样的采用程度下，各组织都急于寻找熟练的 Kubernetes 开发者和管理员。在 LinkedIn 上快速搜一下就能看到，目前有 47,385 个职位在其标题或描述中包含 Kubernetes。

Payscale、Glassdoor 和 ZipRecruiter 等招聘网站显示，Kubernetes 专家的薪资相当可观，大多数起薪远超 10 万美元。Payscale 估计具备 Kubernetes 技能者的平均薪资为 [$115,000](https://www.payscale.com/research/US/Skill=Kubernetes/Salary)，而 ZipRecruiter 显示目前 Kubernetes 相关岗位的全国平均薪资超过 [$147,000](https://www.ziprecruiter.com/Salaries/Kubernetes-Salary)。

考虑到对 Kubernetes 知识与技能的需求在增长，考一个 Kubernetes 管理员或应用开发者的认证非常合理，尤其因为招聘经理清楚 Kubernetes 认证并不好拿。

## 四种认证：两种给个人，两种给公司

CNCF 提供四种不同的认证。其中两种用于检验管理和使用 Kubernetes 的技能，面向希望成为 Kubernetes 管理员或 Kubernetes 应用开发者认证的 IT 专业人士。

另外两种认证项目面向公司：要么用来证明其交付 Kubernetes 服务的员工技能，要么用来证明其软件产品已通过 Kubernetes 环境认证。

本文主要聚焦前两种认证。

### 面向 IT 专业人士的 Kubernetes 认证

[**Certified Kubernetes Administrator**](https://www.cncf.io/certification/cka/)**（CKA）**

**形式：**在线考试

**时长：**3 小时

**费用：**$375

在两项面向专业人士的 Kubernetes 认证中，Certified Kubernetes Administrator（CKA）被许多考生认为是最难的一项。要获得这项认证，你需要在动手实操的命令行环境中展示自己在 Kubernetes 管理方面的技能、知识与能力。

考试是在线监考的，由一组基于实操的题目组成，你需要在命令行里解决它们。你需要掌握核心概念，并完成与调度、日志与监控、应用生命周期管理、集群维护、安全、存储、故障排查、网络、安装与配置、验证相关的任务。

> 💡 **译注**：为什么 CKA 是「实操」而不是选择题？因为选择题能验证你知道 `kubectl drain` 这个命令，却不能验证你在真实集群上把它用对——比如先 `cordon` 再 `drain`、以及 `--ignore-daemonsets` 与 `--delete-emptydir-data` 该不该加。CNCF 的实操考试给每位考生一个真实的集群和一份任务清单，评分器直接检查集群的最终状态而不是你的命令历史。这也解释了为什么「效率」被反复强调：环境是共享时间预算的，一个卡住的 pod 就可能吃掉半小时，练习的意义在于把「想清楚该做什么」这段耗时压到接近零。

**备考与学习建议**

练习是通过考试的关键。

有大量资源可以帮助你学习 Kubernetes 并练习所学内容。如果你还不理解相关概念、也不会做考试要求的那类任务，三小时不足以让你顺利完成考试。

虽然 CNCF 会给你链接到 [Linux Foundation](https://training.linuxfoundation.org/certification/certified-kubernetes-application-developer-ckad/) 的课程，但你的备考并不限于这些课程。如果你刚接触 Kubernetes，可以先从 Linux Foundation 的免费课程 [Introduction to Kubernetes](https://training.linuxfoundation.org/training/training-introduction-to-kubernetes/) 开始。在此基础上，你可以上 [Udemy](https://www.udemy.com/course/certified-kubernetes-administrator-with-practice-tests/) 或 Linux Academy 的课程。两门课都提供能带来顺畅而充分练习体验的学习平台。

不提 [Kelsey Hightower 的「Kubernetes the Hard Way」指南](https://github.com/kelseyhightower/kubernetes-the-hard-way)就说不过去了——几乎所有关于 CKA 备考的文章都会推荐它。上完管理员课程之后，这份指南是练习「硬核方式」搭建 Kubernetes 的好途径，本质上是从零构建一个集群。Kelsey 的指南能强化学习，因为你必须理解部署一个集群所需的每一项任务。此外，[kubeadm](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/create-cluster-kubeadm/) 这类工具在考前值得了解，它们能自动化 Kelsey 指南里你学到的许多任务。

最后，不要止步于「硬核方式」的练习，要继续通过做模拟题来提升熟练度和速度。用它们来估算你完成考试那类任务需要多久。通过考试的关键全在效率和时间的掌控。

[**Certified Kubernetes Application Developer**](https://www.cncf.io/certification/ckad/)**（CKAD）**

**形式：**在线考试

**时长：**2 小时

**费用：**$375

如果你已经拿到 CKA 认证，Certified Kubernetes Application Developer（CKAD）考试*可能*会容易些。虽然它不像 CKA 那样包罗万象，但 CKAD 依然很有挑战性，所以如果你刚起步、或只打算考 CKAD，你仍需要做大量准备。

要通过 CKAD，你需要展示自己在 Kubernetes 中设计、构建、配置和暴露云原生应用的技能、知识与能力。虽然考试并不专门覆盖容器运行时和微服务架构，但你需要对两者有概念性理解。你会被考到与核心概念、配置、多容器 pod、可观测性、pod 设计、服务与网络，以及状态持久化相关的任务。

与 CKA 一样，这门考试是在线监考的，由一组基于实操的题目组成，你需要在命令行里解决。不过 CKAD 题目更多，却比 CKA 少一小时，所以快速思考至关重要。

**备考与学习建议**

同样，练习对通过考试至关重要。

与 CKA 考试一样，有大量资源可以帮助你学习以应用开发者身份使用 Kubernetes。你只有两小时完成考试，必须以较快的节奏推进才能全部按时做完。

有几门不错的课程可以为考试做准备。[Udemy](https://www.udemy.com/course/certified-kubernetes-application-developer/)、Linux Academy 和 [Linux Foundation](https://training.linuxfoundation.org/certification/certified-kubernetes-application-developer-ckad/) 都提供培训，但一定要选择最适合你需求的学习平台，因为每个平台都略有不同。**提示：**这个[项目](https://github.com/kubernetes-sigs/kind)让你能在自己电脑上本地起一个集群，这样练习时就不必为云服务器付费。

如果你没有 Linux 经验，你需要学习一些基本的 Linux 命令行技能，以及用 Vim 之类的文本编辑器编辑文件的技能。你还应熟悉一门编程语言，比如 Python、Node.js、Go 或 Java。了解云原生应用的概念与架构也会有帮助。

善用模拟题和练习，比如[这个仓库](https://github.com/dgkanatsios/CKAD-exercises)里的那些。与 CKA 一样，通过这门考试的关键全在效率和时间的掌控，练习能帮你强化所学，给你所需的速度和信心。想要 CKAD 考试的培训资源清单以及技巧提示，可以看我们自己的 Shannon Lucas 写的这个 [GitHub 仓库](https://github.com/lucassha/CKAD-resources/blob/master/README.md)——他是 New Relic 站点可靠性部门的软件工程师，通过了 CKAD。

### 快速概览：面向公司的 Kubernetes 认证

[**Certified Kubernetes Service Provider**](https://www.cncf.io/certification/kcsp/)**（KCSP）**

根据 CNCF 的说法，KCSP 项目是一个经过预先审核的服务提供方层级，这些提供方为迁移到 Kubernetes 的组织提供 Kubernetes 支持、咨询、专业服务和培训。要成为 KCSP，公司必须具备：

- 三名或以上通过 Certified Kubernetes Administrator（CKA）考试的工程师
- 一套服务企业最终用户的商业模式，包括把工程师派驻到客户现场
- CNCF 会员资格

[**Certified Kubernetes Conformance Program**](https://www.cncf.io/certification/software-conformance/)

根据 CNCF 的说法，目前已有[超过 100 个 Certified Kubernetes 产品](https://www.cncf.io/announcement/2019/11/19/cloud-native-computing-foundation-reaches-over-100-certified-kubernetes-vendors/)加入 Certified Kubernetes Conformance Program。世界上大多数领先的企业软件厂商和云计算提供商都有 [Certified Kubernetes](https://www.cncf.io/certification/software-conformance/#logos) 产品。

## 来自我们 New Relic SRE 的最后建议

按照 Shannon 的看法，无论你选择成为 Kubernetes 管理员、应用开发者，还是两者都考，他都认为这是熟悉 Kubernetes 的好办法。「Kubernetes 生态已经很大，而且每天都在变大，」他说，「在接触生态里的任何工具（比如 [Helm](https://helm.sh/) 或 [Argo](https://argoproj.github.io/)）之前，先有一层基础理解是很好的。」

说到基础理解，除了完成上面推荐的培训与准备之外，Shannon 还强调了使用终端和文本编辑器经验的重要性。「你真的需要有足够的终端练习或经验，才能在考前对终端感到自如，」他说。

当被问到多少练习才算够时，Shannon 的建议是「动手去搞脏，把命令练到理解为止」，他说，「这是唯一能快到在规定时间内做完考试的办法。」

「当然，这要下不少功夫，但它在你的日常工作以及未来的工作机会上都会有回报，」他说。

就这样，祝你的 Kubernetes 认证顺利。

## 总结

- 四类认证的分工很清楚：CKA 考集群运维、CKAD 考应用交付，KCSP 与 Conformance 是公司级资质，个人备考只需看前两者。
- CKA 与 CKAD 同为 $375，但 CKAD 时间更短、题量更多，因此 CKAD 对「手感」的要求其实不比 CKA 低——它只是范围更窄。
- 两门考试都是实操型，把知识转化为速度才是真正的门槛；`kubernetes-the-hard-way` 与 `kind` 分别解决「理解每个组件」和「低成本反复练」这两件事。
- 本文的薪资与职位数据、认证价格与考纲都是 2020 年 7 月的状态，CNCF 认证体系此后有调整，报考前请以 CNCF 官网当前页面为准。
- KCSP 的准入条件里有一条容易被忽略：不只要有持证工程师，还要有服务企业客户的商业模式与派驻能力，这是资质而非纯技术认证。
