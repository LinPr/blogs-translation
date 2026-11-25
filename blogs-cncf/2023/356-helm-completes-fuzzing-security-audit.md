# Helm 完成模糊测试安全审计

> 原文标题：Helm completes fuzzing security audit
> 原文链接：https://www.cncf.io/blog/2023/03/31/helm-completes-fuzzing-security-audit/
> 发布日期：2023-03-31
> 原文作者：Adam Korczynski、David Korczynski、Martin Hickey

---

## 核心要点

- Ada Logics 为 Helm 核心项目写出 **38 个 fuzzer**，发现 **9 个缺陷**，截至发文已修复 **8 个**。
- 全部 fuzzer 已接入 **OSS-Fuzz**，每天对最新的 Helm commit 运行，因此审计结束后依然持续跑，不是一次性检查。
- 覆盖范围集中在 Helm 的关键部件：chart 处理、release 存储、repository 访问。
- Go 的内存安全让 fuzzing 的收获主要落在 panic 上——切片/索引越界、nil 指针解引用、错误类型断言、超时、内存耗尽。
- 只挖出 9 个问题，反过来印证了 Helm 的代码质量：此前 CNCF 已资助过两次第三方安全审计。

## 导读

这是一份项目安全工作的结项公告，信息密度集中在三个数字上：38 个 fuzzer、9 个缺陷、8 个已修复。但数字之外的三个结构性问题是：fuzzer 写在哪里、由谁持续运行、崩溃之后怎么回到上游。文章先解释模糊测试的机制，再说明 Helm 这类 Go 项目做 fuzzing 的实际收益边界，最后落到「持续运行」为什么比报告本身更重要。对正在给 Go 项目搭 fuzzing 流水线的读者，`OSS-Fuzz` 加独立 harness 仓库的组合是最可直接复用的部分。

---

