# Kubernetes 社区会议纪要 - 20160128

> 原文标题：Kubernetes Community Meeting Notes - 20160128
> 原文链接：https://kubernetes.io/blog/2016/02/kubernetes-community-meeting-notes-20160128/
> 发布日期：2016-02-02

---

## 核心要点

- 1.2 版本目标在 3 月初发布，代码冻结（code slush）期间不接受大功能与重构，但发布日期会为 bug 让路。
- 发布节奏被明确为「约每 3 个月一次」，遗留痛点是构建稳定性仍不达标，且社区找不到统一的发布日程入口。
- 会上宣布 Release Manager 由 David McMahon 担任、Testing SIG 由 Ike McCreery 领导，并启动了每周二 10:30 PT 的 SIG Testing 会议。
- Deis 演示了基于 Kubernetes 的 PaaS 能力：源码到镜像、滚动升级与回滚，管理面板（dashboard）还在开发中，Helm 只是对 kubectl 的封装。
- 测试不稳定（flaky test）被当作一次性的高峰来治理：Google 内部每天开例会，并投入 3–4 人专门处理，之后转为长期维持测试稳定性。
- 行动项集中在可发现性上：发布日程信息先靠邮件/Slack 找 TJ，1.3 起补 Twitter、Wiki、GitHub Milestones 三条通道；每个 SIG 需要指定记录人。

## 导读

这是 Kubernetes 贡献者社区周会（当时是每周一次的视频会议）在 2016 年 1 月 28 日的原始纪要。它回答的是「v1.2 发布前夜，这个项目在哪些事情上卡住了」，结论相当朴素：功能不是瓶颈，构建稳定性、发布日程的透明度、以及测试的易用性才是。会议里能读到大量只有参与者才说得出的细节——发布节奏实际是每 3 个月一次、Google 派了 3–4 个人专职压 flaky test、社区想给 label 写一份「这个标签是干什么的」文档。读完你会看到 v1.2 之前社区的优先序是如何被一条条行动项（AI）固定下来的。

---

#### 1 月 28 日——1.2 发布更新、Deis 演示、flaky test 高峰与 SIG

Kubernetes 贡献者社区每周通过视频会议讨论一次项目状态。以下是最近一次会议的纪要。

记录人：Erin Boyd

- 讨论代码冻结/代码缓行（code freeze / code slush）的流程（TJ Goltermann）
  - 假期期间代码进度放缓（针对 1.1）
  - 大约每 3 个月发布一次
  - 构建稳定性仍然缺失
  - 透明度问题（Bob Wise）
    - Sarah 在 1 月 25 日（周一）发出邮件，号召大家参与贡献
      - 大家的担忧集中在发布日期公布、发布日程的理解等方面
  - 发布日期定在 3 月初
    - 在哪里能找到带已承诺功能的发布日程信息？
      - 1.2：发邮件或通过 Slack 找 TJ
      - 1.3：正在建立更好的机制向社区传达
        - Twitter
        - Wiki
        - GitHub Milestones
  - 如何更好地传达 SIG 中发现的问题
    - 行动项：大家需要把发现的问题摘要发到 kubernetes-dev@ 邮件列表
    - 行动项：每个 SIG 都需要一位记录人
- 发布规划与发布测试
  - Testing SIG 负责人 Ike McCreery
    - 同时也在 Google 的测试基础设施团队
    - 让社区能够接入测试框架
      - 联邦式测试（federated testing）
  - Release Manager 为 David McMahon
    - 有人提议把他介绍到社区会议上
- 演示：Jason Hansen（Deis）
  - 实现了简单的 REST API 来与平台交互
  - Deis 托管应用（部署方式）
    - 源码 -> 镜像
    - 滚动升级 -> 回滚
    - 行动项：Jason 会提供幻灯片与笔记
      - 幻灯片：<https://speakerdeck.com/slack/kubernetes-community-meeting-demo-january-28th-2016>
      - Alpha 信息：<https://groups.google.com/forum/#!topic/deis-users/Qhia4DD2pv4>
    - 正在增加一个管理组件（dashboard）
    - Helm 是对 kubectl 的封装
