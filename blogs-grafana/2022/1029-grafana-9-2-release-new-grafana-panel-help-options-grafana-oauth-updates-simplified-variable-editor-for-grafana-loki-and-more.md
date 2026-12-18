# Grafana 9.2 发布：面板求助向导、OAuth 授权增强、Loki 变量编辑器简化等

> 原文标题：Grafana 9.2 release: New Grafana panel help options, Grafana oauth updates, simplified variable editor for Grafana Loki, and more!
> 原文链接：https://grafana.com/blog/grafana-9-2-release-new-grafana-panel-help-options-grafana-oauth-updates-simplified-variable-editor-for-grafana-loki-and-more/
> 发布日期：2022-10-12

---

## 核心要点

- 新增**面板求助向导**：`Panel menu → More → Get help` 会把出问题面板的原始数据、结构、配置打成一个快照 dashboard，可直接提给支持团队或 GitHub issue，省掉多轮「请再补充点信息」。
- **Canvas 面板**以 beta 形式进入 Grafana OSS，支持在静态/动态布局里显式摆放图片、文字、图标等元素，并按数据条件改颜色。
- **Loki 查询变量编辑器**全面改为下拉式选择（GA），不必再背 `label_names()` / `label_values()` 的准确语法，且向后兼容已有变量。
- **告警执行出错时的默认状态变了**：新的 error 规则在执行失败或超时时默认落到 `Error` 而不是 `Alerting`，可选改成 `Alerting` 或 `OK`；**已有的告警规则不会自动改变**。
- Transformations 的 JOIN 扩展出 **INNER JOIN**；Terraform provider 新增 `role_assignment` 资源，把 RBAC 的角色分配也纳入 as-code。
- OAuth 集成（GitLab、GitHub、AzureAD、Okta、Generic）可映射到 **Server Admin**，需显式打开 `allow_assign_grafana_admin`。

## 导读

Grafana 9.2 是一个「补体验」而不是「加新范式」的小版本：最值得关注的是面板求助向导，它把「支持团队反复追问环境细节」这件低效的事收敛成一次可复现的打包；其次是 Canvas 面板的 beta，意味着 Grafana 开始往「自由画布」方向试探。告警默认状态的变更是本版唯一有破坏性风险的点——如果你的 error 规则依赖「失败即 Alerting」，升级后要主动调整。本文按功能域逐条说明每个特性的可用范围（OSS / Cloud / Enterprise）与对应文档入口。

---

欢迎来到 Grafana 9.2。这是一个塞得满满当当的小版本，从创建到分享 dashboard 与告警，覆盖了相当多的改进。

