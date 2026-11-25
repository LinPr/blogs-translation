# 2023 中国 Kubernetes 贡献者峰会小记

> 原文标题：A Quick Recap of 2023 China Kubernetes Contributor Summit
> 原文链接：https://kubernetes.io/blog/2023/10/20/kcs-shanghai/
> 发布日期：2023-10-20
> 原文作者：Paco Xu (DaoCloud), Michael Yao (DaoCloud)

---

## 核心要点

- 2023 年 9 月 26 日，KubeCon + CloudNativeCon + Open Source Summit China 开幕首日，近 50 名贡献者聚在上海参加 Kubernetes 贡献者峰会，这是疫情三年后中国首次线下聚会。
- 峰会安排了三场技术分享：sig-multi-cluster（Karmada 维护者 Hongcai Ren）、helmfile（yxxhero）、sig-scheduling（william-wang）。
- 按 CNCF CTO Chris Aniszczyk 在 9 月 26 日 keynote 上给出的数据，中国贡献者占贡献者总数的 9%、贡献量占整体的 11.7%，全球排名第二。
- 官方自己也提示这组数据大概率低估了中国贡献：不少贡献者通过 VPN 参与，地理位置在统计里无法准确体现。
- SIG-Node Chair Sergey Kanzhelev 录制了招募视频，Kevin Wang 主持 Unconference 讨论，话题覆盖多集群管理、调度、弹性与 AI。

## 导读

这是一篇活动记录，不是技术提案：它回答的是「一场线下贡献者峰会到底发生了什么、来的人是谁、中国贡献者在 CNCF 生态里处于什么位置」。文中最值得留意的是那组统计数字以及官方对它的自我修正——9% 与 11.7% 是下限而非上限。读完你能知道贡献者峰会的议程结构（欢迎辞、自我介绍、技术分享、Unconference），以及如果要参与社区，可以顺着哪些 SIG 和渠道切进去。

---

