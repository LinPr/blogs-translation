# Grafana Cloud 现已上架 AWS Marketplace

> 原文标题：Grafana Cloud is now available in AWS Marketplace
> 原文链接：https://grafana.com/blog/grafana-cloud-aws-marketplace-announcement/
> 发布日期：2023-04-19

---

## 核心要点

- Grafana Cloud 正式在 AWS Marketplace 上架（prodview-anxuqzhheaoya），AWS 现有客户可以几次点击就采购、部署并扩容全托管的 Grafana LGTM 可观测性栈
- 通过 AWS Marketplace 采购可合并计费，并且在多数情况下可以用已有的 AWS 用量承诺（commitment）抵扣 Grafana Cloud 的费用
- 除 metrics、logs、traces 三大信号外，还可按需扩展 Grafana Cloud k6（性能与负载测试）、Grafana Incident 与 Grafana OnCall（事件响应）
- 上架 AWS 之后，Grafana Cloud 已在三大公有云上齐备：AWS Marketplace、Microsoft Azure Marketplace、Google Cloud Marketplace
- 截至 2023 年 4 月，Grafana 的活跃安装量已超过 100 万套

## 导读

这是一则渠道层面的产品公告：Grafana Cloud 作为一个全托管产品，正式进入 AWS Marketplace。它解决的并不是技术问题，而是采购与财务流程问题 —— 账单合并、用掉已有云承诺、免去供应商准入流程。文中也顺带回顾了 Grafana Cloud 在三大云市场的布局，以及它与 AWS 原生数据源插件（CloudWatch、Athena、Timestream、X-Ray 等）的衔接方式，并给出了一条「任何地方的 Grafana」的主线。

---

Grafana Labs 很高兴地宣布，Grafana Cloud 现已在 [AWS Marketplace](https://aws.amazon.com/marketplace/pp/prodview-anxuqzhheaoya) 上架。借助这一新的供给方式，现有的 AWS 客户只需点击几下，就能采购、部署并扩容全托管的 Grafana LGTM 可观测性栈（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责 Prometheus 指标）。通过 AWS Marketplace 购买，客户可以享受简化且合并的账单，并且在多数情况下，可以用自己已经承诺的 AWS 用量来抵扣 Grafana Cloud 的采购费用。

> 💡 **译注**：AWS Marketplace 这类云市场之所以重要，不是因为它改变了产品能力，而是因为它绕开了企业采购里最耗时的一段流程——新供应商准入（vendor onboarding）、独立合同、独立发票、独立预算审批。把费用并入既有的 AWS 账单，意味着这笔支出可以直接消耗企业已经承诺的年度云支出额度，走通财务的路径从「几周」缩短到「几次点击」。对 SaaS 厂商来说，这也是进入大型企业最现实的渠道之一。

除支持 metrics、logs、traces 之外，[AWS Marketplace 上的 Grafana Cloud](https://grafana.com/products/cloud/marketplaces/aws-marketplace/?pg=blog&plcmt=body-txt) 还可以扩展出性能与负载测试能力（[Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt)），以及事件响应与事件管理能力（[Grafana Incident](https://grafana.com/products/incident/?pg=blog&plcmt=body-txt) 与 [Grafana OnCall](https://grafana.com/products/oncall/?pg=blog&plcmt=body-txt)）。组织也可以利用任意数量的[数据源插件](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt) —— 包括 [Amazon CloudWatch](https://grafana.com/blog/2021/11/17/2021/11/17/grafana-aws-cloudwatch-integration/?pg=grafana-cloud-aws-marketplace-announcement&plcmt=in-text)、Amazon Athena、Amazon OpenSearch Service、Amazon Redshift、Amazon Timestream 与 AWS X-Ray 这些 AWS 自家的服务，也包括 Elasticsearch、Graphite、InfluxDB 这些第三方工具 —— 从而在 Grafana Cloud 里为所有数据构建一个强大的集中式视图。

有了这一新供给方式，Grafana 用户现在可以在所有主流云厂商那里获取全托管的 Grafana Cloud 可观测性栈。除了 [AWS Marketplace](http://aws.amazon.com/marketplace/pp/prodview-anxuqzhheaoya)，Grafana Cloud 也已上架 [Microsoft Azure Marketplace](https://azuremarketplace.microsoft.com/en-gb/marketplace/apps/grafana-labs.grafana-cloud?tab=Overview) 与 [Google Cloud Marketplace](https://console.cloud.google.com/marketplace/details/grafana-public/grafana-cloud)。此外，Grafana Labs 还与[腾讯云](https://www.tencentcloud.com/products/tcmg)以及[阿里云](https://grafana.com/about/press/2021/09/14/grafana-labs-and-alibaba-cloud-bring-pervasive-visualization-and-dashboarding-to-asia-pacific-region/?pg=grafana-cloud-aws-marketplace-announcement&plcmt=in-text)建立了合作，在亚太地区提供托管版 Grafana 产品。

今天，Grafana 的[活跃安装量已超过一百万套](https://grafana.com/blog/2022/11/23/grafana-crosses-1-million-mark-for-active-instances/?pg=grafana-cloud-aws-marketplace-announcement&plcmt=in-text)并仍在增长，作为全球范围内运维 dashboard 技术与可观测性前端的事实选择，Grafana 的受欢迎程度持续上升。

「我们总是被看到的用例所启发，被大家用 Grafana 解决的那些有趣问题所启发，被[社区]从各种不同数据库里可视化出来的那些有趣数据所启发。」Grafana Labs CEO 兼联合创始人 Raj Dutt 在 [GrafanaCONline 2022 的主题演讲](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt)中这样说。

Grafana Labs 的核心使命之一，一直是「用户在哪里，我们就出现在哪里」，让用户能把 Grafana 部署在对他们基础设施最合理的地方 —— 无论是一台本地服务器，还是某个主流公有云平台。

「我们持续演进各种合作关系，为用户创造简单路径，让他们无论身在何处都能连上 Grafana 的产品。」Grafana Labs 企业发展副总裁 Ash Mazhari 说。「上架 AWS Marketplace 对我们来说是自然的一步，为云端客户提供无摩擦的选项；我们期待在这段关系上继续建设，为共同的客户带来更强的可观测性能力。」

---

## 总结

- **这次变化属于渠道而非功能**：Grafana Cloud 的技术形态没变，变的是 AWS 客户获取它的方式——云市场下单、账单合并、可用云承诺抵扣。
- **采购摩擦的消除会直接转化为采用率**：在企业里，走过供应商准入往往比一次 POC 更慢；把产品放进已有账单里，等于提前消除了采购环节最大的时间成本。
- **AWS 原生数据源是差异化点**：CloudWatch、Athena、Redshift、Timestream、X-Ray 等插件让 Grafana Cloud 能直接复用企业在 AWS 上已有的遥测数据，而不要求先迁移。
- **三云齐备 + 亚太合作**：AWS、Azure、GCP 三个市场加上腾讯云、阿里云的合作，说明这一阶段的重点是把「在哪都能买到」这件事补齐。
- 一句话概括：一条渠道公告，讲的却是可观测性产品如何真正进入大型企业的财务与采购流程。
