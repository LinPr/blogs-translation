# Kubernetes 主要攻击向量树：一份讲解指南

> 原文标题：Kubernetes main attack vectors tree: an explainer guide
> 原文链接：https://www.cncf.io/blog/2021/11/24/kubernetes-main-attack-vectors-tree-an-explainer-guide-2/
> 发布日期：2021-11-24
> 原文作者：Andrew Zola

---

## 核心要点

- 攻击树本质上是一份威胁模型：它把潜在威胁与缓解措施摊开，可以直接当检查清单用，也能用来测安全、看安全事件发生时日志里到底留下了什么。
- 范围要先划清楚——攻击树只覆盖 Kubernetes 本身，不含你自建的其它应用与组件，也不等于端到端容器安全。
- 攻击者分三类：外部攻击者（无集群权限但能触达应用或管理端口）、恶意容器（已攻破单个容器、试图提权接管集群）、被窃取或恶意用户（握着仍然有效的凭据）。
- 主要攻击向量有五条：默认挂载的 service token、被攻破的容器、网络端点、DoS（1.14 之前缓解手段尤其少）、RBAC 配置错误。
- CNCF 金融用户组用 STRIDE 方法逐个分析 Kubernetes 架构元素，产出了四棵「自下而上」的攻击树（恶意代码执行、建立持久化、访问敏感数据、DoS）和两棵「场景式」攻击树。
- 两种建模路径的分工是：自下而上穷举所有入口、便于核对控制覆盖；场景式聚焦现实路径、优先级更清晰但复用前者的细节。

## 导读

这篇文章回答的是「Kubernetes 的威胁到底该怎么系统性地盘一遍」这个问题，答案是 CNCF 金融用户组那份开源攻击树：先分清谁在攻击（三类攻击者），再沿着五条主要向量看他们能走到哪，最后用 STRIDE 把每个架构元素拆成可核查的攻击树。作者的重点不在罗列 CVE，而在告诉你怎么把这些树当工具用——当清单做自查、当测试基线验证防御、当排障索引看日志够不够。读完你能拿到一份明确的安全检查顺序，也会知道这份材料的边界在哪里：它只管 Kubernetes，管不了你叠在上面的应用。

---

