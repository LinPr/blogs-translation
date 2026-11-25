# 如何应对 Kubernetes 三大安全漏洞

> 原文标题：How to manage three top Kubernetes security vulnerabilities
> 原文链接：https://www.cncf.io/blog/2025/02/18/how-to-manage-three-top-kubernetes-security-vulnerabilities/
> 发布日期：2025-02-18
> 原文作者：Harlin Lipman（Chronosphere 高级信息安全经理）

---

## 核心要点

- 约 **60%** 的组织已经采用 Kubernetes；采用率越高，攻击面越大，暴露出的安全问题也越多。
- 三类最常被利用的风险是：**不安全的容器镜像**、**Secret 管理不当**、**访问控制失控**。
- 镜像风险来自过期版本与带已知漏洞的库（如存在漏洞的 OpenSSL）；处置方式是 **Trivy** 这类扫描，加上只保留工作负载真正需要的组件。
- Secret 在 Kubernetes 中**默认以未加密形式存放在 etcd**；处置方式是静态加密、收窄可访问主体、不硬编码、引入密钥管理服务。
- 「privilege creep」让角色与权限随规模只增不减，最终没人说得清谁能访问什么；处置方式是 RBAC/ABAC/PBAC，配合 KubiScan、Prowler 扫描配置。
- Kubernetes 由 Google 于 **2014 年**创建，前身是内部运行数十亿容器的「The Borg」。

## 导读

安全讨论最容易滑向「打补丁」清单，而这篇文章把它拆成三个可检查的面：镜像进来时带着什么、配置里的密钥躺在哪里、权限被谁持有。它对每类风险都给出「漏洞是什么」和「怎么修」两段，速度快、可直接对照自查。文中特别点出两个常被忽略的事实：Secret 在 etcd 里默认是明文；权限问题的本质不是某个角色配错了，而是缺少让权限被定期回收的流程。读完你能用三条问题快速定位自己的集群落在哪个风险区。

---

## 本文讲解：

- 针对不安全容器镜像的 Kubernetes 安全最佳实践
- 与 Secret 管理不当相关的 Kubernetes 安全问题
- 保障 Kubernetes 安全：访问控制管理不安全

## Kubernetes 与安全

