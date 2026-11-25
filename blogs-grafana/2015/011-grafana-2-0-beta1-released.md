# Grafana 2.0-Beta1 发布

> 原文标题：Grafana 2.0-Beta1 Released
> 原文链接：https://grafana.com/blog/grafana-2-0-beta1-released/
> 发布日期：2015-03-31

---

## 核心要点

- Grafana 2.0-beta1 是首个自带后端服务（Go 编写）的版本，升级步骤比 1.x 的小版本多一些，但 dashboard 100% 向后兼容。
- 新增 dashboard snapshot：创建时剥掉 metric / template / annotation 查询与 panel links，只把当时可见的数据嵌进去，任何人拿到链接即可查看。
- 数据源不再写在配置文件里，改为在 UI 中添加；后端可代理数据源的查询请求，Graphite / OpenTSDB 用户不必再折腾 nginx 绕 CORS。
- 面板级时间控制拆成两个独立开关：相对时间覆盖只在 dashboard 时间为相对时生效，timeshift 在绝对时间下也照常生效。
- 引入 Organization + 角色（`Viewer` / `Editor` / `Admin`）的权限模型，但当时还没有 dashboard 级别的权限。
- 面板可由后端经 phantomjs 渲染成 PNG，单个 panel 也能用 iframe 嵌进其他网页，因此图表可以脱离 Grafana 本身出现在别处。

## 导读

这篇是 Grafana 2.0 首个 beta 的发布公告，回答的是「2.0 到底变了什么、升级要付什么代价」。答案是：它不再只是一个浏览器里的纯前端——Go 写的后端接管了 dashboard 存储、用户与组织、数据源代理和 PNG 渲染，因此安装方式、权限模型、分享方式全都跟着变。读完你会知道 snapshot 为什么能脱离数据源独立存在、面板相对时间覆盖在什么条件下会被禁用，以及为什么 `Viewer` 角色能看到的指标范围比你想的更宽。

---

今天是 Grafana 项目激动人心的一天，Grafana 2.0-beta1 发布了！过去 5 个月里的大量艰苦工作都投进了这个版本。

Grafana 2.0 自带了一个后端服务（用 Go 编写）。所以升级要比之前的小版本多做一些事情。Dashboard 是 100% 向后兼容的。

我们提供 `deb`、`rpm` 以及普通的二进制 tar 包下载。如果你的平台不在此列，请参考[从源码构建](/docs/v2.0/project/building_from_source/?pg=grafana-2-0-beta1-released&plcmt=in-text)指南。

