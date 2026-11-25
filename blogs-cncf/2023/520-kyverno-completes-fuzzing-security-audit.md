# Kyverno 完成模糊测试安全审计

> 原文标题：Kyverno completes fuzzing security audit
> 原文链接：https://www.cncf.io/blog/2023/09/12/kyverno-completes-fuzzing-security-audit/
> 发布日期：2023-09-12
> 原文作者：Adam Korczynski

---

## 核心要点

- 2023 年 7 月至 8 月，Ada Logics 为 Kyverno 完成了模糊测试安全审计，成果是 **15 个 fuzzer** 进入 Kyverno 仓库。
- 这些 fuzzer 在审计期间发现了 **3 个 bug**，全部由 OSS-Fuzz 在持续运行中触发，并已由 Ada Logics 修复。
- 覆盖面最大的是 Validate、Mutate、Verify Image 三条校验例程——静态调用图分析显示它们能触达 Kyverno 源码树的很大一部分。
- 技术选型是 Go 标准库原生 fuzzing 引擎；由于原生引擎不支持 dictionary，审计额外借助 OSS-Fuzz 注入 Kubernetes 资源类型的 JSON tag 作为字典。
- 审计结束后 fuzzer 并未下线：OSS-Fuzz 会持续构建最新的 `main` 分支，既找新 bug，也回归验证旧崩溃是否已修复。

## 导读

这是一篇「审计结果公告」，但真正可复用的信息在方法上：审计方没有从零写测试，而是先用静态调用图分析找出「一个入口能覆盖多少代码」，再决定给哪三条校验路径写 fuzzer。文章顺带解释了 Go 原生 fuzzing 的 corpus 机制、dictionary 为什么能显著提升早期命中率，以及 OSS-Fuzz 如何把一次性审计变成长驻的回归能力。读完之后你会明白：模糊测试的产出不只是「找到几个 bug」，更是给项目留下了一套会自己长大的测试资产。

---

### 呈现模糊测试安全审计的结果

