# Kubernetes 十岁了：胜利、试炼，以及仍在继续的安全之战

> 原文标题：Kubernetes turns 10: triumphs, trials, and the ongoing battle for security
> 原文链接：https://www.cncf.io/blog/2024/06/04/kubernetes-turns-10-triumphs-trials-and-the-ongoing-battle-for-security/
> 发布日期：2024-06-04
> 原文作者：Nigel Douglas（Sysdig 高级开发者布道师）

---

## 核心要点

- Kubernetes 2014 年公开发布时安全并非重点：RBAC 要等到 2017 年 3 月的 v1.6，NetworkPolicy 要等到 2016 年 7 月的 v1.3（由 Calico 的 Casey Davenport 提交的 PR 合入）。
- 十年间真正被攻击者利用的高危漏洞数量其实不多：`CVE-2018-1002105`（API server 权限提升）与 `CVE-2020-8554`（中间人劫持 LoadBalancer/ClusterIP）是两个代表，后者可用 Falco 检测。
- PSP 在 1.21 被弃用的原因是可用性太差——用户常常在不知情的情况下授予了超出预期的权限，也难以查清当前生效的是哪条 PSP；替代品是 Pod Security Admission 或 OPA/Gatekeeper。
- 开发者侧的三条硬性实践：用 Pod Security Admission 定义隔离级别、RBAC 里避开通配符与 `cluster-admin`/`system:masters`、补齐镜像扫描（如 Trivy）。
- 网络策略的边界在扩大：从只能拦端口和 IP 的 K8s 原生 NetworkPolicy，到 Cilium 的 DNS 策略与多集群网络；sidecar 转向 DaemonSet 也改善了服务网格的可靠性与安全。

## 导读

Kubernetes 十周年之际，这篇文章没有回顾功能清单，而是挑了一条更窄也更有价值的主线：这十年里它究竟在安全上补了哪些课、又还剩哪些课没补。作者把时间线拆成三段——出厂时缺什么（RBAC、网络策略）、出了哪些真被利用的漏洞、PSP 为什么失败以及用什么替代——然后落到开发者可以立刻执行的三条实践，最后给出一个 2014–2023 的关键项目时间轴。读完你能明白：Kubernetes 的安全模型不是设计出来的，而是被生产事故和社区反馈一点点逼出来的。

---

