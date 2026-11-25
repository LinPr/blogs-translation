# K8s 基准报告：组织真的通过了 NSA 加固检查吗？

> 原文标题：K8s Benchmark Report: are organizations meeting NSA hardening checks?
> 原文链接：https://www.cncf.io/blog/2024/04/09/k8s-benchmark-report-are-organizations-meeting-nsa-hardening-checks/
> 发布日期：2024-04-09
> 原文作者：Joe Pelletier

---

## 核心要点

- 美国国家安全局（NSA）与网络安全和基础设施安全局（CISA）持续更新 Kubernetes 加固指南，核心目标是**把爆炸半径压到最小**——假设攻击者终将突破一层，而不是假设他进不来。
- 指南给出 8 条建议，覆盖镜像扫描、最小权限、技术性强制、网络隔离、加密、认证授权、审计日志、周期性复查八个层面。
- Fairwinds 2024 年基准报告分析了来自数百家组织的**超过 33 万个工作负载**：**33%** 的组织有过半工作负载被允许过多权限，其中 **12%** 的组织几乎全部（91%–100%）工作负载都受影响。
- 网络策略的缺口更大：只有 **37%** 的组织为工作负载配置了 NetworkPolicy 拦截不想要的流量，而 **58%** 的组织有超过一半（51% 及以上）的工作负载完全没有网络策略。
- 结论很直接：Linux 加固与网络隔离这两项最容易「配一下就好」的工作，反而是落地率最低的，原因不是不知道怎么配，而是没人清楚自己有哪些过度授权的工作负载。

## 导读

这是一篇基于真实扫描数据的现状报告，而不是一份加固教程。NSA/CISA 的 Kubernetes 加固指南发了两年多，八条建议也早已被业界熟知，但「知道」和「做到」之间还有很大距离——Fairwinds 用自家 Insights 产品扫描了数百家组织、33 万个工作负载，把差距量化了出来。文章重点看两个具体项：Linux 加固（AppArmor / SELinux / Capabilities / seccomp）与 NetworkPolicy 的配置率。数据不太好读：三分之一的企业有过半工作负载权限超标，近六成企业对过半工作负载完全没设网络策略。读完之后你该问自己的问题是：**我能不能在十分钟内列出集群里所有过度授权的工作负载？**

---

