# 宣布成立 Checkpoint/Restore 工作组

> 原文标题：Announcing the Checkpoint/Restore Working Group
> 原文链接：https://kubernetes.io/blog/2026/01/21/introducing-checkpoint-restore-wg/
> 发布日期：2026-01-21
> 原文作者：Radostin Stoyanov、Viktória Spišaková、Adrian Reber、Peter Hunt

---

## 核心要点

- Kubernetes 社区成立新的 Checkpoint Restore 工作组（WG），专门推动 Checkpoint/Restore 能力与 Kubernetes 的集成。
- 目标场景有 6 类：交互式负载的资源优化、长初始化应用的启动加速、长跑任务的周期性容错、被抢占时保留运行状态的调度、跨节点迁移、以及安全事件取证。
- 这个 WG 同时充当 Kubernetes 社区与 CRIU（Checkpoint/Restore in Userspace）生态之间的对话通道。
- 相关工作已覆盖 4 个 CRIU 生态项目：`CRIU`、`checkpointctl`、`criu-coordinator`、`checkpoint-restore-operator`。
- 例会每两周的周四 17:00 UTC 举行，频道是 Slack `#wg-checkpoint-restore`，另有邮件列表与会议录像。

## 导读

这是一则社区公告，信息量集中在「为什么要立这个工作组」上：checkpoint/restore 已经不是实验室话题，Jupyter 笔记本、AI 聊天机器人、Java 应用、LLM 推理服务、分布式训练都在等它。工作组要做的事情很务实——把 Kubernetes 里分散的需求和 CRIU 生态里已有的工具对齐，让两边知道彼此缺什么。文末给出了参与方式：例会时间、Slack 频道、邮件列表，以及 KubeCon EU 2026 的两场相关议程。

---

围绕 Kubernetes 的社区包含若干 Special Interest Group（SIG）和 Working Group（WG），它们为感兴趣的贡献者之间就重要话题展开讨论提供场所。今天我们想宣布新的 [Kubernetes Checkpoint Restore WG](https://github.com/kubernetes/community/tree/master/wg-checkpoint-restore)，它专注于把 Checkpoint/Restore 功能集成进 Kubernetes。

## 动机与使用场景

工作组里讨论过若干高层场景：

- 优化交互式工作负载的资源利用率，例如 Jupyter notebook 和 AI 聊天机器人；
- 加速初始化时间很长的应用启动，包括 Java 应用和 [LLM 推理服务](https://doi.org/10.1145/3731599.3767354)；
- 用周期性 checkpoint 为长时间运行的工作负载提供容错能力，例如分布式模型训练；
- 提供[感知中断的调度](https://doi.org/10.1007/978-3-032-10507-3_3)，配合透明的 checkpoint/restore，让低优先级 Pod 可以被抢占，同时保留应用的运行时状态；
- 为负载均衡和维护而支持 Pod 跨节点迁移，且不中断工作负载；
- 支持取证式 checkpoint，用于调查和分析网络安全事件，例如网络攻击、数据泄露和未授权访问。

贯穿这些场景的目标，是促成 Kubernetes 社区与不断壮大的 Checkpoint/Restore in Userspace（CRIU）生态之间的想法交流。CRIU 社区包含多个支撑上述用例的项目，其中包括：

- [CRIU](https://github.com/checkpoint-restore/criu) —— 对运行中的应用和容器做 checkpoint 与 restore 的工具
- [checkpointctl](https://github.com/checkpoint-restore/checkpointctl) —— 对容器 checkpoint 做深入分析的工具
- [criu-coordinator](https://github.com/checkpoint-restore/criu-coordinator) —— 用 CRIU 对分布式应用做协同 checkpoint/restore 的工具
- [checkpoint-restore-operator](https://github.com/checkpoint-restore/checkpoint-restore-operator) —— 管理 checkpoint 的 Kubernetes operator

关于 checkpoint/restore 与 Kubernetes 集成的更多信息也可以见[这里](https://criu.org/Kubernetes)。

> 💡 **译注**：为什么这件事非要在 Kubernetes 层做？CRIU 本身早就能冻结和恢复单个进程甚至整个容器，但它不知道「Pod」是什么——谁该被 checkpoint、状态存到哪、恢复后调度到哪个节点、和卷/网络怎么对应，这些都是编排层的问题。反过来说，Kubernetes 的调度器也不知道「这个 Pod 可以被冻结」这一事实，于是抢占只能杀掉重来。工作组存在的意义就是把这两套语义接起来，而不是再造一个 CRIU。

## 相关活动

在 KubeCon EU 2025 上我们做过关于[透明 checkpoint](https://sched.co/1tx7i) 的分享，之后我们很高兴邀请你参加 KubeCon + CloudNativeCon Europe 2026 上的[圆桌讨论](https://sched.co/2CW6P)和 [AI + ML 专场](https://sched.co/2CW7Z)。

## 与我们联系

如果你有兴趣为 Kubernetes 或 CRIU 做贡献，有几种参与方式：

- 参加我们每两周一次的例会（周四 17:00 UTC），Zoom 链接见我们的[会议记录](https://docs.google.com/document/d/1ZMtHBibXfTw4cQerM4O4DJonzVs3W7Hp2K5ml6pTufs/edit)；往期会议录像见[这里](https://www.youtube.com/playlist?list=PL69nYSiGNLP1P7F40IMVL3NsNiIm5AGos)。
- 在 [Kubernetes Slack](http://slack.k8s.io/) 上和我们聊天：[#wg-checkpoint-restore](https://kubernetes.slack.com/messages/wg-checkpoint-restore)
- 发邮件到 [wg-checkpoint-restore 邮件列表](https://groups.google.com/a/kubernetes.io/g/wg-checkpoint-restore)

本文是对[原文](https://www.kubernetes.dev/blog/2026/01/21/introducing-checkpoint-restore-wg/)的镜像。

---

## 总结

- **定位**：这是一个 WG，不是 KEP，也不是某个具体特性的实现；它先解决「谁跟谁谈」的问题，再产出设计。
- **需求侧已经具体**：六个场景都指向同一件事——应用状态值得被保存和搬运，而不是每次重算、重启或直接杀掉。
- **生态侧已有工具**：`CRIU` 负责冻结与恢复，`checkpointctl` 负责检查 checkpoint 内容，`criu-coordinator` 负责分布式协同，`checkpoint-restore-operator` 负责在 Kubernetes 里管理 checkpoint。
- **参与门槛低**：双周例会公开、有录像、有 Slack 频道和邮件列表，KubeCon EU 2026 还有圆桌与 AI + ML 两场活动可以面谈。
- 一句话概括：Kubernetes 终于要给「把运行中的进程存起来再搬到别处」这件事一个正式的家。
