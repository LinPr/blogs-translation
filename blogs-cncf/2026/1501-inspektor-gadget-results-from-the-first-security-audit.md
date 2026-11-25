# Inspektor Gadget：首次安全审计结果

> 原文标题：Inspektor Gadget: Results from the first security audit
> 原文链接：https://www.cncf.io/blog/2026/06/03/inspektor-gadget-results-from-the-first-security-audit/
> 发布日期：2026-06-03
> 原文作者：Brian Benz、Francis Laniel、Maya Singh、Helen Woeste、Pietro Tirenna（Inspektor Gadget）

---

## 核心要点

- Inspektor Gadget 完成首次独立安全审计，由 [OSTIF](https://ostif.org/) 协调、CNCF 出资、[Shielder](https://www.shielder.com/) 执行，**共发现 3 个漏洞，无 Critical 或 High**（2 个 Medium、1 个 Low），全部已有补丁。
- 两个 Medium：`ig image build` 的命令注入（CVE-2026-24905，v0.48.1 修复）；恶意容器刷爆硬编码 256 KB 的 eBPF ring buffer 导致其他容器事件被静默丢弃（v0.50.1 修复）。Low 为终端 ANSI 转义序列未净化（CVE-2026-25996，v0.49.1 修复）。
- 使用方唯一的行动项：升级到 **v0.50.1** 或更高版本。
- 除漏洞外还有 6 条加固建议，重点是：TCP 监听器默认强制 TLS、CI/CD 中固定并校验外部依赖、给 Kubernetes 敏感命名空间（如 `kube-system`）加黑名单、收紧 DaemonSet 的 `nodes/proxy` GET 权限。
- 最值得关注的是**绕过测试**：研究员找到 6 种「执行了操作但 gadget 没记录」的场景，例如用 `openat2` 绕开只 hook `openat` 的 gadget，以及借 `io_uring` 与静态链接库规避。
- Shielder 的最终结论是：Inspektor Gadget 在安全编码与设计两方面「成熟度足够」。

## 导读

Inspektor Gadget 是一个基于 eBPF、用 OCI 镜像分发「gadget」的 Kubernetes 与 Linux 主机观测工具，因为要以 root 权限跑在每个节点上，它的安全姿态必须经得起第三方审查。这篇文章是审计结果的公开说明：先交代工具做什么、为什么需要审计，再讲审计范围、发现的具体漏洞与修复版本号，最后是六条加固建议和一组「gadget 能不能被绕过」的测试结论。对使用者来说结论很短——升级到 v0.50.1；对更广泛的云原生社区来说，它展示了一次完整的安全协作闭环该长什么样。读完你能判断自己是否需要立刻行动，以及 eBPF 追踪的能力边界在哪。

---

[Inspektor Gadget](https://github.com/inspektor-gadget/inspektor-gadget) 是一个开源的、基于 [eBPF](https://ebpf.foundation/) 的工具箱，用于 Kubernetes 可观测性与 Linux 主机检查，它已经完成了首次独立安全审计。本次审计由 [Open Source Technology Improvement Fund（OSTIF）](https://ostif.org/) 协调、[CNCF](https://cncf.io/) 出资、[Shielder](https://www.shielder.com/) 执行。发现的问题、修复以及加固建议现已公开，每一个被报告的漏洞都有可用的补丁。

本文会依次讲清：Inspektor Gadget 做什么、审计范围如何划定、研究员发现了什么，以及这些结果对在生产环境运行它的团队意味着什么。

## Inspektor Gadget 是什么？

Inspektor Gadget 是一个框架与工具箱，用 eBPF 在 Kubernetes 集群和 Linux 主机上采集并检查数据。它负责「gadget」的打包、部署与执行——gadget 就是打包成 [OCI](https://opencontainers.org/) 镜像的 eBPF 程序。OCI（Open Container Initiative）是 Linux 基金会旗下的项目，为容器镜像格式与运行时定义开放的行业标准，因此同一个镜像可以在任何兼容的工具或镜像仓库之间分发并运行。

对于在生产环境运行 Kubernetes、需要弄清集群内部发生了什么事的团队，Inspektor Gadget 提供了这份可见性，且不必接受常见的那些取舍：不需要为了加插桩而重新构建容器镜像，不需要给每个 Pod 注入 sidecar，不需要给运行中的进程挂调试器或 strace，不需要重启工作负载来开关追踪，也不需要往节点上发自定义内核模块。取而代之的是：eBPF 程序在运行时被加载进内核，安全地观测系统调用、网络活动和文件访问。应用照常运行，运维人员拿到需要的数据。

## 为什么要做安全审计？

任何在共享基础设施上以高权限运行的工具，都需要赢得信任。Inspektor Gadget 为了完成工作要以 root 级权限在节点上运行，因此随着项目成熟、采用度上升，让第三方独立审查其安全姿态是顺理成章的一步。

OSTIF 是一家致力于提升开源软件安全的非营利组织。过去十年间，OSTIF 管理过的安全项目在 120 个开源项目里共发现了 800 多个漏洞。

## 审计范围如何划定

OSTIF 委托 [Shielder](https://www.shielder.com/) 执行评估。两名研究员在 2026 年初完成了这次审计。他们的方法组合了：

- 与 Inspektor Gadget 维护者协作进行威胁建模
- 人工源码审查
- 在专用实验环境中做动态测试
- 用 Semgrep 和 GoSec 等工具做静态分析
- 用 AI 辅助代码审查以扩大覆盖面

研究员搭建了三套测试环境，反映 Inspektor Gadget 在真实世界的部署形态：本地 Linux 主机部署、远程 daemon 部署，以及 minikube 上的 Kubernetes 部署。

## 审计发现了什么

审计识别出 3 个漏洞，均未被评定为 Critical 或 High 严重等级。

### 两个 Medium 级发现

1. `ig image build` 中的命令注入（[CVE-2026-24905](https://github.com/inspektor-gadget/inspektor-gadget/security/advisories)）。镜像构建过程使用 Makefile，而其中嵌入了用户可控的输入却没有正确转义，构成命令注入面。这在构建不受信任 gadget 的 CI/CD 流水线中影响最大。已在 v0.48.1 修复。
2. 通过事件洪泛实施拒绝服务。一个恶意容器可以刷爆 eBPF ring buffer（硬编码 256 KB），导致系统静默丢弃其他容器的事件。对于把 Inspektor Gadget 当作安全监控流水线一环的团队，这意味着攻击者可以通过制造噪声来隐藏自己的活动。已在 v0.50.1 修复。

### 一个 Low 级发现

3. columns 输出模式下未净化 ANSI 转义序列（[CVE-2026-25996](https://github.com/inspektor-gadget/inspektor-gadget/security/advisories)）。在终端渲染事件时，Inspektor Gadget 没有净化 ANSI 转义序列，被攻陷的容器可以向运维人员的显示内容注入终端转义码。已在 v0.49.1 修复。

## 加固建议

除了具体漏洞，Shielder 还给出了 6 条加固建议。这些不是已被利用的攻击，而是项目可以逐步缩小攻击面的方向：

- **TCP 监听器默认强制 TLS。** 当 daemon 启动一个不带 TLS 的 TCP 监听器时，目前的行为是打一条警告然后继续以明文运行。建议改为必须显式传入 opt-out 标志。
- **在 CI/CD 中固定并校验外部依赖。** 有几个构建依赖在下载时没有做哈希或签名校验。项目已经合入大部分修复，或已开出 PR。
- **实现 Kubernetes 命名空间黑名单**，防止对 `kube-system` 等敏感命名空间发生非预期追踪。
- **限制远程客户端通过 daemon 开启主机级追踪**，或把这个风险写清楚。
- **自动化第三方漏洞扫描**，覆盖项目依赖。
- **缩减 DaemonSet Pod 的 RBAC 权限**——特别是 `nodes/proxy` 的 GET 权限，一旦 ServiceAccount token 被窃取，它可以被用于提权。

维护者正在系统性地推进这些工作。部分已经合并；另一些，尤其是 RBAC 重构和命名空间黑名单，还需要更多时间。

## Gadget 绕过测试

审计中最有技术含量的部分之一是 gadget 绕过测试。研究员提出的问题是：一个被攻陷的容器，能否执行某个 gadget 本该追踪的操作，却不触发任何事件？他们识别出 6 种绕过场景，从使用某些 gadget 没有 hook 的较新 Linux 系统调用（例如用 `openat2` 代替 `openat`），到借助 `io_uring` 和静态链接库规避追踪。

这些结果反映了内核级追踪的猫鼠本质。Linux 持续演进，新的系统调用和子系统不断出现，基于 eBPF 的追踪工具必须持续跟上。Inspektor Gadget 的维护者已经修补了若干被识别出的缺口，并在记录这种方法的固有局限，让运维人员明白 eBPF 追踪能保证什么、不能保证什么。

下图示意审计的范围划分与三类产出：

{{< figure src="/images/posts/cncf/1501-inspektor-gadget-results-from-the-first-security-audit/01-audit-scope.svg"
    caption="审计由 OSTIF 协调、CNCF 出资、Shielder 执行；三套环境跑五种方法，最终收敛为 3 个漏洞（均有补丁）、6 条加固建议和 6 种 gadget 绕过场景。" >}}

## 这对用户意味着什么

对运行 Inspektor Gadget 的组织来说，可执行的步骤是升级到 [v0.50.1](https://github.com/inspektor-gadget/inspektor-gadget/releases/tag/v0.50.1) 或更高版本，它包含对全部三个已报告漏洞的修复。Shielder 在最终报告中的结论是：「Inspektor Gadget 的整体安全姿态，无论从安全编码还是设计角度看，都足够成熟。」

> 💡 **译注**：「足够成熟（adequately mature）」在这里是有具体含义的限定词，不是客套。它对应的是「没有 Critical/High、已发现的问题都有补丁、设计上不存在结构性缺陷」，但并不等于「没有剩余风险」——绕过测试找到的 6 种场景和 RBAC 上的 `nodes/proxy` 提权面都还在，只是被归入「能力边界」而非「漏洞」。读这类审计结论时，把「成熟」理解为「风险已知且可管理」比理解为「安全」更接近原意。

对更广泛的云原生社区而言，这次审计展示了生态本应如何运转：一个项目达到某个采用度，独立安全审查变得必要；OSTIF 协调一次合格的委托；研究员公开地做事；维护者合入修复；完整报告被发布，让用户可以做出知情决策。

## 资源

- [Inspektor Gadget on GitHub](https://github.com/inspektor-gadget/inspektor-gadget)
- [Inspektor Gadget v0.50.1 发布](https://github.com/inspektor-gadget/inspektor-gadget/releases/tag/v0.50.1)
- [OSTIF（Open Source Technology Improvement Fund）](https://ostif.org/)
- [Shielder](https://www.shielder.com/)

### 审计公告与资源

- [完整报告——可下载 PDF](https://github.com/ShielderSec/public-reports/blob/main/2026/%5BOSTIF%5D%20Inspektor%20Gadget%20-%20Report%20v1.2.pdf)
- [博客文章——Inspektor Gadget](https://inspektor-gadget.io/blog/2026/04/inspektor-gadget-security-audit)
- [博客文章——OSTIF](https://ostif.org/inspektor-gadget-audit-complete/)
- [博客文章——Shielder](https://www.shielder.com/blog/2026/04/inspektor-gadget-security-audit/)
- [博客文章——Microsoft](https://techcommunity.microsoft.com/blog/LinuxandOpenSourceBlog/inspektor-gadget-completes-its-first-independent-security-audit/4517895)

### CVE

- [CVE-2026-24905：`ig image build` 中的命令注入](https://github.com/inspektor-gadget/inspektor-gadget/security/advisories)
- [CVE-2026-25996：未净化的 ANSI 转义序列](https://github.com/inspektor-gadget/inspektor-gadget/security/advisories)

---

## 总结

- **风险等级低，行动明确。** 3 个漏洞里没有 Critical/High，唯一要做的事是升到 v0.50.1；如果仍停留在 v0.48.x 之前，命令注入那一条在 CI 构建不受信任 gadget 的场景下是实打实的风险。
- **DoS 那条最值得安全团队关注。** 256 KB ring buffer 被刷爆后是「静默丢弃」，也就是说监控侧不会报错，只会出现事件缺口——把它接进安全监控流水线的人需要额外监控丢弃计数，而不是只看事件有没有到。
- **RBAC 的 `nodes/proxy` GET 是剩余的最大提权面。** 它在加固建议里而非漏洞清单里，且维护者明确说要更多时间，短期内建议自己用准入策略收窄。
- **绕过测试给出的是一条能力边界。** `openat2`、`io_uring`、静态链接这些场景说明：把 eBPF 追踪当作「全量审计日志」是误用，它的定位是观测与排查，不是不可绕过的强制取证。
- **审计闭环本身就是结论。** 协调方、出资方、执行方、维护者各自归位并公开报告，这套流程比任何单条 CVE 的细节都更值得当作模板。
