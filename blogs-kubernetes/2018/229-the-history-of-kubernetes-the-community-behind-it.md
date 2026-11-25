# Kubernetes 的历史，以及它背后的社区

> 原文标题：The History of Kubernetes & the Community Behind It
> 原文链接：https://kubernetes.io/blog/2018/07/20/the-history-of-kubernetes-the-community-behind-it/
> 发布日期：2018-07-20
> 原文作者：Brendan Burns（Microsoft）

---

## 核心要点

- Kubernetes 的起点是 2013 年秋天的三个人——Craig McLuckie、Joe Beda 与 Brendan Burns，他们当时在做公有云基础设施；Joe 在 2013 年夏天提议去看 Docker。
- 最初目标被定义为「最小可用编排器」（minimally viable orchestrator），基本能力只有四项：副本复制、负载均衡与服务发现、健康检查与自愈、调度。
- 2014 年 6 月首次对外发布时，功能就是这四项的全部；随后用一年时间打磨，2015 年在 OSCON 上以 **1.0** 发布并加入当时新成立的 CNCF。
- 2018 年回看：贡献者超过 **1700** 人、全球 **500+** 个 Kubernetes meetup、**42000+** 用户加入 `#kubernetes-dev` 频道。
- 作者认为 Kubernetes 真正的遗产是**一套描述分布式系统的通用词汇**，而不只是调度器本身——这让高质量分布式系统可以被更快地复用与构建。
- 对未来的判断落在「平台之上」：Serverless/FaaS 这类简化开发者体验的形态、CRD 扩展出来的插件能力，以及把日志与监控内建进集群。

## 导读

这是 Brendan Burns 在 2018 年 OSCON 领奖后写的一篇回顾，从 2013 年秋天的三个人讲到 2018 年的 1700 名贡献者。它的价值在于把「技术史」和「组织史」并置：Docker 改变了开发者看云的视角，于是编排器变得既必要又必然，而它必须是开源的；再往后，OpenShift 团队的加入、CRD 的引入、日志监控的内建，一步步把项目从调度器变成了平台。读完之后你大概能理解作者最后那句判断：Kubernetes 的意义不在于它今天是什么，而在于别人能在这之上造什么。

---

回到波特兰、回到 OSCON，与 Kubernetes 社区的成员一起站在台上领取这个「最具影响力开源项目」奖，对我来说意义非凡。就在仅仅三年前，正是在同一个舞台上，我们宣布了 Kubernetes 1.0，并把这个项目加入了当时刚刚成立的 Cloud Native Computing Foundation。

想到我们在这段短短的时间里走了多远，想到这个项目以何种方式塑造了云计算的图景，实在令人惊叹。这份成功是了不起的开源社区的力量与贡献的明证。而我们在全球范围内永不停歇地投入的社区，每天展现出的热情与高质量的贡献，只能让人心生敬意。

