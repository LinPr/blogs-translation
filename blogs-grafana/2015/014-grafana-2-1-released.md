# Grafana 2.1 发布

> 原文标题：Grafana 2.1 Released
> 原文链接：https://grafana.com/blog/grafana-2-1-released/
> 发布日期：2015-08-05

---

## 核心要点

- Grafana 2.1 的改动集中在三块：dashboarding、认证、数据源，官方建议所有 Grafana 用户升级。
- 模板变量支持 Multi-Value 多选，并由此延伸出 `row repeat` 与 `panel repeat`：任意 row 或 panel 可按变量取值自动复制或删除。
- 认证新增三条入口：LDAP 登录（可把 LDAP 组成员映射成组织角色）、Basic Auth 直接调 API、Auth Proxy 用请求头认证。
- 角色语义被改了一次：2.0 的 Viewer 行为整体搬到新增的 Read-only Editor，2.1 的 Viewer 连 panel 都不能再编辑。
- 数据源侧：InfluxDB 0.9 获得从零重写的查询编辑器，OpenTSDB 支持用模板变量查询 metric / tag 取值，新增 Cassandra 后端的 KairosDB。
- 面板侧：Graph 可用正则表达式给 series 改色、支持 negative-y 变换与 stack groups；Singlestat 开始支持字符串值。

## 导读

这篇是 Grafana 2.1 的发布公告，回答的是「2.0 之后这半年补了什么、升级值不值」。结论是这一版没有形态上的变化，全是把 2.0 新后端带来的可能性填满：dashboard 靠多值变量和 repeat 变得可编程，登录从「只能建本地用户」扩展到能对接 LDAP 和反向代理，数据源补上了 InfluxDB 0.9 与 KairosDB。读完你会知道 repeat 与多值变量的依赖关系、三条新认证入口各自的适用场景，以及为什么升级后「Viewer」的权限比你印象中更小。

---

自 2.0 发布以来，我们一直在实现你们提出的许多功能，今天很高兴宣布 Grafana 2.1 发布。我们建议所有 Grafana 用户都升级到这个版本。Grafana 2.1 在三个核心方面带来改进：dashboarding、认证和数据源。和每一次 Grafana 发布一样，这里面有一大堆新功能、增强和 bug 修复。

立即下载 Grafana 2.1。

我们对这个版本很兴奋，想分享其中一些亮点：

---

## 更具动态的 Dashboard

模板系统（Templating）是 Grafana 最强大、也被用得最多的功能之一。2.1 带来大量改进，让 dashboard 比以往任何时候都更动态。

### 多值模板变量

启用 Multi-Value 的模板变量允许同时选中多个值。这些变量随后可以用在任何 panel 中，让 panel 更动态，给你数据的理想视图。多值变量同时也支撑了下面要讲的 `row repeat` 和 `panel repeat` 新特性。

### 重复的 Row 与 Panel

现在可以创建一个 dashboard，根据选中的变量取值自动增加（或移除）row 和 panel。任何 row、任何 panel 都可以配置成基于某个多值模板变量重复（复制自身）。

> 💡 **译注**：repeat 之所以必须先有 Multi-Value，是因为它的语义是「把一段定义按取值集合展开成 N 份」——单值变量永远只有一个取值，展开出来的份数恒为 1，这个功能就没有意义。实现在前端渲染阶段：磁盘上那份 dashboard JSON 只有一个 row 定义，浏览器按当前选中的取值在内存里复制出多份并逐份代入变量。这解释了两个常见困惑：为什么改了变量取值后 row 会突然变多或消失（不是保存了，是重渲染了），以及为什么 panel 里必须写 `$host` 而不是写死主机名（否则复制出来的每份查询都一样）。

{{< figure src="/images/posts/grafana/014-grafana-2-1-released/01-repeat-expansion.svg" caption="repeat 的展开过程：多值变量 $host 的取值集合，让一份 row 定义在浏览器里被复制成三份并逐份代入变量；存储里的 dashboard JSON 始终只有一份。" >}}

### Dashboard 链接与导航

为了更好地在 dashboard 之间导航，现在可以从单个 panel 创建自定义、动态的链接指向合适的 dashboard。得益于新的 dashboard 导航栏功能，你还可以在任意 dashboard 上创建灵活的顶级链接。

Dashboard Links

Dashboard 链接可以在 dashboard 设置里添加。既可以定义为带自定义图标的静态 URL，也可以定义为基于自定义 dashboard 搜索查询的动态 dashboard 链接或下拉菜单。这些链接出现在顶部菜单下、与模板变量同一行。

### 更好的本地 Dashboard 支持

Grafana 现在可以索引从某个目录本地保存为 JSON 的 dashboard。这些基于文件的 dashboard 会像普通的 DB dashboard 一样出现在常规的 dashboard 搜索里。

> ***注意：*** 不支持把本地 dashboard 保存回该文件夹；这个功能是为静态生成的 JSON dashboard 准备的。

---

### 新的认证选项

新的认证方式为用户、角色和组织的管理增加了许多选项。

#### LDAP 支持

这个呼声很高的功能现在允许你的 Grafana 用户用他们的 LDAP 凭据登录。你还可以指定 LDAP 组成员关系与 Grafana 组织用户角色之间的映射。

#### Basic Auth 支持

你现在可以用简单的用户名加密码、通过 basic HTTP 认证来对 Grafana API 做身份验证。

> ***注意：*** 对于那些需要调用 API 又不想先创建 API key 的 provisioning 和配置管理系统，这很有用。

#### Auth Proxy 支持

你现在可以用请求头（例如 `X-Authenticated-User` 或 `X-WEBAUTH-USER`）来做身份验证。

> ***注意：*** 存在反向代理的场景下这很有用。

