# LitmusChaos 在低层环境中的采用增长：Infor、Emirates NBD、Wingie Enuygun 的实践

> 原文标题：LitmusChaos gains adoption in lower environments
> 原文链接：https://www.cncf.io/blog/2024/11/13/litmuschaos-gains-adoption-in-lower-environments/
> 发布日期：2024-11-13

---

## 核心要点

- LitmusChaos 的采用重心正在从生产环境转向 **staging、development、pre-production** 等低层环境，目标是在变更上线前就把故障场景验证完。
- **Emirates NBD** 从 playground 集群的 PoC 起步，由 SRE 团队在非生产集群做故障注入，并把测试从手工推进到自动化。
- **Infor** 把 LitmusChaos 作为产品韧性团队的基础，主要覆盖开发与预生产环境，通过混沌工程工作坊先验证韧性假设，再向 CI/CD 流水线扩展。
- **Wingie Enuygun** 把混沌实验嵌入 QA 周期，在预生产阶段发现瓶颈与潜在缺陷。
- 最新版本为 **LitmusChaos 3.12.x**，配合 getting started 指南即可在自有工作负载上开始混沌工程。

## 导读

这篇是 LitmusChaos 社区的项目动态：三家不同行业的企业在同一件事上得出了相同结论——混沌实验放在低层环境做，性价比最高。文章分别简述了 Emirates NBD（金融）、Infor（企业软件）、Wingie Enuygun（旅游科技）的落地路径，共同点是从小范围 PoC 开始、以 SRE 或 QA 团队为主力、逐步自动化。如果你正在评估「混沌工程该在哪一层环境做」，这三个案例给出的答案是：先在预生产把假设打完，再考虑要不要动生产。

---

随着企业持续扩展系统规模，韧性与稳定性始终是关键。在不影响生产环境的前提下，用真实世界的故障场景测试这些能力，是必不可少的。

近几个月，作为开源混沌工程工具的 LitmusChaos 获得了显著的增长势头，尤其是在 staging、development、pre-production 这类低层环境中。通过让团队在更早阶段验证韧性，LitmusChaos 帮助组织在问题进入生产之前就发现它们，从而建立信心、降低代价高昂的停机风险。随着 **Infor**、**Wingie Enuygun Company** 与 **Emirates NBD** 等知名公司的近期采用，LitmusChaos 正日益被视为动态环境中保障韧性的关键工具。

下图示意这种「韧性左移」的路径：

{{< figure src="/images/posts/cncf/1027-litmuschaos-gains-adoption-in-lower-environments/01-shift-left.svg"
    caption="韧性左移：同一套混沌实验越早执行，修复成本越低；三家企业的切入点分别落在开发、非生产集群与预生产 QA 阶段。" >}}

## 更多企业继续在低层环境中采用 LitmusChaos

最近这一波采用者说明，企业正在生命周期早期构建韧性，在各类低层环境中运行受控的混沌实验：

### Emirates NBD

*对 Emirates NBD 而言，LitmusChaos 最初只是一个 playground 集群环境中的概念验证，此后已成为其韧性测试中不可或缺的一部分。他们的站点可靠性工程（SRE）团队最初在非生产集群中部署 Litmus，聚焦低层环境来模拟故障场景。通过运行自动化混沌测试，Emirates NBD 得以在生产之前就确保基础设施的健壮性与可靠性。在低层环境中从手工测试转向自动化测试，使 SRE 团队能够主动管理风险，也让 LitmusChaos 成为其韧性战略的基石。*

### Infor

*在 Infor，LitmusChaos 是其产品韧性团队韧性实践的基础。Infor 主要聚焦开发与预生产环境，采用 LitmusChaos 来对基于 Kubernetes 的工作负载模拟故障。通过混沌工程工作坊，Infor 的各团队在生产之前就验证韧性假设。通过在早期模拟真实故障，Infor 建立了一种以韧性为导向的文化，既提升了产品质量，也为未来把混沌测试集成进 CI/CD 流水线铺平了道路。*

### Wingie Enuygun Company

*旅游科技领域的领先者 Wingie Enuygun Company 利用 LitmusChaos 在预生产环境的 QA 周期中增强韧性。通过把混沌实验集成进 QA 流程，他们能在问题到达生产之前就发现瓶颈与潜在缺陷，从而主动修复脆弱点。这种方法使 Wingie Enuygun 能够在多个平台上维持系统韧性，让他们对生产稳定性有信心，并确保为客户提供优化的旅行体验。*

> 💡 **译注**：为什么要把混沌实验压在低层环境而不是生产？原因有三层。其一，低层环境里跑实验不需要「爆炸半径」控制——不需要担心把真实用户打挂，因此可以放心注入节点宕机、网络分区、Pod 驱逐这类破坏性故障。其二，故障发现得越早，修复成本越低：在预生产发现一个重试缺失，改几行代码即可；在生产发现同样的缺陷，代价是事故复盘、SLA 赔付与用户信任。其三，低层环境允许反复执行，而混沌工程的价值恰恰来自「持续跑」——一次性演练只能验证某个快照，只有把实验纳入每次发布的流程，才能保证韧性不会随代码演进悄悄退化。

通过这些近期采用可以看出，对于希望在整个基础设施中培育韧性的企业来说，LitmusChaos 正变得不可或缺。通过让团队在受控的低层环境中测试韧性，LitmusChaos 不仅帮助组织及早处理脆弱点，也培育了一种保护生产稳定性的主动文化。

## 今天就采用 LitmusChaos

随着最新的 LitmusChaos [3.12.x 版本](https://github.com/litmuschaos/litmus/releases/tag/3.12.0)发布，在你自己的工作负载上开始混沌工程从未如此容易。按照 [getting started 指南](https://docs.litmuschaos.io/docs/getting-started/installation)探索 LitmusChaos，开始实施能带来实质改变的韧性实践。

准备好采用 LitmusChaos 了吗？请在[这个 issue](https://github.com/litmuschaos/litmus/issues/2191) 下留言，说明你正在如何使用它。可以在 CNCF Slack 的 [#litmus](http://slack.litmuschaos.io) 频道与开发者交流，或加入 [GitHub](https://github.com/litmuschaos/litmus) 上的讨论。探索混沌工程的力量，让你的系统今天就具备韧性。

---

## 总结

- **三个案例的共同路径是「小步起步」**：playground 集群 PoC → 非生产集群 → 自动化，没有一家是从生产环境开始做混沌的。
- **主力团队不同，落点相同**：Emirates NBD 交给 SRE、Wingie Enuygun 交给 QA、Infor 由产品韧性团队牵头，但都选择在变更到达生产之前拦截问题。
- **自动化是从 PoC 走向常态的分界线**：手工演练只能证明「某个时间点系统扛得住」，只有把实验纳入流水线，韧性才能随每次发布被重新验证。
- **Infor 的下一步值得注意**：把混沌测试接进 CI/CD，意味着故障注入从「项目」变成「门禁」——这一步做完，韧性才真正成为工程流程的一部分。
- 一句话概括：LitmusChaos 的这波增长说明，混沌工程的价值不在于敢在生产搞破坏，而在于敢在预生产反复搞破坏。
