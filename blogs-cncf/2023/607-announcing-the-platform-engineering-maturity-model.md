# 平台工程成熟度模型正式发布

> 原文标题：Announcing the Platform Engineering maturity model
> 原文链接：https://www.cncf.io/blog/2023/11/20/announcing-the-platform-engineering-maturity-model/
> 发布日期：2023-11-20
> 原文作者：Abby Bangser、Josh Gavant

---

## 核心要点

- **CNCF Platforms Working Group 发布平台工程成熟度模型 v1.0**，是同年 4 月《平台白皮书》的落地版本，提供 PDF 与网页两种获取方式。
- **模型结构：5 个方面 × 4 个成熟度等级**，分别回答「钱和人怎么投」「用户为什么用」「用户怎么用」「平台怎么建怎么维护」「反馈怎么收」。
- **四个等级依次为 Provisional、Operational、Scalable、Optimizing**，从临时性、自愿投入的「救火队」，走向按产品运营、再到生态化赋能。
- **近 50 位贡献者参与**，覆盖小公司与大企业、快节奏与强监管行业，每个模型条目都配了真实场景，而非只打勾。
- **不要盲目追最高等级**：每升一级都意味着更高的资金与人力投入，成本高昂甚至可能有害；正确用法是定位现状与目标，把投入投向收益最大的方面。

## 导读

2023 年 4 月的《平台白皮书》回答了「内部平台是什么、为什么值得做」，却把「那然后呢」留成了空白。这份成熟度模型就是来补这个空白的：它把平台工程拆成 5 个可以独立评估的方面，每个方面给出 4 级递进特征，再用大量真实场景让读者能在模型里「认出自己」。文章强调的重点不是打分，而是方向——认清当前状态、找到相邻等级的机会、按收益排序投入。对正在建设或治理内部平台的组织，这是一份可以直接拿来做自评和路线对齐的参考框架。

---

CNCF Platforms Working Group（WG）很高兴发布平台工程成熟度模型的第一个版本。它把今年 4 月广受好评的白皮书做了更具体的应用。

现在就可以下载 [PDF](https://github.com/cncf/tag-app-delivery/raw/main/platforms-maturity-model/v1/assets/platform-eng-maturity-model-v1.0.pdf)，或在我们[网站](https://tag-app-delivery.cncf.io/whitepapers/platform-eng-maturity-model/)上查看。

我们要感谢近 50 位贡献者投入时间与想法，让这个模型既反映了小公司的状况，也反映了大企业的状况，既覆盖快速变化的行业，也覆盖高度受监管的行业；他们全部列在下面。

2023 年 4 月发布的[平台白皮书](https://tag-app-delivery.cncf.io/whitepapers/platforms/)一直定位于提供关于平台「是什么、为什么」的高管摘要。那份白皮书成功地为许多组织定义了北极星，但留下了「如何推进」的问题。这份新模型把平台工程呈现为一种实践：通过投资于构建平台及其能力的各个环节——人、流程、策略与技术——把内部平台作为产品提供出来，进而驱动业务成果。

> 附：模型文档中 5 个方面的原名是 Investment（投资）、Adoption（采用）、Interfaces（接口）、Operations（运营）、Measurement（度量），4 个等级依次为 Provisional、Operational、Scalable、Optimizing。

> 💡 **译注**：为什么需要一份「成熟度模型」而不是又一份白皮书？因为「平台是什么」是定义问题，「平台做到哪一步了」是决策问题，两者的受众不同。定义问题可以靠一份文档讲清楚；决策问题必须能被拆成可逐项评估的维度，否则讨论会退化成「我们的平台好不好」这种无法收敛的判断。把 5 个方面拆开独立评估，好处是能定位到具体短板——很可能你的「投资」已经到了第 3 级，而「度量」还停在第 1 级，这种不匹配本身就是最有价值的发现。

虽然它被呈现为一个包含 5 个方面、4 个成熟度等级的统一模型，但配套文档远远超出了成熟度模型常被联想到的那种非黑即白的打勾练习。

每个方面以及方面内每个等级都有清晰的解释，每个模型条目也都配有特征描述与场景。这些细节来自工作组不同成员的经验，让读者有机会把真实世界的应用与每一次进阶背后的理论对照起来看。此外，我们希望用**你的**故事来为这个模型增色，欢迎把愿意分享的案例加进来。要提交新案例，请[开一个 issue](https://github.com/cncf/tag-app-delivery/issues/new?assignees=&labels=&projects=&template=platform-maturity-model-example.md) 讲述你的故事。

作为读者，我们希望你记住：盲目追求任何模型的最高成熟度等级，不仅代价高昂，有时甚至有害。相反，我们希望你能用这个模型识别自己当前的特征与期望的特征，从而把投入对准最能获益的地方。

最后，我们想借这个机会重新介绍这个工作组：它是一个友好的社区，成员包括在建平台的公司、做平台咨询的公司，以及为平台构建者造工具的公司。我们手头有若干令人兴奋的计划正在推进，非常希望看到你参与进来，包括每两周一次的平台建设故事分享会，以及一份关于「平台即产品」的深度文档。更多信息请见我们的[网站](https://appdelivery.cncf.io/)，或加入 [CNCF slack](https://slack.cncf.io/) 中的 #wg-platforms 频道。

## 感谢我们的贡献者！

在这个里程碑时刻，我们要感谢所有评审者的贡献与反馈：

- Abby Bangser（项目负责人）
- Abby Kearns
- Abdur Rahman Mungul
- Adam Gardner
- Adrian Cockroft
- Antoine Bermon
- Areti Panou
- Asare Nikansah
- Asare Nkansah
- Atulpriya Sharma
- Blake Romano
- Bob Hong
- Bruno Dias
- Colin Griffin
- Colin Humphreys
- Daniel Bryant
- David Sandilands
- Edward (Ted) Newman
- Jennifer Riggins
- John Dietz
- John Gardner
- Josh Gavant
- Karena Angell
- Kief Morris
- Kirstin Slevin
- Luca Acquaviva
- Manuel Pais
- Marsh Gardiner
- Matt Menzenski
- Michael Coté
- Michael Kestigian
- Nadav Cohen
- Nicki Watt
- Niklas Beinghaus
- Paula Kennedy
- Puja Abbassi
- Puneet Kandhari
- Ram Iyengar
- Ramanujan Iyengar
- Rick Osowski
- Roberth Strand
- Rogerio Angeliski
- Saim Safdar
- Sam Newman
- Simon Forster
- Tsahi Duek
- Victor Lu
- Vijay Chintha
- Viktor “Bika” Nagy
- Vishal Biyani

## 资源

Slack：<https://cloud-native.slack.com/archives/C020RHD43BP>

邮件列表：<https://lists.cncf.io/g/cncf-tag-app-delivery>

---

## 总结

- **这是一次「从定义到度量」的补位**：4 月白皮书给出北极星，11 月的模型给出刻度；前者用于对齐认知，后者用于排优先级，两者要配套使用。
- **5 个方面可以独立评估**：投资、采用、接口、运营、度量各自的等级并不需要同步，交叉的不匹配往往比单一方面的低分更值得关注。
- **升级不是目标，投入产出比才是**：每升一级都要更多预算与人力，作者明确说盲目冲顶「有时甚至有害」——这句话是该模型与多数成熟度评估最大的区别。
- **场景比等级更有用**：每个条目都配了真实组织的做法，读者应当先找与自己最像的场景，再回头看它落在哪一级，而不是反过来先给自己贴标签。
- **模型本身是开放的**：工作组仍在征集案例与「平台即产品」方向的深度文档，说明 v1.0 是起点而非定稿。
