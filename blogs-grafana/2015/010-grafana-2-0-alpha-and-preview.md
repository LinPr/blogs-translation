# Grafana 2.0 Alpha 与预览版

> 原文标题：Grafana 2.0 Alpha and Preview
> 原文链接：https://grafana.com/blog/grafana-2-0-alpha-and-preview/
> 发布日期：2015-02-11

---

## 核心要点

- Grafana 2.0 的改动已进 `grafana/grafana` 的 `develop` 分支和 `grafana/grafana:develop` 镜像，但没有二进制包、不能上生产，beta 目标在 3 月上中旬。
- 新增的 Go 后端默认内嵌 sqlite3 存 dashboard，不再强依赖 Elasticsearch；已有的 InfluxDB / Elasticsearch dashboard 可走账号页导入。
- 后端能把任意 panel 渲染成 PNG，当前只是 share panel 里的一个链接，官方预期它会成为 Slack / Hipchat 通知与未来 alerting 配图的基础。
- User / Account 模型取自 Google Analytics：dashboard、data source 挂在 Account 上，用户以 `Admin` / `Editor` / `Viewer` 三种 Role 关联账号。
- 小规模部署可开 single account mode（新用户自动落到指定账号）或 anonymous access（完全不要鉴权）；LDAP 只在路线图上，尚未实现。

## 导读

这篇是 2015 年 2 月 11 日发布的 Grafana 2.0 alpha 说明，回答的是「2.0 变成了什么样、现在能不能用、什么时候能用」。结论是：2.0 的实质变化是给 Grafana 补上了一个 Go 后端——于是它终于有了内嵌存储、用户与账号体系、服务端 PNG 渲染；代价是原本「纯前端、扔一个目录就能跑」的形态变成了可选项。读完你会知道 alpha 阶段能怎么试、后端解决了哪些 1.x 的问题、以及必须先想清楚的一件事：上 2.0 就要开始管用户和权限了。

---

## 代码与 Docker 镜像

