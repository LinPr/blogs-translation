# 2026 年 28 个 Kubernetes 学习资源：从入门到持续跟进

> 原文标题：Top 28 Kubernetes resources for 2026: Learn and stay up-to-date
> 原文链接：https://www.cncf.io/blog/2026/01/19/top-28-kubernetes-resources-for-2026-learn-and-stay-up-to-date/
> 发布日期：2026-01-19
> 原文作者：Nick Haven（Fairwinds）

---

## 核心要点

- 学习顺序应当是「官方教程 → 浏览器沙箱 → 路线图 → 认证考纲 → 播客/社区」，先建立心智模型和词汇表，再动手碰集群。
- 清单按用途分成七组：官方基础教程、动手实验与沙箱、学习路线图与考纲、播客、精选清单与视频、社区（论坛/聊天/活动）、进阶资料。
- 播客被单独列出 8 个节目，覆盖 K8s 新闻、平台工程、Day-2 运维、开源数据、边缘计算——定位是通勤与上下文切换时的低带宽输入。
- 浏览器沙箱（Play with Kubernetes、Killercoda、KodeKloud）的价值在于「可丢弃」，练错一条命令不需要重装环境。
- CKA/CKAD/CKS 的考纲本身就是技能清单，可以当地图用来判断下一步补什么，而不必真的去考试。
- 进阶方向（GitOps、IDP、AI/ML 工作负载）的入口集中在 CNCF YouTube、KubeFM 与 Data on Kubernetes Community。

## 导读

这是一份面向「2026 年该看什么」的 Kubernetes 学习资源清单，作者按学习阶段而不是按资源类型分组，从完全新手到已经在生产环境跑负载的工程师都能找到入口。它的取舍标准是「耐用 + 高信噪比」：不给一次性爆款文章，只留官方文档、长期维护的仓库、还在更新的播客和真人聚集的社区。读完你会拿到一条明确的推进路径——什么时候该看教程、什么时候该开沙箱、什么时候该去 Slack 里问人，以及进阶阶段该盯哪几个信息源。

---

云原生社区正在蓬勃发展，而 Kubernetes 在其中起了很大作用。在这个开源生态里，从业者不断分享知识、工具和来自第一手经验的教训，帮助别人少走弯路。

无论你的目标是打好基础、跟上最新版本与模式、构建内部开发者平台（Internal Developer Platform，IDP），还是在 Kubernetes 上跑人工智能（AI）/ 机器学习（ML）负载，可用资源都多到没人能全部跟上。本指南面向刚接触 Kubernetes 的工程师，也面向已经在生产环境部署和维护负载的人。它是一份经过筛选的清单：那些耐用、高信噪比、值得去听、去看、去讨论 K8s 与云原生生态不同侧面的地方，按「基础 → 进阶运维 → 社区资源」的顺序组织。

### 从基础开始

如果你是全新的新手，先把「基础」和「实验」两部分过完，再去操心考试或听播客。它们能在你碰集群之前先帮你建立基本的心智模型和词汇表。

