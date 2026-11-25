# OpenTelemetry Collector 完成 Fuzzing 审计

> 原文标题：OpenTelemetry Collector Completes Fuzzing Audit
> 原文链接：<https://opentelemetry.io/blog/2024/fuzzing-audit-results/>
> 发布日期：2024（文中未明确完整日期）

---

## 核心要点

- OpenTelemetry 宣布完成由 CNCF 赞助、Ada Logics 公司执行的 Collector 模糊测试审计
- 这次审计是 OpenTelemetry 项目的重要里程碑，确保了 Collector 的安全性和可靠性
- 截至文章发布时，这些测试在 OSS-Fuzz 平台上运行良好，尚未检测到崩溃
- 即使审计完成，模糊测试仍在持续运行，确保项目的持续可靠性

## 导读

OpenTelemetry 很高兴地宣布，Collector 的 fuzzing 审计已由 [CNCF 赞助](https://contribute.cncf.io/resources/project-services/audits/)、并由 [Ada Logics](https://adalogics.com/) 完成执行。本次审计是 OpenTelemetry 项目的一项重要进展，确保 Collector 对用户的安全性与可靠性。（全文分 4 个小节展开。）

---

## 什么是 fuzzing？

Fuzzing（模糊测试）是一种测试技术：用大量伪随机输入执行某个 API，并观察其行为。由于在发现安全漏洞和可靠性问题上的实证效果，该技术日益流行。fuzzing 最初主要针对内存不安全语言实现的软件，效果最显著；但近年来也已扩展到内存安全语言。

多年来，CNCF 一直对其生态投入 fuzzing。该测试已在广泛使用的项目中发现了大量安全漏洞，例如 Helm（CVE-2022-36055、CVE-2022-23524、CVE-2022-23526、CVE-2022-23525）、Notary 项目（CVE-2023-25656）、containerd（CVE-2023-25153）、Crossplane（CVE-2023-28494、CVE-2023-27483）和 Flux（CVE-2022-36049）。

> 💡 **译注**：**Fuzzing（模糊测试）** 通过自动生成大量异常/随机输入喂给被测程序，观察其是否崩溃或表现出未定义行为，从而发现潜在的内存安全漏洞与边界缺陷。**CVE**（Common Vulnerabilities and Exposures）是公开披露的网络安全漏洞编号。

## OSS-Fuzz

为启动审计，Ada Logics 审计员把 OpenTelemetry Collector 接入了 [OSS-Fuzz](https://github.com/google/oss-fuzz)。OSS-Fuzz 是 Google 向关键开源项目免费提供的服务，每周会用富余资源多次运行项目的 fuzzer。若 OSS-Fuzz 发现崩溃，会通知项目；随后会检查项目是否已在 upstream 修复崩溃，若是则标记为已修复。整个工作流在 Google 的 fuzzing 基础设施上持续运行，背后有数千 CPU 核支撑。这些测试资源远超开发者或恶意威胁方所能调动的规模。

## 测试

Ada Logics 团队把 OpenTelemetry 接入 OSS-Fuzz 后，下一步是为 OpenTelemetry Collector 编写一批 fuzz 测试。审计员为 Collector 的核心组件，以及 `opentelemetry-collector-contrib` 仓库中的若干 receiver 和 processor 共编写了 49 个 fuzz 测试。

这些 fuzz 测试持续运行，审计团队同时观察其在生产中的健康状况。fuzzing 审计完成时，OSS-Fuzz 平台上的 49 个 fuzz 测试均健康。

为确保持续可靠，尽管审计已完成，Collector 上的 fuzz 测试仍会继续运行。

## 目前结果

Collector 的 fuzz 测试仍在进行中，项目的后续改动也会被测试。截至本文发布时，未检测到任何崩溃。

但工作尚未结束！Ada Logics 团队把 Collector 的 fuzzing 配置打造成了参考实现，供其他 OpenTelemetry 子项目据此建立自己的 fuzz 测试，从而为整个项目带来更高的稳定性。

欲深入了解审计过程，请见 [已发布的总结](https://github.com/open-telemetry/community/blob/7e33a8732fb251462808838108c8779f33930669/reports/ADA_Logics-collector-fuzzing-audit-2024.pdf?from_branch=main)。

下图示意 OSS-Fuzz 的持续 fuzzing 工作流：

```
  OpenTelemetry Collector                    OSS-Fuzz (Google 基础设施)
  ┌──────────────────────┐                  ┌─────────────────────────────┐
  │ 核心组件 / receivers │  49 个 fuzz 测试  │ 每周多次运行 fuzzer          │
  │ / processors         │ ───────────────▶ │ (数千 CPU 核)               │
  │ + fuzz tests         │                  │                             │
  └──────────────────────┘                  │   发现崩溃 → 通知项目        │
                                            │   upstream 已修复 → 标记已修 │
                                            └─────────────────────────────┘
```

---

## 总结

**关键结论**

- OpenTelemetry 宣布完成由 CNCF 赞助、Ada Logics 公司执行的 Collector 模糊测试审计
- 这次审计是 OpenTelemetry 项目的重要里程碑，确保了 Collector 的安全性和可靠性
- 截至文章发布时，这些测试在 OSS-Fuzz 平台上运行良好，尚未检测到崩溃

**行文脉络**

- 什么是 fuzzing？
- OSS-Fuzz
- 测试
- 目前结果

*（本段由正文结构与核心要点自动整理。）*
