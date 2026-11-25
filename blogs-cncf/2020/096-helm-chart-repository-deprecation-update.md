# Helm Chart 仓库弃用进展更新

> 原文标题：Helm Chart Repository Deprecation Update
> 原文链接：https://www.cncf.io/blog/2020/11/05/helm-chart-repository-deprecation-update/
> 发布日期：2020-11-05
> 原文作者：Vic Iglesias

---

## 核心要点

- 弃用的是 `helm/charts` 这个**集中式 Chart 仓库**（不是 Helm 本身）：维护的 Chart 数量从约 100 个涨到 300 以上，PR 与更新量同步上涨，而维护者可投入的时间没有增加。
- 官方同时放出三件自建仓库的工具：**Chart Testing**（对 Chart 的 PR 做 lint 与测试）、**Chart Releaser**（用 GitHub Releases + Pages 托管自己的 Chart 仓库）、以及对应的一组 GitHub Actions。
- 关键节点：2020-11-02 所有未弃用 Chart 的 README 加上「不再更新」说明；11-06 stable 与 incubator 仓库从 Artifact Hub 下架；11-13 关闭 `helm/charts` 的 CI 且不再接受 PR。
- 11-13 之后，旧地址的 Chart 下载会被重定向到 GitHub Pages 上的只读归档，**旧地址可能彻底失效**——依赖这些 Chart 的用户必须在此前找到新位置或接手维护。
- 归档中的 Chart 不会再有 bug 修复与安全补丁，继续使用的风险由使用者自己承担。

## 导读

这篇是 Helm 官方关于 `helm/charts` 仓库退场的时间表说明，回答的是「我依赖的 Chart 接下来会发生什么、我该在什么时候做什么」。它先解释了弃用的动机——Chart 数量三年内翻了三倍而维护者是志愿者，再给出从 11 月 2 日到 11 月 13 日之后的三道分界线，以及每一道线上对应的推荐动作。对集群运维者的实际价值是：这是一次有截止日期的迁移，11 月 13 日之后旧下载地址会被重定向到只读归档，此后不再有任何安全补丁。

---

2019 年，在公布 Helm v2 的支持时间线与生命周期终止（EOL）计划时，[helm/charts GitHub 仓库](https://github.com/helm/charts)的弃用也一并公布了。弃用的主要原因是[仓库维护者](https://github.com/helm/charts/blob/master/OWNERS)的维护成本大幅上升：过去几年里，处于维护状态的 Chart 数量从约 100 个增长到 300 多个，PR 与仓库更新量也随之等比例增长。遗憾的是，尽管我们做了很多自动化评审与维护工作的尝试，维护者能投入的时间并没有增加。

在公布弃用的同时，我们也开始把维护 helm/charts 仓库所用的工具与指引分享出来。对于想自建并维护自己仓库的人，现在可以用这些工具来简化流程：

- [Chart Testing](https://github.com/helm/chart-testing) 为针对你的 Chart 发起的 PR 提供 lint 与测试
- [Chart Releaser](https://github.com/helm/chart-releaser) 提供工具，帮你用 GitHub Releases 与 Pages 托管自己的 Chart 仓库及其产物
- [Testing and Releasing Github Actions](https://github.com/helm?q=chart+action) 用 GitHub Actions 把上面这些工具自动化串起来

有了这些工具，我们已经让许多 Chart [迁移到各自的仓库](https://github.com/helm/charts/issues/21103)继续活跃维护。

## 关键日期与推荐动作

计划经过若干次调整，关于「接下来会发生什么」也有不少困惑与疑问，因此我们整理出关键事件的时间线，以及后续的**推荐动作**：

- 2020 年 11 月 2 日 —— 所有未弃用 Chart 的 README 会加上一条说明，声明它们将不再更新
  - **推荐动作** —— 如果你依赖 Charts 仓库中的某个 Chart，先去找它的新官方位置；如果不存在，考虑接手该 Chart 的维护。
- 2020 年 11 月 6 日 —— stable 与 incubator 两个 Chart 仓库将从 [Artifact Hub](https://artifacthub.io/) 上移除
  - **推荐动作** —— 无。
- 2020 年 11 月 13 日 —— [helm/charts 仓库](https://github.com/helm/chart)的 CI 会被关闭，不再接受新的 Pull Request。
  - **推荐动作** —— 关于把 Chart 迁往新仓库的进行中计划，详见[这个 issue](https://github.com/helm/charts/issues/21103)。
- 2020 年 11 月 13 日**之后** —— 旧地址的 Chart 下载会被重定向到 GitHub Pages 上提供的只读归档。此日期之后，旧地址可能不再可用。
  - **推荐动作** —— 参见[切换到归档的 stable 与 incubator charts](https://helm.sh/docs/faq/#i-am-getting-a-warning-about-unable-to-get-an-update-from-the-stable-chart-repository)的说明。请注意，这些 Chart 将不再获得 bug 修复或安全补丁更新。

> 💡 **译注**：这里被弃用的是「Chart 的集中托管」，不是 Helm 这个包管理器。Helm 客户端会向 `stable` 等仓库地址拉取 `index.yaml` 再下载 tgz 包，仓库下线意味着这条拉取链路失效；官方让旧 URL 重定向到只读归档，是为了让存量 `helm repo add stable` 的用户不至于瞬间报错，但归档等同于冻结快照——这正是「必须自己找新位置」的根本原因。

## 参考资料

- [Charts Repo Deprecation Timeline](https://github.com/helm/charts/issues/23944)
- [Relocation of package history](https://github.com/helm/charts/issues/23850)
- [Request to transition Helm Chart hosting to CNCF](https://github.com/helm/community/issues/114)

---

## 总结

- 弃用对象是 `helm/charts` 集中仓库，动因是 100→300+ 的 Chart 规模与固定不变的维护人力之间的矛盾，与技术路线无关。
- 官方给出的出路是「自建仓库」三件套：Chart Testing 做质量门、Chart Releaser 做发布与托管、GitHub Actions 做自动化；已有大量 Chart 借此迁到各自仓库。
- 时间线是硬约束：11-02 打「不再更新」标记，11-06 从 Artifact Hub 下架，11-13 关 CI 停 PR，此后旧地址重定向到只读归档。
- 最容易踩的坑是把「重定向到归档」误读成「照旧可用」：归档不再有 bug 修复与安全补丁，等于把供应链风险留在原地。
- 迁移动作要提前做：先查 Chart 的新官方位置，找不到就评估接手维护，而不是等 11-13 之后被动接受只读快照。
