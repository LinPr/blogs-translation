# 第二届 Cloud Native Heroes Challenge 启动

> 原文标题：Announcing the second Cloud Native Heroes Challenge
> 原文链接：https://www.cncf.io/blog/2025/01/22/announcing-the-second-cloud-native-heroes-challenge/
> 发布日期：2025-01-22

---

## 核心要点

- CNCF 启动第二届 Cloud Native Heroes Challenge，目标是让美国专利 **11,178,104** 的第 1 项权利要求失效。
- 该专利由专利投机方（patent troll）**Croga Innovations** 主张，优先权日为 **2017 年 9 月 26 日**。
- 专利内容被概括为「通过认证与防火墙隔离访问云端服务」，按其宽泛程度可套用到 Kubernetes、containerd、Docker、Flatcar 等几乎所有容器技术。
- 时间线本身构成反证：Kubernetes 诞生于 **2014** 年、Docker 于 **2013** 年、LXC 约在 **2008** 年由 IBM 工程师创建，均早于该专利优先权日。
- 参赛者需提交 **2017-09-26 之前**已公开的现有技术（prior art）证据；已列入「known references」清单的材料无效。
- 奖励包括周边、KubeCon + CloudNativeCon 门票以及最高 **3,000 美元**现金奖，所有参赛者均可获得一件 Cloud Native Hero T 恤。

## 导读

专利投机方最有效的武器不是技术，而是「应诉比和解更贵」这个经济学事实。所以 CNCF 这类基金会的应对方式不是打官司，而是**把专利打掉**——去证明被主张的「发明」在申请日之前早就公开存在过。这篇文章是第二届 Cloud Native Heroes Challenge 的征集公告，给出了被挑战专利的具体权利要求原文、优先权日、哪些材料算有效证据、以及怎么提交。读者如果手上留着 2017 年之前的容器技术文档、会议录像或发行说明，可能就是这套机制需要的证据。

---

### *帮我们击败一个专利投机方——它声称「云网络隔离」是 2017 年才发明的*

