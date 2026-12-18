# Kubernetes 十年

> 原文标题：10 Years of Kubernetes
> 原文链接：https://kubernetes.io/blog/2024/06/06/10-years-of-kubernetes/
> 发布日期：2024-06-06
> 原文作者：Bob Killen (CNCF), Chris Short (AWS), Frederico Muñoz (SAS), Kaslin Fields (Google), Tim Bannister (The Scale Factory)

---

## 核心要点

- 2014 年 6 月 6 日，Kubernetes 的[首次 commit](https://github.com/kubernetes/kubernetes/commit/2c4b3a562ce34cddc3f8218a2c4d11c7310e6d56) 推送到 GitHub：**250 个文件、47,501 行** Go / Bash / Markdown。
- 十年后项目累计 **88,474 名贡献者、15,121 名代码提交者、4,228,347 次贡献、158,530 个 issue、311,787 个 PR**，来自 **8,000 多家公司、44 个国家**。
- 首版 commit 之前已有铺垫：2013 年 3 月 PyCon 上 Docker 的 5 分钟演讲，把 Linux 容器的可用性推到了大众面前，确立了容器编排的「必然性」。
- `Docker → CRI`、`in-tree 存储 → CSI`、`内置网络 → CNI` 三次接口化，加上 CRD，构成了 Kubernetes 可扩展性的主干。
- 1.31 将完成[历史上最大的一次迁移](https://kubernetes.io/blog/2024/05/20/completing-cloud-provider-migration/)：移除 in-tree 云厂商代码约 **150 万行**，核心组件二进制体积减少约 **40%**。
- 2024 年 AI 让分布式调度重新成为核心议题，新成立的 **Serving Working Group** 专门处理这类负载。

## 导读

这是一篇生日回顾，但它没有停在抒情上：文章用 commit 数据、里程碑时间线和两次「减法」（移除 in-tree 云厂商代码、迁移镜像仓库到 registry.k8s.io）解释了 Kubernetes 为什么能活过十年。核心线索是「可扩展性」——从最初只支持 Docker，到 CRI / CSI / CNI 三个标准接口，再到 CRD 打开第三方控制器的大门。读完你能对 Kubernetes 的技术演进有一次紧凑的通览，也能明白下一个十年的重心为什么落在 AI/ML 与批处理调度上。

---

十年前的 2014 年 6 月 6 日，Kubernetes 的[首次 commit](https://github.com/kubernetes/kubernetes/commit/2c4b3a562ce34cddc3f8218a2c4d11c7310e6d56) 被推送到 GitHub。那次提交包含 250 个文件、47,501 行 Go、Bash 和 Markdown，它启动了我们今天看到的这个项目。谁能想到十年之后，Kubernetes 会成长为迄今为止最大的开源项目之一，拥有来自 [8,000 多家公司](https://www.cncf.io/reports/kubernetes-project-journey-report/)、遍布 44 个国家的[八万八千多名贡献者](https://k8s.devstats.cncf.io/d/24/overall-project-statistics?orgId=1)。

这个里程碑不只属于 Kubernetes，也属于从它生长出来的云原生生态。CNCF 内部就有接近 [200 个项目](https://all.devstats.cncf.io/d/18/overall-project-statistics-table?orgId=1)，贡献来自[24 万多名个人贡献者](https://all.devstats.cncf.io/d/18/overall-project-statistics-table?orgId=1)，更大的生态里还有成千上万的人。没有他们、没有[七百万开发者](https://www.cncf.io/blog/2022/05/18/slashdata-cloud-native-continues-to-grow-with-more-than-7-million-developers-worldwide/)，以及规模更大的用户社区，Kubernetes 不会是今天这个样子。

## Kubernetes 的开端——技术的汇聚

Kubernetes 背后的想法远早于首次 commit，甚至早于第一个原型（[原型出现在 2013 年](https://kubernetes.io/blog/2018/07/20/the-history-of-kubernetes-the-community-behind-it/)）。2000 年代早期，摩尔定律势头正盛，计算硬件的性能以惊人的速度提升，相应地，应用也变得越来越复杂。硬件商品化与应用复杂度的叠加，指向一种需要：把软件进一步从硬件中抽象出来，于是各种方案开始涌现。

和当时的许多公司一样，Google 在快速扩张，其工程师对在 Linux 内核里实现某种隔离形式很感兴趣。Google 工程师 Rohit Seth 在 [2006 年的一封邮件](https://lwn.net/Articles/199643/)中描述了这个概念：

> 我们用「container」这个词来指代一种结构，我们针对它来跟踪和计费某个工作负载对内存、任务等系统资源的使用。

2013 年 3 月，Solomon Hykes 在 PyCon 上做了一个五分钟的闪电演讲，题为[「Linux 容器的未来」](https://youtu.be/wW9CAH9nSLs?si=VtK_VFQHymOT7BIB)，介绍了一个即将开源的、用于创建和使用 Linux 容器的工具「Docker」。Docker 把 Linux 容器的可用性提升到了前所未有的程度，让更多用户能够用上它，Docker 乃至 Linux 容器的热度随之暴涨。Docker 让 Linux 容器的抽象为所有人所用，以更具可移植性和可重复性的方式运行应用突然成为可能，但规模化的问题仍然悬而未决。

Google 用于大规模管理应用编排的 Borg 系统在 2000 年代中期就采纳了 Linux 容器。此后，公司又开始研发这个系统的新版本，名为「Omega」。熟悉 Borg 和 Omega 的 Google 工程师看到了 Docker 推动的容器化热潮，他们不仅认识到开源容器编排系统的必要性，还认识到它的「必然性」——Brendan Burns 在[这篇博客](https://kubernetes.io/blog/2018/07/20/the-history-of-kubernetes-the-community-behind-it/)中这样描述。2013 年秋天的这一认识，促使一个小团队开始研发一个后来成为 **Kubernetes** 的项目。这个团队包括 Joe Beda、Brendan Burns、Craig McLuckie、Ville Aikas、Tim Hockin、Dawn Chen、Brian Grant 和 Daniel Smith。

## Kubernetes 的十年

Kubernetes 的历史始于 2014 年 6 月 6 日那次历史性的提交，以及随后 6 月 10 日[在 DockerCon 2014 上由 Google 工程师 Eric Brewer 做的主题演讲](https://youtu.be/YrxnVKZeqK8?si=Q_wYBFn7dsS9H3k3)中对项目的公布（以及对应的 [Google 博客](https://cloudplatform.googleblog.com/2014/06/an-update-on-container-support-on-google-cloud-platform.html)）。

在接下来的一年里，一个规模不大的[贡献者社区（主要来自 Google 和 Red Hat）](https://k8s.devstats.cncf.io/d/9/companies-table?orgId=1&var-period_name=Before%20joining%20CNCF&var-metric=contributors)为这个项目辛勤工作，最终在 [2015 年 7 月 21 日发布了 1.0 版本](https://cloudplatform.googleblog.com/2015/07/Kubernetes-V1-Released.html)。与 1.0 一同，Google 宣布 Kubernetes 将被捐赠给 Linux 基金会新成立的一个分支——[云原生计算基金会（CNCF）](https://www.cncf.io/announcements/2015/06/21/new-cloud-native-computing-foundation-to-drive-alignment-among-container-technologies/)。

尽管达到了 1.0，Kubernetes 项目用起来、理解起来仍然非常困难。Kubernetes 贡献者 Kelsey Hightower 特别注意到项目在易用性上的短板，并在 2016 年 7 月 7 日提交了他那篇著名的「Kubernetes the Hard Way」指南的[第一个 commit](https://github.com/kelseyhightower/kubernetes-the-hard-way/commit/9d7ace8b186f6ebd2e93e08265f3530ec2fba81c)。

自 1.0 发布以来，项目发生了巨大变化，经历了若干重大胜利，比如 [CRD 在 1.16 进入 GA](https://kubernetes.io/blog/2019/09/18/kubernetes-1-16-release-announcement/)、[完整的双栈支持在 1.23 落地](https://kubernetes.io/blog/2021/12/08/dual-stack-networking-ga/)，以及社区从 [1.22 移除被广泛使用的 beta API](https://kubernetes.io/blog/2021/07/14/upcoming-changes-in-kubernetes-1-22/) 或废弃 [Dockershim](https://kubernetes.io/blog/2020/12/02/dockershim-faq/) 中得到的「经验教训」。

1.0 以来一些值得注意的更新、里程碑和事件包括：

- 2016 年 12 月——[Kubernetes 1.5](https://kubernetes.io/blog/2016/12/kubernetes-1-5-supporting-production-workloads/) 引入运行时插件化能力，带来最初的 CRI 支持与 alpha 阶段的 Windows 节点支持。OpenAPI 也首次出现，为客户端发现扩展 API 铺平了道路。
  - 这个版本还以 Beta 形式引入了 StatefulSet 和 PodDisruptionBudget。
- 2017 年 4 月——[引入基于角色的访问控制（RBAC）](https://kubernetes.io/blog/2017/04/rbac-support-in-kubernetes/)。
- 2017 年 6 月——在 [Kubernetes 1.7](https://kubernetes.io/blog/2017/06/kubernetes-1-7-security-hardening-stateful-application-extensibility-updates/) 中，ThirdPartyResources（「TPR」）被 CustomResourceDefinitions（CRD）取代。
- 2017 年 12 月——[Kubernetes 1.9](https://kubernetes.io/blog/2017/12/kubernetes-19-workloads-expanded-ecosystem/) 中 Workloads API 进入 GA。发布博客写道：*「Deployment 和 ReplicaSet 是 Kubernetes 中最常用的两个对象，在经过一年多的真实使用与反馈之后，它们现在稳定了。」*
- 2018 年 12 月——在 1.13 中，Container Storage Interface（CSI）进入 GA，用于引导最小可用集群的 kubeadm 工具进入 GA，CoreDNS 成为默认 DNS 服务器。
- 2019 年 9 月——[Custom Resource Definitions 在 Kubernetes 1.16 进入 GA](https://kubernetes.io/blog/2019/09/18/kubernetes-1-16-release-announcement/)。
- 2020 年 8 月——[Kubernetes 1.19](https://kubernetes.io/blog/2020/08/31/kubernetes-1-19-feature-one-year-support/) 把版本的支持窗口延长到 1 年。
- 2020 年 12 月——[Dockershim 在 1.20 被废弃](https://kubernetes.io/blog/2020/12/18/kubernetes-1-20-pod-impersonation-short-lived-volumes-in-csi/)。
- 2021 年 4 月——[Kubernetes 发布节奏改变](https://kubernetes.io/blog/2021/07/20/new-kubernetes-release-cadence/#:~:text=On%20April%2023%2C%202021%2C%20the,Kubernetes%20community's%20contributors%20and%20maintainers.)，从每年 4 个版本改为每年 3 个版本。
- 2021 年 7 月——Kubernetes 1.22 中[移除](https://kubernetes.io/blog/2021/07/14/upcoming-changes-in-kubernetes-1-22/)了被广泛使用的 beta API。
- 2022 年 5 月——Kubernetes 1.24 让[beta API 默认被禁用](https://kubernetes.io/blog/2022/05/03/kubernetes-1-24-release-announcement/)以减少升级冲突，同时移除了 [Dockershim](https://kubernetes.io/dockershim)，这导致了[大量用户困惑](https://www.youtube.com/watch?v=a03Hh1kd6KE)（此后我们[改进了沟通方式](https://github.com/kubernetes/community/tree/master/communication/contributor-comms)）。
- 2022 年 12 月——在 1.26 中，有一批幅度可观的 [Job API 重构](https://kubernetes.io/blog/2022/12/29/scalable-job-tracking-ga/)，为更好地支持 AI/ML 与批处理工作负载铺平了道路。

**附注：** 想亲眼看看这个项目走了多远？可以看看社区成员 Carlos Santana、Amim Moises Salum Knabben 和 James Spurin 制作的[启动一个 Kubernetes 1.0 集群的教程](https://github.com/spurin/kubernetes-v1.0-lab)。

---

下图按时间顺序串起十年里的几个关键节点：

![从 2014 年的首次 commit、2015 年 v1.0 与捐赠 CNCF，到 CRI、Workloads API、CRD 分批进入 GA，再到 2024 年 v1.31 移除 in-tree 云厂商代码。](/images/posts/kubernetes/585-10-years-of-kubernetes/01-timeline.svg)

Kubernetes 提供的扩展点多到数不清。最初它只为 Docker 设计、且只支持 Docker，现在你可以接入任何遵循 CRI 标准的容器运行时。还有类似的接口：用于存储的 CSI、用于网络的 CNI。而这远不是全部。过去十年里，全新的模式不断涌现，比如用

[Custom Resource Definitions](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/)
（CRD）来支撑第三方控制器——如今这已是 Kubernetes 生态中极大的一块。

构建这个项目的社区在过去十年里也大幅扩张。借助 [DevStats](https://k8s.devstats.cncf.io/d/24/overall-project-statistics?orgId=1)，我们可以看到过去十年惊人的贡献量，正是它让 Kubernetes 成为[世界第二大开源项目](https://www.cncf.io/reports/kubernetes-project-journey-report/)：

- **88,474** 名贡献者
- **15,121** 名代码提交者
- **4,228,347** 次贡献
- **158,530** 个 issue
- **311,787** 个 pull request

## 今天的 Kubernetes

从早期开始，这个项目在技术能力、使用规模和贡献量上都经历了巨大增长。项目仍在积极改进，以更好地服务用户。

在即将到来的 1.31 版本中，项目将庆祝一个重要的长期项目的成果：移除 in-tree 云厂商代码。在这次[Kubernetes 历史上最大的迁移](https://kubernetes.io/blog/2024/05/20/completing-cloud-provider-migration/)中，约 150 万行代码被移除，核心组件的二进制体积减少了约 40%。在项目的早期，人们就清楚可扩展性是成功的关键；但如何实现这种可扩展性，并不总是清晰的。这次迁移把各种厂商特有的能力从 Kubernetes 核心代码库中移除了。厂商特有的能力现在可以更好地由其他可插拔的扩展特性或模式来提供，比如 [Custom Resource Definitions（CRD）](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/) 或 [Gateway API](https://gateway-api.sigs.k8s.io/) 这样的 API 标准。

Kubernetes 在服务其庞大用户群方面也面临新的挑战，社区正在相应地调整。一个例子是把镜像托管迁移到社区所有的新仓库 registry.k8s.io。为用户提供预编译二进制镜像的出口带宽与成本已经变得极大。这次仓库变更让社区能够以更具成本与性能效率的方式继续提供这些便利的镜像。请务必看看[那篇博客](https://kubernetes.io/blog/2022/11/28/registry-k8s-io-faster-cheaper-ga/)，并把你所有的自动化配置更新为使用 registry.k8s.io！

> 💡 **译注**：为什么镜像仓库要自己建？因为 `k8s.gcr.io` 是 Google 拥有的域名，镜像的出口流量全由 Google 单方承担，随着用户量增长，这笔带宽账单已经大到不可持续，而且一个新成立的、厂商中立的基金会不该把自己的核心分发渠道挂在单一厂商名下。`registry.k8s.io` 由社区运营、用 CDN 分流，本质上是把「分发」也纳入了和 in-tree 代码同一场「去厂商化」的运动。

## Kubernetes 的未来

十年过去，Kubernetes 的未来依然光明。社区正优先推进那些既改善用户体验、又提升项目可持续性的变更。应用开发的世界仍在演进，Kubernetes 也准备随之改变。

2024 年，AI 的到来把一种曾经小众的工作负载类型变成了举足轻重的类型。分布式计算与工作负载调度一直与人工智能、机器学习、高性能计算负载的资源密集型需求紧密相连。贡献者们正密切关注新出现的工作负载的需求，以及 Kubernetes 如何才能最好地服务它们。新成立的 [Serving Working Group](https://github.com/kubernetes/community/tree/master/wg-serving) 就是社区组织起来应对这类负载需求的一个例子。未来几年，很可能看到 Kubernetes 在管理各类硬件的能力上有所改进，在管理跨硬件分块运行的大批量式工作负载的调度能力上也有所改进。

Kubernetes 周边的生态会继续成长与演进。未来，那些维持项目可持续性的举措——比如 in-tree 厂商代码的迁移和镜像仓库的更换——会变得愈发重要。

Kubernetes 的下一个十年将由它的用户和生态引导，但最重要的，是由为它做贡献的人引导。社区依然欢迎新的贡献者。你可以在我们的新贡献者课程 <https://k8s.dev/docs/onboarding> 中找到更多关于如何贡献的信息。

我们期待与你一起构建 Kubernetes 的未来！

---

## 总结

- **十年最硬的数字不是功能数，而是协作规模**：88,474 名贡献者、4,228,347 次贡献、311,787 个 PR，这才是一个基础设施项目能持续演进的底层条件。
- **可扩展性是被三次「接口化」兑现的**：CRI 换掉运行时的绑定、CSI 换掉存储插件的绑定、CNI 换掉网络实现的绑定，最后用 CRD 把扩展权交给生态。
- **两次「减法」比加法更能说明成熟**：移除 in-tree 云厂商代码（150 万行、约 40% 体积）与迁移镜像仓库，都是为了摆脱单一厂商依赖、降低项目的长期成本。
- **破坏性变更的沟通成本被反复验证**：1.22 移除 beta API、1.24 移除 Dockershim 都造成了用户困惑，项目随后专门改进了贡献者沟通机制。
- **发布节奏从 4 次/年降到 3 次/年**，支持窗口延长到 1 年，说明项目的重心已从「快」转向「稳」。
- **下一个十年的关键词是 AI/ML 与批处理调度**：Serving Working Group 的成立，以及硬件管理与大批量负载调度的改进方向，都指向这一点。