Kyverno 是面向 Kubernetes 的 CNCF 策略引擎，我们很高兴地宣布它已完成模糊测试（fuzzing）安全审计。本次审计由 [Ada Logics](https://adalogics.com/) 执行，属于 CNCF 把模糊测试引入 CNCF 生态的一项计划；模糊测试是保障 CNCF 项目安全与健壮的重要一环，此前它已在[多个 CNCF 托管项目](https://www.cncf.io/blog/2023/04/18/cncf-fuzzing-open-source-projects-for-security-and-reliability/)中发现安全漏洞与可靠性问题。审计跨越 2023 年 7 月与 8 月，最终为 Kyverno 项目编写了 15 个 fuzzer。这些 fuzzer 在审计过程中就发现了三个 bug；审计结束后，OSS-Fuzz 会继续运行它们，持续测试 Kyverno 的 bug 与漏洞。

审计完整报告见此处：[Kyverno Fuzzing Security Audit Report](https://kyverno.io/blog/2023/09/06/kyverno-completes-fuzzing-security-audit/kyverno-2023-fuzzing-security-audit.pdf)。

## 模糊测试

模糊测试是一种以自动化方式发现软件 bug 的技术。在 Go 中，这类 bug 包括 nil 解引用、越界 panic、取值越界 panic、内存耗尽（OOM）panic，以及逻辑 bug。要用模糊测试来测试你的软件，需要两样东西：

1. 一个模糊测试引擎
2. 一个 test harness

模糊测试引擎负责生成输入测试用例，并让 harness 取用。把 harness 搭好、使它把这些测试用例传给 harness 所要测试的 API，这是用户的责任。Kyverno 用 Go 实现，审计人员使用 [Go 标准库的模糊测试引擎](https://go.dev/security/fuzz/)编写了 fuzz 测试。用户写好 harness 并运行之后，fuzzer 会一直跑下去，直到检测到崩溃或用户主动停止。harness 每运行一次（即每个 fuzz 迭代），引擎就会基于一组用于探索新代码的测试用例做变异，生成新的测试用例。这组测试用例被称为 corpus（语料库）。

> 💡 **译注**：为什么 corpus 是模糊测试的核心？因为随机生成几乎撞不进深层分支——一串随机字节很难构成合法的 K8s YAML。corpus 保存的是「曾经让程序走进新代码路径」的输入，引擎只在这些输入上做小变异，于是每次迭代都建立在已有效的基础上。这也是覆盖率引导（coverage-guided）模糊测试与随机测试的本质差别：它不需要你知道哪里可能有 bug，只要有一行新代码被覆盖，语料就自己长出来了。

下图是这个循环的运转方式：

{{< figure src="/images/posts/cncf/520-kyverno-completes-fuzzing-security-audit/01-fuzz-loop.svg"
    caption="模糊测试的闭环：引擎在 corpus 上变异出新输入，harness 把它喂给 Kyverno 的校验入口，执行结果（新覆盖率或崩溃）再回填语料，驱动下一轮变异。" >}}

## Kyverno 的 fuzzer

本次审计的所有 fuzzer 都放在 Kyverno 仓库中它们所测试的包目录下。Ada Logics 通过静态调用图分析评估了 Kyverno 代码库，以确定 fuzzer 的最佳入口点，结果发现 Validate、Mutate 与 Verify Image 规则的校验例程能够触达 Kyverno 源码树的很大一部分。随后他们为每个例程写了一个 fuzzer，同时传入一份合法的 Kyverno ClusterPolicy 和一份伪随机的 unstructured Kubernetes 资源，用它们测试这些校验例程的可靠性与安全性。fuzzer 在审计期间发现的问题之一，就是由 Kyverno 对输入资源的处理不当触发的。Validate、Mutate 与 Verify Image 这三个 fuzzer 依赖多个 mock 类型，需要大量准备工作，Ada Logics 为此迭代了多次以提升它们的有效性，其中包括若干代码优化——比如 fuzzer 在把策略规则和 Kubernetes 资源交给入口点之前如何生成它们。另一项优化是加入 dictionary（字典）；Go 原生模糊测试不支持字典，但 OSS-Fuzz 在运行 fuzzer 时支持。字典是一份 token 列表，fuzzer 启动后的最初若干迭代会围绕它做变异，它可以让 fuzzer 一起步就拿到有意义的测试用例。在 Kyverno 的场景中，Ada Logics 抓取了多种 Kubernetes 资源类型的 JSON tag，让 fuzzer 在生成 Kubernetes 资源时可以使用它们。

除了覆盖广泛的 Validate、Mutate 与 Verify Image fuzzer，审计人员还为 Kyverno 中其他高层 API 与复杂目标添加了 fuzzer。

Kyverno 的所有 fuzzer 都在 [OSS-Fuzz](https://github.com/google/oss-fuzz) 上持续运行，OSS-Fuzz 投入大量资源以规模化方式运行 Kyverno 的 fuzzer 套件。当 fuzzer 发现崩溃时，OSS-Fuzz 会向 Kyverno 维护者发送崩溃报告与堆栈跟踪。Kyverno 的 OSS-Fuzz 构建脚本见[此处](https://github.com/kyverno/kyverno/blob/main/test/fuzz/oss_fuzz_build.sh)。

fuzzer 在审计期间发现了三个 bug，它们都是在 fuzzer 开始持续运行之后由 OSS-Fuzz 发现的。Ada Logics 修复了这三个问题。报告里包含问题分诊（triaging）的记录以及修复链接。

## 展望

Kyverno 的 fuzzer 会继续测试 Kyverno 代码库中那些陈旧、难以发现的 bug。修掉审计期间发现的三个问题，让 fuzzer 得以深入 Kyverno 更深层的逻辑，并可能揭示那些今天就已存在、但需要更长时间才能发现的新问题。为此，Kyverno 由 OSS-Fuzz 提供支持，后者为 Kyverno 的模糊测试套件投入了大量算力。OSS-Fuzz 还会测试模糊测试安全审计结束后被引入 Kyverno 的新 bug，因为 OSS-Fuzz 每次构建 fuzzer 时都会测试最新的 Kyverno `main` 分支。除了运行 fuzzer，OSS-Fuzz 还会自动测试此前发现的崩溃是否已修复，并在需要时把它们标记为已解决。

## 总结

- **审计的交付物是资产而非报告**：15 个 fuzzer 永久留在了 Kyverno 仓库里，OSS-Fuzz 持续运行它们，一次审计换来长期回归能力。
- **入口点选择靠静态调用图**：先量化「从这个入口能走到多少代码」，再决定为哪三条校验例程写 harness，比凭直觉挑函数高效得多。
- **三个 bug 全部来自持续运行阶段**：说明短时间的本地跑测很难压出深层问题，模糊测试的价值随运行时长增长。
- **dictionary 是被低估的杠杆**：把 K8s 资源类型的 JSON tag 注入变异字典，能显著缩短 fuzzer 从「瞎撞」到「进入语义有效的策略判定」的时间。
- **适用边界**：模糊测试擅长 Go 里的 panic 类与解析/校验类 bug，对「策略语义正确性」这类需要 oracle 的判断无能为力。

一句话概括：审计的真正产出是一套会自己长大的测试，而不是一张「已通过」的证书。
