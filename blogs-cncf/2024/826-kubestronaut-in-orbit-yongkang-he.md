# 轨道上的 Kubestronaut：Yongkang He

> 原文标题：Kubestronaut in Orbit: Yongkang He
> 原文链接：https://www.cncf.io/blog/2024/05/23/kubestronaut-in-orbit-yongkang-he/
> 发布日期：2024-05-23

---

## 核心要点

- Yongkang He 是 CNCF 首批 **Kubestronaut** 之一，常驻新加坡，已拿齐 **KCNA、CKA、CKAD、CKS、KCSA** 五项 Kubernetes 认证。
- 他 2021 年为了演示 Kubernetes 的备份、灾难恢复（DR）与迁移能力开始写自动化脚本，这些脚本如今公开在 [github.com/yongkanghe](https://github.com/yongkanghe)。
- 借助这些脚本，可以在 AWS、Azure、GCP 上**几分钟内**拉起受管 Kubernetes 环境并启用容器备份。
- 他个人持有 **60 多个**认证，横跨多云、Kubernetes、安全、DevOps 等领域。
- 他运营着全球最活跃的 Kubernetes 用户组，成员数已超过 **14,000** 人。
- 他推荐的学习路径是：动手类考试用 KodeKloud，KCNA 用 Andrew Brown 的免费课程，考前模拟用 killer.sh（注册后 36 小时访问时长）。

## 导读

这是 CNCF「Kubestronaut in Orbit」系列的访谈：对象是常驻新加坡的 Yongkang He，一位从一次失败的概念验证（POC）起步、最终拿齐全部 Kubernetes 认证并运营着万人级用户组的工程师。访谈覆盖了他的入门契机、60 多张证书带来的实际收益、他对学习资源的取舍，以及他对 Kubernetes 未来十年的判断。全文最有价值的部分不是认证清单，而是他给出的具体学习路径——哪门考试配哪个平台、模拟环境值得花那 36 小时——以及「先失败一次才开始认真学 K8s」这个略显反直觉的起点。

---

## 认识 Yongkang

Yongkang 是我们最早的 [Kubestronaut](https://www.cncf.io/training/kubestronaut/) 之一，常驻新加坡，为一家亚太地区的公司提供支持。他已把重心转向云原生技术，如今在 Kubernetes 上完成了完整认证（KCNA、CKA、CKAD、CKS 和 KCSA）。他投身开源，在多个国家组织大型 Kubernetes Meetup，并在 GitHub 上提供用于快速搭建 Kubernetes 集群的自动化脚本。他还运营着一个聚焦 Kubernetes 数据管理与安全的 YouTube 频道。

在这里可以看到 Yongkang 的 K8s 频道：<http://k8sug.com>、<http://g.k8sug.com>、<http://y.k8sug.com>

如果你想成为 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面了解详情。

### 你是从什么时候开始接触 Kubernetes 的？第一个项目是什么？

2021 年，我启动了一个项目，想通过自动化来展示 Kubernetes 的备份、灾难恢复（DR）与迁移能力。这项工作让我写出了一套完整的自动化脚本，现在可以在 GitHub 上访问：[https://github.com/yongkanghe](https://github.com/yongkanghe)。

用这些脚本，任何人都能在 AWS、Azure 或 GCP 之类的平台上快速部署一套受管 Kubernetes 环境，并在几分钟内启用容器备份，方便地做实验与探索。

### 你目前主要在做或使用哪些 CNCF 项目？职业生涯中你最喜欢哪些项目？

我的主要精力一直放在 Kubernetes 上，它构成了我工作的主干。在 CNCF 项目里，我尤其喜欢用数据管理和安全类的工具，比如 [Velero](https://github.com/vmware-tanzu/velero)、[Falco](https://github.com/falcosecurity/falco)、[KubeArmor](https://github.com/kubearmor/KubeArmor)、[Trivy](https://github.com/aquasecurity)、[Kubescape](https://github.com/kubescape/kubescape) 等等。这些项目不仅改进了我的工作流，也在保证数据完整性和抵御潜在安全威胁方面起到了关键作用。

### 是什么促使你把 Kubernetes 认证全部考完？

对我来说，这关乎拓展自己的边界、接受掌握新事物的挑战，以及扩充知识基础。而且，知道自己的经历能激励别人去探索 Kubernetes 和多云世界，这种满足感是巨大的。

### 这些认证对你的职业发展有什么帮助？

我持有 60 多个认证，横跨多云、Kubernetes、安全、DevOps 及相关领域，职业生涯因此有了这样的起飞：

- **专业能力增强**：每一张认证都在加深我的知识，把我塑造成云、容器与自动化领域的专家。
- **凭证验证**：这些认证验证了我的技能，为我带来了工作机会与职业晋升。
- **职业成长**：凭这套专业能力，我在云架构、Kubernetes 管理和 DevOps 工程方向上都做好了晋升准备。
- **解决问题的能力**：多样化的技能组合让我能从容应对复杂挑战，从构建有韧性的云基础设施到自动化复杂流程。
- **行业认可**：被视为该领域的领跑者，我带队、分享知识、推动创新。
- **社区参与**：通过认证与同行互动，促进了集体学习与成长。

总结一下，我的认证是打开云计算、DevOps 乃至更广阔领域成功之门的钥匙！

### 对于想上手 K8s 的人，你推荐哪些书、网站或课程？

在学习这件事上，我个人偏好在线课程。在我成为 Kubestronaut 的过程中，我试过各种学习平台。对比之后，我发现 KodeKloud 是最有效的动手学习平台，尤其是当你想获得实践经验、通过 CKA、CKAD 和 CKS 这类基于动手操作的考试时。备考 KCNA 时，我用的是 Andrew Brown 在 YouTube 上的免费课程。

另外，我强烈推荐用 killer.sh 做考试模拟。报名之后，你会获得 36 小时的在线模拟平台访问权限，这对备考非常宝贵。

至于书，我听说 Nigel Poulton 的《The Kubernetes Book》和 Chad M. Crowell 的《Acing the Certified Kubernetes Administrator Exam》评价都很好。这两本被强烈推荐，也被认为对备考有帮助。

> 💡 **译注**：CKA、CKAD、CKS 是**纯动手**考试——没有选择题，给你一个真实集群和若干任务，按结果判分。这也是为什么作者强调「动手平台」和「模拟环境」：这类考试考的不是记忆，而是在时间压力下熟练使用 `kubectl`、会查文档、会排查集群故障。killer.sh 的 36 小时之所以被反复推荐，正是因为它的模拟环境难度略高于真实考试，练完再上场会有明显的心理余量。

### 空闲时间你会做什么？

我热爱旅行，喜欢探索不同的目的地，同时珍惜与家人共度的时光。最近我开启了一段令人兴奋的旅程：先去西雅图参加 Microsoft MVP Global Summit，接着到巴黎参加 KubeCon + CloudNativeCon Europe，然后到圣克拉拉的 Intel Museum，再到拉斯维加斯参加 Google Next '24。回家之前，我在奥克兰愉快地中转停留，一路感受各地的美。

### 你知道 Kubernetes 今年十岁了，未来十年你最期待什么？

- 成熟度进一步提升，巩固它作为容器编排标准的地位。
- 云原生技术加速创新，比如服务网格、Serverless，以及与 AI/ML 的融合。
- 生态继续扩张，出现更多让开发更顺畅的新工具与平台。
- 在混合云与多云采用中扮演核心角色，实现工作负载的无缝编排。
- 通过资源优化，聚焦可持续性与效率。
- 持续的社区协作推动成功与创新。我为能领导全球最活跃的 Kubernetes 用户组而自豪，目前成员已超过 14,000 人。随着我们不断成长，未来会产生更大的影响。

### 对刚刚开始 K8s 认证之旅的人，你会说什么？有什么技巧吗？

开启 Kubernetes 认证之旅永远不晚。随着 Kubernetes 在本地部署、多云和边缘环境中被广泛采用，对有经验的 Kubernetes 专家的需求在未来十年只会继续增长。如果你具备扎实的 Kubernetes 技能，这是一个推动职业发展的绝佳机会。所以，如果你热爱 Kubernetes 并渴望在这个领域做出成绩，现在正是投入其中、抓住这波职业成长机会的最佳时机。

精通 Kubernetes 需要持续学习，没有捷径。只要坚持学习，精通自然会到来。

### 如今云原生生态远不止 Kubernetes。你打算考其它 CNCF 的云原生认证吗？

如果有时间，我很想拿下剩下的云原生认证：

- [Certified Argo Project Associate (CAPA)](https://www.cncf.io/training/certification/capa/)
- [Cilium Certified Associate (CCA)](https://www.cncf.io/training/certification/cca/)
- [Istio Certified Associate (ICA)](https://www.cncf.io/training/certification/ica/)
- [Prometheus Certified Associate (PCA)](https://www.cncf.io/training/certification/pca/)

### 你最初是怎么进入云原生和 Kubernetes 领域的？

一切始于一次挫折：在上一份工作中，我有一个概念验证（POC）失败了，当时我没能有效地备份容器。这件事点燃了我对容器和 Kubernetes 的浓厚兴趣。巧的是，大约同一时间，我和那家雇主分道扬镳了。我没有气馁，决定通过考取 Certified Kubernetes Administrator（CKA）来加深理解。成功通过 CKA 之后，我抓住机会加入了一家专注容器备份、灾难恢复（DR）和迁移的公司。这就是我进入 Kubernetes 与容器管理世界的起点。

### 还有什么想补充的？

尽管 AI 目前是极为热门的领域，无疑也是值得投入的方向，但必须认识到 Kubernetes 是它的基础底座。现实中，绝大多数 AI 工作负载是跑在 Kubernetes 上的。因此，精通 Kubernetes 是必须的，它是这个技术版图里的关键一环。

如果你想成为像 Yongkang 一样的 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面了解详情。

---

## 总结

1. **起点是一次失败**。POC 里备份容器失败，反而成了他深入 Kubernetes 的契机——这个细节比「考了 60 张证书」更有信息量，它说明认证是手段，动机来自真实踩过的坑。
2. **认证的价值被拆解得比较诚实**：知识加深、凭证验证、职业机会、问题解决、行业认可、社区参与。前三条是常见的自述，后三条才解释了为什么有人愿意持续考下去——认证同时是社交货币。
3. **学习路径是可复用的具体结论**：动手类考试（CKA/CKAD/CKS）配 KodeKloud，理论类（KCNA）配免费视频课，考前用 killer.sh 做模拟。这个组合值得直接抄。
4. **他的项目选择和认证方向是一致的**：Velero、Falco、KubeArmor、Trivy、Kubescape 全是数据管理与安全，而这正是他第一份 Kubernetes 工作的方向。技术路线上的连续性，比证书数量更能说明专业度。
5. **关于 AI 与 Kubernetes 的关系，他给了一个务实判断**：多数 AI 工作负载跑在 Kubernetes 上，所以 K8s 是底座而非过时技能。
