# 开源软件许可证与营收增长率

> 原文标题：Open Source Software Licenses vs Revenue Growth Rates
> 原文链接：https://victoriametrics.com/blog/open-source-software-licenses-vs-revenue-growth-rates/
> 发布日期：2024-08-30

---


## 核心要点

- 我不理解为什么有人会认为，为了提升来自企业支持合同的利润，就该把 Apache2、MIT 或 BSD 这类纯开源许可证替换成 source-available 许可证
- 结果 Elastic 股价下跌 25%
- 当然，未来可能会有变化，迫使我们重新考虑坚持 Apache2 许可证的决定
- 这就是为什么我们 VictoriaMetrics 不打算改变产品的 Apache2 许可证
- 这类公司从不会与开源产品厂商签长期合同，所以把我们的软件许可证从 Apache2 改成类似 BSL 的许可证毫无意义

## 导读

我不理解为什么有人会认为，为了提升来自企业支持合同的利润，就该把 Apache2、MIT 或 BSD 这类纯开源许可证替换成 source-available 许可证；结果 Elastic 股价下跌 25%；当然，未来可能会有变化，迫使我们重新考虑坚持 Apache2 许可证的决定。全文分 3 个小节展开。

---

# 开源软件许可证与营收增长率

我不理解为什么有人会认为，为了提升来自企业支持合同的利润，就该把 Apache2、MIT 或 BSD 这类纯开源许可证替换成 source-available 许可证。

- 多数情况下，换许可证并不能迫使云厂商与你签企业协议。如果它们在换证之前就不愿意付钱给你，换证之后又为什么会改变主意？从成本与自由度的角度看，更好的做法是 fork 一份你产品的开源版本并免费使用，就像 Amazon 对 Elasticsearch 所做的那样。
- 换许可证会导致用户基础分裂。你的一部分用户会转向云厂商维护的 fork，另一些则会开始寻找替代的开源产品。因此，换证之后你会开始流失用户与市场份额。
- 换许可证并不会给你带来新的大额企业合同，因为它不包含任何激励用户签这类合同的机制。

