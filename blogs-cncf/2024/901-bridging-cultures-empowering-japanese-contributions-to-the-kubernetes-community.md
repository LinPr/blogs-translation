# 跨越文化：赋能日本开发者参与 Kubernetes 社区

> 原文标题：Bridging cultures: empowering Japanese contributions to the Kubernetes community
> 原文链接：https://www.cncf.io/blog/2024/08/21/bridging-cultures-empowering-japanese-contributions-to-the-kubernetes-community/
> 发布日期：2024-08-21
> 原文作者：Xie Ziyi

---

## 核心要点

- Kubernetes Upstream Training Japan 是用日语讲授的上游贡献训练营，从 2019 年开办到 2024 年 5 月已举办 **10** 次，疫情期间也未中断。
- 它解决的是语言与文化门槛：社区协作必须用英语，很多日本开发者「想参与但迈不出第一步」。
- CNCJ（Cloud Native Community Japan）成立于 2023 年 11 月 7 日，是厂商中立论坛，把 CNCF 上游与日本社区、企业、机构连接起来。
- 2024 年 3 月 13 日的首次 CNCJ 活动：50 个名额中 47 人报名，最高 35 人参与，绝大多数人提交了 PR 并推进到合并。
- 从 2024 年起，该训练营成为 CNCJ 下属的 SIG；教材与工作坊录像存放在 `kubernetes-sigs/contributor-playground` 仓库的 `japan/adhoc` 目录。
- 下一场定为 2024 年 8 月 26 日（周一）。

## 导读

开源社区的准入门槛很少写在文档里：它藏在英语会议、藏在 PR review 的措辞、藏在「不知道从哪里问」的犹豫中。这篇来自组织者 Xie Ziyi 的社区投稿，讲的是日本社区如何把这层隐形门槛显性化并拆掉——先办日语训练营，再建厂商中立的 CNCJ，最后把它变成可持续的 SIG。数字不大（10 次活动、35 人单场上限），但路径很清楚，对任何非英语母语社区都有参考价值。

---

*本文是 Xie Ziyi 的社区投稿。他是 Kubernetes Upstream Training Japan 组织者、Cloud Native Community Japan 组织者，以及 NEC Solution Innovators, Ltd. 的软件工程师。*

## 什么是 [Kubernetes Upstream Training Japan](https://kutj.connpass.com/)

Kubernetes Upstream Training Japan 是一门用日语授课的训练课程，介绍向 Kubernetes 社区（也叫上游社区，upstream）做出贡献所需的任务、流程与概念——Kubernetes 是由云原生计算基金会（CNCF）托管的项目——并让学员亲手体验真实的贡献流程。

由于社区成员需要用英语与外国人沟通，对于英语不够好、又面临文化障碍的日本人来说，加入我们这个社区需要很大的勇气。对于那些想加入社区却迈不出第一步的人，我们组织这个活动，就是先在日本创造一个地方，让他们能用日语与本地专家交流，逐步熟悉社区是如何运作的。

