# SIG Node CI 子项目：两年测试改进之路

> 原文标题：SIG Node CI Subproject Celebrates Two Years of Test Improvements
> 原文链接：https://kubernetes.io/blog/2022/02/16/sig-node-ci-subproject-celebrates/
> 发布日期：2022-02-16
> 原文作者：Sergey Kanzhelev（Google）、Elana Hashman（Red Hat）

---

## 核心要点

- SIG Node CI 子项目成立于 2020 年 5 月 11 日，起步时有 30 多名志愿者报名，例会每周一小时，往往还不足以覆盖全部分诊工作。
- 两年内 SIG Node 测试任务通过率从 **42%**（2020 年 8 月）提升到 **90% 以上**（2021 年 12 月，1.23 发布时）。
- 仅 `kubernetes/kubernetes` 仓库就关闭了 **144** 个测试失败 issue、合并了 **176** 个 PR；`kubernetes/test-infra` 中带 `sig/node` 标签的 PR 从 2020 年的 183 个增至 2021 年的 264 个。
- 贡献者梯队同步成长：新增 **3** 名 org member、**6** 名 reviewer、**2** 名 approver，但培养两名 approver 花了一年多。
- 2021 年全年没有出现 merge-blocking 或 release-blocking 的测试失败；2021 年 11 月最后一批 serial 测试修完，1.23 冻结前该任务已不再 flake。
- dockershim 代码移除影响了 SIG Node 近一半的测试任务，该子项目是第一个完成测试迁移的 SIG，为其他受影响的 SIG 提供了范例。

## 导读

Kubernetes 的 Node 相关测试长期被 flake 困扰，任务通过率一度只有 42%，导致贡献者的 PR 反复重跑、合并时间被无限拉长。SIG Node 因此在 2020 年 5 月专门成立了一个 CI 子项目，用每周一小时的例会做测试分诊、修 flake、清理阻塞性测试。这篇文章用时间线复盘了两年里每一项改动的因果关系：什么时候清完阻塞性测试、什么时候把 bug 分诊并进会议、什么时候啃下最难的 serial 测试，以及 dockershim 移除如何一次性打乱了近半数任务。它也坦率地讲了这套模式的代价——人才培养比修测试慢得多，reviewer 与 approver 依然稀缺。

---

保证 SIG Node 上游代码的可靠性是一项持续的工作，背后需要许多贡献者大量看不见的投入。Kubernetes、基础操作系统、容器运行时与测试基础设施都在频繁发布，组合出一个复杂的矩阵，需要持续关注与稳定投入，才能「让灯一直亮着」。

2020 年 5 月，Kubernetes 节点特别兴趣小组（SIG Node）为 Node 相关代码与测试的持续集成（CI）组织了一个新的子项目。自成立以来，SIG Node CI 子项目每周开一次会，而且经常连整整一小时都不足以完成所有 bug、测试相关 PR 与 issue 的分诊，更不用说讨论组内所有正在进行的工作了。

过去两年里，我们修复了 merge-blocking 和 release-blocking 的测试，减少了测试 flake，从而缩短了 Kubernetes 贡献者 PR 的合并时间。起步时 Node 测试任务只有 42% 的时候能通过，经过努力，我们现在能稳定保证 **90% 以上**的任务通过率。仅在 `kubernetes/kubernetes` 仓库，我们就关闭了 144 个测试失败 issue、合并了 176 个 PR。我们还帮助子项目参与者沿着 Kubernetes 贡献者阶梯向上走：新增 3 名 org member、6 名 reviewer、2 名 approver。

Node CI 子项目是帮助新贡献者进入 SIG Node 的一个平易近人的第一站。对新贡献者来说，处理高影响 bug 和修测试的门槛很低；不过要爬完整个贡献者阶梯还有很长的路——为这个组培养出两名新的 approver 花了一年多。支撑 Kubernetes 节点的各种组件以及它的测试基础设施都很复杂，开发者要在宏观与微观两个层面都深入理解整个系统，需要长期的持续投入。

不过我们在会议上已经有若干固定参与者，reviewer 和 approver 的池子却依然很小。我们的目标是持续培养贡献者，确保工作能可持续地分摊，而不是只压在少数几个关键 approver 身上。

SIG 内部的子项目如何成立、如何运作、如何协作，其实并不总是显而易见的。每一个子项目都独属于它挂靠的 SIG，并针对该组所支持的项目量身定制。作为一个接纳过许多首次参与 SIG Node 贡献者的组，我们想分享过去两年的一些细节与成果，帮助揭开内部运作的神秘面纱，也为所有敬业的贡献者的辛勤工作庆祝一下！

## 时间线

