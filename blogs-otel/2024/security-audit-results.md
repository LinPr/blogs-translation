# OpenTelemetry 安全审计报告发布

> 原文标题：OpenTelemetry Security Audit Published
> 原文链接：<https://opentelemetry.io/blog/2024/security-audit-results/>
> 发布日期：文中未注明

---

## 核心要点

- 发现 1 个 CVE：CVE-2024-36129（在审计发布前已修复）
- 5 条加固建议：提供安全加固指导
- 整体评价积极：审计人员指出源代码质量高，遵循安全最佳实践
- 验证了项目多年来的高质量工作

## 导读

全球数千个组织和数百万用户将 [OpenTelemetry](/) 作为其可观测性工具包的一部分。为此，作为项目我们有责任确保代码安全、稳定且高效。我们与 [OSTIF](https://ostif.org/) 和 [7ASecurity](https://7asecurity.com/) 合作，在[云原生计算基金会](https://www.cncf.io/)的支持下，近期对 OpenTelemetry Collector 以及 Go、Java、C# 和 Python 四个 SDK 进行了安全审计。

---

我们很高兴地宣布本次审计的发布及其结果。在本次审计发布之前，已识别并修复了一个 CVE（详见 [CVE-2024-36129](https://nvd.nist.gov/vuln/detail/CVE-2024-36129)），并提出了五项加固建议。总体而言，审计结果非常积极，审计方对源代码的高质量以及项目遵循的安全最佳实践给予了肯定。

本次审计的结论标志着我们在 CNCF 下一个成熟度阶段——毕业——的旅程上迈出了重要里程碑。未来几个月我们将有更多内容分享。OpenTelemetry 治理委员会和安全 SIG 还要亲自嘉奖 OpenTelemetry 的贡献者和维护者多年来高质量的工作。

> 💡 **译注**：CNCF 的毕业门槛里，「完成一次第三方安全审计并公开结果」几乎是硬性条件——它检验的不只是代码有没有漏洞，更是项目**是否具备响应漏洞的流程**：有没有安全策略、私有报告渠道、CVE 编号申请路径和披露时间线。这次审计只报出 1 个 CVE 且已修复，对毕业评审的价值远大于漏洞数量本身。

最后，我们要感谢以下个人和团体：

- SIG Security
- SIG Collector
- 7ASecurity
- OSTIF

你可以在 [OSTIF](https://www.ostif.org/otel-audit-complete/) 和 7A Security 博客上阅读更多关于本次审计的内容，或阅读[完整报告](https://7asecurity.com/reports/pentest-report-opentelemetry.pdf)。

---

## 总结

**关键结论**

- 发现 1 个 CVE：CVE-2024-36129（在审计发布前已修复）
- 5 条加固建议：提供安全加固指导
- 整体评价积极：审计人员指出源代码质量高，遵循安全最佳实践

*（本段由正文结构与核心要点自动整理。）*
