# Kubernetes 社区会议纪要 - 20160218

> 原文标题：Kubernetes Community Meeting Notes - 20160218
> 原文链接：https://kubernetes.io/blog/2016/02/kubernetes-community-meeting-notes_23/
> 发布日期：2016-02-23

---

## 核心要点

- skippbox 演示了 kmachine：基于 Docker Machine 分叉而来，复用相同的 endpoint 语义，目标是给 Kubernetes 补一套「machine / compose」式的工具镜像。
- Cluster Ops SIG 在 2 月 19 日（周五）召开启动会，标志着运维侧开始有自己的常设 SIG。
- 官网 k8s.io 改版预览公布：用 GitHub 存放文档、Jekyll 生成站点、100% GitHub Pages，原则是「fork、改、push」，不引入脚本技巧或插件。
- Google 将推出「doc bounty」：为文档做贡献可以换取 GCP 额度，这是当时少见的内容激励手段。
- 会议时区被确认为对亚洲不友好，方案是每月轮换一次，并向 10:00 PT 之前的小幅提前靠拢。
- 官网改版计划在 Kubecon EU 上线，届时只先放出首页预览。

## 导读

这是 2016 年 2 月 18 日 Kubernetes 社区周会的原始纪要。相比前几周，这场的重心从版本发布转向了工具与协作基础设施：一个叫 kmachine 的 CLI 演示、Cluster Ops SIG 的成立、以及官网改版的具体技术选型。它回答的问题是「社区的公共产品（工具、网站、会议时间）该怎么迭代」。其中文档站的选择尤其值得留意——完全依赖 GitHub Pages、拒绝插件，本质上是把可维护性放在了功能丰富度之前。读完你能明白为什么那一代 Kubernetes 文档站看起来朴素却极难挂掉。

---

#### 2 月 18 日——kmachine 演示、Cluster Ops SIG 成立、k8s.io 新官网预览、1.2 更新与 1.3 规划

Kubernetes 贡献者社区大多数周四在 10:00PT 通过视频会议讨论项目状态。以下是最近一次会议的纪要。

- 记录人：Rob Hirschfeld
- 演示（10 分钟）：[kmachine](https://github.com/skippbox/kmachine) [Sebastien Goasguen]
  - 从第 1 分钟开始播放介绍视频
  - 希望为 Kubernetes 打造一套 Docker 工具的镜像版（类似 machine、compose 等）
  - kmachine（从 Docker Machine 分叉而来，因此具有相同的 endpoint）
- 用例（10 分钟）：从第 15 分钟开始
- SIG 报告开场
  - Cluster Ops 启动会于周五召开（[文档](https://docs.google.com/document/d/1IhN5v6MjcAUrvLd9dAWtKcGWBWSaRU8DNyPiof3gYMY/edit)）。[Rob Hirschfeld]
- 时区讨论 [第 22 分钟]
  - 这个时间对亚洲不适用。
  - 考虑轮换——每月一次
  - 可能是 10:00 PT 前后
  - Rob 建议把常规会议稍微提前一点
- k8s.io 官网预览 [John Mulhausen] [第 27 分钟]
  - 用 GitHub 存放文档。你可以 fork 并向站点提交 pull request
  - 会是一个独立的 kubernetes 组织，但不放在代码仓库里
  - Google 会提供「doc bounty」（文档悬赏），做文档可以获得 GCP 额度
  - 使用 Jekyll 生成站点（例如目录 ToC）
  - 原则是 100% GitHub Pages；不用脚本技巧或插件，只需 fork/clone、编辑、push
  - 希望在 Kubecon EU 上线
  - 仅首页预览：<http://kub.unitedcreations.xyz>
- 1.2 发布观察 [T.J. Goltermann] [第 38 分钟]
- 1.3 规划更新 [T.J. Goltermann]
- 参与 GSoC——截止日期 2 月 19 日 [Sarah Novotny]
- 3 月 10 日的会议？[Sarah Novotny]

想参与 Kubernetes 社区，可以考虑加入我们的 [Slack 频道](http://slack.k8s.io/)、看看 GitHub 上的 [Kubernetes 项目](https://github.com/kubernetes/)，或者加入 [Kubernetes-dev Google 群组](https://groups.google.com/forum/#!forum/kubernetes-dev)。如果你特别热情，可以上面这些都做，并参加下一次社区对话——2016 年 2 月 25 日。请把自己或你想了解的话题加到[议程](https://docs.google.com/document/d/1VQDIAB0OqiSjIHI8AWMvSdceWhnz56jNpZrLs6o7NJY/edit)，并通过加入[这个群组](https://groups.google.com/forum/#!forum/kubernetes-community-video-chat)获得日历邀请。

"https://youtu.be/L5BgX2VJhlY?list=PL69nYSiGNLP1pkHsbPjzAewvMgGUpkCnJ"

*-- Kubernetes 社区*

> 💡 **译注**：kmachine「从 Docker Machine 分叉而来，因此具有相同的 endpoint」这句话在讲一个当时很实际的设计约束：Docker Machine 通过可插拔的 driver + endpoint 抽象来创建远程主机（`docker-machine create`、`ls`、`env` 等），分叉意味着 kmachine 能直接复用这套 CLI 语义与驱动体系，上手成本接近零。这也是 skippbox 的策略——不新造一套概念，而是把 Docker 生态里已经被开发者肌肉记忆的操作平移到 Kubernetes 上。同期社区的类似尝试还有 Helm（对 kubectl 的封装），思路一致：用熟悉的接口降低采用门槛。

## 总结

- 这是原始周会纪要，重心从版本发布转向工具与协作基础设施：kmachine 演示、Cluster Ops SIG 成立、官网改版。
- 官网改版的技术选择是「GitHub 存文档 + Jekyll 生成 + 100% GitHub Pages + 不用插件」，优先可维护性而非功能丰富度。
- 激励手段是 Google 的 doc bounty：用 GCP 额度换文档贡献，这在开源内容协作中并不常见。
- 组织层面新增 Cluster Ops SIG，运维侧从「没有归属」变成有常设会议与文档。
- 时区问题被首次正式讨论，结论是每月轮换一次，反映社区已明显全球化。
