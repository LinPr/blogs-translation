# Kubernetes 社区会议纪要 - 20160211

> 原文标题：Kubernetes Community Meeting Notes - 20160211
> 原文链接：https://kubernetes.io/blog/2016/02/kubernetes-community-meeting-notes-20160211/
> 发布日期：2016-02-16

---

## 核心要点

- Hasura 演示了 Pangaea：面向应用开发者的微服务打包工具，一条命令即可在本地拉起单节点 Kubernetes（基于 Vagrant + CoreOS 镜像）。
- AWS SIG 在会上成立，起因是社区对 AWS 上运行 Kubernetes 的关注度持续升高。
- 发布自动化由 David McMahon 负责，文档线与官网改版由 John Mulhausen 负责，目标是让文档能从 GitHub 以最小人力自动构建、且由 check-in 触发。
- 1.2 进入 code slush：只接受 bug 修复，不接受大功能与重构；发布标准明确为「为 bug 推迟发布日」。
- 1.3 的规划从「清理 GitHub milestones 使其成为唯一事实来源」开始，并承认 PRD 流程仍处于起步阶段。
- 测试 flake 高峰确认已经结束，此后转入常态化的测试稳定性维护。

## 导读

这是 2016 年 2 月 11 日 Kubernetes 社区周会的原始纪要，主线是「1.2 收尾、1.3 起步」。它回答的问题是：一个即将进入 code slush 的项目，如何同时处理发布、文档、测试和组织结构四件事。会议里的具体结论包括 AWS SIG 的成立、文档站从 Jekyll 迁移到 GitHub Pages 的取向、以及 1.3 规划要把 GitHub milestones 当成唯一事实来源。读完你能拿到的不只是事件清单，还有 2016 年社区如何用 SIG 这种组织形式去承接不断分化的关注点。

---

#### 2 月 11 日——Pangaea 演示、#AWS SIG 成立、发布自动化与文档团队介绍，1.2 更新与 1.3 规划

Kubernetes 贡献者社区大多数周四在 10:00PT 通过视频会议讨论项目状态。以下是最近一次会议的纪要。

记录人：Rob Hirschfeld

- 演示：[Pangaea](http://hasura.io/blog/pangaea-point-and-shoot-kubernetes/) [Shahidh K Muhammed、Tanmai Gopal、Akshaya Acharya]

  - 微服务打包
  - 面向应用开发者
  - 演示位于录像的第 4 分钟处
  - 单节点 Kubernetes 集群——通过 Vagrant + CoreOS 镜像在本地运行
  - 单用户/单系统集群使得可以使用 DNS 集成（与 Compose 不同）
  - 可在本地或云端运行
  - *SIG 报告：*
    - 发布自动化，以及 David McMahon 的介绍
    - 文档与 k8s 官网改版提案，以及 John Mulhausen 的介绍
    - 这将让系统能以最小人力从 GitHub 正确构建文档
    - 将由 check-in 触发
    - 网站样式会更新
    - 希望让写作保持非常轻量
    - 会有一些自动化检查
    - 下周：在社区会议上预览新网站
- [@goltermann] 1.2 发布观察（第 34 分钟处）

  - code slush：不接受大功能或重构
  - 关于发布标准的讨论：我们会为 bug 推迟发布日期
- 测试 flake 高峰已经结束（一次性事件，之后转为维持测试稳定性）
- 1.3 规划（第 40 分钟处）

  - 正在清理 GitHub milestones——它们应当是唯一事实来源。可以用 GitHub 提交 bug
  - 1.2 冲刺期间暂缓相关讨论
  - 框架
    - 日期
    - 优先级排序
    - 反馈
  - 设计评审会议
  - 关于 PRD 流程的一般性讨论——仍处于起步阶段
  - 正在筹备一场贡献者大会
  - Rob 建议跟踪 PRD/经理作者之间的关系
  - 请务必做评审——讨论了人们如何获得 +2 评审权限

想参与 Kubernetes 社区，可以考虑加入我们的 [Slack 频道](http://slack.k8s.io/)、看看 GitHub 上的 [Kubernetes](https://github.com/kubernetes/) 项目，或者加入 [Kubernetes-dev Google 群组](https://groups.google.com/forum/#!forum/kubernetes-dev)。如果你特别热情，可以上面这些都做，并参加下一次社区对话——2016 年 2 月 18 日。请把自己或你想了解的话题加到[议程](https://docs.google.com/document/d/1VQDIAB0OqiSjIHI8AWMvSdceWhnz56jNpZrLs6o7NJY/edit)，并通过加入[这个群组](https://groups.google.com/forum/#!forum/kubernetes-community-video-chat)获得日历邀请。

完整录像已上传 YouTube，收录在不断扩充的 [Kubernetes 社区会议](https://www.youtube.com/playlist?list=PL69nYSiGNLP1pkHsbPjzAewvMgGUpkCnJ)档案中。

> 💡 **译注**：纪要里说的 "+2 评审" 来自 Kubernetes 当时的代码评审惯例：一条 PR 需要两位有权限的评审者留下 `/lgtm` 与 `/approve` 才能合入，且提交者本人不能给自己打 +2。这里之所以要讨论「人们如何获得 +2 权限」，是因为随着贡献者数量暴涨，有权限的人太少会成为合入瓶颈；这也解释了为什么后面会把「清理 milestones、明确 PRD 流程」和评审权限放在同一节 1.3 规划里——它们都是规模变大后暴露的流程问题。

## 总结

- 这是原始周会纪要，主线是 1.2 收尾与 1.3 启动，事件清晰但无分析，适合做时间线索引。
- 1.2 已进入 code slush，只收 bug 修复，发布标准是「为 bug 推迟发布日」——质量优先于日期。
- 组织层面有两个新动作：成立 AWS SIG，以及把发布自动化与文档站改版各自交给明确的负责人。
- 文档线的技术取向值得记住：用 GitHub 作为唯一写作入口、Jekyll 生成、check-in 触发构建、不引入脚本技巧与插件。
- 1.3 的起点是流程治理（GitHub milestones 作为唯一事实来源、PRD 流程、评审权限），而不是排功能。
