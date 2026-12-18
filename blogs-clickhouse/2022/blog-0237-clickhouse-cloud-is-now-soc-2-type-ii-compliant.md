# ClickHouse Cloud 现已通过 SOC 2 Type II 合规认证

> 原文标题：ClickHouse Cloud is now SOC 2 Type II Compliant
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-is-now-soc-2-type-ii-compliant
> 发布日期：2022-11-29
> 原文作者：Leticia Webb

---

## 核心要点

- ClickHouse Cloud 通过 **SOC 2 Type II** 独立第三方审计，覆盖**安全性、可用性、处理完整性、机密性**四项 Trust Services Criteria。
- Type II 与 Type I 的关键差别在于**时间跨度**：它证明控制措施在一段时期内被持续执行，而非某一天的快照。
- 审计方为 **Prescient Assurance**；系统描述按客户实际需要定制，用平实语言描述环境，并给出针对「在云上跑 ClickHouse」这一场景定制设计的控制项。
- 所有控制项的明文描述、合规报告副本、关键功能的相关资料都放在 **[Trust Center](https://trust.clickhouse.com/)**，并支持提交自定义问卷。
- 面向实施/评审安全的人还提供 **[Security Companion Guide](https://trust.clickhouse.com/?itemUid=74d4cee1-4637-4da1-bdf0-8faf71ac3d9e)**，内含可用设置项与一张**共享责任矩阵**（谁管什么）。
- 这份报告的意义是「采购闸门」：安全与合规团队可以用它直接完成供应商准入，而不必再等自建方案。

## 导读

这篇短文解决的是一个很具体的阻塞点：很多团队想用托管 ClickHouse，但卡在公司安全评审上。文章用三段话讲清了三件事——SOC 2 Type II 到底证明了什么（不是有制度，而是长期一贯执行）、报告里有什么（按客户需要定制的系统描述与控制项）、以及去哪里拿（Trust Center 可自助请求副本）。对非合规背景的读者，最有用的是那句区分：Type I 是时点检查，Type II 才是持续有效的证明。如果你正要把这份报告交给安全团队，文中还指了 Security Companion Guide 这条捷径。

---

![SOC 2.png](https://clickhouse.com/uploads/SOC_2_1a99b636eb.png)

我们为数据而存在。数据给我们洞察，帮我们讲出有说服力的故事，驱动创新。我们开发 [ClickHouse Cloud](https://clickhouse.com/cloud)，是为了把世界上最快的数据库放到你指尖，让你能做出最好的工作，而不必操心交付可靠基础设施所伴随的一切琐事。正因如此，我们很高兴宣布：ClickHouse Cloud 现已通过 SOC 2 Type II 合规认证！

## 这对你意味着什么？

如果你之前因为需要向安全与合规团队证明 ClickHouse Cloud 满足他们的要求而迟迟没有注册，那这条消息就是给你的！

## SOC 2 Type II 是什么？

SOC 2 Type II 是一份独立的第三方鉴证，证明我们在你的 ClickHouse Cloud 环境的**安全性、可用性、处理完整性与机密性**方面，达到了我们向你做出的承诺。它表明我们不仅制定了策略与流程，而且在一段时间内于我们的环境中持续一致地执行了这些实践。

## 报告里有什么？

与其他完成 SOC 2 Type II 审计的组织一样，我们满足 [Trust Services Criteria](https://us.aicpa.org/content/dam/aicpa/interestareas/frc/assuranceadvisoryservices/downloadabledocuments/trust-services-criteria.pdf) 在安全性、可用性、处理完整性与机密性方面的严格要求。不过，我们多走了一步，让它不只是又一个打勾项。我们与审计方 [Prescient Assurance](https://www.linkedin.com/company/prescient-assurance/) 合作，让系统描述贴合客户的具体需要。其中用平实语言描述了我们的环境，并包含专门设计、量身定制的控制项——即「在云上运行 ClickHouse」的最佳实践方式。

> 💡 **译注**：SOC 2 的「系统描述」（system description）不是通用模板，它由被审计方自己撰写、审计方只负责核验其与实际环境一致。所以「按客户需要定制」这句话的实际含义是：ClickHouse 把云版特有的机制——多租户隔离、计算与存储分离后的数据边界、自动化升级流程——写进了控制项里，而不是套用一份 SaaS 通用描述。对采购方来说，这决定了报告的可用性：控制项描述得越贴近真实架构，安全团队越容易判断风险是否可接受。

## 想找具体内容？

我们 SOC 2 Type II 中包含的控制项也在 [Trust Center](https://trust.clickhouse.com/) 中有描述。该站点提供可搜索的控制项说明、合规报告副本、ClickHouse 关键功能的更多信息链接，以及在你需要更多信息时提交自定义问卷的能力。

如果你负责在 ClickHouse Cloud 内实施或评审安全，请看看我们的 [Security Companion Guide](https://trust.clickhouse.com/?itemUid=74d4cee1-4637-4da1-bdf0-8faf71ac3d9e)。它会带你过一遍可用的设置项，并附有一张共享责任矩阵，让你容易理解谁负责管理什么。

访问我们的 [Trust Center](https://trust.clickhouse.com/) 索取 SOC 2 Type II 的副本，把它分享给你的安全与合规团队。然后继续在 ClickHouse Cloud 里做了不起的事！

如果这已经消除了贵公司试用 ClickHouse Cloud 的障碍，那何不[现在就开始试用](https://clickhouse.cloud/signUp?loc=blog)！也可以[报名](https://clickhouse.com/company/events/clickhouse-workshop)我们免费 6 小时的培训工作坊，给你的 2023 年计划一个先发优势。

---

## 总结

- **SOC 2 Type II 证明的是「持续有效」**，不是「有制度」：它在一段观察期内检验控制措施是否一贯执行，Type I 只是某个时点的快照，二者在企业安全评审中的分量不同。
- **报告覆盖面**为安全性、可用性、处理完整性与机密性四项 Trust Services Criteria，审计方是 Prescient Assurance。
- **取用路径是自助的**：Trust Center 提供可搜索的控制项说明与报告副本请求，还可提交自定义问卷，省掉来回邮件。
- **实施侧有捷径**：Security Companion Guide 给出可用设置项清单与共享责任矩阵，能直接回答「哪些配置归客户管、哪些归 ClickHouse 管」。
- 容易踩的坑：这份报告解决的是**供应商准入**，不等于你的用法自动合规——共享责任矩阵里落在客户侧的部分（如访问控制、数据分级）仍需自己落实。
