# OpenTelemetry PHP 发布候选版本

> 原文标题：Opentelemetry PHP Release Candidate
> 原文链接：https://opentelemetry.io/blog/2023/php-rc-release/
> 发布日期：2023-08

---

## 核心要点

- OpenTelemetry PHP 团队宣布 opentelemetry-php 库达到 Release Candidate（候选版本）稳定性
- 这是 PHP 团队多年工作的成果，标志着 PHP 生态系统向 GA（正式发布）迈出重要一步
- 团队现在寻求社区在生产级工作负载下的测试反馈，以便在发现问题并修复后推进到 1.0.0 GA 版本
- 该版本支持 PHP 应用的 tracing、metrics 和 logs 三大信号，并通过 PECL 扩展提供自动插桩能力

## 导读

OpenTelemetry PHP 团队很高兴地宣布 [opentelemetry-php](https://github.com/open-telemetry/opentelemetry-php/) 库已进入发布候选（Release Candidate）稳定阶段。这一版本是 OpenTelemetry PHP 团队多年工作的结晶。感谢所有贡献者、测试者和集成者使此次发布成为可能。没有整个社区的帮助，我们绝不可能完成这次发布。（全文分 2 个小节展开。）

---

这是我们发布的第一个发布候选版本，旨在进一步征集社区反馈。此版本为 PHP 应用提供了 tracing、metrics 和 logs 支持，并可通过 [PECL 扩展](https://pecl.php.net/package/opentelemetry)进行自动插桩。我们将根据收到的 bug 报告继续完善库，并向正式发布（GA）迈进。

> 💡 **译注**：Release Candidate（RC，发布候选）是软件发布流程中的一个阶段，表示功能基本完备、接近最终发布但仍需社区验证的版本。GA（General Availability，正式发布）则标志着产品已达到生产可用状态。

## 接下来会怎样？

我们希望看到大家在类生产环境中测试代码。一旦我们有信心在大规模下正常运行并获得社区的积极反馈，我们将以 1.0.0 版本进入正式发布。

我们还计划根据社区反馈，将 [contrib 包](https://github.com/open-telemetry/opentelemetry-php-contrib/)推进到 RC 阶段，随后到 GA。

## 你能怎样帮助？

如果你是 OpenTelemetry PHP 新手，最好的起点是[入门文档](https://opentelemetry.io/docs/languages/php/getting-started/)。

我们正在寻找开发者在其 PHP 代码库中测试此插桩。我们乐于跟进可能出现的任何问题——请随时在我们的仓库 [GitHub issues](https://github.com/open-telemetry/opentelemetry-php/issues/) 中提 issue。也欢迎在以下任何仓库提交 Pull Request：

- [API/SDK](https://github.com/open-telemetry/opentelemetry-php/)
- [Contrib](https://github.com/open-telemetry/opentelemetry-php-contrib/)
- [Instrumentation](https://github.com/open-telemetry/opentelemetry-php-instrumentation/)

---

## 总结

**关键结论**

- OpenTelemetry PHP 团队宣布 opentelemetry-php 库达到 Release Candidate（候选版本）稳定性
- 这是 PHP 团队多年工作的成果，标志着 PHP 生态系统向 GA（正式发布）迈出重要一步
- 团队现在寻求社区在生产级工作负载下的测试反馈，以便在发现问题并修复后推进到 1.0.0 GA 版本

**行文脉络**

- 接下来会怎样？
- 你能怎样帮助？

*（本段由正文结构与核心要点自动整理。）*
