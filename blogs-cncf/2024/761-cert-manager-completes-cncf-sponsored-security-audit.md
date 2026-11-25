# cert-manager 完成 CNCF 赞助的安全审计

> 原文标题：cert-manager completes CNCF-sponsored security audit!
> 原文链接：https://www.cncf.io/blog/2024/03/18/cert-manager-completes-cncf-sponsored-security-audit/
> 发布日期：2024-03-18

---

## 核心要点

- 审计由 **CNCF 赞助**、[Ada Logics](https://adalogics.com/) 执行，2023 年底启动，目标是把 cert-manager 推进到 CNCF 的 graduated（毕业）阶段。
- 共提出 **8 个问题**：5 个 low、2 个 moderate、1 个 informational；截至 **v1.12.8、v1.13.4、v1.14.3** 已全部修复。
- 交付物不只是报告：审计团队把 cert-manager 接入了 Google 的 **OSS-Fuzz**，把一次性审计变成持续的模糊测试。
- 依赖侧用 **OpenSSF Scorecard** 打分，据此删掉了 **3 个依赖**，并开 issue（#6820）建立「新依赖评估策略」。
- 该审计是 cert-manager 毕业路上的**最后一个重大阻塞项**，项目方表示将在接下来几个月与 CNCF 推进毕业。

## 导读

安全审计公告通常没什么可读性，但这份值得看的是它的方法论：审计范围不只是代码，还包含开发流程、发布实践和依赖；威胁建模区分了「恶意贡献者」「集群内的用户」「来自公网不可信输入的调用者」三类攻击者；而最实用的一条产出是把项目接进 OSS-Fuzz，让漏洞检测从一次性活动变成常态机制。对任何准备申请 CNCF 毕业、或者正在给自己项目找安全审计的项目来说，这份公告提供了一个相当完整的工作清单。

---

2023 年底，cert-manager 项目启动了一次安全审计，由 [CNCF](https://www.cncf.io/) 赞助、[Ada Logics](https://adalogics.com/) 团队执行，这是 cert-manager 为在 CNCF 中[达到「毕业」状态](https://github.com/cncf/toc/pull/1212)所做持续努力的一部分。

本次工作的目标是评估 cert-manager 的代码质量，同时检查其开发与发布实践以及依赖情况。除此之外，审计团队还把 cert-manager 集成进了 Google 的 [OSS-Fuzz](https://github.com/google/oss-fuzz) 项目，以帮助持续发现缺陷。

团队评估了以下威胁来源：cert-manager 或其任何依赖的贡献者、cert-manager 所部署集群上的用户，以及 cert-manager 需要处理来自不可信互联网用户输入这一场景下的外部用户。

完整的威胁模型与相关方拆解见[完整报告](https://deploy-preview-1435--cert-manager-website.netlify.app/docs/announcements/AdaLogics-2023-cert-manager-audit-report.pdf)。

本次审计共提出 8 个问题，其中 5 个为低危、2 个为中危、1 个为信息性。截至 cert-manager v1.12.8、v1.13.4 和 v1.14.3，所有问题均已解决。

cert-manager 项目的依赖使用 [OpenSSF Scorecard](https://github.com/ossf/scorecard) 进行了评估。这个过程会从多个维度给仓库打分，从而勾勒出其维护状态与适用性。基于评估结果，有 3 个依赖已从 cert-manager 中移除。依赖的完整发现与评分见[完整报告](https://deploy-preview-1435--cert-manager-website.netlify.app/docs/announcements/AdaLogics-2023-cert-manager-audit-report.pdf)。

我们已经[开了一个 issue](https://github.com/cert-manager/cert-manager/issues/6820)，用于落实「新依赖出现时如何评估」的策略。

cert-manager 维护者团队特别感谢 [Ada Logics](https://adalogics.com/) 团队——尤其是 Adam Korczynski 和 David Korczynski——专业且顺利地完成了这次审计。

此外，项目当然也要感谢 CNCF 对本次审计的赞助，以及 [Venafi](https://venafi.com/) 赞助维护者的时间，用来响应并修复报告中的发现。

> 💡 **译注**：把「接入 OSS-Fuzz」与「跑一次审计」并列，是这份公告里最容易被低估的一点。人工审计的覆盖范围取决于审计师投入的工时，结束后漏洞检出能力就归零；而 OSS-Fuzz 是持续运行的模糊测试基础设施，它需要项目提供 fuzz target 并长期维护，反过来会逼着项目把「可被模糊测试的输入边界」显式化——对 cert-manager 这类要解析 X.509 证书、CSR、ACME 响应的项目，这个边界恰恰是最危险的地方。

这次安全审计是 cert-manager 通往毕业之路上的最后一个重大阻塞项，我们期待在接下来几个月里与 CNCF 紧密合作，努力达成这一目标！

---

## 总结

- **审计范围要写清边界才有意义**。这次评估同时覆盖代码质量、开发/发布实践和依赖三个维度，而不是只做静态扫描——对基础设施类项目而言，后两者往往才是真正的风险来源。
- **数字本身比结论更可信**。8 个问题、5 low / 2 moderate / 1 informational、修复于三个 patch 版本，这些细节让「审计通过」变成可核查的事实，而不是一句公关话术。
- **依赖是被当作资产来盘点的**。用 Scorecard 给依赖打分、据分数删掉 3 个依赖，再补一个「新依赖准入策略」的 issue，这条链路才是供应链安全的正确形状。
- **一次审计换不来长期安全**。真正的长效机制是 OSS-Fuzz 持续跑 + 依赖策略持续执行；报告只在发布那一刻有效。
- **对想毕业的项目**：安全审计是 CNCF 毕业的硬门槛之一，且需要赞助方（CNCF）与执行方（如 Ada Logics）排期，宜早规划；修复窗口最好落在已有维护分支的 patch 版本上，避免拖出大版本。