这项活动从 2019 年开始，每年举办一到两次，即便在 COVID-19 期间也没有停下；截至 2024 年 5 月，总共举办了 10 次。我们认为这个活动是有意义的，因为我们得以与来自全国各地的人交流，其中一些人正是在这个活动的推动下开始了贡献。从今年起，这项活动成为 [CNCJ（Cloud Native Community Japan）](https://community.cncf.io/cloud-native-community-japan/)下属的 SIG，我们相信它会更有力地推广开源文化。

## 什么是 Cloud Native Community Japan（CNCJ）

CNCJ 成立于 2023 年 11 月 7 日，是一个厂商中立的论坛，用来连接 CNCF 上游与日本社区、企业和机构，在日本推广 CNCF 与云原生技术，并鼓励来自日本的 OSS 贡献与云原生创新。

截至 2023 年 9 月，日本只有一位 CNCF Ambassador，KubeCon + CloudNativeCon 上的日本讲者数量是个位数，也没有与 CNCF 协作的日本社区。因此，来自 CNCF 和日本社区的志愿者共同创立了 CNCJ。

自成立以来，每一场 meetup 和每个 sub-chapter 都聚集了对云原生技术感兴趣的人，让我们得以听到来自各行各业的声音。

> 💡 **译注**：这里提到的「sub-chapter」是 CNCF 社区（community.cncf.io）体系里的一种组织形态——在国家级社区之下再按地区或主题细分的小组。之所以要这样分层：日本的云原生从业者在地理上分散、在企业类型上差异很大（制造业、金融、互联网各有自己的技术栈偏好），一个全国性 meetup 很难同时服务好所有人；拆成 sub-chapter 后，每个小组可以用自己的语言和节奏办活动，而组织资源与 CNCF 的品牌背书仍然是共享的。CNCJ 与训练营的关系也是同理：全国性论坛负责连接上游，SIG 负责具体产出。

## 2024 年 3 月 13 日的回顾活动

[作为 CNCJ 的第一次活动](https://kutj.connpass.com/event/310096/)，我们在 2024 年 3 月 13 日（周三）举办了一场。

授课的是活跃的 maintainer 与 contributor，他们几乎都属于不同的仓库，因而得以分享各自的真实经历，这一点受到了参与者的好评。

今年的活动有大量日本企业员工和学生参加。50 个名额中有 47 人报名，最高同时 35 人参与。他们中的大多数人提交了 PR 并推进到合并，我们收到了很多提问，现场也很热烈。

我们计划继续每年举办一到两次这样的活动，每次也会分享一些新的趋势。

如果你希望收到这些活动的通知，请联系 [CNCJ](https://community.cncf.io/cloud-native-community-japan/) 或 [Kubernetes Upstream Training Japan](https://kutj.connpass.com/) 并注册成为成员。活动一旦排定，你会立刻收到邮件通知。

此外，作为 CNCJ 的 SIG，我们更新了教材和工作坊录像，保存在 [kubernetes-sigs/contributor-playground 的 japan/adhoc 目录](https://github.com/kubernetes-sigs/contributor-playground/tree/master/japan/adhoc)。录像以及预习材料和幻灯片都在同一个目录里，因此无法到场的人可以自行学习，随时观看录像。

## 让日本的云原生社区成长起来

借此，我们希望能帮助更多人加入我们的社区，推动云原生技术在日本的普及，并帮助云原生社区成长。

## 下一场活动：2024 年 8 月 26 日

下一场 Kubernetes Upstream Training Japan 定于 2024 年 8 月 26 日（周一），目前正在招募参与者。参加这次培训，你不仅能了解 Kubernetes 社区，还能通过亲手实践学到具体的贡献方法！

这场活动将是迈出贡献第一步的绝佳机会，你也会得到宝贵的技巧。如果你在日本并且感兴趣，我们期待你的参与！

---

## 总结

- **先降低语言门槛，再谈贡献**：用母语讲清任务、流程与概念，让「想参与但不敢开口」的人先在本地完成第一次 PR。
- **持续比规模重要**：每年一到两次、连续 10 次、跨越疫情，这种稳定性本身就是社区资产。
- **组织形态要能演进**：从独立活动到 CNCJ 下属 SIG，靠的是把教材、录像、预习材料放进 `kubernetes-sigs/contributor-playground`，让经验可复用、可交接。
- **成效指标很朴素**：50 个名额 47 人报名、35 人参与、多数人完成 PR 合并——对训练营来说，「真的提交并合并」比到场人数更能说明问题。
- **可复制的做法**：母语授课 + 本地专家 + 真实仓库实践 + 录像留档，这套组合对任何非英语母语社区都适用。

一句话概括：把「上游贡献」这件听起来遥不可及的事，拆成一场用母语讲的、能当场提交 PR 的训练营，社区就会自己长出来。
