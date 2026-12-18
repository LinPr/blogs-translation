# 为你的集群做云原生安全加固

> 原文标题：Cloud native security for your clusters
> 原文链接：https://kubernetes.io/blog/2020/11/18/cloud-native-security-for-your-clusters/
> 发布日期：2020-11-18
> 原文作者：Pushkar Joglekar

---

## 核心要点

- CNCF SIG Security 发布了《云原生安全白皮书 v1.0》，由 35 位来自世界各地的成员贡献了 1200 多条评论与修改，面向企业安全负责人、金融医疗、学术界、政府和非营利组织。
- 白皮书刻意**不**围绕任何具体云原生项目展开，而是把安全注入应用生命周期的四个逻辑阶段：Develop（开发）、Distribute（分发）、Deploy（部署）、Runtime（运行时）。
- 白皮书推荐的五项 Kubernetes 原生控制是：Pod Security Policies、resource requests/limits、审计日志分析、控制面双向 TLS 认证、Secrets 管理。
- Kubernetes 只直接参与 Deploy 阶段，在 Runtime 阶段参与有限；Develop 和 Distribute 需要靠镜像签名、漏洞扫描等互补控制补齐，才能让工作负载「默认安全」。
- 白皮书给出一条 7 步上手路径，助记词是 **R.U.N.T.I.M.E.**：读白皮书 → 理解自身环境约束 → 标注适用控制项 → 与同侪讨论 → 拉上管理层 → 做风险画像 → 投入资源改进。

## 导读

容器带来的不可变性、模块化和快速升级是安全收益，但前提是你知道自己在保护什么、用什么工具保护。这篇来自 CNCF SIG Security 的文章发布了一份不绑定具体项目的云原生安全白皮书，把「安全」拆到应用生命周期的四个阶段上，每个阶段给出对应的控制项，并单独列出 Kubernetes 自身能提供的五项原生控制。如果你所在的团队正准备把安全从「上线前的一次扫描」变成贯穿开发到运行时的持续动作，文末那条 R.U.N.T.I.M.E. 路径是一个可以直接照着走的起点。

---

