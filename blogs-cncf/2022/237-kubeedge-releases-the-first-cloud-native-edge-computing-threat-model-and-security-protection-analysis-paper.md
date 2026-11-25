# KubeEdge 发布业界首个云原生边缘计算威胁模型与安全防护分析白皮书

> 原文标题：KubeEdge releases the first Cloud Native Edge Computing Threat Model and Security Protection Analysis paper
> 原文链接：https://www.cncf.io/blog/2022/07/27/kubeedge-releases-the-first-cloud-native-edge-computing-threat-model-and-security-protection-analysis-paper/
> 发布日期：2022-07-27

---

## 核心要点

- KubeEdge 完成并公开了云原生边缘计算领域的第一份安全威胁模型分析，定位是给用户和厂商一份可对照的加固指南，而非又一份漏洞清单。
- 这份分析来自 KubeEdge 社区与 Ada Logics Ltd.、The Open Source Technology Improvement Fund（OSTIF）合作的一次完整安全审计，发现了若干安全问题。
- 问题已修复并回补到最新三个小版本：v1.11.1、v1.10.2、v1.9.4，安全公告挂在 kubeedge/kubeedge 的 security advisories 下。
- 威胁源被归为三类：外部恶意攻击者、内部攻击者（含无意误操作）、供应链攻击者；逐条按信任边界编号列入 5 个威胁面。
- 5 个威胁面分别是 CloudCore↔EdgeCore、HTTP server→EdgeCore（ServiceBus）、MQTT broker→EdgeCore（EventBus）、Edged→CRI 插件、MetaServer 的本地 HTTP 服务。
- 默认配置本身构成了主要防线：CloudCore↔EdgeCore 强制 TLS 1.2 双向认证、证书默认一年有效期；ServiceBus 与 MetaServer 默认关闭且只监听本地回环端口。

## 导读

边缘计算的安全讨论长期停留在「打补丁」层面，缺少一份说明「攻击者会从哪里进来、进来之后能走多远」的结构化文档，用户因此很难判断自己的部署该加固哪里。KubeEdge 这次联合第三方审计机构给出了这套威胁模型：以信任边界为主线，把架构拆成 5 个可枚举的威胁面，每个面给出影响、社区已有的缓解措施和面向用户的加固建议，最后落到 11 条可执行的 Recommendation。读完你能拿到一套自查清单——尤其是「哪些组件默认关闭、该不该打开」这个最容易被忽略的判断依据。

---

云原生边缘计算的安全一直是许多用户关心的问题。由于此前没有安全威胁模型，用户很难对自己的边缘系统做有效的安全加固。今天，我们很高兴地宣布，我们已完成 KubeEdge 的安全威胁模型分析，旨在为用户和厂商提供指导——这是业界首个云原生边缘计算项目的威胁模型。文中给出了基于 KubeEdge 项目的云原生边缘计算业务流程详细分析以及安全加固建议。

## 背景

作为首个云原生边缘计算社区，KubeEdge 提供边云协同（Edge-Cloud synergy）方案，已被交通、能源、互联网、CDN、制造、智慧园区等行业广泛采用。随着 KubeEdge 部署规模扩大，对云原生边缘计算的安全性提出了更高要求。

