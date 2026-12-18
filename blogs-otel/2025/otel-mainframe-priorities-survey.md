# OpenTelemetry on Mainframe 优先级调查

> 原文标题：OpenTelemetry on Mainframe Priorities Survey
> 原文链接：<https://opentelemetry.io/blog/2025/otel-mainframe-priorities-survey/>
> 发布日期：2025-02-04

---

## 核心要点

- 为了更好地理解大型机用户的优先级需求，SIG 发起了一项面向广泛受众的优先级调查
- 调查包含 20 个问题，预计耗时 15 分钟，完成后将公布结果和优先级活动列表
- 调查面向大型机用户、可观测性解决方案用户、开发者、SRE、应用负责人、架构师、DevOps 工程师等专业人士
- 调查结果将帮助 SIG 优先实施目标活动，如加速移植特定 SDK 到 z/OS、定义大型机平台的语义约定等

## 导读

为了更好地理解大型机用户的优先级需求，SIG 发起了一项面向广泛受众的优先级调查；调查包含 20 个问题，预计耗时 15 分钟，完成后将公布结果和优先级活动列表；调查面向大型机用户、可观测性解决方案用户、开发者、SRE、应用负责人、架构师、DevOps 工程师等专业人士。全文分 2 个小节展开。

---

LLMS 索引：[llms.txt](https://opentelemetry.io/llms.txt)

---

[OpenTelemetry](/) 项目与 [The Open Mainframe Project](https://openmainframeproject.org/) 于 2024 年初成立了 [SIG "OpenTelemetry on Mainframe"](https://github.com/open-telemetry/sig-mainframe)。我们的重点是在大型机（mainframe）上启用 OpenTelemetry，以改善端到端可观测性，并支持大型机参与混合云应用。**该 SIG 启动了一项新的[调查][survey]，诚邀您参与。**

## 背景

可观测性有许多定义，这里我们指的是对跨越多个落地区域（如公有云、私有云和大型机环境）的混合应用行为获取可操作的洞察。

OpenTelemetry 是一个被广泛采用的开源可观测性框架，旨在让高质量遥测数据（如 traces、metrics、logs）从任何来源到达任何目标。OpenTelemetry 仍是云原生计算基金会（CNCF）下第二活跃的项目。OpenTelemetry 项目社区在提供统一遥测采集、处理和分发的规范与实现方面付出了巨大努力。

鉴于 OpenTelemetry 项目的广度和大型机的复杂能力，作为 SIG 的贡献者，我们希望更好地了解在大型机上充分利用 OpenTelemetry 的优先级。我们寻求来自广泛大型机用户、可观测性解决方案用户、开发者、站点可靠性工程师、应用所有者、架构师、DevOps 工程师以及该领域其他专家的反馈。

[调查][survey] 的结果将帮助我们优先排序并实施有针对性的活动，以加速 OpenTelemetry 在大型机平台上的采用。这些活动可能包括加速把选定 SDK 移植到 z/OS 进行代码插桩，或为平台的特定方面定义语义约定（Semantic Conventions）。调查完成后，我们将在 OpenTelemetry 项目和 The Open Mainframe Project 的网站上发布结果和优先级活动清单。

> 💡 **译注**：Mainframe（大型机）是用于高吞吐量事务处理的企业级计算平台（典型如 IBM z/OS 系统）。大型机至今仍在银行业、航空业等核心系统中广泛使用，但与现代云原生可观测性生态脱节，这正是此 SIG 要解决的问题。

## 参与调查

[调查][survey] 分为两部分。第一部分收集你的角色和背景信息。第二部分收集你的组织在大型机上启用 OpenTelemetry 的优先级。回答这 20 个问题大约需要 15 分钟。我们感谢你投入调查的时间，期待收到你的反馈！

我们邀请你参与[调查][survey]。想进一步了解 OpenTelemetry on Mainframe SIG 的工作，请在 [CNCF Slack](https://slack.cncf.io/) 的 [#otel-mainframes](https://cloud-native.slack.com/archives/C05PXDFTCPJ) 加入讨论。

_本文的一个版本[最初发布][originally posted]在 Open Mainframe Project 博客。_

[originally posted]: <https://openmainframeproject.org/blog/opentelemetry-on-mainframe-priorities-survey/>
[survey]: https://www.surveymonkey.com/r/HGTD2KJ

---

## 总结

**关键结论**

- 为了更好地理解大型机用户的优先级需求，SIG 发起了一项面向广泛受众的优先级调查
- 调查包含 20 个问题，预计耗时 15 分钟，完成后将公布结果和优先级活动列表
- 调查面向大型机用户、可观测性解决方案用户、开发者、SRE、应用负责人、架构师、DevOps 工程师等专业人士

**行文脉络**

- 背景
- 参与调查

*（本段由正文结构与核心要点自动整理。）*
