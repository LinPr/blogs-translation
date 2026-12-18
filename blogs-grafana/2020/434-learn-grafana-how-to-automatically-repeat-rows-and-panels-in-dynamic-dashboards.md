# 学 Grafana：在动态仪表盘里自动重复行与面板

> 原文标题：Learn Grafana: How to automatically repeat rows and panels in dynamic dashboards
> 原文链接：https://grafana.com/blog/learn-grafana-how-to-automatically-repeat-rows-and-panels-in-dynamic-dashboards/
> 发布日期：2020-06-10

---

## 核心要点

- `Repeat by variable` 让一个面板按变量的每个选中值各渲染一份，标题写成 `$instance` 就能自动带出实例名。
- `Repeat for` 作用于 Row：勾选多个 service 后，整行（含行内所有面板）每个值复制一套，用来做「每个服务一组 RED 指标」这类布局。
- 重复出来的面板只是模板的副本，改样式必须改原始面板，刷新页面后所有副本才一起变化。
- 代价是每个重复面板各自发一条查询，300 个实例就是 300 条查询，很容易把数据源打满。
- 所以只对「取值少且稳定」的变量做重复（状态、优先级、机型），别对 pod 名这类高频变动的维度做。

## 导读

这篇解决的是一个很实际的取舍：手写几十个几乎一样的面板太蠢，但全自动生成又可能把后端拖垮。作者给出的答案是 Grafana 的模板变量加两级重复能力——面板级重复负责「同一张图按实例平铺」，行级重复负责「同一组图按服务成组复制」。跟着做一遍，你能得到一个随下拉菜单增减面板的动态仪表盘，也会明白为什么这种做法必须配合「变量取值要少、要稳定」这条约束。文末的 pitfall 一节是全篇最值得记住的部分。

---

在动态基础设施上跑软件，意味着你的监控平台也必须能动态变化。

变量让你用同一份仪表盘服务所有服务。从下拉菜单里选你要看的服务，面板就只显示那个服务的指标。

[Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 让你用*模板变量*（template variable）构建动态仪表盘。查询里出现的任何变量，都会在查询发给数据库之前被替换成该变量的当前值。

你当然可以创建一个自定义变量、手动填好可用值，但模板变量的威力来自它能查询数据源、根据数据动态更新取值——比如一个集群里所有节点的主机名。

变量的常见用法是在面板内部过滤数据。这篇博客属于 *Learn Grafana* 系列（该系列讲怎么构建[有效](https://grafana.com/blog/2020/03/10/learn-grafana-how-to-use-dual-axis-graphs/?pg=blog&plcmt=body-txt)且[高效](https://grafana.com/blog/2020/10/14/learn-grafana-share-query-results-between-panels-to-reduce-load-time/?pg=blog&plcmt=body-txt)的仪表盘），我们要看的是如何通过*重复面板*（repeated panels）这个特性动态地增删整个面板。

## 如何重复面板

只要你的仪表盘上定义了至少一个变量，你就可以配置某个面板对该变量的每个选中值*重复*。变量取值一变，仪表盘跟着变。很妙吧！

不过在启用重复面板之前，你需要先创建一个变量。我们来创建一个存放一组实例的变量。如果你的仪表盘上已经有一个或多个变量，可以跳过这部分。

1. 新建一个空白仪表盘。
2. 点击右上角的齿轮图标进入 **Dashboard settings**。
3. 切到 **Variables** 标签页，点击 **Add variable**。
4. 在 **Name** 里填 **instance**。这就是你后面在查询里引用的名字。
5. 在 **Type** 里选 **Custom**。自定义变量允许手动添加取值，测试时很方便。
6. 在 **Values separated by a comma** 里填 `web1, web2, web3, backend1, backend2`。
7. 在 **Selection options** 下打开 **Multi-value** 和 **Include All option**。
8. 点击页面底部的 **Add**。
9. 点击左上角的箭头回到仪表盘。此时仪表盘左上角会出现一个下拉菜单，里面就是刚才定义的那些值。

到这里变量创建好了，但还没用上。接下来我们创建一个使用这个变量的面板。

1. 添加一个面板，选择 **Text** 可视化。
2. 选中 Markdown 模式，把示例文字替换成 `$instance`。
3. 在 **Settings** 下把 **Panel title** 改成 `$instance`。这样每个重复面板的标题就是对应的实例名。
4. 点击 **Apply** 回到仪表盘。

试着从 **instance** 下拉菜单里换一个实例。面板会在正文和标题里显示变量当前的值。如果你选了多个值，面板会显示类似 `web1 + web2` 的内容，取决于你具体选了什么。

通过改变变量的取值，你已经能动态改变面板的内容了。这已经挺有用，但我们还没做完！下一步，我们要让这个面板对每个选中的实例各重复一份。

1. 点击面板标题，然后点 **Edit** 编辑面板。
2. 在面板编辑器里，展开 **Panel options** 下的 **Repeat options**。
3. 在 **Repeat by variable** 里选择 **instance** 变量。
4. 在 **Repeat direction** 里选 **Horizontal**，让重复出来的面板横向排列。
5. 应用改动，回到仪表盘。

现在你在下拉菜单里改变选择，面板就会相应地出现和消失。你甚至可以选 **All**，为每个实例各生成一个面板。

由于重复面板基于原始面板，要编辑这些重复出来的面板，你得去改原始面板——重新加载页面后所有重复面板才会更新。不管最后生成了多少个面板，你都能在一处统一修改。

重复面板很适合用来避免手工创建一堆几乎一样的面板。但如果你想为每个选中值重复一*组*面板呢？

## 如何重复行

我们已经看到如何从变量动态生成面板。接下来看如何动态添加整行面板！重复行（repeated rows）让你动态生成整组面板。

设想你要做一个 [RED 仪表盘](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/?pg=blog&plcmt=body-txt)。对每个服务，你想要三个面板，分别显示流量（traffic）、错误数（errors）和请求耗时。我们可以为每个指标各建一个重复面板，但更理想的做法是把同一个服务的面板归到一组。

我们来看看如何用*重复行*重复成组的面板。

这个例子里，我们另建一个自定义变量叫 `service`，取值 `order-api, auth-api, billing-api`。步骤和添加 `instance` 变量时一样。我等你。

好了？很好。现在我们创建一个重复行：

1. 点击 **Add panel**，然后点 **Add new row**。你之前创建的面板会自动归入这个新行。
2. 把鼠标移到 **Row title** 上，点击齿轮图标打开 **Row options**。
3. 在 **Title** 里填 `$service`。
4. 在 **Repeat for** 里选择你要重复行的变量。这个例子选 **service**。
5. 点击 **Update**。
6. 从 **service** 下拉菜单里选多个服务。Grafana 会为每个选中的服务各创建一行，每一行里面都带着它自己那套重复面板。
7. 找到最上面一行里最左边的面板，编辑它。
8. 在 Text 面板的文本区域里填 `$instance and $service`。
9. 保存仪表盘并刷新页面。

> 💡 **译注**：这里两级重复是嵌套关系——外层按 `service` 重复出行，内层行里的 Text 面板仍按 `instance` 重复，最终得到「服务 × 实例」的笛卡尔积。原文用 Text 面板拼 `$instance and $service`，正是为了让这个乘积关系肉眼可见：如果选 3 个服务、5 个实例，屏幕上会出现 3 行、每行 5 个面板，也就是 15 条独立查询。选择顺序会影响重复的先后，但不会改变总数的乘积性质。

我们用 Text 面板，是为了让你看到每个重复面板实际拿到的 **instance** 和 **service** 变量值。不过在真实场景里，你会把这两个变量写进查询，让每个面板分别显示指定实例、指定服务的数据。

## 重复面板的坑

我理解你想给 300 个生产实例都建重复面板的冲动，但用重复面板并不能成为偏离[良好仪表盘设计](https://grafana.com/blog/2020/08/25/3-tips-to-improve-your-grafana-dashboard-design/?pg=blog&plcmt=body-txt)的借口。

首先，每个重复面板都会向数据源单独发一条查询。这很快就会变得很贵！

![面板级重复与行级重复的分工：前者平铺单个面板，后者把一组面板整体复制；两者的查询开销都随选中值数量线性增长。](/images/posts/grafana/434-learn-grafana-how-to-automatically-repeat-rows-and-panels-in-dynamic-dashboards/01-compare.svg)

正因如此，要避免对高度易变的变量（比如 [Kubernetes](https://grafana.com/blog/2021/11/19/a-3-step-guide-to-troubleshooting-and-visualizing-kubernetes-with-grafana-cloud/?pg=blog&plcmt=body-txt) 里的 pod 名）做面板重复。应该把重复面板用在状态、优先级、机型这类维度上。

这篇博客里我们看了如何创建重复面板和重复行——两个避免在 Grafana 仪表盘里维护大量重复面板的实用特性。更多信息请查阅[重复面板](https://grafana.com/docs/grafana/latest/variables/repeat-panels-or-rows/?pg=blog&plcmt=body-txt)的文档。

## 了解更多

要充分发挥 Grafana 的作用，可以看看我 *Learn Grafana* 系列里其他几篇易上手的指南：

- [How to build a scatter plot plugin in Grafana 7.0](https://grafana.com/blog/2020/06/24/learn-grafana-how-to-build-a-scatter-plot-plugin-in-grafana-7.0/?pg=blog&plcmt=body-txt)
- [How to use dual axis graphs](https://grafana.com/blog/2020/03/10/learn-grafana-how-to-use-dual-axis-graphs/?pg=blog&plcmt=body-txt)
- [Share query results between panels to reduce load time](https://grafana.com/blog/2020/10/14/learn-grafana-share-query-results-between-panels-to-reduce-load-time/?pg=blog&plcmt=body-txt)

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手仪表盘、指标、日志和追踪最省事的方式。我们提供慷慨的永久免费额度，以及适配各种场景的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

## 总结

- **面板级重复管「同一张图按维度平铺」，行级重复管「一组图整体成组复制」**：先想清楚要复制的是单张图还是一整块布局，再决定用哪一个。
- **改动只能从模板进**：所有副本都是原始面板的投影，改副本无效；改完必须刷新页面才看到效果，这点容易误判为「没保存」。
- **成本是乘法不是加法**：外层行数 × 内层面板数 = 查询数，选 `All` 时尤其容易翻车，这也是 300 实例别全铺的硬理由。
- **变量本身也要控成本**：如果用查询型变量（如拉取全部节点主机名），变量下拉菜单的刷新同样会打数据源。
- **别拿它替代仪表盘设计**：重复只是省手工，重复面板过多仍然违反「少而有效」的设计原则。
- 一句话：重复面板是把「维度」变成「版面」的开关，开关拨多大，取决于你的数据源扛不扛得住。
