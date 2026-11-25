# 重新思考云原生生态中的威胁检测与响应

> 原文标题：Rethinking threat detection and response in cloud native ecosystems
> 原文链接：https://www.cncf.io/blog/2024/02/01/rethinking-threat-detection-and-response-in-cloud-native-ecosystems/
> 发布日期：2024-02-01

---

## 核心要点

- 传统 EDR 用 `SIGKILL` 直接杀进程，在 Kubernetes 里过于粗暴：进程没有清理机会，可能丢数据、损坏状态，而运维团队甚至不知道发生过什么。
- 云原生的正确做法是先 `SIGTERM` 走优雅终止，再由 pod 自己收尾；Falco Talon 把这一步做成无需写代码的响应引擎，用 YAML 规则声明「检测到什么 → 执行什么动作」。
- Falco Talon 提供三类动作：`kubernetes:terminate`（优雅终止工作负载）、`kubernetes:networkpolicy`（按可疑 IP 自动下发 NetworkPolicy）、`kubernetes:labelize`（给可疑 pod 打标签）。
- 自动化最关键的一环是「打标签」：Calico 那类方案的 `quarantine=true` 默认拒绝策略本身有效，但一直靠人工 `kubectl label` 触发，响应窗口就是人力窗口。
- 遗留 EDR 与 DevOps 冲突的根因是黑盒：运维看不到检测引擎为何终止工作负载；Falco 用开源、可定制的 YAML 规则引擎把决策过程摊开，也能排除误报。
- 网络安全的范式同步从「边界防火墙」转向「工作负载级 NetworkPolicy」，零信任下的即时响应基于标签而非 IP 封禁。

## 导读

这篇文章回答的问题是：在 Kubernetes 这种高度动态的环境里，检测到威胁之后到底该怎么「处置」。作者的论证线索是从「杀进程」这一传统 EDR 的默认动作出发，指出它在云原生下的三个副作用——无清理机会、运维不知情、应用可用性受损——然后给出替代方案：用 Kubernetes 原生的优雅终止与 NetworkPolicy 动作，通过 Falco Talon 以 YAML 声明式地自动执行。文中还重点讨论了网络层响应的落地细节：Calico 的 `quarantine=true` 策略设计得不错，但触发动作长期依赖人工，而这正是自动化的价值所在。读完后你能判断自己的响应链条卡在「检测」还是「处置」这一环。

---