- 测试
  - 呼吁社区参与
  - 需要了解社区遇到的摩擦点
    - 更好的文档
    - 更好地沟通「事情应该怎样工作」
  - 在 Google 内部，每天都在开会解决测试 flake
  - 已启动 SIG Testing 会议（每周二 10:30 am PT）
  - 所有人都想要这件事，但没人愿意投入时间把它做出来
    - Google 正在为此投入人力（3–4 人，可能更多）
  - [https://groups.google.com/forum/?hl=en#!forum/kubernetes-sig-testing](https://groups.google.com/forum/?hl=en#%21forum/kubernetes-sig-testing)
- 打标签的最佳实践
  - 有没有构建在这些标签之上的工具可以利用
  - 行动项：产出一份说明标签含义与用途的文档（创建文档）
    - Help Wanted 标签——适合新加入的社区成员
    - 按团队与领域对标签分类
      - 用户体验、测试基础设施等
- SIG Config（与部署无关）
  - 对 ansible 之类的工具有没有兴趣
- SIG Scale 会议（Bob Wise 与 Tim StClair）
  - 为了让测试通过，与性能 SLA 相关的测试被放宽了
    - 暴露了流程问题
    - 行动项：起草一份提案，用于在改动对系统关键的部分时发出通知（Bob Wise / Samsung）
      - 建立一份最佳实践，把一组常量放到文档完善的位置

想参与 Kubernetes 社区，可以考虑加入我们的 [Slack 频道](http://slack.k8s.io/)、看看 GitHub 上的 [Kubernetes 项目](https://github.com/kubernetes/)，或者加入 [Kubernetes-dev Google 群组](https://groups.google.com/forum/#!forum/kubernetes-dev)。如果你特别热情，可以上面这些都做，并参加下一次社区对话——2016 年 2 月 4 日。请把自己或你想了解的话题加到[议程](https://docs.google.com/document/d/1VQDIAB0OqiSjIHI8AWMvSdceWhnz56jNpZrLs6o7NJY/edit)，并通过加入[这个群组](https://groups.google.com/forum/#!forum/kubernetes-community-video-chat)获得日历邀请。

完整录像已上传 YouTube，收录在不断扩充的 [Kubernetes 社区会议](https://www.youtube.com/playlist?list=PL69nYSiGNLP1pkHsbPjzAewvMgGUpkCnJ)档案中。

> 💡 **译注**：这场会议里反复出现的 "AI" 不是人工智能，而是 **Action Item**（行动项）的缩写——社区周会的惯例是把每个结论落成一条可跟进的行动项，并指定负责人。理解这一点才能读懂纪要的结构：会议不是在做决策宣讲，而是在把「谁在什么时间之前做什么」逐条记录下来。同样，"code slush" 是介于正常开发与 code freeze 之间的缓冲期：只接受 bug 修复和小改动，不接受大功能与重构，目的是让发布分支先稳定下来。

## 总结

- 这是一份原始周会纪要，信息密度高但不成体系，适合当作 2016 年 1 月底项目状态的快照。
- 1.2 的发布日期定在 3 月初，节奏约每 3 个月一次；冻结期只收 bug 修复，且发布日期会为 bug 让路——说明此时社区更看重质量而非准时。
- 最暴露短板的两件事是「构建稳定性缺失」和「发布日程找不到统一入口」，后者在 1.3 才计划用 Twitter、Wiki、GitHub Milestones 三处补齐。
- 测试 flake 被当作一次性高峰处理（Google 投入 3–4 人、每日例会），随后转成常态化的测试稳定性维护。
- Deis 的演示说明了当时 PaaS 层在 Kubernetes 上能做到什么：源码到镜像、滚动升级与回滚已可用，管理面板仍在开发，Helm 只是 kubectl 的包装层。