- [下载](https://grafana.com/get?pg=grafana-2-0-beta1-released&plcmt=in-text)
- [安装指南](/docs/v2.0/installation/?pg=grafana-2-0-beta1-released&plcmt=in-text)
- [从 1.x 迁移到 2.x](/docs/v2.0/installation/migrating_to2/?pg=grafana-2-0-beta1-released&plcmt=in-text)

> 💡 **译注**：这里的「自带后端」是 2.0 最根本的变化，也是升级变复杂的原因。1.x 的 Grafana 是一堆静态文件，丢给 nginx 就能跑，dashboard 存在 Elasticsearch / InfluxDB 或者本地文件里，登录要靠前置的反向代理自己加。2.0 起多了一个 Go 进程，它默认用内嵌的 sqlite3 存 dashboard、用户和 Organization，前端只跟这个进程讲话。所以「升级」不再是替换一个目录，而是要起服务、写 `grafana.ini`、考虑数据往哪落——这也是为什么这篇公告把安装指南和迁移指南单独列出来。

{{< figure src="/images/posts/grafana/011-grafana-2-0-beta1-released/01-backend-hub.svg" caption="2.0 的拓扑：浏览器只跟 Go 后端交互，由后端代理数据源查询、写入 sqlite3、把快照发到本地或 snapshot.raintank.io；1.x 的浏览器直连数据源路径退化成可选项。" >}}

## Grafana v2.0 的新特性

有太多新功能（以及修复）可讲。下面是其中的一些亮点。

### Dashboard Snapshot 分享

Dashboard snapshot 是一种即时公开分享可交互 dashboard 的方式。创建快照时，我们会剥离查询（metric、template 和 annotation 查询）与 panel links 等敏感数据，只把可见的 metric 数据和 series 名嵌进你的 dashboard。任何拿到链接、且能访问该 URL 的人都可以打开 dashboard snapshot。

> 💡 **译注**：快照的关键在于「剥掉查询」这一步，而不只是截个图。Grafana 的 dashboard 平时只是一个装着查询语句和面板布局的壳，真正的数据在打开时才向数据源请求。快照把这次请求的结果直接烤进 dashboard JSON，于是它变成自包含的：既能给别人看，又不会泄露你的数据源地址、数据库凭据，更不会让外部的人借你的 Grafana 去查你的库。代价是它冻结在生成那一刻——数据不会再更新。

#### 发布快照

你可以把快照发布到本地实例，也可以发布到 [snapshot.raintank.io](http://snapshot.raintank.io)。后者是 [Raintank](http://raintank.io) 提供的一项免费服务，允许你把 dashboard snapshot 发布到一个外部 Grafana 实例上。规则仍然一样：拿到链接的人都能看。如果你希望快照在某个时间段之后被删掉，可以设置过期时间。

当你想把整个 dashboard 或仅仅一个 panel 分享给无法访问你 Grafana 实例的外部客户时，dashboard snapshot 就非常有用了。你不必去截图，而是把当前可见的数据做成快照，分享一个可交互的 dashboard。它还可以和下面提到的 panel iframe 嵌入结合使用。

{{< figure src="/images/posts/grafana/011-grafana-2-0-beta1-released/02-snapshot-flow.svg" caption="快照的生命周期：创建时剥离查询与 panel links，只留可见数据；访问者拿到的是自包含 dashboard，渲染过程不再回查数据源。" >}}

### 面板时间覆盖与 timeshift

在 Grafana v2.x 中，你现在可以覆盖单个面板的相对时间范围，也可以给单个面板加时间位移（time shift）。这样一来，就能同时展示不同时间段或不同日期的指标。

这些覆盖在面板编辑模式下、在新的 `Time Range` 标签页里控制。

目前你只能用相对时间范围来覆盖 dashboard 时间，不能用绝对时间范围。当你缩放图表、或把 dashboard 时间改成一个自定义的绝对时间范围时，面板的时间覆盖会被禁用。面板相对时间覆盖只在 dashboard 时间也是相对的时候才生效。不过面板的 timeshift 覆盖始终生效，即使 dashboard 时间是绝对的。

`Hide time override info` 选项可以隐藏那行覆盖信息文字——默认情况下，当面板使用了覆盖的时间范围时，这行提示会显示在面板右上角。

{{< figure src="/images/posts/grafana/011-grafana-2-0-beta1-released/03-time-override.svg" caption="两种面板级时间控制的生效条件：相对时间覆盖依赖 dashboard 也处于相对时间，timeshift 只是对区间做位移，因此在绝对时间下仍然有效。" >}}

## Panel IFrame 嵌入

你可以通过 panel 的分享对话框把单个面板嵌入到另一个网页里。下面你应该能看到一个包含 graph panel 的 iframe（取自 [snapshot.raintank.io](http://snapshot.raintank.io) 上的 dashboard snapshot）。试着在下面的面板上悬停或缩放看看！

### 新的 dashboard 顶部栏

1. 侧边菜单开关
2. Dashboard 标题与搜索下拉（也包含新建 dashboard、导入和 Playlist 的入口）
3. 收藏 / 取消收藏当前 dashboard
4. 分享当前 dashboard（请确保 dashboard 已保存）
5. 保存当前 dashboard
6. 设置下拉（dashboard 设置、annotations、templating 等）

> **注意** 在 Grafana v2.0 中，当你修改 dashboard 标题然后保存时，它不会再创建一个新 dashboard，而只是改掉当前 dashboard 的名字。要改名并创建新 dashboard，请使用 `Save As...` 菜单项。

### 新的搜索视图与收藏 dashboard

Dashboard 搜索视图做了大幅的 UI 更新与打磨。你现在可以查看并按「自己收藏了哪些 dashboard」来过滤。

### 对数刻度

Graph panel 现在支持 3 种对数刻度：`log base 10`、`log base 32`、`log base 1024`。当你在同一根轴上渲染许多数量级不同的 series 时，对数 y 轴非常有用。例如延迟、网络流量或存储。

### Dashboard 列表面板

Grafana v2.0 只新增了一个面板，那就是 `Dashboard list` 面板。这个面板可以展示当前登录用户收藏的 dashboard，也可以基于自定义搜索（关键词或标签）展示 dashboard。

### 数据源代理与管理视图

Grafana v2.0 中的数据源**不是**在配置文件里定义的，而是通过 UI 添加的。后端还可以代理数据源的指标请求，这意味着上手用 Grafana 接 Graphite 或 OpenTSDB 会容易得多，不必再花时间绕 nginx 的 CORS（跨源资源共享）问题。

> **注意** 对 InfluxDB 用户：数据源代理特性会把数据库的用户名与密码从前端 / 浏览器里隐藏起来。

### 相对时间的 now delay

一个困扰很多人的问题是：图表末尾往往掉到零，因为最后一个区间的指标还没来得及被时序数据库收到。现在你可以在 `Dashboard Settings` > `Time Picker` 标签页里加一个 now delay 来绕开这个问题。

### 覆盖保护

Grafana v2.0 会保护你和其他 Grafana 用户，避免彼此不小心覆盖对同一个 dashboard 的修改。如果你想新建的 dashboard 名字已存在，同样的保护也会生效。

### 用户偏好

如果你打开侧边菜单（点击顶部栏的 Grafana 图标），就能进入个人资料页。在这里你可以更新用户信息、UI 主题，以及修改密码。

### PNG 渲染

在 panel 的分享对话框里，你现在可以拿到一个把面板渲染成 PNG 图片的链接。面板是在后端通过 phantomjs（无头浏览器）渲染的。这要求你的 Grafana 服务器所在主机能够访问你的指标数据源。

> 💡 **译注**：PNG 渲染为什么强调「数据源要能从服务器访问」？因为渲染发生在后端进程里，phantomjs 打开的是一个真实的、无头浏览器页面，页面里的面板依然要向数据源发查询。换句话说，这条链路必须由服务器自己走通——如果你的数据源只对办公网开放、或者凭据只在浏览器侧注入，那么从 Grafana 主机发起渲染就会失败。这也是为什么这类功能在容器化和网络隔离之后经常需要额外的出网策略。

### 用户与 Organization 权限

所有 dashboard 和数据源都归属于一个 organization（而不是归属于某个用户）。用户通过角色与 Organization 关联。角色可以是：

- `Viewer`：只能查看 dashboard，不能保存 / 创建。
- `Editor`：可以查看、更新和创建 dashboard。
- `Admin`：拥有 Editor 的全部能力，另外可以编辑和添加数据源以及 organization 用户。

> **注意** `Viewer` 仍然可以查看通过某个数据源暴露出来的所有指标，而不只是已有 dashboard 里用到的那些指标。这是因为 Graphite、InfluxDB 或 OpenTSDB 都没有针对单个 series 的权限控制。

目前还没有针对单个 dashboard 的权限。

## 文档

文档站点已更新。你仍然可以通过版本选择器访问 v1.9 的文档。文档现在放在[主 grafana 仓库](https://github.com/grafana/grafana/tree/master/docs)里。如果你发现文档里有错误，或者想改进它，请随时提交 PR。

文档已部分针对 2.0 更新，接下来的几天和几周里我们会继续完善文档。

### 反馈与 bug 报告

请把遇到的问题报告到 [github](https://github.com/grafana/grafana/issues)。

## 感谢项目赞助商

- [Squarespace](http://www.squarespace.com)
- [Dreamhost](http://www.dreamhost.com)
- [Demonware](http://www.demonware.net)
- [Mediamath](https://developer.mediamath.com/OpenSource)

---

## 总结

- **2.0 的分界线是「有没有后端」**：加了 Go 进程之后，dashboard 存储、用户与组织、数据源代理、PNG 渲染都收到服务端；1.x 那种纯静态部署不再是可以忽略的默认形态。
- **升级成本主要花在部署与配置上，不在数据上**：dashboard 100% 向后兼容，需要重新安排的是安装方式、后端配置，以及 dashboard 到底存在 sqlite3 还是原来的 Elasticsearch / InfluxDB 里。
- **快照是「数据外带」而不是「截图」**：它把可见数据嵌进 dashboard、剥掉查询与 panel links，所以拿到链接的人看不到数据源、也不需要账号；但它冻结在生成那一刻，需要时效性就别用快照。
- **两套时间开关别混着理解**：相对时间覆盖依赖 dashboard 也是相对时间，把时间轴拖成绝对区间它就会静默失效；timeshift 只做位移，因此在绝对时间下也照常工作。
- **权限模型有明确的边界**：Organization + `Viewer` / `Editor` / `Admin` 只管到 dashboard 的读写，管不到 series；因为底层数据源没有 per-series 权限，`Viewer` 能看到数据源里的全部指标。
- 一句话：2.0-beta1 把 Grafana 从「一个前端」变成「一个能自己管存储、管身份、管出网的应用」，后面几年的 Cloud 化都建立在这个后端之上。