1. [Kubernetes Basics（官方教程）](https://kubernetes.io/docs/tutorials/)：由项目 maintainer 提供的交互式浏览器教程，带你走一遍核心概念和简单实验。
2. [Kubernetes Course（Udemy）](https://www.udemy.com/course/kubernetes-getting-started/)：如果你更喜欢有人带的视频形式，这是一门短小、结构化的课程，可以巩固基础。

### 进入动手实验与沙箱

核心概念弄清楚之后，就在安全、可丢弃的环境里练真实命令。

1. [Play with Kubernetes](https://training.play-with-kubernetes.com/kubernetes-workshop/)：免费的浏览器 playground，可以临时起集群做实验，本地什么都不用装。
2. [Killercoda Kubernetes Scenarios](https://killercoda.com/playgrounds/scenario/kubernetes)：交互式实验平台，带浏览器终端和引导式场景，覆盖 Pod、Deployment、Service、网络与排障。
3. [KodeKloud Kubernetes Labs](https://kodekloud.com/studio/labs/kubernetes?ref=kodekloud.com)：动手实验与 playground，包括
4. 与 [Certified Kubernetes Administrator（CKA）](https://training.linuxfoundation.org/certification/certified-kubernetes-administrator-cka/)、[Certified Kubernetes Application Developer（CKAD）](https://training.linuxfoundation.org/certification/certified-kubernetes-application-developer-ckad/)、[Certified Kubernetes Security Specialist（CKS）](https://training.linuxfoundation.org/certification/certified-kubernetes-security-specialist/) 对齐的环境，可以在贴近真实的集群里跑真实命令。

> 💡 **译注**：把沙箱排在考试前面是有代价的选择——沙箱不给你证书，只给你「把集群搞坏再修好」的经验。而 Kubernetes 的多数坑（调度不上、Service 选不到 Pod、CNI 不通）都不是知识题而是操作题，只有亲手弄坏过一次，才会在排障时形成条件反射。反过来，先背考纲再动手的人往往能答对题，却在真实集群前面卡住。

### 研究学习路线图、指南与考试

这些东西帮你决定「下一步学什么」，而不是在各个话题之间随机弹跳。

1. [Kubernetes Roadmap](https://roadmap.sh/kubernetes)：社区维护的可视化路线图，从基础一直铺到安全、可观测性、网络等进阶领域。
2. [How to Learn Kubernetes in 2025](https://devopscube.com/learn-kubernetes-complete-roadmap/)：一份分步指南，给出核心概念、实验和配套工具的建议顺序，便于你拼出一份连贯的自学计划。
3. CKA/CKAD/CKS：CNCF 的考试大纲与手册定义了每个认证的考察领域与能力要求，同时可以当技能清单来用。

### 用播客跟进

通勤或切换上下文时，用这些节目巩固概念、听真实世界的故事。

1. [Kubernetes Podcast from Google](https://kubernetespodcast.com/)：长播节目，有来自 Kubernetes 社区的嘉宾洞见，也有近期版本与活动的新闻和评论。
2. [Kubernetes Bytes](https://podcasts.apple.com/us/podcast/kubernetes-bytes/id1580068566)：聚焦 Kubernetes 与云原生话题，常深入平台工程、运维与生态项目。
3. [Day Two DevOps](https://packetpushers.net/podcast/day-two-devops/)：与技术负责人聊现代 DevOps，覆盖自动化、安全、网络和 Day-2 关注点。
4. [Software Defined Talk](https://www.softwaredefinedtalk.com/episodes)：更宽口径的企业软件与云节目，Kubernetes、DevOps、Serverless、安全是常见话题。
5. [Open||Source||Data](https://podcasts.apple.com/us/podcast/open-source-data/id1530428904)：通过与开发者、监管者和学者的对话探讨开源数据、软件与 AI，对数据密集型的 K8s 负载有用。
6. [DevOps and Docker Talk](https://podcast.bretfisher.com/)：覆盖 DevOps、云管理、系统管理话题，以及 Docker、Kubernetes、Swarm 等容器工具。
7. [The Deep Edge Podcast](https://www.buzzsprout.com/1010419)：讨论支撑更进阶边缘场景的云原生与网络技术。
8. [Cloud Native Engineering](https://feeder.co/discover/184933d887/cncf-io)：汇集云原生生态的新闻、活动与深度内容，经常覆盖 Kubernetes 及相关 CNCF 项目。

### 探索精选清单、视频与进阶话题

等你上手之后，这些资源能帮你扩展到生产实践和专用负载。

1. [Awesome Kubernetes](https://github.com/ramitsurana/awesome-kubernetes)：一份长期维护的「awesome list」，收集 Kubernetes 学习材料、文档、教程、工具和博客。
2. [CNCF YouTube 频道](https://www.youtube.com/@cncf)：发布 KubeCon 会议场次与精华剪辑、Cloud Native Live 直播，以及关于 Kubernetes、GitOps、策略即代码的简短讲解。
3. [KubeFM](https://kube.fm/)：提供关于在生产环境运行和扩展 Kubernetes 的专家观点、成功案例和失败案例。
4. [Data on Kubernetes Community](https://dok.community/)：聚焦在 Kubernetes 上运行数据密集型、有状态和 AI/ML 负载，内容常与直播场次和演讲关联。

### 参与：社区、聊天与活动

当你开始构建和运维集群时，向别人学习是提升知识最快的路径之一。下面这些地方就是干这个的。

### 论坛与问答

1. Reddit：[/r/kubernetes/](https://www.reddit.com/r/kubernetes/) 和 [/r/devops/](https://www.reddit.com/r/devops/) 最适合架构辩论和快速问答。
2. X（原 Twitter）：[@kubernetesio](https://x.com/kubernetesio) 和 [@learnk8s](https://x.com/learnk8s) 是很好的 Kubernetes 资源。
3. Bluesky：[@kelseyhightower.com](https://bsky.app/profile/kelseyhightower.com) 和 [@cncf.io](https://bsky.app/profile/cncf.io) 都是活跃且有信息量的账号。

### 实时聊天

1. Discord：[Kubernetes @ Home](https://k8s-at-home.com/) 和 [k8s/openshift](https://discord.com/invite/3F5nvYK) 有围绕最佳实践、homelab 实验、集群配置与排障的活跃讨论。
2. Slack：[CNCF Slack](https://slack.cncf.io/) 用于项目/SIG 讨论，[DevOpsChat](https://www.devopschat.co/community/register) 面向更宽的 DevOps/SRE，[Fairwinds OSS Community](https://fairwindscommunity.slack.com/join/shared_invite/zt-3ki8tr7tv-rLECXXzthoD4L7bDVxVzpg#/shared-invite/email) 关注 Kubernetes 治理与成本话题。

### 聚会与活动

1. [Kubernetes Meetups](https://www.meetup.com/topics/kubernetes/)：世界各地的本地云原生、DevOps、Kubernetes 聚会，有演讲、闪电分享和社交环节。找一个离你近的。
2. [Kubernetes Community Days（KCD）](https://www.cncf.io/kcds/)：CNCF 支持的区域性、社区自办会议，常有 AI/ML 平台、Data on Kubernetes、平台工程、MLOps 等专场。
3. [KubeCon + CloudNativeCon](https://events.linuxfoundation.org/about/calendar/?_sft_lfevent-category=kubecon-cloudnativecon-cncf-events)：CNCF 的旗舰活动，有数百场 Kubernetes 与云原生演讲，大部分之后也会放到 YouTube 上。

### 深化你的 Kubernetes 专长

如果你对安全、成本优化和护栏方面的实战经验感兴趣，也可以看看我们的资源库。它们聚焦实用、生产级的 Kubernetes 运维与治理。

- [电子书：How to Build Better Cluster Security Through Smart Add-On Management](https://www.fairwinds.com/kubernetes-security-add-on-management)
- [博客：AI Runs Best On Cloud Native—But Who's Managing the Kubernetes Platform?](https://www.fairwinds.com/blog/ai-cloud-native-managing-kubernetes-platform)
- [电子书：Lessons Learned from a Decade of Managing K8s](https://www.fairwinds.com/ebook-lessons-learned-from-a-decade-of-managing-k8s)
- [博客：The Benefits of Using an Open Source IDP Design On AWS](https://www.fairwinds.com/blog/benefits-open-source-idp-design-aws)

如果你更想把精力放在构建和改进应用上，而不是集群升级、add-on 和安全补丁，可以[联系我们](https://calendly.com/melissa-fairwinds/30min?__hstc=91154437.4224623da34aa179dfa3b327a9c02dfb.1763141925180.1764879758103.1764881854680.8&__hssc=91154437.1.1764959517974&__hsfp=3440324983&hsCtaTracking=a849dc40-48e5-423e-9ef4-d3a89514017c%7Cacea6f44-9875-48e7-a0e8-09347c53b443&month=2025-12)，了解面向关键业务负载的托管 Kubernetes 服务。

---

## 总结

- **顺序比清单本身更重要**：同一份资源按「心智模型 → 动手 → 路线图 → 社区」排列，学习效率远高于按热度乱读；这也是作者把两份基础教程放在 28 项最前面的原因。
- **沙箱是被低估的一环**：Play with Kubernetes、Killercoda、KodeKloud 提供的是可丢弃集群，练错的成本接近零，这是本地 minikube 很难替代的体验。
- **考纲当清单用，不一定当考试用**：CKA/CKAD/CKS 的能力域划分本身就告诉你「一个生产级 K8s 工程师需要覆盖哪些面」，可以直接拿来自查盲区。
- **播客和社区解决的是「跟进」问题**：版本发布、API 废弃、生态新项目这些变化，靠读书是跟不上的，得靠订阅式输入。
- **进阶内容的三大入口**：GitOps 与 IDP 看 CNCF YouTube 与 KubeFM，AI/ML 与有状态负载看 Data on Kubernetes Community，厂商侧的实践看各家资源库（本文由 Fairwinds 投稿，末段为其自有资料）。
- 一句话概括：把 28 个链接用成一条路径，而不是一份书签收藏夹。
