# SIG Apps：在 Kubernetes 中构建应用并运营它们

> 原文标题：SIG Apps: build apps for and operate them in Kubernetes
> 原文链接：https://kubernetes.io/blog/2016/08/sig-apps-running-apps-in-kubernetes/
> 发布日期：2016-08-16
> 原文作者：Matt Farina（Hewlett Packard Enterprise）

---

## 核心要点

- SIG Apps 是 Kubernetes 社区里专注「应用怎么被构建、怎么被运营」的特别兴趣小组（SIG），补的是网络、存储、扩缩容之外的那块空白。
- 小组的日常产出是 demo 与调研：KubeFuse、KPM、StackSmith 都在这里演示过，他们还对在 Kubernetes 上运营应用的人做了一轮问卷。
- 调研最硬的数字是 81% 的受访者需要某种形式的自动扩缩容；47% 用内置 Secret 存放敏感信息，而当时这些 Secret 在静态存储时并未加密。
- 受访者抱怨最多的是第三方工具与调试，第三方工具领域「没有明显的赢家」；文档不足是普遍反馈。
- 935 个问题被填写（很多是选答），问卷原始数据公开在 Google Sheets 上，可以自行分析。
- 参与门槛很低：Slack 频道、邮件列表、每周三太平洋时间 9 点的公开例会。

## 导读

这是一篇社区组织的「自我介绍」，发布在 SIG Apps 成立不久之后。它回答的是三个问题：为什么需要一个专门管应用的 SIG、这个小组已经做了什么、以及你想参与该从哪里进门。文中真正有信息量的是那轮问卷结论——自动扩缩容的强需求、Secret 未加密的短板、第三方工具的无序与文档的缺失。读完你能了解 2016 年 Kubernetes 应用运营侧的真实痛点排序，也能判断自己的经验是否值得投进这个小组。

***编者注：**本文由 Kubernetes SIG-Apps 团队撰写，分享他们如何关注在 Kubernetes 中运行应用的开发者与 DevOps 体验。*

Kubernetes 是一个出色的容器化应用管理器。正因如此，[许多](https://kubernetes.io/blog/2016/02/sharethis-kubernetes-in-production)[公司](https://blog.box.com/blog/kubernetes-box-microservices-maximum-velocity/)[已经](http://techblog.yahoo.co.jp/infrastructure/os_n_k8s/)[开始](http://www.nextplatform.com/2015/11/12/inside-ebays-shift-to-kubernetes-and-containers-atop-openstack/)把它们的应用跑在 Kubernetes 上。

Kubernetes 的特别兴趣小组（[SIG](https://github.com/kubernetes/community/blob/master/README.md#special-interest-groups-sig)）大约从 1.0 发布前后就一直支撑着开发者与运维者社区。人们围绕网络、存储、扩缩容以及其他运营领域组织了起来。

随着 Kubernetes 起飞，围绕构建与运营云原生应用的工具、最佳实践和讨论也随之成为需求。为填补这一需求，Kubernetes [SIG Apps](https://github.com/kubernetes/community/tree/master/sig-apps) 应运而生。

SIG Apps 是一个让公司和个人可以：

- 观看并分享为应用运营者而构建的工具 demo
- 了解并讨论应用运营者的需求
- 围绕改善体验的工作组织起来

自 SIG Apps 成立以来，我们看过 [KubeFuse](https://github.com/opencredo/kubefuse)、[KPM](https://github.com/kubespray/kpm) 和 [StackSmith](https://stacksmith.bitnami.com/) 等项目的 demo，也完成了一轮针对在 Kubernetes 中运营应用的人群的问卷。

从问卷结果中我们了解到不少事情，包括：

- 81% 的受访者希望有某种形式的自动扩缩容
- 存放敏感信息时，47% 的受访者使用内置的 secret；而这些 secret 在静态存储时当时并未加密。（如果你想帮忙加上加密，这里有一个 [issue](https://github.com/kubernetes/kubernetes/issues/10439)。）
- 回答最多的问题与第三方工具和调试有关
- 用于管理应用的第三方工具「没有明显的赢家」，做法五花八门
- 普遍的抱怨是缺少有用的文档。（可以到[这里](https://github.com/kubernetes/kubernetes.github.io)帮忙贡献文档。）
- 数据量很大。许多问题都是选答，但所有候选人在全部问题上一共填写了 935 个回答，这一点让我们很意外。如果你想自己看数据，它[在线公开](https://docs.google.com/spreadsheets/d/15SUL7QTpR4Flrp5eJ5TR8A5ZAFwbchfX2QL4MEoJFQ8/edit?usp=sharing)。

> 💡 **译注**：为什么「47% 用内置 Secret、而静态不加密」值得记一笔？Kubernetes 的 Secret 对象只是把内容做了 base64 编码后存进 etcd，2016 年默认**没有**静态加密（encryption at rest），任何能读 etcd 或能 `get secrets` 的人都能直接看到明文。这也是后来 KMS provider 与 EncryptionConfiguration 被引入的原因。问卷里近一半人依赖它，说明当时「用起来方便」压过了「存得安全」。

就应用运营而言，仍有大量问题有待厘清和分享。如果你对运行应用有看法、有让体验更好的工具，或者只是想潜水学习正在发生什么，欢迎加入我们。

- 在 SIG-Apps 的 [Slack 频道](https://kubernetes.slack.com/messages/sig-apps)与我们聊天
- 发邮件到 SIG-Apps [邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-apps)
- 参加我们的公开例会：每周三太平洋时间上午 9 点，[详细说明见此](https://github.com/kubernetes/community/blob/master/sig-apps/README.md#meeting)

- [下载](http://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- 这篇的实际内容是「一份调研摘要 + 一个入伙邀请」，价值不在技术细节，而在于它记录了 2016 年应用运营侧的需求排序：扩缩容第一、工具与调试第二、文档第三。
- 81% 这个数字要放在语境里读：当时 Horizontal Pod Autoscaler 已经存在，但受访者说的「某种形式的自动扩缩容」覆盖面更广，包含集群级扩缩与基于自定义指标的策略，这也是后续几年 SIG Apps 持续投入的方向。
- Secret 未加密的披露是全文最有分量的技术事实，它解释了后来 encryption at rest 与 KMS 集成的必要性；如果你的集群在那之后很久仍用默认配置，这个风险依然成立。
- 「第三方工具没有赢家」的结论后来被推翻了一半：Helm 与 Operator 模式在随后的两年里逐渐收敛成事实标准，而 SIG Apps 正是这些讨论的孵化场。
- 想参与的话，例会时间与频道都在文末；这类小组的门槛是「愿意描述你的真实用例」，而不是先提交代码。
