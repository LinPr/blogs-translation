# OpenTelemetry Collector 完成 fuzzing 审计

> 原文标题：OpenTelemetry Collector completes fuzzing audit
> 原文链接：https://www.cncf.io/blog/2024/12/30/opentelemetry-collector-completes-fuzzing-audit/
> 发布日期：2024-12-30
> 原文作者：Adam Korczynski

---

## 核心要点

- CNCF 出资、Ada Logics 执行的 OpenTelemetry Collector fuzzing 审计已完成，Collector 的安全性与可靠性因此取得实质进展。
- 审计期间为 Collector 核心组件以及 `opentelemetry-collector-contrib` 中的若干 receiver 与 processor 编写了 **49 个 fuzz 测试**。
- Collector 被接入 Google 的 **OSS-Fuzz**，由该项目免费提供的数千核基础设施每周多次跑 fuzz，资源量级超过开发者或恶意攻击者所能调动。
- 审计结束时 49 个 fuzz 测试全部健康，**截至发文未发现任何 crash**；审计完成后测试仍在继续运行。
- Ada Logics 搭建的这套 fuzzing 环境被定位为**参考实现**，其他 OpenTelemetry 子项目可直接复用。
- 这不是 CNCF 第一次投资 fuzzing：Helm、Notary、containerd、Crossplane、Flux 都因此发现过 CVE，其中 Helm 一处就涉及 4 个 CVE。

## 导读

这是一篇审计结果公告，但它讲的事情比「又一个合规动作完成」更具体：一个被几乎所有 OTel 部署作为数据咽喉的组件，如何用随机输入把自己的解析路径反复砸一遍。文章先解释 fuzzing 是什么、在内存安全语言上为什么也有效，再说明 OSS-Fuzz 这个免费资源的实际能力，最后给出本次审计的量化结果——49 个 fuzz 测试、0 个 crash。后半段那个「参考实现」的定位值得留意：它意味着这套脚手架的价值不限于 Collector 本身，而是被当作整个 OpenTelemetry 项目的公共资产。

---

OpenTelemetry 很高兴地宣布，Collector 的 fuzzing 审计已经完成。本次审计由 [CNCF](https://www.cncf.io/) 赞助、由 [Ada Logics](https://adalogics.com/) 执行。这次审计是 OpenTelemetry 项目的重要一步，为 Collector 的用户保障了它的安全性与可靠性。

## 什么是 fuzzing？

Fuzzing 是一种测试技术：向某个 API 灌入大量伪随机输入，并观察 API 的行为。由于它在发现安全漏洞和可靠性问题上被反复验证有效，这项技术的流行度持续上升。Fuzzing 最初的发展重心是用内存不安全语言实现的软件——在那里它产出最高。但近年来，fuzzing 也扩展到了内存安全的语言。

> 💡 **译注**：Go 是内存安全的语言，为什么还要 fuzz？因为「内存安全」只排除了越界读写和悬垂指针这一类问题，并不排除 panic、死循环、无界内存增长、解析器状态机卡死。Collector 的核心工作是把来自网络的 OTLP 数据反序列化、转换、再转发，这条路径上任何一处没做边界检查的索引、任何一个没设上限的切片，都可能被畸形报文触发崩溃——对 Collector 来说，一个 panic 就意味着下游所有信号同时中断。fuzzing 打的正是这类「不是漏洞但同样致命」的缺陷。

多年来，CNCF 持续为生态内的项目投入 fuzzing。这项测试在广泛使用的项目里发现了大量安全漏洞，例如 Helm（CVE-2022-36055、CVE-2022-23524、CVE-2022-23526、CVE-2022-23525）、Notary 项目（CVE-2023-25656）、containerd（CVE-2023-25153）、Crossplane（CVE-2023-28494、CVE-2023-27483）以及 Flux（CVE-2022-36049）。

## OSS-Fuzz

审计启动时，Ada Logics 的审计员先把 OpenTelemetry Collector 接入 [OSS-Fuzz](https://github.com/google/oss-fuzz)。OSS-Fuzz 是 Google 面向关键开源项目免费提供的一项服务：它以富余的资源每周多次运行项目的 fuzzer。如果 OSS-Fuzz 发现 crash，它会通知项目；随后它会检查项目是否已在上游修复该问题，如果是，就把对应 issue 标记为已修复。整个流程在 Google 的 fuzzing 基础设施上持续进行，背后是数千个 CPU 核心。这些测试资源超过了开发者乃至恶意攻击者所能调动的水平。

## 测试内容

Ada Logics 团队把 OpenTelemetry 接入 OSS-Fuzz 之后，下一步是为 OpenTelemetry Collector 编写一系列 fuzz 测试。审计员为 Collector 的核心组件、以及 `opentelemetry-collector-contrib` 仓库中的若干 receiver 与 processor 编写了 **49 个 fuzz 测试**。

这些 fuzz 测试被放在那里持续运行，审计团队同时在生产环境中观察它们的健康状况。fuzzing 审计完成时，OSS-Fuzz 平台上的 49 个 fuzz 测试全部健康。

为确保可靠性得以延续，尽管审计已经完成，针对 Collector 的 fuzz 测试仍在继续。

## 目前的结果

Collector 的 fuzz 测试仍在进行，因此项目的新改动也能被测试覆盖。截至本文发布之日，**没有检测到任何 crash**。

但工作并没有结束！Ada Logics 团队把 Collector 的 fuzzing 环境做成了参考实现，其他 OpenTelemetry 子项目可以依赖它来搭建自己的 fuzz 测试，从而为整个项目带来更高的稳定性。

整套流程的实际形态是一个持续闭环，而不是一次性的审计：

{{< figure src="/images/posts/cncf/1075-opentelemetry-collector-completes-fuzzing-audit/01-fuzzing-loop.svg"
    caption="Collector 的 fuzz 测试闭环：接入 OSS-Fuzz 后由 49 个测试持续产出 crash 信号，上游修复后回注，审计完成后循环仍在运行。" >}}

想更深入了解审计过程，可以看[已发布的摘要](https://github.com/open-telemetry/community/blob/main/reports/ADA_Logics-collector-fuzzing-audit-2024.pdf)。

---

## 总结

- **审计的产出是资产，不只是报告。** 49 个 fuzz 测试留在 OSS-Fuzz 上继续跑，而且被定位为其他 OTel 子项目可复用的参考实现——这比「发现问题并修复」的收益更长尾。
- **0 crash 要看上下文。** 它说明的是「在这套语料与这段时间内没有触发崩溃」，不等于 Collector 不存在缺陷；fuzzing 的覆盖率与语料质量决定了这个数字的含金量。
- **免费的高算力是差距所在。** 数千核、每周多次、持续运行的测试强度，单个项目自建 CI 很难达到，这也是 CNCF 集中投入 fuzzing 的实际价值。
- **对使用者的直接含义。** Collector 是 OTel 部署里的单点数据咽喉，它的崩溃会同时影响 traces、metrics、logs 三条链路，因此这类针对解析路径的模糊测试比一般库的同类工作更关键。
- **历史战绩说明这套方法有效。** Helm、containerd、Crossplane、Flux 等项目的 CVE 都是这条路径发现的，可以把它当作一种可预期的发现机制，而不是形式化流程。
