# Kubestronaut in Orbit：David Pech

> 原文标题：Kubestronaut in Orbit: David Pech
> 原文链接：https://www.cncf.io/blog/2024/08/13/interview-with-kubestronaut-in-orbit-david-pech/
> 发布日期：2024-08-13

---

## 核心要点

- David Pech 是唯一持有 CNCF **全部**认证的 Kubestronaut：除 Kubestronaut 套件（CKAD、CKA、CKS、KCSA、KCNA）外，还有 PCA、ICA、CCA、CGOA、CAPA 五张专项认证，且所有考试费用自付。
- 他的第一个 Kubernetes 项目在 2021 年，评估后认为太难，改用 Docker Swarm；2023 年才把同一个捷克/斯洛伐克零售电商站点迁到 Kubernetes，中间先迁了十几个小项目逐步积累。
- 考认证的动机不是证书本身，而是“倒逼自己把文档的主要章节都过一遍”：备考 Istio（ICA）和 Cilium（CCA）时，他顺带发现了很多以前误配的地方。
- 他对求职市场的判断很直白：CNCF 认证整体还比较新，多数公司看不懂，招聘方仍把他当开发者而非基础设施工程师；只有 CKAD、CKA、CKS 有一定认知度。
- 他推荐的学习路径是“每个认证配一个动手项目”：CKAD 用托管 K8s 迁一个 Web 应用、CKA 自己装集群、CKS 加固集群与应用，没有捷径。
- 他期待 Kubernetes 十年后变成“像 Linux 一样”的东西——必不可少但无聊、对用户透明；同时希望 GitOps 成为运行工作负载的事实标准。

## 导读

这是 CNCF「Kubestronaut in Orbit」系列的一篇人物访谈。David Pech 有二十多年软件开发与基础设施经验，是唯一一个拿全 CNCF 认证的人。访谈没有停留在“证书有什么用”这种表面问题上，而是把认证放回到具体经历里：一个 2021 年评估失败、2023 年才落地的电商迁移项目，一份正在找工作的求职者对招聘市场的观察，以及一份相当务实的备考方法论。对正在犹豫“要不要刷认证”的人来说，最有价值的不是他已集齐的那串缩写，而是他反复强调的那句——证书背后的 know-how 才是本体。

---

## 认识 David

> 💡 **译注**：文中「Kubestronaut」是 CNCF 给通过 CKAD、CKA、CKS、KCNA、KCSA 五门考试的人设的头衔，核心是 Kubernetes 这一条线；PCA、ICA、CCA、CGOA、CAPA 属于后来新增的项目级（Prometheus、Istio、Cilium、GitOps、Argo）专项认证，不在 Kubestronaut 套件里。所以 David 说的「唯一持全部认证」指的是把这两组加在一起——这也是为什么他强调这些考试彼此独立、要一张张自己掏钱考。

David 在软件开发与基础设施领域有 20 多年经验，动手实践过数十种技术，也是唯一一位持有 CNCF **全部**认证的 Kubestronaut。他对待新技术态度务实，重点在于找到最合理也最安全的方案。David 是 CNCF 工具的重度用户，比如 ArgoCD、Traefik、Knative、Prometheus、CloudNativePG 等等，也乐于帮助他人理解并上手云技术，最好是 Kubernetes 生态里的。

如果你想成为像 David 一样的 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面了解详情。

### **你是什么时候开始接触 Kubernetes 的？第一个项目是什么？**

