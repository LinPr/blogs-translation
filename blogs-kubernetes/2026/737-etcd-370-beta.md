# etcd 3.7.0-beta.0 发布

> 原文标题：Announcing etcd 3.7.0-beta.0
> 原文链接：https://kubernetes.io/blog/2026/05/20/etcd-370-beta/
> 发布日期：2026-05-20
> 原文作者：SIG-etcd Leads

---

## 核心要点

- etcd v3.7.0 首个 beta 发布，核心是长期被请求的 **RangeStream**：大结果集按块流式返回，延迟与缓冲内存变得可预测。
- v3.7 是**第一个 100% 跑在 v3store 上**的版本，v2store 最后残迹（discovery、bootstrap、v2 请求、v2 client）全部移除，同时清掉多个已废弃的实验性 flag。
- 依赖同步升级到 bbolt v1.5.0 与 raft v3.7.0。
- **etcd v3.4 已于 2026 年 5 月 15 日 EOL**，5 月底可能还有最后一个安全补丁，之后不再更新。
- 按社区支持策略只维护最近两个小版本（v3.6 与 v3.5），v3.5 将在 v3.7.0 正式版发布后继续支持 1 年。
- RC 与正式版预计在 6 月、可能延至 7 月初发布；项目明确表示需要用户测试 beta 并报问题。

## 导读

etcd 的迭代节奏一向克制，v3.7 算是一次「攒了两代」的交付：一边补上用户喊了很久的 RangeStream，让读大结果集不再受制于整包内存；一边把 v2store 的最后一点残留清干净，第一次做到完全跑在 v3store 上。清理的代价是潜在的破坏性变更，尤其是那些还没升到 v3.6.11 的集群。同时这个 beta 也正式划定了 v3.4 的生命周期终点。下面逐项说明新特性、移除项与升级窗口。

---

