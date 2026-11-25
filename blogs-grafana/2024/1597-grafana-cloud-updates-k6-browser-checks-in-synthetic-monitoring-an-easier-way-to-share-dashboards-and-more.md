# Grafana Cloud 更新：Synthetic Monitoring 中的 k6 浏览器检查、更便捷的仪表盘分享等

> 原文标题：Grafana Cloud updates: k6 browser checks in Synthetic Monitoring, an easier way to share dashboards, and more
> 原文链接：https://grafana.com/blog/grafana-cloud-updates-k6-browser-checks-in-synthetic-monitoring-an-easier-way-to-share-dashboards-and-more/
> 发布日期：2024-10-17

---


## 核心要点

- 为不同的测试目标复用同一份 k6 脚本
- 今年早些时候，我们推出了改版后的 Grafana Cloud Synthetic Monitoring，由 Grafana k6 驱动，帮你模拟即使最复杂的事务与用户旅程
- Synthetic Monitoring 中的 k6 浏览器检查现已进入 public preview，让你用 k6 脚本控制无头 Chrome 浏览器，以确保最佳终端用户体验
- 由 k6 browser 模块驱动，浏览器检查会采集前端 Web Vitals 指标、捕获自定义性能指标，并模拟点击按钮、填写表单等用户操作
- 你创建的任何脚本也可在 Synthetic Monitoring 与 Grafana Cloud k6 之间通用，让你能把监控脚本复用于性能测试，反之亦然

## 导读