这就是为什么我们 VictoriaMetrics [不打算改变产品的 Apache2 许可证](https://victoriametrics.com/blog/bsl-is-short-term-fix-why-we-choose-open-source/)。我们的主要目标是为用户提供好产品，并帮助用户以最高效的方式使用这些产品。另见我们为产品发展设定的目标：<https://docs.victoriametrics.com/goals/>

## 你如何竞争？

我们经常听到的问题是：如果某个云厂商（比如 AWS）决定拿走你的开源代码、在自家云上发布并托管你们产品的自有版本，你怎么办？你怎么与它竞争？

如果 Amazon 这样的公司基于开源 VictoriaMetrics 做出一个产品，我们会感谢它，因为这是很好的营销：会有更多人知道 VictoriaMetrics 提供的优秀产品！

像 Amazon 这样的公司为此类产品付钱给我们的概率几乎为零。这类公司从不会与开源产品厂商签长期合同，所以把我们的软件许可证从 Apache2 改成类似 BSL 的许可证毫无意义。

尽管开源软件已经存在相当长时间，但很多人心里的「常态」仍是专有软件（虽然有意思的是，「专有软件」这个词正是因为开源软件才存在的）。举个例子，我们最近刚与一位分析师交流，他无法接受这样一个事实：我们基于开源软件（本质上是免费的）产生营收，而且没有拿过任何投资资金。我们的公司完全靠与用户和客户合作所产生的收入驱动，只要我们持续提供对人们有用的软件，就应该能沿着这个方向继续走下去。

## 一家营利性公司如何开发真正的开源软件？

企业在为其（往往是）关键业务需求在专有软件与开源软件之间做选择时，常常有合理的担忧。他们凭什么要用开源软件启动项目，结果发现软件的所有者后来决定转成某种受限许可证？那是不是从一开始就用专有软件更好？

许多开源用户清楚，像我们这样围绕自己构建的软件做生意的公司，面临的风险是什么。他们（善意地）担心：如果他们使用由 Amazon 之类公司托管的我们产品版本，那他们要怎么为我们的生意做贡献——毕竟云厂商除了基础设施之外，还提供了对我们软件的支持？

我们的看法是：如果用户直接去找 Amazon，那也很好。他们会继续使用我们的产品、向朋友推荐，而且下次有机会时可能成为我们的客户。比如他们可能对 Amazon 的支持不满意，或发现缺少某些功能，或者他们换了部门、换了公司。用户与客户的 LifeTime Value 从流程很早就开始积累了！

我们开发开源产品，我们盈利，我们有不错的营收增长率。我们的收入主要来自为开源产品提供高质量的企业技术支持。我们有些产品有企业版专属功能，但许多付费客户仍继续使用 VictoriaMetrics 产品的开源版本。

## 换许可证并不必然等于营收增长

通过这篇博文，我们试图给出充分理由说明：把真正开源的许可证改成某种 source-available 许可证，从商业角度看意义不大（这是我们的观点与经验）。当然，未来可能会有变化，迫使我们重新考虑坚持 Apache2 许可证的决定。但目前我们看不到任何换证的理由，也确信未来 10 年都不会有这样的理由。

最后，从我们近期看到的那些公告的字里行间去读，CockroachDB、Redis、Elasticsearch、MongoDB、TimescaleDB、Grafana 等产品换许可证的主要原因，很可能是[营收增长率疲软](https://www.techzine.eu/news/analytics/123922/elastic-stocks-take-25-percent-hit-despite-positive-quarter/)叠加投资人压力。

「Elastic 最近公布了正面的季度数据，但同时也发布了营收预警。结果 Elastic 股价下跌 25%。」

股东们错误地以为换许可证可能有助于提升营收增长率，但我不理解这是为什么……

换软件许可证可能对营收产生[短期影响](https://victoriametrics.com/blog/bsl-is-short-term-fix-why-we-choose-open-source/)，但对社区信任等方面的长期损害可能是重大的，而且需要时间修复。

```
                换许可证的决定
                       │
        ┌──────────────┴───────────────┐
        ▼                              ▼
   短期效果                        长期效果
   ┌────────────┐                 ┌──────────────────┐
   │ 可能拉到少量  │                 │ 社区信任流失       │
   │ 企业合同      │                 │ 用户转向 fork      │
   └────────────┘                 │ 市场份额下降       │
        │                          └──────────────────┘
        ▼                              │
   收益有限，且不可持续                    ▼
                                 修复成本高、周期长
```

上图对比了换证在短期与长期两个维度上的效果差异：短期或有小幅收益，长期则是信任与份额的净损失。

> 💡 **译注**：`source-available`（源码可见）与 `open source`（开源）在法律上不是一回事。OSI 的开源定义要求许可证不得歧视使用领域（field of use），而 BSL（Business Source License）、SSPL 等恰恰限制了「与厂商竞争的商业使用」，因此不属于 OSI 认可的开源许可证。文中「换个许可证」的实质是把项目从开源降级为源码可见。

- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [proprietary software](https://victoriametrics.com/blog/tags/proprietary-software/)
- [elasticsearch](https://victoriametrics.com/blog/tags/elasticsearch/)
- [apache2](https://victoriametrics.com/blog/tags/apache2/)
- [cloud provider](https://victoriametrics.com/blog/tags/cloud-provider/)
- [AWS](https://victoriametrics.com/blog/tags/aws/)
- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [community](https://victoriametrics.com/blog/tags/community/)
- [enterprise software](https://victoriametrics.com/blog/tags/enterprise-software/)

---

## 总结

**关键结论**

- 我不理解为什么有人会认为，为了提升来自企业支持合同的利润，就该把 Apache2、MIT 或 BSD 这类纯开源许可证替换成 source-available 许可证
- 结果 Elastic 股价下跌 25%
- 当然，未来可能会有变化，迫使我们重新考虑坚持 Apache2 许可证的决定

**行文脉络**

- 你如何竞争？
- 一家营利性公司如何开发真正的开源软件？
- 换许可证并不必然等于营收增长

*（本段由正文结构与核心要点自动整理。）*
