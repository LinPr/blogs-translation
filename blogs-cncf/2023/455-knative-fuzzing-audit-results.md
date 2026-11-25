# Knative 模糊测试审计结果

> 原文标题：Knative fuzzing audit results
> 原文链接：https://www.cncf.io/blog/2023/07/14/knative-fuzzing-audit-results/
> 发布日期：2023-07-14
> 原文作者：Adam Korczynski（Ada Logics）

---

## 核心要点

- 审计由 [Ada Logics](https://adalogics.com/) 执行，时间跨 2022 年末至 2023 年初的几个月，为 Knative 的 3 个子项目编写了 29 个 fuzzer。
- 29 个 fuzzer 只发现 1 个问题，且位于第三方依赖中，该问题已被修复——对 Knative 项目本身而言这是相当好的结果。
- 覆盖的三个子项目：Knative serving、Knative eventing、Knative pkg。
- 所有 fuzzer 都跑在 OSS-Fuzz 上，审计结束后仍持续运行；后续若发现新问题，OSS-Fuzz 会邮件通知 maintainer 并附上复现用例与堆栈。
- 改写的 roundtrip fuzzer 比 Kubernetes 上游版本快 3.5 倍，让 fuzzer 能在同样时间里探索更多代码。
- 审计还覆盖了 23 种资源类型的校验逻辑、eventing 的全部 scheduler 插件、eventing filter 的 `apply` API，以及若干处理 Knative 数据的第三方依赖。

## 导读

安全审计通常以「发现了多少漏洞」来交差，但模糊测试审计的价值恰恰可能在于「几乎什么都没发现」——前提是 fuzzer 真的覆盖到了目标代码并且会持续运行。这篇文章是 Knative 完成 fuzzing 审计后的公开汇报：审计方 Ada Logics 为三个子项目写了 29 个 fuzzer，最终只在第三方依赖里找到 1 个问题。文中值得注意的不是这个数字，而是背后的工程细节——为什么覆盖率引导的 fuzzer 能钻到人手测不到的分支、为什么必须接进 OSS-Fuzz 才算真正交付、以及把 roundtrip 测试提速 3.5 倍对 fuzzing 意味着什么。读完你能判断一次 fuzzing 审计「做得好不好」该看哪些指标。

---

Knative 很高兴地宣布完成其模糊测试（fuzzing）安全审计。审计由 [Ada Logics](https://adalogics.com/) 执行，是 CNCF [把模糊测试引入 CNCF 全景](https://www.cncf.io/blog/2022/06/28/improving-security-by-fuzzing-the-cncf-landscape)这一倡议的一部分。审计跨越 2022 年末与 2023 年初的数月时间，为 Knative 的 3 个子项目编写了 29 个 fuzzer。这些 fuzzer 在某个第三方依赖中发现了一个问题，该问题已被修复。

审计的完整报告见这里：[Knative Fuzzing Report](https://github.com/knative/docs/tree/main/reports/ADA-knative-fuzzing-audit-22-23.pdf)。

审计覆盖以下三个 Knative 子项目：

- [Knative serving](https://github.com/knative/serving)
- [Knative eventing](https://github.com/knative/eventing)
- [Knative pkg](https://github.com/knative/pkg)

## 模糊测试

模糊测试是一种软件测试方式：把伪随机数据喂给目标 API，以找出缺陷与安全问题。这些伪随机数据由模糊测试引擎生成，随着时间推移，引擎会构造出能触达更多代码的测试用例。引擎采用覆盖率引导（coverage-guided）的方式，利用每一轮的反馈来变异出新的测试用例。这类模糊测试被称为「覆盖率引导的模糊测试」，它在发现用内存安全语言与内存不安全语言实现的项目缺陷方面都很有效——包括托管在 CNCF 下的其他若干项目。最近，模糊测试就在 Notation-go 与 Crossplane 的 CNCF 资助审计中发现了安全漏洞。更多内容见：

- [Crossplane 模糊测试审计](https://www.cncf.io/blog/2023/03/24/crossplane-completes-fuzzing-security-audit/)
- [Notary 项目模糊测试审计](https://www.cncf.io/blog/2023/03/21/the-notary-project-completes-fuzzing-security-audit/)

> 💡 **译注**：「覆盖率引导」为什么关键？纯随机变异绝大多数输入会在参数校验层就被拒绝，永远走不到深层逻辑。引擎通过插桩记录每次执行命中了哪些分支，并把「让覆盖率提升」的输入保留进语料库（corpus），下一轮再从这些输入出发继续变异。这样 fuzzer 会像爬坡一样逐层深入——这也是为什么把 roundtrip 测试提速 3.5 倍有意义：同样的墙钟时间里能跑更多轮，爬坡更深。

下图是覆盖率引导 fuzzing 的闭环，注意反馈边来自「执行后新增的覆盖率」，而不是来自被测代码本身：

{{< figure src="/images/posts/cncf/455-knative-fuzzing-audit-results/01-fuzz-loop.svg"
    caption="覆盖率引导 fuzzing 的闭环：引擎从语料库变异出输入喂给目标 API，插桩统计命中分支，只有带来新覆盖率的输入才回到语料库。" >}}

## 对 Knative 做模糊测试

一个健壮的模糊测试套件，重要组成部分之一是确保 fuzzer 持续运行。Knative 的所有 fuzzer 都持续运行在 OSS-Fuzz 上——这是 Google 为关键开源项目提供持续、大规模资源以运行 fuzzer 的开放平台。Knative 的模糊测试审计从把 Knative 集成进 OSS-Fuzz 开始，随后审计人员把 fuzzer 加入这个集成。这让 fuzzer 在审计期间可以持续运行，并且在审计结束后仍将继续。

> 💡 **译注**：为什么「只在审计期间跑过一遍」的 fuzzer 价值有限？模糊测试的命中率依赖时间和语料积累，一次性跑几百小时和在 CI 里跑几年的差距是数量级的。接进 OSS-Fuzz 意味着项目不再自带基础设施、也不用担心算力预算，缺陷会在合入主干之后被自动发现——这才是把 fuzzing 从「审计交付物」变成「长期防线」的分界线。

审计期间开发的 fuzzer 覆盖了 Knative 生态的不同部分，包括但不限于：

- **资源校验**：Knative 的[校验 fuzzer](https://github.com/cncf/cncf-fuzzing/blob/6547f868d30a08f0f9f7d835a84d09f66944bb96/projects/knative/fuzz_validation.go) 会创建伪随机化的资源并测试其校验流程。该 fuzzer 覆盖 23 种不同资源类型的校验。
- **调度器插件**：Knative eventing 的[全部 scheduler 插件](https://github.com/knative/eventing/tree/main/pkg/scheduler/plugins/core)都被覆盖。
- **改进的 roundtrip fuzzer**：在本次审计之前，Knative 已有用于测试其自定义资源反序列化的模糊测试。它们跑的是 [Kubernetes 上游的 roundtrip 测试](https://github.com/kubernetes/kubernetes/blob/master/staging/src/k8s.io/apimachinery/pkg/api/apitesting/roundtrip/roundtrip.go)。审计期间，Ada Logics 编写了一个改进版 roundtrip 测试，比上游版本快 3.5 倍，从而让 fuzzer 能探索更多代码。此外，Knative 的 roundtrip fuzzer 之前并非持续运行，审计人员把改进后的 roundtrip 模糊测试加入了 Knative 的 OSS-Fuzz 集成。
- **依赖**：Knative 的 fuzzer 覆盖了若干第三方依赖，这些依赖会对来自 Knative 的数据做大量处理。
- **Eventing filter**：filter fuzzer 会构造一系列伪随机 filter，并调用对应的 `apply` API。

所有 fuzzer 都放在 CNCF 的模糊测试仓库里。在 OSS-Fuzz 的构建周期中，它会从那里拉取这些 fuzzer，并对最新的 Knative 主干分支运行。

## 发现

本次审计中 fuzzer 只发现了一个问题，对 Knative 项目来说这是个很亮眼的成绩。fuzzer 仍在继续探索目标代码，将来也可能发现问题。若出现这种情况，OSS-Fuzz 会向 maintainer 发出详细的问题报告，其中包含复现用例与堆栈信息。OSS-Fuzz 通过邮件通知 maintainer，并会在 OSS-Fuzz 的缺陷跟踪系统里自动把已修复的问题标记为已解决。

## 参与贡献 Knative

Knative 是开源的，接受社区贡献。如果你想为这个生态做贡献，[社区仓库](https://github.com/knative/community)是最好的起点。

---

## 总结

- 「29 个 fuzzer 只发现 1 个问题」应当读作两条信息：Knative 自身代码质量不错，而且这 1 个问题落在第三方依赖里——依赖才是攻击面里更常被忽略的部分。
- 审计的真正交付物不是报告，而是留在 OSS-Fuzz 上持续运行的 fuzzer。判断一次 fuzzing 审计是否成功，看的是审计结束后还有多少 fuzzer 在跑。
- 覆盖率引导的收益与迭代次数直接相关：roundtrip 测试快 3.5 倍意味着同时间内探索更深的代码路径，这类基础设施优化对 fuzzing 产出的影响常常大于多写几个 fuzzer。
- 覆盖面选得有讲究：23 种资源类型的校验流程、全部 scheduler 插件、eventing filter 的 `apply` API——都是接收外部输入并做解析/分派的入口，也正是最值得模糊测试的位置。
- 发现 1 个问题不等于「没什么可查的」：fuzzer 会持续运行，未来仍可能报出问题，届时 OSS-Fuzz 会自动附带复现用例通知 maintainer。
- 对想效仿的项目，起点很朴素：先接进 OSS-Fuzz，再写 fuzzer；顺序反了就容易变成一堆跑不起来的一次性代码。