> 恭喜 [@kubernetesio](https://twitter.com/kubernetesio?ref_src=twsrc%5Etfw) 在 [#OSCON](https://twitter.com/hashtag/OSCON?src=hash&ref_src=twsrc%5Etfw) 拿到「most impact」奖，我为能成为这个了不起的社区的一员而骄傲！[@CloudNativeFdn](https://twitter.com/CloudNativeFdn?ref_src=twsrc%5Etfw) [pic.twitter.com/5sRUYyefAK](https://t.co/5sRUYyefAK)
>
> —— Jaice Singer DuMars (@jaydumars) [2018 年 7 月 19 日](https://twitter.com/jaydumars/status/1019993233487613952?ref_src=twsrc%5Etfw)

> 👏 恭喜 [@kubernetesio](https://twitter.com/kubernetesio?ref_src=twsrc%5Etfw) 社区拿下 [#oscon](https://twitter.com/hashtag/oscon?src=hash&ref_src=twsrc%5Etfw) 的 Most Impact 奖，我们为你们骄傲！[pic.twitter.com/5ezDphi6J6](https://t.co/5ezDphi6J6)
>
> —— CNCF (@CloudNativeFdn) [2018 年 7 月 19 日](https://twitter.com/CloudNativeFdn/status/1019996928296095744?ref_src=twsrc%5Etfw)

本周在波特兰的一场 meetup 上，我有机会讲了 Kubernetes 的过去、现在，以及关于它未来的一些想法，所以我想把我说过的部分内容写下来，给那些无法到场的朋友。

一切都始于 2013 年秋天，三个人：Craig McLuckie、Joe Beda 和我当时都在做公有云基础设施。如果你把思绪拉回 2013 年的云世界，那是一个与今天截然不同的地方。命令式的 bash 脚本才刚刚开始让位于用系统做 IaaS 的声明式配置。Netflix 正在推广不可变基础设施的理念，但他们是用重量级的完整虚拟机镜像来实现的。编排这个概念——当然是容器编排——在少数互联网规模的公司里已经存在，但在公有云里没有，在企业里更是没有。

Docker 改变了这一切。通过推广一种轻量的容器运行时，并提供一种把应用打包、分发、部署到机器上的简单方式，Docker 的工具与体验推广开了一种全新的、云原生的应用打包与维护方式。假如没有 Docker 对云开发者视角的这次扭转，Kubernetes 根本不会存在。

我想是 Joe 最先在 2013 年夏天提议我们去看 Docker 的，那时 Craig、Joe 和我都在思考如何把云原生的应用体验带给更广泛的受众。对我们三个人来说，这个新工具的意义立刻就很明显。我们知道它是云原生基础设施发展中的一个关键组件。

但随着我们继续思考，同样明显的是：专注单机的 Docker 并不是完整的答案。Docker 在构建、打包单个容器并在单台机器上运行它们这件事上很出色，但显然需要一个编排器，能够在一整批机器上部署并管理大量容器。

再往深处想，Joe、Craig 和我越来越清楚地看到：这样的编排器不仅必要，而且是必然的；同样必然的是，这个编排器会是开源的。这个认识在 2013 年深秋成形，于是我们开始了快速开发——先是一个原型，然后是最终被称为 Kubernetes 的系统。当 2013 年进入 2014 年时，我们很幸运地迎来了一些极具才华的开发者，包括 Ville Aikas、Tim Hockin、Dawn Chen、Brian Grant 和 Daniel Smith。

> 很高兴看到 k8s 团队成员拿到「most impact」奖。[#oscon](https://twitter.com/hashtag/oscon?src=hash&ref_src=twsrc%5Etfw) [pic.twitter.com/D6mSIiDvsU](https://t.co/D6mSIiDvsU)
>
> —— Bridget Kromhout (@bridgetkromhout) [2018 年 7 月 19 日](https://twitter.com/bridgetkromhout/status/1019992441825341440?ref_src=twsrc%5Etfw)

> Kubernetes 拿到了 O'Reilly Most Impact 奖。感谢我们的贡献者和用户！[pic.twitter.com/T6Co1wpsAh](https://t.co/T6Co1wpsAh)
>
> —— Brian Grant (@bgrant0607) [2018 年 7 月 19 日](https://twitter.com/bgrant0607/status/1019995276235325440?ref_src=twsrc%5Etfw)

这个小团队最初的目标是开发一个「最小可用编排器」。根据经验，我们知道这样一个编排器的基础功能集是：

- 副本复制，用来部署一个应用的多个实例
- 负载均衡与服务发现，用来把流量路由到这些被复制的容器
- 基础的健康检查与修复，用来保证系统能自愈
- 调度，把许多机器归入一个资源池并向它们分发工作

> 💡 **译注**：为什么是这四条、而且只有这四条？因为它们构成一个**闭环**：调度决定 Pod 落在哪台机器，副本复制保证实例数量，服务发现与负载均衡把流量送到这些实例，健康检查发现坏实例后回到副本复制去补。缺任何一条，闭环就断在某个环节上，用户就得自己去补。这个「闭环最小集」的思路后来也解释了 Kubernetes 的扩展方式——新增的能力（Ingress、HPA、CRD 控制器）都不是补闭环，而是在闭环之上叠加策略层。

一路走来，我们还花了相当一部分时间去说服高管团队：把这个项目开源是个好主意。我无比感激 Craig 撰写了大量白皮书，也感激 Eric Brewer 早期就为我们大声背书，确保 Kubernetes 得以见到天日。

2014 年 6 月 Kubernetes 对外发布时，上面这份清单就是它基础功能集的全部。作为一个早期阶段的开源社区，我们随后用了一年时间构建、扩展、打磨并修复这个最初的最小可用编排器，把它变成了 2015 年在 OSCON 上作为 1.0 发布的产品。我们非常幸运地很早就迎来了能力出众的 OpenShift 团队，他们为项目带来了可观的工程投入与真实的企业经验。没有他们的视角与贡献，我认为我们今天不会站在这里。

三年之后，Kubernetes 社区呈指数级增长，Kubernetes 也成了云原生容器编排的同义词。有超过 1700 人曾为 Kubernetes 做出贡献，全球有超过 500 个 Kubernetes meetup，超过 42000 名用户加入了 `#kubernetes-dev` 频道。更重要的是，我们建立起来的这个社区跨越了地理、语言与公司的边界而运转良好。这是一个真正开放、投入、协作的社区，这本身就是一项了不起的成就。非常感谢每一位帮助它成为今天这个样子的人。Kubernetes 之所以能成为公有云里的一种商品（commodity），是因为你们。

但如果 Kubernetes 已经成为商品，那未来是什么？当然，核心代码库上有无穷无尽的微调、调整与改进会占据我们未来数年；但 Kubernetes 真正的未来，是构建在这个全新的、无处不在的平台之上的应用与体验。

Kubernetes 大幅降低了构建新的开发者体验的复杂度，已经有一大批新的体验被开发出来、或者正在开发中，它们在 Kubernetes-as-a-Service 的核心之上，提供简化或更具针对性的开发者体验，比如 Functions-as-a-Service。

Kubernetes 集群本身正在被 custom resource definition 扩展（我第一次向 Kelsey Hightower 描述它，是 2015 年我们从 OSCON 走去附近一家餐馆的路上），这些新资源让集群运维者能够启用新的插件功能，扩展并增强其用户可用的 API。

通过把日志与监控这类核心能力内建进集群本身，并让开发者只要把应用部署进集群就能用上这些服务，Kubernetes 降低了开发者构建可扩展、可靠应用所需的学习成本。

最后，Kubernetes 提供了一套新的通用词汇，用来表达分布式系统开发的模式与范式。这套通用词汇意味着我们能更容易地描述与讨论构建分布式系统的常见方式，进而能构建标准化、可复用的此类系统实现。这件事的净效果是：更快地开发出更高质量、更可靠的分布式系统。

从西雅图三个人头脑中的一个粗略想法，到一场改变了全世界对云原生开发认知方式的现象，看到 Kubernetes 走了这么远，实在令人惊叹。这是一段了不起的旅程；但对我来说真正惊叹的是，我认为我们才刚刚触及 Kubernetes 将产生影响的一层表面。感谢每一位让我们走到这里的人，也感谢每一位将带我们走得更远的人。

Brendan

## 总结

- **必然性是这段历史的关键词。** 作者两次用到它：一旦容器成为应用的交付单位，跨机器批量管理容器的编排器就是必然的；而这样的基础设施级编排器必然是开源的。
- **MVP 的四条功能至今仍是骨架。** 副本复制、负载均衡与服务发现、健康检查与自愈、调度——2014 年 6 月发布时就是这些，后来二十多个版本主要是在加边界、策略与可扩展性。
- **企业经验是被「引进」进来的。** OpenShift 团队早加入带来的不只是代码，还有真实企业场景的约束；这类贡献很难从个人贡献者的 PR 里得到。
- **CRD 是分水岭。** 从「一个调度器」变成「一个可以被扩展的平台」，标志是 cluster operator 能自定义 API；作者把这个想法追溯到 2015 年的一次散步，说明它比很多人以为的更早。
- **真正的产出是词汇表。** 比调度能力更持久的，是 Deployment、Service、ReplicaSet、Pod 这套词汇让分布式系统的模式变得可讨论、可复用。