我们很高兴启动又一届 [Cloud Native Heroes Challenge](http://cncf.io/heroes) 竞赛：只要帮助我们的生态抵御专利投机方，你就能赢取周边礼品、KubeCon+CloudNativeCon 门票，和/或 **3,000 美元**现金奖。

## 被挑战的专利

我们正在征集信息，以让美国专利 [11,178,104](https://portal.unifiedpatents.com/patents/patent/11178104) 的第 1 项权利要求失效。该专利由专利投机方 Croga Innovations 主张。这份专利描述了一套用于增强网络安全的宿主计算机系统，主要目标是「通过认证与防火墙隔离，安全地访问基于互联网的云服务」。

***这项专利潜在影响所有容器技术以及大量开源项目，包括 Kubernetes、containerd、Docker、Flatcar 等。***

## 关键背景

乍看之下，这像是一项相对无害的专利。但把它放回近年的技术史里看，事情就不一样了。

以下是被挑战专利的第 1 项权利要求：

|  |
| --- |
| 1. A host computer system:a memory; anda processor configured to:implement a workspace, wherein the workspace is configured to enable operation of a first set of one or more applications or processes via a first memory space;implement an isolated computing environment, the isolated computing environment using a host operating system and comprising a sandboxed computing environment that uses a second memory space to enable operation of a second set of one or more applications or processes, wherein the isolated computing environment is configured to access an Internet-based cloud service via at least one application of the second set of one or more applications or processes;isolate the isolated computing environment from the workspace using an internal isolation firewall;authenticate the isolated computing environment with an authentication device; andcommunicate with a proxy server to access the Internet-based cloud service to allow communication between at least one application and the Internet-based cloud service when the isolated computing environment has been authenticated. |

如果你觉得这段描述似曾相识，那你大概正在想「这听起来很像容器」——毕竟里面提到了进程、命名空间、cgroups 等等。这项专利于 2017 年获得授权，而 Kubernetes 本身创建于 2014 年，Docker 创建于 2013 年，LXC（Linux Containers）大约在 2008 年由一群 IBM 工程师创建。显然，这项专利宽泛到甚至可以套用到虚拟机上！

## 征集现有技术

[「现有技术」](https://www.cncf.io/heroes/#what-is-prior-art)（prior art）是一个法律术语，指早于专利申请日就已存在的技术知识。现有技术可以用来让专利投机方的专利失效或被削弱，途径是证明「被主张的发明在专利申请提交时就已经存在、并不『新』」。

如果你知道任何**公开可得**的材料，能够证明上述发明各要素所对应的技术知识在 **2017 年 9 月 26 日**（被挑战专利的优先权日）**之前**就已经存在，请把该证据作为「现有技术」提交到本次竞赛。但请注意，已经列在[竞赛说明](https://patroll.unifiedpatents.com/contests/mJ5QT4wkDCCjhy9xb)「known references」标签页中的材料不符合条件，不能在本届竞赛中提交。

可作为现有技术提交的材料示例包括：

- 开源文档，包括发行说明（release notes）
- 文章、书籍及其他出版物
- 技术会议演讲的书面记录
- 产品手册或产品说明
- 标准与规范文档
- 其他任何在 2017 年 9 月 26 日之前已公开的（英文）文档
- 优先权日早于 2017 年 9 月 26 日的其他专利

## 参赛方式

请参阅我们的[参赛说明](http://cncf.io/heroes/participation-instructions)与 [Heroes Challenge 项目主页](http://cncf.io/heroes)，了解详情与报名[本届竞赛](https://patroll.unifiedpatents.com/contests/mJ5QT4wkDCCjhy9xb)的分步指引。提醒一下，奖品种类很多，而且所有参赛者都会获得一件免费的 Cloud Native Hero T 恤。

如有疑问，或希望预约一次 1 对 1 辅导——由 Heroes Challenge 团队成员带你走一遍参赛流程的任一环节——请到 CNCF Slack 的 [#heroes-challenge](https://cloud-native.slack.com/archives/C07UZJRHZPY) 频道留言，或发邮件至 [heroes@cncf.io](mailto:heroes@cncf.io)。

## 知道现有技术但不想参赛？

如果你只想告知我们现有技术线索而不参加竞赛，请发邮件至 [heroes@cncf.io](mailto:heroes@cncf.io)。

## 关于 Cloud Native Heroes Challenge 的联合主办方

CNCF 与 [Unified Patents](https://www.unifiedpatents.com/) 联合主办本项目。Unified Patents 是 Linux 基金会在遏制专利投机方面的合作伙伴，合作始于 2019 年。Unified Patents 是***唯一***采用进攻性、社区驱动策略来遏制专利投机方的组织。

### **其他相关文章**

[Announcing the Cloud Native Heroes Challenge](https://www.cncf.io/blog/2024/11/13/announcing-the-cloud-native-heroes-challenge/)

[CNCF Partners with Unified Patents on a Community-Driven Approach to Safeguard Open Source from Patent Trolls](https://www.cncf.io/blog/2024/09/16/cncf-and-the-linux-foundation-partner-with-unified-patents-on-a-community-driven-approach-to-safeguard-open-source-innovation-from-patent-trolls/)

[Meet the winners of our first Cloud Native Heroes Challenge](https://www.cncf.io/blog/2025/01/22/meet-the-winners-of-our-first-cloud-native-heroes-challenge/)

> 💡 **译注**：为什么一段「看起来像容器」的权利要求会这么危险？美国专利权利要求按要素逐项比对侵权，而第 1 项里的四个要素——工作区用第一块内存空间、隔离环境用第二块内存空间、内部隔离防火墙、认证后经代理访问云服务——在容器运行时里可以逐条找到对应实现（namespace 隔离、网络策略、服务账号认证、egress 代理）。宽泛的权利要求意味着覆盖面广，而覆盖面广恰恰让它更容易被现有技术击穿：只要找到 2017 年 9 月 26 日之前任一份公开文档同时披露了这四个要素的组合，权利要求 1 就可能因缺乏新颖性而被判无效。这也是竞赛把证据范围卡在「公开可得」和「早于优先权日」两个硬条件上的原因——专利审查和无效程序只认公开披露，内部设计笔记没有法律效力。

---

## 总结

- 被挑战对象是美国专利 **11,178,104** 的权利要求 1，主张方 Croga Innovations，优先权日 **2017-09-26**。
- 危险不在技术深度，而在权利要求的**宽泛度**：它描述的隔离 + 认证 + 代理访问模型几乎覆盖所有容器运行时。
- 时间线是最有力的反证：LXC（约 2008）、Docker（2013）、Kubernetes（2014）都早于优先权日。
- 有效证据只有一类——**2017-09-26 之前公开可得**的英文材料；已列入 known references 的材料不能重复提交。
- 不参赛也可以提供线索，发邮件即可；参赛入口在 Unified Patents 的 Patroll 平台，奖励含最高 3,000 美元现金与 KubeCon 门票。
