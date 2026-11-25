# Kubestronaut in Orbit：Sofonias Mengistu

> 原文标题：Kubestronaut in Orbit: Sofonias Mengistu
> 原文链接：https://www.cncf.io/blog/2024/12/31/kubestronaut-in-orbit-sofonias-mengistu/
> 发布日期：2024-12-31

---

## 核心要点

- Sofonias Mengistu 是埃塞俄比亚亚的斯亚贝巴 Gebeya.INC 的 DevOps 工程师，14 年 IT 经验，其中 5 年专注云原生。
- 他的起点是网络方向，2018 年从 AWS 实验环境开始接触云，2021 年经朋友推荐才转向 Kubernetes。
- 第一个 Kubernetes 项目是用 `eksctl` 在 EKS 上搭基础设施并部署一个投票应用，这是他最有价值的动手经历。
- 日常使用的 CNCF 项目包括 Kubernetes、ArgoCD、Flux、Prometheus、CRI-O、CoreDNS、Istio、OpenTelemetry、PostgreSQL、Kyverno。
- 他的备考路径是 KCNA → CKA → CKAD → CKS → KCSA，且要求自己在 Killer.sh 上至少拿到 85 分再去考试。
- 他明确表示 Kubernetes 没有捷径，方法就是把 KodeKloud 的任务全部做完，再靠 LinkedIn 向已通过的人提问。

## 导读

这是 CNCF「Kubestronaut in Orbit」人物访谈系列的一期，受访者是来自埃塞俄比亚的 Sofonias Mengistu。访谈从「你什么时候开始接触 Kubernetes」问起，聊到他从网络工程师转型 DevOps 的路径、第一个 EKS 项目的具体做法，以及他每天真正在用的十个 CNCF 项目。文章主体是他按「入门 / 进阶 / 高级」三档给出的认证备考路线，每一档都点名了具体课程、练习平台和分数门槛。对正在规划 KCNA 到 KCSA 这条路的人，这份带具体资源名的清单比官方大纲更好用。

---

## 认识 Sofonias

本周的 Kubestronaut in Orbit 是 Sofonias Mengistu，他是 Gebeya.INC 的 DevOps 工程师，工作地点在埃塞俄比亚的亚的斯亚贝巴。他拥有 14 年 IT 从业经验——其中 5 年专注云原生技术——主导过许多围绕 Kubernetes 环境的落地、管理与安全加固的项目。他的职业生涯始于网络方向，但对 DevOps 的热情促使他转型，从而更深入地进入云原生生态。Sofonias 也是 CNCF 社区的活跃贡献者，经常参加项目 meetup 和网络研讨会，与同行分享知识、开展协作。

如果你想成为像 Sofonias 一样的 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面了解详情。

> 💡 **译注**：Kubestronaut 是 CNCF 的称号，要求持有效期内全部 5 张 Kubernetes 相关认证（KCNA、CKAD、CKA、CKS、KCSA）；「in Orbit」是这个访谈子系列的名字。系列之所以一篇篇采访具体的人，是因为认证路线图本身只画了「要考什么」，而「按什么顺序考、每步用哪个平台练、练到什么程度」这类信息只能从考过的人嘴里问出来——这正是本文主体部分的价值所在。

### 你是什么时候开始接触 Kubernetes / 云原生的？第一个项目是什么？

我的云与云原生之旅始于 2018 年，当时在实验环境里把 AWS 当作第一个平台，主要目的是学习。早期我专注部署静态应用，很快又深入 Docker 容器化和用 GitHub 做版本控制。2021 年，一位朋友向我推荐了 Kubernetes，我接手了第一个项目：搭建基础设施，并用 `eksctl` 在 EKS 上部署一个投票应用——这是一次非常有价值的动手学习经历。此后我完成了 KodeKloud 的 Engineer 课程，一直做到 DevOps Architect 级别，在其中通过真实的 DevOps 任务积累了经验。

### 你今天主要参与或使用哪些 CNCF 项目？职业生涯里最喜欢哪些？

我有机会接触到多个关键 CNCF 项目，起点是 Kubernetes。其他用过的还包括 ArgoCD、Flux、Prometheus、CRI-O、CoreDNS、Istio、OpenTelemetry、PostgreSQL 和 Kyverno。这只是我经历的一个切面，职业生涯中我探索过各种各样的 CNCF 项目。

### 这些认证或 CNCF 对你的职业生涯有什么帮助？

CNCF 认证对我的职业成长起到了关键作用。它们验证了我的技能，打开了新的机会之门，也帮我在竞争激烈的就业市场里脱颖而出。在很短时间内，正因为这些认证，我拿到了多个高级职位，并在项目中做出了实质性贡献。

### 对于想上手 k8s 的人，你有什么书 / 网站 / 课程推荐？

