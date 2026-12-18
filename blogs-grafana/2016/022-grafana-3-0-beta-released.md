# Grafana 3.0 Beta 发布

> 原文标题：Grafana 3.0 Beta Released
> 原文链接：https://grafana.com/blog/grafana-3-0-beta-released/
> 发布日期：2016-04-01

---

## 核心要点

- Grafana 3.0 beta 是项目史上最大的一次更新：相比三个月前的版本累计 1500+ commits、30+ 贡献者。
- 插件体系被重新设计：Data Source 插件架构重写，并新增 Panel 插件与 App 插件（后者可打包面板、数据源、Dashboard 与页面）。
- 配套上线 Grafana.net 预览版，作为插件与 Dashboard 的中央仓库，同时提供 `grafana-cli` 命令行安装插件。
- 样式层彻底换血：删掉 Bootstrap 2.3 + Bootswatch 深色主题 + 大量覆盖补丁的旧底子，改用自研 SASS，并把代码迁往 ES6 与 TypeScript。
- 商业支持订阅正式开放售卖，但明确不走 open core 路线——Grafana 保持 100% 开源。
- Alerting 没能进入这个 beta，团队选择先把可扩展性和技术债处理掉；InfluxDB 0.8 与 KairosDB 数据源从此不再随包发布。

## 导读

这篇是 Grafana 3.0 beta 的发布公告，回答的是「3.0 到底改了什么、值不值得现在升级」。答案是：功能增量集中在**可扩展性**上——插件从「只有数据源一种」变成 Panel / Data Source / App 三类，装插件不再需要重新编译 Grafana，`grafana-cli` 从 Grafana.net 拉包即可。同时 UI、Playlist、标注、三个主力数据源都做了改进，前端样式底座被整体替换。读完你会清楚三件事：插件模型长什么样、App 插件为什么是一次分发方式的变更，以及升级时哪些地方会破——尤其是自研数据源/面板必须按新 API 重写、模板变量格式被简化。

---

