# 如何拿下 Kubernetes 与云原生安全助理（KCSA）认证考试

> 原文标题：How to ace the Kubernetes and Cloud Native Security Associate (KCSA) exam
> 原文链接：https://www.cncf.io/blog/2024/10/14/how-to-ace-the-kubernetes-and-cloud-native-security-associate-kcsa-exam/
> 发布日期：2024-10-14

---

## 核心要点

- KCSA 是 **90 分钟、60 道多选题、及格线 75%** 的入门级（pre-professional）认证，由 PSI 在线监考，考试费 250 美元，促销期（黑五、KubeCon 前后）常有折扣。
- 六大考纲权重：云原生安全概览 14%、Kubernetes 集群组件安全 22%、安全基础 22%、威胁模型 16%、平台安全 16%、合规与安全框架 10%。
- 作者给出的难度排序是 **KCNA/CGOA/CKAD/PCA/KCSA/CKA/CKS**，KCSA 排在 CKA 与 CKS 之前，是通往 CKS 的合理跳板。
- 考务上最重要的一条：**提前 30 分钟进入 PSI 系统**做证件与房间检查；遇到拿不准的题先标记，因为后一题有时会藏着前一题的提示。
- 备考主力是 Kubernetes 官方安全文档与几个免费 GitHub 仓库，新考试没有成熟教程，Google 搜出来的题库/速成班多半是骗局。
- 交卷后 **24 小时**出成绩，作者本人是在已通过 CKS 之后才考的 KCSA。

## 导读

安全是过去五年 IT 领域最抢手的技能之一，但它和容器结合后的认证（CKS）门槛不低——如果你刚入门、熟悉容器基本操作、又偏爱厂商中立方案，KCSA 就是入口。这篇文章回答三个问题：这门考试适合谁、考什么、怎么准备。作者 Giorgi Keratishvili 已经通过 CKS，他把自己踩过的坑（包括当年没有任何教程可参考、只能碰到疑似卖题库的站点）和现在可用的免费/付费资源都列了出来。读完你能拿到一份可执行的备考清单，以及一节考纲的完整权重表。

---

## 引言

过去五年里，安全已经成为 IT 行业最抢手的技能之一。当它与同样热门的容器技能结合，就诞生了一个颇有分量的认证——**CKS**。但如果有人对这些都感兴趣，只是想要一个入门级认证，或者刚刚起步呢？假设这个人对容器运维和架构有基本理解，认同**厂商中立**（vendor-neutral）的方案，甚至已经拿到了 **KCNA** 认证——那么，朋友，你来对地方了。本文会探讨：这门认证适合谁、如何准备，以及考完之后你应当具备哪些知识。

## 谁应该考这门认证？

当人们在**认证**名称里看到“**安全**”二字，第一反应往往是：这一定很难，需要极高的专业水平才能学完并通过。别被这种想法劝退——深入细节之后你会发现，那些想象中很难的概念在现实中并没有那么难。这门认证的目标，是以**厂商中立**的方式，让考生掌握实施容器安全**最佳实践**的**基础知识**。

和其他认证相比，我不会说它最简单，但它仍属于 pre-professional（专业前）难度，是在挑战 CKS 之前检验自己知识水平的好方式。就我个人感受，难度顺序是这样的：**KCNA/CGOA/CKAD/PCA/KCSA/CKA/CKS**。需要提醒一点：我考 KCSA 时已经通过了 CKS，而且当时备考几乎没有教程或博客可参考，只有一些看起来就很像骗局的题库（dumps），千万别上当。下面我会列出目前所有能帮上忙的新课程与资料。

至于哪些人最该考：**SysAdmin / Dev / Ops / SRE / 管理者 / 平台工程师**，或者任何在生产环境上做事的人——懂一点安全基础永远是好事；还有就是想成为 **kubestronaut** 的同学 😉，这个我们下篇博客再聊。

## 考试形式与 PSI 监考注意事项

所以，我们准备好给集群里每个安全漏洞打补丁、把黑客从生产系统里赶出去、让攻击者难以攻破你的集群了？到这一步之前还有很长的路。首先得弄清楚：和 **CKAD**、**CKA**、**CKS** 相比，这是一门什么样的考试。这是 CNCF 采用多选题形式的一门考试，而与其他**多选题**考试相比，我认为它并不轻松。不过它仍被归为 pre-professional 级别，与 **KCNA/PCA/CGOA** 同级。

