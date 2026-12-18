# Grafana v5.0 正式发布

> 原文标题：Grafana v5.0 Released
> 原文链接：https://grafana.com/blog/grafana-v5-0-released/
> 发布日期：2018-03-02

---

## 核心要点

- 2017 年全年投入的 v5.0 是 Grafana 历史上改动最大的一次版本，重点不在堆功能，而在重写核心的 dashboard 布局引擎与页面 UX。
- 新的网格布局让面板独立定位、自由拖动缩放，行（row）不再是布局的必需品；旧 dashboard 会自动迁移，但 **v5.0 保存的 dashboard 无法再被旧版本打开**。
- 首次引入 Dashboard Folders、Teams、Permissions 三级组织能力，面向「dashboard 多、团队多」的大型安装。
- datasource 与 dashboard 都可以通过配置文件 provisioning，把 dashboard 定义推进版本控制，是 GitOps 化的起点。
- 新增 Light Theme 大改版、Graphite v1.1 的 tag 查询支持，以及查询编辑器内嵌函数文档。

## 导读

这篇是 Grafana v5.0 的发布公告，回答的是「为什么 v5 值得升级、升级后会变什么样」。作者把 v5 的定位说得很清楚：它不像以往版本那样以单个杀手级功能取胜，而是把力气花在打磨已有核心能力上——重新设计布局系统与页面交互、补齐多团队场景需要的权限模型、把配置从 GUI 点击搬到文件里。文中最值得注意的两条硬信息是：dashboard 的存储格式变了，v5 保存的 dashboard 与旧版本双向不兼容；以及 provisioning 从「只能调 HTTP API」变成「读配置文件并写入数据库」，这一步直接决定了后来 Grafana 能不能进 Git 仓库。读完你能拿到 v5.0 全部新特性的清单、每项特性的动机，以及升级前必须知道的兼容性边界。

---

我们为 Grafana v5 已经工作了 2017 年的大部分时间，现在它终于就绪了！这个版本的重要性与以往不同：我们的主要精力放在了改进 Grafana 的核心功能与属性上。这意味着大幅改进的 UX 与页面设计、由全新网格布局系统带来的更简单灵活的 dashboard 搭建方式；通过新增 Dashboard Folders、Teams 与 Permissions 获得的对大型安装的更好支持；以及让 datasource 与 dashboard 可以从文件配置，从而改善 provisioning / cloud-native 场景。

这是 Grafana 有史以来最重大的一次更新。

**立即下载 Grafana 5.0**

## Grafana v5.0 有什么新东西