过去几年里，一个规模不大、以安全为关注点的小社区一直在勤勉地工作，力求加深我们对安全的理解——考虑到云原生基础设施的演进，以及与之相配的迭代式部署实践。为了让这些知识能与社区其他成员共享，[CNCF SIG Security](https://github.com/cncf/sig-security)（该小组向 [CNCF TOC](https://github.com/cncf/toc#sigs) 汇报，并与 [Kubernetes SIG Security](https://github.com/kubernetes/community/tree/master/sig-security) 保持着友好往来）的成员在 Emily Fox 的带领下合作撰写了一份白皮书，梳理了云原生安全的整体关切与最佳实践。在收到来自全球 35 位成员提出的 1200 多条评论、修改与讨论之后，我们很自豪地分享 [云原生安全白皮书 v1.0](https://www.cncf.io/blog/2020/11/18/announcing-the-cloud-native-security-white-paper)，它是企业、金融与医疗行业、学术界、政府和公益组织中安全负责人必读的材料。

> 💡 **译注**：为什么强调「不绑定具体项目」？因为安全控制的有效性取决于它处在生命周期的哪个位置，而不取决于你用哪个工具。绑定项目会让白皮书迅速过时（项目会改 API、会被替换），而按 Develop/Distribute/Deploy/Runtime 四阶段建模，换工具时只需替换该阶段的实现，判断框架不用重画。

这份白皮书试图**不**把重点放在任何特定的[云原生项目](https://www.cncf.io/projects/)上。它的意图是：对云原生应用生命周期的四个逻辑阶段——*Develop*、*Distribute*、*Deploy*、*Runtime*——进行建模，并把安全注入其中。

下图是白皮书采用的四阶段模型，以及各阶段的主要控制手段：

![白皮书把安全拆到 Develop/Distribute/Deploy/Runtime 四个阶段：Kubernetes 直接参与 Deploy、部分参与 Runtime，前两个阶段需要靠签名、扫描与可观测性补齐。](/images/posts/kubernetes/356-cloud-native-security-for-your-clusters/01-lifecycle.svg)

## Kubernetes 原生安全控制

当把 Kubernetes 用作工作负载编排器时，这一版白皮书推荐的部分安全控制如下：

- [Pod Security Policies](https://kubernetes.io/docs/concepts/security/pod-security-policy/)：在整个集群范围内，为「最小权限」工作负载提供单一事实来源
- [Resource requests 与 limits](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/#requests-and-limits)：为内存、CPU 这类共享资源设置 requests（软约束）与 limits（硬约束）
- [审计日志分析](https://kubernetes.io/docs/tasks/debug/debug-cluster/audit/)：启用 Kubernetes API 审计，并对与安全相关的事件做过滤
- [控制面认证与证书信任根](https://kubernetes.io/docs/concepts/architecture/control-plane-node-communication/)：为集群内通信启用基于受信 CA 的双向 TLS 认证
- [Secrets 管理](https://kubernetes.io/docs/concepts/configuration/secret/)：对接内置或外部的 secrets 存储

## 云原生互补安全控制

Kubernetes 直接参与了 *Deploy* 阶段，在 *Runtime* 阶段参与程度较低。要确保 Kubernetes 中的工作负载「默认安全」，就必须保证制品被安全地*开发*和*分发*。在云原生应用生命周期的所有阶段中，都存在若干与 Kubernetes 编排的工作负载互补的安全控制，包括但不限于：

- Develop（开发）：
  - 镜像签名与验签
  - 镜像漏洞扫描器
- Distribute（分发）：
  - 部署前检查，用于发现过高的权限
  - 开启可观测性与日志
- Deploy（部署）：
  - 使用 service mesh 做工作负载的认证与授权
  - 通过[网络插件](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/network-plugins/)对工作负载间通信强制执行「默认拒绝」的网络策略
- Runtime（运行时）：
  - 为工作负载部署安全监控 agent
  - 使用 SELinux、AppArmor 等对同一节点上运行的应用做隔离
  - 对照公认的安全基线，扫描节点、工作负载与编排器的配置

## 先理解，再加固

包括容器在内的云原生方式为用户带来了很大的安全收益：不可变性、模块化、更快的升级，以及跨环境的一致状态。意识到「做事的方式」发生了这一根本性变化，促使我们用云原生的视角去看待安全。对白皮书的所有作者而言，有一件事是显而易见的：如果你不了解手头的工具、模式和框架（也不清楚自己的关键资产在哪里），就很难在云原生生态中明智地决定该保护什么、怎么保护。因此，对于所有希望成为 Operations、产品研发和合规团队伙伴而非门卫的安全从业者，让我们试着*多学一点，从而更好地保护*。

我们建议按照这条 **R.U.N.T.I.M.E. 七步路径**开始云原生安全之旅：

1. **R**ead the paper and any linked material in it（读白皮书及其中的链接材料）
2. **U**nderstand challenges and constraints for your environment（理解你所处环境的挑战与约束）
3. **N**ote the content and controls that apply to your environment（标注适用于你环境的内容与控制项）
4. **T**alk about your observations with your peers（与同侪交流你的观察）
5. **I**nvolve your leadership and ask for help（让管理层参与进来并寻求帮助）
6. **M**ake a risk profile based on existing and missing security controls（基于已有与缺失的安全控制制定风险画像）
7. **E**xpend time, money, and resources that improve security posture and reduce risk where appropriate（在合适的地方投入时间、资金与资源，以改善安全态势、降低风险）

## 致谢

衷心感谢 *Emily Fox、Tim Bannister（The Scale Factory）、Chase Pettet（Mirantis）和 Wayne Haber（GitLab）*，他们为这篇博文贡献了精彩的建议。

---

## 总结

- **框架优于工具**：白皮书把安全建模在 Develop/Distribute/Deploy/Runtime 四个阶段上，而不是绑定具体项目，这样更换实现时判断框架依然成立。
- **Kubernetes 的边界要认清**：它直接负责 Deploy，部分参与 Runtime；Develop 与 Distribute 的签名、扫描、可观测性不在 Kubernetes 职责范围内，缺了它们，「默认安全」就是一句空话。
- **五项原生控制可当天落地**：Pod Security Policies、requests/limits、审计日志、控制面 mTLS、Secrets 管理，都是集群自带的机制，不需要引入新组件。
- **R.U.N.T.I.M.E. 的价值在于顺序**：先读、再理解自身约束、再标注适用项，最后才谈投入；跳过前三步直接买工具，通常只会得到一堆没人看的告警。
- 一个容易忽略的细节：「默认拒绝」的网络策略需要网络插件支持，不同 CNI 的实现细节差异很大，落地前应先确认插件是否真的强制执行。
