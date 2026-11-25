# 2026 云原生现状：CNCF CTO 的洞察与预测

> 原文标题：State of cloud native 2026: CNCF CTO’s insights and predictions
> 原文链接：https://www.cncf.io/blog/2026/02/19/state-of-cloud-native-2026-cncf-ctos-insights-and-predictions/
> 发布日期：2026-02-19
> 原文作者：Dotan Horovits（CNCF Ambassador）

---

## 核心要点

- CNCF 走过十年：从 Kubernetes 加约 20 家成员，长成 230 多个项目、190 多个国家、30 万以上贡献者的生态。
- Kubernetes 已从「编排器」变成云原生工作负载的事实操作系统，开发活跃度仅次于 34 岁的 Linux；靠 CSI/CRI 拆分和 K3s、Headlamp 这类项目避免自身膨胀。
- 可观测性与安全正在收敛：安全厂商收购可观测性公司即是信号，OTel 式的统一采集是跨安全、运维、分析做统一分析的地基。
- AI 不只是技术挑战，也是成本挑战：FinOps 正延伸到 AI 工作负载，GPU 微云与区域云（数据主权）兴起，Kubernetes 充当可移植性的粘合剂。
- CTO 的一个争议预测：到 2026 年底，AI 系统按提交量将跻身许多开源项目的主要贡献者之列，维护者的 review 负担会显著上升。

## 导读

这是 CNCF 大使 Dotan Horovits 与 CNCF CTO 兼联合创始人 Chris Aniszczyk 的一次年初对谈，话题从「基金会十年做了什么」一路问到「接下来会怎样」。答案的关键词不是某个具体项目，而是方法论：CNCF 不把自己锁死在「云原生」的某个狭义定义里，而是跟着用户需求持续扩边界——从容器编排，到可观测性、服务网格、平台工程、FinOps，再到今天的 AI 栈。文中几个判断值得留意：Kubernetes 的竞争力来自「克制地不长胖」，可观测性正在变成安全的底座，而 AI 的成本压力会重塑云的供给形态。最后一节关于「AI 成为顶级开源贡献者」的预测，对维护者来说更像一次预警。

---

