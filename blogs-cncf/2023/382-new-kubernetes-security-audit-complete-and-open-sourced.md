# 新版 Kubernetes 安全审计完成并已开源

> 原文标题：New Kubernetes security audit complete and open sourced
> 原文链接：https://www.cncf.io/blog/2023/04/19/new-kubernetes-security-audit-complete-and-open-sourced/
> 发布日期：2023-04-19
> 原文作者：Chris Aniszczyk、Rey Lejano

---

## 核心要点

- 这份审计针对 **Kubernetes 1.24** 版本，由 **NCC Group** 在 2022 年 5–6 月执行，CNCF 出资，Kubernetes SIG Security 第三方审计工作组协作。
- 审计范围覆盖 kube-apiserver、kube-scheduler、kube-controller-manager、cloud-controller-manager、kubelet、kube-proxy、Secrets-store-csi-driver，以及 Kubernetes 对 etcd 的使用。
- NCC Group 归纳出四类关键风险：权限管理体验含糊、**组件间认证存在缺陷**（可被用来提权至 cluster-admin）、日志与审计能力偏弱（便于攻击者驻留）、用户输入清洗不严（可绕过部分认证并篡改发往 etcd 的请求）。
- 策略性建议共四条，其中一条直指历史遗留：**2019 年针对 1.13 的那轮审计，仍有若干问题未修复**。
- 容器运行时自身的漏洞（如 Docker、CRI-O 的逃逸 bug）不在范围内——除非逃逸是由 Kubernetes 配置容器的缺陷所致。
- 这是 CNCF 自 2018 年以来一系列开源第三方安全审计的延续，Argo、Backstage、CoreDNS、CRI-O、Envoy、etcd、Flux、KubeEdge、Linkerd、Prometheus、SPIFFE/SPIRE 等都做过。

## 导读

这是审计结果的公开通报，而它的价值主要在「范围」和「四类发现」这两段。范围决定了审计能保证什么、不能保证什么：控制面组件全部在列，容器运行时被明确排除在外。四类发现则勾勒出一条清晰的攻击路径——从含糊的权限表述开始，利用组件间认证缺陷拿到 cluster-admin，再用薄弱的日志与审计掩盖行踪。文章还写明了一条容易被忽略的事实：上一轮（1.13）审计的问题并未全部关闭。读完之后，你应当能把「Kubernetes 1.24 的已知风险画像」和「审计自己的边界」这两件事分清楚。

---

