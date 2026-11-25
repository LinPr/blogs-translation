# 用 OCI 额度提升 CNCF 项目的 Arm64 支持

> 原文标题：Improving Arm64 support in CNCF projects with OCI credits
> 原文链接：https://www.cncf.io/blog/2026/06/15/improving-arm64-support-in-cncf-projects-with-oci-credits/
> 发布日期：2026-06-15
> 原文作者：Dave Neary（Ampere Computing 开发者关系总监）

---

## 核心要点

- 到 2025 年底，AWS 新增实例中超过 **50%**、Azure 上超过 **33%** 跑在 Arm64 CPU 上——把 Arm64 当「锦上添花」已经不再是选项，而是硬要求。
- Oracle 在 2023 年底捐出价值 **300 万美元**的 OCI Arm64（Ampere CPU）算力给 CNCF 项目，目标是让 CI 与测试覆盖跟上架构现实，而不只是发得出 Arm64 镜像。
- 真正的缺口在 CI 与测试：多数项目已能产出 Arm64 容器与 multi-arch manifest，但 GitHub 托管 Arm64 runner 的 CPU 与内存容量，撑不住大型构建矩阵、multi-arch 镜像和性能验证。
- CNCF Infra 团队可代项目开通**任意规格**的 OCI Arm64 实例作自托管 runner，起步门槛只是一张 Service Desk ticket，建议初始月度开销控制在 **5000 美元**以内。
- 用量增长极快：2025 年初 Oracle 开发者博客称，新项目接入后额度消耗「两个月就超过了去年全年的总量」，OpenTelemetry、Longhorn、Crossplane、Jaeger 等十几个项目已在受益。
- 结果层面最直接的变化是发布信心：containerd 维护者 Phil Estes 说，如今 Arm CI 挂了就不会合并；OpenTelemetry 维护者 Antoine Toulmé 说 Arm64 下载量大幅增长，自己「已经彻底转向」。

## 导读

一篇关于「基础设施捐赠怎么变成工程质量」的进展汇报。它先把 Arm64 在公有云上的渗透率摆在前面，说明为什么多架构支持已经不是加分项；然后把镜头对准大多数项目真正卡住的地方——不是能不能构建出 Arm64 镜像，而是有没有足够大、足够快的 Arm64 机器去**测试**它。Oracle 的 300 万美元 OCI 额度加上 CNCF Infra 的流程，把这个门槛降到了「开一张工单」。文章最有价值的部分是三位维护者的原话，它们说明当 Arm CI 从「可选」变成「必过」之后，项目的实际行为发生了什么变化。

---

近年来，Arm64 席卷了整个云服务提供商世界。近期报告显示，截至 2025 年底，AWS 上超过 50% 的新增实例、Azure 上超过 33% 的新增实例运行在 Arm64 CPU 上。把 Arm64 作为现代云原生计算的构建基础来支持，已不再是可选项，而是必需项。

2023 年底，Oracle Cloud 宣布将向 CNCF 项目捐赠价值 300 万美元的 Arm64 计算资源，由 Ampere Computing 的 CPU 驱动。通过这笔捐赠，Oracle 让 CNCF 项目为多架构云的现实做好了准备，并提升整个云原生生态的 Arm64 支持水平。这使 CNCF 项目能够轻松开发、构建和测试 Arm64 版本，让该架构与 x86 达到对等。

随着该架构被广泛采用，大多数 CNCF 项目已确保其发布版本兼容 Arm64，并在 x86 之外构建 Arm64 容器与多架构容器 manifest。然而 CI 与测试覆盖可能参差不齐。历史上，Arm64 构建节点与开发者环境的稀缺一直是个约束。有了 Oracle 这个计划，对 CNCF 项目来说这不再是问题。CNCF Infra 团队迄今已为几十个项目协调了这些资源的访问，使 OCI 实例可以被用作 GitHub Actions runner，以及社区成员的开发与测试环境。

### OCI Arm64 实例上的 GitHub Actions runner：有什么可用，项目怎么用

对许多项目来说，原生 Arm64 CI 历史上受限于托管 runner 的可用性与性能。虽然 GitHub 的托管 Arm64 runner 有所改善，但其受限的容量——尤其是 CPU 核数与内存——对于更大的构建矩阵、多架构容器或性能验证来说可能并不够用。

这正是 Oracle Cloud Infrastructure（OCI）额度计划想要填补的空白。CNCF Infra 团队可以协助把任意规格的 Arm64 实例开通为自托管 GitHub Actions runner，也可用于其他场景。需要更多内存或更多核心来跑长时间 CI 任务的项目，现在有了选择。