考试在线进行，监考方式与其他 Kubernetes 认证类似，由 PSI 承办。作为一个在 PSI 上考过 15 场以上考试的人，我可以说每次都是一段新旅程。**我强烈建议提前 30 分钟进入考场流程**，因为要先做证件预检，还要检查你所在的房间是否符合考试要求。请务必看这两份材料：[**考试规则**](https://docs.linuxfoundation.org/tc-docs/certification/lf-handbook2/exam-rules-and-policies) 和 [**PSI 门户使用指南**](https://docs.linuxfoundation.org/tc-docs/certification/lf-handbook2/taking-the-exam)。

你有 **90 分钟**回答 **60 道题**，一般来说时间够用，**及格线是 >75%**。要做好遇到刁钻题目的准备。我把其中几道题标记为待复查，也建议你这么做——因为有时你能在下一道题里发现提示或部分答案，这样就能回头参考这些被标记的题。价格方面，考试费是 **250 美元**，但**经常**能遇到**折扣**，比如**黑色星期五**促销，或者 KubeCon、Open Source Summit 等 CNCF 活动临近的档期。

## 学习路径

到这里我们已经清楚自己报名了什么，也准备好投入时间训练了，那该从哪里开始？考这门试之前，我对 Kubernetes 及其生态已有不错的经验，也考过 CKS，但在备考过程中我依然学到了很多。

初看这份清单可能显得过于简单，但我们必须先打好安全基础，才能理解 RBAC、Shared Responsibility Model、4C's 这类更高层的概念。

> 💡 **译注**：这里的 4C's 指 Cloud、Cluster、Container、Code 四层。之所以要"先基础后高层"，是因为这四层是**逐层假设外层已被保护**的——云层做不好，集群层的 RBAC 再严也没有意义；同理集群层被攻破后，容器与代码层的隔离也只是内部防线。理解这个假设关系，才能判断某个控制项到底在防谁。

#### 拆解考纲：领域与能力项

**云原生安全概览（Overview of Cloud Native Security）14%**

- 云原生安全的 4C's
- 云服务商与基础设施安全
- 控制项与框架
- 隔离技术
- 制品仓库与镜像安全
- 工作负载与应用代码安全

**Kubernetes 集群组件安全（Kubernetes Cluster Component Security）22%**

- API Server
- Controller Manager
- Scheduler
- Kubelet
- Container Runtime
- KubeProxy
- Pod
- Etcd
- 容器网络
- 客户端安全
- 存储

**Kubernetes 安全基础（Kubernetes Security Fundamentals）22%**

- Pod Security Standards
- Pod Security Admissions
- 认证（Authentication）
- 授权（Authorization）
- Secrets
- 隔离与分段
- 审计日志
- Network Policy

**Kubernetes 威胁模型（Kubernetes Threat Model）16%**

- Kubernetes 信任边界与数据流
- 持久化（Persistence）
- 拒绝服务（Denial of Service）
- 容器内的恶意代码执行与被攻陷应用
- 网络上的攻击者
- 敏感数据访问
- 权限提升（Privilege Escalation）

**平台安全（Platform Security）16%**

- 供应链安全
- 镜像仓库
- 可观测性
- Service Mesh
- PKI
- 连接性
- 准入控制

**合规与安全框架（Compliance and Security Frameworks）10%**

- 合规框架
- 威胁建模框架
- 供应链合规
- 自动化与工具

## 安全

Kubernetes 基于云原生架构，并参考了 [CNCF](https://cncf.io/) 关于云原生信息安全最佳实践的建议。想了解保护集群及其上运行的应用程序的更大背景，请阅读 [Cloud Native Security and Kubernetes](https://kubernetes.io/docs/concepts/security/cloud-native-security/)。

### 关键概念

- **Kubernetes 安全机制**：Kubernetes 提供了若干 API 与安全控制项，也提供了定义[策略](https://kubernetes.io/docs/concepts/security/#policies)的方式，这些都可以构成你信息安全管理的一部分。
- **控制平面保护**：任何 Kubernetes 集群最关键的安全机制之一，是[控制对 Kubernetes API 的访问](https://kubernetes.io/docs/concepts/security/controlling-access)。Kubernetes 要求你通过配置并使用 TLS，在控制平面内部以及控制平面与其客户端之间提供[传输中数据加密](https://kubernetes.io/docs/tasks/tls/managing-tls-in-a-cluster/)。你也可以为存储在 Kubernetes 控制平面内的数据启用[静态加密](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/)，这与为你自己的业务工作负载数据启用静态加密是两回事——后者同样值得做。
- **Secrets**：[Secret](https://kubernetes.io/docs/concepts/configuration/secret/) API 为需要保密的配置值提供基础保护。
- **工作负载保护**：落实 [Pod 安全标准](https://kubernetes.io/docs/concepts/security/pod-security-standards/)，确保 Pod 及其容器得到恰当的隔离。如果需要，还可以用 [RuntimeClasses](https://kubernetes.io/docs/concepts/containers/runtime-class) 定义自定义隔离。  
  [网络策略](https://kubernetes.io/docs/concepts/services-networking/network-policies/)让你控制 Pod 之间、以及 Pod 与集群外部网络之间的流量。
- **审计**：Kubernetes 的[审计日志](https://kubernetes.io/docs/tasks/debug/debug-cluster/audit/)提供一组与安全相关、按时间排序的记录，记载集群中动作的发生顺序。集群会审计用户、使用 Kubernetes API 的应用程序以及控制平面自身产生的活动。
- **策略**：你可以用 Kubernetes 原生机制定义安全策略，例如 [NetworkPolicy](https://kubernetes.io/docs/concepts/services-networking/network-policies/)（对网络包过滤的声明式控制）或 [ValidatingAdmissionPolicy](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/)（对通过 Kubernetes API 可做哪些变更的声明式限制）。此外，你也可以依赖 Kubernetes 周边生态提供的策略实现。Kubernetes 提供了扩展机制，让这些生态项目可以在源码审查、容器镜像审批、API 访问控制、网络等方面实现自己的策略控制。关于策略机制与 Kubernetes 的更多内容，请阅读 [Policies](https://kubernetes.io/docs/concepts/policy/)。

## 关键学习资料

你可以通过下面这些 GitHub 仓库自由探索并学习 KCSA 认证及相关主题，这些都是我用过的；当然，Kubernetes **官方文档**永远是我们最好的朋友。

- <https://github.com/iamaliyousefi/kcsa/blob/main/README.md>
- [edgarpf/prometheus-certified-associate](https://github.com/edgarpf/prometheus-certified-associate)
- <https://github.com/AdminTurnedDevOps/PearsonCourses/tree/main/KCSA-Crash-Course>
- <https://kubernetes.io/docs/tasks/administer-cluster/securing-a-cluster/>
- <https://www.aquasec.com/cloud-native-academy/kubernetes-101/kubernetes-complete-guide/>
- <https://kubernetes.io/docs/concepts/security/>
- <https://github.com/riquetta/KCSA/wiki#important-note>

如果你想要系统、全面的 KCSA 备考，可以考虑购买 **Michael Levan** 在 LinkedIn 和 Oreilly 上的付费课程。我一直在关注他的内容，确实很有用，也推荐；但**我强烈建议不要点开 Google 搜索结果里弹出的每一门课程——这是一门新考试，骗局非常多。**

- [Cert Prep: Kubernetes and Cloud Native Security Associate (KCSA)](https://www.linkedin.com/learning/cert-prep-kubernetes-and-cloud-native-security-associate-kcsa/secure-the-cloud-preparing-for-your-kcsa-certification)
- [Kubernetes and Cloud Security Associate (KCSA) Crash Course Oreilly](https://www.oreilly.com/live-events/kubernetes-and-cloud-security-associate-kcsa-crash-course/0636920090995/0636920090994/)

希望不久的将来能在 KodeKloud、Killer.sh 这类更大的平台上看到更多课程。

## 结语

这门考试在众多认证中并不简单。我会这样排序：**KCNA/CGOA/CKAD/PCA/KCSA/CKA/CKS**。考完 **24 小时**内你会收到评分，通过之后整体感觉还是相当不错的 🚀。希望本文有信息量、对你有用。

---

## 总结

- **定位**：KCSA 是 CNCF 多选题形式的入门级安全认证，考纲六块权重固定（14/22/22/16/16/10），核心是"厂商中立的容器安全最佳实践"，而不是动手排障。
- **难度与顺序**：作者把它排在 KCNA、CKAD 之后、CKA 与 CKS 之前；若目标就是 CKS，KCSA 是一块成本较低、范围明确的热身。
- **考务细节决定体验**：提前 30 分钟进 PSI 做证件与房间检查，90 分钟 60 题的节奏下不要死磕单题，标记后回看往往能在后文找到线索。
- **备考材料要甄别**：官方 kubernetes.io 安全文档加几个免费仓库足够打底；新考试缺乏成熟教程，凡是以"题库"为卖点的基本可以跳过。
- **一句话**：把 4C's 的假设关系、控制平面访问控制、Pod 安全标准与 Network Policy 吃透，75% 的及格线并不遥远。
