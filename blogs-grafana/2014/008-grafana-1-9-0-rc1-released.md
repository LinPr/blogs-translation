# Grafana 1.9.0-rc1 发布

> 原文标题：Grafana 1.9.0-rc1 Released!
> 原文链接：https://grafana.com/blog/grafana-1-9-0-rc1-released/
> 发布日期：2014-11-18

---

## 核心要点

- v1.9.0-rc1 引入新面板 Singlestat：一个 stat 聚合值 + sparkline + 前后缀文本 + 阈值着色 + 面板链接，把「单个关键指标现在正不正常」压成一个数字。
- 面板标题区域新增面板菜单（panel menu），其中 `share` 会生成一条带当前时间范围和模板变量取值的面板级 URL，这是 1.9 最省事的「发一张图给对方看」手段。
- graph 面板新增 series 级样式 *Fill below to*：给 max 这类序列配一条 override，把填充区域画到 min 序列上，实现「平均值背后垫一层最大/最小值的阴影」。
- 其余 graph 增强全部围绕图例与交互：shared tooltip（悬停时显示所有序列）、从面板菜单里切换图例、图例表格模式的观感与排序、跨图联动的红色十字准线。
- Panel links 从面板的 *General* 页配置，指向其他 dashboard 的链接会保留当前时间范围；给 singlestat 配一条 drilldown / detail 链接后，整块面板就变成可点区域。
- 作者明确说明没有 breaking changes，升级应当无痛，但这是 release candidate，仍可能有 bug。

## 导读

这篇是 1.9.0-rc1 的发布公告，回答的是「这次升级能多看到什么、能少做哪些手工活」。这一版的重心不在后端，而在「怎么看数据」这一侧：一个为单指标设计的新面板 Singlestat 诞生，graph 面板补上了把极值垫在均值背后的 *Fill below to*，图例和 tooltip 从「看起来是什么样」变成「可以怎么操作」。真正会被日常用的是 share：面板级 URL 把时间范围和模板变量一起带上，从此贴一条链接就能让对方看到你眼前的这张图，而不是他默认打开的那张图。读完你能判断该不该升 rc1、哪些新功能立刻可用，以及作者当时在旧金山、斯德哥尔摩之间的行程与赞助商状况。

---

新版本来了！v1.9.0-rc1 现在可以[下载](/get?pg=grafana-1-9-0-rc1-released&plcmt=in-text)。

