# 多元化奖学金系列：我的 Kubernetes Day India 2019 见闻

> 原文标题：Diversity scholarship series: Experiencing Kubernetes Day India 2019
> 原文链接：https://www.cncf.io/blog/2019/08/05/diversity-scholarship-series-experiencing-kubernetes-day-india-2019/
> 发布日期：2019-08-05
> 原文作者：Atibhi Agrawal

---

## 核心要点

- Kubernetes Day India 2019 于 3 月 23 日在班加罗尔 Infosys 园区举办，地点就在作者所在的 IIIT Bangalore 对面，她通过 diversity ticket（多元化门票）入场。
- 开幕 keynote 由 Liz Rice 讲 Kubernetes 中的权限模型，核心类比是「把 Kubernetes 当作一个分布式操作系统」——权限、用户、资源的作用域都能对应回 Linux 的概念。
- 对初学者最有用的两场是 *Noobernetes 101*（CloudYuga 的 Neependra Khare 与 Oracle 的 Karthik Gaekwad）和 *How to Contribute to Kubernetes*（Loodse 的 Nikhita Raghunath）；前者回答「该用哪种 Service、怎么做容量规划、为什么学习曲线陡」，后者讲清了各组件的分工与如何让第一个 PR 被合入。
- 议程编排本身值得参考：上午集中安排入门向演讲，进阶内容放到后半段，第一次参会的人不会被劝退。
- 赞助商展台除了发周边，还在现场问 API 相关问题、介绍招聘岗位，作者认为这是这类社区会议里性价比最高的社交环节。

## 导读

这是一篇「第一次参加云原生会议」的记录，作者当时对 Kubernetes 的全部认知只有「听过这个词」。它回答的问题是：一个完全的新手去一场一天的社区会议，能拿到什么？答案是三样——一个能立住的心智模型（Kubernetes 像分布式操作系统）、一份具体的入门问题清单（Noobernetes 101 里那些 FAQ 基本就是所有人的头几周）、以及一条可执行的参与路径（从读组件分工到提交第一个 PR）。读完你能判断这类单日 regional event 值不值得去，以及新手应该优先挑哪几场演讲。

---

我很久以来一直听到 **Kubernetes** 和**云计算**这两个流行词，但完全不知道它们是什么。有一天，我的学长 Rajula Vineet Reddy 在我们学院的 Facebook 群里发消息说，Kubernetes Day India 将在班加罗尔的 Infosys 园区举办。Infosys 园区就在我们学院 IIIT Bangalore 的正对面，这看起来是个了解 Kubernetes 的好机会。我申请了一张 diversity ticket，拿到票的时候非常开心！

**会议当天，3 月 23 日**

我早上 9 点到了 Infosys 园区。注册、领了胸牌、拿了 T 恤，然后吃了早餐，去听 Liz Rice 的 keynote。

她讲了 Kubernetes 中权限是如何工作的，以及我们可以怎样把 Kubernetes 理解成一个分布式操作系统。她与 Linux 操作系统做了类比，这帮助我们更好地理解这个话题。她的演讲对初学者很友好，确实是我听过最好的 keynote 之一。

> 💡 **译注**：为什么「分布式操作系统」这个类比对新手特别有效？因为在 Linux 上，权限是「谁（user/group）能对哪个对象（文件）做什么（rwx）」；Kubernetes 把这套东西平移成了「谁（ServiceAccount/User）能对哪个资源（Pod、Deployment）做什么（get/list/create）」，也就是 RBAC。理解了这个映射，就不会把 `kubectl auth can-i` 当成黑魔法，也能明白为什么集群里的权限问题大多出在「角色绑得太宽」而不是「认证失败」。

接下来的几场演讲都对初学者友好，帮我了解了 Kubernetes。多数进阶演讲安排在当天后半段。

我觉得真正帮到我的有两场：***Noobernetes 101: Top 10 Questions We Get From New K8s Users***，由 CloudYuga Technologies 的 Neependra Khare 和来自 Oracle 的 Karthik Gaekwad 主讲；以及 ***How to Contribute to Kubernetes***，由 Loodse 的 Nikhita Raghunath 主讲。

在「*Noobernetes 101*」中，Neependra 和 Karthik 覆盖了一些常见问题，比如：*我们的应用该用哪种 Service？在 K8s 里怎么做容量规划？为什么 K8s 的学习曲线这么陡？K8s 是不是太复杂了？用 K8s 搭开发环境的最好方式是什么？*等等。

在 Nikhita 的演讲「*How to Contribute to Kubernetes*」中，她讲了*如何开始为* Kubernetes *做贡献*。她介绍了 Kubernetes 的不同部分以及它们如何工作、*各个组件*之间是什么关系、入门需要哪些技能，以及如何学习让自己的第一个 Pull Request 被接受的最佳方式。她还分享了自己的 GSoC 经历。

Nikhita 在演讲中。摄影：Paavini Nanda

除了演讲，赞助公司在会场设有展台，介绍他们提供的服务、公司里的职位空缺，并且如果参会者能答出关于他们 API 的问题，就会送出周边。这是很好的社交机会，我几乎走遍了每一个展台。

我在 Kubernetes Day India 的经历很难忘。我交了很多新朋友，学到了很多对我而言完全陌生的东西，还顺带拿到了一大堆周边。如果你正在读这篇文章，我强烈推荐你去参加 CNCF 和 Kubernetes 举办的任何活动。这是一个很棒的社区 ❤

## 总结

- 这类单日 regional event 的价值不在技术深度，而在「把入门路径讲清楚」：Noobernetes 101 里那些 FAQ（选哪种 Service、怎么做容量规划、学习曲线为什么陡）几乎覆盖了新手前几周的全部困惑。
- 「Kubernetes 是分布式操作系统」这个类比值得记住，它把 RBAC、命名空间、ServiceAccount 这些概念锚定回 Linux 的权限与进程模型，比逐条背 API 有效得多。
- 议程把入门内容放上午、进阶内容放下午，是新参会者不被劝退的关键设计；如果你自己办活动，这个编排顺序可以直接照抄。
- 想参与开源项目，先弄清组件分工再提 PR：Nikhita 那场演讲的顺序（各部件做什么 → 它们如何关联 → 需要什么技能 → 如何让第一个 PR 被合入）比直接冲去改代码更省时间。
- 展台不只是发周边的地方：赞助商现场问 API 相关问题，本质是在筛「真的读过文档的人」，这也是低成本建立联系的机会。
