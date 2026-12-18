# Grafana v6.4 发布

> 原文标题：Grafana v6.4 Released
> 原文链接：https://grafana.com/blog/grafana-v6-4-released/
> 发布日期：2019-10-03

---

## 核心要点

- 最底层的改动是数据模型与查询执行生命周期：DataFrame 改成列式（columnar）布局，数据源查询接口从只返回 `Promise<result>` 扩展为可选 `Observable<result>`，为流式数据打底。
- 第一个由这套改动直接催生的功能是面板间共享查询结果：把数据源选成 `-- Dashboard --` 再选定某个面板，一次昂贵查询可以同时喂给 graph、table、singlestat；其上还叠加了 transform 步骤（alpha，需改配置文件启用）。
- 新增 logs 面板（beta），可展示 Elastic、Influx、Loki 的日志行，建议与 graph 面板并排；dashboard 上不推荐开 live tail，应改用页面顶部的刷新器保持全页面板同步。
- Loki 在本版可直接作为 dashboard 面板数据源，也能把日志以 annotation 形式叠加到图表上；Explore 的 live tailing 支持暂停，暂停后可查看最后 1,000 行而不被新日志打断。
- PhantomJS 被标记为弃用并将于未来版本移除，启动时会打印弃用警告，官方建议迁移到 Grafana Image Renderer 插件；Docker 镜像改用 Alpine 3.10 基础镜像。
- 企业版带来 Reporting（把 dashboard 导成 PDF 并按计划邮件发送，仅 Organization Admin）与 GitLab OAuth 的 Team Sync 支持。

## 导读

这是 Grafana 6.4 的官方发布说明，重点不在「加了哪些小功能」，而在一次结构性的换底：DataFrame 变成列式、查询接口支持 Observable、并引入 transform 阶段——这三件事共同构成了后来 Grafana 支持流式与多次变换的基础。本篇按官方顺序逐项过了一遍新特性，并补上每项的适用边界：哪些还是 alpha/beta、哪些只在企业版、哪里不该用（比如在 dashboard 上开 live tail）。读完你能判断升级到 6.4 后自己该改什么（PhantomJS 换成 image renderer）、能立刻用什么（面板间共享查询结果、logs 面板、Loki 进面板），以及哪些能力还得等一两个版本才敢上生产。

---

Grafana 6.4 带来了大量新功能和增强，背后是围绕数据模型与查询执行的大量工作，这些工作将为未来的强大能力打底。

其中一些新能力已经能在本版里看到，比如在面板之间共享查询结果。

立即下载

## 亮点