SIG-Etcd 宣布 [etcd v3.7.0 首个 beta 版本](https://github.com/etcd-io/etcd/releases/tag/v3.7.0-beta.0) 已可用。这个流行的分布式数据库、也是 Kubernetes 关键组件的新版本，包含了长期被请求的 RangeStream 特性，以及对多个历史遗留组件与接口的重构与清理。v3.7 将带来更好的安全性、更强的运维可靠性，以及处理大结果集时更好的体验。

不过首先，项目需要用户来测试这个 beta。你可以在这里获取 v3.7.0-beta.0：

- [源代码](https://github.com/etcd-io/etcd/archive/refs/tags/v3.7.0-beta.0.tar.gz)
- [二进制文件](https://github.com/etcd-io/etcd/releases/download/v3.7.0-beta.0/etcd-v3.7.0-beta.0-linux-arm64.tar.gz)
- [官方容器镜像](https://console.cloud.google.com/artifacts/docker/etcd-development/us/gcr.io/etcd/sha256:b121286da5bfd4de3596e436e449da44e5a31314a6eb19780a6fc477410c8dfa)

请试用，并在 [etcd 仓库](https://github.com/etcd-io/etcd/issues)中报告问题。

这个 beta 也决定了 3.4 版本的 EOL 时间。

## RangeStream

在 etcd v3.6 及更早版本中，处理返回大结果集的请求是件棘手的事。客户端或发起请求的应用不得不等完整结果集就绪，导致延迟和内存使用都不可预测。[RangeStream RPC](https://github.com/kubernetes/enhancements/tree/master/keps/sig-etcd/5966-etcd-range-stream) 让调用方应用可以分块接收结果集，从而降低延迟，并让缓冲区的内存占用变得更可预测。

RangeStream 的大部分工作是由一位相对较新的 etcd 贡献者 [Jeffrey Ying](https://github.com/jefftree) 完成的，他是 Google 的软件工程师。新贡献者也能对 etcd 的发展产生实质影响。

> "我一直对数据库内部实现着迷，而构建 RangeStream 是一个绝佳的机会，用来解决我们在 Kubernetes 生产环境中遇到的一个瓶颈。这也是一次跨项目协作、整体改善生态的完美机会。作为新贡献者进入 etcd 有一定学习曲线，但社区非常欢迎新人。项目负责人对我的想法非常开放，帮助我快速迭代，同时保持着项目对可靠性和代码质量的高标准。" Jeffrey 说。

如何在 [gRPC 调用](https://etcd.io/docs/v3.7/learning/api/#rangestream)和 [etcdctl](https://etcd.io/docs/v3.7/dev-guide/interacting_v3/#read-keys) 中使用 RangeStream 的说明，可以在 etcd 文档中找到。用户应当为自己的应用试用它。

下图对比了两种读取大结果集的方式：

{{< figure src="/images/posts/kubernetes/737-etcd-370-beta/01-range-stream.svg" caption="Range 要等服务端备齐完整结果集才返回，RangeStream 则按块推送，客户端的缓冲内存从「取决于结果集大小」变成「取决于块大小」。" >}}

## 移除 v2store

etcd v2store 的最后残迹已在 v3.7 中移除，这使它成为第一个 100% 运行在 v3store 上的版本。涉及的包括 [discovery](https://github.com/etcd-io/etcd/pull/20109)、[bootstrap](https://github.com/etcd-io/etcd/issues/20187)、[v2 请求](https://github.com/etcd-io/etcd/pull/21263)以及 [v2 client](https://github.com/etcd-io/etcd/pull/20117)。团队还移除了多个[已废弃的实验性 flag](https://github.com/etcd-io/etcd/pull/19959)。

> 💡 **译注**：为什么删掉 v2store 会影响升级路径，而不只是「清理旧代码」？v3.6 起 etcd 就用 v3store 存数据，但 bootstrap 与 cluster discovery 还留着一套走 v2 语义的旁路。把这些旁路拆掉意味着：启动参数、成员发现方式、以及依赖它们的工具链都要求升级到至少 v3.6.11 之后的行为。所以 SIG-etcd 才特别强调「尤其是那些还没升到 v3.6.11 的用户」——问题不在数据格式，而在于启动路径。

所有这些改动都可能给用户带来一些破坏，尤其是那些还没有升级到 v3.6.11 的用户。我们希望了解用户和依赖应用遇到的阻塞问题；请报告你发现的任何无法自行解决、或需要更好的升级文档的问题。

etcd v3.7.0-beta.0 还包含了 [bbolt v1.5.0](https://github.com/etcd-io/bbolt/issues/1190) 与 [raft v3.7.0](https://github.com/etcd-io/raft/issues/409)。

## 3.4 EOL

根据我们的社区[支持策略](https://etcd.io/docs/v3.7/op-guide/versioning/)，我们通常只维护最近两个小版本，目前是 v3.6 和 v3.5。etcd v3.5 将在 v3.7.0 正式发布后继续获得 1 年支持。

正如 etcd v3.6.0 发布公告中提到的 [v3.4 延长支持](https://etcd.io/blog/2025/announcing-etcd-3.6/#extended-support-for-v34)，etcd v3.4 自 2026 年 5 月 15 日起已 EOL。如果修复后的漏洞值得，SIG-etcd 可能在 5 月底为该版本再发一个安全补丁。无论如何，5 月底之后它将停止更新。使用 v3.4 的用户应当开始规划[升级集群](https://etcd.io/docs/v3.6/upgrades/upgrade_3_5/)。

## 反馈与后续 beta

你可以通过以下任一方式，就 v3.7.0-beta.0 向 etcd 贡献者提供反馈：

- [Github issues](https://github.com/etcd-io/etcd/issues)
- [Kubernetes Slack](https://www.kubernetes.dev/docs/comms/slack/#joining-slack) 中的 [#SIG-etcd slack 频道](https://kubernetes.slack.com/archives/C3HD8ARJ5)
- [etcd-dev 邮件列表](https://groups.google.com/g/etcd-dev)

SIG-etcd 可能会发布 v3.7.0 的更多 beta，包含进一步重构，尤其是在 protobuf 库的使用方式上。候选版本（RC）与正式版大概会在 6 月发布，可能拖到 7 月初。

本文是[原文](https://etcd.io/blog/2026/etcd-370-beta/)的镜像。

---

## 总结

- **RangeStream 是这一版的「用户体验」改动**：它改变的不是吞吐上限，而是读取大结果集时的内存曲线与首字节延迟——从「等齐」变成「边算边给」。
- **v2store 清零是「升级体验」改动**：数据早就迁到 v3store 了，但启动与发现路径还留着 v2 尾巴；尾巴剪掉后，落后的版本必须先升到 v3.6.11 附近再跳。
- **破坏性变更集中在启动参数**：移除多个废弃实验性 flag 后，仍带这些参数的启动命令会直接失败，升级前请先扫一遍 manifest 与 Helm chart。
- **3.4 的生命周期已经结束**：2026 年 5 月 15 日 EOL，5 月底之后不再有补丁，仍跑 3.4 的集群应当规划经 3.5 到 3.6 的升级。
- **beta 需要真实用户**：RangeStream 在新版本里默认可用但使用面尚浅，SIG-etcd 明确希望收到「大结果集场景」的实测反馈。
- 一句话：v3.7 一半是新能力（RangeStream），一半是还债（v2store 清零），两者的落地节奏都取决于用户对 beta 的测试深度。
