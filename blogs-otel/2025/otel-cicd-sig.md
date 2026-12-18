# OpenTelemetry 正向 CI/CD 可观测性扩展

> 原文标题：OpenTelemetry Is Expanding Into CI/CD Observability
> 原文链接：<https://opentelemetry.io/blog/2025/otel-cicd-sig/>
> 发布日期：2024-11-04

---

## 核心要点

- OpenTelemetry 正式将可观测性标准扩展到 CI/CD 领域
- 这是 CI/CD Observability SIG 多年努力的成果，旨在为碎片化的 CI/CD 工具链提供统一的遥测"语言"
- 标准化的语义约定使得跨工具的统一监控成为可能，简化了工具迁移和多工具集成
- CI/CD 可观测性对于高效可靠地发布软件至关重要，直接影响 DORA 指标（如变更前置时间、部署失败恢复时间）
- 通过将可观测性集成到 CI/CD 工作流，团队可以实时监控管道健康和性能，发现瓶颈并持续改进

## 导读

OpenTelemetry 正式将可观测性标准扩展到 CI/CD 领域；这是 CI/CD Observability SIG 多年努力的成果，旨在为碎片化的 CI/CD 工具链提供统一的遥测"语言"；标准化的语义约定使得跨工具的统一监控成为可能，简化了工具迁移和多工具集成。全文分 8 个小节展开。

---