对初学者来说，YouTube 上的 [Tech with Nana](https://www.youtube.com/c/techworldwithnana) 是极好的资源，之后你应当尽快去看 Mumshad Mannambeth 的 8 分钟视频（他在 Udemy 上还有 [CNCF 官方认可的内容](https://www.udemy.com/user/mumshad-mannambeth/)）。针对 [Kubernetes and Cloud Native Associate（KCNA）](https://www.cncf.io/training/certification/kcna/) 认证，KodeKloud 是最好的起步平台。我入行那会儿还没有 KCNA，所以是从 KodeKloud 上的 CKA 开始的；但现在学生应该先用 KCNA 打牢 Kubernetes 基础。强烈推荐 KodeKloud 或 Udemy 的课程（看看 [CNCF 认可内容](https://business.udemy.com/cncf-endorsed-content/)，尤其是 Mohamed 的「Kubernetes from Scratch」）以及 KodeKloud 的 PDF 资料。

对中级学习者，重点是 [Certified Kubernetes Administrator（CKA）](https://www.cncf.io/training/certification/cka/) 认证，跟着 KodeKloud 把所有任务做完。之后到 [Killer.sh](http://killer.sh) 上练习，并研读与 Kubernetes 相关的书籍。你还应该看看 Tech with Nana 在 YouTube 上那个 3.5 小时的课程，获取更多洞见。请确保在 Killer.sh 上至少拿到 85 分，这样才算为考试做好充分准备。CKA 之后，继续攻 [Certified Kubernetes Application Developer（CKAD）](https://www.cncf.io/training/certification/ckad/)，用 KodeKloud 和 Killer.sh 练习。此外，多逛逛 GitHub 上的内容，跟着 YouTube 做 DevOps 项目来积累实战经验。需要项目建议的话，随时可以在 LinkedIn 上找我。

对高级学习者，下一步是 [Certified Kubernetes Security Specialist（CKS）](https://www.cncf.io/training/certification/cks/)，你可以用 Killer.sh 在 YouTube 上的免费资源、KodeKloud，以及 Venkata Ramana Gali 的 GVR 系列视频。这些都是准备 CKS 的优质材料。CKS 要求更深入的知识，这也是它被归为高级的原因。

最后，目标可以放在 [Kubernetes and Cloud Security Associate（KCSA）](https://www.cncf.io/training/certification/kcsa/) 认证上，用准备 CKS 时那套材料，两周就能拿下。

> 💡 **译注**：这里「Killer.sh 上先拿 85 分再去考试」值得单独说一句。Killer.sh 是 CKA/CKAD/CKS 官方配套的模拟考试环境，它的题目难度普遍高于真实考试，而且环境里有真实的集群可以随意折腾。用 85 分作为门槛，本质上是给自己留出「考试当天紧张 + 环境不熟」的缓冲——真实考试时间只有 2 小时，操作失误的代价比不会做更高。

### 你空闲时间都做什么？

空闲时间我主要用来研究各种工具，重点是在 Azure、AWS 或 GCP 上部署实验性应用。除技术之外，我也喜欢通过运动保持活力——骑行、拳击和游泳是我经常参与、最喜欢的项目。

### 对刚开始 Kubernetes 认证之旅的人，你有什么建议或技巧？

说实话，我没有什么秘密技巧。我主要用 LinkedIn 做社交和职业发展：经常联系那些已经通过我心仪认证的人，向他们请教考试内容之外的各种问题。我的目标不只是收集信息，也是寻找潜在的工作机会或合作可能。记住，在 Kubernetes 这条路上没有捷径，它需要投入、努力，以及使用可靠的资料。

### 如今云原生生态远不止 Kubernetes，你打算考其他 CNCF 云原生认证吗？

当然！我对 [Prometheus Certified Associate（PCA）](https://www.cncf.io/training/certification/pca/)、[Linux Foundation Certified System Administrator（LFCS）](https://training.linuxfoundation.org/certification/linux-foundation-certified-sysadmin-lfcs/) 和 [GitOps Certified Associate（CGOA）](https://www.cncf.io/training/certification/cgoa/) 都感兴趣，最后但同样重要的是 [FinOps 认证](https://training.linuxfoundation.org/?s=finops)。

---

## 总结

- **转型是有台阶的**：网络工程 → AWS 实验环境 → Docker/GitHub → 2021 年 Kubernetes，每一步都先有平台再上项目，而不是先考证再补技能。
- **第一项目选得对**：用 `eksctl` 在 EKS 上部署投票应用，把「集群创建 + 工作负载部署」这条最短链路走通，比一上来就搭多集群生产环境更适合入门。
- **认证顺序有讲究**：KCNA 打基础 → CKA 练运维 → CKAD 补开发视角 → CKS 攻安全 → KCSA 收口，每档之间不要跳级，CKS 尤其需要 CKA 的肌肉记忆。
- **资源清单具体可用**：Tech with Nana（入门视频）、KodeKloud（任务驱动）、Killer.sh（模拟考，85 分门槛）、Udemy 的 CNCF 认可课程。
- **他反复强调的不是技巧**：没有捷径、把任务全做完、遇到不懂就去找已经考过的人问——三条都是「投入时间」的另一种说法。
- **认证之外还有下一步**：PCA、CGOA、LFCS、FinOps，说明云原生的技能栈正在向可观测性、GitOps、成本治理这几个方向外扩。