[美国国家安全局](https://www.nsa.gov/)（NSA）和[网络安全和基础设施安全局](https://www.cisa.gov/)（CISA）一直在更新他们的 Kubernetes 加固指南，为组织提供建议，帮助它们[加固 Kubernetes 集群](https://media.defense.gov/2022/Aug/29/2003066362/-1/-1/0/CTR_KUBERNETES_HARDENING_GUIDANCE_1.2_20220829.PDF)。这种强纵深防御的思路帮助组织确保：当攻击者攻陷一个集群时，爆炸半径尽可能小。从高层看，该指南对加固 Kubernetes 提出了以下建议：

1. [扫描容器镜像](https://www.fairwinds.com/blog/validating-container-security)和 Pod，发现漏洞与错误配置。
2. 以尽可能小的[权限](https://www.fairwinds.com/blog/fairwinds-insights-basics-tutorial-check-kubernetes-configuration-for-privilege-escalation)运行容器和 Pod。
3. 用技术性控制手段强制执行最低安全等级。
4. 用网络隔离与加固把失陷造成的损害降到最小。
5. 尽可能用防火墙限制网络连通性，并用加密保护机密性。
6. 用强[认证与授权](https://rbac-manager.docs.fairwinds.com/)限制用户和管理员的访问，收窄攻击面。
7. 审计日志，让管理员能监控活动，并对潜在恶意活动收到告警。
8. 制定安全策略，要求周期性复查所有 Kubernetes 设置，并使用漏洞扫描。

{{< figure src="/images/posts/cncf/790-k8s-benchmark-report-are-organizations-meeting-nsa-hardening-checks/01-hardening-layers.svg"
    caption="八条建议落在不同层次上：任何一层缺失，缩小的是爆炸半径而不是消除风险；这也解释了为什么「逐项打勾」式的合规并不能带来真正的纵深。" >}}

## 组织真的在用 NSA 加固检查吗？

Fairwinds Insights 支持 NSA 的若干条建议，并额外增加了一些检查项，帮助组织对齐 NSA 指南。今年的 [Kubernetes 基准报告](https://www.fairwinds.com/blog/2024-kubernetes-benchmark-report-kubernetes-workload-analysis)分析了来自数百家组织、**超过 33 万个工作负载**的数据，用来评估它们在[成本效率](https://www.fairwinds.com/blog/kubernetes-benchmark-report-managing-k8s-workload-costs-2024)、[可靠性](https://www.fairwinds.com/blog/2024-k8s-benchmark-report-workload-reliability)和[安全](https://www.fairwinds.com/blog/k8s-benchmark-report-kubernetes-workloads-secure)方面与最佳实践的对齐程度。最新报告还专门用一节来看与 NSA 加固检查项的对齐情况。

### Linux 加固

工作负载经常拥有超出应用运行所需的权限。调整容器的权限，有助于减小容器被攻陷的速度与影响。Fairwinds 会检查工作负载是否使用 AppArmor、SELinux、Linux Capabilities 或 seccomp profile，以授予工作负载运行所需的最小权限。把工作负载的权限降到最小，同时也降低了攻击者获取其他工作负载或整个集群访问权限的能力。

在 2024 年的基准报告中，分析显示 **33% 的组织有超过 50% 的工作负载被允许使用过多权限**。另有 **12% 的组织几乎全部（91%–100%）工作负载都受影响**，其余组织分布在这两端之间。这说明组织在落地 Linux 加固方面还有改进空间。它们必须花些时间找出这些权限超标的工作负载，才能做出这项改变以对齐 NSA 指南。[Polaris](https://polaris.docs.fairwinds.com/) 是一个开源的 Kubernetes 策略引擎，可以帮你识别这类问题，从而进行修复。

### 缺失的网络策略

Kubernetes 中的[网络策略](https://kubernetes.io/docs/concepts/services-networking/network-policies/)控制与其他 Pod、IP 地址或命名空间之间的流量走向。你可以为集群中的单个应用使用 Kubernetes NetworkPolicy，指定某个 Pod 如何在网络上与其他网络实体通信。如果一个 Pod 没有限制其出向和入向流量的 NetworkPolicy，它就可能允许访问外部资源，或允许来自其他 Pod 的、你并不想放行的访问。

Kubernetes 基准报告显示，**37% 的组织**为工作负载配置了网络策略，以保护其免受不想要的流量。遗憾的是，分析同时显示 **58% 的组织在 51% 甚至更多的工作负载上缺少网络策略**。设置网络策略是保护容器的关键一步，所以这么多组织没有落地这项加固，实在令人意外。Polaris 也包含帮助识别缺少网络策略的工作负载的策略，方便你处理这些问题。

## NSA 加固指南的合规情况

随着业界就「如何加固 Kubernetes 环境以抵御恶意攻击」提供更多反馈、威胁态势不断演变，NSA 和 CISA 会持续更新 Kubernetes 加固指南。Kubernetes 与云原生生态本身也在快速演进，不断产生新的解决方案和新的挑战。跟上这些变化是很困难的，在复杂环境中尤其如此。

恶意行为者非常乐于利用泄露的 kubeconfig、泄露的云凭证、供应链漏洞、暴露的仪表盘或已知的安全漏洞。所有这些攻击途径都可能让攻击者在你的集群内执行自己的代码、提升权限、掩盖痕迹，并建立持久的立足点。这会让他们窃取密钥和敏感数据、为自己的利益消耗你的计算资源，或以其他方式把你的业务置于风险之中。如果没有能帮你识别出权限超标或缺少网络策略的工作负载的解决方案，要找到并修复这些问题、把攻击的潜在影响降到最低，是非常困难的。

Polaris 和 [Fairwinds Insights](https://www.fairwinds.com/insights) 是两个能帮助组织跟踪 Kubernetes 集群加固建议、评估是否存在需要填补缺口的解决方案。随着团队在更多环境中部署更多集群，能够大规模、持续地评估安全性——以及与 NSA 指南的对齐程度——变得非常重要。

> 💡 **译注**：把 NSA 指南当成「合规打勾表」是这类报告最容易踩的坑。指南本身是**纵深防御**的分层建议：镜像扫描管的是「进来的东西干不干净」，权限与网络策略管的是「一旦跑起来能碰到什么」，审计管的是「出事之后看不看得见」。缺任何一层，其他层的有效性都会被打折——一台权限超标且没有网络策略的 Pod，被攻陷后基本等同于给了攻击者一个集群内的落脚点。

---

## 总结

- **数据的读法**：33% 的组织有过半工作负载权限超标、58% 的组织有过半工作负载没有网络策略，这两个数字要合起来看——它们描述的是同一批「默认配置直接上线」的集群。
- **两项检查的共同点是「需要盘点」**：镜像扫描和 RBAC 检查可以靠工具自动出结果，而「哪些工作负载权限超标」「哪些 Pod 没有网络策略」必须先有一份完整的工作负载清单，这才是落地率低的真实原因。
- **技术性强制优于文档规范**：NSA 指南第 3 条明确要求用技术性控制（admission 控制、策略引擎）而不是流程规范来保证最低安全等级，这也是 Polaris 这类策略引擎存在的意义。
- **合规是持续动作**：指南会随威胁态势更新，集群也在持续扩张，一次性扫描的结论很快就会过期。文章结尾强调「大规模、持续地评估」，指的正是把检查接进 CI/CD 与集群准入链路。
- **适用范围**：报告数据来自 Fairwinds Insights 的用户群，样本偏向已在使用商业扫描工具的组织，真实全行业的落地率很可能更低，而不是更高。

