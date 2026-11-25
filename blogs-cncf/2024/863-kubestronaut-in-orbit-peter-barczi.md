# 轨道上的 Kubestronaut：Peter Barczi

> 原文标题：Kubestronaut in Orbit: Peter Barczi
> 原文链接：https://www.cncf.io/blog/2024/07/05/kubestronaut-in-orbit-peter-barczi/
> 发布日期：2024-07-05

---

## 核心要点

- Peter Barczi 是第一批 Kubestronaut 之一，2021 年才开始自学 Kubernetes，但已通过 CNCF 全部 Kubernetes 认证。
- 他的本职是 Sr. DevOps Engineer / TechLead，所在公司构建以机密计算（confidential computing）为卖点的云服务，他同时负责物理服务器、云、Linux 与大规模 Kubernetes 集群，并担任内部 Linux 讲师。
- 五项认证各有来历：KCNA 为求职面试前加信心，CKA 与 CKAD 是项目需要，CKS 属个人目标，KCSA 因为凑齐 Kubestronaut 只差这一张。
- 他认为认证的真实价值是逼迫自己去练日常用不到的技术，为未来项目提前储备能力。
- GitOps 是职业生涯的转折点，ArgoCD 与 FluxCD 让「用 git 部署并追踪应用」变得简单；Rook-Ceph 则让存储集群几分钟内就能拉起。
- 下一个目标是通过 Prometheus Certified Associate（PCA），把 Prometheus 栈吃透。

## 导读

这是 CNCF「Kubestronaut in Orbit」系列中的一篇人物访谈，被访者 Peter Barczi 属于最早一批拿齐 Kubernetes 认证的人。这类访谈看起来是个人经历，实际回答了三个大家常问的问题：认证到底值不值得考、自学 K8s 该从哪开始、以及拿齐证之后技术视野会怎么变化。他的答案很朴素——证书不制造能力，但会强迫你把日常用不到的那部分练一遍；而真正改变工作方式的不是证书，是 GitOps。对刚开始 K8s 认证路线的人，文末那句「练、练、练」可能比任何技巧都实在。

---

## **认识一下 Peter Barczi**

Peter 是我们最早一批 Kubestronaut 之一。他从 2021 年才开始接触 Kubernetes，却已经把 CNCF 的 Kubernetes 认证全部拿下。他目前在一家构建以机密计算为重点的云产品的公司担任 Sr. DevOps Engineer / TechLead。在这个角色里，他还要管理物理服务器、云环境、Linux 操作系统和大规模 Kubernetes 集群，同时是一名内部 Linux 讲师。

如果你想成为 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面了解详情。

### **你是什么时候开始接触 Kubernetes 的？第一个项目是什么？**

我是在 2021 年作为自学者开始学 K8s 的。我的第一个项目（不出所料）就是在 Kubernetes 上跑 NGINX Web 服务器。后来，在我们把基础设施服务迁移进 Kubernetes 的过程中，我又用上了 K8s。

如今在我手上的项目里，几乎所有东西都是 Kubernetes 对象，连网络交换机也是，所以我每天都在用它。

### **你目前主要使用或参与哪些 CNCF 项目？职业生涯中你最喜欢哪些项目？**

我接触最多的 CNCF 项目是：