随着越来越多用户在生产环境中使用 KubeEdge，KubeEdge 社区把安全放在优先位置。社区高度重视安全，成立了 [Sig Security](https://github.com/kubeedge/community/tree/master/sig-security) 与 Security Team，负责 KubeEdge 系统安全设计并快速响应安全漏洞。为了开展更全面的安全评估，KubeEdge 社区与 Ada Logics Ltd.、The Open Source Technology Improvement Fund 合作，对 KubeEdge 进行了一次整体性安全审计，并产出了包含安全威胁模型与相关安全问题的报告。特别感谢 [Ada Logics](https://adalogics.com/) 的专家 Adam Korczynski 和 David Korczynski 对 KubeEdge 做出的专业而全面的评估，这为 KubeEdge 的安全设计提供了重要洞见。也感谢 OSTIF 的 Amir Montazery、Derek Zimmer 以及云原生计算基金会（CNCF）对本次合作的帮助。

按照 [kubeedge 安全策略](https://github.com/kubeedge/kubeedge/security/policy)，KubeEdge 维护者已修复发现的安全问题，并回补到最新三个小版本（v1.11.1、v1.10.2 和 v1.9.4）。安全公告已发布在[这里](https://github.com/kubeedge/kubeedge/security/advisories)。

本文将分析 KubeEdge 的威胁模型，并给出对应的缓解措施。

## 目标读者

以下人群会从理解 KubeEdge 使用中固有的部分风险和可能的缓解措施中获益：

- KubeEdge 的贡献者。一份通用的威胁模型对正在开发 KubeEdge 的人有用，可以看看需要考虑哪些问题。
- 部署 KubeEdge 的组织。如果在集群中使用 KubeEdge，了解常见攻击手法与可能的弱点会很有帮助，可以据此复查自己的配置。
- 安全评估人员，负责评估使用 KubeEdge 的现有及新部署的 Kubernetes 集群的安全性。
- 需要理解 KubeEdge 的更新与针对它的攻击、以便在未来主动规避的开发者。

## KubeEdge 威胁模型与缓解措施

根据 KubeEdge 安全审计报告，威胁行为者分为：

- 外部恶意攻击者，指从外部访问 KubeEdge 的攻击者。
- 内部攻击者，包括无意中引发问题的内部人员。
- 供应链攻击者，指破坏 KubeEdge 软件供应链组件的攻击者。

下面各节基于 ASTRIDE 低层威胁建模方法与 KubeEdge 安全审计报告，对 KubeEdge 进行整体系统安全分析，目的是帮助开发者或用户理解系统中潜在的安全威胁。内容包括 KubeEdge 社区当前已有的对应缓解措施清单，以及面向用户和开发者的安全加固建议。

下图按信任边界把 KubeEdge 的 5 个威胁面自上而下排开：

{{< figure src="/images/posts/cncf/237-kubeedge-releases-the-first-cloud-native-edge-computing-threat-model-and-security-protection-analysis-paper/01-trust-boundaries.svg"
    caption="信任自下向上流动：每跨过一个边界权限就升一级，因此越靠下的组件越必须被隔离——这正是 5 个威胁面按「外来者能接触到什么」排序的依据。" >}}

### 外部恶意攻击者的攻击面

我们借助 KubeEdge 架构图构造外部恶意攻击者的攻击面，如下图所示：

如上图所示，当信任关系由低向高流动时，存在信任边界，在图中以序号标出。下文将详细分析 KubeEdge 系统架构中的信任边界，并给出 KubeEdge 社区当前已有的对应缓解措施清单与安全加固建议。

#### 威胁 ID 1：CloudCore 与 EdgeCore 的连接

**描述**

EdgeCore 在整个系统中处于单独一层权限级：控制了 EdgeCore 的攻击者不应能通过操纵 CloudCore 来影响其他边缘节点。在这个意义上，信任关系由低向高流动——EdgeCore 对 KubeEdge 的权限低于 CloudCore，而 CloudCore 应被视为 KubeEdge 生态中最高级别的信任（参考安全审计报告 `KubeEdge attack surface enumeration` 一节）。

**影响**

攻击者恶意篡改 CloudCore 与 EdgeCore 之间的流量报文，造成欺骗（spoofing）与篡改（tampering）威胁。

**缓解措施**

- CloudCore 与 EdgeCore 服务之间的流量默认使用 TLS 1.2 加密，加密算法套件为 `TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256`。白名单中只支持该算法，以防止客户端使用非安全算法发起连接而带来安全风险。
- CloudCore 与 EdgeCore 服务之间的连接要求双向认证（mutual authentication），确保只有通过认证的端点才能相互通信。
- 用于双向认证的证书可被适当校验，证书默认有效期为一年。证书过期后即失效，防止证书被攻击者利用。基于 KubeEdge 现有的证书轮转机制，用户可以实现过期证书的自动替换，保证业务连续性。

**建议**

- 建议 ID 1 —— 使用安全长度的私钥加密
- 建议 ID 2 —— 使用来自可信来源的 CA 证书

#### 威胁 ID 2：HTTP server 与 EdgeCore 的连接

**描述**

EdgeCore 中的 HTTP server 在系统本地暴露 EdgeCore，而本地系统上的应用对整个 KubeEdge 集群并没有很高的权限。在这种语境下，EdgeCore 应被保护起来，以防本地系统试图破坏 KubeEdge。在这个意义上，信任关系由低向高流动——本地应用对 KubeEdge 生态的权限低于 EdgeCore（参考安全审计报告 `KubeEdge attack surface enumeration` 一节）。

**影响**

ServiceBus 组件接收的数据往往不受控制面控制，攻击者可以对 ServiceBus 组件发起恶意报文攻击，导致通信过程中存在欺骗与篡改风险。ServiceBus 异常只在单个边缘节点上造成服务失败，不会使整个 KubeEdge 系统崩溃。

**缓解措施**

- ServiceBus 组件只监听本地主机端口，服务范围已被限制，只允许本地进程访问。该组件的安全性通过限制本地用户的访问权限来保证。
- 存在审计日志，在服务器接收到客户端连接请求时记录连接访问，使管理员能及时发现攻击发生，并停止 ServiceBus 服务以阻止攻击继续。
- 遵循默认安全（default security）原则，ServiceBus 服务默认关闭。我们也在用户指南中提醒用户启用 ServiceBus 服务的风险。

**建议**

- 建议 ID 3 —— 严格限制边缘节点的访问权限
- 建议 ID 4 —— 严格限制应用部署权限
- 建议 ID 5 —— 严格校验应用镜像的有效性

#### 威胁 ID 3：MQTT broker 与 EdgeCore 的连接

**描述**

设备（Devices）可以通过 MQTT broker 抵达 EdgeCore。这里存在一个信任边界：设备本身不应能对整体 KubeEdge 系统造成负面影响。例如，若攻击者控制了一台设备，整体系统应能抵御来自该设备的可能攻击。在这个意义上，信任关系由低向高流动——设备对 KubeEdge 系统的权限低于 EdgeCore（参考安全审计报告 `KubeEdge attack surface enumeration` 一节）。

**影响**

EdgeCore 组件接收的数据往往不受控制面控制，攻击者可以对 EdgeCore 组件发起恶意报文攻击，导致通信过程中存在欺骗与篡改风险。EdgeCore 异常只在单个边缘节点上造成服务失败，不会使整个 KubeEdge 系统崩溃。

**缓解措施**

- MQTT broker 只监听本地主机端口，服务范围已被限制，只允许本地进程访问。该组件的安全性通过限制本地用户的访问权限来保证。EventBus 组件也可以作为客户端连接外部的第三方 MQTT broker；如果用户使用第三方 MQTT broker，请参考对应第三方 MQTT broker 服务商的安全文档获取详细缓解措施。
- EventBus 只处理 MQTT broker 中的特定 topic，用户无法通过该通道用恶意 topic 访问 EdgeCore。

**建议**

- 建议 ID 3 —— 严格限制边缘节点的访问权限
- 建议 ID 4 —— 严格限制应用部署权限
- 建议 ID 5 —— 严格校验应用镜像的有效性
- 建议 ID 6 —— 严格限制边缘设备的接入

#### 威胁 ID 4：Edged 管理与监控 K8s 资源

**描述**

Edged 负责 Pod 的运行。这些 Pod 里的容器对 KubeEdge 系统的权限较低，因此权限由低向高流动。控制了容器中某些组件的攻击者，不应能在 KubeEdge 系统中获得更大的立足点（参考安全审计报告 `KubeEdge attack surface enumeration` 一节）。

**影响**

如果 Edged 访问的 CRI 插件被攻击者恶意伪造，则存在 CRI 插件的欺骗与篡改威胁，导致本地服务异常。

**缓解措施**

- Edged 只在本地访问 CRI 插件的可信路径（通常以 Unix domain socket 文件描述符形式提供），访问路径由管理员配置，文件描述符被最小化权限，以避免被攻击者恶意替换。

**建议**

- 建议 ID 3 —— 严格限制边缘节点的访问权限
- 建议 ID 7 —— 严格审查边缘节点上 CRI 插件的配置

#### 威胁 ID 5：MetaServer 在边缘节点提供 HTTP 服务

**描述**

MetaServer 启动一个 HTTP server，作为面向 Kubernetes operator 的边缘 api-server。它是 KubeEdge 架构中信任度很高的一块，因此容易引起那些想控制与 MetaServer 通信的 operator 的攻击者注意（参考安全审计报告 `KubeEdge attack surface enumeration` 一节）。

**影响**

MetaServer 组件接收的数据往往不受控制面控制，攻击者可以对 MetaServer 组件发起恶意报文攻击，导致通信过程中存在欺骗与篡改风险。MetaServer 异常只在单个边缘节点上造成服务失败，不会使整个 KubeEdge 系统崩溃。

**缓解措施**

- MetaServer 组件只监听本地主机端口，服务范围已被限制，只允许本地进程访问。该组件的安全性通过限制本地用户的访问权限来保证。
- 遵循默认安全原则，MetaServer 组件默认关闭。我们也在用户指南中提醒用户 MetaServer 服务的风险。

**建议**

- 建议 ID 3 —— 严格限制边缘节点的访问权限
- 建议 ID 4 —— 严格限制应用部署权限
- 建议 ID 5 —— 严格校验应用镜像的有效性

### 内部恶意攻击者的攻击面

来自内部恶意攻击者的可能风险，包括管理员或运维人员误将恶意 Deployment 部署进集群、执行高风险配置等无意造成的问题。

**缓解措施**

- KubeEdge 社区已提供详细的[各组件功能说明](https://kubeedge.io/en/docs)，指导系统管理员或运维人员正确操作，减少因误操作或错误配置带来的安全风险。由于 KubeEdge 持续迭代，该文档也会持续更新与完善。

**建议**

- 建议 ID 3 —— 严格限制边缘节点的访问权限
- 建议 ID 4 —— 严格限制应用部署权限
- 建议 ID 8 —— 严格划分系统中各角色的权限
- 建议 ID 9 —— 及时跟进并更新 KubeEdge 版本

### 供应链攻击者的攻击面

供应链攻击是始终存在的威胁，它利用薄弱环节干扰软件。攻击可能发生在典型软件供应链的每个环节，这给参与复杂关键系统的每个人带来额外负担。

**缓解措施**

- KubeEdge 是 Supply chain Levels for Software Artifacts（SLSA）的最早采用者之一，并与 Ada Logics 合作达成了合规。SLSA 是一个安全框架，是一份标准与控制措施的检查清单，用于防止篡改、提升完整性、保障项目中的软件包与基础设施安全。关于 SLSA 的细节，请参考 <https://slsa.dev/spec/v0.1/#supply-chain-threats>。
- KubeEdge 仓库的 CI/CD 流水线中已启用具备第三方依赖库检查能力的 dependabot。第三方依赖库会被及时发现，并在 KubeEdge 版本中更新，以降低被攻击的风险。
- KubeEdge 社区已建立完整的漏洞处理策略，涵盖漏洞报告、处理、披露和发布的完整流程，以及时修复安全漏洞。详细的漏洞处理与披露策略见此处。
- KubeEdge 通过 GitHub 开发，发布版本在自动构建服务中构建。这为项目达成 SLSA 合规打下了很好的基础。KubeEdge 社区将在此基础上继续追求更高等级的合规。

**建议**

- 建议 ID 10 —— 严格按社区发布的校验文件校验二进制文件
- 建议 ID 11 —— 在你的项目中达成 SLSA 合规

### 建议清单

#### 建议 ID 1 —— 使用安全长度的私钥加密

**描述**

建议用户生成至少 2048 位的私钥，在本地加密存储私钥，并将私钥文件设置为对属主只读的最小访问权限。

#### 建议 ID 2 —— 使用来自可信来源的 CA 证书

**描述**

建议证书由双方互信的证书颁发机构（CA）签发。

#### 建议 ID 3 —— 严格限制边缘节点的用户登录权限

严格限制边缘节点的本地权限，限制外部用户的登录权限，减少不必要的授权。

#### 建议 ID 4 —— 严格限制应用部署权限

**描述**

严格限制边缘节点应用部署的权限。只有系统服务和管理员才被授权部署特权容器。

#### 建议 ID 5 —— 严格校验应用镜像的有效性

**描述**

在边缘节点部署应用时严格校验应用镜像的有效性，防止恶意应用被部署。

#### 建议 ID 6 —— 严格限制边缘设备的接入

**描述**

严格审查接入边缘节点的设备，避免不必要的设备接入。

#### 建议 ID 7 —— 严格审查边缘节点上 CRI 插件的配置

**描述**

严格审查 CRI 插件的配置，使用官方推荐的插件配置。

#### 建议 ID 8 —— 严格划分系统中各角色的权限

**描述**

严格划分系统中各角色的权限，通过 RBAC、OPA 等手段实现对系统角色权限的细粒度控制。

#### 建议 ID 9 —— 及时跟进并更新 KubeEdge 版本

**描述**

漏洞修复会合入最新 3 个小版本，建议用户关注社区的[安全公告](https://github.com/kubeedge/kubeedge/security/advisories)获取漏洞披露信息，并及时跟进更新 KubeEdge 版本。

#### 建议 ID 10 —— 严格按社区发布的校验文件校验二进制文件

**描述**

在取用社区发布的二进制文件之前，用户应严格用校验文件（文件格式：`checksum_{二进制文件名}.txt`）校验二进制文件。发布包地址在[这里](https://github.com/kubeedge/kubeedge/releases)。

#### 建议 ID 11 —— 在你的项目中达成 SLSA 合规

**描述**

在从源码构建的过程中，用户或厂商应参照 SLSA 提升完整性，保障项目、业务或企业中软件包与基础设施的安全。

> 💡 **译注**：威胁模型的价值不在「列出攻击」，而在**给信任边界编号**。文中的 5 个威胁面不是按组件重要性排的，而是按「外来者从哪个方向能接触到它」排的：ID 1 是跨网络的边云隧道，ID 2/3/4/5 都发生在单台边缘节点内部。这解释了一个容易被误读的地方——文中反复说「只影响单个边缘节点」，那不是免责声明，而是告诉你攻击者的收益上限：一旦某个本地服务成为突破口，攻击者就能从「控制一台设备」升级为「在节点上执行任意代码」。所以默认关闭 ServiceBus 和 MetaServer 不是保守，而是把攻击面的默认面积压到零。

## 附录

### 重要链接

- [安全策略](https://github.com/kubeedge/kubeedge/security/policy)
- [安全审计报告](https://github.com/kubeedge/community/tree/master/sig-security/sig-security-audit/KubeEdge-security-audit-2022.pdf)
- [安全公告](https://github.com/kubeedge/kubeedge/security/advisories)
- [KubeEdge 威胁模型与安全防护分析](https://github.com/kubeedge/community/tree/master/sig-security/sig-security-audit/KubeEdge-threat-model-and-security-protection-analysis.md)（即本文档）
- [用户指南](https://kubeedge.io/en/docs/)
- [SLSA 介绍](https://slsa.dev/spec/v0.1/#supply-chain-threats)
- [KubeEdge 发布页](https://github.com/kubeedge/kubeedge/releases)

## 总结

- **先有威胁模型，才谈得上加固**：没有边界划分时，「加强安全」只能变成堆配置；有了 5 个编号威胁面，每一处加固都能对应到具体的一条越权路径。
- **默认关闭是最便宜的一层防御**：ServiceBus、MetaServer 默认不启用且只监听本地回环，这意味着绝大多数部署根本不需要为它们的风险付出成本——除非你真的需要那个能力。
- **边云通道的三项硬指标**：TLS 1.2、双向认证、证书一年有效期加自动轮转。缺任何一项，前面那些本地隔离都白做，因为攻击者可以从中枢一次性推到所有节点。
- **版本是安全边界**：修复只回补最新 3 个小版本（v1.11.1 / v1.10.2 / v1.9.4），意味着落后超过 3 个版本的集群拿不到补丁，这条比任何配置建议都更该先落实。
- **供应链这部分是最容易被低估的**：SLSA + dependabot + 完整漏洞处理流程，三者缺一，攻击者可以绕过你所有的运行时加固，直接在构建环节植入。
- **一句话**：这份文档真正给用户的东西，是一张「我该关掉什么、我该升级到什么版本」的清单，而不是一堆抽象的安全口号。
