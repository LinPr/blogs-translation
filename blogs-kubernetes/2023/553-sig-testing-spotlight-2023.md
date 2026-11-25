# 聚焦 SIG Testing

> 原文标题：Spotlight on SIG Testing
> 原文链接：https://kubernetes.io/blog/2023/11/24/sig-testing-spotlight-2023/
> 发布日期：2023-11-24
> 原文作者：Sandipan Panda

---

## 核心要点

- SIG Testing 负责「让社区更容易编写和运行测试」的全部工具与基础设施：Prow（CI/CD 与 chatops）、TestGrid、KIND、kubetest2、boskos、e2e-framework 等。
- 当前最大的两个问题是**规模**与**人力**：基础设施与流程都要跟上项目体量，而 boskos、kubetest2 等老牌子项目已经缺少专职 owner。
- 应对规模的办法是「对新代码或修改过的代码施加更严格的 lint」，同时接受存量代码暂时过不了同样的检查。
- test flake 直接影响发布节奏：PR 需要干净的测试结果才能合并，flake 一多，开发者就只会反复 `retest`，不再确认失败是否真与自己的改动有关。
- E2E 测试基于 Ginkgo+Gomega，正在推进到 Ginkgo v2 与新最佳实践；集成测试跑在 Go 单元测试之上、需要拉起 apiserver 等组件，形态更接近 E2E。

## 导读

这是 SIG spotlight 系列访谈的一篇，受访者是 SIG Testing 的 chair Michelle Shepardson（Google）与 Tech Lead Patrick Ohly（Intel），采访者 Sandipan Panda。访谈依次过了一遍「测试实践是怎么演化来的」「SIG 下面有哪些子项目」「规模带来的挑战」「值得骄傲的成果」以及「哪里需要人手」。技术读者最值得关注两点：一是 Kubernetes 三种测试形态（单元、集成、E2E）在工具链上的分界，二是 flake 如何通过「合并必须绿灯」这条规则实质性地拖慢整个项目。文末两位受访者列出了欢迎新人接手的具体子项目。

---