LLMS 索引：[llms.txt](https://opentelemetry.io/llms.txt)

---

多年来我们一直在谈论需要一种通用"语言"来上报和观测 CI/CD 流水线，终于，我们看到这种语言的最初一些"词汇"进入了可观测性的"字典"——[OpenTelemetry 开放规范](https://opentelemetry.io/docs/specs/otel/)。随着 OpenTelemetry [语义约定](https://opentelemetry.io/docs/specs/semconv/) v1.27.0 的最新发布，你可以找到[用于上报 CI/CD 流水线的指定属性](https://opentelemetry.io/docs/specs/semconv/registry/attributes/cicd/)。

这是 [OpenTelemetry 内 CI/CD 可观测性特别兴趣组（SIG）](https://github.com/open-telemetry/community/blob/514a684953f114217c7b673471969b3ddec5f3a2/projects/completed-projects/ci-cd.md?from_branch=main) 辛勤工作的成果。在第一阶段达成这一核心里程碑之际，我们认为是时候向世界分享了。

## 工程师需要对其 CI/CD 流水线进行可观测

[CI/CD 可观测性](https://medium.com/@horovits/fcc6c10c4987) 对确保软件高效、可靠地发布到生产环境至关重要。运作良好的 CI/CD 流水线通过缩短 [Lead Time for Changes 这一 DORA 指标](https://horovits.medium.com/improving-devops-performance-with-dora-metrics-918b9604f8e2?link-check=no&last-validated=2026-08-28)，并支持快速识别和解决故障或不稳定流程，直接影响业务成果。通过把可观测性集成到 CI/CD 工作流中，团队可以实时监控流水线的健康和性能，洞察瓶颈与需要改进之处。

复用生产环境监控中那些久经考验的工具，组织可以把可观测能力延伸到发布周期，培养一种端到端的软件交付方法。无论开源还是专有工具，在为 CI/CD 流水线选择可观测性工具链时都不必另起炉灶。

## 标准化的需求

然而，CI/CD 工具的多样性给实现一致的端到端可观测性带来了挑战。每种工具都有自己上报流水线执行状态的方式、格式和语义约定，工具链中的碎片化会阻碍无缝监控。工具之间的迁移变得痛苦，因为需要重新实现现有的仪表盘、报表和告警。

当你需要以统一方式监控发布流水线中涉及的多个工具时，情况变得更加棘手。这正是[开放标准与规范变得关键](https://horovits.medium.com/the-rise-of-open-standards-in-observability-highlights-from-kubecon-13694e732c97?link-check=no&last-validated=2026-08-28)之处。它们创造了一种通用的统一语言——与工具和厂商无关，实现跨工具的连贯可观测性，让团队能对 CI/CD 流水线性能保持清晰、全面的视图。

标准化对于创建上文提到的语义约定（上报流水线中发生情况的语言）是必要的。标准化对于这些上报如何在系统中传播同样必要——例如流水线执行期间派生进程时。这促使我们推动使用环境变量在进程间进行 context 与 baggage 传播的标准化，这是另一个近期获批并合并的重要里程碑。

> 💡 **译注**：Context Propagation（上下文传播）指在进程/服务边界之间传递 trace 上下文（如 `traceparent`）和 baggage（键值对）。在 CI/CD 场景中，流水线会派生多个子进程（如 shell → 构建工具 → 测试），需要把 trace 信息沿着进程链传递下去，否则各进程的 span 会落入不同的 trace。

## OpenTelemetry：CI/CD 可观测性规范的天然归属

这一认知促使我们寻找制定规范的正确途径。OpenTelemetry 作为遥测生成与采集的标准应运而生。OpenTelemetry 规范正是为这一问题而生：创建通用、统一、厂商中立的遥测规范。而云原生计算基金会（CNCF）的支持确保它保持开放和厂商中立。作为 OpenTelemetry 的长期拥护者，把它扩展到这一重要 DevOps 用例顺理成章。

几年前我们以 [OpenTelemetry 扩展提案（OTEP #223）](https://github.com/open-telemetry/oteps/pull/223) 起步，提出把 OpenTelemetry 扩展到 CI/CD 可观测性用例的想法。与此同时，我们在 CNCF Slack 上开通了频道，聚集志同道合者并开始头脑风暴它应该是什么样子。频道不断壮大，我们很快发现这一问题在许多组织中都普遍存在。

在技术监督委员会和 CNCF 其他成员的反馈下，我们走上了请求在 OpenTelemetry 语义约定 SIG（简称 SIG SemConv）下成立专门工作组之路。在他们的支持下，我们[正式启动了 CI/CD 可观测性 SIG](https://github.com/open-telemetry/community/blob/514a684953f114217c7b673471969b3ddec5f3a2/projects/completed-projects/ci-cd.md?from_branch=main)，把之前 Slack 群组的讨论和目标正式化。

## OpenTelemetry 的 CI/CD 可观测性 SIG

自 2023 年 11 月起，SIG 一直与多家公司和开源项目的专家合作，积极开发围绕 CI/CD 可观测性的语义标准。成立之初，我们决定在 2024 年聚焦几个关键领域：

- 跨 CI/CD 系统的一组初始通用属性。
- 开发原型，包含整体性和信号专有属性。
- 推进把环境变量作为 context 传播器加入 OpenTelemetry 规范的提案（OTEP #258）。
- 在 OpenTelemetry 约定与 [CDEvents](https://cdevents.dev/docs/) 和 [Eiffel](https://eiffel-community.github.io/) 之间架桥的策略。

起初，我们的 SIG 在每周一的更大语义约定工作组会议期间开会。这为我们研究并讨论如何实现路线图目标提供了好机会。这也让我们结识了更大 OpenTelemetry 社区的许多成员，就设计征求意见并获得方向指引。OpenTelemetry 语义约定工作组对 CI/CD 倡议给予了极大支持。

在完成并发布初始里程碑（见下文）后，我们的 SIG 获得了在 [OpenTelemetry 日历](https://github.com/open-telemetry/community#calendar) 上每周四 06:00 PT 的[专属会议时段](https://github.com/open-telemetry/community/pull/2293)。小组在此讨论当前和未来工作，之后再到周一的更大语义约定会议上汇报。在我们继续推动这一关键标准化领域前进的过程中，非常期待社区持续的支持与参与。

## CI/CD 已成为最新 OpenTelemetry 语义约定的一部分

经过数月的迭代与反馈，[第一组语义约定已合并](https://github.com/open-telemetry/semantic-conventions/pull/1075) 到 v1.27.0 版本。这一变更在 `CICD`、`artifacts`、`VCS`、`test` 和 `deployment` 命名空间下引入了第一组 CI/CD 基础语义。这对 CI/CD 可观测性 SIG 和整个行业都是一个重要里程碑。这为我们小组其他目标的落地奠定了基础。

但这到底意味着什么？它提供了什么价值？让我们用两个命名空间的真实案例来说明。

### 从版本控制系统（VCS）追踪发布修订

[版本控制系统（VCS）属性](https://opentelemetry.io/docs/specs/semconv/registry/attributes/vcs/) 覆盖 VCS 中常见的多个领域，如 refs 和 changes（pull/merge request）。`vcs.repository.ref.revision` 属性是关键元数据。当 GitHub、GitLab 等版本控制系统发出事件时，它们现在可以携带这一语义合规属性。这意味着在集成代码、发布并部署到环境时，系统可以包含该属性，更容易跨边界追踪代码修订。一旦部署失败，你可以快速查看代码修订并追溯到有问题的发布。该属性实际上也是 [DORA 指标](https://dora.dev/guides/dora-metrics-four-keys/) 的关键元数据，用于计算 Change lead time 和 Failed deployment recovery time。

### 用于供应链安全、与 SLSA 规范对齐的 Artifacts

[artifact 属性命名空间](https://opentelemetry.io/docs/specs/semconv/registry/attributes/artifacts/) 在首次实现中包含多个属性。其中一个关键属性集覆盖了 [attestations](https://slsa.dev/attestation-model)，与 [SLSA](https://slsa.dev/spec/v1.0/about) 模型紧密对齐。这真是可观测性与软件供应链安全之间首次建立直接联系。考虑 SLSA 定义的如下[供应链威胁模型](https://slsa.dev/spec/v1.0/threats)：

<figure class="figure"><img src="/blog/2025/otel-cicd-sig/SLSA-supply-chain-model.png"><figcaption>
			<p>
						<a href="https://github.com/slsa-framework/slsa?tab=License-1-ov-file">SLSA Community Specification License 1.0</a></p>
	</figcaption>
</figure>

下图示意了 SLSA 供应链模型中各阶段与遥测属性的关系：

```
   源码                构建                      制品                   部署
   ┌─────┐  Source     ┌──────┐  Build           ┌──────┐  Deploy        ┌──────┐
   │ VCS │─ref/rev────▶│ Build│─artifact+purl───▶│ Reg. │─digest+attest─▶│ Prod │
   │     │  commit     │      │  attestation     │      │  deploy info   │      │
   └─────┘             └──────┘                  └──────┘                └──────┘
   vcs.*               cicd.*                    artifact.*               deployment.*
```

这些新的 artifact 和 attestation 属性帮助实时观测上图模型中的事件序列。实际上，当前已存在和未来将添加的约定，让安全与平台工程等核心软件交付能力之间能够通过可观测性语义实现互操作。

## CI/CD 可观测性工作组的后续工作

如前所述，我们达成的第一个主要里程碑是把 OTEP 扩展语义约定的新属性合并，现已成为 OpenTelemetry 语义约定最新版本的一部分。

第二个重要里程碑是关于环境变量上下文传播的 [OTEP #258](https://github.com/open-telemetry/oteps/pull/258)，刚刚获批并合并。该 OTEP 为编写规范奠定了基础。

在初始里程碑取得进展后，我们更新了 [2024 年剩余时间的 CI/CD 可观测性 SIG 里程碑](https://github.com/open-telemetry/community/blob/514a684953f114217c7b673471969b3ddec5f3a2/projects/completed-projects/ci-cd.md?from_branch=main)。我们的目标是年底前尽可能完成更多已定义的里程碑。尤其聚焦于：

- 添加[版本控制系统的指标约定](https://github.com/open-telemetry/semantic-conventions/pull/1383)。
- 在 CI/CD 系统中构建追踪原型（如 ArgoCD、GitHub、GitLab、Jenkins）。
- 让 [OTEP #258](https://github.com/open-telemetry/oteps/pull/258) 准备好实施，以便加入规范。
- 向注册表添加更多属性，覆盖更多领域，例如：
  - [软件故障事件](https://github.com/open-telemetry/semantic-conventions/issues/1185)
  - [CI/CD runner 相关系统属性](https://github.com/open-telemetry/semantic-conventions/issues/1184)
- 开始 trace 和 event（log）信号专有工作，为与其他规范的互操作架桥。
- 采纳 [Entity 和 Resource OTEP](https://github.com/open-telemetry/oteps/pull/264) 的变更。
- [启用厂商专有扩展](https://github.com/open-telemetry/semantic-conventions/issues/1193)。
- 面向语义采纳的开源社区外联策略。

以上所述只是开始！我们在 [CICD 项目看板](https://github.com/orgs/open-telemetry/projects/79) 上定义了大量工作，且工作正在进行中！我们将继续迭代为 2024 年剩余时间设定的上述里程碑。以下几项值得关注：

- 版本控制系统指标——DORA 的领先指标
- 来自 GitHub Actions 和 Audit Logs 的 trace
  - 特别感谢让这一组件成为可能的以下人员：
    - Tyler Helmuth – Honeycomb
    - Andrzej Stencel – Elastic
    - Curtis Robert – Splunk
    - Justin Voss
    - Kristof Kowalski – Anz Bank
    - Mike Sarahan – Nvidia
- 在 GitLab 中实现的对应版本 GitHub Receiver 组件

以及更多！

## 扩展 OpenTelemetry 需要群策群力

哇，要做的事情真不少！这个 SIG 几乎肯定会延续到 2025 年。标准很难，但不可或缺。而我们有幸有这些了不起的人作为 SIG 成员，为这些标准做贡献！你可能会问都有谁？

首先，我们要感谢 OpenTelemetry 领导委员会的关键成员，他们大力支持了我们迄今所做的工作，并将继续支持。

来自 OpenTelemetry 技术委员会的有两位核心赞助人：来自 Lightstep 的 Carlos Alberto 和来自 Google 的 Josh Suereth。Carlos 和 Josh 一直大力支持 CI/CD 工作，引导我们走过所需的流程和细节。

来自 OpenTelemetry 治理委员会的有来自 Microsoft 的 Trask Stalnaker 作为出色的盟友，以及来自 Skyscanner、现任联络人的 Daniel Blanco。Trask 和 Daniel 在支持 SIG、让我们在 OpenTelemetry 社区拥有自己的会议方面功不可没。

除他们之外，我们还得到了以下关键人士的重大反馈、支持和贡献：

- Yuri Shkuro – Jaeger 创造者，OpenTelemetry 联合创始人
- Andrea Frittoli – Tekton CD 维护者，CDEvents 联合创造者，IBM
- Emil Bäckmark – CDEvents 和 Eiffel 维护者，Ericsson
- Magnus Bäck – Eiffel，Axis Communications
- Liudmila Molkova – Microsoft
- Christopher Kamphaus – Jemmic，Jenkins
- Giordano Ricci – Grafana Labs
- Giovanni Liva – Dynatrace，Keptn
- Ivan Calvo – Elastic，Jenkins
- Armin Ruech – Dynatrace
- Michael Safyan – Google
- Robb Kidd – Honeycomb
- Pablo Chacin – Grafana Labs
- Alexandra Konrad – Elastic
- Alexander Wert – Elastic
- Joao Grassi – Dynatrace
- DJ Gregor – Discover

要列出的人真不少！我们非常感谢每一位支持这一倡议并助其落地的人！制定行业级标准需要相当多的思考能力和时间。难题就是难，但这些人迎难而上，让可观测性和 CI/CD 系统的世界变得更好、更可互操作！

## 加入工作组讨论并发挥作用

想了解更多？想参与塑造 CI/CD 可观测性？

我们邀请开发者和实践者参与讨论、贡献想法，帮助塑造 CI/CD 可观测性和 OpenTelemetry 语义约定的未来。讨论在 [CNCF Slack](https://slack.cncf.io/) 工作区的 `#otel-cicd` 频道进行，你也可以在本文提到的任何 GitHub issue 上发表意见，并参加 CI/CD SIG 每周四 06:00 PT 的[每周电话会议](https://github.com/open-telemetry/community/#sig-cicd)。

_本文的一个版本也[发布在 CNCF 博客上][appears on the CNCF blog]。_

[appears on the CNCF blog]: <https://www.cncf.io/blog/2024/11/04/opentelemetry-is-expanding-into-ci-cd-observability/>

---

## 总结

**关键结论**

- OpenTelemetry 正式将可观测性标准扩展到 CI/CD 领域
- 这是 CI/CD Observability SIG 多年努力的成果，旨在为碎片化的 CI/CD 工具链提供统一的遥测"语言"
- 标准化的语义约定使得跨工具的统一监控成为可能，简化了工具迁移和多工具集成

**行文脉络**

- 工程师需要对其 CI/CD 流水线进行可观测
- 标准化的需求
- OpenTelemetry：CI/CD 可观测性规范的天然归属
- OpenTelemetry 的 CI/CD 可观测性 SIG
- CI/CD 已成为最新 OpenTelemetry 语义约定的一部分
- CI/CD 可观测性工作组的后续工作
- 扩展 OpenTelemetry 需要群策群力
- 加入工作组讨论并发挥作用

*（本段由正文结构与核心要点自动整理。）*
