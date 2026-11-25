# 四大 Kubernetes 攻击链，以及如何切断它们

> 原文标题：Top four Kubernetes attack chains and how to break them
> 原文链接：https://www.cncf.io/blog/2024/01/04/top-four-kubernetes-attack-chains-and-how-to-break-them/
> 发布日期：2024-01-04

---

## 核心要点

- Kubernetes 的入侵很少是一步到位的漏洞利用，而是「侦查 → 利用 → 横移/提权 → 数据外带」四步串成的攻击链；文中拆解的四种入口全部围绕这条固定节奏。
- 四种入口分别是：暴露的端点（API server / kubelet / 带 RCE 漏洞的工作负载）、权限提升、软件供应链、开发者凭据窃取。
- 每一条链的共同放大器是 Kubernetes 的默认行为——service account token 默认挂载到每个 Pod、默认 service account 自动创建、`kubelet` 匿名访问默认可用。
- 最低成本的三个动作：关闭 service account 自动挂载、用 Network Policy 限制东西向流量、对所有账户贯彻最小权限的 RBAC 并定期复核。
- 供应链方向的关键控制点是镜像签名验证 + Pod Security Admission（或 OPA / Kyverno）在准入阶段拦截不合规镜像。
- 作者给出的最终建议是：不要把安全当成「部署完之后的事」，它必须作为 CI/CD 每个阶段的前置条件。

## 导读

Kubernetes 的采用率仍在攀升，同时也成了攻击的首选目标——但集群的复杂让「安全」二字很难落地。这篇文章把真实攻击拆成四条典型链路，每条都按攻击者的视角走一遍侦查、利用、横移提权、外带四步，然后给出对应的阻断手段。它的价值不在于列举漏洞，而在于说明这些链为什么能走通：多数情况下不是某个 CVE 太严重，而是集群的默认配置恰好给了攻击者下一个落脚点。读完你会拿到一份可以逐条对照自查的清单。

---

## 为什么攻击链值得单独研究

