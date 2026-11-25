# KubeCon + CloudNativeCon 北美 2024 第二天：主题演讲、发布公告与更多内容

> 原文标题：KubeCon + CloudNativeCon North America 2024 Day 2: keynotes, announcements and more
> 原文链接：https://www.cncf.io/blog/2024/11/14/kubecon-cloudnativecon-north-america-2024-day-2-keynotes-announcements-and-more/
> 发布日期：2024-11-14

---

## 核心要点

- 大会第二天有近 **9,200 名**参会者到场，当天主题是**安全**。
- CNCF 宣布重新启动 **Tech Radar**（技术雷达，2021 年曾发布过一版），并推出 [Reference Architectures](https://architecture.cncf.io) 参考架构站点。
- Bloomberg 与 Tetrate 合作的 **Envoy AI Gateway** 首次亮相，针对 LLM 的三个痛点：不同厂商的访问模式与凭据管理方式不同、按服务区分的模型需求各异。
- **Adobe** 拿下年度**顶级终端用户奖**第一名，在 46 个项目中贡献超过 **5,160 次**；Capital One 第二，部署频率提升**两个数量级**、AWS 成本相比非 Kubernetes 方案降低 **4 倍**；Reddit 第三。
- **Tim Hockin** 获得史上第一个**终身成就奖**，同时也在「Lift and Shift」新奖项的获奖名单中。
- 当天发布 4 项公告：技术雷达与参考架构、Adobe 获顶级终端用户奖、2024 社区奖获奖名单、Argo 纪录片。

## 导读

这是 KubeCon 北美 2024 第二天的现场速记，主线是安全。上午的主题演讲里，CNCF 讲了技术雷达与参考架构这两件「补生态缺口」的基础设施，Bloomberg 演示了把 AI 网关能力做进 Envoy 的新项目，NYU 与 Purdue 的研究者则论证了「安全不是观众运动」——不必须是专家才能贡献。下午的奖项环节给出了三个终端用户标杆的具体数字，以及社区奖与两个新设奖项的完整名单。适合想补齐当天议程、或需要一份获奖名单索引的读者。

---

KubeCon 第二天，近 9,200 名参会者借大会、逛 Sponsor Showcase、做交流的机会，把注意力集中到了当天的主题——安全。现场气氛高涨，学习和分享的热情是真实的。

以下是这一天的掠影。

## 主题演讲

### 来自终端用户 TAB 的进展汇报

生态负责人 Taylor Dolezal 用一个问题开场：「你在这个生态里的第一座山是什么？」他自己的第一座山是 Kubernetes！他宣布 [CNCF 的技术雷达（Tech Radar）](https://www.cncf.io/reports/cncf-technology-landscape-radar/)回归（这里是 2021 年 [Tech Radar](https://radar.cncf.io/2021-09-devsecops) 的样子），随后介绍了终端用户技术咨询委员会（End User TAB）。[End User TAB](https://www.cncf.io/people/end-user-technical-advisory-board/) 自称「终端用户的声音」，他们分享了 2024 年的成果，包括发布多份[参考架构](https://architecture.cncf.io)、与 [LFX Insights](https://lfx.linuxfoundation.org/) 集成、成功的反馈试点项目，以及终端用户参与度的提升。

> 💡 **译注**：为什么 CNCF 要同时推「技术雷达」和「参考架构」？这两件事解决的是同一类问题的两端。技术雷达回答「这个领域现在有哪些选项、哪些该采纳、哪些该暂缓」，参考架构回答「选定之后具体怎么拼起来才能上线」。CNCF 生态项目数量已超过 200 个，新团队最大的困难不是缺工具，而是缺少「怎么组合」的公共答案——这两件产物就是把社区经验固化成可引用的基线，减少每个组织从零摸索的成本。

### 认识 Envoy AI Gateway

Bloomberg 高级软件工程师 Alexa Griffith 首次公开了一个新的 AI Gateway，它基于 Envoy——这是 Bloomberg 与 Tetrate 工程师之间的一项[协作开源工作](https://www.cncf.io/blog/2024/10/18/open-collaboration-to-bring-ai-gateway-features-to-the-envoy-community/)。这项工作旨在解决 LLM 常见的三个主要痛点：不同的 LLM 提供方需要不同的访问模式、用不同的方式管理凭据，而按服务区分的模型各有不同需求。

### 终端用户奖！

KubeCon + CloudNativeCon 是表彰终端用户会员的时刻，社区根据贡献与成就投票选出他们心中的顶级终端用户会员。Taylor Dolezal 公布了今年排名前三的获奖者。

第三名：**Reddit**

Reddit 支撑数百万日活用户、每月处理数十亿次页面浏览，在其混合云基础设施上展示了出色的 CNCF 技术落地实践，同时积极回馈核心项目，并通过云原生社区的导师计划与奖学金来促进多样性。

第二名：**Capital One**

作为第一家全面迁云的美国大型银行，Capital One 借助 CNCF 项目重塑了其金融服务基础设施，向生态贡献了被广泛采用的 Cloud Custodian，并取得了亮眼的指标：部署频率提升**两个数量级**，AWS 支出相比非 Kubernetes 方案降低 **4 倍**。

第一名：**Adobe**

Adobe 通过广泛采用 CNCF 项目，改造了支撑 Creative Cloud、Document Cloud 与 Experience Cloud 的庞大云基础设施；它在 **46 个**不同项目中贡献超过 **5,160 次**，并在 Kubernetes 实施与开发者体验工具方面展现了突出的技术领导力——这些工具支撑着全球数百万人使用的创意产品。

### CNCF 社区奖！

Chris Aniszczyk 颁发了社区奖。

顶级 committer/maintainer 是 **Joe Stringer**。

顶级文档贡献者是 **Qiming Teng** 与 **Haifeng (Michael) Yao**。

Taggie 奖颁给 **Nancy Chauhan**。

「Chop Wood Carry Water」（砍柴挑水）奖——设立目的是表彰项目里所有发生在幕后的工作——颁给 **Stefan Schimanski**、**Ali Ok**、**James Spurin**、**Priyanka Saggu**、**Sandeep Kanabar** 与 **William Rizzo**。

今年还新增了两个奖项，其中包括针对 Kubernetes 相关工作的「Lift and Shift」奖。获奖者是 **Tim Hockin**、**Aaron Crickenberger**、**Ben Elder**、**Amaud Meukam**、**Davanum Srinivas**、**Mahamed Ali**、**Ricky Sadowski**、**Hichelle Shepardson**、**Koray Oksay**、**Patryk Przekwas**、**Marko Mudrinic**、**Justin Santa Barbara**、**Cole Wagner**、**Caleb Woodbine**、**Hippie Hacker** 与 **Linus Arver**。

而史上第一个**终身成就奖**颁给了 **Tim Hockin**！

### 别再做把头埋进沙子的软件鸵鸟！

在 Broadcom 首席软件工程师 Nikhita Raghunath 看来，Kubernetes 已经稳定到「有点无聊」。这当然是好事，意味着 Kubernetes 无处不在；但这也意味着攻击者不会放着不管，他们只会变得更狡猾。所以 Raghunath 说：「如果你认为云原生已经把该颠覆的都颠覆完了，那就系好安全带吧，因为事情才正要变得狂野。」

Raghunath 解释说，从真正把 SBOM **用起来**，到 AI 物料清单（AI bill of materials）与量子计算，安全必须被构建进每一层，我们才能真正颠覆云原生。

### 开源安全不是观众运动

与常规认知相反，任何人都可以为安全做贡献，即便你不是专家、也没有博士学位。这是 NYU 的 Justin Cappos 与 Purdue University 的 Santiago Torres-Arias 的结论——他们长期研究网络安全，并相信参与的人越多越好。因此，对想进一步了解安全的人，他们给出了若干建议：上课、动手实践、加入一个安全项目，或者找到一个专注安全的团队。他们推荐的去处包括 CNCF 的 [TAG Security Group](https://tag-security.cncf.io/) 与 Linux Foundation 的 [OpenSSF](https://openssf.org/)。

## CNCF 公告

- [CNCF 推出技术全景雷达与参考架构，以弥补云原生生态中的空白](https://www.cncf.io/announcements/2024/11/14/cncf-launches-technology-landscape-radar-reference-architectures-to-address-gaps-in-cloud-native-ecosystem/)
- [CNCF 向 Adobe 颁发顶级终端用户奖](https://www.cncf.io/announcements/2024/11/14/cncf-presents-top-end-user-award-to-adobe/)
- [云原生计算基金会公布 2024 年社区奖获奖者](https://www.cncf.io/announcements/2024/11/14/cloud-native-computing-foundation-announces-the-2024-community-awards-winners/)
- [走进 Argo：一部关于「用自动化简化 Kubernetes 部署」的纪录片](https://www.cncf.io/blog/2024/11/14/inside-argo-a-new-documentary-on-the-tool-simplifying-kubernetes-deployments-through-automation)

关于 KubeCon，可以阅读 [Day 0](https://www.cncf.io/blog/2024/11/12/kubecon-cloudnativecon-north-america-2024-day-0-co-located-events/) 与 [Day 1](https://www.cncf.io/blog/2024/11/13/kubecon-cloudnativecon-north-america-2024-day-one-keynotes-sessions-announcements-and-more/) 的报道。

---

## 总结

- **第二天的关键词是安全，但落点很具体**：SBOM 的「真正使用」、AI 物料清单、量子计算准备，三个方向都不是口号，而是可交付的工程清单。
- **CNCF 在补「公共答案」的缺口**：技术雷达解决「选什么」，参考架构解决「怎么拼」，加上与 LFX Insights 的集成，思路是把社区经验变成可引用、可度量的基线。
- **AI 网关正在被吸收进既有数据平面**：Envoy AI Gateway 不是另起一套代理，而是在 Envoy 上补齐 LLM 提供方的访问模式与凭据管理，这对已有 Envoy / 服务网格投入的组织成本最低。
- **终端用户奖的数字比名次更值得看**：Adobe 的 46 个项目 5,160 次贡献、Capital One 的部署频率两个数量级与 4 倍成本优势，说明「CNCF 项目用得多」和「工程效率真的变好」可以同时成立。
- **新人也能进入安全领域**：TAG Security 与 OpenSSF 的低门槛路径，与「安全不是观众运动」的主张一致——生态的安全水位取决于参与人数，而不是少数专家的产出。