[play.grafana.org](https://play.grafana.org) 已经更新到 1.9.0-rc1，上面还有一张 [New features in v1.9](https://play.grafana.org/#/dashboard/db/new-features-in-v19) dashboard，专门演示了这次的一部分新功能。

没有 breaking changes，所以升级过程应该不会出问题。但它是 release candidate，仍可能存在一些 bug。

> 💡 **译注**：这一时期的 Grafana 还是一个纯前端应用——它自己没有数据库，dashboard 与配置存在别处，所以「升级」在操作上近似于替换一个静态站点目录，不改数据格式，这正是作者敢说「升级无痛」的基础。而 release candidate 的潜台词是：功能已经冻结，剩下的是真实部署验伤阶段，问题会以 bug 的形式出现在别人的环境里，遇到请查 changelog 并等正式版。

### 发布亮点

#### 1) Singlestat 面板

这次发布标志着一个新面板的诞生！

一堆选项让这个面板相当灵活。

![Singlestat 面板的实际样子：一个大数字，底部一条 sparkline，配色随阈值变化](https://s3.amazonaws.com/a-us.storyblok.com/f/1022730/0253c35e63/singlestat_panel_1.png)

- 在面板底部加 sparkline
- 在数值前后加文本
- 给数值或面板背景加颜色阈值
- 控制字号
- 加上面板链接后，整块面板就变成跳向另一个 dashboard 的链接

{{< figure src="/images/posts/grafana/008-grafana-1-9-0-rc1-released/02-singlestat.svg" caption="Singlestat 的结构：一条序列先按 stat 聚合成一个数字，再由 sparkline、前后缀、阈值与面板链接这几层装饰决定它在屏幕上呈现成什么样。" >}}

> 💡 **译注**：Singlestat 之所以出现，是因为「看一眼数字就知道正不正常」是一个比折线图更常见的需求——值班时你不关心曲线长什么样，只关心它有没有越过阈值。它把时间序列按 `stat`（avg / min / max / total 等）压成一个标量，再交给阈值上色，于是「绿色正常、红色告警」一眼可辨。代价是丢掉了趋势：数字好看与否取决于聚合函数选得对不对，`avg` 会掩盖短时尖刺，这时要么换 `max`，要么保留一条 sparkline 当兜底。

#### 2) Share panel 功能

点击面板标题区域（任意位置都行，不必正好点在标题文字上）可以打开新的面板菜单。点 `share` 按钮会打开新的分享对话框。在这个对话框里，你会拿到指向该面板的一条 URL，其中当前时间范围以及所有模板变量都已嵌进 URL。

{{< figure src="/images/posts/grafana/008-grafana-1-9-0-rc1-released/01-share-url.svg" caption="面板 share 的链路：把浏览器里的时间范围与模板变量取值序列化进 URL，打开链接的人因此能重建出同一张图，而不是落到 dashboard 的默认视图。" >}}

#### 3) Fill below to

这次发布新增了一种 series 专属的显示样式，在把 max/min 画成平均值背后的阴影时非常有用。

这个显示样式通过给上方的序列（例如 max）加一条 series override 规则来指定。该选项的取值就是要填充到的那条序列的名字（例如 min）。

示例：

![Fill below to 的配置项：给 max 序列加一条 series override，取值填 min](https://s3.amazonaws.com/a-us.storyblok.com/f/1022730/3717f94d0f/fillbelow_to_option.png)

![Fill below to 的效果：max 与 min 之间被填成阴影，中间的 avg 折线成为视觉焦点](https://s3.amazonaws.com/a-us.storyblok.com/f/1022730/43ed3b25ef/fillbelow_to.png)

> 💡 **译注**：*Fill below to* 不是「填充到某个 Y 值」，而是「填充到另一条序列」。方向很关键：配置写在**上方**那条序列（max）上，填充区域就从上方向下延伸，直到碰到目标序列（min）为止，于是 max 与 min 之间形成一条带。它解决的是一张图里塞三条线的老问题——过去 avg 会被上下两条边界线夹得看不清，现在边界自己变成背景，平均线才是主角。这也意味着三条序列必须来自同一次查询或同一时间对齐的查询，否则填充区会出现锯齿状的错位。

#### 4) 其他 graph 功能与增强

- shared tooltip 选项，悬停时显示每一条序列
- 可以从面板菜单切换图例
- 改进图例表格模式的外观
- 图例序列排序（只在表格模式下有效）
- 多图十字准线（在你悬停的位置，所有 graph 上都会显示一条垂直红线）

![图例增强的效果：表格模式下序列与数值成列对齐，并可按列排序](https://s3.amazonaws.com/a-us.storyblok.com/f/1022730/f36bb3d4d2/legend_features.gif)

#### 5) Panel links

在 *General* 标签页里，你现在可以添加指向其他 dashboard 的链接，或指向其他 Web 应用的绝对链接。这些链接随后可以从面板菜单里访问。指向其他 dashboard 的链接会保留当前的时间范围。

你从面板菜单的下拉项里访问这些链接。如果给面板加的是 drilldown / detail 链接，整块 singlestat 面板都会变成可点击的链接。

![面板菜单里的链接项：面板标题区域点开后，links 出现在下拉菜单中](https://s3.amazonaws.com/a-us.storyblok.com/f/1022730/ff1c46e955/panel_menu.png)

![drilldown 链接的效果：整块面板成为入口，点一下就带着当前时间范围跳到下一层 dashboard](https://s3.amazonaws.com/a-us.storyblok.com/f/1022730/8ac5645885/drilldown_links.png)

> 💡 **译注**：panel links 与 dashboard 顶部的 dashboard links 是两层不同的东西：后者是「这个 dashboard 在整套监控里的位置」，前者是「这块具体的图钻下去看什么」。数量上的差别也由此而来——dashboard links 通常只有几条，panel links 可以每块面板各配一组，从「服务总览」钻到「实例列表」再钻到「单机详情」，靠的正是每层面板自己携带的链接。保留时间范围的规则让这串钻取不会在每一跳都把用户甩回默认的 6 小时。

### 12 月 3 日旧金山的 metrics meetup

我 11 月 28 日飞旧金山，会待一周。Rackspace 将于 12 月 3 日在他们位于 620 Folsom St. 的办公室举办一场 metrics meetup。我会讲 Grafana（演示新的和即将到来的东西），Rackspace 会讲他们开源的时间序列系统 [Blueflood](http://blueflood.io/)。

[报名参加这场 meetup](http://www.meetup.com/San-Francisco-Metrics-Meetup/events/218611974/)！

### Meetup、会议与公司演讲/辅导

如果你希望我来讲 Grafana、应用指标、build measure learn 或 Graphite，请发邮件到 [torkel@grafana.org](mailto:contact@grafana.org)。我住在瑞典斯德哥尔摩，所以差旅可能是个问题，但我很灵活、也有时间 :)

干杯，继续画图！Torkel

**特别感谢我的赞助商**

- [Sponsored by Squarespace](http://www.squarespace.com)
- [Sponsored by Dreamhost](http://www.dreamhost.com)

---

## 总结

- **这一版的主角是新面板，不是新后端**：Singlestat 把「单指标是否正常」做成一个可复用的展示单元，同时把阈值、单位、跳转这些值班场景需要的装饰收进了面板本身。
- **share 改变的是协作方式**：面板级 URL 把时间范围与模板变量一起序列化，从此「我看到的这张图」可以直接传给对方；前提是对方有该 dashboard 的访问权限，URL 不是权限绕过的工具。
- **graph 的增强都在图例与交互上**：shared tooltip、图例排序、跨图十字准线合起来的效果是「多图对齐着看」变得可行，这比再加一种线型更有价值。
- **Fill below to 的方向容易配反**：override 规则写在上方序列（max）上，取值填目标序列名（min）；配错方向会得到一片盖住整张图、什么也看不见的色块。
- **rc1 只适合尝鲜**：作者声明无 breaking changes，但候选版本仍可能有 bug，生产环境建议等 1.9.0 正式版。
- 一句话：1.9 把 Grafana 从「能画很多图」推向「能一眼看出哪张图不对」。
