# 🏆 我是如何通过 Certified Argo Project Associate（CAPA）考试的——以及它为什么值得考

> 原文标题：🏆 How I passed the Certified Argo Project Associate (CAPA) exam — and why it was worth it
> 原文链接：https://www.cncf.io/blog/2025/09/30/%f0%9f%8f%86-how-i-passed-the-certified-argo-project-associate-capa-exam-and-why-it-was-worth-it/
> 发布日期：2025-09-30
> 原文作者：Maryam Tavakkoli（CNCF Ambassador）

---

## 核心要点

- CAPA 考试 90 分钟、60 道选择题，及格线 70%，首次不过可免费重考一次。
- 考纲覆盖 Argo 的四个子项目（Workflows、CD、Rollouts、Events），其中 Argo CD 约占 34%。
- 作者只有 Argo CD 的实战经验，因此把一个月准备时间几乎全部投给了 Workflows、Rollouts、Events。
- 题目以场景为主，只背理论过不了，必须理解 YAML 配置、资源之间的引用关系和取舍。
- 推荐学习路径：LFS256 入门 → CNCF 官方 GitLab 练习仓库 → 社区笔记补边角 → Udemy 模拟题练手感（难度低于真题）。

## 导读

这是一篇「考完就写」的经验帖：一位资深云工程师用一个月准备 CAPA，把自己踩过的路整理成可复用的清单。文章先交代她的起点（Argo CD 熟、另外三个项目几乎零经验），再逐项点评 LFS256 课程、CNCF 官方练习仓库、社区学习笔记和 Udemy 模拟题的性价比，最后给出考试形式、难度感受和是否值得考的结论。如果你正在犹豫要不要花时间考这张证，或者想知道哪些材料真正有用、哪些只能用来练手，这篇可以当成路线图来读。

---