我们持续在 Grafana Cloud——由开源 Grafana LGTM Stack（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 管日志、[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 管可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 管 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 管指标）驱动的全托管可观测性平台——中推出有用的更新和有趣的功能。（全文分 5 个小节展开。）

---

怕你错过，这里是本月 Grafana Cloud 最新最棒的更新汇总。你也可以在我们的 [Grafana Cloud 新特性文档](https://grafana.com/docs/grafana-cloud/whats-new/?pg=blog&plcmt=body-txt)里读到我们为 Grafana Cloud 添加的所有功能。

如果你还不是 Grafana Cloud 用户，[现在就注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个账号！凭借慷慨的 Cloud Free 套餐，你可以免费试用其中任何特性（以及更多）。

## Grafana Cloud Synthetic Monitoring 的新测试能力

今年早些时候，我们推出了[改版后的 Grafana Cloud Synthetic Monitoring](https://grafana.com/blog/2024/05/01/grafana-cloud-synthetic-monitoring-all-the-latest-features/?pg=grafana-cloud-updates-k6-browser-checks-in-synthetic-monitoring-an-easier-way-to-share-dashboards-and-more&plcmt=in-text)，由 [Grafana k6](https://grafana.com/oss/k6/?pg=grafana-cloud-updates-k6-browser-checks-in-synthetic-monitoring-an-easier-way-to-share-dashboards-and-more&plcmt=in-text) 驱动，帮你模拟即使最复杂的事务与用户旅程。本月，我们分享两项与 Grafana Cloud 合成监控体验相关的激动人心的更新。

### k6 浏览器检查

Synthetic Monitoring 中的 k6 浏览器检查现已进入 public preview，让你用 k6 脚本控制无头 Chrome 浏览器，以确保最佳终端用户体验。

由 [k6 browser 模块](https://grafana.com/docs/k6/latest/using-k6-browser/?pg=grafana-cloud-updates-k6-browser-checks-in-synthetic-monitoring-an-easier-way-to-share-dashboards-and-more&plcmt=in-text)驱动，浏览器检查会采集前端 [Web Vitals 指标](https://developers.google.com/search/docs/appearance/core-web-vitals)、捕获自定义性能指标，并模拟点击按钮、填写表单等用户操作。你创建的任何脚本也可在 Synthetic Monitoring 与 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=grafana-cloud-updates-k6-browser-checks-in-synthetic-monitoring-an-easier-way-to-share-dashboards-and-more&plcmt=in-text) 之间通用，让你能把监控脚本复用于性能测试，反之亦然。

### k6 脚本化检查

Synthetic Monitoring 中的 k6 脚本化检查现已正式可用（GA）——它让你用 JavaScript 定义工作流测试，借助 [k6 API](https://grafana.com/docs/k6/latest/javascript-api/?pg=grafana-cloud-updates-k6-browser-checks-in-synthetic-monitoring-an-easier-way-to-share-dashboards-and-more&plcmt=in-text) 高效编写测试。你可以用脚本化检查来：

- 测试需要复杂逻辑的服务与应用。
- 操作请求/响应数据，并在一个请求与下一个请求之间传递数据。
- 测试 HTTP/S 与 WebSocket 服务。
- 为不同的测试目标复用同一份 k6 脚本。

想进一步了解 Grafana Cloud Synthetic Monitoring，请查看我们的[技术文档](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/?pg=grafana-cloud-updates-k6-browser-checks-in-synthetic-monitoring-an-easier-way-to-share-dashboards-and-more&plcmt=in-text)。

## 数据可视化改进

本月我们为分享仪表盘引入了全新体验，并为多种可视化类型增加了添加 action 的能力。

### 更直观的仪表盘分享方式

刚做了个漂亮的仪表盘想分享给团队？现在这个过程比以往更简单。

以前分享仪表盘的流程有点让人困惑：**Link**、**Snapshot**、**Export**、**PDF**、**Report**、**Public Dashboard** 等一堆选项挤在同一个对话框里。这种做法没有考虑用户具体的分享需求，整体上也导致次优的体验。

现在，这些选项被以更友好、更直观的方式分类。重新设计的仪表盘分享体验包括：

- **更醒目的主行动入口：** 更显眼、更易点的 **Share** 按钮鼓励更频繁地使用，取代了原先那个小小的（且容易被忽略的）图标。
- **简化的分享流程：** 分享选项现在按常见用户需求分组呈现。它们不再共用一个对话框，而是被组织进 **Export** 与 **Share** 两个下拉菜单。

- **更新的面板分享：** 作为此次更新的一部分，我们也重新设计了分享单个面板的体验。现在打开面板的 action 菜单，会有三个清晰不同的分享选项：**Share a link**，用于与组织内用户内部共享；**Share an embed**，用于以 iframe 嵌入的形式分享面板；**Share a snapshot**，用于公开分享一个可交互面板（已移除敏感数据）。

想进一步了解分享仪表盘与面板，可访问我们的[文档](https://grafana.com/docs/grafana-cloud/visualizations/dashboards/share-dashboards-panels/?pg=grafana-cloud-updates-k6-browser-checks-in-synthetic-monitoring-an-easier-way-to-share-dashboards-and-more&plcmt=in-text)。

### 为可视化添加 action

现在有若干种数据可视化类型支持添加 *action*，你可以将其配置为调用 API endpoint。这些可视化类型包括：

- Bar chart
- Candlestick
- Heatmap
- State timeline
- Status history
- Time series
- Trend
- XY chart

要添加 action，进入面板配置中的 **Data links and actions** 分区，点击 **Add action**。你还可以通过拖放控制 action 在 tooltip 中的显示顺序。

要试试这个实验性特性，请启用 `vizActions` feature toggle。

下图示意仪表盘分享与 embed 的几条路径：

```
   ┌────────────────┐
   │   Dashboard    │
   └───────┬────────┘
           │ 点 Share
           ├──────────────▶ Export ▾
           │                  ├─ Export as JSON
           │                  ├─ Export as PDF
           │                  └─ Generate report
           │
           ├──────────────▶ Share ▾
           │                  ├─ Link（组织内可达）
           │                  ├─ Snapshot（可交互，去敏感数据）
           │                  └─ Public dashboard（匿名可访问）
           │
           └── 面板 action 菜单 ──▶ Share a link
                                 ├─ Share an embed  ──▶ <iframe src=...>
                                 └─ Share a snapshot
```

## 认证与授权更新

说到易用性改进，我们还简化了 Grafana Cloud 中某些认证与授权流程，包括设置轻量目录访问协议（LDAP）以及生成安全断言标记语言（SAML）证书。

### 通过 UI 设置 LDAP

用于把 LDAP 服务器设置为 Identity Provider 的新界面更易导航，在配置选项上也更透明。另外，你不再需要重启 Grafana 实例才能让新设置生效。该特性在启用 `ssoSettingsLDAP` feature toggle 后处于 public preview。

### 生成 SAML 证书与私钥

现在你可以直接从 UI 表单为 SAML 生成新的证书与私钥。只需在 SAML 表单的 **Sign requests** 标签页点击 **Generate key and certificate** 按钮，然后填写你希望嵌入所生成证书的信息。

## Grafana OnCall 中新的升级步骤

当事故发生时，每一秒都重要。现在，你可以用 [Grafana OnCall](https://grafana.com/products/cloud/oncall/?pg=grafana-cloud-updates-k6-browser-checks-in-synthetic-monitoring-an-easier-way-to-share-dashboards-and-more&plcmt=in-text) 中新增的升级步骤自动声明事故。

为帮助在关键情况下及时采取行动，你可以配置升级链（escalation chain），在 [Grafana Incident](https://grafana.com/products/cloud/incident/?pg=grafana-cloud-updates-k6-browser-checks-in-synthetic-monitoring-an-easier-way-to-share-dashboards-and-more&plcmt=in-text) 中按指定严重程度自动创建事故。如果识别出关键告警组（且不在默认路由内），而升级链中较早的步骤没有解决问题，那么该链现在会声明一起事故，作为响应流程的一部分。

你可以在我们的 [Grafana OnCall 文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/oncall/configure/escalation-chains-and-routes/?pg=grafana-cloud-updates-k6-browser-checks-in-synthetic-monitoring-an-easier-way-to-share-dashboards-and-more&plcmt=in-text)中进一步了解升级链与路由。

下图示意带「声明事故」步骤的升级链：

```
   告警触发（critical，非默认路由）
        │
        ▼
   ┌──────────────────────────────────────────────┐
   │ Escalation chain                             │
   │  ① 通知值班 SRE（等待 5 分钟应答）            │
   │  ② 若无应答 → 通知 backup（等待 5 分钟）      │
   │  ③ 仍未解决 → 自动声明 Incident（P1）        │
   └───────────────────┬──────────────────────────┘
                       ▼
   ┌──────────────────────────────────────────────┐
   │ Grafana Incident                             │
   │  · 建好 #inc-xxx 频道                         │
   │  · 拉入 response team                         │
   │  · 记录时间线，供后续 postmortem 使用          │
   └──────────────────────────────────────────────┘
```

> 💡 **译注**：升级链的「自动声明事故」步骤之所以重要，是因为它把**告警**与**事故**这两套语义缝了起来。告警是「某个指标越界了」，可能自愈；事故是「有人在负责、有人在沟通、有记录可查」。让告警迟迟无人应答时自动升级为事故，可以避免「一直响但没人管」这种最坏情况。

## Grafana Cloud 数据源插件更新

最后，来看看我们让 Grafana Cloud 用户更方便接入外部数据源的一些新做法。

### Managed plugins

Grafana Cloud 为 Grafana 提供全托管体验。但对于外部插件，用户传统上得自己管理插件版本更新，这一步带来了额外的维护负担。

现在，借助新的 managed plugins 特性，你的插件版本会自动更新。该特性适用于越来越多由 Grafana Labs 创建的数据源插件，可从[插件目录](https://grafana.com/grafana/plugins?pg=grafana-cloud-updates-k6-browser-checks-in-synthetic-monitoring-an-easier-way-to-share-dashboards-and-more&plcmt=in-text)安装。（注：Grafana 内置插件本就随 Grafana server 升级而更新。）

Managed plugins 将逐步向所有 Grafana Cloud 用户推出，无需你做任何操作。想申请提前体验，请[联系支持](https://grafana.com/profile/org?pg=grafana-cloud-updates-k6-browser-checks-in-synthetic-monitoring-an-easier-way-to-share-dashboards-and-more&plcmt=in-text#support)。

### GitHub 数据源的 GitHub App 认证

现在你可以用 [GitHub App](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/registering-a-github-app) 对 GitHub 数据源进行认证，作为个人访问令牌（PAT）之外的另一种选择。GitHub App 认证授予更细粒度的权限、降低过度授权风险，从而提供更强的安全性。

我们的文档里有更多关于[如何设置 GitHub App 认证](https://grafana.com/docs/plugins/grafana-github-datasource/latest/setup/token/?pg=grafana-cloud-updates-k6-browser-checks-in-synthetic-monitoring-an-easier-way-to-share-dashboards-and-more&plcmt=in-text#using-github-app-authentication)的信息。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace、仪表盘等的最简单方式。我们有一个慷慨的永久免费层，以及适配各种用例的套餐。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 为不同的测试目标复用同一份 k6 脚本
- 今年早些时候，我们推出了改版后的 Grafana Cloud Synthetic Monitoring，由 Grafana k6 驱动，帮你模拟即使最复杂的事务与用户旅程
- Synthetic Monitoring 中的 k6 浏览器检查现已进入 public preview，让你用 k6 脚本控制无头 Chrome 浏览器，以确保最佳终端用户体验

**行文脉络**

- Grafana Cloud Synthetic Monitoring 的新测试能力
- 数据可视化改进
- 认证与授权更新
- Grafana OnCall 中新的升级步骤
- Grafana Cloud 数据源插件更新

*（本段由正文结构与核心要点自动整理。）*