2021 年，我参与了一个项目，最初考虑用 K8s 重新平台化一个捷克和斯洛伐克的大型零售电商站点。当我们意识到这件事有多难之后，决定改用 Docker Swarm。不过我对 Kubernetes 产生了浓厚兴趣，从那以后一直在学。2023 年，我们对 k8s 的理解已经足够，就把同一个零售电商站点迁到了 Kubernetes 上。在那之前我们先迁了十几个小项目，逐步积累。现在我们享受到了自动扩缩容、sidecar 以及 k8s 其他特性带来的好处。如果有人感兴趣，我会在 [KCD Czech and Slovak 2024](https://community.cncf.io/events/details/cncf-kcd-czech-slovak-presents-kcd-czech-slovak-2024/) 的一场分享里讲我的 Kubernetes 之旅。

### **你目前主要在做或使用哪些 CNCF 项目？职业生涯中你最喜欢哪些项目？**

我主要是个使用者，在测试和文档改进上有一些贡献。

- 我非常喜欢 Kubernetes——对我来说，声明式模型极大改变了我对基础设施的思考方式。和 Terraform 比起来是完全不同的体验：后者你总得在背后手工“折腾”点什么。
- [ArgoCD](https://github.com/argoproj/argo-cd)——非常出色，这是 CI/CD 世界里的 level++。易用，对大多数场景都极其实用。
- [CloudNative PG](https://github.com/cloudnative-pg/cloudnative-pg)（PostgreSQL operator）——对 Postgres 来说“这就是正解”，在我看来这个项目就是创新的代名词，尤其当有好几个生产级竞品还在用“迁 VM”的思路做高可用时。
- [Knative](https://github.com/knative/docs)——作为开发者，我就是喜欢 AWS Lambdas 的简洁，而它在 k8s 里相当接近（尤其是配合 Karpenter 做节点扩缩容），不过维护它（特别是搭配 Istio）是件苦差事。
- [Prometheus](https://github.com/prometheus)（及其周边）——面对任何动态环境，都是一见钟情。

### **CNCF 如何帮助过你，或者影响了你的职业生涯？**

CNCF 对我最大的帮助是“定位”——靠那张著名的 [Landscape](https://landscape.cncf.io/) 页面。我知道很多人批评项目太多，但考虑到许可证问题，我大概还是会优先选 CNCF 项目，而不是“随便哪家大公司”的 GitHub 项目。另一个有影响的方面是，CNCF 让我能和很多人建立联系，不只限于 Kubernetes 项目内部，而是更广的生态——大家可以见面、交流想法，互相推动真实的商业项目往前走。

继续阅读

- Zhilong Wang 是[中国最早的几位 Kubestronaut 之一](https://www.cncf.io/blog/2024/06/20/kubestronaut-in-orbit-zhilong-wang/)
- 这位 Kubestronaut 喜欢[深入 K8s 的复杂性](https://www.cncf.io/blog/2024/06/07/kubestronaut-in-orbit-khushboo-khatter/)
- [你\*自己\*想成为 Kubestronaut 吗？](https://www.cncf.io/training/kubestronaut/) 这里是需要做的事！
- 立即注册 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

### **是什么促使你把 Kubernetes 认证全部考完？**

就像 Kubernetes Podcast 的 Abdellfetah Sghiouar 说的：证书就像宝可梦卡牌，当然要集齐，对吧？对我来说，最后那张证书不过是“有则更好”的车库装饰。通常我的时间非常有限，没法比当前项目需要的更深地钻研某项技术。

但当我报名一个认证时，它会逼着我去学习、去看到更大的图景，把文档里所有主要章节都打开一遍。考 Istio（ICA）和 Cilium（CCA）就是最好的例子——我日常在用这些，但备考过程中我学到了很多新特性，也对过去遇到的一些误配有了新的认识。补充一点：所有认证都是我自己掏钱考的，所以我的动机可能和别人很不一样。

### **这些认证对你的职业有什么帮助？**

因为我目前正在找新工作，所以这方面有新鲜的体会。我认为 CNCF 认证整体还相当新，并不是所有公司都理解它们的内容。比如，如果我的简历里提到这些认证，公司仍然更倾向把我当作开发者而不是基础设施人员。少数前沿一些的公司了解 CKAD、CKA，也许还有 CKS。

我在很多招聘广告里看到过对 CNCF 技术要求的含糊描述。我甚至见过“具备 Kubernetes/OpenShift 证书资格”这种说法，但完全不清楚它指什么。即使对 CNCF 技术需求的理解在扩大，非技术背景的招聘经理可能还是难以理解这些认证。而且即便你解释了这些认证，他们仍然会给你出同一领域的测试题（有人甚至道歉说，我大概会觉得这些问题太基础——但依然没有跳过）。不过总体而言，我相信公司对认证的理解未来会逐步演进。

### **对于想从事 k8s 相关工作的人，你推荐哪些书 / 网站 / 课程？**

CKA 和 CKS 模拟器是很好的起点。以下是我心中的首选：

- Managing Kubernetes: Operating Kubernetes Clusters in the Real World（Burns, Tracey）

- Production Kubernetes: Building Successful Application Platforms（Rosso, Lander, Brand, Harris）
- Kubernetes Best Practices: Blueprints for Building Successful Applications on Kubernetes（Burns, Brendan）

### **空闲时间你做什么？**

我跑步，也陪家人——我们有一个非常活泼的三岁女儿。

### **如你所知，Kubernetes 今年十岁了。未来十年，你最期待 Kubernetes 的什么？**

我希望 Kubernetes“成为默认”的平台选择。另外，如果 GitOps 能成为运行工作负载的事实标准，我也会很兴奋。如果这实现了，就意味着公司在容器、应用打包、配置外置、版本管理等方面都已经有了现成方案。很多靠 CNCF 起家的创业公司容易误解一点：大多数工作负载仍然不在 k8s 里跑。把它们迁过去并不存在技术障碍，但企业需要好几年才能完成迁移。如果几年后能有大约 80% 的公司把 k8s 当作新项目的默认运行环境，我就认为这是成功了。十年之后，K8s 会变得类似 Linux——必不可少的基础组件，但对用户来说非常无聊、非常透明。

### **对于刚开始 Kubernetes 认证之路的人，你会说什么？有什么技巧？**

我总会建议给每张证书配一个动手项目。要么你已经有项目在用该认证涉及的技术/概念，要么就开个新分支做迁移，哪怕做点小 hobby 项目也行。只要我做到这一点，获得的 know-how 价值就是两三倍，而不是“只是把文档里的示例过一遍”。另外，我的方法通常是从项目文档入手——有些认证考试里熟悉文档很有用，但你也应该理解这门技术的全貌（不过如果考试只覆盖很小的部分，这可能有点麻烦）。以我为例：

- CKAD——开始用任意托管 K8s 服务，把一个基础 Web 应用迁上去。
- CKA——自己装一个集群，把一个应用迁上去。
- CKS——加固你的集群和应用。

没有捷径——有证书却背后没有 know-how，是完全没用的。

### **如今云原生生态远不止 Kubernetes。你打算考 CNCF 的其他云原生认证吗？**

除了 Kubestronaut（CKAD、CKA、CKS、KCSA、KCNA），我已经有：

- [Prometheus Certified Associate (PCA)](https://www.cncf.io/training/certification/pca/)
- [Istio Certified Associate (ICA)](https://www.cncf.io/training/certification/ica/)
- [Cilium Certified Associate (CCA)](https://www.cncf.io/training/certification/cca/)
- [Certified GitOps Associate (CGOA)](https://www.cncf.io/training/certification/cgoa/)
- [Certified Argo Project Associate (CAPA)](https://www.cncf.io/training/certification/capa/)

还有别的吗？🙂

### **你最初是怎么进入云原生和 Kubernetes 领域的？**

我在单体遗留系统上有大量经验。如果你的服务器扛不住了，那就买台更大的。只不过买、送货、安装、迁移等等要花好几个月。所以我一向对云的概念着迷；后来发现 Google 的 Borg 和再晚一些的 Docker Swarm 时，我几乎有种孩子般想把它用到生产里的冲动。我一般是自学型的人，我们用的技术栈大多是我先趟的路，于是项目一个接一个，一点一点来，大概花了两三年才理解“全貌”。走完这段旅程之后，我才有了信心向客户交付基于 Kubernetes 的解决方案（在捷克，他们的典型反应是“kube-什么？”）。只有在理解“全貌”之后，我才能清楚地讲出它对他们实际场景的业务收益，而不是照念宣传单。但除了最初那点“幼稚”的兴趣，我今天仍在探索和推介 CNCF 生态，仅仅因为它是目前可选项里最好的。现在几乎（已经没有）哪家公司至少不考虑用一些 CNCF 项目。

**还有什么想补充的吗？**

Kubernetes 很难。要理解 CNCF 各个项目做什么、它们在生态里的位置，也很困难。不要因为连基础都要花几周甚至几个月就放弃。慢慢来，别在理解概念上找捷径。给自己足够的时间，也要知道 CNCF 社区非常乐意帮助你。你的耐心会在未来几十年里得到回报，因为 Kubernetes 将无处不在。

如果你想成为像 David 一样的 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面了解详情。

## 总结

- **认证的价值在过程，不在证书**：David 的用法是把考试当成“强制通读文档”的外部约束，备考中发现的误配比证书本身更有用。反过来说，如果只想靠刷题库拿证,这条路径对他毫无意义。
- **迁移要分步，不要一次到位**：2021 年评估失败改用 Docker Swarm，先迁十几个小项目再动主站，2023 年才完成。这个节奏比“一年完成 K8s 转型”的叙事更接近现实。
- **别高估市场对认证的认知**：招聘方普遍只认得 CKAD、CKA、CKS，“Kubernetes/OpenShift 证书资格”这类描述说明 JD 撰写者自己也没想清楚。证书是加分项，但不能替代项目经历。
- **每个认证挂一个动手项目**：CKAD/托管服务、CKA/自建集群、CKS/加固，这条对应关系把抽象的考试大纲变成了可验证的能力。没有配套项目的证书，在他的评价里等于零。
- **K8s 的终局是“无聊”**：他期待的十年后不是更强的功能，而是像 Linux 一样隐身于底层；同时他把 GitOps 成为事实标准视为关键指标——这两点对判断技术投入方向比追新特性更有参考价值。
