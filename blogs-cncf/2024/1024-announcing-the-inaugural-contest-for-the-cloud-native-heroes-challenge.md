# Cloud Native Heroes Challenge 首届竞赛启动：3,000 美元征集可无效化专利的在先技术

> 原文标题：Announcing the inaugural contest for the Cloud Native Heroes Challenge
> 原文链接：https://www.cncf.io/blog/2024/11/13/announcing-the-inaugural-contest-for-the-cloud-native-heroes-challenge/
> 发布日期：2024-11-13

---

## 核心要点

- CNCF 的 [Cloud Native Heroes Challenge](http://cncf.io/heroes) 启动首届竞赛，征集可用于无效化 **US-11695823-B1 第 1 项权利要求**的在先技术；该专利正被专利蟑螂 Edge Networking Systems LLC 用来起诉 Kubernetes 采用者。
- 所有提交符合竞赛规则的有效材料的参与者，都可获得一件「Cloud Native Hero」T 恤，可在任意一场未来的 KubeCon + CloudNativeCon 现场领取；最终获胜者另获 **3,000 美元**现金奖励。
- 时间红线是 **2013 年 6 月 13 日**（该专利的优先权日）：材料必须证明相关技术在此时点之前已公开存在。
- 可接受的证据包括开源文档与 release notes、文章与书籍、技术会议演讲录像、产品手册、标准与规范文档，以及优先权日更早的其他专利。
- 已列入竞赛页面「known references」标签页的材料**不能**再次提交；重复提交不计入竞赛。

## 导读

这是 CNCF 与 Unified Patents 合作的「众包在先技术」项目的第一次实战：与其在法庭上花几年时间、几百万美元去无效一项专利，不如让写过文档、做过演讲、发过 release notes 的工程师把当年的证据翻出来。文章把规则讲得很具体——挑战哪项权利要求、优先权日是哪天、哪些材料算数、哪些已被排除——因为这场竞赛的胜负几乎完全取决于材料的「时间戳」与「公开性」。对读者来说，即使不参赛，这篇文章也解释了为什么云原生社区需要关心专利制度，以及一份被随手写下的设计文档在十年后可能值多少钱。

---

我们非常高兴地公布 [Cloud Native Heroes Challenge 项目](http://cncf.io/heroes)首届竞赛的细节。这是一系列众包式的「在先技术」（prior art）竞赛：云原生开发者只要帮助我们击退专利蟑螂（patent troll），就能获得周边礼品与奖金。此前我们已经[发布过项目公告](https://www.cncf.io/blog/2024/11/12/announcing-the-cloud-native-heroes-challenge/)。

**周边与奖品**

所有提交符合竞赛规则材料的参与者，都会获得一件免费的「Cloud Native Hero」T 恤，可在任意一场未来的 KubeCon + CloudNativeCon 现场领取。提交获胜材料的参与者还将额外获得 3,000 美元现金奖励。

**首届竞赛挑战的专利**

在首届竞赛中，我们要寻找的是可用于无效化美国专利 [US-11695823-B1](https://portal.unifiedpatents.com/patents/patent/US-11695823-B1) 第 1 项权利要求的信息。该专利已被专利蟑螂 Edge Networking Systems LLC 用来起诉 Kubernetes 的使用者。

该专利的相关原文如下：

|  |
| --- |
| 1. 一种系统，包括：可编程网络设备，适配为承载多个网络设备应用；可编程云设备，适配为承载多个云应用，其中所述多个网络设备应用与所述多个云应用彼此安全通信，以构成分布式应用；并且其中所述多个网络设备应用与所述多个云应用构成统一能力，使多个上层应用编程接口（API）能够独立于网络设备硬件与云设备硬件，对所述多个网络设备应用与所述多个云应用进行编程。 |

如果你知道任何公开可得、且能证明上述发明所涉技术在 **2013 年 6 月 13 日之前**（该专利的优先权日）就已存在的材料（[竞赛信息页](https://patroll.unifiedpatents.com/contests/s3vQkRdTC6coNkjyx)的「known references」标签页里已列出的材料除外），请作为「在先技术」提交到本次竞赛。

「在先技术」是一个法律术语，指在专利申请之前就已存在的技术知识。如果在先技术能证明被主张的发明在提交申请时已经存在、并不「新颖」，就可以用来无效化或削弱专利蟑螂的专利。

> 💡 **译注**：专利蟑螂的商业模式并不依赖技术实力，而是依赖「诉讼成本不对称」——它们挑一些表述宽泛、看起来覆盖了通用做法的专利，然后向大量采用者发函索要授权费。应诉方要在法庭上论证「这项发明显然不是新的」，就必须拿出**时间早于优先权日、且公开可查**的书面证据；口头回忆、内部邮件、没有被公开的代码都不算。而最了解「当年到底谁先这么干」的，恰恰是写文档、做演讲、发 release notes 的那批工程师。这就是众包在先技术的逻辑：把分散在社区记忆里的证据，变成法律上可用的弹药。

可以提交的在先技术示例包括：

- 开源文档，包括 release notes
- 文章、书籍及其他出版物
- 技术会议演讲的录像
- 产品手册或产品说明
- 标准与规范文档
- 任何其他在 2013 年 6 月 13 日之前就已存在的公开文档（英文）
- 优先权日早于 2013 年 6 月 13 日的其他专利

但请注意：[竞赛信息页](https://patroll.unifiedpatents.com/contests/s3vQkRdTC6coNkjyx)「known references」标签页中已列出的材料不符合条件，不能在本届竞赛中提交。

**参与方式**

更多信息以及提交竞赛的逐步说明，请参阅[参与指引](http://cncf.io/heroes/participation-instructions)与[竞赛项目主页](http://cncf.io/heroes)。

关于本届竞赛的更多信息，可在 Unified Patents 的[竞赛门户](https://patroll.unifiedpatents.com/contests)上查看本届的[竞赛页面](https://patroll.unifiedpatents.com/contests/s3vQkRdTC6coNkjyx)。

**有疑问？需要帮助？**

如果你有问题，或希望预约一次一对一辅导（由竞赛团队成员带你走一遍准备与提交在先技术的流程），请在 CNCF Slack 的 [#heroes-challenge](https://cloud-native.slack.com/archives/C07UZJRHZPY) 频道给我们留言。

**关于 Cloud Native Heroes Challenge 的联合主办方**

CNCF 与 [Unified Patents](https://www.unifiedpatents.com/) 联合主办本项目。Unified Patents 自 2019 年起就是 Linux Foundation 在威慑专利蟑螂方面的合作伙伴，也是***唯一***一家采用社区驱动的主动策略来威慑专利蟑螂的组织。

**其他相关文章**

- [Announcing the Cloud Native Heroes Challenge](https://www.cncf.io/blog/2024/11/12/announcing-the-cloud-native-heroes-challenge/)
- [CNCF Partners with Unified Patents on a Community-Driven Approach to Safeguard Open Source from Patent Trolls](https://www.cncf.io/blog/2024/09/16/cncf-and-the-linux-foundation-partner-with-unified-patents-on-a-community-driven-approach-to-safeguard-open-source-innovation-from-patent-trolls/)

---

## 总结

- **这次要打的是一个具体目标**，不是泛泛的「反专利蟑螂」口号：US-11695823-B1 第 1 项权利要求、优先权日 2013-06-13，边界清晰到可以直接判断某份材料是否可用。
- **证据的门槛是「公开」加「够早」**：未公开的内部实现、事后回忆、2024 年才补写的博客都不行；release notes、会议录像、标准文档这类带日期的一手材料才是硬通货。
- **排除清单要先看**：known references 里已列出的材料再提交一次是无效劳动，先核对再动笔能省掉大量时间。
- **参与成本低、激励明确**：合规提交即有 T 恤，胜出 3,000 美元，对顺手翻旧文档的开发者来说是一笔性价比很高的投稿。
- **它也在给社区做示范**：一场竞赛能无效化一项专利，被威慑的是一批同类主张者——这正是「社区驱动防御」比逐案应诉更划算的地方。