欢迎来到 *SIG spotlight* 博客系列的新一期，我们在这里介绍 Kubernetes 项目内各 Special Interest Group（SIG）所做的出色工作。本期我们把注意力转向 [SIG Testing](https://github.com/kubernetes/community/tree/master/sig-testing#readme)，这个小组关注 Kubernetes 的有效测试以及把项目里的重复性劳动自动化。SIG Testing 专注于创建和运行工具与基础设施，让社区更容易编写和运行测试，并对测试结果进行贡献、分析和处理。

为了解 SIG Testing 的内部情况，[Sandipan Panda](https://github.com/sandipanpanda) 采访了 [Michelle Shepardson](https://github.com/michelle192837)——Google 的资深软件工程师、SIG Testing 的 chair，以及 [Patrick Ohly](https://github.com/pohly)——Intel 的软件工程师兼架构师、SIG Testing 的 Tech Lead。

## 认识贡献者

**Sandipan：** 能否简单介绍一下你自己、你的角色，以及你是如何参与到 Kubernetes 项目和 SIG Testing 中的？

**Michelle：** 你好！我是 Michelle，Google 的资深软件工程师。我最初是通过为 SIG Testing 做工具（比如 TestGrid 的外部实例）参与 Kubernetes 的。我是 TestGrid 和 Prow 的 oncall 成员，现在是这个 SIG 的 chair。

**Patrick：** 大家好！我在 Intel 的一个专注开源云原生项目的团队里担任软件工程师兼架构师。当我为了开发一个存储驱动而上手 Kubernetes 时，我的第一个问题就是「我怎么在集群里测试它、怎么记录信息？」这份兴趣带来了一系列 enhancement proposal，直到我（重）写了足够多的代码，也顺势接下了 SIG Testing Tech Lead（负责 [E2E framework](https://github.com/kubernetes-sigs/e2e-framework)）和结构化日志 WG lead 的正式角色。

## 测试实践与工具

**Sandipan：** 测试是一个存在多种方法与工具的领域；你们是如何形成现有实践的？

**Patrick：** 早期的情况我没法讲，因为那时我还没参与 😆，但翻看一些提交历史可以很明显地看出，开发者就是拿手上能用的东西开始用。对 E2E 测试来说，那就是 [Ginkgo+Gomega](https://github.com/onsi/ginkgo)。当时需要一些 hack，比如测试跑完后的清理，以及给测试分类。最终这促成了 Ginkgo v2 与[修订后的 E2E 测试最佳实践](https://www.kubernetes.dev/blog/2023/04/12/e2e-testing-best-practices-reloaded/)。关于单元测试，观点相当多样：一些 maintainer 偏好只用 Go 标准库加手写断言，另一些则使用 stretchr/testify 这类辅助包。这种多样性没有问题，因为单元测试是自包含的——贡献者在跨多个不同领域工作时保持灵活即可。集成测试介于两者之间。它基于 Go 单元测试，但需要复杂的辅助包来拉起 apiserver 和其他组件，然后运行更接近 E2E 的测试。

## SIG Testing 拥有的子项目

**Sandipan：** SIG Testing 相当多样。能否简要介绍一下 SIG Testing 名下的各个子项目？

**Michelle：** 大体上，我们有与测试框架相关的子项目，也有与基础设施相关的子项目，当然两者肯定有重叠。前者包括 [e2e-framework](https://pkg.go.dev/sigs.k8s.io/e2e-framework)（供外部使用）、[test/e2e/framework](https://pkg.go.dev/k8s.io/kubernetes/test/e2e/framework)（供 Kubernetes 自身使用）以及用于端到端测试的 kubetest2，还有 boskos（为 e2e 测试租用资源）、[KIND](https://kind.sigs.k8s.io/)（Kubernetes-in-Docker，用于本地测试与开发）以及 KIND 的 cloud provider。后者包括 [Prow](https://docs.prow.k8s.io/)（基于 K8s 的 CI/CD 与 chatops），以及 test-infra 仓库中一堆用于 triage、分析、覆盖率、Prow/TestGrid 配置生成等用途的工具与实用程序。

*如果你想进一步了解并参与任何 SIG Testing 子项目，请查看 [SIG Testing README](https://github.com/kubernetes/community/tree/master/sig-testing#subprojects)。*

## 关键挑战与成果

**Sandipan：** 你们面临的一些关键挑战是什么？

**Michelle：** Kubernetes 在各个方面都是个巨型项目，从贡献者到代码再到用户等等。测试与基础设施必须匹配这种规模，跟上 Kubernetes 下每个仓库的每一次变更，同时尽可能促进项目的开发、改进与发布——当然，做这件事的并不只有我们一个 SIG。我认为另一个挑战是子项目的人力配备。SIG Testing 有一些存在多年的子项目，但其中许多最初的 maintainer 已经转向其他领域，或者不再有时间维护它们。我们需要在这些子项目中培养长期的专家与 owner。

**Patrick：** 正如 Michelle 所说，光是规模本身就是个挑战。不只是基础设施，我们的流程也必须随贡献者数量扩展。把最佳实践写进文档是好事，但还不够：我们有很多新贡献者，这是好事，但让 reviewer 去逐个解释最佳实践无法扩展——前提是 reviewer 自己知道这些最佳实践！另一个不利因素是现有代码无法立刻更新，因为代码量太大了，尤其是 E2E 测试。这个[对新代码或修改过的代码施加更严格 lint](https://groups.google.com/a/kubernetes.io/g/dev/c/myGiml72IbM/m/QdO5bgQiAQAJ)、同时接受存量代码通不过同样检查的举措，能帮上一点忙。

**Sandipan：** 有没有让你们感到自豪、愿意特别提到的 SIG 成果？

**Patrick：** 我在这件事上有偏见，因为是我在推动它，但我认为 [E2E framework](https://github.com/kubernetes-sigs/e2e-framework) 和 lint 现在的状态比过去好多了。我们也许很快就能在开启 race detection 的情况下运行集成测试，这很重要，因为目前只有单元测试开了它，而那些测试通常没那么复杂。

**Sandipan：** 测试一直很重要，但就 Kubernetes 发布流程而言，你们的工作有什么特别之处吗？

**Patrick：** [test flake](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-testing/flaky-tests.md)……如果这类问题太多，开发速度就会下降，因为 PR 必须在测试全绿的情况下才能合并，而全绿变得越来越难。开发者也会对测试失去信任，只是一遍遍 `retest` 直到跑出一次干净的运行，而不再去确认失败是否真的与当前改动引入的回归有关。

## 人与范围

**Sandipan：** 关于这个 SIG，你最喜欢的是什么？

**Michelle：** 当然是人 🙂。除此之外，我喜欢 SIG Testing 覆盖的广泛范围。我觉得即使是小的改动也能给同行贡献者带来很大差别，而且即使我的兴趣随时间变化，我也永远不会缺可以做的项目。

**Patrick：** 我可以做那些让我自己和同行开发者生活更好的事，比如我们每天在别处开发新特性时不得不用到的工具。

**Sandipan：** 有没有什么有趣/酷/TIL 的轶事可以讲给我们听？

**Patrick：** 五年前我开始做 E2E framework 的增强，之后有一段时间不太活跃。当我回来、想测试某个新增强时，我询问如何为新代码写单元测试，结果被指向一些现有测试——它们看起来隐约熟悉，好像我以前*见过*。我查了提交历史，发现是我自己*写*的！至于这说明我的长期记忆在衰退，还是说这很正常，就交给你们判断了……总之各位，记得写好的提交信息和注释；总有一天会有人需要它们——那个人甚至可能是你自己！

## 展望未来

**Sandipan：** 你们的 SIG 在哪些领域和/或子项目上需要帮助？

**Michelle：** 有些子项目目前没有人手，需要愿意深入了解它们的人。[boskos](https://github.com/kubernetes-sigs/boskos#boskos) 和 [kubetest2](https://github.com/kubernetes-sigs/kubetest2#kubetest2) 对我来说尤其突出，因为两者对测试都很重要，却缺少专职 owner。

**Sandipan：** 新贡献者能给 SIG Testing 带来哪些有用的技能？如果一个人的背景并不直接与编程相关，他能做些什么来帮助这个 SIG？

**Michelle：** 我认为用户同理心、写清晰的反馈以及识别模式的能力都很有用。有人使用测试框架或工具，并能用清晰的例子列出痛点；或者有人能识别出项目中更广泛的问题，并拉取数据来为解决方案提供依据。

**Sandipan：** SIG Testing 接下来会做什么？

**Patrick：** 更严格的 lint 很快会对新代码强制执行。E2E framework 有几个子包可以现代化，如果有人愿意接手这项工作的话。我也看到了统一一部分 E2E 与集成测试辅助代码的机会，但那需要更多思考与讨论。

**Michelle：** 我期待为我们的一些工具和基础设施做可用性改进，也期待支持更多长期贡献、并帮助贡献者在 SIG 内成长为长期角色。如果你感兴趣，来找我们！

展望未来，SIG Testing 有不少令人期待的计划。你可以通过他们的 [Slack 频道](https://kubernetes.slack.com/messages/sig-testing)联系 SIG Testing 的成员，或参加他们定期的[每周二双周会议](https://github.com/kubernetes/community/tree/master/sig-testing#meetings)。如果你有兴趣让社区更容易运行测试并贡献测试结果、确保 Kubernetes 在各种集群配置与云厂商下保持稳定，今天就加入 SIG Testing 社区吧！

> 💡 **译注**：为什么 SIG Testing 把「流程可扩展性」看得比工具功能更重？因为 Kubernetes 的合并门禁是「测试全绿才允许合入」，测试基础设施因此成了整个项目的吞吐瓶颈。这个瓶颈无法靠加机器解决——真正限制它的是「谁来解释最佳实践、谁来修 flake、谁来给老子项目当 owner」，都是人的问题。所以访谈里两位受访者反复回到 lint（把规范编码进工具，替代人肉 review）和人力补位（boskos、kubetest2 缺 owner）这两件事上。

## 总结

- **SIG Testing 的产出是「让测试可运行」的公共品**：Prow 负责 CI/CD 与 chatops，TestGrid 呈现结果，KIND 与 e2e-framework 降低写测试的门槛，boskos 解决资源租用。
- **规模问题是双重的**：基础设施要跟得上所有仓库的每次变更，流程还要跟得上贡献者数量；单纯堆机器解决不了后者。
- **lint 是对抗流程瓶颈的手段**：把最佳实践编码进检查，让新代码自动合规，同时容忍存量代码暂时不达标——这是「无法一次性重构」现实下的折中。
- **flake 的成本是信任**：一旦开发者习惯性地反复 `retest`，测试就从门禁退化成噪声，真正的回归会被一起忽略。
- **kubetest2 与 boskos 是最缺人的两个子项目**，两者都关键且缺专职 owner，是新人入手的最佳入口。
- 一句话：这个 SIG 的工作几乎从不出现在 release note 里，但每个 PR 能不能合入、每次发布敢不敢发，都由它决定。