就是今天！我们很高兴宣布 Grafana 3.0 beta 发布，同时带来 [Grafana.net](https://grafana.com/?pg=grafana-3-0-beta-released&plcmt=in-text) 的预览版。距离上一个版本大约三个月，这段时间我们一直非常忙。这是 Grafana 有史以来最大的一次更新，包含 30 多位贡献者提交的 1500 多个 commit。

继续往下读，了解 3.0 都有哪些新东西，或者：

下载 Grafana 3.0。在线 Demo。

## 发布亮点

### 商业支持

Grafana 的商业支持订阅现已[正式开放](https://grafana.net/support/plans/)。

Raintank 承诺 Grafana 走 100% 开源的路线。我们不想走「open core」（开放核心）那条路。如果你的组织认为 Grafana 有价值，请考虑购买订阅——你可以直接从 Grafana 核心团队获得支持、bug 修复和培训。

> 💡 **译注**：open core 指的是「核心开源、高级功能闭源收费」的商业模式。这条路赚钱更快，但会在社区里制造一条隐形的功能分界线——用户提的 PR 可能被告知「这个我们商业版要做」。Grafana 这里把商业模式押在**支持订阅**而不是功能阉割上，代价是收入只能来自服务，好处是插件生态可以放心长——因为插件作者不必担心自己写的东西哪天被官方闭源版本吃掉。

### 插件

随着 Grafana 越来越流行，要跟上所有关于新功能、新面板、新数据源、新能力的请求变得越来越困难。对一个社区如此活跃的开源项目来说，频繁地说「不」是件令人沮丧的事。

团队认为，是时候通过插件支持来大幅提升可扩展性了。Grafana 3.0 带来了一套完全重做的插件 SDK / API。

我们重构了 **Data Source** 插件架构，并新增了两种插件类型：

- **Panel** 插件：为 Dashboard 增加新的面板类型。
- **App** 插件：把 **Panel** 插件、**Data Source** 插件、Dashboard 和 Grafana **页面**打包在一起。App 是在 Grafana 内部提供完整体验的好办法。

> 💡 **译注**：三种插件不是并列关系，而是「一层套一层」。Data Source 只负责把查询翻译成后端能懂的语言、把返回结果塞回时序结构；Panel 只负责把时序数据画出来；App 则是前两者的**分发容器**——它可以把「一套 Zabbix 数据源 + 两个专用面板 + 三张预置 Dashboard + 一个配置页」打成一个包，用户 `grafana-cli` 装一次就得到完整体验。这一层容器是 3.0 真正的设计增量：它把「装插件」从「装一个零件」变成「装一个产品」。

![Grafana 3.0 的插件模型与分发链路：三类插件构成公共契约，grafana-cli 从 Grafana.net 拉包落到本地插件目录，Grafana 启动时扫描注册，无需重新编译。](/images/posts/grafana/022-grafana-3-0-beta-released/01-plugin-architecture.svg)

### Grafana.net

一个 [Grafana.net](https://grafana.com/?pg=grafana-3-0-beta-released&plcmt=in-text) 的预览版随本次发布一起上线。我们认为它是 Grafana 的完美补充。

[Grafana.net](http://Grafana.net) 目前提供一个中央仓库，社区可以在这里发现并分享面向 Grafana 3.0 及以上版本的插件（Data Source、Panel、App）和 Dashboard。

我们还在开发一个托管的、兼容 Graphite 的 Data Source，它会针对 Grafana 的使用场景做优化。把现有的 Data Source 与这个 OpenSaaS 选项组合起来会很容易。

最后，[Grafana.net](http://Grafana.net) 还会成为管理你所有 Grafana 实例的枢纽。你可以监控它们的健康状态与可用性、执行 Dashboard 备份等等。

[Grafana.net](http://Grafana.net) 将与 Grafana 3.0 稳定版一起正式发布，不过你现在就可以先看看预览版、注册一个账号。

### grafana-cli

Grafana 3.0 附带一个新的命令行工具 `grafana-cli`。你可以用它轻松地从 [Grafana.net](http://Grafana.net) 安装插件。例如：

```
grafana-cli install grafana-pie-chart-panel
```

### 个性化与偏好设置

首页 Dashboard、时区和主题现在可以在 Organization 与用户 Profile 两个层级上定制。Grafana 还能记录最近查看过的 Dashboard，并把它们显示在 Dashboard 列表面板里。

### 改进的 Playlist

你现在可以保存 Playlist，并通过 Playlist 的 URL 启动它。如果你更新了一个正在运行的 Playlist，它会在下一个轮播周期之后生效。

这个能力很强大，因为它让你可以远程控制 Grafana。如果你在公司大堂有一块大电视在显示 Grafana，那就建一个名为 Lobby 的 Playlist，并在连着大堂电视的那台电脑上启动它。

之后你只需修改 Lobby 这个 Playlist，大堂里展示的 Dashboard 就会自动跟着变。

Playlist 甚至不必包含多个 Dashboard；你可以用这个特性周期性地、远程地重载整个 Dashboard（连同 Grafana 一起）。

你还可以用 Dashboard 的 **tag** 来定义 Playlist，让 Playlist 变成动态的。

> 💡 **译注**：远程控制能成立的关键在于「Playlist 的 URL 就是全部状态」——大堂那台机器不是被远程操作的，它只是一个停在某个 URL 上的浏览器，屏幕内容完全由服务端这份 Playlist 配置决定。所以「改配置」和「换屏幕」是同一个动作的两个时刻，中间隔着一个轮播周期。反过来说，这就是它的边界：延迟至少一个周期，且必须等这一轮跑完才切换，不适合需要秒级响应的场景。

![Playlist 的远程控制模型：编辑者只改服务端配置，大堂电视停在 Playlist URL 上，改动在下一个轮播周期生效；只放一个 dashboard 时它等价于远程定时整页刷新。](/images/posts/grafana/022-grafana-3-0-beta-released/02-playlist-remote-control.svg)

### 改进的 UI

我们一直努力聚焦于好看、易用、响应式的 UI。在这个版本里我们继续在这些方面投入了大量注意力。

Grafana 3.0 的 UI 有大幅更新，不仅更好看，还包含了不少可用性改进。侧边菜单现在是一个下拉菜单，你可以把它固定在侧边。Organization / Profile / Sign out 这几个侧边菜单链接被合并进了一个悬停时滑出的菜单。

此外，所有页面的表单和布局都做了更新，外观与操作流程更好、更一致。UI 上的改进与打磨有几百处之多。

这是新的侧边菜单在实际使用中的样子：

这是 Dashboard 设置页的新外观：

去 Play Site 体验一下这些 UI 变化。

### 改进的标注（Annotation）

现在可以在每条标注里定义一个链接。你可以把鼠标悬停在链接上并点击标注文字。这个特性在链接到具体的 commit 或工单、从而给用户呈现更详细信息时非常有用。

### Prometheus、InfluxDB 和 OpenTSDB 的改进

这三个内置的热门 Data Source 都在本版本中获得了各种改进。以下是部分亮点：

#### Prometheus

[Prometheus](https://grafana.com/oss/prometheus/?pg=grafana-3-0-beta-released&plcmt=in-text) 数据源现在支持 annotation。

#### InfluxDB

你现在可以在查询编辑器里选择 InfluxDB 的 policy。

Grafana 3.0 还带来了对 InfluxDB 0.11 的支持。

#### OpenTSDB

对 OpenTSDB 2.2 的支持更好了，并且现在支持毫秒精度。

### 更好的代码，更少的技术债

样式系统经历了一次大规模更新与清理。Grafana 1.x 和 2.x 建立在一个摇摇欲坠的旧样式地基上：先是 Bootstrap 2.3，然后叠了一个 Bootswatch 深色主题，再叠上大量自定义覆盖。这些已经被完全移除，我们换成了现代的、自研的、基于 SASS 的样式底座。此外，大量代码被迁移到了 ES6 和 TypeScript。

这些改动大幅提升了代码在未来的可维护性。

> 💡 **译注**：这一条看起来最不像「功能」，但它决定了后面几年 Grafana 能跑多快。样式层是典型的「覆盖式技术债」——每加一层覆盖，下一层就得覆盖前面所有层的组合结果，改一个颜色要试遍几十个选择器。换底座本身不产生任何用户可见的功能，但把后续每一次 UI 迭代的成本从「改一处崩三处」降到了「改一处」。同理，TypeScript 让插件作者能拿到类型提示，这是插件生态能长起来的前提之一。

### Alerting 去哪了？

我们知道很多人都在等 alerting 功能，遗憾的是它没能进入这个 beta。

我们理解很多人感到失望、急于在 Grafana 里用上告警，但团队强烈认为短期内提升可扩展性和处理技术债更重要，这会给我们一个更坚实的基础去在上面构建 alerting。我们花了很大力气确保代码库保持现代且高质量。

我们并非轻率地做出这个决定，希望用户能理解我们选择背后的逻辑。Grafana 3.0 稳定版发布之后，我们会回过头来做 Alerting。

### 破坏性变更

来自 v2.6 的 Dashboard 是兼容的，应该不需要手工修改。但在一些边缘场景下，使用了模板化（templating）的 Dashboard 可能会失效。如果遇到这种情况，进入该模板变量的编辑视图并点击 Update 按钮即可。原因是我们简化了变量格式系统：模板变量现在存储时不带任何格式（glob/regex 等），这些格式在变量被插值（interpolate）时才即时应用。

- 插件 API：插件 API 发生了变化，因此如果你在使用自定义的数据源（或面板），它们也需要相应更新。
- InfluxDB 0.8：这个数据源不再随版本发布，你仍然可以从 [Grafana.net](https://grafana.com/?pg=grafana-3-0-beta-released&plcmt=in-text) 手工安装。
- KairosDB：这个数据源同样不再随 Grafana 发布，你可以从 [Grafana.net](https://grafana.com/?pg=grafana-3-0-beta-released&plcmt=in-text) 手工安装。

### Changelog

3.0 版本包含的全部内容的详细列表以及对应 GitHub issue 的链接，请查看 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md) 文件。

---

## 总结

- **3.0 的主题是可扩展性，不是功能**：真正的新能力是插件契约（Panel / Data Source / App）加 `grafana-cli` 与 Grafana.net 仓库这条分发链，业务功能只是顺带改进。
- **升级前先清点自研插件**：插件 API 变了，任何自定义 Data Source 或 Panel 都必须按新 API 改一遍，这是本次唯一需要写代码才能跨过的破坏性变更。
- **模板变量会「看起来坏了」**：变量存储格式改成不带 glob/regex、插值时再套用，边缘场景下旧 Dashboard 的筛选会失效；修法不是改 JSON，而是进编辑视图点一次 Update 让它按新格式重存。
- **被移出的数据源要自己补**：InfluxDB 0.8 与 KairosDB 不再随包发布，从 Grafana.net 手工安装，否则升级后这两个数据源的面板会直接报错。
- **Alerting 不在这一版**：团队明确把技术债清理排在告警之前，别把 3.0 beta 当成告警可用版本。
- 一句话：3.0 是把 Grafana 从「一个 Graphite 前端」变成「一个装插件的平台」的那一版。
