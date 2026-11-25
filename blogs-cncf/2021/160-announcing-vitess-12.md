# Vitess 12 正式发布

> 原文标题：Announcing Vitess 12
> 原文链接：https://www.cncf.io/blog/2021/10/26/announcing-vitess-12/
> 发布日期：2021-10-26
> 原文作者：Alkin Tezuysal

---

## 核心要点

- Vitess 12（v12.0.0）正式 GA；Gen4 查询规划器由长期开发转入**实验性特性**，官方称已与前任 v3 达到功能对等。
- 启用 Gen4 的方式是把 VTGate 的 `-planner_version` 标志设为 `Gen4Fallback`，而不是直接填 `Gen4`。
- VTAdmin 新增实验性的 RBAC 实现，可按环境自身的授权体系放行或拒绝 API 端点，为 vtctld2 UI 的弃用铺路；但 VTAdmin **不提供任何认证实现**，认证要用户自己接。
- VTAdmin 依赖新的 VtctldServer API，必须在 vtctld 上跑起新的 grpc-vtctld 服务；vtadmin-api / vtadmin-web 组件部署完全是 opt-in。
- 命名改造把 `master` 全部替换为 `primary` 或 `source`，本版本仍向后兼容，但下一个版本将移除弃用命令，既有脚本必须提前改。
- 基准平台 arewefastyet 换了新的基准队列（少占算力、避免同一基准重复跑），并新增宏基准查询计划及其执行时间/执行次数可视化，用于对比 v3 与 Gen4。

## 导读

这是 Vitess 12 的版本发布公告，回答的是「v12 里有哪些东西可以开始试、哪些东西必须现在就改」这个问题。全文只有四个主题：Gen4 规划器达到与 v3 对等并转为实验特性、VTAdmin 补上 RBAC、基准测试平台为评估 Gen4 做的配套改造、以及一次会影响脚本的命名迁移。结论很直接——Gen4 与 VTAdmin 的 RBAC 都还是「可以试、别押生产」的阶段，而 `master` → `primary`/`source` 的改名虽然此刻向后兼容，却是唯一带明确 deadline 的变更。读完你能判断哪些开关现在值得打开、哪些脚本需要在升到 v13 之前动手。

---

我代表 Vitess 维护者团队，很高兴宣布 [Vitess 12](https://github.com/vitessio/vitess/releases/tag/v12.0.0) 正式可用（GA）。

## 主要主题

在这个版本中，Vitess 维护者在多个方向上取得了显著进展，包括 Gen4 规划器、VTAdmin 以及其他改进。

请花点时间阅读 Release Notes。务必仔细阅读，并通过 [GitHub](https://github.com/vitessio/vitess/issues) 报告任何问题。

### Gen4 规划器

最新版本的查询规划器 Gen4，在本版本中成为一项实验性特性。Gen4 已经历了数个发布周期的开发，现在我们已与它的前身 v3 达到对等。

要使用 Gen4，需要把 VTGate 的 `-planner_version` 标志设置为 `Gen4Fallback`。

关于 Gen4 的一系列博客文章即将发布，敬请关注。

> 💡 **译注**：为什么启用值不是干脆的 `Gen4`，而是 `Gen4Fallback`？这个后缀是这条开关最重要的信息：它描述的是一套「Gen4 优先、规划不了就回退 v3」的运行方式，而不是「全部交给 Gen4」。对运维方来说，这意味着开启后的风险被限制在 Gen4 能覆盖的那部分查询上，回退路径兜住了兼容性下限——这才是它能以实验特性身份进入正式版本的前提。反过来说，如果你真的看到查询走了回退，那正是需要向维护者反馈的样本，而不是可以忽略的日志噪声。

### VTAdmin

Vitess 10.0 引入了一个实验性的多集群管理 API 与 Web UI，名为 VTAdmin；Vitess 11.0 则为基于 vreplication 的 Reshard 工作流带来了改进。

Vitess 12.0 引入了基于角色的访问控制（RBAC）的[实验性实现](https://github.com/vitessio/vitess/pull/8515)，允许 Vitess 运维人员根据其 Vitess 环境的具体授权实现，来放行或拒绝 API 端点。这为[即将到来的 vtctld2 UI 弃用工作](https://github.com/vitessio/vitess/projects/13)奠定了基础。注意 VTAdmin 不提供任何[认证实现](https://github.com/vitessio/vitess/blob/7f6e627c0d9573fbcc2f6485305d721f21922aee/go/vt/vtadmin/rbac/authentication.go#L34-L50)；用户可以自行提供与自身部署细节相匹配的实现。

部署 vtadmin-api 与 vtadmin-web 组件完全是可选的（opt-in）。如果你有兴趣试用并提供早期反馈，来 Vitess slack 的 #feat-vtadmin 找我们。注意 VTAdmin 依赖新的 VtctldServer API，因此你必须在 vtctld 上运行新的 grpc-vtctld 服务才能使用它。

**基准测试**

自上一个版本以来，[arewefastyet](https://benchmark.vitess.io/) 有一些小改动。Web 服务器使用新的基准队列，占用更少的计算资源，并避免同一个基准被跑两次。为了增强我们对新 Gen4 规划器性能的信心，我们开发了一个特性，可以把宏基准（macro benchmark）产出的查询计划连同它们的统计信息（即执行时间、执行次数）一起可视化出来。在比较 V3 与 Gen4 的性能时，这给了我们更多依据。

### 包容性命名

我们做了大量命名改动，移除对 "master" 的引用，替换为 "primary" 或 "source"。这些改动目前全部向后兼容。但是在下一个版本中，已弃用的命令将被移除，这意味着使用这些弃用命令的脚本应当改为使用新命令。

请下载 [Vitess 12](https://github.com/vitessio/vitess/releases/tag/v12.0.0) 试用！

---

## 总结

- **这次发布的定位是「可以试」，不是「可以押」**：Gen4 规划器与 VTAdmin 的 RBAC 都明确标注为实验性，官方口径是试用、反馈，而非默认启用。
- **Gen4 的启用开关本身就在限定风险**：`-planner_version=Gen4Fallback` 意味着 Gen4 规划不了的查询会退回 v3，所以「升级后行为突变」的概率被压在可控范围内；要评估收益，应该看那些没有回退的查询。
- **VTAdmin 的 RBAC 与认证是两件事**：v12 只给了授权（放行/拒绝端点）的骨架，认证实现要自己按部署环境补；只开 RBAC 不接认证并不会带来访问控制效果。
- **部署 VTAdmin 有两道前置条件**：vtadmin-api / vtadmin-web 是可选的，但它依赖新的 VtctldServer API，vtctld 上必须已经跑起 grpc-vtctld。
- **唯一带 deadline 的变更是命名迁移**：`master` → `primary`/`source` 在 v12 向后兼容，v13 会移除弃用命令。凡是脚本、配置、运维手册里还写着旧命令的，升级 v13 之前必须改完。
- 一句话概括：v12 没有引入破坏性变更，但用两个实验特性和一条弃用时间线，把「现在该做什么」和「下个版本前必须做什么」分得很清楚。