2018 年，云原生计算基金会（CNCF）开始开展并开源第三方安全审计，目标是提升整个生态的安全实践水平。自那时起，[Argo](https://www.cncf.io/blog/2022/07/19/2022-argo-external-security-audit-lessons-learned/)、[Backstage](https://www.cncf.io/blog/2022/08/30/backstage-security-audit-updates/)、[CoreDNS](https://coredns.io/2018/03/15/cure53-security-assessment/)、[CRI-O](https://www.cncf.io/blog/2022/06/06/ostifs-audit-of-cri-o-is-complete-high-severity-issues-found-and-fixed/)、[Envoy](https://github.com/envoyproxy/envoy/blob/master/docs/SECURITY_AUDIT.pdf)、[etcd](https://www.cncf.io/blog/2020/08/05/etcd-security-audit/)、[Flux](https://www.cncf.io/blog/2021/11/11/flux-security-audit-has-concluded/)、[KubeEdge](https://www.cncf.io/blog/2022/07/11/ostifs-audit-of-kubeedge-is-complete-multiple-security-issues-found-and-fixed/)、[Linkerd](https://www.cncf.io/blog/2022/06/28/announcing-the-completion-of-linkerds-2022-security-audit/)、[Prometheus](https://cure53.de/pentest-report_prometheus.pdf)、[SPIFFE/SPIRE](https://www.cncf.io/blog/2021/08/17/open-sourcing-the-spiffe-spire-security-audit/) 以及其他 CNCF 项目都已接受过安全审计。

今天，CNCF 公开了[针对 Kubernetes 的第三方审计](https://research.nccgroup.com/2023/04/17/public-report-kubernetes-1-24-security-audit/)结果。该审计基于 1.24 版本，由 CNCF 赞助，[NCC Group](https://www.nccgroup.com/) 在 2022 年夏天执行，[Kubernetes SIG Security 第三方审计工作组](https://github.com/kubernetes/sig-security/issues/13)提供了协助。本次安全评审的目标是找出项目架构与代码库中可能对 Kubernetes 用户安全产生不利影响的任何问题。

> 「考虑到当下供应链安全问题受到的重视程度，开源项目遵循最高级别的安全实践至关重要。像这样公开的安全审计，是检验一个项目漏洞管理流程的理想方式，更重要的是，它能检验开源项目的安全实践到底有多强的韧性。感谢 Kubernetes 安全审计工作组的成员与 NCC Group，帮助我们找出 Kubernetes 中的漏洞，并给出持续改进其安全状况的建议。」——Chris Aniszczyk，CNCF CTO

> 「Kubernetes SIG Security 的外部审计子项目负责协调针对 Kubernetes 的第三方安全审计。该子项目遵循[安全发布流程](https://github.com/kubernetes/committee-security-response/blob/main/security-release-process.md)与[禁运政策](https://github.com/kubernetes/committee-security-response/blob/main/private-distributors-list.md#embargo-policy)。审计发现会在公开披露前由 Kubernetes 安全响应委员会审阅。」——Rey Lejano，SIG Security 外部审计子项目负责人

> 「NCC Group 很荣幸被选中，在 2022 年 5 月至 6 月间对 Kubernetes 项目 1.24.0 版本进行安全审计。我们的全球项目团队在 Kubernetes 各组件中发现了漏洞，并就如何增强 Kubernetes 架构设计的安全性提供了建议。NCC Group 的使命是创造安全的数字未来，我们非常高兴能参与这次审计，其结果是改善了 Kubernetes 面向开源社区的安全状况。」——Iain Smart，NCC Group 首席安全顾问、容器化与编排实践负责人

## 范围

本次安全审计旨在勾勒 Kubernetes 及其源码库安全状况的整体图景，具体聚焦于以下组件：

- kube-apiserver
- kube-scheduler
- Kubernetes 对 etcd 的使用
- kube-controller-manager
- cloud-controller-manager
- kubelet
- kube-proxy
- Secrets-store-csi-driver
- 对自上次 Kubernetes 1.13 审计以来所有变更部分的覆盖

虽然 Kubernetes 依赖 Docker、CRI-O 这类容器运行时，但依赖容器运行时缺陷实现的容器逃逸不在范围内——除非该逃逸是由于 Kubernetes 设置容器的方式存在缺陷才成为可能。

下图把这条边界画成两栏：左边是本次被审计的组件清单，右边是被明确排除在外的部分：

{{< figure src="/images/posts/cncf/382-new-kubernetes-security-audit-complete-and-open-sourced/01-scope.svg" caption="Kubernetes 1.24 安全审计的范围边界：控制面与节点组件在列，容器运行时自身的漏洞不在列——但 Kubernetes 配错容器导致逃逸成为可能的情形仍然算。" >}}

容器运行时被排除，意味着运行时自身的漏洞不算这次的发现；但如果 Kubernetes 把容器配错了、从而让运行时的缺陷可以被利用，那仍然算。

## 主要发现

在评估过程中，NCC Group 发现：

- 与限制用户或网络权限相关的管理体验存在若干问题。这些问题可能导致管理员困惑，或使某个特定组件可用权限的边界不够清晰。
- 组件间认证存在缺陷，处于合适位置的恶意用户可以借此将权限提升至 cluster-admin。
- 日志与审计能力偏弱，攻击者可在得手后加以利用，以在控制集群之后帮助维持驻留或隐蔽行踪。
- 用户输入清洗存在缺陷，通过修改发往 etcd 数据存储的请求，可实施受限形式的认证绕过。

除上述问题外还发现了许多其他问题，但这些问题经判定对用户风险有限——原因要么是影响较低，要么是需要具备特权权限才能滥用相应功能。

> 💡 **译注**：为什么审计报告要把「管理员困惑」和「可提权至 cluster-admin」并列成关键发现？因为前者是后者的上游：当某个组件实际拥有的权限边界在文档与 RBAC 配置里说不清楚时，运维者只能靠「多给一点」来保证可用，而这份多给出来的权限，正是后续提权的落脚点。NCC Group 把四类发现按「配置认知 → 认证缺陷 → 可观测性不足 → 输入清洗」排列，恰好构成一条完整的攻击链：先靠权限模糊找到入口，再用认证缺陷横向提权，然后用薄弱的审计掩盖痕迹。看这类报告时按链条读，比逐条读完更有用。

## 策略性建议

1. Kubernetes 项目已展现出改进整体安全性的努力
2. 在修复相对简单的地方——例如已发现的未清洗用户输入问题——应尽快在代码中修复。
3. 在需要较复杂修复的地方，更合适的做法可能是在实施长期修复的同时更新 Kubernetes 文档，向用户告知已识别的风险。
4. 上一轮针对 Kubernetes 1.13 版本的审计中，仍有若干发现处于未关闭或未修复状态。

关于 CNCF 项目安全审计的背景，以及 2019 年底 Kubernetes 1.13 审计的概览，可参阅 Chris Aniszczyk 的[文章](https://www.cncf.io/blog/2019/08/06/open-sourcing-the-kubernetes-security-audit/)。也可参阅 Kubernetes 的[文章](https://kubernetes.io/blog/2022/10/05/current-state-2019-third-party-audit/)，它回顾了 2019 年审计发现的当前状态。

[基于 Kubernetes 1.24 的第三方安全审计报告](https://github.com/kubernetes/sig-security/blob/main/sig-security-external-audit/security-audit-2021-2022/findings/Kubernetes%20v1.24%20Final%20Report.pdf)可在 [Kubernetes GitHub 仓库](https://github.com/kubernetes/sig-security/blob/main/sig-security-external-audit/security-audit-2021-2022/findings/Kubernetes%20v1.24%20Final%20Report.pdf)中获取。

## 总结

- 这次审计的坐标是 **Kubernetes 1.24**，执行方 NCC Group，时间窗口 2022 年 5–6 月，结果在 2023 年 4 月公开。
- 范围有明确的排除项：容器运行时自身的漏洞不算，但「Kubernetes 配错导致运行时缺陷可被利用」仍然算——这条边界决定了报告能覆盖到哪一层。
- 四类关键发现之间存在递进关系：权限表述含糊是入口，组件间认证缺陷是提权跳板，日志审计薄弱是善后掩护，输入清洗不足是绕过手段。
- 最值得高层注意的是第 4 条建议：**1.13 那轮审计的问题至今仍有未关闭项**——说明「审计做完」和「问题修完」是两件独立的事。
- 对集群管理员而言，可立即行动的落点是两处：跨组件认证路径要按最小权限逐条核对，审计日志的完整性要当作安全控制而不是可观测性附加项。
