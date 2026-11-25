# CNCF 推出行为准则事件处理新机制，以守护社区文化与价值观

> 原文标题：CNCF launches a new system for resolving Code of Conduct incidents to support community culture and values
> 原文链接：https://www.cncf.io/blog/2023/09/06/cncf-launches-a-new-system-for-resolving-code-of-conduct-incidents-to-support-community-culture-and-values/
> 发布日期：2023-09-06
> 原文作者：CNCF 行为准则工作组联合主席（Co-Chairs of the CNCF Code of Conduct Working Groups）

---

## 核心要点

- 新机制下，社区中的**大多数**行为准则（CoC）事件改由「选举产生的社区成员 + 基金会员工」共同组成的 CNCF Code of Conduct Committee 处理，不再只依赖基金会员工或项目级机构。
- 边界被明确划定：项目自建的响应团队继续处理完全发生在该项目内部的事件，基金会员工继续处理发生在活动（event）现场的事件。
- 新增**利益冲突回避与替补（alternates）规则**：委员会成员若与某起事件存在利益冲突，须退出该事件的决策，由替补成员接手。
- 允许把事件受理、冲突解决建议与调查工作**委托给独立第三方专业服务商**，既压缩志愿委员的时间投入，也让高风险事件由无利益关联的专业人士处理。
- 配套出台 **Jurisdiction Policy**，把「谁处理哪类事件」写成成文规则；并规定在出现特定风险因素时聘请法律顾问介入的流程。
- 整套机制由一份委员会章程（Charter）、CoC 修订、事件处理程序（Incident Resolution Procedures）与管辖权政策四份文件共同定义，全部公开在 GitHub 上。

## 导读

开源社区的 CoC 处理长期卡在一个两难里：全部交给基金会员工，社区没有参与感、裁决也缺少本地上下文；全部交给项目自决，又容易出现标准不一、无人兜底。CNCF 用大约一年时间把这两端接了起来——先成立工作组，再用临时委员会过渡，最后落地一套「社区代表 + 基金会监督 + 专业支持」的常设机制。这篇文章就是这套机制的发布说明：它讲清了事件分流的边界，也讲了几个容易被忽略的制度细节，比如利益冲突时怎么换人、什么情况下请外部机构甚至律师。读完之后，你会知道在这个社区里遇到问题时，该找谁、按什么程序走。

---

