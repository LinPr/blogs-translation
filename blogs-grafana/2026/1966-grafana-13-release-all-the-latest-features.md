# Grafana 13 发布：更快从数据中获得价值、规模化运维管理，以及更多！

> 原文标题：Grafana 13 release: get value from your data faster, manage operations at scale, and more!
> 原文链接：https://grafana.com/blog/grafana-13-release-all-the-latest-features/
> 发布日期：2026-04-21

---


## 核心要点

- IBM DB2 Enterprise 数据源是我们近期新增的若干 Enterprise 数据源之一，其它还包括 SolarWinds 和 Jenkins
- 今天就下载 Grafana 13，或通过注册 Grafana Cloud 来体验所有最新特性——它提供真正有用的永久免费套餐以及适配各种场景的方案
- 下图示意 Grafana 13 这次发布的四条主线
- 直接用 DB2 查询结果驱动 Grafana 告警
- 对许多组织来说，IBM DB2 是承载其最关键系统的数据库

## 导读

Git Sync 现在在所有 Grafana 版本中正式可用，并包含新的特性，让以代码方式管理 dashboard 时拥有更多灵活性与控制力，包括 GitHub App 认证以及对 GitLab、BitBucket 和纯 Git 的支持。（全文分 5 个小节展开。）

---

想了解更多关于 Git Sync 的信息，请见我们的[文档](https://grafana.com/docs/grafana/latest/as-code/observability-as-code/git-sync/?pg=blog&plcmt=body-txt)以及[这篇博客](https://grafana.com/blog/git-sync-grafana/?pg=grafana-13-release-all-the-latest-features&plcmt=in-text)。

### 用 Grafana Advisor 保持实例健康

Grafana Advisor [现已在所有 Grafana 版本中正式可用](https://grafana.com/whats-new/2026-04-14-grafana-advisor-is-now-generally-available-health-checks-for-your-grafana-instance-to-keep-things-running-smoothly/?pg=grafana-13-release-all-the-latest-features&plcmt=in-text)，帮助你让 Grafana 实例平稳、安全地运行。它会自动对你的 Grafana server 执行定期健康检查，提供可执行的洞察与建议，以维持最优的系统性能。

管理员可以用 Advisor 发现如下问题：

- 健康检查失败的数据源，这会导致查询失败
- 过时的插件，可能不安全，或缺少最新的修复与功能
- 配置错误的 SSO 设置

Advisor 还与 Grafana Assistant 集成，为你提供 AI 驱动的指导，以便快速修复已识别的问题。

更多信息请参阅我们的[文档](https://grafana.com/docs/grafana/latest/administration/grafana-advisor/?pg=grafana-13-release-all-the-latest-features&plcmt=in-text)。

## 通过开放生态扩展 Grafana

与我们的大帐篷（big tent）理念一致，我们相信无论你的数据在哪里，你都应该能查询并可视化它。因此我们一直在扩充和增强 Grafana 数据源阵容。

### 新的 Enterprise 数据源：IBM DB2

对许多组织来说，[IBM DB2](https://www.ibm.com/products/db2) 是承载其最关键系统的数据库。现在你可以把 DB2 数据直接带入 Grafana，并与其它遥测数据一起可视化。

新的 [IBM DB2 Enterprise 数据源](https://grafana.com/docs/plugins/grafana-ibmdb2-datasource/latest/?pg=grafana-13-release-all-the-latest-features&plcmt=in-text)现处于公开预览，让你可以在 Grafana Cloud 或 Grafana Enterprise 中连接 DB2 数据库并直接运行 SQL 查询。

你可以：

- 在查询编辑器中编写完整 SQL 查询，并带有语法高亮。
- 把结果格式化为表格以查看详细记录，或格式化为时间序列以绘制趋势图。
- 使用模板变量让 dashboard 动态且可复用。
- 显示 annotation，在图上标记事件或里程碑。
- 直接用 DB2 查询结果驱动 Grafana 告警

无论你是在分析业务记录还是跟踪运营表现，你都完全掌控 DB2 数据的探索与可视化方式。

IBM DB2 Enterprise 数据源是我们近期新增的若干 Enterprise 数据源之一，其它还包括 **[SolarWinds](https://grafana.com/blog/grafana-12-3-release-all-the-latest-features/?pg=grafana-13-release-all-the-latest-features&plcmt=in-text#visualize-solar-winds-data)** 和 **[Jenkins](https://grafana.com/blog/grafana-12-2-release-all-the-latest-features/?pg=grafana-13-release-all-the-latest-features&plcmt=in-text#visualizing-jenkins-data)**。

### 推出 Grafana Marketplace

同样在 GrafanaCON 2026 上宣布的 Grafana Marketplace 是一个新平台，让独立软件供应商（ISV）、系统集成商（SI）以及 Grafana 社区的开发者可以销售和分发为 Grafana 开发的插件。

该市场目前处于试点阶段。想了解更多，包括如何参与，请见我们的[市场博客文章](https://grafana.com/blog/grafana-marketplace-pilot?pg=grafana-13-release-all-the-latest-features&plcmt=in-text)。

## 更多关于 Grafana 13 的信息

要深入了解 Grafana 全部新特性的详尽清单，请查看我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=grafana-13-release-all-the-latest-features&plcmt=in-text)、[Grafana changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的 [What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v13-0/?pg=grafana-13-release-all-the-latest-features&plcmt=in-text)。

## 加入 Grafana Labs 社区

我们邀请你参与 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=grafana-13-release-all-the-latest-features&plcmt=in-text)。分享你使用新特性的体验、讨论最佳实践，并探索把这些更新融入工作流的创意方式。你的洞察与用例对丰富 Grafana 生态极有价值。

## 升级到 Grafana 13

今天就[下载 Grafana 13](https://grafana.com/grafana/download/13.0.1?pg=grafana-13-release-all-the-latest-features&plcmt=in-text)，或通过注册 Grafana Cloud 来体验所有最新特性——它提供真正有用的永久免费套餐以及适配各种场景的方案。今天就注册一个[免费的 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=grafana-13-release-all-the-latest-features&plcmt=in-text) 账号。

我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=grafana-13-release-all-the-latest-features&plcmt=in-text)也为希望从早期版本升级的人提供分步说明，以确保平滑过渡。

## 特别感谢我们的社区

我们向 [Grafana 社区](https://grafana.com/blog/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=grafana-13-release-all-the-latest-features&plcmt=in-text)致以衷心感谢！

你的贡献，从 pull request 到宝贵的反馈，对持续改进 Grafana 至关重要。你的热情与投入激励着 Grafana Labs 不断创新、提升 Grafana 平台。

*想了解本次以及 GrafanaCON 2026 所有其它激动人心的更新，请查看我们的* *[公告博客文章](https://grafana.com/blog/grafanacon-2026-announcements?pg=grafana-13-release-all-the-latest-features&plcmt=in-text)**。*

下图示意 Grafana 13 这次发布的四条主线：

```
  Grafana 13
  ┌──────────────────────────────────────────────────────────┐
  │ ① dashboard 即代码                                        │
  │    Git Sync → 全版本 GA                                   │
  │    + GitHub App 认证                                      │
  │    + GitLab / BitBucket / 纯 Git 支持                     │
  ├──────────────────────────────────────────────────────────┤
  │ ② 实例自身健康                                            │
  │    Grafana Advisor → 全版本 GA                            │
  │    周期体检：数据源健康检查失败 / 插件过时 / SSO 配错     │
  │    + 接 Assistant 给出 AI 修复建议                        │
  ├──────────────────────────────────────────────────────────┤
  │ ③ 数据源阵容扩张（big tent）                              │
  │    IBM DB2（Enterprise，public preview）                  │
  │    SolarWinds（12.3）、Jenkins（12.2）                    │
  ├──────────────────────────────────────────────────────────┤
  │ ④ 生态商业化                                              │
  │    Grafana Marketplace（pilot）                           │
  │    ISV / SI / 社区开发者可销售与分发插件                  │
  └──────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这四条主线其实指向同一个方向——**Grafana 正在从"一个可视化工具"变成"一个有治理能力的平台"**。Git Sync 全版本 GA 意味着 dashboard 终于可以像代码一样进 Git、走 PR review，这是"可观测性即代码"（observability as code）落地的关键一步；支持 GitLab/BitBucket/纯 Git 而不只是 GitHub，则是对企业现实的妥协（很多公司内网只跑私有 GitLab）。Grafana Advisor 值得单独注意：**它是"给监控系统本身做监控"**，检查项（数据源健康、插件版本、SSO 配置）都是那种"不检查就永远不知道坏了"的静默故障源。IBM DB2 数据源说明 Grafana 在往"传统企业核心系统"渗透——DB2 的用户群不是云原生团队，而是金融、保险、大型制造业，这类客户的数据不可能迁出去，只能把可视化能力接进来。Marketplace 则是生态策略的转折：从"官方维护插件"转向"让第三方靠插件赚钱"，pilot 阶段意味着分成、审核、质量责任这些机制还在摸索。

---

## 总结

**关键结论**

- IBM DB2 Enterprise 数据源是我们近期新增的若干 Enterprise 数据源之一，其它还包括 SolarWinds 和 Jenkins
- 今天就下载 Grafana 13，或通过注册 Grafana Cloud 来体验所有最新特性——它提供真正有用的永久免费套餐以及适配各种场景的方案
- 下图示意 Grafana 13 这次发布的四条主线

**行文脉络**

- 通过开放生态扩展 Grafana
- 更多关于 Grafana 13 的信息
- 加入 Grafana Labs 社区
- 升级到 Grafana 13
- 特别感谢我们的社区

*（本段由正文结构与核心要点自动整理。）*