要开始使用额度，维护者通常需要提交一张 [CNCF Service Desk 工单](http://servicedesk.cncf.io/)，说明预期用途、将使用哪些 OCI 服务，以及粗略的用量估算。由于 OCI 额度是共享的社区基础设施资源，CNCF Infra 团队会施加合理的护栏，以确保长期可持续与公平访问。他们鼓励初始阶段把资源开销限制在每月 5000 美元以内，但可根据实际需求破例。

Arm 额度在 CNCF 项目中的用量增长很快。根据 [Oracle 开发者博客 2025 年初的一篇文章](https://blogs.oracle.com/developers/cncf-reports-arm-credit-use-up-precipitously)，随着新项目接入 OCI，额度消耗「两个月就超过了去年全年的总量」，而当时已有十几个项目——包括 OpenTelemetry、Longhorn、Crossplane 和 Jaeger——从这些容量中受益。

近年来，原生 Arm64 CI 明显提升了一些项目的信心与发布质量。在参与[早期试点计划](https://amperecomputing.com/blogs/ampere-computing-and-cncf-supporting-arm-native-ci-for-ncf-projects)、为 CNCF 项目提供托管 Arm64 runner 之后，多位 CNCF 项目维护者分享了他们的体会：

> 「我们对结果非常满意。Arm 上的性能比我们用旧 x86 服务器能拿到的要高得多。[…] 我们看到 Arm64 下载量大幅增长。[…] 我可以毫不含糊地说，我已经彻底转向了。」——OpenTelemetry 维护者 Antoine Toulmé

> 「Falco 确实需要 Arm64 GitHub runner，以提升对该架构的支持并扩大用户群。」——Falco 维护者 Federico Di Pierro

> 「[如果现在 Arm CI 挂了] 我们在搞清楚原因之前绝不会合并……我们现在[对 Arm64 作为目标平台]有完全的信心。」——containerd 维护者 Phil Estes

一旦你开票申请 OCI 上的 GitHub runner，Infra 团队会给你现有 OCI 托管 GitHub runner 的访问权限，并告知如何在 actions workflow 中指定该 runner 的名称。对项目来说，上手再简单不过。

如果你遇到问题——无论是在 runner 配置、workflow 集成，还是把依赖移植到 Arm 的过程中——CNCF Infra 团队和更广泛的社区都能帮忙。尽早在 Slack 上联系 CNCF 工作人员——即使他们不知道答案，也认识知道答案的人。

Arm64 支持正在迅速成为云原生项目的入场门槛。有了 OCI 额度与 CNCF Infra 的支持，通往可靠原生 CI 的基础设施障碍比以往任何时候都低，使维护者能为所有用户交付更好的软件。

> 💡 **译注**：为什么这里的关键是「CI 机器」而不是「构建产物」？因为构建一次 Arm64 镜像相对便宜——交叉编译或 QEMU 模拟都能凑合，但**跑测试**不能凑合：QEMU 模拟下的测试既慢又常因指令差异给出假结果，性能类验证更是完全失真。真正决定「敢不敢宣称支持 Arm64」的，是有没有原生 Arm64 机器把测试套件按矩阵跑完。这也是为什么一笔算力捐赠比一笔 CI 服务订阅更解决问题：它给的是任意的 CPU 核数与内存规格。

链接：

- Oracle To Donate $3 Million Arm Based Cloud Credits For CNCF Projects: <https://blogs.oracle.com/developers/3million-arm-credits>
- Oracle OCI credits are now available to CNCF projects: <https://www.cncf.io/blog/2024/02/02/oracle-oci-credits-are-now-available-to-cncf-projects-here-is-what-you-need-to-know/>
- CNCF saves $1M annually by migrating to OCI: <https://www.oracle.com/cloud/technical-case-studies/cncf/>
- CNCF triggers a platform parity breakthrough for Arm64 and x86: <https://amperecomputing.com/case-studies/cncf>
- How OpenTelemetry improved its code integrity for Arm64 by working with Ampere: <https://amperecomputing.com/case-studies/opentelemetry>
- Ampere Computing and CNCF supporting Arm native CI for CNCF projects: <https://amperecomputing.com/blogs/ampere-computing-and-cncf-supporting-arm-native-ci-for-ncf-projects>
- Announcing managed Arm CI for CNCF projects: <https://actuated.com/blog/arm-ci-cncf-ampere>

---

## 总结

**1. 架构渗透率已经越过了「可选支持」的分界线。**当 AWS 过半新增实例、Azure 三分之一新增实例都是 Arm64 时，不支持 Arm64 等于对一个相当大的用户群说不。

**2. 差距不在构建，在测试。**多架构 manifest 只能证明镜像存在；能证明它在 Arm64 上**正确工作**的，是原生 Arm64 runner 上跑完的测试矩阵与性能验证。

**3. 托管 runner 的容量是真实约束。**CPU 核数与内存不足时，大型构建矩阵、multi-arch 构建和性能回归测试要么跑不动，要么跑得没有意义。自托管、任意规格的 OCI 实例填的正是这个空。

**4. 门槛低到「一张工单」。**维护者提交 Service Desk ticket，说明用途与粗略用量，Infra 团队协助开通；建议起步控制在每月 5000 美元内，可据实际需求破例。对项目来说几乎没有决策成本。

**5. 最有说服力的指标是维护者的行为变化。**「Arm CI 挂了就不合并」这句话，比任何采用率数字都能说明 Arm64 已经从实验性目标变成发布门禁的一部分。

一句话概括：**让一个架构真正被支持，不是发个镜像，而是让它在 CI 里拥有否决权。**
