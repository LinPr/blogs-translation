# KubeCon + CloudNativeCon Europe 2026 同场活动深度解读：KeycloakCon

> 原文标题：KubeCon + CloudNativeCon Europe 2026 Co-located Event Deep Dive: KeycloakCon
> 原文链接：https://www.cncf.io/blog/2026/03/06/kubecon-cloudnativecon-europe-2026-co-located-event-deep-dive-keycloakcon/
> 发布日期：2026-03-06
> 原文作者：Alexander Schwartz、Yoshiyuki Tabata（KeycloakCon 联合主席）

---

## 核心要点

- KeycloakCon Europe 是 KubeCon + CloudNativeCon Europe 2026 的**半天、单轨**同场活动，从基础概念与项目更新推进到生产案例与前瞻话题。
- 定位的核心转变：身份与访问管理（IAM）已经是**基础设施**，不再是应用层的一个功能。
- 三个新压力源：多集群平台、agent 驱动的系统、可验证身份模型——它们共同把传统 IAM 方法逼到边界。
- 议程覆盖 workload identity、agent 间交互、可验证凭证，包括 MCP 授权、SPIFFE 弥合人与工作负载身份、以及 Keycloak 与 EUDI-Wallet 的对接。
- 单轨形式换来的是一整天的共同上下文：不分裂、可深入，既能讲基础也能讨论大规模身份架构。
- 前提知识只是 Kubernetes、云原生架构、OAuth 2.0 / OpenID Connect 的基本熟悉度，不设高门槛。

## 导读

当架构开始横跨多个集群、多个服务和多个信任域时，身份就不再是「登录页后面那套东西」，而变成了所有服务都必须依赖的基础设施——它一旦出错，故障面是全站而不是单个应用。与此同时，多集群平台、agent 系统和可验证身份这些新模式正在给传统 IAM 施加新的压力：非人类主体的数量开始超过人类用户。这篇文章是 KeycloakCon Europe 2026 的议程导读，讲清了这场活动想解决什么问题、适合谁听、今年新增了什么、以及参会前该做什么准备。

---

随着云原生架构横跨越来越多的集群、服务和信任域，身份与访问管理已经成为基础性基础设施，而不再是应用层的关注点。与此同时，多集群平台、基于 agent 的系统、可验证身份模型等新兴模式，正在给传统 IAM 方法施加新的压力。KeycloakCon Europe 2026 提供了一个聚焦的场所，用来探讨开放、云原生的身份解决方案如何在实践中演进以应对这些挑战。

这场同场活动正是为回应当代分布式系统中 IAM 职责范围的扩张而设立，把实践者、维护者和行业领袖聚在一起处理真实世界的难题。随着工作负载越来越多地横跨集群、信任域，以及由新兴协议带来的全新交互模型，社区需要一个专门的空间来分享模式、踩过的坑和进展。

## **谁最适合参加这场活动？**

在生产环境中运行云原生工作负载的平台工程师、安全工程师和实践者收获最大。议程中既有 `Airgap-native Identity Management` 这类进阶议题，也有 `The Keycloak-Token-Configuration Mistake and How To Avoid It` 这类务实分享，对不同的经验层级都有价值。

开源贡献者和维护者同样能找到交流想法、对齐未来方向的机会。已经在做 Kubernetes 或分布式系统、并希望加深对认证、授权和身份模式理解的参会者，能拿到可以立刻用上的实操洞见。

## **今年有什么新的、不同的？**

KeycloakCon Europe 把身份、认证和授权当作云原生的核心构建块来深入讨论，而不是把它们当作辅助功能。议程探索了 workload identity、agent 与 agent 之间的交互、可验证凭证等新兴领域，具体议题包括 `Model Context Protocol (MCP) Authorization for Enterprise Use Case`、`Bridging the Gap Between Human and Workload Identity with SPIFFE`，以及 `Keycloak and EUDI-Wallet: A Match Made in Heaven`。

活动依然立足于务实、以落地为导向的内容，包含 `Securing Multi-Tenant SaaS Platforms With Keycloak` 这样的真实案例研究。单轨形式确保了共同的体验，在不分裂的前提下做出深度，既支撑基础学习，也容纳进阶的架构讨论。

> 💡 **译注**：单轨（single-track）在技术会议里是一个明确的设计取舍：它放弃了并行分轨带来的「内容总量」，换取了「所有人共享同一段上下文」。对身份这类强关联的主题尤其划算——上午讲 OAuth 2.0 基础，下午讲 MCP 授权，如果听众分流到不同房间，下午的场次就得重新铺垫一遍前提，而单轨不需要。

## **这一天会是什么样？**

KeycloakCon Europe 是 KubeCon + CloudNativeCon Europe 2026 的一部分，为期半天、单轨。议程由一系列演讲构成，从基础概念和项目更新，逐步推进到生产案例和前瞻话题，例如 workload identity、数字身份钱包（digital identity wallet）以及基于 agent 的交互。

演讲者包括维护者、行业领袖和实践者。这样的结构让参会者能在一天之内逐步建立起上下文，同时在聚焦的环境中留出对话与社区交流的空间。

## **参会前需要做功课吗？**

对 Kubernetes、云原生架构，以及 OAuth 2.0 或 OpenID Connect 这类基础认证概念有一般性了解会有帮助。不过，活动本身也设计成能容纳不同经验水平的参会者。

无论你是在打 IAM 的基础，还是在探索进阶的大规模身份架构，这些演讲都提供了实例和清晰的解释，把理论与实践连接起来。

## **找到你的社区！**

KeycloakCon Europe 为围绕云原生身份与访问管理的开放讨论、协作和知识交换提供了一个专属空间。通过把用户和维护者聚在一起，它帮助把真实世界的需求与开源开发对齐，并鼓励长期的社区贡献。

身份、认证和授权是分布式系统中的基础安全原语。随着 AI 驱动和基于 agent 的工作负载越来越普遍，身份模型必须演进以支持非人类主体和自主交互。这场活动把这些新兴挑战与务实的、社区驱动的解决方案连接起来，强化协作，并塑造 Keycloak 开源社区的未来。

[别忘了注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/) KubeCon + CloudNativeCon Europe 2026。

---

## 总结

- **定位**：半天、单轨，讲的是「身份作为基础设施」，而不是「Keycloak 的新功能清单」。
- **适合谁**：在生产环境跑云原生负载的平台与安全工程师；既有 airgap 这类硬核场景，也有 token 配置这类日常踩坑。
- **今年的重心明显偏向非人类主体**：MCP 授权、agent 间交互、SPIFFE 弥合人与工作负载身份——这三条合起来说明 IAM 的服务对象正在从「人」扩展到「进程与 agent」。
- **单轨是刻意选择**：牺牲内容广度换共同上下文，对这个主题的收益大于损失。
- **参会门槛低、上限高**：了解 OAuth 2.0 / OpenID Connect 即可入场，但议程留出了讨论大规模身份架构的空间。
- **一句话**：如果你的平台正在跨集群、跨信任域扩展，身份设计就不再是可延后的应用层细节。
