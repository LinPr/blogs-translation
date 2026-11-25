# 2024 年日本 CNCF DevStats 数据观察

> 原文标题：Japan’s CNCF DevStats 2024
> 原文链接：https://www.cncf.io/blog/2025/02/04/japans-cncf-devstats-2024/
> 发布日期：2025-02-04
> 原文作者：Toru Komatsu、Hiroshi Hayakawa（Cloud Native Community Japan）

---

## 核心要点

- DevStats 把 GitHub 上的 review、comment、commit、issue、PR 折算成 *Contribution* 指标，可按项目、国家、个人任意聚合。
- 2024 年日本贡献者最多的 5 个 CNCF 毕业项目是 Kubernetes（93 人）、fluentd、Argo（23 人）、Containerd 与 Cilium。
- Kubernetes 全组织榜 tenzen-y 以 6347 居首，但只看 `kubernetes/kubernetes` 仓库则只剩 934——差额来自翻译等非代码贡献。
- Containerd 的 akihirosuda 拿到 4392 分，是全球所有贡献者中的**第一**。
- fluentd 有 3 人 Contribution 破千（2028 / 1819 / 1605），这一档数字在全球范围内也是最高的。
- 全 CNCF 口径 Top 20 前三是 tenzen-y（8798）、akihirosuda（7831）、okabe-junya（2534）。

## 导读

GitHub 上的贡献很难直接比较：一次 review 和一次 commit 谁也不比谁重要，翻译文档和修 bug 也不在同一个维度上。DevStats 的做法是先把所有活动折算成一个可加总的数字，再按项目、国家、个人切片，于是「日本工程师 2024 年在 CNCF 里做了什么」就变成了可以查表回答的问题。这篇文章是 Cloud Native Community Japan 两位成员做的首次年度盘点，列出了 5 个毕业项目的日本 Top 10 和全 CNCF 的 Top 20。读它有两个用处：一是看清「贡献」这个指标的统计口径会怎样改变排名，二是知道日本社区在哪些项目上已经形成了稳定的贡献者梯队。

---

