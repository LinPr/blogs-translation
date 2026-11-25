# 多元化奖学金系列：我的 CloudNativeCon + KubeCon '17 亲历

> 原文标题：Diversity scholarship series: My CloudNativeCon + KubeCon ’17 experience
> 原文链接：https://www.cncf.io/blog/2018/01/08/diversity-scholarship-series-cloudnativecon-kubecon-17-experience/
> 发布日期：2018-01-08
> 原文作者：Crismar Mejia（OpSec Security 软件工程师，多米尼加共和国）

---

## 核心要点

- CNCF 为 CloudNativeCon + KubeCon North America 2017 提供了 103 份多元化奖学金：首轮只放出 30 份，多元化委员会追加了 73 份。
- 作者 Crismar Mejia（多米尼加共和国 OpSec Security 软件工程师）是第二轮入选者，本文是他第一次参加 KubeCon 的现场记录。
- 他最直接的感受是社区的可接近性：Service Catalog SIG 一路带他完成第一次贡献，kubeadm 的维护者帮他把第一个裸金属集群跑起来。
- 周二的 Istio Workshop 是他第一次真正抓住 Service Mesh 要解决的问题；他的判断是随着更多应用迁到 k8s，2018 会是 Istio 的大年。
- Lightning talk 的价值不在信息量而在「点火」：他唯一有强代入感的一场是 Jonathan Rippy 的「Watch This!」，因为两人都用 kubeadm 搭过集群、踩过同样的坑。
- 会议的实际产出是方向感而非技能：知道自己下一步该学什么，比记住任何一场演讲都重要。

## 导读

这是一篇奖学金获得者的参会手记，回答的问题是「一个第一次进 KubeCon 的人，究竟从这种会议里带走了什么」。结论不落在技术清单上，而落在三件无法从文档获得的东西：可以随时发问的人、被别人的经历校准过的自我评价、以及一条清晰的学习路线。读完你能看到他如何从「旁观者」变成「贡献者」——Service Catalog SIG 的耐心指导、kubeadm 的故障排查、以及一次鼓起勇气的自我介绍，构成了完整的路径。文中还记录了一个具有时代感的判断：2017 年底的 Austin，Service Mesh 正在从概念变成所有人都在谈论的东西。

---

CNCF 提供了 103 份多元化奖学金，资助开发者与学生参加 [CloudNativeCon + KubeCon North America 2017](http://events17.linuxfoundation.org/events/kubecon-and-cloudnativecon-north-america)。本文由奖学金获得者 Crismar Mejia 撰写，他是多米尼加共和国 OpSec Security 的软件工程师，分享他参会听讲、认识社区的经历。

我获得了多元化奖学金，得以前往奥斯汀参加 CloudNativeCon + KubeCon。我是第二轮入选的：最初只放出 30 份奖学金，后来在多元化委员会的努力下又追加了 73 份。非常感谢这几位女士的尽责，把这难得的机会扩展给了更多人。

### 社区

我一直觉得 Kubernetes 社区是开放的。像 Service Catalog SIG 那样的人，花了极大耐心把我带向我的第一次贡献；还有 kubeadm 的几位，在我搭建第一个裸金属集群卡住时帮我排查问题（重启后记得 `setenforce 0`，别忘了）。KubeCon 也不例外：从 Day 0 起，我就在和专家以及新手聊天。我搭话的每个人都愿意谈自己的想法和工作，也愿意听我的、给我建议。我见到了在成长路上帮过我的人——谢谢 [Nikhita](https://twitter.com/TheNikhita) 和 [Aaron](https://twitter.com/arschles)——也结识了新朋友，比如 [Jackie](https://twitter.com/jackieclliu)、[Jonathan](https://twitter.com/jkrippy) 等等。

> 💡 **译注**：`setenforce 0` 这个坑值得多说一句「为什么」。kubeadm 装的集群里，kubelet 要读写宿主机上的若干路径（`/var/lib/kubelet`、CNI 配置目录、容器运行时 socket），而在默认启用 SELinux 的发行版上，这些访问会被强制访问控制按标签拒绝——报错往往表现为「明明是 root 却写不进去」。`setenforce 0` 把 SELinux 从 enforcing 切到 permissive，策略只记录不拦截，集群就能起来了。之所以强调「重启后」，是因为 `setenforce` 只改运行时状态、不落配置文件，要持久化得改 `/etc/selinux/config` 里的 `SELINUX=`。机器一重启策略回归，集群再次起不来——2017 年前后用 kubeadm 搭过裸金属集群的人基本都踩过这一脚。

### Service Mesh：风往哪边吹？

我周二参加了 Istio Workshop。之前听说过 Istio 和 Service Mesh，但直到这里才真正抓住概念、理解它想解决的问题。整体上我感受到围绕 Istio 的热情很高；随着越来越多应用迁到 k8s 并使用它，2018 看起来会是 Istio 的大年。

### Lightning talk

我去听了 lightning talk，为了看 Nikhita 讲如何给 k8s 做贡献（顺便说，讲得很好）。后面的场次我也留下来了，从中得到不少想法。正如主持人 [Sarah](https://twitter.com/szelechoski) 说的，「lightning talk 的意义是点燃想法」。特别提一下 Jonathan Rippy 和他的「Watch This!」——整场大会里这是我最喜欢的一场，因为我自己用 kubeadm 搭过集群，能对上他的经历。

### 得州奥斯汀，冬日仙境

所以……奥斯汀下雪了。这不是我第一次见雪，但过去四年我都住在多米尼加共和国，身体完全没准备好。

### 结语

这次大会是我职业生涯里很大的一步。我学到了很多关于云和 k8s 的东西，扩展了人脉，也更清楚接下来该学什么才能继续成长。希望将来还能再来一次，甚至准备一个演讲，分享自己的知识和经验。

## 总结

- 这类会议的核心产品是「可接近性」：Service Catalog SIG 的耐心、kubeadm 维护者的排查、机场巴士上的搭话，都是同一种资源的三种形态——有人愿意在你卡住时回应你。
- 奖学金的真正门槛不是技术水平，而是「我配不配」这类自我怀疑；作者在第二轮被追加名额选中，恰好说明评审看的是潜力而不是完成度。
- 对 2017 年底的技术判断抓住了窗口：Istio 与 Service Mesh 当时正从概念走向采用，而「更多应用迁到 k8s」是这件事的前置条件。
- Lightning talk 是参会性价比最高的形式：单场信息密度低，但能快速暴露你不知道的领域，作用相当于给自己列一份待学清单。
- 会议不能替代练习——作者最后落到「更清楚下一步该学什么」，而不是「学会了什么」，这个诚实的落点才是参会经验可复用的部分。
