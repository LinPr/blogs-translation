# Grafana Labs 漏洞赏金计划：关于我们与 Intigriti 新合作，你需要知道的一切

> 原文标题：Grafana Labs bug bounty: What you need to know about our new partnership with Intigriti
> 原文链接：https://grafana.com/blog/grafana-labs-bug-bounty-what-you-need-to-know-about-our-new-partnership-with-intigriti/
> 发布日期：2024-07-25

---


## 核心要点

- 任何现任或曾任（过去 12 个月内）Grafana Labs 员工与承包商均不得参与本计划
- 也就是说只要我们有足够信息评估影响，无论修复是否已发布，都会发放赏金
- 迁移到一个能承担初步分类（triage）的平台，将让我们专注于有效报告并扩大范围，覆盖 Grafana Labs 开发的更多产品与服务
- 该 CVE 会发布在我们的 CVE 数据库中，我们会提供关于该漏洞的详细信息
- 如果报告质量更高，我们可能提供额外奖金，以鼓励清晰、详细的报告

## 导读

任何现任或曾任（过去 12 个月内）Grafana Labs 员工与承包商均不得参与本计划；也就是说只要我们有足够信息评估影响，无论修复是否已发布，都会发放赏金；迁移到一个能承担初步分类（triage）的平台，将让我们专注于有效报告并扩大范围，覆盖 Grafana Labs 开发的更多产品与服务。全文分 2 个小节展开。

---