- [新的 Dashboard 布局引擎](#新的-dashboard-布局引擎)让拖放与缩放体验轻松得多，并带来新的布局类型。
- [新的 UX](#新的-ux)。UI 在外观与功能上都有巨大改进。
- [新的 Light Theme](#新的-light-theme)现在看起来真的很好看。
- [Dashboard Folders](#dashboard-folders)帮你把 dashboard 组织好。
- [Permissions](#dashboard-folders)作用于文件夹与 dashboard，便于管理规模较大的 Grafana 安装。
- [把用户编成 team](#teams)，并在新的权限系统里使用它们。
- [Datasource provisioning](#数据源)让通过配置文件设置 datasource 成为可能。
- [Dashboard provisioning](#dashboards)让通过配置文件设置 dashboard 成为可能。
- [Graphite Tags 与内嵌函数文档](#graphite-tags-与内嵌函数文档)。

### 展示新功能的视频

## 新的 Dashboard 布局引擎

新的 dashboard 布局引擎让移动与调整面板尺寸变得容易得多，因为其他面板现在会以非常直观的方式让开位置。面板独立定尺寸，所以布局不再需要用 row 来组织。这打开了很多新的布局类型，不同高度的面板可以轻松对齐。看看上面视频里的新网格，或者直接去 [play 站点](https://play.grafana.org) 体验。你现有的所有 dashboard 都会自动迁移到新的位置系统，看起来几乎一模一样。新的面板位置意味着在 v5.0 中保存的 dashboard 与旧版本 Grafana 不兼容。

## 新的 UX

几乎每个页面的 UX 都有显著改进。所有页面（dashboard 页面除外）都采用了新的标签页式布局，改善了页面之间的导航。侧边菜单也有不小变化。你仍然可以点击 Grafana logo 把侧边菜单完全隐藏。

## Dashboard 设置

## 新的 Light Theme

这个主题近几年没怎么被照顾，我们觉得是时候给它来一次大修了。我们对结果非常满意。

## Dashboard Folders

Grafana v5.0 带来的重磅新功能是 dashboard folders。现在你可以把 dashboard 组织到文件夹里，当你有很多 dashboard 或有多个团队时非常有用。

- 新的搜索设计为每个文件夹、已加星标（starred）以及最近查看过的 dashboard 增加了可展开区块。
- 新的 dashboard 管理页面支持批量操作，并提供文件夹设置与权限的视图。
- 可以对文件夹设置权限，其中的 dashboard 会继承这些权限。

## Teams

team 是 Grafana v5 里的新概念。它其实就是一组用户，可以用在面向 dashboard 与文件夹的新权限系统里。只有 admin 能创建 team。我们希望在后续版本里围绕 team 做更多事情，比如与 LDAP 集成、team 落地页。

## Permissions

你可以给文件夹与 dashboard 分配权限。默认基于用户角色的权限可以被移除，替换为具体的 team 或用户，从而对「某个用户能看到什么、能编辑什么」有更强的控制。

dashboard 权限只限制用户能查看和编辑哪些 dashboard 与文件夹，不限制用户能访问哪些数据源，也不限制用户能发出什么查询。

## 从配置做 provisioning

在以前的 Grafana 版本里，你只能用 API 来 provisioning 数据源与 dashboard。但那要求服务先跑起来，你才能开始创建 dashboard，而且你还得为 HTTP API 准备好凭证。在 v5.0 里我们决定改善这个体验，新增了一套基于配置文件的主动 provisioning 系统。这让 GitOps 变得更自然，因为数据源与 dashboard 可以通过受版本控制的文件来定义。我们希望后续扩展这套系统，把 users、orgs 和 alerts 也支持上。

下图是这套 provisioning 的链路：

![配置文件是事实来源，Grafana 启动时把它读入并写进数据库；正因为落在数据库里，dashboard 才能被 star、被设为 home dashboard、被单独授权，而 GUI 默认只读。](/images/posts/grafana/079-grafana-v5-0-released/01-provisioning.svg)

### 数据源

数据源现在可以用配置文件设置。这些数据源默认无法从 Grafana GUI 编辑。也可以从配置文件里更新和删除数据源。更多信息见 [data source provisioning 文档](https://grafana.com/docs/administration/provisioning/?pg=grafana-v5-0-released&plcmt=in-text#datasources)。

### Dashboards

我们还弃用了 `[dashboard.json]`，改用新的 dashboard provisioner，它让磁盘上的 dashboard 与 Grafana 数据库里的 dashboard 保持同步。相比旧的 `[dashboard.json]` 特性，dashboard provisioner 有多个优势。我们不再把 dashboard 存在内存里，而是插入数据库，这使得给 dashboard 加星标、把某个 dashboard 设为 home dashboard、设置权限，以及其他那些「期望 dashboard 存在于数据库里」的 Grafana 功能都成为可能。更多信息见 [dashboard provisioning 文档](https://grafana.com/docs/administration/provisioning/?pg=grafana-v5-0-released&plcmt=in-text#dashboards)

> 💡 **译注**：这里换掉的不只是一个配置项，而是 dashboard 的生命周期归属。旧的 `[dashboard.json]` 走的是「启动时把 JSON 读进内存、渲染时直接吐出」的路径，dashboard 在 Grafana 眼里只是一个外部文件，因此 star、home dashboard、权限这些需要持久化状态的功能全都用不了。新的 provisioner 反过来：文件只负责「声明期望状态」，启动和轮询时把状态写进数据库，实际读写都在数据库上发生——文件与数据库的差异体现在 `version` 与 `updated` 时间戳上，文件变了才更新。这也是后来 Grafana 的 provisioning 一直保持的模型：文件管声明，数据库管运行时；代价是被 provision 的 dashboard 在 UI 里改不动，改了下次同步就被覆盖。

## Graphite Tags 与内嵌函数文档

Graphite 查询编辑器已经更新，支持最新的 Graphite 版本（v1.1），该版本新增了许多函数并支持按 tag 查询。你现在还可以直接在查询编辑器里查看函数文档！

更多内容见 [Graphite Tag Support](http://graphite.readthedocs.io/en/latest/tags.html?highlight=tags)。

## Changelog

完整的特性、变更与 bug 修复列表见 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

## 下载

前往 [下载页面](https://grafana.com/grafana/download?pg=grafana-v5-0-released&plcmt=in-text) 获取下载链接与说明。

## 致谢

非常感谢所有通过提交 PR、bug 报告与反馈做出贡献的 Grafana 用户！

## 总结

- v5.0 的主线是「重做核心」而不是「新增功能」：布局引擎、页面 UX、主题、权限模型四处大改，其中布局引擎的变化直接带来存储格式的破坏性变更。
- 兼容性只有单向：旧 dashboard 能自动迁移到新位置系统，但 v5.0 保存过的 dashboard 回不到旧版本——升级前要确认没有仍在跑旧版本的协作方。
- Permissions 的边界容易被误读：它只管「能不能看到/编辑这个 dashboard 或文件夹」，**不管数据源访问**，也不管查询能力，真正的数据隔离仍要靠数据源侧的认证。
- provisioning 的价值在于把 dashboard 与 datasource 变成受版本控制的文件，代价是被 provision 的对象默认在 GUI 里只读，改动要通过改文件完成。
- Teams 在 v5.0 里只是「一组用户」的最小实现，LDAP 集成和 team 页面要等后续版本，别按完整 RBAC 的预期去设计。