[获取 Grafana 9.2](https://grafana.com/get/?pg=blog&plcmt=body-txt&cta=9.2)

除了 public dashboards 的新进展和对 Google Analytics 4 属性的支持之外，Grafana 9.2 还提供了与支持团队沟通面板问题的新方式、为 Grafana Loki 简化的查询变量编辑器、访问控制的改进，以及更多内容。

Grafana 9.2 里同样包含了安全修复，详情见[这篇 Grafana 安全博客](https://grafana.com/blog/2022/10/12/grafana-security-releases-new-versions-with-fixes-for-cve-2022-39229-cve-2022-39201-cve-2022-31130-cve-2022-31123/?pg=grafana-9-2-release-new-grafana-panel-help-options-grafana-oauth-updates-simplified-variable-editor-for-grafana-loki-and-more&plcmt=in-text)。

想看全部细节，可以查阅完整的 [changelog](https://github.com/grafana/grafana/blob/master/CHANGELOG.md) 或 [Grafana 9.2 新特性文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v9-2/?pg=blog&plcmt=body-txt)。

## Grafana 可视化

## 新的面板求助选项

*在 Grafana OSS、Grafana Cloud（Free、Pro、Advanced）和 Grafana Enterprise 中可用*

在 Grafana dashboard 里做面板时，你有没有撞上过各种疑难？为了处理这些问题，Grafana、Grafana Cloud 和 Grafana Enterprise 现有的支持流程往往要来回好几轮追问信息。这个过程很慢，用户和支持团队都很挫败，而且在没有相似数据的情况下，问题很难复现。

Grafana 9.2 里，进入 **Panel menu** > **More**，会看到一个新增的 **Get help** 菜单项。点开后会启动一个向导，它会把数据打成快照，可以以 GitHub issue 或 Grafana help 系统的形式发给支持团队，从而更好地描述面板问题。

向导会生成一个 Grafana dashboard，里面包含原始数据、一些概览信息，但更重要的是，它包含了出问题时的结构和配置长什么样。有了这个新的面板求助选项，Grafana Labs 支持团队就能尽快复现、诊断并修复问题。

想了解更多，请看 [Grafana 面板支持文档](https://grafana.com/docs/grafana/latest/troubleshooting/send-panel-to-grafana-support/?pg=blog&plcmt=body-txt)。

下图示意这个快照的流转：

![Get help 向导把「失灵的 Panel」连同原始数据、panel 结构、查询配置一起打包成可打开的 dashboard，支持团队拿到的是同构环境而非文字描述。](/images/posts/grafana/1029-grafana-9-2-release-new-grafana-panel-help-options-grafana-oauth-updates-simplified-variable-editor-for-grafana-loki-and-more/01-panel-help-flow.svg)

### 用 Canvas 面板添加自定义元素

*在 Grafana OSS 中以 beta 形式提供*

介绍一下 Canvas 面板：这是一个新面板，把 Grafana 的能力和自定义元素的灵活性结合在了一起。

Canvas 可视化是一种可扩展的、以表单构建的面板，允许你在静态和动态布局中显式地摆放元素。这样一来，你可以设计出标准 Grafana 面板做不到的自定义可视化，并以标准面板做不到的方式叠加数据，而这一切都在 Grafana UI 内完成。如果你用过流行的 UI 和网页设计工具，设计 Canvas 面板会让你觉得很熟悉。

举个例子，你可以放置图像图层，然后在其上叠加由 Grafana 数据源驱动的文字；再往下可以显示图标，让图标按数据条件改变颜色。

我们已经在为后续版本规划更多特性和设计元素，让 Canvas 面板成为构建自定义、可交互、数据驱动可视化的更强工具。想更深入了解 Canvas 面板，请参阅[文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/canvas/?pg=blog&plcmt=body-txt)。

### 为 Grafana Loki 简化的查询变量编辑器

*在 Grafana OSS 中正式可用*

对于在 Grafana dashboard 里使用模板变量的 Grafana Loki 用户，我们希望让你不必知道获取 label 名称或 label 值的准确语法，也能更轻松地创建变量。所以，作为[我们在 Grafana 9.0 中引入的 Grafana Loki 查询构建器](https://grafana.com/blog/2022/07/05/new-in-grafana-9-the-grafana-loki-query-builder-makes-writing-logql-queries-easier/?pg=blog&plcmt=body-txt)的补充，我们正在为 Grafana Loki 推出查询变量编辑器的更新，引入下拉选择，让创建和编辑变量更容易。

*原文配图：Grafana Loki 查询变量编辑器中的下拉选择界面。*

这个特性不仅向后兼容你已经创建的任何变量，还会让你以后为 Grafana dashboard 创建和编辑变量更顺畅。

更多信息请参阅 [Grafana Loki 数据源文档](https://grafana.com/docs/grafana/latest/datasources/loki/?pg=blog&plcmt=body-txt#query-variable)。

### Google Cloud Monitoring 的 UI 改进

*在 Grafana OSS 和 Grafana Cloud（Free、Pro、Advanced）中正式可用*

对于使用 [Google Cloud Monitoring 插件](https://grafana.com/docs/grafana/latest/datasources/google-cloud-monitoring/?pg=blog&plcmt=body-txt)的用户，我们用新界面更新了体验：查询构建器的条目按更合理的逻辑分组，构建查询更直观。就 Google Cloud Monitoring 而言，这也意味着查询构建器的分组应当更贴近 Google Cloud 控制台里的分组。

*原文配图：重排分组后的 Google Cloud Monitoring 查询构建器。*

总体而言，Google Cloud Monitoring 数据源的 UI 已更新到最新的 Grafana UI 设计语言，因此在数据源之间切换时体验更一致。

想了解更多，可以点播我们的 webinar [《用 Grafana 和 Google Cloud Platform 做可观测性》](https://grafana.com/go/webinar/observability-with-grafana-and-gcp/?pg=blog&plcmt=body-txt)。

### Transformations：INNER JOIN

*在 Grafana OSS、Grafana Cloud（Free、Pro、Advanced）和 Grafana Enterprise 中正式可用*

Transformations 用于重塑数据源返回的原始查询数据（比如 metric series 或 GitHub issue），让你能尽可能清晰地做可视化。我们扩展了 JOIN transformation，同时支持 INNER JOIN 和 OUTER JOIN，工作方式与 SQL JOIN 类似。

*原文配图：Transformations 中 INNER JOIN 的配置界面。*

使用 inner `JOIN` 子句时有两点需要注意：

1. 确认该字段在你查询的所有表中都被选中
2. 要知道 INNER JOIN 的结果通常会比 OUTER JOIN 少

想了解更多，请前往 [Grafana transformations 文档](https://grafana.com/docs/grafana/latest/panels/transform-data/?pg=blog&plcmt=body-txt)。

## Grafana Alerting：执行出错或超时时，告警规则默认返回 error 状态

*在 Grafana OSS、Grafana Cloud（Free、Pro、Advanced）和 Grafana Enterprise 中正式可用*

此前通过 [Grafana Alerting](https://grafana.com/blog/2022/06/14/grafana-alerting-explore-our-latest-updates-in-grafana-9/?pg=blog&plcmt=body-txt) 创建的 error 规则，在规则遇到执行错误或超时时会切到 alerting 状态。现在，新的 error 规则在执行失败或超时时默认切到 `Error` 状态。你可以把这个默认值改成 `Alerting` 或 `OK`。

*注意：这一变更不会更新已有的告警规则。*

关于这项变更的细节，见 [GitHub pull request #55345](https://github.com/grafana/grafana/pull/55345)。关于告警状态的更多信息，见 [Grafana Alerting 文档](https://grafana.com/docs/grafana/latest/alerting/fundamentals/state-and-health/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：这个改动的动机是「让故障看起来像故障」。以前规则执行失败（比如数据源连不上、查询超时）会被当成一次命中告警条件，于是页面上报的是 `Alerting`——运维看到的是「服务出问题了」，而真实原因其实是「监控自己瞎了」。改成 `Error` 之后，两类信号在状态维度上被拆开，on-call 才能分清该去看业务还是看监控链路。代价是升级后需要在告警面板里为 `Error` 单独配置通知路由，否则这类规则会静默——尤其当你只对 `Alerting` 配了通知策略时。

## 认证与授权

在 Grafana 授权方面，我们一直追求的是让管理员和团队能以简单的方式给出恰到好处的访问权限。正因为如此，新团队才能轻松开始用 Grafana 做可观测性，Grafana 也才能在一个大型组织里铺开。

### 在 Terraform 中创建并分配角色

*在 Grafana Enterprise 和 Grafana Cloud Advanced 中正式可用*

我们增强了 [Terraform provider](https://github.com/grafana/terraform-provider-grafana)：现在你可以用 Grafana 的 `role_assignment` 资源在 Terraform 里把固定角色和自定义角色分配给用户、团队和服务账号。如果你已经在用 Terraform，这就能以可版本化、可重复的方式预置用户权限。除了定义角色、授予 dashboard 与数据源权限之外，Terraform 现在覆盖了你在 Grafana 中所需的全部权限范围，使其成为基于角色的访问控制（RBAC）的一等用户界面。

### UI 更新

*以下所有特性在 Grafana Enterprise 和 Grafana Cloud Advanced 中正式可用*

#### 创建和编辑团队时的角色选择器

我们让给新团队分配角色、把自定义角色分组变得可行——UI 里新增了角色选择器。这是一个小而强的改进，让创建团队、并在开头就高效地赋予权限变得更容易。

*原文配图：新建团队时弹出的角色选择器。*

#### 把自定义角色组织成组

如果你在 Grafana 里创建了很多自定义角色（例如针对特定 dashboard 或 folder 的编辑角色，或者公司里某些团队的专属角色），现在可以把它们组织成组，以便更高效地导航、浏览和分配自定义角色。关于自定义角色的更多信息，见[创建自定义角色的文档](https://grafana.com/docs/grafana/latest/developers/http_api/access_control/?pg=grafana-9-2-release-new-grafana-panel-help-options-grafana-oauth-updates-simplified-variable-editor-for-grafana-loki-and-more&plcmt=in-text#create-a-new-custom-role)。

*原文配图：按组归类后的自定义角色列表。*

### Grafana SSO 升级

*以下所有特性在 Grafana Enterprise、Grafana Cloud Pro 和 Grafana Cloud Advanced 中正式可用*

#### 把一个用户映射到 Grafana 中的所有组织

现在你可以把 `*` 作为 Grafana 组织，从而把某个 SAML 组织里的所有用户加到所有已存在的 Grafana 组织中。更多信息见 Grafana 文档中的[配置 SAML 认证一节](https://grafana.com/docs/grafana/next/setup-grafana/configure-security/configure-authentication/saml/?pg=grafana-9-2-release-new-grafana-panel-help-options-grafana-oauth-updates-simplified-variable-editor-for-grafana-loki-and-more&plcmt=in-text#configure-organization-mapping)。

#### 从 OAuth 分配 Server Admin 权限

现在你可以为 GitLab、GitHub、AzureAD、Okta 和 Generic OAuth 集成把 OAuth 的组和角色映射到 Server Admin。要启用这个功能，在对应的 OAuth 集成配置段里把 `allow_assign_grafana_admin` 配置项设为 `true`。更多信息见各 OAuth 客户端的[认证配置文档](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-authentication/?pg=grafana-9-2-release-new-grafana-panel-help-options-grafana-oauth-updates-simplified-variable-editor-for-grafana-loki-and-more&plcmt=in-text)。

## 进一步了解 Grafana 9.2

新特性的完整清单见 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、[changelog](https://github.com/grafana/grafana/blob/master/CHANGELOG.md) 或 [Grafana 9.2 新特性文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v9-2/?pg=blog&plcmt=body-txt)。

你也可以来 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=grafana-9-2-release-new-grafana-panel-help-options-grafana-oauth-updates-simplified-variable-editor-for-grafana-loki-and-more&plcmt=in-text)和我们讨论任何新特性、工作流，或者如何把这些变更融进你的 dashboard、查询和可视化里。

另外，可以免费点播我们的 webinar [《Grafana 上手》](https://grafana.com/go/webinar/getting-started-with-grafana/?pg=blog&plcmt=body-txt)！

## 升级到 Grafana 9.2

今天就下载 [Grafana 9.2](https://grafana.com/grafana/download?utm_source=blog&utm_campaign=v92&pg=grafana-9-2-release-new-grafana-panel-help-options-grafana-oauth-updates-simplified-variable-editor-for-grafana-loki-and-more&plcmt=in-text)，或者在 [Grafana Cloud](https://grafana.com/get/?pg=blog&plcmt=body-txt) 上试用 Grafana 9.2——它有一个慷慨的永久免费层，以及适配各种用例的方案。[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！

关于升级 Grafana 安装的更多信息，请参阅 [Grafana 升级文档](https://grafana.com/docs/grafana/latest/setup-grafana/upgrade-grafana/?pg=blog&plcmt=body-txt)。

## 谢谢！

特别感谢所有通过提交 PR、bug 报告和反馈做出贡献的 Grafana 用户！另外，社区还帮助我们把 Controls 支持加到了 Storybook 里的所有 story 上。Storybook Controls 让你能动态控制单个组件，看看它们如何工作、你可以怎么用。欢迎浏览 [https://developers.grafana.com/](https://developers.grafana.com/?pg=grafana-9-2-release-new-grafana-panel-help-options-grafana-oauth-updates-simplified-variable-editor-for-grafana-loki-and-more&plcmt=in-text) 上的 Grafana React 组件库。

---

## 总结

- **本版最值得试的是面板求助向导**。它把「支持工单里来回复述配置」这件事产品化，产出的快照 dashboard 自带原始数据与 panel 结构，复现成本从「几轮对话」降到「打开一个 dashboard」。
- **Canvas 面板是方向性信号，不是今天就能上位替代的面板**。beta 阶段放在 OSS，说明定位是给定制化需求兜底，而不是取代 time series、stat 这类标准面板。
- **Loki 变量编辑器的下拉化解决的是「语法门槛」而非「能力上限」**。它和 9.0 的查询构建器是同一个思路——把 LogQL 的常见写法从手写改成点选，且对已有变量向后兼容。
- **唯一需要主动处理的是告警状态语义变更**。新 error 规则默认 `Error`，已有规则不受影响；如果通知策略只挂了 `Alerting`，记得给 `Error` 补一条路由。
- **RBAC 与 SSO 的增强都落在「减少手工操作」上**：Terraform 补齐 `role_assignment` 后，权限可以像 dashboard 一样被 review 和回滚；`allow_assign_grafana_admin` 让 Server Admin 的授予也能跟随身份提供方的组映射。
