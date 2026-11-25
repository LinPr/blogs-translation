# 介绍 Windows 运维就绪度规范

> 原文标题：Introducing the Windows Operational Readiness Specification
> 原文链接：https://kubernetes.io/blog/2024/04/03/intro-windows-ops-readiness/
> 发布日期：2024-04-03
> 原文作者：Jay Vyas (Tesla), Amim Knabben (Broadcom), Tatenda Zifudzi (AWS)

---

## 核心要点

- Windows 支持自 Kubernetes 1.14（2019 年）转为 stable，但**官方 conformance 套件覆盖不到 Windows 专属能力**，导致 Windows 节点上线前缺乏统一的就绪度验证。
- 官方 conformance 用例诞生于「Linux 是唯一支持系统」的年代，难以按操作系统拆分；把 GMSA、多 OS kube-proxy 等特性塞进去会拖累所有发行版的 Linux 认证。
- SIG Windows 因此提出 [Windows Operational Readiness 规范](https://kep.k8s.io/2578)（KEP-2578），用一套独立测试套件验证 Windows 节点，而不是改 conformance。
- 测试分为 **Core**（Kubernetes 规范要求的基础能力）与 **Extend**（Windows 专属的进阶能力，如 AD 集成、IPv6）两类，共 9 个类别。
- 执行方式有两种：编译好的二进制 `op-readiness`，或 Sonobuoy 插件；可按 `--category` 只跑某类能力。
- 长期目标是把这套测试**并入官方 conformance 套件**，持续扩大 Windows 工作节点的测试覆盖。

## 导读

这篇文章回答一个具体问题：Windows 节点在进生产之前，凭什么说它「就绪」？Kubernetes 已经有 conformance 测试，但它是 Linux 中心时代的产物——按 OS 拆分困难，而 Windows 的特性（GMSA、HostProcess、AD 集成）又不该让全世界所有 Linux 发行版一起背上。SIG Windows 的选择不是改造 conformance，而是另立一套「运维就绪度」规范：9 个类别，分 Core 和 Extend，用 Go 写成一个开箱即跑的 `op-readiness` 工具，也可以作为 Sonobuoy 插件运行。文末还给了贡献者在新 PR 上触发 Windows 测试的 bot 命令。

---

自 2019 年 Windows 支持随 Kubernetes 1.14 [转为 stable](/blog/2019/03/25/kubernetes-1-14-release-announcement/) 以来，运行 Windows 工作负载的能力就深受最终用户社区认可。Windows 工作负载支持的水平与可用性，一直是大型企业所用 Kubernetes 发行版的重要差异化因素。然而，随着越来越多 Windows 工作负载迁移到 Kubernetes，加上新的 Windows 特性不断发布，以有效且标准化的方式测试 Windows 工作节点变得越来越有挑战。

Kubernetes 项目看重这样一种能力：无需为已认证的发行版或服务提供闭源许可，也能证明其符合规范——即便该发行版或服务并不打算提供 Windows 支持。

SIG Windows 注意到的一些典型案例包括：

- Windows 节点上负载均衡器源地址范围功能工作不正常的问题，详见 GitHub issue：
  [kubernetes/kubernetes#120033](https://github.com/kubernetes/kubernetes/issues/120033)。
- 关于 Windows 特性功能问题的报告，例如
  「[GMSA](https://learn.microsoft.com/en-us/windows-server/security/group-managed-service-accounts/group-managed-service-accounts-overview) 在 containerd 下不工作」，
  见 [microsoft/Windows-Containers#44](https://github.com/microsoft/Windows-Containers/issues/44)。
- 编写网络策略测试的困难：这类测试需要能在不同操作系统配置下客观评估容器网络接口（CNI）插件，
  相关讨论见 [kubernetes/kubernetes#97751](https://github.com/kubernetes/kubernetes/issues/97751)。

因此 SIG Windows 意识到，需要一套量身定制的方案，在 Windows 节点部署到生产环境**之前**就确认其运维就绪度。于是，制定 [Windows Operational Readiness 规范](https://kep.k8s.io/2578)的想法诞生了。

## 为什么不直接跑官方 Conformance 测试？

Kubernetes 项目包含一套 [conformance 测试](https://www.cncf.io/training/certification/software-conformance/#how)，它们是为确保 Kubernetes 集群满足 Kubernetes 规范要求而设计的标准化测试。

然而，这些测试最初定义时，Linux 还是与 Kubernetes 兼容的**唯一**操作系统，因此它们不容易扩展以用于 Windows。考虑到 Windows 工作负载尽管重要，在 Kubernetes 社区中只占较小比例，必须确保被众多 Kubernetes 发行版用来认证 Linux 一致性、作为主要依据的那套 conformance 套件，不会因为 GMSA 或多操作系统 kube-proxy 行为这类 Windows 专属特性或增强而变得臃肿。

因此，既然 Windows 一致性测试是一种专门需求，SIG Windows 就走上了通过 Windows Operational Readiness 规范提供 Windows 专属一致性测试的道路。

下图对比了两者的诉求差异：

{{< figure src="/images/posts/kubernetes/570-intro-windows-ops-readiness/01-why-separate.svg"
    caption="官方 conformance 面向「集群级 Linux 一致性认证」，Windows Operational Readiness 面向「Windows 节点上线前的运维就绪度」。两者并行推进，后者不替代前者。" >}}

## 为什么不直接跑 Kubernetes 端到端测试套件？

在 Linux 世界里，[Sonobuoy](https://sonobuoy.io/) 这类工具简化了 conformance 套件的执行，用户不必了解 Kubernetes 的编译路径，也不必懂 [Ginkgo](https://onsi.github.io/ginkgo) 标签的语义。

> 💡 **译注**：Ginkgo 标签（tag）是 Go 测试框架 Ginkgo 用来选择性执行用例的机制，Kubernetes e2e 里大量用 `[sig-windows]` 这类标签给用例分类。问题在于「按标签挑用例」要求使用者先理解整套标签体系与编译流程——这对运维人员是不合理的负担，这也是为什么要把选择逻辑封装进一个命令行参数 `--category` 里。

至于需要编译 Kubernetes 测试这件事，我们意识到 Windows 用户很可能同样觉得从零编译并运行 Kubernetes e2e 套件并不可取，因此显然需要提供一个用户友好、开箱即用的「一键式」方案。此外，关于 Ginkgo 标签，通过一组 [Ginkgo](https://onsi.github.io/ginkgo/) 标签把 conformance 测试应用到 Windows 节点，对任何用户来说都同样是负担，无论他是 Linux 爱好者还是经验丰富的 Windows 系统管理员。

为了弥合这一落差、给用户一条直截了当的途径来确认自己的集群支持多种特性，Kubernetes 的 SIG Windows 认为有必要创建 Windows Operational Readiness 应用。这个用 Go 编写的应用简化了运行必要 Windows 专属测试的过程，同时以清晰、易读的格式输出结果。

这项工作是一项协作成果，来自不同云厂商与平台的贡献者参与其中，包括 Amazon、Microsoft、SUSE 和 Broadcom。

## 深入了解 Windows Operational Readiness 规范

Windows Operational Readiness 规范专门针对并执行 Kubernetes 仓库中的测试，方式比单纯指定 [Ginkgo](https://onsi.github.io/ginkgo/) 标签更友好。它引入了一套结构化的测试套件，划分为 **Core** 与 **Extend** 两组，每组包含若干类别，各自针对某个具体的测试领域（例如网络）。Core 测试针对 Windows 节点按 Kubernetes 规范应当支持的基本、关键功能。Extend 测试则覆盖更复杂的功能，更偏向深入 Windows 专属能力，例如与 Active Directory 的集成。这些测试的目标是足够广泛，覆盖大量 Windows 专属能力，以确保与多样化的负载和配置兼容，超出基础要求的范围。以下是当前的类别列表。

| 类别名 | 类别说明 |
| --- | --- |
| `Core.Network` | 测试最小网络功能（Pod 到 Pod IP 的可达性）。 |
| `Core.Storage` | 测试最小存储功能（挂载 hostPath 存储卷的能力）。 |
| `Core.Scheduling` | 测试最小调度功能（调度带 CPU limits 的 Pod 的能力）。 |
| `Core.Concurrent` | 测试最小并发功能（节点同时处理发往多个 Pod 的流量的能力）。 |
| `Extend.HostProcess` | 测试 Windows HostProcess Pod 相关功能。 |
| `Extend.ActiveDirectory` | 测试 Active Directory 相关功能。 |
| `Extend.NetworkPolicy` | 测试 Network Policy 相关功能。 |
| `Extend.Network` | 测试进阶网络功能（支持 IPv6 的能力）。 |
| `Extend.Worker` | 测试 Windows 工作节点相关功能（节点访问同一集群内 TCP 与 UDP 服务的能力）。 |

## 如何对 Windows 节点执行运维就绪度测试

要运行 Windows Operational Readiness 测试套件，请参考该套件的
[`README`](https://github.com/kubernetes-sigs/windows-operational-readiness/blob/main/README.md)，其中说明了如何安装与运行。测试套件在执行方式上提供了灵活性：既可以用编译好的二进制，也可以用作 Sonobuoy 插件。你也可以选择跑整个套件，或只指定一组类别。云厂商可以选择上传自己的一致性结果，从而提升透明度与可靠性。

检出代码之后就可以跑测试了。例如，下面这条命令运行 `Core.Concurrent` 类别的测试：

```
./op-readiness --kubeconfig $KUBE_CONFIG --category Core.Concurrent
```

执行流程可以概括为：

{{< figure src="/images/posts/kubernetes/570-intro-windows-ops-readiness/02-execution.svg"
    caption="op-readiness 把「选哪些用例」收敛成 --category 参数，内部转成 Ginkgo 选择器去跑 Kubernetes 仓库已有的 e2e 用例，最后以可读格式汇总结果。" >}}

作为 Kubernetes 贡献者，如果你想用 Windows Operational Readiness 规范针对某个特定 pull request 测试你的改动，可以在新的 PR 里使用下面这条 bot 命令。

```
/test operational-tests-capz-windows-2019
```

## 展望未来

我们希望在 Kubernetes 仓库中新增测试、并识别出可作为目标的既有测试用例，以此改进我们精心挑选的 Windows 专属测试清单。该规范的长期目标是持续提升 Windows 工作节点的测试覆盖，增强 Windows 支持的健壮性，让跨多种云环境的使用体验更顺畅。我们还计划把 Windows Operational Readiness 测试并入官方 Kubernetes conformance 套件。

如果你有兴趣帮忙，欢迎联系我们！我们欢迎任何形式的帮助，从给一次反馈，到提交代码贡献，再到长期担任 owner 帮我们推动变更。Windows Operational Readiness 规范由 SIG Windows 团队负责。你可以在 [Kubernetes Slack 工作区](https://slack.k8s.io/)的 **#sig-windows** 频道联系团队。你也可以浏览 [Windows Operational Readiness 测试套件](https://github.com/kubernetes-sigs/windows-operational-readiness/#readme)，直接向 GitHub 仓库提交贡献。

特别感谢 Kulwant Singh (AWS)、Pramita Gautam Rana (VMWare)、Xinqi Li
(Google) 和 Marcio Morales (AWS) 为制定该规范作出的重要贡献。此外，也感谢 SIG Windows 团队的 James Sturtevant (Microsoft)、Mark Rossetti (Microsoft)、
Claudiu Belu (Cloudbase Solutions) 和 Aravindh Puthiyaparambil
(Softdrive Technologies Group Inc.) 给予的指导与支持。

---

## 总结

- **问题的本质是认证范围，而不是测试能力**：conformance 要保证「Linux 集群满足规范」，Windows 要保证「Windows 节点能上生产」，两者目标不同，硬塞进一套套件会两头受损。
- **拆分的实际收益**：Linux 发行版的认证不会被 Windows 专属特性拖慢，SIG Windows 也能按自己的节奏加用例、扩类别。
- **Core / Extend 是有意的分层**：Core 对标 Kubernetes 规范底线（网络、存储、调度、并发），Extend 才对标 Windows 生态能力（HostProcess、AD、NetworkPolicy、IPv6）。
- **对使用者最实际的变化是一行命令**：`./op-readiness --kubeconfig $KUBE_CONFIG --category Core.Concurrent`，不用懂 Ginkgo 标签，也不用从源码编译 e2e。
- **它现在是补充，不是替代**：文中明确长期目标是把这套测试并入官方 conformance；在并入之前，通过它不等于通过 conformance。
- 一句话：这套规范解决的是「Windows 节点上线前，用什么标准、以什么成本证明它真的就绪」。