- [Kubernetes](https://github.com/kubernetes)
- [FluxCD](https://github.com/fluxcd/)
- [Prometheus](https://github.com/prometheus) 与 [Grafana](https://github.com/grafana) 技术栈
- [Cilium](https://github.com/cilium)
- [Rook](https://github.com/rook)

发现 GitOps 这套方法，是我工作生涯中真正的转折点。多亏了 [ArgoCD](https://github.com/argoproj/argo-cd) 和 [FluxCD](https://github.com/fluxcd/) 这样的工具，我才意识到用 git 部署并追踪应用可以有多「简单」。

此外，多亏了 [Rook-Ceph 存储方案](https://rook.io/)，我现在能在几分钟内拉起并配置好存储集群。

继续阅读

- Zhilong Wang 是[中国最早的几位 Kubestronaut 之一](https://www.cncf.io/blog/2024/06/20/kubestronaut-in-orbit-zhilong-wang/)
- 这位 Kubestronaut 喜欢[深入 K8s 的复杂性](https://www.cncf.io/blog/2024/06/07/kubestronaut-in-orbit-khushboo-khatter/)
- [你\*自己\*想成为 Kubestronaut 吗？](https://www.cncf.io/training/kubestronaut/) 这里是需要做的事！
- 立即注册 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

### **是什么促使你把 Kubernetes 认证全部考完？**

每一张证书都有自己的故事。

- KCNA 是我的第一张认证。我是在一次求职面试前考的，为了给自己的 Kubernetes 技能多一份信心。
- CKA 和 CKAD 是我当时在做的项目需要的两张证。
- CKS 是我给自己定的个人目标。
- KCSA 是最后一张。我是在 KubeCon 之后、Kubestronaut 项目刚公布时拿下的，当时发现我只差这一张了。

### **这些认证对你的职业发展有什么帮助？**

认证让我得以练习和了解那些日常工作中用不到的技术与工具。备考是一种途径，能获得应对未来项目所需的知识储备。

> 💡 **译注**：为什么「练日常用不到的东西」反而是认证最实用的价值？因为运维岗的能力结构很容易被当前环境锁死：你所在的公司用 Flux，你可能三年都不会碰 ArgoCD；集群规模不到某个量级，etcd 调优、证书轮换、网络策略排障这些技能根本没机会练。认证的考纲本质上是一份「该会但可能没机会遇到」的清单，它把学习从「等生产环境出问题」变成主动补齐。当然，它的边界也很清楚——考试环境是干净的，真实故障是脏的，证书证明的是广度和基本功，不是排障经验。

### **对于想从事 K8s 工作的人，你还有哪些书、网站或课程可以推荐？**

我发现下面这些在线课程是我 Kubernetes 学习旅程中不错的起点：

– kodekloud.com 的 CKA 与 CKAD 课程

– Kim Wuestkamp 在 YouTube 上的 CKS 在线课程

– aclodguru/pluralsight 的 CKA/CKAD/CKS 模拟考试

### **你空闲时间做什么？**

我所有的空闲时间都花在家人身上，我那 15 个月大的女儿目前是我唯一的重心。我也会花时间待在自己的小屋里，在那里平衡工作节奏。

### **如你所知，Kubernetes 今年十岁了。未来十年，你最期待 Kubernetes 的什么？**

我的水晶球还看不到那么远的未来 :)

### **对于刚开始 Kubernetes 认证之路的人，你会说什么？有什么技巧吗？**

没有什么技巧比「练、练、练」更好。

### **如今云原生生态早已不止 Kubernetes。你打算考 CNCF 的其它云原生认证吗？**

当然。我的下一个挑战是深入 Prometheus 技术栈，熟悉到足以成为 [Prometheus Certified Associate（PCA）](https://www.cncf.io/training/certification/pca/)。

### **你最初是怎么进入云原生与 Kubernetes 领域的？**

我有 Linux 系统管理的背景，所以从那里进阶到 Kubernetes 和云原生是很自然、很顺理成章的一步。

如果你想成为 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面了解详情。

---

## 总结

- **入门路径很普通**：Linux 系统管理背景 → 2021 年自学 K8s → 第一个项目是 NGINX → 参与基础设施服务迁入 Kubernetes，这条路径对多数运维人可复制。
- **认证顺序有参考价值**：KCNA 建立信心、CKA/CKAD 服务项目、CKS 攻安全深度、KCSA 补齐生态认知，不必按固定顺序，按当下需要选更划算。
- **真正的能力跃迁来自 GitOps**：ArgoCD 与 FluxCD 让部署与追踪变成 Git 操作，这是他明确点出的职业转折点，优先级高于任何单张证书。
- **工具栈务实**：Kubernetes + FluxCD + Prometheus/Grafana + Cilium + Rook，覆盖编排、交付、可观测、网络与存储五个面，没有堆砌。
- **学习建议只有一句**：没有技巧胜过反复练习；下一步他给自己定的目标是 PCA，从 Kubernetes 走向更宽的云原生认证版图。
- **一句话概括**：证书是清单，GitOps 是习惯，前者帮你补齐广度，后者改变你每天的工作方式。