2023 年 9 月 26 日，[KubeCon + CloudNativeCon + Open Source Summit China 2023](https://www.lfasiallc.com/kubecon-cloudnativecon-open-source-summit-china/) 开幕首日，近 50 名贡献者聚在上海，参加 Kubernetes 贡献者峰会。

这是疫情三年之后，中国首次举办线下聚会。

## 一场愉快的见面会

活动由来自华为云的 [Kevin Wang](https://github.com/kevin-wangzefeng)（KubeCon 联合主席之一）与来自 Giant Swarm 的 [Puja](https://github.com/puja108) 致欢迎辞开场。

开场致辞之后，贡献者们逐一做了简短自我介绍。大部分参会者来自中国，也有一些贡献者是专程从欧洲和美国赶来的。到场的有来自 Microsoft、Intel、华为等公司的技术专家，也有 DaoCloud 这样的新生力量。不管说的是带欧洲口音还是美国口音的英语，也不管对话是用地道中文进行的，房间里始终笑声不断、气氛热烈。那种氛围是舒适、愉快、尊重，还带着一点期待。过去的贡献把大家拉近，彼此的认可与共同的成果让这次线下聚会成为可能。

到场的贡献者不再只是 GitHub ID，而变成了鲜活的面孔。从坐在一起合影，到互相猜「谁是谁」，一个松散连接的集体浮现出来。这个团队结构松散、自由散漫，却是为了共同的梦想而建立的。

俗话说，「种瓜得瓜，种豆得豆」。每一份努力都被认真记录在 Kubernetes 社区的贡献里。无论时间过去多久，社区都不会抹去那些闪光的痕迹。光芒可以在你的 PR、issue 或评论里看到，也可以在聚会照片里的笑脸上看到，还可以在贡献者之间口口相传的故事里听到。

## 技术分享与讨论

接下来是三场技术分享：

- [sig-multi-cluster](https://github.com/kubernetes/community/blob/master/sig-multicluster/README.md)：Karmada 维护者 [Hongcai Ren](https://github.com/RainbowMango) 介绍了这个 SIG 的职责与角色定位。他们专注于设计、讨论、实现和维护与多集群管理相关的 API、工具与文档。集群联邦（Cluster Federation）是 Karmada 的核心概念之一，也属于他们的工作范围。
- [helmfile](https://github.com/helmfile/helmfile)：来自 [GitLab](https://gitlab.cn/) 的 [yxxhero](https://github.com/yxxhero) 讲解了如何以声明式方式部署 Kubernetes manifest、定制配置，以及如何利用 Helm 的最新特性，包括 Helmfile。
- [sig-scheduling](https://github.com/kubernetes/community/blob/master/sig-scheduling/README.md)：来自华为云的 [william-wang](https://github.com/william-wang) 分享了 SIG Scheduling 近期的更新与未来计划。这个 SIG 负责设计与 Pod 调度相关组件的开发与测试。

分享环节之后，现场播放了 SIG-Node Chair [Sergey Kanzhelev](https://github.com/SergeyKanzhelev) 录制的贡献者招募视频。目的是鼓励更多人加入 Kubernetes 社区，并特别点出了热门的 SIG-Node。

最后，Kevin 主持了一场 Unconference 集体讨论，话题涵盖多集群管理、调度、弹性、AI 等。Unconference 会议的详细纪要见 <https://docs.qq.com/doc/DY3pLWklzQkhjWHNT>。

## 中国贡献者数据

贡献者峰会在上海举办，90% 的参会者是中国人。在云原生计算基金会（CNCF）生态里，来自中国的贡献持续增长。目前的情况是：

- 中国贡献者占贡献者总数的 9%。
- 来自中国的贡献量占整体贡献量的 11.7%。
- 按贡献量计算，中国全球排名第二。

#### 说明：

数据来自云原生计算基金会 CTO Chris Aniszczyk 于 2023 年 9 月 26 日所做的 KubeCon 主题演讲。这组数字很可能低估了中国的贡献。很多中国贡献者使用 VPN，在统计里未必能准确体现为来自中国。

Kubernetes 贡献者峰会是一个包容性的聚会，欢迎所有社区贡献者，包括：

- 新贡献者
- 现有贡献者
  - 文档
  - 代码
  - 社区管理
- 子项目成员
- Special Interest Group（SIG）/ Working Group（WG）成员
- 活跃贡献者
- 偶尔参与的贡献者

> 💡 **译注**：为什么「贡献者 9%、贡献量 11.7%」这两个数字要分开看？人数占比衡量的是「有多少人在参与」，贡献量占比衡量的是「投入了多少工作量」，后者更高意味着单个人的产出强度更大。而官方补充的 VPN 说明指向一个更根本的问题：CNCF 的贡献统计主要靠 GitHub 账号与提交记录做地理归属，一旦访问路径经过代理，归属就会失真——所以这两个数字应当被理解为下限。

## 致谢

我们要感谢本次活动的组织者：

- [Kevin Wang](https://github.com/kevin-wangzefeng)，KubeCon 联合主席，Kubernetes 贡献者峰会的负责人。
- [Paco Xu](https://github.com/pacoxu)，积极协调场地、餐饮，邀请来自中国及海外的贡献者，并建立微信群收集议程话题。他们还通过[会前与会后的公告](https://github.com/kubernetes/community/issues/7510)分享了活动的细节。
- [Mengjiao Liu](https://github.com/mengjiao-liu)，负责组织、协调并推动与峰会相关的各项事宜。

我们也向所有参加上海中国 Kubernetes 贡献者峰会的贡献者表示感谢。你们对 Kubernetes 社区的投入与承诺弥足珍贵。让我们一起继续拓展云原生技术的边界，塑造这个生态的未来。

本文是[原文](https://www.kubernetes.dev/blog/2023/10/20/kcs-shanghai/)的镜像。

---

## 总结

- **这场峰会的意义在「线下」二字**：疫情期间社区协作完全搬到 GitHub 与视频会议，贡献者彼此只是 ID；峰会做的第一件事是让 ID 变成面孔，这在后续跨公司协作里的价值很难量化，但确实是社区维护的隐性成本项。
- **议程结构值得照抄**：欢迎辞 → 每人自我介绍 → 2–3 场 SIG/项目技术分享 → 招募视频 → Unconference 自由议题。这个顺序先建立人际连接，再谈技术，最后用开放议题收集真实诉求。
- **9% 与 11.7% 是下限**：贡献量与人数占比的差值说明中国贡献者的单人产出高于平均水平，而 VPN 导致的地理归属失真意味着真实占比只会更高。
- **想参与就从 SIG 进门**：文中出现的 sig-multi-cluster、sig-scheduling、sig-node 都是明确的入口，各自有 README、例会与 Slack 频道；贡献者峰会本身对「偶尔参与的贡献者」也开放。
- **KubeCon 的主题演讲数据可以直接引用，但要带上口径**：Chris Aniszczyk 的统计截止到 2023 年 9 月 26 日，引用时连同「可能低估」这一说明一起给，比只抛一个百分比更诚实。