> 说明：我们已暂时关闭漏洞赏金计划。请改为把报告提交到我们的[漏洞披露计划](https://app.intigriti.com/programs/grafanalabs/grafanalabsvdp/detail)。

Grafana Labs 很高兴地宣布，我们已与领先的漏洞赏金平台 [Intigriti](https://www.intigriti.com/) 达成合作，以扩展我们的[漏洞赏金计划](https://app.intigriti.com/programs/grafanalabs/grafanaossbbp/detail)。这一合作将使我们能够以可扩展、可持续的方式，更有效地与全球安全研究者协作。

迁移到一个能承担初步分类（triage）的平台，将让我们专注于有效报告并扩大范围，覆盖 Grafana Labs 开发的更多产品与服务。下面来看看我们与 Intigriti 的新合作将如何运作。

## 常见问题：你需要知道的

### 新计划的范围是什么？

目前符合条件的项目是 [Grafana OSS](https://grafana.com/oss/?pg=grafana-labs-bug-bounty-what-you-need-to-know-about-our-new-partnership-with-intigriti&plcmt=in-text) 以及我们其他的开源后端（[Grafana Loki](https://grafana.com/oss/loki/?pg=grafana-labs-bug-bounty-what-you-need-to-know-about-our-new-partnership-with-intigriti&plcmt=in-text)、[Grafana Mimir](https://grafana.com/oss/mimir/?pg=grafana-labs-bug-bounty-what-you-need-to-know-about-our-new-partnership-with-intigriti&plcmt=in-text)、[Grafana Pyroscope](https://grafana.com/oss/pyroscope/?pg=grafana-labs-bug-bounty-what-you-need-to-know-about-our-new-partnership-with-intigriti&plcmt=in-text) 与 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=grafana-labs-bug-bounty-what-you-need-to-know-about-our-new-partnership-with-intigriti&plcmt=in-text)），但这次重启也让我们可以在未来为新产品与既有产品逐步推出更多计划。

### 提交要求是什么？

我们接受在范围内产品的最新发布版本中存在的有效安全漏洞。所有符合条件的提交都必须证明具备安全影响，我们依据研究者提交中描述的影响来给予奖励。

任何现任或曾任（过去 12 个月内）Grafana Labs 员工与承包商均不得参与本计划。

### 提交符合奖励条件的漏洞报告之后会发生什么？

在我们审阅之前，Intigriti 的 triage 团队会对提交做初步评估，也就是说他们会核实该漏洞在范围内、不是重复项、且可复现。满足这些条件后，我们（Grafana Labs）会进行第二轮评审。第二轮旨在评估我们内部是否已经知晓该问题，或者它是否是预期行为。

如果提交符合奖励条件，我们会根据报告中描述的影响评估严重程度。我们遵循 [CVSS 3.1 评分体系](https://www.first.org/cvss/calculator/3.1)，因此会把赏金映射到计算出的 CVSS 分数。如果报告质量更高，我们可能提供额外奖金，以鼓励清晰、详细的报告。

### Grafana Labs 对提交的响应时间是多久？

在 Intigriti 验证提交之后，Grafana Labs 将在以下时限内响应：

漏洞严重程度

验证所需时间（工作日）

Exceptional

2

Critical

2

High

5

Medium

15

Low

15

一旦提交被分配给我们，我们通常会在两个工作日内响应。我们在 triage 阶段就发奖励，也就是说只要我们有足够信息评估影响，无论修复是否已发布，都会发放赏金。

### 赏金是如何支付的？

我们将继续提供顶级且具市场竞争力的赏金。我们使用 [Intigriti 的漏洞赏金计算器](https://bountycalculator.intigriti.io/)来确定高于行业中位数的赏金水平。

严重程度（CVSS 3.1）

最低赏金

最高赏金

Low（0.1 - 3.9）

100 USD

500 USD

Medium（3.9 - 6.9）

500 USD

2,000 USD

High（7.0 - 8.9）

2,000 USD

7,500 USD

Critical（9.0 - 9.4）

7,500 USD

10,000 USD

Exceptional（9.5 - 10.0）

10,000 USD

15,000 USD

### 赏金如何发放？

所有赏金都通过 Intigriti 平台直接支付。如果研究者想把资金转到个人银行账户，[根据 Intigriti 的说明](https://kb.intigriti.com/en/articles/3379564-payout-lifecycle)，通常需要三到五个工作日。

### Grafana Labs 仍会保持计划的透明度吗？

目前无法在 Intigriti 上公开发布提交内容。不过对于所有在范围内的开源产品，我们都会分配一个 CVE。该 CVE 会发布在我们的 [CVE 数据库](https://grafana.com/security/security-advisories/?pg=grafana-labs-bug-bounty-what-you-need-to-know-about-our-new-partnership-with-intigriti&plcmt=in-text)中，我们会提供关于该漏洞的详细信息。

对于所有已发布的 CVE，我们会继续询问研究者是否希望在我们的[安全名人堂](https://grafana.com/security/hall-of-fame/?pg=grafana-labs-bug-bounty-what-you-need-to-know-about-our-new-partnership-with-intigriti&plcmt=in-text)中被署名。

## 自建平台的经验教训

既然你已了解我们的变更，出于透明度考虑，我想简要回顾一下我们从自建平台中学到了什么。

起初，[我们认为自建是正确的选择](https://grafana.com/blog/2023/05/04/introducing-the-grafana-labs-bug-bounty-program/?pg=grafana-labs-bug-bounty-what-you-need-to-know-about-our-new-partnership-with-intigriti&plcmt=in-text)。我们想从头到尾完全掌控，从而能给出慷慨的响应时限、在 triage 阶段付钱，并建立一个强大的安全社区。确实有不少好处。

建立这些关系很棒，triage 过程也帮助我们更好地理解自己的范围与产品。作为安全工程师，我们对产品的威胁模型理解最深。这种洞察帮助我们识别出起初看似超出范围、但仍能显著提升产品安全性的问题。

不过我们也遇到了一些问题，最终促成了这次变更。首先，当时没有任何维护良好的开源漏洞赏金平台，所以我们不得不在 GitHub 上做了一堆变通（workaround）来维持计划随规模运转。我们还把大部分时间花在分类那些明显超范围或无效的报告上，而且我们缺乏大型漏洞赏金平台的触达范围。

把计划迁到 Intigriti 将帮助我们在未来扩展并改进该计划。如果你对漏洞赏金计划有任何疑问，欢迎加入我们的公开 [Slack 频道](https://grafana.slack.com/archives/C078V3T4AA0)。

下图示意新的漏洞提交与评审流程：

```
  研究者                 Intigriti                  Grafana Labs
    │                       │                            │
    │ ① 提交漏洞报告        │                            │
    ├──────────────────────▶│                            │
    │                       │ ② 初步 triage              │
    │                       │   · 在范围内？             │
    │                       │   · 是否重复？             │
    │                       │   · 可复现？               │
    │                       │                            │
    │                       │ ③ 通过后转交               │
    │                       ├───────────────────────────▶│
    │                       │                            │ ④ 第二轮评审
    │                       │                            │   · 内部已知？
    │                       │                            │   · 预期行为？
    │                       │                            │
    │                       │ ⑤ 按 CVSS 3.1 定级        │
    │                       │◀───────────────────────────┤
    │ ⑥ 发放赏金            │                            │
    │◀──────────────────────┤   100 USD ~ 15,000 USD     │
    │                       │                            │
    │  后续：开源产品分配 CVE → 发布在 CVE 数据库          │
    │        可申请在 Security Hall of Fame 署名          │
```

> 💡 **译注**：这里有个容易被忽略但很实用的区别——**「在 triage 阶段就发钱」**。很多漏洞赏金计划要等到修复发布才付款，于是研究者会被迫等待数月且与自己的产出脱钩；Grafana Labs 的做法是只要评估所需信息足够就发放赏金，修复进度不影响付款。另一个值得记住的点是 CVE 与赏金的**分离**：Intigriti 平台上的提交不能公开，但开源产品仍会分配 CVE 并公布在自有数据库中，再用 Security Hall of Fame 署名来回馈研究者——这样既满足平台规则，也没牺牲透明度。

---

## 总结

**关键结论**

- 任何现任或曾任（过去 12 个月内）Grafana Labs 员工与承包商均不得参与本计划
- 也就是说只要我们有足够信息评估影响，无论修复是否已发布，都会发放赏金
- 迁移到一个能承担初步分类（triage）的平台，将让我们专注于有效报告并扩大范围，覆盖 Grafana Labs 开发的更多产品与服务

**行文脉络**

- 常见问题：你需要知道的
- 自建平台的经验教训

*（本段由正文结构与核心要点自动整理。）*
