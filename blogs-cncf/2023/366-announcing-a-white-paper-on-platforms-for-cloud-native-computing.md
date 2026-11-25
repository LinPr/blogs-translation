# 发布《云原生计算平台》白皮书

> 原文标题：Announcing a white paper on Platforms for Cloud Native Computing
> 原文链接：https://www.cncf.io/blog/2023/04/11/announcing-a-white-paper-on-platforms-for-cloud-native-computing/
> 发布日期：2023-04-11
> 原文作者：Josh Gavant、Abby Bangser

---

## 核心要点

- CNCF **平台工作组（Platforms WG）**发布了首版平台白皮书，给出云原生平台的定义、价值与建设方法，可下载 [PDF](https://github.com/cncf/tag-app-delivery/raw/main/platforms-whitepaper/v1/assets/platforms-def-v1.0.pdf) 或在[官网](https://appdelivery.cncf.io/whitepapers/platforms)在线阅读。
- 白皮书的核心论点是：平台让组织真正兑现云的承诺——通过快速集成基础设施与应用组件，加速应用和服务交付。
- 平台被定位为**企业 IT 演进中的一环**，其职责是以一致的方式提供核心能力，从而在全组织范围内实现 DevOps 式的效率与自治。
- 文档面向两类读者：组织决策者，以及即将动手建平台的工程师；内容涵盖价值、要解决的问题、如何度量成功、需要哪些属性与能力。
- 工作组下一步的方向已经明确：把产品思维引入平台团队、推行标准治理策略，并为 secrets management、制品存储、Web 门户、API 框架等能力寻求约定。
- 本版不是最后一版——后续迭代靠社区调研与平台实践故事来驱动。

## 导读

平台工程如今是云原生最热的话题之一，但也最容易被讲成厂商产品清单。这份白皮书的定位正好相反：它先回答「平台为什么存在」——因为云的承诺需要有人把它组装成可用能力，再回答「怎么算成功」和「需要哪些能力」。文章本身是一条发布通告，篇幅很短，但把白皮书的骨架和方法论交代清楚了：价值、问题、度量、属性、能力，五项。真正值得带走的是它对平台团队的定义方式——不是运维团队的改名，而是以产品方式向应用团队交付能力的团队。

---

CNCF 平台工作组（Platforms WG）很高兴宣布首版白皮书发布，为云原生计算的平台提供关于其本质与收益的指引和澄清。你可以立即下载 [PDF](https://github.com/cncf/tag-app-delivery/raw/main/platforms-whitepaper/v1/assets/platforms-def-v1.0.pdf)，或在[我们的网站](https://appdelivery.cncf.io/whitepapers/platforms)上阅读。

感谢下列众多贡献者持续投入的见解与输入！

我们编写这份文档，是因为我们认识到：平台能让组织真正兑现云计算的承诺。平台通过让基础设施组件与应用组件快速集成，加速应用和服务的交付。它是企业 IT 持续演进中的一步，以一致的方式提供核心能力，从而在组织范围内实现 DevOps 式的效率与自治。

这份白皮书的目标是教育与建议——面向组织领导者，以及即将动手建平台的人。它描述了内部平台提供的价值、所解决的问题、跟踪其成功的方法，以及平台所需具备的属性与能力。它也说明了今天的 CNCF 项目如何组合在一起，成为完整平台倡议的基础。最后，它给出了如何让平台团队取得成功的建议、如何度量其进展，以及需要提前准备应对的一些挑战。

WG Platforms 与 TAG App Delivery 正在这一基础之上继续工作，为云应用构建者和 CNCF 项目维护者提供更多指引、降低复杂度。欢迎通过下面的链接加入我们：我们正在扩展对「把产品思维融入平台团队」「推行标准治理策略」这类实践的指引；同时也在为 secrets management、制品存储、Web 门户、API 框架等能力寻求约定——它们都可能是一个完整平台的组成部分。

最后但同样重要：这一版不会是最后一版！请通过填写我们的调研（即将发布）以及在 CNCF 各小组和 meetup 中分享你的平台故事，来影响后续迭代。期待尽快与你交流！

## 感谢我们的贡献者

在达成这个里程碑之际，我们要感谢 CNCF WG Platforms 成员的所有[贡献](https://github.com/cncf/tag-app-delivery/commits/main/platforms-whitepaper)与反馈，尤其感谢以下各位：

- Abby Bangser
- Abhinav Mishra
- Abi Noda
- Alex Chesser
- Brad Bazemore
- Chris Aniszczyk
- Colin Griffin
- Dash Copeland
- Gopal Ramachandran
- Henrik Blixt
- Johannes Kleinlercher
- Josh Gavant
- Justin Abrahms
- Lian Li
- Mark Fussell
- Mauricio Salatino
- Pascal Fenkam
- Raffaele Spazzoli
- Roberth Strand
- Saim Safdar
- Scott Nasello
- Taras Mankovski
- Thomas Vitale
- Viktor Nagy

## 资源

- Slack：<https://cloud-native.slack.com/archives/C020RHD43BP>
- 工作项跟踪：<https://github.com/cncf/tag-app-delivery/issues/new/choose>
- 邮件列表：<https://lists.cncf.io/g/cncf-tag-app-delivery>

> 💡 **译注**：为什么 CNCF 要专门给「平台」出一份白皮书？因为在平台工程出现之前，同样的职责被塞进运维、SRE 或「中间件团队」，结果是各团队各自造轮子、能力无法复用。白皮书把平台重新定义为**以产品方式交付的内部能力**：有用户（应用团队）、有产品经理、有度量指标（onboarding 时间、部署频率、自助率），而不是一张工单队列。这个视角转变才是文档真正的落点——它决定了平台团队是被当成成本中心，还是被当成加速器。

---

## 总结

- 白皮书的骨架是五问：平台有什么价值、解决什么问题、怎么度量成功、需要哪些属性、需要哪些能力。带着这五问去读，比从头翻到尾更有效。
- 「平台是演进中的一环」这句话值得留意：它不是要取代 DevOps 或 SRE，而是把重复的集成工作收敛成一致的能力，让应用团队拿回自治权。
- 度量是这份文档里最容易被忽略、也最实用的一部分——平台的成功要能被跟踪，否则无法证明投入合理。
- 工作组已把下一步方向落到具体能力（secrets management、制品存储、Web 门户、API 框架），说明白皮书不是终点，而是一份仍在生长的路线图。
- 首版文档明确邀请社区参与迭代，因此它更适合被当作讨论的起点，而不是需要照抄的标准。
