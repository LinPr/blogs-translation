# Kubernetes 首门企业培训课程开放报名

> 原文标题：Announcing the First Kubernetes Enterprise Training Course
> 原文链接：https://kubernetes.io/blog/2015/07/announcing-first-kubernetes-enterprise/
> 发布日期：2015-07-00

---

## 核心要点

- Google 的核心基础设施全部跑在 Linux 应用容器上，从 Search 到 Gmail 都是，连 Compute Engine 的 VM 自身也跑在容器里。
- 首门面向企业的正式 Kubernetes 培训由关键贡献者 Mesosphere 组织，7 月 20 日在波特兰 OSCON 开课，为期一天。
- 讲师是 Mesosphere 的 Zed Shaw 与 Michael Hausenblas，内容覆盖应用架构设计、Docker 镜像构建与配置、部署到集群的端到端流程。
- 课程还会讲如何在 Google Container Engine 和 Mesosphere 的 Datacenter Operating System 上部署 Kubernetes 应用与服务。
- 当时项目刚满一周岁、V1 版本计划在 OSCON 发布，早期报名免费但名额有限。

## 导读

这篇是 Kubernetes 1.0 发布前夜的一则公告：项目第一次有了面向企业的正式培训课程，而且不是 Google 自己办，是由关键贡献者 Mesosphere 办的。它回答的问题是「谁来教企业用 Kubernetes」——在 1.0 还没发布的时候，答案是生态伙伴。公告同时暴露了 2015 年的一个事实：同一门课要覆盖 Google Container Engine 和 Mesosphere DC/OS 两套平台，说明容器编排还没定于一尊。读完你能知道当时培训的内容边界（架构、镜像、部署），也能体会「文档与培训先于产品成熟」这个开源项目的常见节奏。

---

2015 年 7 月 8 日，星期三

在 Google，我们依赖 Linux 应用容器来运行核心基础设施。从 Search 到 Gmail，一切都在容器里运行。事实上我们喜欢容器到了这种程度：连 Google Compute Engine 的 VM 本身都跑在容器里！因为容器对业务至关重要，我们一直和社区一起推进许多基础容器技术（从 cgroups 到 Docker 的 LibContainer），甚至决定把 Google 下一代容器调度技术 Kubernetes 放在开源环境下构建。

Kubernetes 项目满一周年，又恰逢我们计划在 OSCON 发布 V1 版本的前夕，我们很高兴地宣布：有史以来第一门正式的、面向企业的 Kubernetes 培训课程，将由 Kubernetes 的关键贡献者 Mesosphere 组织。首期课程由 Mesosphere 的 Zed Shaw 和 Michael Hausenblas 主讲，7 月 20 日在波特兰的 OSCON 举办。[预报名](https://mesosphere.com/training/kubernetes/)对早期报名者免费，但名额有限，请尽早行动！

这门为期一天的课程将涵盖使用 Kubernetes 构建和部署容器化应用的基础知识。课程会带学员走完整个端到端流程：设计 Kubernetes 应用架构、构建并配置 Docker 镜像、把它们部署到 Kubernetes 集群上。学员还会学到在 Google Container Engine 和 Mesosphere 的 Datacenter Operating System 上部署 Kubernetes 应用与服务的要点。

即将开课的 Kubernetes 训练营，是学习如何用 Kubernetes 解决长期存在的部署与应用管理问题的好途径。这只是第一场，我们希望后面还有很多场，并且来自广泛的贡献者群体。

> 💡 **译注**：为什么「首门企业培训由生态伙伴而非 Google 官方开设」值得记一笔？因为 2015 年年中 Kubernetes 还差几个月才到 1.0，官方文档、认证体系、最佳实践都还没成型，而企业要落地就得有人教。把教学交给 Mesosphere 这类关键贡献者，等于承认「产品路线由 Google 主导、落地经验由社区沉淀」这一分工。同一门课同时覆盖 Google Container Engine 与 Mesosphere DC/OS，也说明当时编排层还没有事实标准——课程得同时照顾两套平台，否则招生面太窄。

- [←上一篇](https://kubernetes.io/blog/2015/07/kubernetes-10-launch-party-at-oscon/)
- [下一篇→](https://kubernetes.io/blog/2015/07/how-did-quake-demo-from-dockercon-work/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

- **培训先于产品成熟**。1.0 尚未发布就有了企业培训，说明采用者需要的不是更完整的 API，而是「一条能走通的路」：架构怎么画、镜像怎么建、怎么部署上集群。
- **生态分工在 1.0 前就定了型**。Google 出产品与路线，Mesosphere 这类贡献者出教学与落地经验，这一模式后来演化为认证（CKA/CKAD）与庞大的培训市场。
- **排他性平台叙事还不存在**。一门课同时覆盖 GKE 和 DC/OS，是 2015 年编排市场竞争状态的直接证据；对今天的读者，这是判断「某项技术是否已成标准」的一个参照点。
- **容易被忽略的细节是成本与名额**。早期报名免费、名额有限，这类公告的实际作用是拉需求、验证课程内容，而不是营收。