- [**Explore：**](#go-back-to-dashboard-from-explore) [返回 dashboard（带着查询改动）](#go-back-to-dashboard-from-explore)
- [**Explore：**](#live-tailing-improvements) [Live tailing 改进](#live-tailing-improvements)
- **Loki：** 把日志作为 annotation 显示在 dashboard 图表上
- **Loki：** 在 dashboard 面板里使用 Loki
- [**面板：**](#new-logs-panel) [新增 logs 面板](#new-logs-panel)
- [**面板：**](#data-links-improvements) [Data Links 改进](#data-links-improvements)
- [**Graph：**](#series-override-to-turn-constant-into-a-line) [用 series override 把常量（单点）变成一条线](#series-override-to-turn-constant-into-a-line)
- [**Dashboard：**](#share-query-results-between-panels) [在面板之间共享查询结果](#share-query-results-between-panels)
- [**插件：**](#alpha-version-of-grafana-toolkit) [grafana-toolkit 的 alpha 版本](#alpha-version-of-grafana-toolkit)
- [**图像渲染：**](#phantomjs-deprecation) [PhantomJS 弃用](#phantomjs-deprecation)
- [**Docker：**](#alpine-based-docker-image) [基于 Alpine 的 docker 镜像](#alpine-based-docker-image)
- [**LDAP：**](#ldap-debug-ui) [调试界面](#ldap-debug-ui)
- [**企业版**](#reporting)[：Reporting](#reporting)
- [**企业版**](#gitlab-oauth-team-sync-support)[：GitLab OAuth Team Sync 支持](#gitlab-oauth-team-sync-support)

### 从 Explore 返回 dashboard

为了加速那些需要在 Explore 与 dashboard 之间反复切换的工作流，我们加了一个能力：从面板的下拉菜单进入 Explore 之后，可以回到出发时的那个 dashboard。

![Explore 工具栏上的「Back」按钮，点它右侧的箭头会展开「Return to panel with changes」](https://a-us.storyblok.com/f/1022730/ee8429bb54/explore_panel_menu.png)

进入 Explore 之后，你会在 Explore 工具栏上看到一个「Back」按钮。

直接点这个按钮就会回到原来的 dashboard；如果你想把在 Explore 里做的改动带回 dashboard，点按钮旁边的箭头，会展开一个「Return to panel with changes」菜单项。

### Live tailing 改进

在 6.4 里，你可以暂停 live tail 视图，此时能查看最后 1,000 行日志，而不会被陆续进来的新日志打断。你可以手动按暂停按钮，也可以直接向上滚动去看更早的日志——这时 live tailing 会自动暂停。要继续实时跟踪，按恢复按钮即可。

我们还做了一些性能优化，让吞吐更高的日志流也能 live tail；另外修了一批 UI 问题，比如更一致的样式、以及对新到日志的高亮。

### 新的 logs 面板

logs 面板用来显示支持日志的数据源返回的日志行，例如 Elastic、Influx 和 Loki。通常你会把它放在 graph 面板旁边，用来展示相关进程的日志输出。

限制：虽然 logs 面板在 dashboard 里也能开启 live tailing，但我们建议把 live tailing 用在 Explore 里。在 dashboard 上，应该改用页面顶部的刷新器，以保持所有面板的数据同步。注意 logs 面板目前仍是 beta，我们很希望收到反馈。

## Data Links 改进

Grafana 6.3 引入了创建 [Data Links](https://grafana.com/blog/2019/08/27/new-in-grafana-6.3-easy-to-use-data-links/?pg=grafana-v6-4-released&plcmt=in-text) 的新方式。Grafana 6.4 改进了 Data Links，并把它加到了 Gauge 与 Bar Gauge 面板里。

有了 Data Links，你可以定义指向其他 dashboard 与系统的动态链接。链接现在可以引用模板变量，也可以引用查询结果，比如 series 名与标签、字段名、值和时间。

关于 Data Links 及其用法，详见[文档](https://grafana.com/docs/features/panels/graph/?pg=grafana-v6-4-released&plcmt=in-text#data-link)。

## 用 series override 把常量变成一条线

有些 graph 查询结果每个 series 只有一个数据点，但可以借助 [series overrides](https://grafana.com/features/panels/graph/?pg=grafana-v6-4-released&plcmt=in-text#series-overrides) 在 graph 面板里显示出来。要让一条水平线穿过该数据点的 Y 值、横跨整张图，加一个 series override 并选择 `Transform > constant`。

## 在面板之间共享查询结果

Grafana 6.4 延续了 6.3 开始的工作：构建一套能支撑健壮分析与流式处理的数据模型和查询执行生命周期。这些改动主要是结构性的，为未来版本里的强大功能打地基。

所有这一切解锁的第一个新功能，就是面板之间可以共享查询结果。举例来说，如果你有一个昂贵的查询，可以把同一份结果同时可视化成 graph、table 和 singlestat 面板。要复用另一个面板的查询结果，把数据源选成 `-- Dashboard --`，然后选择那个面板。

为了让共享查询结果更强大，我们还引入了一个 transform 步骤，让你可以只选取查询结果中的特定部分再做变换。这个新的 transform 功能处于 [alpha](https://grafana.com/docs/installation/configuration/?pg=grafana-v6-4-released&plcmt=in-text#enable-alpha) 状态，必须在配置文件里启用。

我们的主数据模型 DataFrame 现在采用[列式](https://en.wikipedia.org/wiki/Column-oriented_DBMS)布局，这会让前端处理更容易。DataSource 查询接口也做了更新，以便更好地支持流式：结果现在可以返回 `Promise<result>`，也可以返回 `Observable<result>`。关于实时数据流，未来还会有更多，敬请关注！

> 💡 **译注**：为什么把 `Promise` 换成 `Observable` 是件大事？`Promise` 只能兑现一次——查询返回一批数据、然后结束；而 `Observable` 是一条可以持续推送的事件流。日志的 live tail、流式指标这类场景，数据永远「还没结束」，用 `Promise` 建模就只能靠轮询或另开通道。所以这次改动不是换了个类型写法，而是把「一次查询 = 一个批次」这个前提改成了「一次查询 = 一段时间内的事件序列」，面板间共享查询结果正是这套生命周期就位之后第一个能安全落地的功能。

## grafana-toolkit 的 alpha 版本

[grafana-toolkit](https://www.npmjs.com/package/@grafana/toolkit/v/6.4.0-beta.1) 是我们为简化插件开发者日常所做的尝试。它是一个 CLI，帮助开发者把精力放在插件的核心价值上，而不是耗费在搭环境、写配置、跑测试和构建这些仪式性工作上。它以 NPM 包的形式发布，标签为 `next`。

关于 grafana-toolkit 的更多内容，可以读[它的 Readme](https://github.com/grafana/grafana/blob/master/packages/grafana-toolkit/README.md)，也可以直接用我们的 [react 面板](https://github.com/grafana/simple-react-panel)或 [angular 面板](https://github.com/grafana/simple-angular-panel)模板上手试试。

## PhantomJS 弃用

用于渲染 dashboard 与面板图像的 [PhantomJS](https://phantomjs.org/) 已被标记为弃用，并将在未来的 Grafana 版本中移除。从现在起，如果 Grafana 启动时检测到 PhantomJS 在用，就会打印一条弃用警告。

请考虑从 PhantomJS 迁移到 [Grafana Image Renderer 插件](https://grafana.com/grafana/plugins/grafana-image-renderer?pg=grafana-v6-4-released&plcmt=in-text)。

## 基于 Alpine 的 Docker 镜像

Grafana 的 Docker 镜像现在基于 Alpine 3.10，并且在扫描镜像安全漏洞时，从现在起应该报告零漏洞。

## LDAP 调试界面

在听取了客户反馈之后，我们一直在改进与 LDAP 对接认证和同步的配置体验。我们很高兴推出新的 LDAP Debug View。

你可以在里面看到：一个用 LDAP 认证的用户会被如何映射，以及你的 LDAP 集成是否工作正常。此外，它提供了一种更简单的方式来测试与 LDAP 服务器的集成，并清楚地看到两边系统之间属性是如何映射的。

该功能目前仅限 Grafana Server Admin 使用。

关于这个新功能的用法，请参考[指南](https://grafana.com/docs/auth/ldap/?pg=grafana-v6-4-released&plcmt=in-text#ldap-debug-view)。

## Grafana Enterprise

### Reporting

企业版用户长期以来的一个常见需求，是能为 Grafana 配置报表（reporting），现在它来了。一份 report 就是某个 Grafana dashboard 的 PDF。除了生成 PDF，你还能设定计划（schedule），让报表在你方便的时间通过邮件发给你自己（或任何感兴趣的人）。

![Grafana Enterprise 的报表配置界面：生成 PDF 并设定发送计划](https://a-us.storyblok.com/f/1022730/3d41b3f6aa/reports.jpeg)

该功能目前仅限 Organization Admin 使用。

### GitLab OAuth Team Sync 支持

GitLab OAuth 获得了 Team Sync 支持，从而可以把你的 GitLab Group 与 Grafana 里的 Team 同步起来。

[进一步了解 Team Sync](https://grafana.com/docs/auth/team-sync/?pg=grafana-v6-4-released&plcmt=in-text)。

## 升级

参见[升级说明](https://grafana.com/docs/installation/upgrading/?pg=grafana-v6-4-released&plcmt=in-text#upgrading-to-v6-4)。

## 变更日志

完整的新功能、变更与 bug 修复列表请见 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

## 下载

前往[下载页](https://grafana.com/grafana/download?utm_source=blog&utm_campaign=v64&pg=grafana-v6-4-released&plcmt=in-text)获取下载链接与说明。

## 致谢

衷心感谢所有通过提交 PR、bug 报告和反馈来贡献的 Grafana 用户！

## 总结

- 升级到 6.4 前最该做的一件事，是把图像渲染从 PhantomJS 迁到 Grafana Image Renderer 插件——PhantomJS 只是被标弃用，未来版本会直接移除，届时依赖它导出 PNG 的报表与告警会静默失败。
- 面板间共享查询结果的价值在「昂贵查询只跑一次」：数据源选 `-- Dashboard --`，一份结果复用到 graph/table/singlestat，注意被复用的面板本身也要在 dashboard 上、并且已经执行过查询。
- 共享之上叠加的 transform 还是 alpha，需要改配置文件启用；在生产环境里先当试验能力，别把关键视图建在它上面。
- logs 面板是 beta，dashboard 上别开 live tail：dashboard 的数据一致性由顶部刷新器统一驱动，面板各自实时期只会让同一页上的数据来自不同时间点。
- Loki 在这个版本正式进入 dashboard 面板并可作为 annotation 来源，是把日志与指标放在同一时间轴上对齐的关键一步。
