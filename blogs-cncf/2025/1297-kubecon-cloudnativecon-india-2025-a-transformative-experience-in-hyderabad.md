# KubeCon + CloudNativeCon India 2025：在海得拉巴的一场蜕变之旅

> 原文标题：KubeCon + CloudNativeCon India 2025: A Transformative Experience in Hyderabad
> 原文链接：https://www.cncf.io/blog/2025/09/19/kubecon-cloudnativecon-india-2025-a-transformative-experience-in-hyderabad/
> 发布日期：2025-09-19

---

## 核心要点

- 作者通过 CNCF 的 **Dan Kohn Scholarship** 奖学金，从斯里兰卡前往印度海得拉巴参加 KubeCon + CloudNativeCon India 2025。
- 本届大会共 **4000 多名参会者**；主题演讲中宣布 **KubeCon 2026 将于 7 月在孟买举办**。
- 与 AWS EKS 团队现场讨论了集群升级问题，对方演示了 **EKS Auto Mode**，展示如何把托管集群全面自动化。
- 与 Grafana Labs 建立联系，对方承诺支持 KCD Sri Lanka；后者定于 **10 月 26 日**在科伦坡 BMICH 举办。
- 技术场次覆盖 gRPC 开发资源、基础设施知识图谱、Dockerfiles vs Buildpacks、Kubeflow 打通大数据与 ML 等主题。
- 顺带记下 Cast AI 的成本优化方案与「Golden Kubestronaut」的 Kubernetes 经验分享。

## 导读

这是一篇典型的社区参会手记，作者是斯里兰卡 KCD 组织者，靠 Dan Kohn 奖学金第一次以「被资助者」身份参加 KubeCon。文章的看点不在技术细节，而在一个区域社区如何借助 KubeCon 这类大会建立外部连接：见同行、约伙伴、把本地的 KCD 活动推销出去。里面提到的孟买 2026、EKS Auto Mode、以及和 Grafana Labs 的对接，都是能带回去用的具体收益。如果你也在运营本地技术社区，这篇可以当作一份「参会怎么用足」的参考。

---

*我的旅程：从斯里兰卡到印度最重要的云原生大会*

**梦想成真：Dan Kohn 奖学金**

我非常激动地分享我在海得拉巴参加 KubeCon + CloudNativeCon India 2025 的经历——这一切得益于 Cloud Native Computing Foundation（CNCF）颇具声望的 Dan Kohn Scholarship。

我要衷心感谢 CNCF 的 Kanchana Wickremasinghe、Audra Montenegro 和 Wendi West，他们从 KCD 组织者摘要里选中了我；也特别感谢 Kemila De Silva 提名我。这个机会打开了一扇门，带来了一段难忘的学习与人脉经历，它会影响我未来很多年的云原生之路。

**与斯里兰卡云原生同行重逢**

这趟旅程最令人兴奋的部分之一，是见到了同为 KCD 组织者、同为 CNCF ambassador 的 Kemila De Silva 和 Chamod Shehanka Perera。他们专程来到海得拉巴，在 KubeCon 第一天做分享，把充满活力的斯里兰卡云原生社区带上了国际舞台。

**第一天：主题演讲、连接与重大发布**

我们的第一天从大会必备仪式开始：领胸牌，然后直奔主题演讲厅。现场的能量非常明显——成千上万的云原生爱好者聚在同一个屋檐下。

**短暂但难忘的照面**

主题演讲之后，我们有幸见到了 CNCF 云基础设施 CTO Chris。尽管日程很紧，他还是抽出一分钟和我们聊了几句——这正体现了 CNCF 社区包容、友好的特质。

**激动人心的消息：KubeCon 2026 孟买**

在开场演讲中，我们得知了令人振奋的消息：KubeCon 2026 将于 7 月来到孟买！这个消息引来雷鸣般的掌声，也说明印度在全球云原生生态中的地位正在上升。

**解决方案展区：意外的斯里兰卡连接**

Solution Showcase 简直是个发现之宝库。我们很高兴遇到了两位在云原生世界里闯出名堂的斯里兰卡同胞。

**探索前沿可观测性**

展区里满是创新技术。我们深入了解了新的可观测性方案，看了这些厂商的产品：

- Middleware
- Grafana Labs
- ClickHouse

每一次交流都让我们对云原生监控与可观测性正在演进的格局有了更具体的认识。

**解决真实问题：AWS EKS 讨论**

参加 KubeCon 最实际的好处之一，是可以直接和专家讨论真实难题。我和 AWS 印度 EKS 团队进行了一次非常有价值的对话，主题是我当时正遇到的一个 EKS 集群升级问题。他们给了我团队的联系方式，还演示了 EKS Auto Mode，展示了如何把托管集群完全自动化。

> 💡 **译注**：EKS Auto Mode 的意义在于把节点生命周期、扩缩容、补丁和 AMI 更新这些原本要自己维护的运维职责交给托管层。这也是为什么「集群升级」这类问题的解法正在从「自己编排升级窗口」变成「让托管层滚动替换节点」——理解这一点，评估升级方案时就不会只盯着版本兼容矩阵。

**建立伙伴关系：与 Grafana Labs 的连接**