***2020 年 5 月。*** SIG Node CI 组于 2020 年 5 月 11 日成立，有 [30 多名志愿者](https://docs.google.com/document/d/1fb-ugvgdSVIkkuJ388_nhp2pBTy_4HEVg5848Xy7n5U/edit#bookmark=id.vsb8pqnf4gib)报名，目标是改善 SIG Node 的 CI 信号与整体可观测性。Victor Pickard 专注于让 [testgrid 任务](https://testgrid.k8s.io/sig-node)通过，当时 Ning Liao 建议围绕这项工作成立一个小组，并写出了[最初的组章程文档](https://docs.google.com/document/d/1yS-XoUl6GjZdjrwxInEZVHhxxLXlTIX2CeWOARmD8tY/edit#heading=h.te6sgum6s8uf)。SIG Node 的 chairs 支持成立该组，由 Victor 担任子项目 lead。Sergey Kanzhelev 不久后加入 Victor，成为 co-lead。

在启动会上，我们讨论了先集中修哪些测试，并讨论了 merge-blocking 与 release-blocking 测试——其中许多失败是基础设施问题或有 bug 的测试代码导致的。

子项目启动了每周一小时的长会，用于讨论进行中的工作与分诊。

***2020 年 6 月。*** Morgan Bauer、Karan Goel 和 Jorge Alarcon Ochoa 因贡献被认定为 SIG Node CI 组的 reviewer，他们在子项目早期阶段提供了很大帮助。David Porter 和 Roy Yang 也加入了 SIG 测试失败 GitHub 团队。

***2020 年 8 月。*** 所有 merge-blocking 与 release-blocking 测试都通过，但仍有一些 flake。不过，全部 SIG Node 测试任务中只有 42% 是绿的，因为还存在大量 flake 与失败测试。

***2020 年 10 月。*** Amim Knabben 因对子项目的贡献成为 Kubernetes org member。

***2021 年 1 月。*** 随着 presubmit 与关键 periodic 任务健康通过，子项目讨论了它的下一个目标：清理其余 periodic 测试，并保证它们不 flake 地通过。

Elana Hashman 加入子项目，在 Victor 离开后接手协助领导。

***2021 年 2 月。*** Artyom Lukianov 因对子项目的贡献成为 Kubernetes org member。

***2021 年 8 月。*** 在 SIG Node 成功开展一次 [bug scrub](https://groups.google.com/g/kubernetes-dev/c/w2ghO4ihje0/m/VeEql1LJBAAJ) 清理 bug 积压之后，会议范围扩展到包含 bug 分诊，以提升整体可靠性——在问题影响 CI 信号之前就预判到它们。

子项目 lead Elana Hashman 与 Sergey Kanzhelev 都被认定为所有 node 测试代码的 approver，并得到 SIG Node 与 SIG Testing 的支持。

***2021 年 9 月。*** 在 Francesco Romani 主导下，1.22 版本的 serial 测试去 flake 取得重大进展，子项目设定了目标：在 1.23 发布前让 serial 任务完全通过。

Mike Miranda 因对子项目的贡献成为 Kubernetes org member。

***2021 年 11 月。*** 整个 2021 年，SIG Node 没有出现任何 merge 或 release 阻塞性的测试失败。过去版本留下的许多 flaky 测试已被彻底清理，也从 release-blocking 仪表盘上移除了。

Danielle Lancashire 被认定为 SIG Node 子项目（测试代码）的 reviewer。

最后一批 node serial 测试彻底修好。serial 测试包含许多破坏性强、运行缓慢的用例，它们天然容易 flake 且难以排查。到 1.23 发布冻结时，最后一批 serial 测试已修复，任务可以在不 flake 的情况下通过。

[社区在 Slack 上的反馈](https://kubernetes.slack.com/archives/C0BP8PW9G/p1638211041322900)

1.23 版本因测试质量与 CI 信号获得特别表扬。SIG Node CI 子项目很自豪能帮助促成如此高质量的发布，其中一部分功劳来自我们在 Node 及更广范围内识别并修复 flake 的努力。

[社区在 Slack 上的另一条反馈](https://kubernetes.slack.com/archives/C92G08FGD/p1637175755023200)

***2021 年 12 月。*** 1.23 发布时，估计有 90% 的测试任务通过（相比 2020 年 8 月的 42%）。

Dockershim 代码从 Kubernetes 中移除。这影响了 SIG Node 近一半的测试任务，SIG Node CI 子项目反应迅速，重定向了所有相关测试。SIG Node 是第一个完成 dockershim 测试迁移的 SIG，为其他受影响的 SIG 提供了范例。绝大多数新任务在引入时就通过，无需进一步修复。从 Kubernetes 中[移除 dockershim 的工作](https://k8s.io/dockershim)仍在继续。随着我们不断发现对 dockershim 的更多依赖，移除过程还有一些褶皱需要抚平，但我们计划在 1.24 发布前让所有测试任务稳定下来。

下图把两年里的关键节点串成一条线：

{{< figure src="/images/posts/kubernetes/423-sig-node-ci-subproject-celebrates/01-timeline.svg"
    caption="SIG Node CI 子项目的两年时间线：从 42% 任务通过率到 90% 以上，每一步都对应一类具体测试问题的收敛。" >}}

> 💡 **译注**：为什么「任务通过率」这个指标值得单独拉一个子项目来盯？因为 flake 的成本不是按比例线性分摊的，而是按「每一次重跑」乘出来的：一个任务有 10% 的 flake 概率，看起来只是「偶尔失败」，但它意味着每 10 次提交就有一次要 retest，而 retest 又会重新排进本已拥塞的 CI 队列，队头阻塞进一步放大等待时间。当整体通过率只有 42% 时，贡献者看到的不是「测试有问题」，而是「我的 PR 一直合不进去」——这才是要专门建组、每周开会分诊的原因。

## 数据统计

过去几个月我们的固定参会者与子项目参与者：

- Aditi Sharma
- Artyom Lukianov
- Arnaud Meukam
- Danielle Lancashire
- David Porter
- Davanum Srinivas
- Elana Hashman
- Francesco Romani
- Matthias Bertschy
- Mike Miranda
- Paco Xu
- Peter Hunt
- Ruiwen Zhao
- Ryan Phillips
- Sergey Kanzhelev
- Skyler Clark
- Swati Sehgal
- Wenjun Wu

[kubernetes/test-infra](https://github.com/kubernetes/test-infra/) 源码仓库里存放着测试定义。仅该仓库中 Node 相关 PR 的数量：

- 2020 年 PR（自 5 月起）：[183](https://github.com/kubernetes/test-infra/pulls?q=is%3Apr+is%3Aclosed+label%3Asig%2Fnode+created%3A2020-05-01..2020-12-31+-author%3Ak8s-infra-ci-robot+)
- 2021 年 PR：[264](https://github.com/kubernetes/test-infra/pulls?q=is%3Apr+is%3Aclosed+label%3Asig%2Fnode+created%3A2021-01-01..2021-12-31+-author%3Ak8s-infra-ci-robot+)

CI 看板上分诊过的 issue 与 PR（含分诊后判定不属于本组范围的）：

- 2020 年（自 5 月起）：[132](https://github.com/issues?q=project%3Akubernetes%2F43+created%3A2020-05-01..2020-12-31)
- 2021 年：[532](https://github.com/issues?q=project%3Akubernetes%2F43+created%3A2021-01-01..2021-12-31+)

## 未来

仅仅「让灯一直亮着」就已经是个不小的任务，而我们致力于改善这一体验。我们正在简化 SIG Node 的分诊与 review 流程。

具体来说，我们在改进测试的组织、命名与追踪：

- <https://github.com/kubernetes/enhancements/pull/3042>
- <https://github.com/kubernetes/test-infra/issues/24641>
- [Kubernetes SIG-Node CI Testgrid Tracker](https://docs.google.com/spreadsheets/d/1IwONkeXSc2SG_EQMYGRSkfiSWNk8yWLpVhPm-LOTbGM/edit#gid=0)

我们也在持续提升测试的可调试性并推进去 flake。

如果这些内容让你感兴趣，我们非常欢迎你加入！调试测试失败有很多可学的东西，它也会帮你熟悉 SIG Node 维护的代码。

你总能在 [SIG Node](https://github.com/kubernetes/community/tree/master/sig-node) 页面上找到这个组的信息。我们会在 maintainer track 的分享里汇报组内进展，例如 [KubeCon + CloudNativeCon Europe 2021](https://kccnceu2021.sched.com/event/iE8E/kubernetes-sig-node-intro-and-deep-dive-elana-hashman-red-hat-sergey-kanzhelev-google) 和 [KubeCon + CloudNative North America 2021](https://kccncna2021.sched.com/event/lV9D/kubenetes-sig-node-intro-and-deep-dive-elana-hashman-derek-carr-red-hat-sergey-kanzhelev-dawn-chen-google?iframe=no&w=100%&sidebar=yes&bg=no)。

加入我们，一起让 kubelet 与其他 SIG Node 组件保持可靠，让每次发布都平稳无事！

---

## 总结

- **指标要选「贡献者能感知」的那个**：任务通过率从 42% 到 90% 听起来枯燥，但它直接对应 PR 合并等待时间，这就是这个子项目值得单独存在、且能持续招到人的原因。
- **顺序很重要**：先修 merge/release 阻塞性测试（保住发布），再清周期性任务的 flake（保住日常），最后才把 bug 分诊并进会议（提前预判）。反过来做，例会会立刻沦为无底洞。
- **serial 测试是最硬的骨头**：破坏性强、运行慢、难复现，所以直到 2021 年 11 月才收尾，是两年里耗时最长的一段；它也说明「通过率最后 10%」的成本远高于前 50%。
- **一次外部变更就能打乱节奏**：dockershim 移除一次性影响近半数任务，靠的是子项目平时积累的重定向经验与人力，才做到第一个完成迁移——这类「计划外冲击」应当视为常态而非例外。
- **瓶颈不在测试而在人**：两年只培养出 2 名 approver、reviewer/approver 池依然很小，说明知识传递比修 bug 慢得多，这也是文章中把「扩大贡献者基数」列为未来目标的原因。