在各个组织中，Kubernetes 正以闪电般的速度被采用。据估计，已有[约 60% 的组织](https://www.statista.com/topics/8409/kubernetes/#topicOverviewhttps://www.statista.com/topics/8409/kubernetes/%23topicOverview)采用了这项技术，而计划迁移过去的公司名单还在变长。这对需要自动化容器管理的组织来说是好消息。但也有坏消息：采用度提高，Kubernetes 的安全风险也随之增大。原因在于，和业界专家一样，攻击者也看到了采用趋势，并且正在利用广泛使用所带来的安全漏洞。

对组织而言，确保 Kubernetes 基础设施在设计上就能安全运行，比以往任何时候都更关键。在本文中你将了解 Kubernetes 如何：

- 把工作负载分布到集群的多个节点上
- 为 Pod 创建副本
- 自动监控节点健康状况

这篇博文旨在梳理使用 [Kubernetes](https://chronosphere.io/learn/what-is-kubernetes-and-how-does-it-benefit-observability/) 时最严重的三类漏洞与风险，以及组织应当如何缓解它们。

## 先来一段 Kubernetes 入门

在深入 Kubernetes 安全风险之前，先简单回顾一下常被简称为 K8s 的 Kubernetes 的历史会很有帮助。Kubernetes 由 Google 于 2014 年创建，是一个开源容器编排系统，帮助实现容器应用的部署、扩缩容与管理的自动化。Google 创建了这个开源项目，它也是最广泛采用的 [CNCF 项目](https://www.cncf.io/projects/kubernetes/)之一，其技术基础是 Google 在自家云内部用来运行、编排和管理数十亿个支撑其服务的容器的那套系统。在内部，这套技术被称为「The Borg」。

Kubernetes 帮助创建依赖关系、文件权限与库，从而正确执行基于容器的应用工作负载。它不仅可以帮助自动化扩缩容，也有助于提升可用性。

下面我们就来了解与 Kubernetes 相关的安全漏洞，以及你能做些什么。

## 保障 Kubernetes 环境的三种方式

### 1. 利用不安全的容器镜像

**漏洞：** 容器是 [Kubernetes](https://chronosphere.io/learn/kubernetes-log-management/) 的基础单元，它把应用与所需的代码、库和依赖打包在一起。容器镜像是一个静态文件，包含创建容器所需的指令与代码。和任何软件一样，有些组件必须在部署前被评估与校验。其中包括使用包含底层漏洞的过期版本或不安全的库。例如，某个容器镜像可能包含一个带有已知漏洞利用方式的不安全 OpenSSL 版本。

**修复方式：** 改善 Kubernetes 安全、缓解不安全容器镜像被利用的最佳办法，是使用诸如 [Trivy](https://github.com/aquasecurity/trivy)（开源）这样的漏洞扫描方案。此外，你应当只使用包含特定工作负载必要组件的镜像。

### 2. 暴露管理不当的 Secret

**漏洞：** 密码、加密密钥、API Token、数字证书这类 Secret，在计算时代或是 Kubernetes 安全里都不算新问题。我们一直都需要严密看管机密的商业与个人信息。然而在今天，随着工具与手法日趋复杂，攻击者有时能更容易地接触到敏感数据。这个问题不因基础设施部署方式（例如虚拟机、Kubernetes 等）或 Secret 类型而消失。因此，如果没有正确配置，这个关键漏洞在 Kubernetes 中同样存在。

正如 Kubernetes 这份[官方帮助文档](https://kubernetes.io/docs/concepts/configuration/secret/)所指出的，Secret 默认以未加密形式存放在 API server 的后端数据存储（etcd）中。因此，用户必须确保 Secret 被妥善存储，以防未授权访问。

Secret 从创建到落盘的路径很短，但中间每一步都可加固：

{{< figure src="/images/posts/cncf/1118-how-to-manage-three-top-kubernetes-security-vulnerabilities/01-secret-path.svg"
    caption="Secret 对象经 kube-apiserver 写入 etcd；RBAC 决定谁能读取，而静态加密默认不开，落在 etcd 里的就是明文。" >}}

**修复方式：** 保障 Kubernetes 环境安全的最佳做法是：

- 对静态存储的 Secret 数据加密
- 限制可访问 Secret 的用户与系统
- 使用环境变量而非把密钥硬编码进去
- 使用密钥管理服务

### 3. 使用不安全的访问控制管理

**漏洞：** 你不会希望随便什么人都能进你的数据中心或公司办公室，同样也不会希望随便什么人都能访问你的 Kubernetes 基础设施。一个尤其值得警惕的趋势是「权限蔓延」（privilege creep）的上升，也就是 Kubernetes 环境中缺乏访问控制流程。随着组织落地并扩大容器部署规模，角色与权限常常在没有适当监督或文档的情况下不断累积。这形成了一张复杂的访问权限网，越来越难以审计与维护。安全团队会发现自己无法有效追踪谁或什么拥有对资源的访问权，从而产生盲区并抬高安全风险。

**修复方式：** 实施全面、企业级的访问控制策略需要多层方法，既满足眼前的安全需求，也满足长期的治理要求。组织可以先落地一套访问控制体系流程，例如基于角色的访问控制（RBAC）、基于属性的访问控制（ABAC）或基于策略的访问控制（PBAC）。此外，在可能的情况下应减少最终用户对集群的直接访问。诸如 [KubiScan](https://github.com/cyberark/KubiScan) 和 [Prowler](https://github.com/prowler-cloud/prowler) 这样的开源工具也能帮助扫描和发现访问配置问题。

三类风险分别落在镜像、配置、权限三个环节，排查顺序可以自上而下：

{{< figure src="/images/posts/cncf/1118-how-to-manage-three-top-kubernetes-security-vulnerabilities/02-three-risks.svg"
    caption="三处独立的风险面：镜像是「带进来了什么」，Secret 是「配置里的密钥躺在哪」，访问控制是「谁握着权限」。图中间的顺序只是排查习惯，不是因果关系。" >}}

> 💡 **译注**：为什么「权限蔓延」比「某个角色配错」更难处理？配错是一个可以被扫描出来的静态错误，而权限蔓延是一条随时间累积的曲线：每次为新服务临时扩一个 ClusterRole、每次为排障临时绑一个 `cluster-admin`、每次离职后没人回收——单次都合理，合起来就没人能回答「谁能删掉这个 namespace」。所以这类问题的修复重点不在工具，而在三个机制：默认最小权限、有到期时间的临时授权、定期的权限回收与审计。KubiScan 之类工具的价值是让「当前实际持有什么」变得可查询，把不可见的曲线画出来。

## 保障 Kubernetes 安全：往前看

不安全的容器镜像、管理不当的 Secret 与不安全的访问控制，是 Kubernetes 安全中需要立即关注的关键领域，但它们只是一段更长安全旅程的一部分。Kubernetes 的采用只会继续增长，这意味着安全漏洞的规模与复杂度也会随之上升。安全团队必须对新兴威胁保持警觉。

---

## 总结

- **三类风险对应三个可独立检查的环节**：镜像层面问「里面装了什么」，配置层面问「密钥存在哪、谁能读」，权限层面问「谁持有什么、多久没人复核」。
- **Secret 的默认行为必须显式覆盖**。`etcd` 默认不加密、RBAC 默认宽松，这两条默认值叠加起来就是最常见的泄露路径；静态加密与收窄读取主体应当作为集群上线前的基线要求。
- **扫描工具解决「可见性」，流程解决「累积」**。Trivy 能告诉你镜像有洞，KubiScan 能告诉你权限过宽，但权限只增不减的根因是缺少回收机制，工具替不了。
- **减少直连集群是性价比较高的加固**：让开发者通过平台或流水线间接操作集群，比逐个收紧 ClusterRole 绑定更可持续。
- **边界提醒**：本文是面向管理者的风险概览，不涉及具体配置示例；落地时仍需结合 CIS Benchmark 与各发行版的加固指南逐项验证。