一次格外令人兴奋的对话是和 Grafana Labs 的开发者项目专员 Ana Vrsalovic。我向她介绍了定于 10 月 26 日举办的 KCD Sri Lanka，她很慷慨地承诺支持我们未来的活动。这类伙伴关系对强化全球云原生社区至关重要。

**技术深度分享与学习场次**

**gRPC 闪电演讲**

在 3 号厅，我听了 Kannan Jayaprakasam 的「Essential Resources for gRPC Development」。这场闪电演讲提供了关于 gRPC 更新特性的有价值的洞察，加深了我对这个关键通信协议的理解。

**基础设施知识图谱**

1 号厅由 Safeer 带来了「To Succeed in Platform Engineering, Build Infrastructure Knowledge Graphs」。这场分享为平台工程方法打开了新视角，也让人看到把基础设施关系可视化的价值。

**海得拉巴的味道**

正宗的海得拉巴午餐是一次愉快的文化体验，美味的本地风味和当天的技术议程配合得恰到好处。

**Dockerfiles vs Buildpacks**

回到 3 号厅，Ram Iyengar（他此前在我们的 KCD Sri Lanka 2023 做过分享）带来了「Dockerfiles vs Buildpacks: What's The Cloud Native Way?」。这场分享格外吸引人，因为它演示了如何轻松地把应用转成容器。

**斯里兰卡高光时刻：社区领导力分享**

当天的高潮是 Kemila 和 Chamod 的分享：「Lessons from Running a CNCF Community: Mistakes, Wins, and Growth」。他们讲了 KCD Sri Lanka 从起步到如今成功的完整历程，并公布了下一届 KCD Sri Lanka 的日期：10 月 26 日。

**第二天：更深的连接与进阶话题**

**早晨的仪式感与社交**

第二天从 HICC 的早餐开始，接着是鼓舞人心的主题演讲，以及完美的搭配——正宗印度 chai 配饼干。这些小小的文化沉浸时刻，让技术大会的体验更丰富。

**视频采访与社区建设**

我们和印度 CNCF 社区成员及技术专家做了几场视频采访，重点推广 KCD Sri Lanka。这些对话加强了跨境的社区连接，也为 10 月的活动积累了期待。

**机器学习遇上云原生**

我听了 Johnu George 与 Shiv Jha 的「Bridging Big Data and Machine Learning Ecosystems: A Cloud Native Approach Using Kubeflow」。这场分享让人对 ML 与云原生技术的交叉有了更具体的认识。

**Cast AI 深度了解**

遇到 Cast AI 的 Kunal 之后，我们看了一场信息量很大的平台能力演示。他的同事带我们过了一遍 Cast AI 的功能，回答了我们的问题，也讲清了他们的方案如何应对真实的 Kubernetes 成本优化挑战。

**Golden Kubestronaut 的智慧**

另一次充实的相遇是和 Sajeeva，一位 Golden Kubestronaut。那次知识分享非常宝贵——对方已经达到 Kubernetes 专业能力的最高层级，给出的视角很有价值。

**感想：一段难忘的经历**

随着大会接近尾声，我发现自己已经开始想念那种能量、学习机会和连接——正是这些让 KubeCon + CloudNativeCon India 2025 如此特别。

**感谢与致意**

我谦卑地感谢 KubeCon + CloudNativeCon 海得拉巴的组织者和整个 CNCF 团队，他们统筹了一场 4000 多名参会者的大型活动。流畅的执行与包容的氛围，让这次经历真正难忘。

**向前看：KCD Sri Lanka 2025**

回到斯里兰卡时，我带回来的不只是技术知识和新的连接，还有对我们本地社区重新燃起的热情。KCD Sri Lanka 将于 10 月 26 日在科伦坡 BMICH 举办，我谦卑地邀请每一位对 Kubernetes 与 CNCF 技术感兴趣的朋友。

这次 KubeCon 经历强化了我的信念：社区的力量、知识分享的重要性，以及云原生技术在改变我们构建与部署应用方式上的巨大潜力。

10 月 26 日，来科伦坡 BMICH 参加 KCD Sri Lanka 2025。让我们一起继续建设云原生社区！

**博客链接：** [KubeCon + CloudNativeCon India 2025: A Transformative Experience](https://medium.com/@kaveeshag/kubecon-cloudnativecon-india-2025-a-transformative-experience-in-hyderabad-d77e7def7ced) **短视频：** <https://youtube.com/shorts/joc7WyER8L4>

---

## 总结

- **奖学金是区域社区的杠杆**：Dan Kohn Scholarship 让一个本地 KCD 组织者获得国际曝光，而他在会上做的事几乎全是「为本社区拉资源」——这类投入的回报周期很长。
- **印度市场的信号很明确**：4000+ 参会者、KubeCon 2026 落地孟买，说明南亚正在成为云原生增长最快的区域之一，对厂商和社区都是。
- **现场解决问题的效率无可替代**：一个 EKS 集群升级问题，在展位上直接和 AWS 团队讨论，还顺带看到了 EKS Auto Mode 的实机演示——这是线上文档给不了的。
- **技术议题偏「连接性」**：gRPC、知识图谱、Dockerfiles vs Buildpacks、Kubeflow 打通大数据与 ML，主题都在讲「怎么把既有系统接起来」，而不是单一产品的深度调优。
- 一句话：大会的价值一半在议程，另一半在走廊和展位——这篇手记本身就是证据。

