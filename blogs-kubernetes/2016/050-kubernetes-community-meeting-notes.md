# Kubernetes 社区会议纪要 - 20160204

> 原文标题：Kubernetes Community Meeting Notes - 20160204
> 原文链接：https://kubernetes.io/blog/2016/02/kubernetes-community-meeting-notes/
> 发布日期：2016-02-09

---

## 核心要点

- 2 月 4 日的社区会议上，CoreOS 演示了 rkt 与 Kubernetes 的集成（俗称 "rkt-netes"），但明确不会进入 v1.2 发布。
- rkt 集成剩余的问题被归结为三点：cadvisor、DNS、以及日志相关 bug；e2e 测试套件仍需补足。
- eBay 已在 OpenStack 上跑 Kubernetes，下一步目标是反过来用 Kubernetes 管理 OpenStack 控制面，以求可控地完成升级。
- 测试基础设施成为争议焦点：Bob Wise 主张把测试基础设施列为 v1.3 的 blocker，共识是测试需跨多平台运行。
- 当前的测试流程仍要「伪造一个 Jenkins 进程」才能跑，社区希望最终收敛为「一个脚本，可指向任意集群」。

## 导读

这是 Kubernetes 社区周会（每周四 10:00 PT）的一次纪要，属于原始记录而非成文分析。它回答的是「2016 年 2 月初这个项目在忙什么」：runtime 层在谈 rkt 集成还差什么，用户侧有 eBay 这样的大规模 OpenStack 落地，工程侧则在为「测试太难跑」这件事反复讨论。价值在于它保留了大量后来被整理掉的细节——比如「additional 的 rkt 集成问题只有三个」「测试要 fake 一个 Jenkins process」这种只有参与者才说得出的现状。读完你能看到 v1.2 前夜社区的真实优先序。

---

#### 2 月 4 日——rkt 演示（祝贺 CoreOS 发布 1.0！）、eBay 把 k8s 放到 OpenStack 上并考虑把 OpenStack 放到 k8s 上、SIG、以及 flaky test 治理取得进展。

Kubernetes 贡献者社区大多数周四在 10:00PT 通过视频会议讨论项目状态。以下是最近一次会议的纪要。

- 记录人：Rob Hirschfeld
- 演示（20 分钟）：CoreOS rkt + Kubernetes [Shaya Potter]
  - 预计未来几个月会看到 rkt 与 k8s 的集成（"rkt-netes"），不会进 v1.2 发布。
  - Shaya 做了演示（视频参考：会议进行到 8 分钟处）
    - 展示了 rkt 的 CLI 启动容器
    - [注：音频有几处模糊]
    - 讨论了 k8s 与 rkt 的集成
    - rkt 社区同步会：下周 <https://groups.google.com/forum/#!topic/rkt-dev/FlwZVIEJGbY>
    - Dawn Chen：

      - 把 rkt 与 kubernetes 集成剩余的问题：1) cadvisor 2) DNS 3) 与日志相关的 bug
      - 但 e2e 测试套件还需要更多工作
- 用例（10 分钟）：eBay 在 OpenStack 上跑 k8s，以及在 k8s 上跑 OpenStack [Ashwin Raveendran]
  - eBay 目前正在 OpenStack 上运行 Kubernetes
  - eBay 的目标是用 k8s 管理 OpenStack 控制面。目标是实现升级
  - OpenStack Kolla 为控制面创建容器，用 Ansible+Docker 管理这些容器。
  - 正在做 k8s 控制面管理——Saltstack 在他们期望的规模上被证明是个管理难题。正在寻找 k8s 控制面的自动化管理方案。
- SIG 报告
- 测试更新 [Jeff、Joe 和 Erick]
  - 正在让「如何为 K8s 做贡献」的工作流更容易理解
    - [pull/19714](https://github.com/kubernetes/kubernetes/pull/19714) 里有 bot 流程的流程图，帮助用户理解
  - 需要一种一致的方式来配合 hacking 配置脚本跑测试（目前你得伪造一个 Jenkins 进程）
  - 希望建起必要的基础设施，让测试环境不那么 flaky
  - 希望把测试启动（单个或全量）与 Jenkins 解耦
  - 目标是做到「一个脚本就能跑、并且可以指向任意集群」
  - 演示包含 Google 内部的视图——正在努力把它外部化
  - 希望能收集测试运行结果
  - Bob Wise 呼吁把测试基础设施列为 v1.3 的 blocker
  - 关于测试实践的长时间讨论……
    - 共识是我们希望测试能跨多个平台工作。
    - 如果测试报告里有一份完整的状态转储会很有帮助
    - "phone-home" 收集 stack trace——应该可用
- 1.2 发布观察
- CoC [Sarah]
- GSoC [Sarah]

想参与 Kubernetes 社区，可以考虑加入我们的 [Slack 频道](http://slack.k8s.io/)、看看 GitHub 上的 [Kubernetes 项目](https://github.com/kubernetes/)，或者加入 [Kubernetes-dev Google 群组](https://groups.google.com/forum/#!forum/kubernetes-dev)。如果你特别热情，可以上面这些都做，并参加下一次社区对话——2016 年 2 月 11 日。请把自己或你想了解的话题加到[议程](https://docs.google.com/document/d/1VQDIAB0OqiSjIHI8AWMvSdceWhnz56jNpZrLs6o7NJY/edit)，并通过加入[这个群组](https://groups.google.com/forum/#!forum/kubernetes-community-video-chat)获得日历邀请。

"https://youtu.be/IScpP8Cj0hw?list=PL69nYSiGNLP1pkHsbPjzAewvMgGUpkCnJ"

> 💡 **译注**：为什么 2016 年「测试基础设施算不算 blocker」值得吵这么久？因为此时 Kubernetes 的测试入口与 Jenkins 深度耦合：想本地复现一次 e2e，得先模拟出 Jenkins 的调用环境。这导致贡献者的反馈循环以小时计，而社区规模正在快速膨胀——测试跑不动，就等于把新贡献者挡在门外。会上提的解法（解耦启动逻辑、一个脚本指向任意集群、状态转储、"phone-home" 收集 stack trace）后来都成了 Kubernetes 测试框架的基本形态；把「测试体验」提升到发布门禁的高度，是这个项目能承接社区规模的关键一步。

## 总结

- 这是一份原始周会纪要，信息零散但可信，适合当作 2016 年初项目状态的快照。
- rkt 与 Kubernetes 的集成在 v1.2 之外，剩余障碍被压缩成 cadvisor、DNS、日志 bug 三项，外加 e2e 覆盖不足。
- eBay 的路径很有代表性：先把 k8s 跑在 OpenStack 上，再反过来用 k8s 管理 OpenStack 控制面，动机是可控升级。
- 测试基础设施是本场讨论的重心，争议点在于它是否该成为 v1.3 的 blocker，倾向是「是」。
- 文末给出了参与渠道（Slack、GitHub、Google group、议程文档）与下次会议日期，属于可复用的社区参与方式。