*本文为社区投稿，原文首发于 [DZone](https://dzone.com/articles/rethinking-threat-detection-and-response-in-cloud)，作者 Nigel Douglas。*

在高度动态的[云原生](https://dzone.com/articles/what-is-cloud-native-architecture)环境中，传统的威胁检测与响应（Threat Detection and Response，TDR）方法正日益暴露其局限。凭借独特的架构与运行特性，[Kubernetes](https://dzone.com/refcardz/getting-started-kubernetes) 要求我们重新评估处理安全威胁的方式，尤其是在端点检测与响应（Endpoint Detection & Response，EDR）方案的语境下。

## 传统 EDR 方法：SIGKILL 及其局限

传统上，[EDR](https://dzone.com/articles/a-brief-history-of-edr-security) 方案严重依赖 Linux 系统中的 Signal Kill（`SIGKILL`）命令来终止被视为恶意或有风险的进程。`SIGKILL` 是一种突兀的方法，它强制停止进程及其运行中的线程，不给进程任何完成清理操作的机会。虽然在终止进程上很有效，但这种暴力手段可能带来[意外后果](https://turnoff.us/geek/dont-sigkill/)，比如数据丢失或损坏。这种方法适合那些「立即停止高于一切」的系统，但在云原生世界里，这样的做法过于粗暴，对关键业务应用尤其如此。

## 需要更细腻的方法：SIGTERM 与 Kubernetes

在 Kubernetes 环境中，通常采用更细腻的做法。在使用 `SIGKILL` 之前，会先发送 `SIGTERM` 命令，给容器优雅关闭的机会。这种优雅终止的方式体现了云原生生态的一条关键原则：在激进的威胁缓解与维持系统完整性和稳定性之间需要平衡。这正是 Falco Talon 登场之处。它被设计为一个开源的响应引擎（Response Engine），专门用于在 Kubernetes 中隔离威胁。它以无需写代码（no-code）的方式增强了 Falco 这个云检测引擎。[DevOps](https://dzone.com/articles/an-introduction-to-devops?fromrel=true) 团队可以编写简单的 [Talon 规则](https://github.com/Issif/falco-talon/blob/main/rules.yaml)，实时响应 Falco 事件。

## Falco Talon：连接 DevOps 与 DevSecOps

Falco Talon 代表了我们在云原生系统中处理 TDR 方式的范式转变。与只专注于杀进程的传统 EDR 方案不同，Falco Talon 提供了[优雅终止工作负载](https://github.com/Issif/falco-talon?tab=readme-ov-file#kubernetesterminate)的选项。这种方式不仅更有效地缓解风险，也与 DevOps 最佳实践高度契合。

安全团队可以用 Kubernetes 原生的语言（YAML）编写 Falco 安全规则，从而实现更透明、更协作的安全管理。DevOps 团队可以直接通过 Helm 与 agent 交互，在不牺牲系统稳定性的前提下平滑升级与回滚。这种把安全集成进 DevOps 工作流的做法，弥合了 DevOps 与 [DevSecOps](https://dzone.com/refcardz/introduction-to-devsecops) 之间的间隙，促成了更整体、更有效的云原生安全方法。

下图对比两种处置路径：

{{< figure src="/images/posts/cncf/694-rethinking-threat-detection-and-response-in-cloud-native-ecosystems/01-response-paths.svg"
    caption="两种威胁处置路径：传统 EDR 直接 SIGKILL，进程无清理机会、运维无感知；Falco Talon 走 Kubernetes 原生动作，先 SIGTERM 优雅终止，并可附带 NetworkPolicy 与标签隔离。" >}}

## 优雅终止的运维影响

当检测到威胁时，例如在权限过高的工作负载上出现终端 shell 活动，响应不是粗暴的强制终止，而是优雅地关闭 pod。这种方式确保 DevOps 团队能立即收到通知，并按需采取适当行动调整安全上下文。这与传统 EDR 方法形成鲜明对比——在后者中，运维团队可能对 `SIGKILL` 行为一无所知，结果问题比解法还多。

你在生产环境中的 Web 应用会优雅处理终止，以把对终端用户的影响降到最低，而恢复时间必须尽可能短。通过与预期的 Kubernetes 原语（例如 **kubernetes:terminate**）直接交互，而不是套用 `SIGKILL` 这种古老、遗留的做法，这个信号让 pod 知道自己即将被关闭。

应用代码会监听该事件并在此刻开始干净地关闭。按照 Google Cloud 的开发者倡导者 [Sandeep Dinesh](https://cloud.google.com/blog/products/containers-kubernetes/kubernetes-best-practices-terminating-with-grace) 的说法，这个过程可能包括停止所有长连接（例如数据库连接或 WebSocket 流），同时保存当前状态，最终避免潜在的数据丢失。

## 网络安全的新范式

从基于边界的防火墙转向以 Kubernetes Network Policy 形式实现的工作负载级安全，是这一演进的另一个侧面。Calico 和 Cilium 这类工具让安全与运维团队不再需要[直接与 IPTables 进行复杂的交互](https://docs.tigera.io/calico/latest/reference/architecture/data-path)，降低了因潜在错误配置导致服务中断的风险。但这一转变也要求有健壮的零信任网络设计：即时威胁响应更多基于被赋予的标签，而不是显式拒绝某个 IP 地址。

## Falco Talon 与 Network Policy 的执行

Falco Talon 把能力扩展到网络安全。当 Falco 检测到可疑 IP 地址时，Talon 可以[根据检测到的 IP 自动执行细粒度的 NetworkPolicy](https://github.com/Issif/falco-talon?tab=readme-ov-file#kubernetesnetworkpolicy)。在威胁能跨互联服务快速传播的云原生环境中，这种主动方式至关重要。通过用 **kubernetes:networkpolicy** 动作自动执行 NetworkPolicy，Falco Talon 确保对检测到的威胁做出迅速而精确的响应，把系统大范围失陷的风险降到最低。

## Falco Talon 与自动打标签的必要性

正如一场面向 AWS 的 Calico 网络安全[研讨会](https://aws.amazon.com/blogs/apn/implementing-zero-trust-workload-security-on-amazon-eks-with-calico/#:~:text=Implement%20a%20Security%20Policy%20if%20a%20Threat%20is%20Detected)所强调的，当时建议用户基于匹配的标签上下文实施默认拒绝（default-deny）网络策略。在这个例子里，如果 pod 带有 **quarantine=true** 标签，那么所有流量都会被[这份 NetworkPolicy 配置](https://raw.githubusercontent.com/tigera-solutions/aws-howdy-parter-calico-cloud/main/policies/quarantine.yaml)记录并拒绝。但这个过程本身并不真正自动化。假设威胁是在 Kubernetes pod 中运行的 XMRig 这类挖矿程序，DevOps 团队需要先识别出挖矿活动，然后执行类似下面的命令，才能在该 pod 上激活网络策略：

```bash
kubectl label <pod-name> -n <pod-namespace> -l quarantine=true
```

> 💡 **译注**：这条命令其实还有一处值得注意的地方——`kubectl label` 的 `-l` 参数是「按标签选择器筛选对象」，不是「设置标签」。给单个 pod 设标签的写法应是 `kubectl label pod <pod-name> -n <pod-namespace> quarantine=true`。原作者保留的是示意写法，实际使用时注意别把 `-l` 用错，否则命令会因为缺少要设置的标签而报错。

Falco Talon 解决了这个两难。Falco 能在毫秒级检测到挖矿程序[通过 Stratum 协议发起系统调用](https://thomas.labarussias.fr/falco-rules-explorer/?hash=b22719ac071b8de3c7e0ec92dcab21cb)。当 Falco 检测到该事件，Talon 就可以执行 **kubernetes:labelize** 动作，为 pod 添加、修改或删除关联标签。能够[即时给可疑 pod 打上标签](https://github.com/Issif/falco-talon/blob/main/deployment/helm/rules.yaml#L12-L16)，与下面这份 Kubernetes Network Policy 所期望的自动化正好互补。

## 遗留 EDR 技术与 DevOps 最佳实践

遗留 EDR 技术难以与 DevOps 最佳实践对齐的根本原因之一，是它们在威胁检测上普遍采用闭源、黑盒的方式。在许多企业里，运维团队接触不到托管检测与响应（Managed Detection and Response，MDR）平台。这种不可及性让他们对检测引擎为何终止工作负载一无所知，从而带来显著的运维挑战。作为 DevOps 模式中不可或缺的一环，运维团队需要透明性以及有效排障与响应的能力。这正是传统 EDR 工具的短板：其不透明的特性限制了对安全事件的理解与处置空间。

相比之下，Falco 提供的方案更符合 DevOps 原则。它采用透明、开源且完全可定制的规则引擎，让开发者和安全从业者都能用一门普遍可理解的语言——YAML——来定义和调整安全策略。这种方式不仅促进开发与安全团队之间的协作，也提升了运维效率。通过允许识别与排除误报，运维团队可以微调系统以避免不必要的干扰。在 DevOps 环境中，这种控制力与可见性至关重要，因为应用的快速迭代与部署要求安全方法敏捷且可适配。

从遗留 EDR 工具转向 Falco 这类方案，意味着走向更集成、更透明、更灵活的安全实践。在云原生格局中，这些实践是必需的——在这里，DevOps 不只是一套方法论，而是运维成功的关键框架。

## 结论：转向自适应、集成的 TDR 策略

云原生生态中威胁检测与响应的演进不只是技术升级，更是思维方式的根本转变。从「一刀切」的杀进程做法转向更具自适应性的集成策略，反映出对现代[云检测与响应](https://sysdig.com/solutions/cloud-threat-detection-and-response/)（Cloud Detection & Response，CDR）方法复杂性与细微差别的更深理解。通过采用 Falco Talon 这类工具，组织可以确保其 TDR 策略不仅在缓解风险上有效，也与云原生系统的运维与开发现实相协调。

在这个新时代，安全团队与运维团队之间的协作是关键。安全不再是孤立的职能，而是云原生应用整个生命周期中不可分割的一部分。随着我们继续应对云原生技术带来的挑战与机遇，重新思考威胁检测与响应的方式，就不只是「值得建议」，而是「必须」。

---

## 总结

- **处置动作要和平台语义对齐**：`SIGKILL` 是 Linux 层面的暴力手段，`kubernetes:terminate` 走的是 Kubernetes 原生的优雅终止链路（`SIGTERM` → 应用清理 → 退出），后者才让「响应」与「可用性」不冲突。
- **响应迟滞往往不在检测而在触发**：Calico 的 `quarantine=true` + default-deny 策略本身是成熟设计，缺的是从「Falco 告警」到「打上标签」之间那一步自动化。`kubernetes:labelize` 补的就是这一步。
- **网络层响应的粒度从 IP 转向标签**：零信任设计下按 IP 拒绝难以维护且易误伤，改用标签选择器才能跟上 pod 的快速创建与销毁。
- **透明性是可运维性的前提**：黑盒 MDR 平台让运维不知道负载为何被终止，排障无从下手；开源规则 + YAML 让策略可审阅、可调整、可排除误报，这才谈得上 DevSecOps 协作。
- **原文示例命令有笔误**：给单个 pod 打标签不应带 `-l`（那是选择器参数），照抄会失败。这类「文档里的错误」在实际落地时最容易浪费排障时间。
- 一句话：云原生威胁响应的目标不是「杀掉可疑进程」，而是「在不破坏系统稳定性的前提下隔离威胁」，这决定了动作必须用平台的声明式原语表达，而不是靠信号量硬来。
