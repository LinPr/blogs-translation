# 日本 CNCF DevStats 2025

> 原文标题：Japan’s CNCF DevStats 2025
> 原文链接：https://www.cncf.io/blog/2026/03/12/japans-cncf-devstats-2025/
> 发布日期：2026-03-12
> 原文作者：Toru Komatsu、Hiroshi Hayakawa（CNCF Ambassador，Cloud Native Community Japan）

---

## 核心要点

- 2025 年全体 CNCF 项目中，日本贡献者总数为 40 人，比 2024 年的 50 多人略有下降。
- 头部分数明显回落：2024 年前两名是 8,798 与 7,831 分，2025 年变成 6,463 与 6,176 分。
- 与此同时 500–1,000 分区间的人数变多，作者判断这是从「少数明星个人」转向「更广的稳定贡献者群体」。
- 受关注的五个毕业项目没有变化：Kubernetes、fluentd、containerd、Cilium、Envoy。
- Kubernetes 主仓库有 36 位日本贡献者，sanposhiho 在 kubernetes/kubernetes 与整个组织两个榜单里各占一席（590 + 466），合计超过 1,000。
- fluentd 是日本存在感最强的项目，daipom（1,653）、kenhys（1,392）、cosmo0920（1,079）三人都在千分以上；Envoy 的日本贡献在 2025 年增长到接近 400 分，因此首次进入这份报告。

## 导读

DevStats 是 CNCF 官方的贡献数据看板，它把 GitHub 上的评审、评论、提交、issue、PR 折算成一个可比的分数，并支持按国家和个人拆分。这份报告是日本社区连续第二年做的年度盘点，价值不在于「谁排第一」，而在于趋势：贡献者总数在减少，但分布形态在变扁——头部分数下降、中段人数增加。作者把这读作走向可持续结构的信号，而不是衰退。文中给出的五张项目榜单（Kubernetes 主仓库、Kubernetes 组织、fluentd、containerd、Cilium、Envoy）以及全体 Top 20，可以直接当作「日本工程师在云原生上游的分布图」来看。

---

