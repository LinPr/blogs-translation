# Ingress NGINX：Kubernetes 指导委员会与安全响应委员会的声明

> 原文标题：Ingress NGINX: Statement from the Kubernetes Steering and Security Response Committees
> 原文链接：https://kubernetes.io/blog/2026/01/29/ingress-nginx-statement/
> 发布日期：2026-01-29
> 原文作者：Kat Cosgrove（Steering Committee）

---

## 核心要点

- **2026 年 3 月，Kubernetes 将让 Ingress NGINX 退休**，而它承载着约一半云原生环境的关键入口流量。
- 退休后不再有任何版本的 bug 修复、安全补丁或任何形式的更新；继续使用等于把用户暴露在攻击面之下。
- 现有部署不会自动失效，因此**不主动检查就可能在被攻破之前都不知道自己受影响**。
- 自查命令：`kubectl get pods --all-namespaces --selector app.kubernetes.io/name=ingress-nginx`（需集群管理员权限）。
- 没有一个替代品是「直接替换」；迁移需要规划和工程投入，官方给出的时间窗口是两个月。
- 根因是长期只有一两人业余维护，外加历史技术债与设计决策放大安全缺陷；即便资源到位也已无法继续维护。

## 导读

这是一份联合声明，而不是技术提案：Kubernetes 指导委员会与安全响应委员会一起出面，说明 Ingress NGINX 的退休不可推迟，并且强调「现有部署继续可用」这件事本身就是最大的风险——因为它掩盖了「不再修复」这一事实。文中给出一条自查命令、迁移方向的建议，以及为什么即便有人愿意投入资源也已经无法继续维护的理由。读完应该立刻做一件事：确认自己的集群是否在依赖它。

---

**2026 年 3 月，Kubernetes 将让 Ingress NGINX 退休——这件关键基础设施承载着大约一半云原生环境的入口。** Ingress NGINX 的退休在 2026 年 3 月[已经宣布](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/)，此前已有多年[公开警告](https://groups.google.com/a/kubernetes.io/g/dev/c/rxtrKvT_Q8E/m/6_ej0c1ZBAAJ)指出该项目急需贡献者与维护者。项目退休后，不会再有任何 bug 修复版本、安全补丁，也不会有任何形式的更新。这不能被忽视、被敷衍，也不能拖到最后一刻才处理。这次情况的严重性，以及立即开始迁移到 [Gateway API](https://gateway-api.sigs.k8s.io/guides/getting-started/) 或众多[第三方 Ingress controller](https://kubernetes.io/docs/concepts/services-networking/ingress-controllers/) 之一的重要性，怎么强调都不过分。

把话说得再清楚一点：在退休之后仍选择留在 Ingress NGINX 上，会让你和你的用户暴露在攻击之下。现有的替代方案没有一个是可以直接替换的 drop-in replacement。这需要规划与工程时间。你们当中有一半人会受影响。你只剩下两个月准备时间。

**已有部署会继续工作，所以除非你主动检查，否则你可能直到被攻破都不知道自己受影响。** 大多数情况下，你可以用集群管理员权限运行 `kubectl get pods --all-namespaces --selector app.kubernetes.io/name=ingress-nginx` 来确认自己是否依赖 Ingress NGINX。

尽管它广受欢迎、被各种规模的公司广泛使用，尽管维护者一再呼吁帮助，Ingress NGINX 项目始终没有得到它急需的贡献者。根据 Datadog 的内部研究，目前约 50% 的云原生环境依赖这个工具，而过去几年里，它只由一两个人在业余时间维护。在人力不足以把这个工具维护到我们和用户都认为安全的标准的情况下，负责任的选择是让它收尾，并把精力重新投向 [Gateway API](https://gateway-api.sigs.k8s.io/guides/getting-started/) 这类现代替代方案。

我们做这个决定并不轻松；尽管它现在带来了不便，但为了所有用户和整个生态的安全，这是必要的。遗憾的是，Ingress NGINX 当初设计时的灵活性曾经是优点，如今却成了无法解决的负担。随着技术债不断堆积，加上一些会放大安全缺陷的根本性设计决策，即使资源真的到位，继续维护这个工具也已经不再合理，甚至不再可能。

> 💡 **译注**：为什么说「即使资源到位也无法继续维护」？这指向的是设计层面的沉没成本：这个 controller 的灵活性很大程度上来自允许用户通过注解注入近乎任意的 NGINX 配置（历史上最典型的是 `snippets` 注解），而「可注入任意配置」与「多租户安全边界」天然冲突——你没法在保留任意配置注入的同时保证租户隔离。要修掉这类缺陷就得重写整个配置生成模型，那等于做一个新项目，而不是维护旧项目。这也解释了为什么官方把方向定在 Gateway API，而不是「再找一个 Ingress controller 顶上」：后者只是换个人承担同样的结构性问题。

我们联合发布这份声明，是为了强调这次变更的规模，以及如果忽视这个问题、相当比例的 Kubernetes 用户将面临的严重风险。当务之急是现在就检查你的集群。如果你依赖 Ingress NGINX，必须立刻开始规划迁移。

谢谢，

Kubernetes Steering Committee

Kubernetes Security Response Committee

---

## 总结

- **时间与性质**：2026 年 3 月退休；不是功能下线，而是「安全修复永久停止」，风险属于静默累积型。
- **影响面**：约 50% 的云原生环境（据 Datadog 内部研究）依赖它，其中不少是无感的间接依赖——托管平台、Helm chart 默认值、历史 manifest 都可能带进来。
- **立刻要做的事**：跑 `kubectl get pods --all-namespaces --selector app.kubernetes.io/name=ingress-nginx`，并对自建 manifest 额外核对镜像名与 namespace，因为 label 可能被改过。
- **迁移不能当成换件**：没有 drop-in replacement，Gateway API 的 Gateway/HTTPRoute 与 Ingress 的资源模型不同，注解语义也不通用，需要重新设计路由与 TLS 配置。
- **两个月的含义**：这是「开始规划」的窗口，不是「完成迁移」的窗口；复杂环境应优先把入口流量按 hostname 分批切走。
- 一句话：官方用两个委员会联署的方式说同一件事——留在 Ingress NGINX 上不再是「暂时不动」，而是「已知风险敞口」。
