# 庆祝 Grafana 10：你必须知道的 10 大 Grafana 特性

> 原文标题：Celebrating Grafana 10: Top 10 Grafana features you need to know about
> 原文链接：https://grafana.com/blog/celebrating-grafana-10-top-10-grafana-features-you-need-to-know-about/
> 发布日期：2023-07-15

---


## 核心要点

- 你可以在 Grafana Cloud 上把这些特性连同 Grafana 10 引入的全部最新更新都玩一遍——它有一个慷慨的永久免费额度，以及适合各种使用场景的方案
- 自从 Grafana 十年前起步以来，这个开源项目已经有超过 43,000 次 commit
- Grafana 创始人 Torkel Ödegaard 个人就贡献了其中 7,600 多次，他最近回顾了自己的一些个人最爱——从早期的查询构建器一直到最新的导航更新
- 无论你管理着海量数据、分析指标，还是单纯热爱制作引人入胜的仪表盘，Grafana 10 都带来了新的能力，帮你超越单纯的数据可视化
- 完整的新特性列表，请查看我们的 Grafana 文档、changelog，或者 Grafana 10.0 新特性文档

## 导读

自从 Grafana 十年前起步以来，[这个开源项目](https://github.com/grafana/grafana)已经有超过 43,000 次 commit。Grafana 创始人 Torkel Ödegaard 个人就贡献了其中 7,600 多次，他最近[回顾了自己的一些个人最爱](https://grafana.com/blog/2023/06/16/celebrating-grafana-10-torkels-top-10-moments-from-a-decade-of-dashboarding/?pg=celebrating-grafana-10-top-10-grafana-features-you-need-to-know-about&plcmt=in-text)——从早期的查询构建器一直到最新的导航更新。（全文分 12 个小节展开。）

---

有强烈感受的不只 Torkel 一个。结果发现，让 Grafana 团队*不*偏心实在太难了：我们请工程师、产品经理、UX 设计师等等各自说出一个自己在 Grafana 里最爱的功能。有人点出了面板与 UI 里藏着的宝石，有人忍不住聊自己参与做的功能——这也不能怪他们，每项增强都相当棒。

在本文中，你将看到我们的*「不算完全无偏见，但依然完全站得住脚的」Grafana 十大特性榜单*是怎么来的。你可以在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 上把这些特性连同 [Grafana 10 引入的全部最新更新](https://grafana.com/blog/2023/06/13/grafana-10-release-all-the-new-features-to-know/?pg=blog&plcmt=body-txt)都玩一遍——它有一个慷慨的永久免费额度，以及适合各种使用场景的方案。（还没有 Grafana Cloud 账户？[今天免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！）

## 1. Grafana Live

**提名者：** Torkel Ödegaard，Chief Grafana Officer 兼联合创始人
**引入版本：** Grafana 8.0
**它做什么：** Grafana 内置了流式（streaming）支持——无需外部数据源。把数据推送到 `/api/live/push/:streamId`，然后用内置的 Grafana 数据源选中那条流，就能实时可视化它。

想了解更多，请查看我们的 [Grafana Live 文档](https://grafana.com/docs/grafana/latest/setup-grafana/set-up-grafana-live/?pg=celebrating-grafana-10-top-10-grafana-features-you-need-to-know-about&plcmt=in-text)。

## 2. 查询构建器

**提名者：** Ivana Huckova，高级软件工程师
**引入版本：** Grafana 9.0
**它做什么：** 这个提名有点私人，因为是我参与做的功能，但我真的很喜欢查询构建器。我们为 Grafana Loki 与 Prometheus（见下图）构建了查询构建器，帮助新用户跨过门槛、在 Grafana 里起步。现在即便你不太确定查询语言该怎么写，也能查询并可视化数据。

想了解更多，请阅读我们关于 [Prometheus 查询构建器](https://grafana.com/blog/2022/07/18/new-in-grafana-9-the-prometheus-query-builder-makes-writing-promql-queries-easier/?pg=celebrating-grafana-10-top-10-grafana-features-you-need-to-know-about&plcmt=in-text)和 [Loki 查询构建器](https://grafana.com/blog/2022/07/05/new-in-grafana-9-the-grafana-loki-query-builder-makes-writing-logql-queries-easier/?pg=celebrating-grafana-10-top-10-grafana-features-you-need-to-know-about&plcmt=in-text)的博客。

## 3. 命令面板

**提名者：** David Kaltschmidt，工程高级总监
**引入版本：** Grafana 9.0
**它做什么：** 不用鼠标、双手不离键盘地在 Grafana UI 里穿梭。按下 `cmd + k`，一个菜单弹出来，所有你需要的键盘命令都触手可及。

想了解更多，请阅读我们[关于命令面板的博客](https://grafana.com/blog/2022/06/22/new-in-grafana-9-introducing-the-command-palette/?pg=celebrating-grafana-10-top-10-grafana-features-you-need-to-know-about&plcmt=in-text)。

## 4. 基于角色的访问控制（RBAC）更新\*

**提名者：** Alexander Zobnin，高级软件工程师
**引入版本：** Grafana 8.0
**它做什么：** 从一开始，Grafana 就有几个内置角色（Viewer、Editor、Admin），每个角色都带一套预定义权限。有了 RBAC，你可以配置访问权限、修改分配给内置角色的权限，或者把特定权限授予用户与团队。

*\* 该特性仅在 Grafana Enterprise 与 Grafana Cloud Advanced 中可用。*

想了解更多，请查看我们的 [RBAC 文档](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/access-control/?pg=celebrating-grafana-10-top-10-grafana-features-you-need-to-know-about&plcmt=in-text)。

## 5. 公开仪表盘

**提名者：** Josh Hunt，高级软件工程师
**引入版本：** Grafana 9.1
**它做什么：** 公开仪表盘让你能把 Grafana 仪表盘分享给任何人，即便对方不是你 Grafana 组织中的成员。用户现在可以分享带最新数据的仪表盘——无论为工作还是为娱乐。

想了解更多，请阅读博客上关于[公开仪表盘](https://grafana.com/blog/2022/08/17/new-in-grafana-9.1-share-your-grafana-dashboard-with-anyone-via-public-dashboards/?pg=celebrating-grafana-10-top-10-grafana-features-you-need-to-know-about&plcmt=in-text)的文章。

## 6. 可视化建议

**提名者：** Daniel Lee，Grafana 高级总监
**引入版本：** Grafana 9.1
**它做什么：** 这个功能藏在面板编辑选项里。它会分析你的数据与查询上下文，为可视化提供智能建议。与其一个一个点开各种可视化类型，你可以立刻总览数据在许多不同面板里长什么样。更棒的是，它用的是查询返回的真实数据而不是样本数据。它还很聪明，能建议同一可视化但启用不同选项——所以这个功能也是一种教用户「Grafana 可视化能做什么」的方式。

想了解更多，请查看我们的[可视化文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/?pg=celebrating-grafana-10-top-10-grafana-features-you-need-to-know-about&plcmt=in-text)。

## 7. 从 Explore 到仪表盘

**提名者：** Thanos Karachalios，高级产品经理
**引入版本：** Grafana 9.0
**它做什么：** 轻松地把 Explore 界面里的一次数据探索会话转换、搬移成一个完整的仪表盘。这个特性提供了从临时数据探索到仪表盘内更持久、可分享的可视化之间的无缝过渡。

想更熟悉 Explore，请阅读我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/explore/?pg=celebrating-grafana-10-top-10-grafana-features-you-need-to-know-about&plcmt=in-text)。

## 8. 链式变量

**提名者：** Mitch Seaman，产品总监
**引入版本：** Grafana 8.0
**它做什么：** 这个功能简单但用途广泛。你可以用模板变量去过滤*其他模板变量*。这样做，你就能建立一组渐进的过滤器，帮你精确下钻到想找的数据，而不用无尽地滚动。

更多信息请参见我们的[链式变量文档](https://grafana.com/docs/grafana/latest/dashboards/variables/add-template-variables/?pg=celebrating-grafana-10-top-10-grafana-features-you-need-to-know-about&plcmt=in-text#chained-variables)。

> 💡 **译注**：**链式变量（chained variables）** 是仪表盘设计中一个看似不起眼、实则决定可用性的功能。它的机制是：变量 B 的查询里引用变量 A，于是 A 变化时 B 的候选值会被重新计算。
>
> 举个典型的三级下钻：`cluster` → `namespace` → `pod`。用户选了 `prod-eu-west-3`，`namespace` 的下拉框就只列出该集群里的 namespace，`pod` 再只列出该 namespace 里的 pod。没有链式变量，用户面对的是一个包含全集群所有 pod 的巨大下拉列表，需要自己记住命名规则才不会选错。
>
> 一个实践上的注意点：链式变量的查询会**级联触发**。层级越深、候选值越多，每次切换上层变量都会重跑下层所有查询，在大型集群上可能让仪表盘明显卡顿。所以链式深度通常控制在 2–3 级，深层细节交给 Explore 或表格面板过滤。

## 9. Infinity 数据源插件

**提名者：** Sriramajeyam Sugumaran，高级软件工程师
**引入版本：** Grafana 9.1
**它做什么：** 用户可以把 Grafana 连接到任意第三方 API，轻松可视化来自各种来源的数据。Infinity 插件能方便地处理不同数据格式，比如 JSON、CSV、XML、HTML 以及 GraphQL 端点。借助多种认证机制——basic auth、token auth、bearer token、JWT token 与 OAuth2——Infinity 插件几乎能连上任何 API，从爱好者用的 Pokeman API 到专业人士用的 AWS/Azure/GCP 云端点。

你可以在 GitHub 上找到 [Infinity 数据源插件](https://github.com/yesoreyeram/grafana-infinity-datasource)。

## 10. 插件目录

**提名者：** Alexa Vargas，高级软件工程师
**引入版本：** Grafana 8.2
**它做什么：** 直接在 Grafana 内部查找并安装插件，全程无需重启系统打断你。插件目录把构建仪表盘的复杂度降下来，让你不必是个技术高手也能踏入插件这个多样的世界。

想了解更多，请阅读博客上关于[插件目录](https://grafana.com/blog/2021/10/07/grafana-8.2-released-dynamic-plugin-catalog-new-fine-grained-access-control-permissions-and-more/?pg=celebrating-grafana-10-top-10-grafana-features-you-need-to-know-about&plcmt=in-text#a-dynamic-plugin-catalog-and-plugin-experience)的文章。

这十项功能按「影响了哪一层用户」大致可以分三类，理解这个分层有助于判断自己该先上手哪个：

```
┌─ 数据接入层 ─────────────────────────────────────┐
│  ① Grafana Live      实时流推送                  │
│  ⑨ Infinity 插件     任意第三方 API              │
│  ⑩ 插件目录          扩展能力本身                │
└──────────────────────────────────────────────────┘
┌─ 编写与探索层 ───────────────────────────────────┐
│  ② 查询构建器        不用记语法就能查            │
│  ⑥ 可视化建议        不知道画什么时给候选        │
│  ⑦ Explore → 仪表盘  临时探索沉淀成资产          │
└──────────────────────────────────────────────────┘
┌─ 组织与分发层 ───────────────────────────────────┐
│  ③ 命令面板          键盘操作效率                │
│  ④ RBAC              谁能看、谁能改              │
│  ⑤ 公开仪表盘        给组织外的人看              │
│  ⑧ 链式变量          让下拉框能下钻              │
└──────────────────────────────────────────────────┘
```

## 开始使用 Grafana 10

无论你管理着海量数据、分析指标，还是单纯热爱制作引人入胜的仪表盘，[Grafana 10](https://grafana.com/blog/2023/06/13/grafana-10-release-all-the-new-features-to-know/?pg=celebrating-grafana-10-top-10-grafana-features-you-need-to-know-about&plcmt=in-text) 都带来了新的能力，帮你超越单纯的数据可视化。你将能组织出讲得通复杂信息的叙述、把洞察分享给更广泛的受众，或者驱动更有影响力、更有把握的决策。

完整的新特性列表，请查看我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、[changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或者 [Grafana 10.0 新特性文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-0/?pg=blog&plcmt=body-txt)。

你也可以加入我们的 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)，讨论任何新特性、工作流，或者如何把这些变化融入你的仪表盘、查询与可视化。

想看到所有最新特性的现场演示，请查看我们 GrafanaCON 2023 的场次「[深入 Grafana 10](https://grafana.com/about/events/grafanacon/2023/session/grafana-10-deep-dive/?pg=blog&plcmt=body-txt)」，或者观看我们 7 月 19 日的免费网络研讨会「[Grafana LGTM 技术栈入门](https://grafana.com/go/webinar/getting-started-with-grafana-lgtm-stack/?pg=videos&plcmt=upcoming-webinars)」。

## 今天就升级 Grafana

今天[下载最新版本的 Grafana](https://grafana.com/grafana/download/?pg=blog&plcmt=body-txt)，或者在 Grafana Cloud 上试用——它有一个慷慨的永久免费额度，以及适合各种使用场景的方案。[今天免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)

关于升级 Grafana 安装的更多信息，请参考我们的[升级 Grafana 文档](https://grafana.com/docs/grafana/latest/installation/upgrading/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 与仪表盘的最简单方式。我们近期为慷慨的永久免费额度新增了特性，包括三个用户可使用全部企业级插件。而且有适合各种使用场景的方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 你可以在 Grafana Cloud 上把这些特性连同 Grafana 10 引入的全部最新更新都玩一遍——它有一个慷慨的永久免费额度，以及适合各种使用场景的方案
- 自从 Grafana 十年前起步以来，这个开源项目已经有超过 43,000 次 commit
- Grafana 创始人 Torkel Ödegaard 个人就贡献了其中 7,600 多次，他最近回顾了自己的一些个人最爱——从早期的查询构建器一直到最新的导航更新

**行文脉络**

- 1. Grafana Live
- 2. 查询构建器
- 3. 命令面板
- 4. 基于角色的访问控制（RBAC）更新\*
- 5. 公开仪表盘
- 6. 可视化建议
- 7. 从 Explore 到仪表盘
- 8. 链式变量

*（本段由正文结构与核心要点自动整理。）*