如果你一直在用 ArgoCD，或者正在探索 GitOps，大概率听说过 [Certified Argo Project Associate (CAPA)](https://training.linuxfoundation.org/certification/certified-argo-project-associate-capa/) 这个认证。我最近刚考过，这篇文章想分享：

- 我为什么去考
- 我是怎么准备的（包括用到的全部资料）
- 考试体验如何
- 我是否推荐它

这不是广告软文，而是一份**来自真实经历的备考指南**——帮你做好准备，也帮你判断这张证是否适合你。

## 👩‍💻 我与 Argo 的背景

作为高级云工程师，我用 **ArgoCD** 已经一年多了，亲手管理过真实的 GitOps 工作流，也用 ArgoCD 设计过部署策略。

但**CAPA 考试**并不只考 ArgoCD，它覆盖**四个 Argo 项目**：

- **Argo Workflows**
- **Argo CD**
- **Argo Rollouts**
- **Argo Events**

虽然我在 GitOps 和 ArgoCD 上有扎实的基础（这部分占考试的 34%），但对 **Workflows、Rollouts 和 Events** 我几乎没有动手经验——我的备考精力基本都花在了这里。

> 💡 **译注**：为什么 Argo CD 只占 34%、却常常是考生的主要优势？因为四个项目的定位并不重叠：Argo CD 负责「集群状态与 Git 声明对齐」（持续交付），Argo Rollouts 负责「一次发布过程中的流量与副本配比」（渐进式交付），Argo Workflows 负责「DAG 形式的批处理任务编排」，Argo Events 负责「事件源到触发器的路由」。实际生产里四者常被串成一条链（Events 触发 Workflows、Rollouts 由 CD 同步），所以考试按项目分权重，而不是按你日常用得最多的那个工具来出题。

## 📚 我的备考策略（一个月计划）

我用**一个月**准备考试，走的是高强度、动手为主的路线。下面拆解我的学习方式和用到的资料。

### 🎓 1. Linux Foundation 课程（LFS256）

作为 CNCF Ambassador，我有机会免费参加考试，此外我还额外购买了 **「DevOps and Workflow Management with Argo (LFS256)」** 培训课程。

- **优点：** 对 Argo 生态整体是不错的入门
- **缺点：** 偏高层，**深度不够**，撑不起考试真正要考的配置细节和边缘场景
- **结论：** 适合当**第一站**，但**单靠它不够**

### 🧪 2. 练习仓库、示例与真实配置

基础概念搞清之后，我需要往下钻。下面这些资料帮我**动手**接触了考试里会出现的那类配置和场景。

#### 📘 CNCF 考试 GitLab 仓库

👉 [Certified Argo Project Associate CAPA](https://gitlab.com/cncf-exams/certified-argo-project-associate-capa)

- 里面有**示例 YAML**、关键**资源定义**和必须掌握的**配置项**
- 其中的**模拟考试部分**难度与真题非常接近：[Practice Exam Link](https://gitlab.com/cncf-exams/certified-argo-project-associate-capa/-/blob/main/5.%20Practice%20Exam.md?ref_type=heads)

#### ✍️ 社区学习笔记

这两篇博客是**绝对的宝藏**。两位作者都把自己备考时的笔记公开了，细节之到位对我帮助极大：

- [Paulyu.dev CAPA Study Guide](https://paulyu.dev/article/capa-study-guide)
- [Al-Hussein Hameed Jasim 的 GitHub 笔记](https://github.com/Al-HusseinHameedJasim/certified-argo-project-associate)

它们覆盖了**边缘配置、少有人提的 CLI 行为，以及实用技巧**——这些内容在官方文档里通常不会写。

#### 📝 3. Udemy 模拟题

我还买了 [Udemy 上的 CAPA Mock Exams 课程](https://www.udemy.com/course/certified-argo-project-associate-capa-mock-exams-2025-m/?couponCode=2021PM20)。

- **有助于熟悉题型**
- 但**难度低于**真题
- 很适合**建立信心**，但**别只靠它**

## 🧠 考试形式与体验

真实考试是这样的：

- **90 分钟**
- **60 道选择题**
- **70%** 及格
- 没过可以**免费重考一次**

**大部分题目**是场景题。只靠理论是过不了的，你必须真正**理解 YAML 配置**、**资源之间的关系**，以及**不同用法之间的取舍**。

## 💡 这段旅程里我最喜欢的部分

最有意思的是什么？每次遇到刁钻的 ArgoCD 配置题，我脑子里冒出来的第一反应是：

> 「等等……这东西能不能解决我们当前项目里的那个问题？」

备考 CAPA 让我对「怎么在生产里把 ArgoCD 用得更好」有了**新的视角**。它不只是为了通过考试，而是**学到了第二天上班就能用的实战技能**。

## ✅ 我推荐考吗？

绝对推荐——**前提是你已经在做 GitOps**，或者计划在团队里引入 Argo 工具链。它不是那种「随便考考就能过」的证，但投入 **1–2 个月**的专注准备，你会收获：

- **跨项目的知识**（CD、Rollouts、Workflows、Events）
- **动手写 YAML 和配置的能力**
- 对 **GitOps 原则在实际中如何落地**的更牢固理解
- 以及一张 CNCF 背书的证书 🎉

## 📎 TL;DR — 我的建议

- 从 LFS256 课程开始
- 然后转到 [CNCF GitLab 仓库](https://gitlab.com/cncf-exams/certified-argo-project-associate-capa)，动手写 YAML
- 用 [Paulyu 的指南](https://paulyu.dev/article/capa-study-guide)和 [Al-Hussein 的仓库](https://github.com/Al-HusseinHameedJasim/certified-argo-project-associate)往深里学
- 用 [Udemy 模拟题](https://www.udemy.com/course/certified-argo-project-associate-capa-mock-exams-2025-m/?couponCode=2021PM20)练手，但别依赖它
- 主动学习——把学到的东西用到自己的真实项目里

---

## 总结

- **考试画像很清楚**：90 分钟 60 题、70% 及格、一次免费重考，题量不大但对配置细节的要求不低。
- **准备时间与起点强相关**：已有 Argo CD 实战经验的人，一个月的剩余精力基本都要投给 Workflows、Rollouts、Events。
- **资料优先级**：LFS256 只负责建立全景，CNCF 官方 GitLab 仓库的模拟题最接近真题，社区笔记补的是文档里没有的边角，Udemy 模拟题只能用来练手感。
- **这张证的真正价值不在证书本身**：作者反复强调的收益是「把 ArgoCD 用得更好了」，也就是备考过程倒逼你理解资源之间的引用关系与取舍。
- **适用边界**：已经在做 GitOps 或即将引入 Argo 工具的团队最划算；完全没接触过 Kubernetes 声明式交付的人，先补基础再来。