我们很高兴地宣布一套新的社区行为准则（Code of Conduct，CoC）事件处理机制，它的目标是增进信任，并培育一种包容、友善与尊重的文化。大约一年前，[CNCF 行为准则工作组](https://www.cncf.io/blog/2022/10/13/the-cncf-code-of-conduct-working-group-has-launched/)（CNCF Code of Conduct Working Group）成立。我们试图让 CNCF 的 CoC 实践现代化，让它更贴近开源的精神与文化，并通过修复式（restorative）的解决实践，为学习与改进社区参与方式创造机会。经过数月的社区协作与共同努力，我们做出了一套新机制，它把社区代表性、基金会监督与专业支持三方面的好处结合在了一起。

直到去年，我们社区里的 CoC 事件都只由基金会员工或项目级的行为准则机构处理。2022 年 6 月，[临时行为准则委员会](https://www.cncf.io/blog/2022/06/23/cncfs-interim-cncf-code-of-conduct-committee-has-launched/)（Interim Code of Conduct Committee）成立，在过渡期内负责处理 CoC 事件；同一时间，工作组正在制定一套更长期的机制，交由理事会（Governing Board）与 TOC 审议批准。

在新机制下，社区中的大多数事件将由一个 CNCF 行为准则委员会处理，其成员既有选举产生的社区成员，也有基金会员工。对于已经拥有自己的行为准则响应团队的项目，完全发生在该项目内部的事件仍由这些团队解决；发生在活动（event）现场的事件，仍由基金会员工解决。

新机制的一些独特之处包括：

- 一套**替补（alternates）政策**：当委员会的正式成员存在利益冲突、必须回避某起事件的决策时，用这套规则把替补成员引入进来。
- 可以把事件受理、冲突解决建议以及调查工作**委托给独立的专业服务商**，从而把委员会成员的时间投入降到最低，并确保高风险事件由公正、有经验的专业人士处理。
- **管辖权规则（jurisdictional rules）**：依据 [CNCF 价值观](https://github.com/cncf/foundation/blob/main/charter.md#3-values)与 [TOC 原则](https://github.com/cncf/toc/blob/main/PRINCIPLES.md)，在 CNCF 内部各项目的领导层、CNCF 行为准则委员会与基金会员工之间划分事件处理责任。
- 当存在某些特定风险因素时，**聘请法律顾问**提供支持的流程。

新机制的细节写在以下政策、程序与文档中：

- 一份新的 [CNCF 行为准则委员会章程](https://github.com/cncf/foundation/blob/main/code-of-conduct/coc-committee-charter.md)（CNCF Code of Conduct Committee Charter）
- 对 [CNCF 行为准则](https://github.com/cncf/foundation/blob/main/code-of-conduct.md)的[若干改进](https://github.com/cncf/foundation/commit/fa32fb04c84ae8b1026e6e6e202d384d6be27b31)
- 详细的事件处理程序（[Incident Resolution Procedures](https://github.com/cncf/foundation/blob/main/code-of-conduct/coc-incident-resolution-procedures.md)）
- 一份[管辖权政策](https://github.com/cncf/foundation/blob/main/code-of-conduct/coc-committee-jurisdiction-policy.md)（Jurisdiction Policy），说明哪些事件由 Linux Foundation 的活动团队解决、哪些由项目级响应者解决、哪些由 CNCF 行为准则委员会解决

> 💡 **译注**：为什么这套机制反复强调「修复式」而不用「处罚」的思路？因为开源协作的前提是**当事人还得继续在同一个社区里工作**。一次公开的惩戒可能终结一段贡献关系，而修复式程序关注的是「伤害如何被承认、关系如何被修补、后续行为如何被约束」。也正因为如此，调查环节才会被允许外包给第三方：志愿委员往往与被调查者同处一个项目、一个 Slack、一场会议，让他们既当邻居又当裁判，比请外部专业人士更容易产生偏见，也更消耗人。

我们感谢每一位提供反馈与意见的人——无论是在 KubeCon + CloudNativeCon 的线下场次上出现、在我们工作组的 GitHub 仓库里留言，还是与我们一对一交流。大家分享的多元视角与观点极大提升了最终成果。我们为社区能够凝聚起来、共同设计出这样一套机制而感到自豪：它增强了信任与问责，也支持我们维护一个相互尊重、彼此欢迎的环境，让大家能继续协作、推进云原生技术的发展。

---

## 总结

- **分工替代了单一裁决**：大多数事件归 CNCF 行为准则委员会，项目内部事件归项目响应团队，活动现场事件归基金会员工，三者由 Jurisdiction Policy 显式划界，减少了「该找谁」的模糊地带。
- **代表性来自选举**：委员会同时包含选举产生的社区成员与基金会员工，这是把「社区自治」与「基金会兜底」缝在一起的关键设计，也是与临时委员会阶段最大的差别。
- **制度化的回避机制**：alternates 政策解决的是开源治理里一个常见痛点——评审者往往就是当事人的同事或朋友，没有替补规则，利益冲突只能靠自觉。
- **成本被显式考虑**：允许把受理与调查外包给专业服务商，承认了志愿者的时间有限这一现实，而不是假设委员会成员可以无限投入。
- **透明度靠文档兑现**：章程、CoC 修订、处理程序、管辖权政策四份文件都放在 GitHub 上，这比任何一篇公告都更能约束执行。
- 一句话概括：这套机制的重点不是「更严厉」，而是**让每一起事件都能被正确地路由、被无利益冲突的人处理、并留下可审计的记录**。