Grafana 2.0 的前后端改动现在已经在 GitHub 上 grafana 主仓库的 [develop](https://github.com/grafana/grafana/tree/develop) 分支公开。该分支的 readme 里有如何构建和运行新后端的说明。你也可以用 docker 一行命令跑起来：

```
docker run -i -p 3000:3000 grafana/grafana:develop
```

目前还没有官方二进制包，因为要做出 beta 版还有一些工作要完成。Grafana 2.0 现在还不适合生产使用。如果你想帮忙，请检出 develop 分支或者试试 docker 镜像，然后在 github 上提交反馈和 bug 报告！

Grafana 2.0 还没有更新过的文档，这是我们会在 beta 发布前赶工的项目之一。

你也可以在 [play.grafana.org/v2](https://play.grafana.org/v2) 上试一个预览构建，用 guest/guest 登录，或者自己注册。注册后你会被自动加为主账号下的 Viewer。这个预览站点在 develop 分支每次提交并构建成功后会自动更新。

> 💡 **译注**：2.0 之前 Grafana 只有前端，dashboard 存在 Elasticsearch 里，配置靠手改 `config.js`，没有用户、没有登录、没有后端进程——所以「docker 一行命令就能跑」在 1.x 时代是常态。2.0 引入 Go 后端之后，这个命令背后的东西变了：镜像里现在跑的是一个同时托管静态资源和 REST API 的进程，第一次启动会在本地建 sqlite 库。这也是为什么官方强调 alpha 不能上生产——数据要落盘，就有了升级与备份问题。

## 后端

后端是用 Go 写的，默认使用内嵌的 sqlite3 数据库，因此 dashboard 存储在这一点上不再依赖 Elasticsearch。如果你已经在用 InfluxDB 或 Elasticsearch 存 dashboard，账号页下有一个导入功能，可以把现有 dashboard 导进来。

{{< figure src="/images/posts/grafana/010-grafana-2-0-alpha-and-preview/01-architecture.svg" caption="Grafana 2.0 的运行形态：浏览器前端通过 HTTP/JSON 调 Go 后端，后端默认读写内嵌 sqlite3，也可从既有 InfluxDB / Elasticsearch 导入 dashboard；另有一条不带后端的 standalone 老路径。" >}}

### 面板渲染

后端支持把任意 panel 渲染成 PNG 图片，这将来能支撑一些很顺滑的集成，比如和 Slack、Hipchat 这类服务对接。等我们最终处理 alerting 时，这个功能也该能派上用场，因为可以在告警通知里附上相关图表的图片。

目前 PNG 渲染功能还只是 share panel 弹窗里的一个简单链接。

> 💡 **译注**：1.x 的图表是浏览器里的 JS 画出来的，服务端拿不到像素——想在聊天工具或邮件里发一张图，只能靠人截图。2.0 把渲染搬到后端，等于让 Grafana 自己成为「出图服务」，这也是它后来能当告警图片渲染器、能生成 PDF 报表的前提。注意措辞是「任意 panel」而不是「整个 dashboard」：这一版只做了面板级别的渲染入口。

### 用户与账号模型

为了支持 SaaS 和规模更大的 Grafana 部署，我们加了一个 User 和 Account 模型，思路和 Google Analytics 的实现类似。Dashboard、data source 等并不绑定到某个具体用户，而是绑定到 Account；用户通过特定的 Role（`Admin`、`Editor`、`Viewer`）与账号关联。

{{< figure src="/images/posts/grafana/010-grafana-2-0-alpha-and-preview/02-user-account-model.svg" caption="User / Account 两层结构：登录身份是 User，资源归属是 Account，两者之间用 Role 绑定；小规模部署可退化成 single account mode 或直接开 anonymous access。" >}}

为了让小规模 Grafana 部署更省事，你可以把 Grafana 配成 single account mode，此时新注册用户会被自动分配到一个指定的账号。如果你完全不关心认证和用户管理，也可以直接开启匿名访问。

目前用户可以用指定的 email/密码注册登录，也可以通过 GitHub 或 Google 的 OAuth 集成登录。LDAP 集成在路线图上，但还没实现。

## UI 改动

要在不牺牲顶部导航那份干净简洁的前提下，改造现有 Grafana UI 以容纳 Profile、Account、Datasources、Admin 等更多视图，是件很有挑战的事。我们试了很多种 sidebar 和可折叠顶部导航栏的方案。

上面的动图（原文为 GIF，此处从略）展示的就是我们最终定下来的 sidebar，以及新的 dashboard 搜索下拉框。我们还会继续打磨这个方案。关于这个创作过程、以及我们探索过的所有 UI 稿和导航备选方案的细节，可以读 Matt Toback 的[这篇博客](https://blog.raintank.io/ux-the-long-road-to-the-shortest-path)。Matt 是 Raintank 负责客户体验的负责人。

## Dashboard 列表面板

Grafana 2.0 目前新增了一个面板，可以展示当前用户标星的 dashboard，也可以按搜索词或 dashboard 标签列出一批 dashboard。

这个新面板有一个 [github issue](https://github.com/grafana/grafana/issues/1449)，非常欢迎在那里提反馈。

## Standalone 模式

前端做了一些小改动，以支持一种 standalone 模式：它可以基本像过去的 Grafana 那样工作，也就是不带任何后端。这个模式目前在 develop 分支上是坏的，但会在发布前修好。我们相信很多 Grafana 用户看重的正是 Grafana 纯前端（无后端）的性质，我们不想抛弃或让这批用户失望，所以只要兴趣还在、同时支持两种形态的复杂度还可以接受，我们就会继续支持 standalone 模式和对应的构建。但长期来看这个 standalone 模式很可能会被移除，这完全取决于用户反馈。

## Beta

所以请期待 3 月上中旬某个时候的 beta（如果一切按我们期望的走）。订阅 newsletter 可以获得通知。

## 感谢项目赞助方

[Squarespace](http://www.squarespace.com)

[Dreamhost](http://www.dreamhost.com)

[Demonware](http://www.demonware.net)

[Mediamath](https://developer.mediamath.com/OpenSource)

---

## 总结

- **2.0 的真正主题是「加后端」，不是「加功能」**：内嵌 sqlite3、User/Account 模型、服务端 PNG 渲染这三件事都挂在新写的 Go 后端上；面板类型本身只多了一个 Dashboard list panel。
- **alpha 只能拿来试，不能拿来用**：没有二进制包、没有 2.0 文档、官方明确说不适合生产；`develop` 分支甚至连 standalone 模式都是坏的。要评估就等 3 月的 beta。
- **升级前先算存储账**：默认 sqlite3 把 dashboard 落在本地文件，单机很省事，但多副本、横向扩容时会立刻变成瓶颈；1.x 时代把 dashboard 放 Elasticsearch 的部署，需要走账号页的导入把数据搬过来。
- **权限模型会改变运维方式**：一旦启用 Account 与 Role，dashboard 就不再是「谁都能改的 JSON 文件」，而是有归属的资源。小团队可以直接开 single account mode 或匿名访问绕开这套机制，但要知道自己放弃的是什么。
- **standalone 模式是有保质期的兼容层**：作者明确说长期可能移除。重度依赖「纯前端部署」的团队，应该把这次 alpha 当作提前规划后端迁移的信号，而不是等着它一直被维护。
- 一句话：2015 年 2 月的 Grafana 正在从一个前端面板工具，长成一个带账号、带存储、带出图能力的监控平台，alpha 就是这条分界线的第一次公开亮相。