我们刚刚庆祝了[云原生计算基金会（CNCF）十周年](https://medium.com/@horovits/cncf-ambassadors-reflections-on-10-years-of-the-cloud-native-computing-foundation-a796646db552)——这个基金会支撑着 Kubernetes，以及我们日常依赖的许多其他成功开源项目。仅这一点，就足以成为在 2026 年初坐下来与 CNCF CTO 兼联合创始人 Chris Aniszczyk 聊一聊的理由：谈谈云原生的现状，再看看接下来会发生什么。

### CNCF 的现状

[走到第十年，我心里正是那种「难以置信」的感觉](https://horovits.medium.com/cncf-ambassadors-reflections-on-10-years-of-the-cloud-native-computing-foundation-a796646db552)。一切从 Kubernetes 和大约 20 家成员起步，如今已长成一个拥有 230 多个项目、[30 万以上贡献者](https://www.cncf.io/blog/2026/01/12/a-decade-of-open-source-in-cncf-with-300000-contributors-and-counting/)、覆盖全球 190 多个国家的生态。

十年间，CNCF 的版图早已越过容器编排，把可观测性、服务网格、平台工程、FinOps，以及如今 AI 栈中的一部分也纳入进来。Chris 的解释是：这是「跟着用户需求持续演进」的结果，而不是死守某个狭隘的「云原生」定义。

#### Kubernetes：从编排器到事实上的操作系统

Kubernetes 一直是 CNCF 的基石。我们聊了它如何从最初定位的「编排器」，演变成我所说的「云原生工作负载的操作系统」。事实上，[按当前的 devstats 面板](https://www.cncf.io/blog/2026/02/09/what-cncf-project-velocity-in-2025-reveals-about-cloud-natives-future/)来看，Kubernetes 的开发活跃度仅次于 Linux（一个 34 年的项目），位列第二。

Chris 强调，Kubernetes 并没有把所有功能都吞进核心，而是把注意力放在「避免自身膨胀」上——把存储交给 CSI、把运行时交给 CRI，并用 K3s、Headlamp 这类项目改善使用体验。正是这种克制，让 Kubernetes 得以从容器场景延伸到支持 GPU/TPU 推理，以及边缘、工业乃至今天以 AI 为中心的需求。

这让我想起当年庆祝 Kubernetes 十周年时，[我与 Kelsey Hightower 的那场炉边对话](https://horovits.medium.com/kubernetes-turns-10-a-fireside-chat-with-kelsey-hightower-on-its-impact-and-future-475bbc7137a4)，以及他对 Kubernetes 角色演变的那些洞察。

> 💡 **译注**：把存储拆给 CSI、把运行时拆给 CRI，不只是「解耦」这么简单。它的真正收益是让核心 API 保持稳定：新硬件、新运行时（从 Docker 到 containerd，再到今天的各种加速器方案）可以按插件节奏演进，而不必每换一次实现就动一次 Kubernetes 主干。也正因为接口层留得干净，GPU/TPU 这类设备的调度才能以 device plugin、DRA 的形式补进来，而不是把异构硬件的逻辑写死进 kubelet。

#### 可观测性、安全与 AI：正在收敛

Chris 给了一个很有意思的观察：可观测性与安全正在融合。他指出业界的动向——传统安全厂商收购可观测性公司——这本身就说明，要在规模化前提下把安全做好，可观测性是必需品。随着 [AI 工作负载上量，可观测性数据将成为](https://horovits.medium.com/observability-for-ai-workloads-a-new-paradigm-for-a-new-era-b8972ba1b6ba)安全、运维与分析的骨干。配合统一的数据采集（OpenTelemetry 风格的工具链）与更好的插桩，Chris 认为，把这几块分析统一起来的地基已经就位。

#### AI 的 FinOps 与细分云服务的崛起

AI 不只是技术挑战，还是成本挑战。Chris 认为 FinOps 实践会延伸到 AI 工作负载上——团队正被大额的推理与训练账单折腾。这种成本压力会催生各种试验：从超大规模云，到以 GPU 为先的微云，再到主打数据主权的区域服务商。而 Kubernetes 与 CNCF 项目会成为关键的粘合剂，让可移植性与互操作性在这些形态各异的环境中成立。

#### 一个争议性预测：AI 成为顶级开源贡献者

Chris 分享了一个颇为挑衅的预测：到 2026 年底，AI 驱动的系统将跻身许多开源项目的主要贡献者之列——至少从提交量上看是这样。这会加重维护者的 review 负担，也会倒逼社区改造评审流程与工具。这里有个重要提醒：贡献量更高，并不自动等于质量更高；治理与评审会比以往任何时候都更重要。这让我回想起几年前的一桩旧事：Stack Overflow 的版主们开始被 AI 生成的编程回答淹没，其中很多看起来可信、显得很有知识，却存在重大缺陷，甚至干脆就是错的。

想了解更多？可以听听 OpenObservability Talks 的这一期节目：[A Decade of CNCF: Fireside Chat with the CTO](https://creators.spotify.com/pod/profile/openobservability/episodes/A-Decade-of-CNCF-Fireside-Chat-with-the-CTO---OpenObservability-Talks-S6E07-e3db3do)。

*本文为大使文章，最初由 Dotan Horovits 发表于 [Medium](https://horovits.medium.com/state-of-cloud-native-2026-cncf-ctos-insights-and-predictions-479e6bbf793c)。*

## 总结

- **CNCF 的十年是一条「扩边界」的曲线**：从容器编排扩到可观测性、平台工程、FinOps 与 AI 栈，驱动力是用户需求而非定义之争。这也是判断一个基金会是否健康的关键指标——它是否允许自己不断被重新解释。
- **Kubernetes 的护城河是「不长胖」**：CSI、CRI 这类接口拆分让核心保持稳定，插件层承担硬件与运行时的演进；K3s、Headlamp 则负责体验。结果是它能从无状态服务一路撑到 GPU 推理与边缘场景。
- **可观测性正在变成安全的上游**：安全厂商收购可观测性公司不是财务动作，而是能力补齐——没有足够细粒度的运行时数据，检测与响应都做不深。OTel 式统一采集的意义正在于此。
- **成本会重塑云的供给形态**：AI 账单把 FinOps 推到前排，GPU 微云、区域云之所以有机会，是成本和数据主权两条压力共同作用的结果；而跨形态的可移植性，仍然要靠 Kubernetes 这一层抽象。
- **AI 贡献量上升不等于质量上升**：维护者接下来最需要的不是更多 PR，而是能识别「看起来可信」的产出——评审流程、CI 校验与治理机制的价值会被重新定价。