Kubernetes 是容器编排领域的领导者。根据 [Statista](https://www.statista.com/statistics/1233945/kubernetes-adoption-level-organization/) 的数据，在最近一次调查中，多达 46% 的受访者表示他们使用 Kubernetes 来自动化计算机应用的部署、管理与扩缩容。

然而，在容器生命周期的各个阶段，有一些安全问题需要我们处理。这意味着你应当采取措施，降低已知漏洞（包括配置错误）在开发与部署阶段带来的风险。同时，你也应当具备在运行时快速响应潜在威胁的能力。

因此，组织需要深入研究 K8s 攻击树（Attack Tree）与相关文档。这一点很重要，因为攻击树本质上是一份威胁模型，提供了潜在威胁与缓解措施的详细视图。

你甚至可以把这份威胁模型当作检查清单，用来识别潜在漏洞，以及恶意行为者可能用来突破系统的常见攻击向量。你也可以把它当作测试 Kubernetes 安全性的工具，并借此看清安全事件发生时产生的日志输出中到底有什么。

不过要特别注意：攻击树只聚焦于 Kubernetes，不覆盖端到端的容器安全。这意味着它不包含你在软件开发生命周期中可能添加的其它应用或组件。

所以，只要计划在生产中使用 Kubernetes，你就必须同时考虑系统的整体安全。根据美国国家安全局（NSA）的说法，常见的安全威胁包括内部威胁、恶意威胁行为者以及供应链风险。

这使得从项目一开始就建立 Kubernetes 的安全最佳实践变得至关重要，以便更好地保护[云基础设施的关键区域](https://www.magalix.com/blog/cloud-vulnerability-management-101-part-1-key-vulnerability-areas)与云原生环境。

## Kubernetes 攻击者的类型

谈到 Kubernetes 攻击向量，主要有三种类型——外部攻击者、恶意容器，以及被攻陷或恶意的用户。

### 1. 外部攻击者

这一类威胁行为者没有集群访问权限，但能够触达跑在集群上的应用。他们也可能拥有网络上管理端口的访问权限。

为避免暴露在不受信任的网络上，你还必须对管理服务这类控制面保持警惕。在这个场景里，它可能表现为完全没有配置任何认证协议的网络。

### 2. 恶意容器

如果威胁行为者成功攻破了某一个容器，他们会尝试扩大自己的访问权限，进而接管整个集群。如果阻止攻击者获得完整集群管理权限的控制措施非常薄弱，他们很可能会成功。

为降低风险，你必须确保所有管理端口在集群网络中都是可见的。你还必须对所有用户启用多因素认证协议。此外，应避免在容器中挂载 service account，或者至少限制其权限。

通过网络策略和使用 [policy-as-code](https://www.magalix.com/blog/what-is-policy-as-code)，你可以限制 pod 之间、namespace 之间的访问。

### 3. 被攻陷或恶意的用户

当你面对的是被攻陷的账号或恶意用户时，攻击者手上有被窃取但仍然有效的凭据，会对网络访问和 Kubernetes API 执行命令。不过，你可以通过遵循「最小权限」策略来缓解这一风险。你还应当对所有用户强制执行基于角色的访问控制（RBAC）策略与最佳实践。

> 💡 **译注**：原文这里把 RBAC 写成了「RABC」，是笔误，指的是 Role-Based Access Control。之所以强调这一类攻击者最难防，是因为前两类要突破边界，而这类人本来就在边界内、凭据也合法——日志里看不到异常登录，只能靠权限收敛与行为审计（谁在什么时候读了哪个 Secret）来发现。

## 主要攻击向量

去年，[CNCF 金融用户组](https://github.com/cncf/financial-user-group)发布了一项针对通用 Kubernetes 集群的威胁建模练习。其主要目标是提供潜在威胁与缓解措施的详细视图。配套的检查清单帮助团队识别 Kubernetes 集群内的常见漏洞与利用手法。

*Kubernetes 的信任边界（图片来自 CNCF 原文）*

他们使用 [STRIDE 方法论](https://securityintelligence.com/articles/what-is-stride-threat-modeling-anticipate-cyberattacks/)分析了 Kubernetes 架构的每一个元素，并列出了平台内潜在安全问题的清单。STRIDE 是一组首字母缩写，分别代表 Spoofing identity（身份伪造）、Tampering with data（数据篡改）、Repudiation threats（抵赖）、Information disclosure（信息泄露）、Denial of Service（拒绝服务）和 Elevation of privileges（权限提升）。

其中一些主要攻击向量包括：

### Service Token

service token 默认会被挂载到每个 pod 上。在这个场景下，如果攻击者成功攻破一个容器，他们就有现成的凭据来进一步利用。

为缓解这一风险，建立严格的 RBAC 策略至关重要。同时，禁用 service token 的自动挂载也必不可少。

### 被攻破的容器

攻击者最主要的关注点之一是集群内的远程执行入口。除了 service token 攻击，其它攻击向量还包括所有运行中容器控制面的默认网络暴露。

### 网络端点

你必须保护每一个 Kubernetes 端点不受内部威胁行为者攻击。这个做法有助于避免一个本可轻松利用的攻击向量被打开。需要特别注意的是：一旦攻击者成功攻破一个容器，只要 pod 的网络策略放行，他们就能立刻拿到这些端点。

### 拒绝服务（DoS）

在 1.14 版本之前，针对 DoS 攻击的缓解措施相对很少。

### RBAC 问题

威胁行为者依赖 RBAC 的配置错误来发起数据泄露。为降低风险，开发团队必须借助自动化工具来校验和验证策略。

## 攻击树

CNCF 金融用户组提出了一组[攻击树](https://github.com/cncf/financial-user-group/tree/master/projects/k8s-threat-model/AttackTrees)，用来追溯「最初在集群内建立立足点的尝试」可能的来龙去脉。在这个工作中，工作组给出了两种方法：

1. 自下而上（bottom-up）方法。
2. 场景（scenario）方法。

### 自下而上方法

自下而上方法通过展示所有入口点，在整个 Kubernetes 平台上满足既定目标。这种方法有助于把所有的安全控制与标准梳理出来，从而更好地理解它们的覆盖范围。

### 场景方法

场景方法有助于识别在特定情形下对威胁行为者敞开的攻击向量。在这种情况下，基于场景的方法复用了自下而上方法中的大量细节，但以高度贴近现实的方式呈现。这种方法也更聚焦于更普遍的攻击向量。

下图是这四棵自下而上攻击树的共同结构——从立足点出发，通向四类攻击目标：

{{< figure src="/images/posts/cncf/167-kubernetes-main-attack-vectors-tree-an-explainer-guide-2/01-attack-tree.svg" caption="攻击树的读法：左侧是攻击者已经站稳的位置，右侧每个目标是一棵独立的树，树内再展开具体路径与缓解措施。" >}}

以下是那些已开源、可在 GitHub 上获取的攻击树摘要：

### 自下而上：[恶意代码执行](https://github.com/cncf/financial-user-group/blob/master/projects/k8s-threat-model/AttackTrees/pdfs/Kubernetes%20Attack%20Trees%20v1.4.malicious.pdf)

这里的主要目标是在集群上执行恶意代码。但要先获得立足点，你必须攻破一个能提供容器访问权限的应用。

一旦威胁行为者能够访问容器，他们就会把更多恶意代码加载进环境。如果他们还能拿到 image pull secret，就可能对仓库投毒，从而发起范围更广的恶意代码分发。

### 自下而上：[建立持久化](https://github.com/cncf/financial-user-group/blob/master/projects/k8s-threat-model/AttackTrees/pdfs/Kubernetes%20Attack%20Trees%20v1.4-persistence.pdf)

这棵攻击树的主要目标是找出黑客可能尝试访问集群的不同方式。该方法还研究了不同时长的持续性问题。

在这个场景下，其中一个分支聚焦于读取集群中保存的 Secret。这种做法帮助攻击者利用其它薄弱环节。第二个分支聚焦于攻击者获得容器访问权限之后的威胁。他们会利用配置错误，并尝试建立能够抵御容器、节点或 pod 重启的持久化。

### 自下而上：[访问敏感数据](https://github.com/cncf/financial-user-group/blob/master/projects/k8s-threat-model/AttackTrees/pdfs/Kubernetes%20Attack%20Trees%20v1.4.sensitive.data.pdf)

主流做法大多集中在利用配置错误的 RBAC 权限，直接从集群中读取 Secret 数据。另一些方法包括查看日志中存储的所有数据。这几乎就像是在窃听网络流量与通信。

### 自下而上：[拒绝服务](https://github.com/cncf/financial-user-group/blob/master/projects/k8s-threat-model/AttackTrees/pdfs/Kubernetes%20Attack%20Trees%20v1.4.dos.pdf)

这棵攻击树研究攻击者可以对集群发起 DoS 攻击的不同方式。第一种方法沿「容器被攻破」的场景展开，攻击者尝试从内部对集群发起 DoS，目标是耗尽它的全部资源。

第二种方法聚焦于拥有集群控制面网络访问权限的威胁行为者。在这个场景下，他们可能尝试在最合适的端点上淹没网络。同样，目标还是耗尽全部资源。

### 场景：[应用被攻破导致容器内立足点](https://github.com/cncf/financial-user-group/blob/master/projects/k8s-threat-model/AttackTrees/pdfs/Kubernetes%20Attack%20Trees%20v1.4.scenario.compromised.pdf)

这个场景聚焦于攻击者在利用了容器内运行的应用之后，可能获得的潜在向量。这可能通过程序化访问或 shell 访问机制，导致容器内的远程代码执行。

### 场景：[网络上的攻击者](https://github.com/cncf/financial-user-group/blob/master/projects/k8s-threat-model/AttackTrees/pdfs/Kubernetes%20Attack%20Trees%20v1.4.scenario.network.pdf)

这个场景聚焦于内部威胁。一个拥有 Kubernetes 集群网络访问权限的内部攻击者，很可能拥有许多用户权限，但并没有直接的集群访问权。不过，你可以通过恰当的 Kubernetes 配置与防火墙，快速缓解其中的大部分威胁。

[你可以从 Kubernetes 安全审计工作组了解更多](https://github.com/kubernetes/community/tree/master/wg-security-audit)，包括他们执行安全审计的发现，以及产出的威胁模型与白皮书等材料。他们聚焦于 Kubernetes 集群的不同部分，值得花时间读一读。

其它 Kubernetes 最佳实践与建议包括：

- 尽可能遵循最小权限原则运行 pod 与容器。
- 要求使用强认证与授权协议，以限制管理员和用户的访问权限（同时收窄攻击面）。
- 加密数据以确保机密性。
- 借助防火墙限制不必要的连通性。
- 通过网络隔离控制手段限制潜在的损害范围。
- 通过日志审计监控活动。
- 定期检查所有设置，并使用漏洞扫描识别潜在风险、应用安全补丁。
- 扫描 pod 与容器，检查配置错误与漏洞。

## 用 Policy-as-Code 加固你的 K8s 环境

防住攻击者利用攻击向量所需的大量最佳实践、配置和可维护性工作，让 Kubernetes 管理即使对经验丰富的老手也是一项艰巨任务。Magalix 提供了最大的可扩展 Policy-as-Code 库之一，用来简化并降低安全管理 K8s 的复杂度。

策略包括：

- 容器不应以 root 身份运行。
- 容器缺少 securityContext。
- RBAC 保护 cluster-admin 的 ClusterRoleBinding。
- 禁止对 verb 使用 RBAC 通配符。
- 服务不应使用 NodePort。
- 容器缺少 Liveness Probe。
- 容器应以只读方式挂载根文件系统。
- 容器不应共享 hostIPC。
- 容器不应使用 hostPort。
- 容器不应挂载 Docker socket。

借助 Magalix，你还可以用 policy-as-code 以程序化方式强制执行[安全](https://www.magalix.com/airtight-security-as-code)与[合规](https://www.magalix.com/usecases/continuous-compliance-assessment)标准。这种做法有助于提供以开发者为中心的体验，与云原生应用的持续部署流程互补。在这个场景下，集群内的自动化 operator 会持续监控仓库的变更。

使用 policy-as-code 时，你还可以制定一份集中式的 playbook，在整个软件开发生命周期中执行与强制实施。这种做法有助于在不牺牲安全的前提下加速创新。

当你按照上述建议构建云原生应用时，开发团队实质上把安全编织进了整个应用的肌理之中。这样一来，它就为安全地扩展打下基础，同时交付更好的用户体验。

想了解更多 Kubernetes 安全相关知识、以及如何利用 policy-as-code，[点击预约咨询](https://www.magalix.com/cs/?cta_guid=47280630-2176-4bb0-aead-854a8cee07b2&signature=AAH58kFUFQfsXjuDe0JOB2IPsv4fiJkNkQ&pageId=55305842471&placement_guid=e8a5dc76-d853-4197-8f4e-fdce1b052818&click=37c9da9b-6851-4b6e-97e0-91e81c7ad0b7&hsutk=e8f97116f4e5e83e91ea2ee223dfb291&canon=https%3A%2F%2Fwww.magalix.com%2Fblog%2Fkubernetes-main-attack-vectors-tree-an-explainer-guide&portal_id=3487587&redirect_url=APefjpH9AEGyosSrSXyucGxTY-FmNLXwcRNDnjrMQJqXIPIrJannIP7S1mUfPlPdeZE33Cq4oNR4TKG04isiQiPZKA7uAziiINfBVAQx2uj6PLKF8MkUi7-Iaw66ZwxlZZ4UjxxsW-9mRrWXh87G_dw80qNLbqe7WRZR5vTeWUDnXvaGabQXsXljsP4I9UgphlggOiZ0kjnzV_kDT0jtMgwdiwtE3fUGhDmWge2EiVV8cObncuKwbjM&__hstc=197029363.e8f97116f4e5e83e91ea2ee223dfb291.1635254327386.1635254327386.1637762716885.2&__hssc=197029363.1.1637762716885&__hsfp=4203599444&contentType=blog-post)。

---

## 总结

- **把攻击树当工具而不是读物**：三种用法各有明确价值——当自查清单找漏洞、当测试基线验证防御是否真的生效、当排障索引反查「出事后日志里该有什么」。
- **先划边界再谈防护**：这份攻击树只管 Kubernetes 自身，不含你叠加的应用、CI 流水线、镜像供应链。作者引 NSA 的说法提醒：内部威胁、恶意行为者、供应链风险都不在树的覆盖范围内，需要另做。
- **五条向量的优先级可以这样排**：service token 与 RBAC 是配置层面的问题，改配置就能收敛，性价比最高；网络端点依赖网络策略是否写全；DoS 在 1.14 之后有了更多手段但仍需配额与限流兜底；被攻破的容器只能靠纵深防御降低爆炸半径。
- **两类建模方法的取舍**：自下而上覆盖面完整、适合核对控制项有没有遗漏；场景式贴近现实、优先级清晰，但细节依赖前者。实际使用时通常先用场景式定优先级，再用自下而上查漏。
- **最容易踩的坑是「审计通过 = 安全」**：STRIDE 拆出来的树是威胁模型，它列出的是「可能被怎么打」，不等于「已经防住了」。必须配合实际测试（策略校验、漏洞扫描、日志审计）才能确认某项缓解真的生效。
- **注意文章立场**：后半段的 policy-as-code 工具与实践清单来自 Magalix 的推广内容，但清单里的十条具体策略（非 root、只读根文件系统、不共享 hostIPC、不挂载 Docker socket 等）本身是通用且可独立采纳的。