Kubernetes 将在本周的「[**KuberTENes Birthday Bash**](https://events.linuxfoundation.org/kuber10es-birthday-bash/register/)」上庆祝它的十岁生日。这个里程碑正是纪念这个平台十年旅程与它经历的重大进步的好时机。它也提供了一个机会，让我们回顾 Kubernetes 在过去十年中克服的那些安全挑战。

### Kubernetes 与安全概览

Kubernetes 是一个开源容器编排平台，源自 Google 内部的 Borg 项目，于 2014 年公开发布。它当时的重点在于容器编排、可扩展性和自动化，为部署与管理 Web 应用提供了一种革命性的方法。最初，安全并不是首要关注点，重点放在速度以及复杂应用的管理上。

像 Docker Swarm 这样的竞争项目当时也在争夺开源编排领域的头把交椅。然而，随着 Kubernetes 逐渐成为容器编排事实上的标准，对强健安全措施的迫切需求也变得显而易见。当越来越多的开发者——以及他们所在的公司——希望转向云原生计算时，补充更多安全支持就变得至关重要，以支撑这些组织从小规模测试环境走向大规模生产部署。随着 Kubernetes 采用率的快速增长，社区也认识到实施强安全实践以抵御新兴威胁的重要性。

Kubernetes 在云原生计算的演进中扮演了关键角色。它提供了一种在规模化管理容器的标准化方式，推动了微服务架构的成长。然而，随着 Kubernetes 不断演进，安全挑战也变得更复杂。安全生态必须跟上这种快速发展，才能确保运行在 Kubernetes 上的应用免于漏洞与攻击。

### Kubernetes 与安全议题

过去十年，Kubernetes 遭遇了若干重大的安全挑战。2014 年 Kubernetes 首次发布时，缺少若干如今被视为必需的关键安全特性。值得注意的是，Kubernetes 最初并不包含基于角色的访问控制（RBAC）和网络策略。这两项特性对于管理权限、保护 Kubernetes 集群内的网络流量至关重要。Kubernetes 在 [v1.3 版本](https://github.com/kubernetes/kubernetes/pull/25638)中引入了网络策略（Network Policy），该版本于 2016 年 7 月发布，来自 Project Calico 的 Casey Davenport 提交的 PR 被合入。RBAC 则在 Kubernetes v1.6 中引入，于 2017 年 3 月发布。

Kubernetes 也经历过不少备受关注的 bug。其中值得注意的漏洞包括 [CVE-2018-1002105](https://nvd.nist.gov/vuln/detail/CVE-2018-1002105)，这是一个严重缺陷，允许未授权用户通过 Kubernetes API server 提升权限。另一个重要的 bug 是 [CVE-2020-8554](https://sysdig.com/blog/detect-cve-2020-8554-using-falco/)，它允许攻击者拦截发往其他服务的流量。在后一个案例中，当时刚晋级不久的 CNCF 项目 [Falco](https://falco.org/) 被用来[检测](https://sysdig.com/blog/detect-cve-2020-8554-using-falco/)这场针对 LoadBalancer 与 Cluster IP 的中间人攻击。不过，对于一个支撑着如此多云上部署、如此受关注的项目来说，Kubernetes 中可被攻击者利用的严重问题数量一直保持在较低水平。

其后，Pod Security Policy（PSP）在 [Kubernetes v1.21 中被弃用](https://kubernetes.io/docs/concepts/security/pod-security-policy/)，让位于更灵活、更易管理的安全方案。这表明安全实践正在向更精细的方向转变，因为 Kubernetes 社区已经识别出 PSP 中严重的可用性问题。例如，其中包含的漏洞会让用户在无意中授予比预期更宽泛的权限，同时用户发现很难查清在每种情况下到底应用了哪些 PSP。

#### 给开发者的最佳实践

那么，怎样才能在开发者与 DevOps 团队中改进 Kubernetes 安全实践？首先，在 PSP 弃用之后，应使用 [Pod Security Admission](https://kubernetes.io/docs/concepts/security/pod-security-policy/) 或 OPA/Gatekeeper 这类第三方方案来强制执行安全策略。你可以为 Pod 定义不同的隔离级别，这些标准让你能以清晰、一致的方式界定希望如何限制 Pod 的行为。

这本该是标配，但请务必在开发者中推行 RBAC。实施基于角色的访问控制，确保用户与应用只拥有运行所必需的最小权限。与 PSP 的缺陷类似，重要的是尽可能避免使用通配符权限，避免使用 [cluster-admin](https://owasp.org/www-project-kubernetes-top-ten/2022/en/src/K03-overly-permissive-rbac) 角色，并避免把用户加入 `system:masters` 组，以降低因权限过度而导致安全事件的风险。访问凭证是攻击者一旦获得访问权后首要瞄准的目标，减少那些能够获取额外资源的账号数量，可以阻止横向移动。

同样，使用网络策略来控制 Pod 之间的流量，阻止未授权的通信。自 Kubernetes 项目开始以来，它就定义了所谓的[扁平网络设计](https://youtu.be/J1AJhjvBFm8?feature=shared&t=400)，即所有工作负载都可以自由地相互通信。应当由 DevOps 团队来决定 Pod 之间真正需要哪些流量，而在隐式拒绝的网络策略设计中，其余流量理应被丢弃。

**最后**，镜像漏洞扫描也应当到位。除了管理 Pod 安全与访问控制之外，扫描容器镜像中是否存在漏洞或较旧的、不安全的软件组件同样至关重要。使用 [CNCF 项目 Trivy](https://www.cncf.io/online-programs/trivy-open-source-scanner-for-container-images-just-download-and-run/) 这类工具，你可以在容器镜像被部署之前识别并缓解其中的漏洞。Trivy 会执行全面的扫描并提供可执行的洞察，帮助你维持安全且合规的容器环境。

> 💡 **译注**：PSP 之所以失败，根子在于它是「默认放行 + 集群级开关」的模型：PSP 是集群级对象，但生效与否取决于 RBAC 是否授权 `podsecuritypolicies` 资源，于是「谁被哪条 PSP 约束」这件事既不可见也不可推理——这正是原文说的「很难查清到底应用了哪些 PSP」。Pod Security Admission 改为**命名空间标签**驱动的三个固定档位（privileged / baseline / restricted），牺牲了灵活性换取可预测性：看一眼 namespace 的 label 就知道该命名空间里所有 Pod 的约束。这也是云原生安全的一个通用教训——策略系统里，「可解释」往往比「可表达」更重要。

把上文这几条实践按攻击者的推进顺序排开，它们各自守的是不同关卡，缺一层就会留下一段可通行的路径：

{{< figure src="/images/posts/cncf/837-kubernetes-turns-10-triumphs-trials-and-the-ongoing-battle-for-security/01-defense-layers.svg"
    caption="沿攻击者路径排列的四道控制点：拿到凭证（RBAC）→ 建 Pod（准入）→ 拉镜像（供应链扫描）→ 横向移动（网络策略），每一层都是一次拦截机会。" >}}

### Kubernetes 安全的未来

很难说 Kubernetes 项目从此将走向何方，但可以公允地说，从 Kubernetes 生态的快速发展来看，未来十年我们应当期待重大变化。例如，CNCF 在过去一年里让 Cilium 和 [Falco](https://www.cncf.io/announcements/2024/02/29/cloud-native-computing-foundation-announces-falco-graduation/) 等多个项目毕业，反映出 Kubernetes 生态内对高级安全方案日益增长的需求。Cilium 提供高级网络特性，Falco 提供运行时威胁检测。这些项目从 CNCF 毕业，意味着它们满足了技术监督委员会（TOC）的[尽职调查要求](https://docs.google.com/document/d/1Hkwp4qMoazqVhrODmJwDitvBI4chbsg0OBLQhRGmW3c/edit#heading=h.jgq9xpdqrg9w)，该要求对这些开源项目执行严格的安全审查，以提升 Kubernetes 生态整体的供应链安全。

网络安全在过去十年同样在演进：从只能阻断基础端口与 IP 行为的 Kubernetes 原生网络策略，发展到 Cilium 支持的高级场景，包括 DNS 策略与多集群网络。Isovalent 团队提供的众多[培训实验](https://isovalent.com/resource-library/labs/)清楚地说明了这一点，其主题涵盖 Advanced Gateway API Use Cases、BGP Networking、Host Firewalling、Mutual Authentication 等。

从 sidecar 容器转向更可靠的 DaemonSet 方式，也改善了服务网格的实现，提升了安全性与效率。最初这只是 [Istio Service Mesh](https://www.cncf.io/announcements/2023/07/12/cloud-native-computing-foundation-reaffirms-istio-maturity-with-project-graduation/) 一家的方案，随后出现了 Linkerd 与 Cilium Service Mesh 等项目，最终加快了服务网格技术的演进速度，以满足对安全与可靠性的需求。

类似地，Falco 从仅仅监控 Linux 内核中发生原始系统调用活动，扩展到为 Kubernetes Audit Logs、AWS Cloudtrail 日志等来源提供灵活的插件架构。Falco 通过 [FalcoSidekick UI](https://github.com/falcosecurity/falcosidekick-ui) 提升了可观测性，使该项目在生产环境中更易上手；而最近推出的 [Falco Talon](https://sysdig.com/blog/optimizing-wireshark-in-kubernetes/) 则为 Kubernetes 增加了专用的威胁缓解引擎，可以基于 Kubernetes 原语（如给工作负载打标签、优雅终止 Pod、执行网络策略等）自动缓解威胁。

#### 为什么需要 OWASP Kubernetes Top 10

OWASP Kubernetes Top 10 由 KSOC 联合创始人兼 CTO Jimmy Mesta 于 2021 年发布。这份清单旨在帮助安全从业者、系统管理员和软件开发者对与 Kubernetes 部署相关的风险进行优先级排序。其目标是应对 Kubernetes 采用激增所带来的日益增长的安全挑战，提供一个结构化框架来识别并缓解 Kubernetes 环境中的安全漏洞。

自 2021 年以来，面向 Kubernetes 的 [OWASP Top 10 指南](https://sysdig.com/blog/top-owasp-kubernetes/)已成为安全从业者的关键资源，重点关注不安全的工作负载配置、过度宽松的 RBAC 配置、以及不充分的日志与监控等领域——其中大部分上文已经提及。

### Kubernetes 生态关键项目时间轴

下面的时间轴展示了那些对 Kubernetes 生态整体安全做出重大贡献的关键项目的引入时间，它们在监控、安全、策略执行和网络方面增强了生态的能力。

|  |  |  |  |  |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 |
| Kubernetes | CNI | Falco | RBAC | kube-hunter | Trivy | KubeArmor | Tetragon | Falcoctl | Falco Talon |
| Grafana | Calico | Envoy | Cilium | kube-bench | Kyverno | falcosidekick | OWASP Top 10 |  |  |
|  |  | OPA |  | kubesec |  |  |  |  |  |

### Kubernetes 在演进，安全也必须跟上

Kubernetes 尚未达到完全成熟，但在提升自身安全以及更广泛的云原生安全格局方面取得的进展值得称赞。这个平台的演进，加上 CNCF 与社区持续不断的努力，确保 Kubernetes 依然是现代应用稳健且安全的选择。在我们庆祝 Kubernetes 十周年之际，同样清楚的是：通往更好安全的旅程仍在继续，并且对云原生计算的未来至关重要。

---

## 总结

- **安全是后来补上的，不是一开始设计的**。RBAC 晚了近三年（2017-03），NetworkPolicy 晚了两年（2016-07），理解这一点才能理解为什么许多集群的默认姿态至今仍不安全。
- **漏洞数量少不等于风险低**。原文强调 Kubernetes 中被利用的严重漏洞「一直保持在较低水平」，但 `CVE-2020-8554` 这类中间人问题说明：控制面之外，网络与运行时才是攻击面的主要来源，这也是 Falco、Cilium 能毕业的原因。
- **策略系统要优先保证可解释性**。PSP 的失败不是能力不足，而是「生效范围不可见」，迁移到 Pod Security Admission 时要接受档位变少这一代价。
- **RBAC 的三条禁令值得直接抄进检查清单**：不用通配符、不用 `cluster-admin`、不往 `system:masters` 里加人——因为凭证是攻击者拿到入口后的第一目标。
- **十年时间轴本身就是一张生态地图**：2014–2017 补的是编排基础与访问控制，2018–2021 转向扫描、准入与运行时检测，2022–2023 则集中在威胁响应（Falcoctl、Falco Talon）与多集群网络。