你好，我们是来自 [Cloud Native Community Japan](https://community.cncf.io/cloud-native-community-japan/) 的 Toru Komatsu（[@utam0k](https://x.com/utam0k)）和 Hiroshi Hayakawa（[@hhiroshell](https://x.com/hhiroshell)）。原文后半部分附有本文的日文版全文。

你听说过 CNCF 的 [DevStats](https://devstats.cncf.io/) 吗？DevStats 是一个工具，它从 GitHub 收集并量化对 CNCF 项目的所有贡献。借助这些数据，你可以从各种视角分析 CNCF 项目内部的开发活动。

其中一个关键指标是 *Contribution*，它把 GitHub 上的 review、comment、commit、issue 和 pull request（PR）等活动量化成数值。这个指标让你能客观评估一个项目的贡献水平。此外，Contribution 还可以按国家、按个人以及其他维度进行聚合。

在本文中，我们使用 2024 年的 DevStats 数据，聚焦日本开发者的个人贡献，回顾日本工程师在这一年里留下了怎样的足迹。

## CNCF 项目中的 Top 10

这次我们介绍的是：在日本贡献者数量最多的 5 个 CNCF 毕业（Graduated）项目中，*Contribution* 分数最高的 10 位日本贡献者。

#### 说明

- 除 Kubernetes 外，*Contribution* 按各项目整个 GitHub organization 聚合。
- 所属公司信息来自 [cncf/gitdm](https://github.com/cncf/gitdm)，未必反映真实归属。

下图示意 DevStats 的统计链路：同一批 GitHub 事件先被折算成指标，再按不同维度聚合出榜单。

{{< figure src="/images/posts/cncf/1112-japans-cncf-devstats-2024/01-devstats-pipeline.svg"
    caption="DevStats 统计链路：GitHub 事件 → Contribution / Number 指标 → 按 repo、按 organization、按个人与国家的多维聚合。榜单口径的差别全部发生在这最后一层。" >}}

### Kubernetes

由于对 Kubernetes GitHub organization 的贡献中包含大量翻译等非代码活动，我们把数据分为 `kubernetes/kubernetes` 仓库与 Kubernetes organization 整体两类分别呈现。

Kubernetes 的日本贡献者数量最多，共 93 人。

**`kubernetes/kubernetes` 仓库**

| 排名 | GitHub ID | 公司 | Contribution |
| --- | --- | --- | --- |
| 1 | tenzen-y | Independent | 934 |
| 2 | toVersus | COLOPL | 282 |
| 3 | bells17 | 3-shake | 250 |
| 4 | AkihiroSuda | NTT Corporation | 240 |
| 5 | utam0k | Preferred Networks Inc. | 239 |
| 6 | everpeace | Woven by Toyota | 100 |
| 7 | 13567436138 |  | 76 |
| 8 | yylt |  | 31 |
| 9 | yxxhero | Independent | 29 |
| 10 | sivchari | Plaid Inc | 25 |

**Kubernetes organization 整体**

| 排名 | GitHub ID | 公司 | Contribution |
| --- | --- | --- | --- |
| 1 | tenzen-y | Independent | 6347 |
| 2 | Okabe-Junya | University of Tsukuba | 1951 |
| 3 | shu-mutou | NEC Corporation | 1228 |
| 4 | bells17 | 3-shake | 665 |
| 5 | AkihiroSuda | NTT Corporation | 513 |
| 6 | utam0k | Preferred Networks Inc. | 317 |
| 7 | everpeace | Woven by Toyota | 316 |
| 8 | toVersus | COLOPL | 313 |
| 9 | atoato88 | NEC Corporation | 308 |
| 10 | nasa9084 | LINE | 305 |

### fluentd

fluentd 有三位贡献者的 *Contribution* 达到四位数，这个水平放到 Fluentd 的全球范围里也是最高的。

| 排名 | GitHub ID | 公司 | Contribution |
| --- | --- | --- | --- |
| 1 | daipom | Independent | 2028 |
| 2 | kenhys | Independent | 1819 |
| 3 | cosmo0920 | ClearCode | 1605 |
| 4 | nokute78 | Toshiba Corporation | 118 |
| 5 | methane | KLab | 42 |
| 6 | y-ken | Treasure Data Inc. | 24 |
| 7 | joker1007 | Repro | 21 |
| 8 | simukappu | Amazon | 20 |
| 9 | hatsunemiku3939 | DMM.com Ltd. | 15 |
| 10 | sue445 | Pixiv | 14 |

### Argo

在 Argo 中，排名第一的 yu-croco 遥遥领先。虽然 Contribution 的绝对数值不算特别高，但一个显著特点是日本的贡献者数量达到 23 人，比其他 CNCF 毕业项目都多。

| 排名 | GitHub ID | 公司 | Contribution |
| --- | --- | --- | --- |
| 1 | yu-croco |  | 1104 |
| 2 | sivchari | Plaid Inc | 59 |
| 3 | chansuke |  | 21 |
| 4 | suzuki-shunsuke | Mercari Inc | 16 |
| 5 | toversus | COLOPL | 10 |
| 6 | int128 | Quipper | 5 |
| 7 | masayaaoyama | CyberAgent | 4 |
| 8 | sachaos |  | 4 |
| 9 | yuyuvn | Money Forward Inc. | 3 |
| 10 | asuforce | LINE | 2 |

### Containerd

在 Containerd 中，2023 年获得 CNCF Top Committer 的 akihirosuda 拿到了极其突出的数字。而且 4392 这个分数在所有全球贡献者中排名第一。

| 排名 | GitHub ID | 公司 | Contribution |
| --- | --- | --- | --- |
| 1 | akihirosuda | NTT Corporation | 4392 |
| 2 | haytok | Amazon | 103 |
| 3 | yylt |  | 71 |
| 4 | everpeace | Woven by Toyota | 56 |
| 5 | sctb512 | Bytedance Ltd | 26 |
| 6 | utam0k | Preferred Networks Inc. | 17 |
| 7 | miurahr |  | 5 |
| 8 | 13567436138 |  | 3 |
| 9 | keisku | Datadog Inc | 3 |
| 10 | kitanotori | Rakuten | 2 |

### Cilium

2023 年才刚毕业的 Cilium，在 2024 年成为日本贡献者数量第 5 多的项目。这个结果能让人感受到 Cilium 在日本受到的关注度和势头。

| 排名 | GitHub ID | 公司 | Contribution |
| --- | --- | --- | --- |
| 1 | yutarohayakawa | Isovalent | 875 |
| 2 | ysksuzuki | Isovalent | 345 |
| 3 | fujitatomoya | Sony Group Corporation | 117 |
| 4 | kahirokunn |  | 31 |
| 5 | tkna |  | 15 |
| 6 | shunpoco | Woven Planet Holdings | 14 |
| 7 | metalwhale |  | 3 |
| 8 | nakabonne | CyberAgent Inc. | 3 |
| 9 | namachan10777 |  | 3 |
| 10 | shun159 | Amazon | 3 |

### CNCF 整体 Top 20

最后，以下是按全 CNCF 项目口径统计的日本贡献者 Top 20。

| 排名 | GitHub ID | 公司 | Contribution |
| --- | --- | --- | --- |
| 1 | tenzen-y | Independent | 8798 |
| 2 | akihirosuda | NTT Corporation | 7831 |
| 3 | okabe-junya | University of Tsukuba | 2534 |
| 4 | daipom | Independent | 1984 |
| 5 | khanhtc1202 |  | 1705 |
| 6 | kenhys | Independent | 1697 |
| 7 | cosmo0920 | ClearCode | 1569 |
| 8 | tnorimat | Hitachi Ltd. | 1446 |
| 9 | ffjlabo | AbemaTV | 1412 |
| 10 | shu-mutou | NEC Corporation | 1233 |
| 11 | yu-croco |  | 1106 |
| 12 | utam0k | Preferred Networks Inc. | 984 |
| 13 | yutarohayakawa | Isovalent | 872 |
| 14 | bells17 | 3-shake | 667 |
| 15 | yxxhero | Independent | 593 |
| 16 | sunya-ch | International Business Machines Corporation | 592 |
| 17 | everpeace | Woven by Toyota | 407 |
| 18 | lkingland | Red Hat Inc. | 379 |
| 19 | sivchari | Plaid Inc | 354 |
| 20 | ysksuzuki | Isovalent | 345 |

> 💡 **译注**：为什么同一个人在不同表里的分数差这么多？因为 DevStats 的 Contribution 是**可加总的事件计数**，不是「影响力」。它把一次 comment、一次 review、一次 commit 各自计分再相加，所以排名高度依赖于「统计边界」：把范围从 `kubernetes/kubernetes` 单个仓库放大到整个 Kubernetes organization，就多出了 `kubernetes-sigs`、`kubernetes/website`（本地化与文档）等仓库，tenzen-y 的分数因此从 934 变成 6347。理解这一点很重要——榜单回答的是「谁的活动量大」，而不是「谁的代码更关键」；一个只做少量高难度 review 的维护者，分数可能远低于每天提交翻译 PR 的贡献者。原文正文提到的 *Number* 与表格里的 *Contribution* 也是 DevStats 的两套口径，前者统计各类事件的总发生次数，后者是按事件类型加权后的分值。

## 结语

通过分析 DevStats 数据，我们可以量化那些支撑 CNCF 项目的开发者所做的贡献。他们每天的努力对维持整个 CNCF 至关重要。我们希望在这篇博客中介绍他们，能给他们的工作带来一些动力。

这是我们第一年做这项分析，也很期待看到 2025 年会有怎样的变化。持续跟踪会随时间推移提供更有意义的洞察。值得一提的是，[KubeCon + CloudNativeCon Japan 2025](https://events.linuxfoundation.org/kubecon-cloudnativecon-japan/) 将于明年举办，我们希望这场大会能进一步鼓励来自日本的贡献。另外，有些贡献者可能会发现自己登记的公司已经过时或不正确，或者明明居住在日本、也在积极贡献却没有出现在榜单里。这些信息可以通过 [cncf/gitdm](https://github.com/cncf/gitdm) 更新。

---

## 总结

- **榜单是口径的产物**：同一批人，按单仓库统计和按整个 organization 统计会得出完全不同的名次，读榜前先看统计边界。
- **日本社区的结构很清晰**：Kubernetes 靠人数（93 人）和文档/本地化撑起体量，fluentd 靠少数深度贡献者（3 人破千），Containerd 靠一位全球第一的顶级 committer。
- **Argo 与 Cilium 是增量的信号**：Argo 的贡献者人数已达 23 人，Cilium 毕业一年就进入日本贡献量第 5，说明这两个方向在日本正处在扩张期而非维持期。
- **Contribution 不能当绩效指标**：它计的是事件次数，不区分难度与影响面；把它当成「活跃度雷达」比当成「贡献排行榜」更合适。
- **数据可以纠正**：公司归属与国别信息来自 `cncf/gitdm`，发现错漏可以直接提 PR 修正，这也是参与 CNCF 社区的一种低成本方式。