> 💡 **译注**：这三条入口解决的是同一类问题——把「谁能登录」这件事从 Grafana 自己手上交出去一部分。LDAP 让账号体系跟公司目录对齐，不必逐个建用户；Auth Proxy 把认证完全推给前置的反向代理（代理验证完再注入一个可信请求头），Grafana 只负责授权；Basic Auth 则是给机器用的，让脚本不必先申领 API key 就能调 API。区别在于信任边界：Auth Proxy 信任的是「请求头没被伪造」，所以 Grafana 前面必须真有一层会覆盖该请求头的代理，否则任何人都能自己塞一个 `X-WEBAUTH-USER` 冒充别人。

### 新的「Read-only Editor」用户角色

这个版本的 Grafana 增加了一个新的用户角色：「Read-only Editor」。这个角色的行为和 Grafana 2.0 里的 Viewer 角色完全一样：你可以编辑图表和查询，但不能保存 dashboard。在 Grafana 2.1 中 Viewer 角色做了修改，被赋予该角色的用户不能再编辑 panel。

{{< figure src="/images/posts/grafana/014-grafana-2-1-released/02-auth-paths.svg" caption="三条新认证入口（LDAP / Basic Auth / Auth Proxy）最终都收敛到同一套组织角色；2.1 把旧 Viewer 的编辑能力搬到了 Read-only Editor，Viewer 只剩只读。" >}}

---

### 数据源改进

#### 支持 InfluxDB 0.9

Grafana 2.1 现在完整支持 InfluxDB 0.9。针对 InfluxDB 0.9 带来的新能力，有一个从零重写的查询编辑器。

InfluxDB Editor

#### OpenTSDB 改进

Grafana 的 OpenTSDB 数据源现在支持模板变量的取值查询。这意味着你可以创建模板变量，从 OpenTSDB 取回取值（例如 metric 名、tag 名、tag 值）。查询编辑器也做了增强，可以按 metric 限制 tag。

> ***注意：*** 要让 OpenTSDB 的 lookup API 可用，必须开启配置项 `tsd.core.meta.enable_realtime_ts`。

#### 新数据源：KairosDB

以 Cassandra 为后端的时序数据库 KairosDB 现在开箱即可在 Grafana 中使用。感谢 masaori335 的辛勤工作把它推进到这一步。同时感谢 [Remi Dettai](https://github.com/rdettai) 给出 KairosDB 数据源插件的初始实现。

---

### 面板改进

Grafana 2.1 让你在定制单个 panel 的渲染方式上有了更多灵活性。用正则表达式覆盖特定 series 的颜色、改变 series 的堆叠方式，以及允许字符串值，这些都能帮你一眼看懂数据。

#### Graph 面板

用正则规则定义 series 颜色。当你使用模板化图表、series 名字会随选中的模板变量变化时，这很有用。使用正则风格的覆盖规则，你可以让所有名字包含 **CPU** 的 series 显示为 `red`，并分配到第二个 y 轴。

Define series color using regex rule

新增 series 样式覆盖、negative-y 变换和 stack groups。当你想把一个 series 画到负的 y 轴刻度上、又不影响 min / max 这类图例值或 hover tooltip 中显示的数值时，negative-y 变换非常有用。

Negative-y Transform

Negative-y Transform

#### Singlestat 面板

现在支持字符串值。这对 InfluxDB 这类支持字符串值的时序数据库很有用。

> 💡 **译注**：negative-y 变换的用处在于「图表上翻到负半轴、数值仍按原样显示」。直接把查询结果取负也能让线翻下去，但那样图例和 tooltip 里出现的也是负值，读起来容易误解；negative-y 只改绘制的方向，不动数据本身。这也是它和「对指标做数学运算」的根本区别——前者是渲染指令，后者改了数据。

### Changelog

2.1 版本所包含内容的详细清单以及对应的 GitHub issue 链接，请查看 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md) 文件。

立即下载 Grafana 2.1。

Grafana 2.1 各项功能的演示 dashboard。

---

## 感谢项目赞助商

- [Squarespace](http://www.squarespace.com)
- [Dreamhost](http://www.dreamhost.com)
- [Demonware](http://www.demonware.net)
- [Mediamath](https://developer.mediamath.com/OpenSource)

---

## 总结

- **升级的主要理由在 dashboard 的可编程性**：多值变量 + `row repeat` / `panel repeat` 让「一个变量选几台主机就出几行图」这类需求不用再复制粘贴 panel，dashboard 的维护成本从「份数」降到「份定义」。代价是面板一定要写成 `$var` 形式，写死值的 panel 复制出来会是重复的无用图。
- **认证的变化比新增功能更值得注意**：LDAP 与 Auth Proxy 把信任边界移出了 Grafana 自身。上 Auth Proxy 之前先确认前置代理会覆盖（而不是追加）`X-WEBAUTH-USER`，否则等于开放了任意身份伪造。
- **角色语义被重定义，升级会改变现有用户的实际权限**：原来靠 `Viewer` 就能临时改图试探查的人，升级后必须先被授予 Read-only Editor；如果团队依赖「Viewer 也能编辑但存不了」的行为，升级前要先把人挪到新角色，否则会以为功能坏了。
- **数据源短板是补课而非领先**：InfluxDB 0.9 的编辑器是重写出来的（0.9 的查询语法与之前不兼容），OpenTSDB 的模板变量查询还依赖服务端打开 `tsd.core.meta.enable_realtime_ts`，KairosDB 则是社区贡献的插件转正。用这些数据源时，版本与配置项都要对齐。
- 一句话：2.1 没有改变 Grafana 的形态，它把 2.0 新后端撑开的空间——动态 dashboard、外部身份、更多数据源——逐块填上了内容。