过去一年，Ada Logics 团队一直在把持续模糊测试（continuous fuzzing）集成进 [Helm 核心项目](https://github.com/helm/helm)。这项工作聚焦于改善 Helm 的安全状况，并确保 Helm 用户持续获得良好的使用体验。集成内容包括把 Helm 纳入 [OSS-Fuzz 项目](https://github.com/cncf/cncf-fuzzing)，以及编写一组进一步丰富 Helm 测试覆盖率的 fuzzer。最终共写出 38 个 fuzzer，发现 9 个缺陷（目前已修复 8 个），这说明这项工作对 Helm 既有短期价值也有长期价值。所有 fuzzer 都通过 [Go-fuzz](https://github.com/dvyukov/go-fuzz) 实现，由 OSS-Fuzz 每天针对最新的 Helm commit 运行，以保证 Helm 持续处于模糊测试之下。本次合作的完整报告见[这里](https://github.com/helm/community/tree/main/security-audit/FUZZING_AUDIT_2022.pdf)。

[Helm](https://helm.sh/) 被称为 Kubernetes 的包管理器，它帮助用户更简单地发现、共享和使用为 Kubernetes 构建的软件。Helm 最初是如今被称为 [Helm Classic](https://github.com/helm/helm-classic) 的项目，由 Deis 于 2015 年发起，并在第一届 KubeCon 上亮相。2016 年 1 月，该项目与一个名为 Kubernetes Deployment Manager 的 GCS 工具合并，项目也随之转入 Kubernetes 之下。2018 年 6 月，Helm 从 Kubernetes 的子项目晋升为正式的 CNCF 项目；2020 年 4 月，Helm [从 CNCF 毕业](https://www.cncf.io/announcement/2020/04/30/cloud-native-computing-foundation-announces-helm-graduation/)。[CNCF 2022 年度调查](https://www.cncf.io/reports/cncf-annual-survey-2021)发现，约 90% 的公司正在使用或评估 Kubernetes，因此 Helm 的性能与安全性对这些用户的持续业务运营至关重要。

## 什么是模糊测试？

[模糊测试](https://en.wikipedia.org/wiki/Fuzzing)（fuzzing）是一种通过向软件输入伪随机数据来检验缺陷与漏洞的测试技术。核心思路是写一个 fuzzing harness，形态类似单元测试或集成测试，用任意输入去执行被测应用。运行 harness 的 fuzzing 引擎会使用变异算法生成新的输入（也叫 testcase），使被测代码进入不同的执行路径——也就是生成能触发新代码路径的输入。接下来要观察的是：在这些生成的输入下，被测代码是否会出问题。二十多年来，fuzzing 在发现软件的可靠性缺陷与漏洞方面一直行之有效，越来越多的开源软件也在采用这项技术。

## Helm 模糊测试概览

本次工作的目标是写出一组覆盖 Helm 大量代码的 fuzzer，并把整套设施接入开源模糊测试服务 OSS-Fuzz。OSS-Fuzz 是 Google 为关键开源项目提供的免费服务，用于持续运行项目的 fuzzer 并上报崩溃。持续分析之所以重要，是因为 fuzzing 依赖遗传算法——这意味着 fuzzer 会随时间推移不断变强，而 OSS-Fuzz 会无限期地每天运行它们。除此之外，持续分析对于捕获回归也至关重要。

下图是这套链路的四个环节，也是「持续」二字的具体含义：

{{< figure src="/images/posts/cncf/356-helm-completes-fuzzing-security-audit/01-fuzz-loop.svg"
    caption="Helm 的持续模糊测试链路：fuzzer 跟随 OSS-Fuzz 每日对最新 commit 构建运行，命中崩溃后开 issue 复现，修复完成而 fuzzer 永久保留，形成回归防线。" >}}

Helm 用 Go 语言编写，因此不受内存破坏类问题影响。对 Go 代码做 fuzzing 能发现的是 panic，例如切片或索引越界、nil 指针解引用、非法的类型断言、超时，以及内存耗尽。本次合作结束时共发现 9 个问题，除 1 个之外全部修复。各问题的详细拆解请参阅报告。

> 💡 **译注**：为什么一个内存安全的语言还需要 fuzzing？因为「不会内存破坏」不等于「不会崩」。Go 的 panic 在服务端就是一次进程退出，对 Helm 这类被 CI 与部署流水线反复调用的工具而言，一份畸形 chart 让 `helm template` panic，等价于一次拒绝服务。fuzzing 在这里防的不是 RCE，而是可用性与健壮性——这也是 Go 生态里 fuzzer 的产出几乎全是 panic 的原因。

到合作结束时，这些 fuzzer 已为 Helm 项目提供了可观的覆盖率，覆盖了 chart 处理、release 存储、repository 等关键部分。为了写出这些 fuzzer，Ada Logics 使用了 [go-fuzz-headers](https://github.com/AdaLogics/go-fuzz-headers)，从 libFuzzer 提供的数据中确定性地构造出伪随机结构体。

## 结语

Helm 团队感谢 CNCF 提供机会，让团队能与 Ada Logics 合作为 Helm 开发新的 fuzzer。CNCF 严肃对待安全问题，此前已为 Helm 项目资助过两次第三方安全审计：[一次针对 Helm 客户端源码以及 Helm 处理安全问题的流程](https://helm.sh/blog/2019-11-04-helm-security-audit-results/)，[一次针对 Helm 客户端源码以及使用 Helm 的威胁模型](https://helm.sh/blog/helm-2nd-security-audit/)。我们要感谢参与这项工作并在需要时提供修复的下列 Helm 维护者：[Matt Butcher](https://github.com/technosophos)、[Martin Hickey](https://github.com/hickeyma)、[Matt Farina](https://github.com/mattfarina) 和 [Scott Rigby](https://github.com/scottrigby)。我们还要特别感谢 Flux 的维护者，尤其是 [Paulo Gomes](https://github.com/pjbgf)，他在一个问题上与我们协作。模糊测试的发现与修复，是此前几次安全审计结论的有价值补充。Helm 项目拥有高效的测试套件，代码改动都有测试支撑，但新开发的 fuzzer 与其发现仍为项目带来了显著价值。整个模糊测试过程中只发现 9 个问题，这再次验证了 Helm 代码的高质量。Helm 团队现在可以维护这些新开发的 fuzzer，并在其基础上继续推进代码质量与安全性。

---

## 总结

- **38 个 fuzzer 换 9 个缺陷**不是低效：审计的产出分两半，一半是当次挖出的缺陷，另一半是把持续运行的 fuzzing 基础设施留在了项目里。
- 两个数字要分开看——「发现 9 个」衡量的是代码质量，「38 个 fuzzer 每天还在跑」衡量的是未来的防御能力，后者才是这次合作的长期价值。
- Go 项目的 fuzzing 产出几乎全是 panic，因此它的定位是健壮性与可用性防线，不能拿「内存安全」当作不做 fuzzing 的理由。
- 覆盖率能落到 chart 处理、release 存储、repository 上，说明 harness 是按「用户真正会喂进来的东西」设计的，而不是为凑覆盖率而写。
- 只发现 9 个问题，与 Helm 此前两次第三方安全审计的结论方向一致：代码质量本来就高，fuzzing 起到的是确认与兜底作用。
