# 推出全新的 ClickHouse OSS 信任中心

> 原文标题：Introducing Our New ClickHouse OSS Trust Center
> 原文链接：https://clickhouse.com/blog/introducing-the-clickhouse-oss-trust-center
> 发布日期：2024-06-18
> 原文作者：Leticia Webb

---

## 核心要点

- ClickHouse 为开源版本（OSS）新建了独立的 Trust Center，与 2022 年上线的 ClickHouse Cloud Trust Center 并列，作为漏洞赏金计划、策略与配置链接的一站式入口。
- 订阅者能收到漏洞修复通知；其中高风险、修复复杂的漏洞会走新设立的 **Embargo Notification Program**，在信息公开前先给订阅者预告。
- 漏洞管理流程有明确时限：收到通知后 **5 个工作日内**启动调查，确认后先理解与分级，再排优先级。
- 低风险、修复直接的漏洞走常规路径：记入安全变更日志、更新公开仓库、签发 CVE 记录。
- ClickHouse 是 **CVE Numbering Authority（CNA）** 计划的参与者，能自行签发 CVE 并保证描述与修复指引清晰。
- 订阅与退订都是自助的，入口在 `trust.clickhouse.com`。

## 导读

安全沟通做得好不好，往往在出事那一刻才被检验：用户能不能第一时间知道、知不知道该做什么、信息够不够清楚。ClickHouse 早在 2022 年就为托管服务建了 Cloud Trust Center，但开源用户走的是另一条路径。这篇短文宣布 OSS Trust Center 上线，把漏洞赏金、安全策略、推荐配置和漏洞通知收拢到一个入口，并说明了其背后的漏洞管理节奏——5 个工作日内启动调查、低风险走常规披露、高风险走禁运期预告，以及作为 CNA 自行签发 CVE 的定位。对自建 ClickHouse 的团队来说，值得花两分钟订阅一下。

![ClickHouse OSS 信任中心页面](https://clickhouse.com/uploads/Screenshot_2024_06_18_at_4_57_03_PM_f038c417c5.png)

#### 引言

我们重视我们的开源社区，并正在采取措施改进安全沟通。我们在 2022 年上线了 ClickHouse Cloud Trust Center，它描述我们的安全控制措施、合规工作，并让客户可以订阅我们项目的更新。

今天，我们很高兴宣布推出一个支持 ClickHouse 开源软件（OSS）的 Trust Center！我们的 [ClickHouse OSS Trust Center](https://trust.clickhouse.com/?product=clickhouseoss) 是一个一站式入口，汇集了漏洞赏金计划、策略与配置的链接。我们还会利用这个 Trust Center 发送漏洞修复通知。

#### 订阅 ClickHouse OSS Trust Center 有哪些好处？

我们的 ClickHouse OSS 漏洞管理计划，让我们能够通过漏洞赏金计划、代码扫描以及贡献者的报告收到潜在漏洞的通知。我们在收到通知后的五（5）个工作日内启动调查。如果漏洞被确认，我们会努力完整地理解并对其进行分类，然后为其排定工作优先级。

> 💡 **译注**：这里的分流逻辑值得留意——「低风险走公开披露、高风险走禁运预告」是漏洞披露里最常见的做法。原因在于公告本身就是一种攻击面：一旦公开，所有人都能在补丁铺开之前反推出利用方式。禁运通知把「看得见」和「能利用」这两件事在时间上错开，让运维方先打完补丁。代价是这套机制只对「订阅了的用户」有效，所以对自建部署的团队来说，订阅不是可选项。

一旦通过修复或配置有了补救措施，我们可能会走几条路径告知社区。当修复方式直接、被利用的风险较低时，我们把修复加入安全变更日志、更新公开仓库，并签发一条 [Common Vulnerabilities and Exposures](https://www.cve.org/About/Overview)（CVE）记录。

更为复杂、被利用风险更高的修复，则适用于我们新的禁运通知计划（Embargo Notification Program）：我们会在信息对公众开放之前，向 Trust Center 订阅者提供预先通知。从禁运通知到把该问题加入变更日志并签发 CVE 的这些后续步骤之间，通常会有很短的时间窗口。

#### 禁运通知的目的是什么？

在漏洞尚未公开或未被广泛知晓、且利用行为对我们的开源用户构成高风险的情况下，我们希望给用户一个机会，在威胁行为者知道该问题存在之前就实施修复。加入禁运通知计划很容易，如果这些通知对你不再相关，退出也同样容易。

#### CVE 报告

为了尽可能广泛地提供漏洞信息，我们不仅通过 Trust Center 和开源仓库发布通知与修复，还很荣幸地参与了 [CVE Numbering Authority（CNA）](https://www.cve.org/PartnerInformation/ListofPartners/partner/ClickHouse)计划。我们确保漏洞信息通过 CVE 数据库提供，并带有清晰的描述与修复指引。我们也会关注被报告的相关 CVE，以确保分类、描述与修复的准确性。

#### 如何订阅

想了解更多或注册接收通知？请访问 [ClickHouse OSS Trust Center](https://trust.clickhouse.com/?product=clickhouseoss)。

## 总结

- **它是什么**：OSS 侧的 Trust Center，把漏洞赏金计划、安全策略、推荐配置和漏洞通知集中到一个可订阅的入口，与 2022 年的 Cloud 版并列。
- **什么时候会收到通知**：只有高风险、修复较复杂的漏洞才会走禁运期预告；低风险修复走常规路径——安全变更日志 + 公开仓库 + CVE。
- **时间承诺**：收到报告后 5 个工作日内启动调查，确认后先分级再排期。这是内部 SLA，不是修复完成时限，别把它当成「5 天出补丁」。
- **披露渠道**：Trust Center 订阅、开源仓库提交、CVE 数据库三条并行，ClickHouse 自己就是 CNA，因此 CVE 描述与修复指引由它自己保证质量。
- **建议动作**：自建 ClickHouse 的团队订阅 OSS Trust Center，把变更日志纳入升级前检查；订阅和退订都是自助的，成本极低。
- **一句话**：这次发布的重点不是某个新功能，而是把「安全信息怎么送到开源用户手里」这条路径补上了。