你听说过 CNCF 的 [DevStats](https://devstats.cncf.io/) 吗？它是一个从 GitHub 拉取数据、追踪并量化 CNCF 项目内所有贡献活动的工具。借助这些数据，我们可以从多个视角分析 CNCF 项目中正在进行的开发。

其中一个关键指标是 "Contribution"（贡献），它衡量评审、评论、提交、issue 和 pull request 等活动。这让我们能对项目上投入的工作量有一个可量化的度量。我们还可以把这些贡献按国家或个人拆解。

这篇文章里，我们检视 2025 年日本相关的 DevStats 数据，尤其聚焦个人成就。让我们回顾一下过去一年日本工程师产生的影响。

### 与 2024 年对比

我们去年做过一份类似的报告并发布在博客上。既然这是第二年，我们先快速过一遍变化。

> [Japan's CNCF DevStats 2024](https://www.cncf.io/blog/2025/02/04/japans-cncf-devstats-2024/)

*说明*

- *DevStats 会随数据增长持续改进方法，因此同比对比时请留意可能存在细微差异。*

获得最多日本贡献的项目变化不大，说明我们社区关注的领域保持一致。在全部 CNCF 项目中，日本贡献者总数为 40 人。去年有 50 多人，所以很遗憾，来自日本的贡献者数量呈现轻微下降趋势。

另外，看整体 Top 20，分数不像去年那么极端。例如去年前两名贡献者是 8,798 分和 7,831 分，而今年的榜首是 6,463 分和 6,176 分。虽然最顶部的绝对数字有所降温，但我们看到 500 到 1,000 分区间的人数明显更多。这暗示着一种向更可持续结构的转变：项目由更广泛的稳定贡献者团队支撑，而不是靠少数突出的个人。

> 💡 **译注**：为什么「分数变扁」会被当作好消息？DevStats 的分数本质是活动量加权，头部极高往往意味着个别维护者承担了不成比例的评审与协调工作——这是典型的单点风险，人一走项目就失速。中段人数变多，说明这些工作被分摊到了更多人身上，即使总分不变，项目抵抗「关键人物离开」的能力也更强了。这也是作者把 40 人的轻微下降和分布变扁放在一起讨论的原因：人数不是唯一的健康指标。

### CNCF 项目 Top 10 贡献者

以下是日本参与者最多的五个 CNCF 毕业项目中排名靠前的贡献者。我们按贡献分在每个项目下列出最多 10 人。

*说明*

- *除 Kubernetes 外，这些分数覆盖项目的整个 GitHub 组织。*
- *公司名基于 [cncf/gitdm](https://github.com/cncf/gitdm)，可能不反映当前职位。*

### Kubernetes

Kubernetes 涉及许多并非严格代码的活动，比如翻译。因此我们把数据分成两类：kubernetes/kubernetes 主仓库，以及整个组织。

kubernetes/kubernetes 仓库依然是日本贡献者最集中的地方，共有 36 位贡献者。sanposhiho 在这里展现了惊人的影响力，其各项条目合计分数超过 1,000\*1。

| **排名** | **GitHub login** | **公司** | **分数** |
| --- | --- | --- | --- |
| 1 | sanposhiho | Tetrate.io | 590 |
| 2 | sanposhiho | Independent | 466 |
| 3 | toVersus | 3-shake | 223 |
| 4 | utam0k | Preferred Networks Inc. | 201 |
| 5 | sunya-ch | International Business Machines Corporation | 143 |
| 6 | everpeace | LY Corporation | 127 |
| 7 | AkihiroSuda | NTT Corporation | 114 |
| 8 | mochizuki875 | NTT DATA | 109 |
| 9 | tenzen-y | Independent | 105 |

\*1: 之所以分列两条，很可能是因为这一年内公司归属发生了变更。

### Kubernetes 组织（整体）

看整个组织，tenzen-y 以惊人的分数拿下第一，与去年一样。虽然 2025 年最顶部的分数已经趋平，贡献者的「中间层」正变得更显著。这种向更广泛支撑基础的移动，是今年最有趣的趋势之一。

| **排名** | **GitHub login** | **公司** | **分数** |
| --- | --- | --- | --- |
| 1 | tenzen-y | Independent | 4939 |
| 2 | sanposhiho | Tetrate.io | 1122 |
| 3 | sivchari | Independent | 789 |
| 4 | sanposhiho | Independent | 748 |
| 5 | Okabe-Junya | University of Tsukuba | 716 |
| 6 | shu-mutou | NEC Corporation | 642 |
| 7 | t-inu | Independent | 537 |
| 8 | sunya-ch | International Business Machines Corporation | 346 |
| 9 | everpeace | LY Corporation | 335 |
| 10 | AkihiroSuda | NTT Corporation | 287 |

### fluentd

fluentd 依然是日本存在感最强的项目。去年我们看到好几位突破 1,000 分，这股势头延续到了 2025 年。daipom、kenhys 和 cosmo0920 都维持在 1,000 到 1,500 之间的高分。这是一个日本长期投入非常稳定的领域。

| **排名** | **GitHub login** | **公司** | **分数** |
| --- | --- | --- | --- |
| 1 | daipom | Independent | 1653 |
| 2 | kenhys | Independent | 1392 |
| 3 | cosmo0920 | ClearCode | 1079 |
| 4 | sue445 | Pixiv | 18 |
| 5 | simukappu | Amazon | 13 |

### Containerd

2024 年，akihirosuda 以 4,392 分创下了世界级的记录。虽然这个数字在 2025 年回落到 2,991，他仍是这个领域无可争议的领跑者。日本对 containerd 的影响力依然巨大。

| **排名** | **GitHub login** | **公司** | **分数** |
| --- | --- | --- | --- |
| 1 | akihirosuda | NTT Corporation | 2991 |
| 2 | haytok | Amazon | 121 |
| 3 | yylt |  | 114 |
| 4 | utam0k | Preferred Networks Inc. | 13 |

### Cilium

Cilium 在 2024 年毕业之后热度很高，我们在排名中看到了好几个日本名字。2025 年，这项工作在 yutarohayakawa 和 ysksuzuki 的带领下稳步延续。分数的爆发式增长已经平息，感觉这个项目进入了更成熟的阶段：深入而专门化的参与。

| **排名** | **GitHub login** | **公司** | **分数** |
| --- | --- | --- | --- |
| 1 | yutarohayakawa | Isovalent | 513 |
| 2 | ysksuzuki | Isovalent | 282 |
| 3 | shun159 | Amazon | 59 |
| 4 | kahirokunn | Craftsman Software Inc. | 13 |

### Envoy

2025 年日本对 Envoy 的贡献大幅增长，接近 400 分，因此进入了这份报告。我们看到越来越多工程师同时活跃在多个项目中，比如 Kubernetes、Cilium 和 Envoy，尤其集中在网络与运行时层面。这种多面性正在成为日本贡献者的一个标志。

| **排名** | **GitHub login** | **公司** | **分数** |
| --- | --- | --- | --- |
| 1 | kkk777-7 | CyberAgent Inc. | 264 |
| 2 | anuraaga | Independent | 44 |
| 3 | sanposhiho | Tetrate.io | 31 |
| 4 | shikugawa | Tetrate.io | 21 |

## CNCF 整体 Top 20

最后是横跨整个 CNCF 生态的日本贡献者 Top 20。

| **排名** | **GitHub login** | **公司** | **分数** |
| --- | --- | --- | --- |
| 1 | tenzen-y | Independent | 6463 |
| 2 | akihirosuda | NTT Corporation | 6176 |
| 3 | khanhtc1202 | — | 1519 |
| 4 | daipom | Independent | 1427 |
| 5 | kenhys | Independent | 1248 |
| 6 | sanposhiho | Tetrate.io | 1142 |
| 7 | cosmo0920 | ClearCode | 1025 |
| 8 | sivchari | Independent | 1017 |
| 9 | okabe-junya | University of Tsukuba | 944 |
| 10 | utam0k | Preferred Networks Inc. | 911 |
| 11 | ffjlabo | AbemaTV | 887 |
| 12 | sanposhiho | Independent | 750 |
| 13 | shu-mutou | NEC Corporation | 642 |
| 14 | tnorimat | Hitachi Ltd. | 578 |
| 15 | yu-croco | — | 570 |
| 16 | t-inu | Independent | 540 |
| 17 | kahirokunn | Craftsman Software Inc. | 538 |
| 18 | yutarohayakawa | Isovalent | 513 |
| 19 | anuraaga | Independent | 463 |
| 20 | sunya-ch | International Business Machines Corporation | 433 |

### 小结

基于 2024 年的第一组数据，第二年的报告让我们能看到格局如何变化。虽然贡献者数量略有下降，核心社区正变得更强、更多元。

即将到来的 [KubeCon + CloudNativeCon Japan](https://events.linuxfoundation.org/kubecon-cloudnativecon-japan/) 对所有人都会是巨大的推动。在本土举办这场活动，既支持了现有贡献者，也为新来者提供了参与的机会。

每一个小小的行动，无论是代码评审、修一个文档里的拼写错误，还是在 issue 下评论，都是真实的贡献。我们期待明年在这份名单上看到更多名字，也期待日本在云原生生态中的存在感继续增长。

---

## 总结

- **人数略降、结构变好，是这份报告的主线**：40 人对 50 多人，但 500–1,000 分区间扩张，意味着支撑面变宽；单看总数会误判成衰退。
- **头部降温不等于影响力下降**：tenzen-y 从去年的极端高分回落到 4,939（Kubernetes 组织）与 6,463（整体），但与第二名的差距依然显著，说明核心角色的集中度只是稍有缓解。
- **项目分布高度稳定**：五个毕业项目的名单几乎没变，fluentd 与 containerd 的日本主导地位尤其稳固，这反映的是长期投入而非短期热度。
- **Envoy 是唯一明显的新增量**：接近 400 分、首次进榜，且集中在网络与运行时层；配合 Kubernetes / Cilium 的跨项目重叠名单，可以看出日本工程师正朝「多层栈」方向走。
- **读这张表要注意口径**：除 Kubernetes 外分数覆盖整个 GitHub 组织，公司名来自 gitdm 快照、可能与当前职位不符；同一 login 出现两行通常意味着年内换过公司，两行相加才是这个人的总量。

一句话概括：日本云原生社区正在从「几个高分个人」过渡到「一层稳定的中坚贡献者」，这比名次本身更值得关注。