Kubernetes 的采用率持续攀升，它也因此成为网络攻击的首要目标。不幸的是，Kubernetes 集群本身很复杂，[安全加固并不容易](https://www.armosec.io/blog/kubernetes-cluster-security/)。要保护你的 Kubernetes 环境，前提是真正理解那些常见、且对你的基础设施构成威胁的[攻击链](https://www.armosec.io/glossary/attack-chain-in-kubernetes/)。

本文深入剖析针对 Kubernetes 的顶级攻击链，说明其中的风险，并给出加固防线的实用建议。

下图是这四条链路共享的骨架——后续每一种入口，都是在这条骨架上替换第一步的发现方式：

{{< figure src="/images/posts/cncf/660-top-four-kubernetes-attack-chains-and-how-to-break-them/01-attack-chain.svg"
    caption="四条攻击链共享同一节奏：入口不同，但都沿着「默认挂载的 token → 宽松 RBAC → 数据外带」这条阶梯上升。" >}}

## 攻击路径 A：暴露端点攻击

在这类网络攻击中，恶意行为者瞄准的是那些有一个或多个端点暴露在公网上的 Kubernetes 集群。这些端点可能包括 [Kubernetes API server](https://www.armosec.io/glossary/kubernetes-api/)、[kubelet](https://www.armosec.io/glossary/kubelet/)，或者其它没有被妥善保护的服务。

一旦攻击者拿到了某个暴露端点的访问权，他们就能借此进一步深入集群，包括其中的敏感数据与资源。

### 攻击链

*原文图 1：针对 Kubernetes 集群中 ingress controller 的暴露端点攻击*

这种攻击链场景中，存在一个面向公网、带有远程代码执行漏洞的容器化工作负载。这个漏洞就像一扇后门，让攻击者得以渗透并控制容器内的进程。

该场景的步骤如下。

#### 第一步：侦查

攻击者探测集群网络中的公开漏洞，并发现一个带有[远程代码执行漏洞](https://www.armosec.io/blog/remote-code-execution-rce/)的暴露工作负载。这个工作负载可能是 Pod 使用的某个服务，也可能是一台未加固、默认开启了匿名访问的 Kubernetes API server 或 kubelet。

当集群中的某个工作负载被公开暴露时，攻击者就能从这台已被攻陷的工作负载发出 API 请求，探测集群并窃取其它集群资源的敏感信息。

#### 第二步：利用

如果集群使用默认设置——service account token 被挂载到集群中创建的每一个 Pod 上——攻击者就能读取这个 token，并用它向 Kubernetes API server 认证。这样他们就获得了该 service account 所拥有的资源与权限。

> 💡 **译注**：为什么这一步几乎必然成功？因为「自动挂载 service account token」是 Kubernetes 的历史默认值，它的设计初衷是让 Pod 里的应用能立刻调用 API，代价是每个 Pod 都自带一份可用的集群身份。攻陷任意一个 Pod，就等于拿到一张能进 API server 的门票——门槛不在于技术，而在于这份凭证被默认地、到处地发放。

#### 第三步：横向与纵向移动

如果该工作负载还挂载了 [Kubernetes secrets](https://www.armosec.io/blog/revealing-the-secrets-of-kubernetes-secrets/)，失陷会进一步加深：攻击者可以从 Kubernetes API server 取回这些 secret，从而可能拿到凭据一类的高价值系统信息。

#### 第四步：数据外带

如果该工作负载运行在特权容器中，攻击者就能接触宿主机的资源，进而执行操作访问敏感数据、破坏服务。

如果该工作负载在网络层面能访问业务数据库，攻击者同样可以利用这一点篡改或外带有价值的数据。

### 应对措施

缓解暴露端点攻击风险的最佳方式，是用漏洞管理工具与流程去发现并修补代码漏洞以及[集群错误配置](https://www.armosec.io/blog/kubernetes-misconfigurations/)。

要缩小该场景下的攻击面，可以在 Pod 配置中关闭 service account 自动挂载。这会阻止 service account token 被挂载到集群的每个 Pod，让攻击者更难探测集群、更难获取其它集群资源。

另一项缓解手段是用防火墙配合[网络策略](https://www.armosec.io/blog/kubernetes-network-policies-best-practices/)限制主机之间的网络流量；这能阻止攻击者探测网络、在集群内部横向移动。

最后，加固 Kubernetes API server 与 kubelet：通过 `-anonymous-auth=false` 关闭匿名访问。

对 API server 的用户访问，应通过外部认证方式完成，例如 OpenID Connect（OIDC），这类能力已经内建在 AWS EKS、Azure AKS 等托管 Kubernetes 服务中。

## 攻击路径 B：权限提升攻击

权限提升攻击，是指攻击者在 Kubernetes 集群中未授权地获得特权角色与资源的访问权。其手法是钻集群环境里的安全缺陷，包括权限过宽的基于角色的访问控制（[RBAC](https://www.armosec.io/blog/a-guide-for-using-kubernetes-rbac/)）策略，或者暴露的 Pod。

### 攻击链

*原文图 2：针对 Kubernetes 集群中使用默认设置的暴露 Pod 的权限提升攻击*

这条攻击链利用一个暴露 Pod 的凭据，在 Kubernetes 环境中获取更高权限。该场景的步骤如下。

#### 第一步：侦查

攻击者用端口扫描器扫描集群网络寻找暴露的 Pod，并找到一个挂载了默认 service account token 的暴露 Pod。

默认情况下，Kubernetes 会为每个 namespace 自动创建一个 service account token。如果某个 Pod 部署到 namespace 时没有被手动指定 service account，Kubernetes 就会把该 namespace 的默认 service account token 分配给这个 Pod。

#### 第二步：利用

攻击者侵入集群中一个使用默认设置、且挂载了 service account token 的暴露 Pod。这个 token 为他们提供了一条通道：用 token 关联的 service account 访问 Kubernetes API server。

#### 第三步：横向与纵向移动

如果 RBAC 没有启用，或者与该 Pod 关联的 RBAC 策略权限过宽，攻击者就能用失陷 Pod 的 service account 创建一个拥有管理员权限的新特权容器。

#### 第四步：数据外带

拿到管理员权限后，攻击者就可以创建指向 `cluster-admin` ClusterRole 或其它特权角色的 `binding` 与 `cluster-binding`，从而获得集群中所有资源的访问权。

### 应对措施

缩小攻击面的一个关键做法是用[准入控制器](https://www.armosec.io/blog/kubernetes-admission-controller/)限制权限过宽的容器部署到集群，包括特权容器，以及挂载了含有敏感数据（如 Kubernetes secrets、云凭据）的卷的容器。这能阻止特权容器进入集群，让攻击者更难在集群中维持持久化。

由于在权限提升攻击中，Kubernetes 凭据通常是通过调用 Kubernetes API server 获取或生成的，缓解该风险的关键做法是：为集群环境中的所有账户配置 RBAC 策略时贯彻「最小权限原则」。确保每个用户或 service account 只被授予访问网络资源所必需的最小权限，并阻止未授权用户创建特权角色绑定。

除了落实这些应对措施，定期复核 RBAC 策略与角色也很重要，以确保权限没有发生漂移。

## 攻击路径 C：供应链攻击

针对软件供应链的恶意行为者，可能会去利用[容器镜像](https://www.armosec.io/glossary/container-image/)、应用依赖，或持续集成与持续交付（[CI/CD](https://www.armosec.io/glossary/ci-cd/)）流水线中其它组件的漏洞，这条流水线正是用来构建并[在 Kubernetes 上部署应用](https://www.armosec.io/blog/kubernetes-deployment-and-service/)的。

### 攻击链

*原文图 3：对 CI/CD 流水线的威胁（来源：[美国国防部](https://media.defense.gov/2023/Jun/28/2003249466/-1/-1/0/CSI_DEFENDING_CI_CD_ENVIRONMENTS.PDF)）*

供应链攻击通常按以下步骤展开。

#### 第一步：侦查

攻击者通过扫描 [YAML 配置文件](https://www.armosec.io/glossary/yaml-kubernetes/)、转储环境变量中的 secret，来获取访问 Git 仓库所需的凭据。

#### 第二步：利用

攻击者把恶意镜像放进公共容器仓库，或者把恶意代码注入到看似无害的镜像与基础设施即代码（IaC）配置文件中；这本质上是在软件供应链里植入一匹数字特洛伊木马。

#### 第三步：横向与纵向移动

当集群中的应用使用了被污染的镜像，攻击者就能执行恶意代码，进而访问该工作负载可访问的所有集群资源，例如 secrets、ConfigMap、持久卷与网络。

#### 第四步：数据外带

恶意行为者还可以把计算资源挪去从事非法活动，比如加密货币挖矿。

这类攻击极为隐蔽，因为它利用的是开发者对公共库固有的信任，把这份信任变成了入侵工具。

### 应对措施

缓解 Kubernetes 供应链攻击风险，需要在 CI/CD 流水线的每个阶段都做好组件加固。你可以在 Git 仓库与容器镜像中启用自动化漏洞扫描，在部署之前发现并修补漏洞。为了确保镜像来源可信、避免应用中意外使用被污染的镜像，务必验证镜像签名，这样才能确定所用镜像正是预期的那一个。

在持续部署阶段，使用 [Pod Security Standards](https://www.armosec.io/glossary/pod-security-standards/) 与 Pod Security Admission，或 Open Policy Agent（OPA）、Kyverno 这类策略引擎，阻止不合规镜像被部署。这有助于防止恶意应用进入集群。

## 攻击路径 D：开发者凭据窃取

开发者凭据窃取，是指攻击者窃取某个能访问 Kubernetes 集群的开发者或 DevOps 工程师的凭据。这能让攻击者访问集群及其资源，包括敏感数据与应用。

### 攻击链

在第四类攻击链中，攻击者冒充开发者身份，用以下步骤获取 Kubernetes 环境的访问权。

#### 第一步：侦查

扫描集群网络寻找暴露的 Pod 之后，恶意行为者找到一个暴露的 Pod。他们接着用这个失陷的 Pod 去探测集群环境，通过 kubectl 命令在 Kubernetes 配置文件中寻找访问 token。如果集群由云厂商托管，攻击者还会查询云元数据 API，获取云凭据，进而访问存放 IaC 状态文件的 S3 bucket——这些状态文件里可能以明文形式含有敏感信息。

#### 第二步：利用

他们从开发者或 DevOps 工程师手里窃取版本控制系统（例如 Git）的访问 token。

#### 第三步：横向与纵向移动

有了这些凭据，攻击者就能冒充该开发者去修改代码、从 Git 仓库窃取 secret，尤其是在用 IaC 管理集群的情况下。

#### 第四步：数据外带

如果集群采用 [GitOps](https://www.armosec.io/glossary/gitops/)、会自动从 Git 拉取变更，攻击者就能通过 Git 把恶意工作负载引入集群，最终导致 secret 与数据被全面攻陷。

### 应对措施

要缓解开发者凭据被窃取的风险，不要在配置文件中使用明文凭据。同时使用托管的 secret 存储，例如 Hashicorp Vault 或 AWS Secrets Manager，确保 secret 与凭据被安全存放。

## 结语

理解那些针对 Kubernetes 的常见攻击链，是把你的环境守住、挡住恶意行为者的前提。保持警觉、落实安全最佳实践、并采用恰当的应对措施，你就能加固防线，保证 Kubernetes 部署的完整性。

保持信息更新、定期升级基础设施、并采取主动的安全姿态，才能缓解风险、保护你有价值的工作负载。ARMO Platform 的[攻击路径功能](https://www.armosec.io/blog/blocking-kubernetes-attack-paths/)让用户能把恶意行为者可利用的弱点可视化。一旦可视化，它会标注出路径上的关键步骤、攻击可能被阻断的位置，并引导工程师完成修复。进一步了解 [ARMO Platform](https://www.armosec.io/platform/)，以及它如何帮助你在攻击发生之前将其阻断。

---

## 总结

- **攻击链的价值在于把零散配置项串成因果序列**。单独看「token 自动挂载」只是一项默认值，放进链路里它就是「从 Pod 到 API server」的那一步；安全加固应该按链路补缺口，而不是按检查表逐项打勾。
- **默认值是主要风险源**。默认挂载 service account token、每个 namespace 自动创建默认 service account、kubelet 匿名访问，这三项默认行为分别喂给了攻击路径 A 和 B。先把默认值改成显式授权，收益远大于追单个 CVE。
- **四条路径的修复手段落在不同平面**：A 靠暴露面收敛（关自动挂载、网络策略、关匿名访问），B 靠 RBAC 最小权限与准入控制，C 靠流水线里的扫描、签名验证与准入策略，D 靠凭据管理（禁用明文、使用 Vault 一类托管存储）。
- **注意 C 与 D 的耦合**：供应链攻击的侦查步骤本身就是从 YAML 与环境变量里翻凭据，而凭据窃取又会通过 GitOps 把恶意工作负载送进集群——两者常常是同一次入侵的两个阶段，不能分开评估。
- 一句话：Kubernetes 安全不是「防住一次渗透」，而是让攻击者在四步链条上的每一步都比上一步更难走。
