# timeShift(GrafanaBuzz, 1w) 第 10 期：GrafanaCon EU 启动征稿、5 篇社区实战与 5 个插件动态

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 10
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-10/
> 发布日期：2017-08-26

---

## 核心要点

- **GrafanaCon EU 定档 2018 年 3 月 1–2 日，地点阿姆斯特丹**，call for papers 同步开放，这是本期唯一的官方公告。
- 社区文章覆盖 5 个完全不同的数据源：InterSystems Caché（mgstat）、Zabbix 3.x、RRDtool、华为 OceanStor、Raspberry Pi2 —— 共同的中间层都是 Grafana + 一个时序库。
- 插件侧「2 新 3 更」：新增 **IBM APM** 与 **Skydive** 两个数据源插件；Datatable、D3 Gauge、PNP4Nagios 三个面板/数据源插件更新。
- Datatable Panel 这次是重头戏：新增 Clipboard/CSV/PDF/Excel/Print 五种导出、列别名、单元格与行链接、多列排序、列宽提示。
- PNP4Nagios 补上了**查询里的模板变量**与 **warning/critical 阈值查询**，Nagios 用户终于能在面板上做变量过滤。
- 本周 MVC 是 **Brian Gann**，他同时维护 Datatable 与 D3 Gauge 两个插件，这一周把两个都做了大幅更新。

## 导读

这是 2017 年 8 月最后一期的 timeShift 周报，主线是「Grafana 正在被接到什么样的数据上」。答案五花八门：医疗信息系统 Caché 的 mgstat、传统监控 Zabbix 3.x、更传统的 RRDtool/MRTG 曲线、企业存储阵列 OceanStor，以及一块树莓派上的花园传感器——它们的数据最终都汇进时序库，再由 Grafana 呈现。与上周偏教程不同，本期文章的技术含量集中在「怎么把陌生的数据源接进来」：装 Docker、配第一块面板、加模板变量。插件侧则是 2 个新数据源加 3 个更新，其中 Datatable 的导出能力补的是「Grafana 里看得见、导不出来」这个长期短板。读完你会知道那一周 Grafana 生态的边界推到了哪里，以及 GrafanaCon EU 的时间线。

---

这一周，除了我们从网上各处收集的文章、以及一批新插件和更新之外，还有一个特别公告：**GrafanaCon EU 正式公布！** 2018 年 3 月 1–2 日，阿姆斯特丹见。[call for papers](/grafanacon-cfp?utm_source=blog&utm_campaign=timeshift_10&pg=timeshiftgrafanabuzz-1w-issue-10&plcmt=in-text) 已经开放！细节逐步补齐，我们会持续更新。

#### Grafana <3 Prometheus

上周我们提到同事 Carl Bergquist 在慕尼黑 PromCon 2017 上做了演讲。他的[演示文稿](https://docs.google.com/presentation/d/1NTYA6J7qZNhJlFEzaBOB-jVzVAGS8C5etJflAjXvVec/edit#slide=id.p)现在已经可以在线查看。视频一旦可用我们也会发布。

#### 博客圈

[**为 mgstat 做的 Grafana GUI —— 一个面向 InterSystems Caché、Ensemble 或 HealthShare 的系统监控工具**](https://community.intersystems.com/post/grafana-based-gui-mgstat-system-monitoring-tool-intersystems-cach%C3%A9-ensemble-or-healthshare)：这是[「为 InterSystems Caché 搭建 Prometheus 监控」](https://community.intersystems.com/post/making-prometheus-monitoring-intersystems-cach%C3%A9)系列的第二篇。Mikhail 非常详细地讲了如何在 Docker 上把它搭起来、如何配置第一块仪表盘，以及如何加上模板变量（templating）。

[**在 Zabbix 3.x 中安装与集成 Grafana**](http://acrelinux.org/instalacao-e-integracao-do-grafana-no-zabbix-3-x/)：Daniel 写了一份安装指南，让 Grafana 展示来自 Zabbix 的指标，用的是 Grafana Labs 开发者 Alex Zobnin 开发的 Zabbix 插件。

[**用 RRDtool x Grafana 做可视化**](http://qiita.com/atfujiwara/items/8326560944bdb11ac6c8)：atfujiwara 想把自己那些 MRTG 的图从 RRDtool 上更新换代。这篇文章讲了需要哪些组件，以及他是怎么把 RRDtool 接到 Grafana 上的。

[**在 Grafana 里看华为 OceanStor 指标**](https://blog.kruyt.org/oceanstor_grafana/)：Dennis 用 Grafana 展示他那些存储设备的指标。文中带你走了一遍搭建过程，并提供了一份覆盖全部指标的完整仪表盘。

[**在 Raspberry Pi2 上跑 Grafana**](https://tech.scargill.net/grafana-and-influxdb/)：Pete 聊了他怎么用 Grafana 看花园里的传感器，并带你走了一遍如何在一块 Pi2 上把它跑起来。

这五篇文章看起来毫无关系，但把它们拆开，链路是同一个形状：**某个系统里已经有数据 → 用采集脚本或导出器取成时间序列 → 存进时序库 → 在 Grafana 里画**。差别只在最左边那一格。

{{< figure src="/images/posts/grafana/046-timeshiftgrafanabuzz-1w-issue-10/01-issue-stack.svg" caption="本期 5 篇教程的共同形状：左边换的是「数据从哪来」，右边始终是同一块 Grafana——它不存指标，只在面板刷新时发一条查询。" >}}

> 💡 **译注**：这 5 篇教程之所以能长得这么像，是因为 Grafana 从设计上就不碰「数据从哪来」这件事。面板刷新时，它只把当前时间范围和查询语句交给数据源插件，由插件翻译成 HTTP / Gremlin / SQL 之类的请求打到外部系统，拿回结果再交给面板插件渲染。所以「接一个新系统」在 2017 年基本等于「写一个数据源插件」——本期新增的 IBM APM 和 Skydive 就是这么来的。也正因如此，mgstat 那篇真正的难点不在 Grafana 侧：mgstat 是 Caché 自带的性能监控工具，得先有人把它输出的指标变成时间序列，这个「中间环节」才是该系列第一篇要解决的问题。

#### Grafana 插件

这一周插件方面相当活跃。今天我们公布两个全新插件，以及另外三个插件的更新。在 Grafana 中安装插件很简单——如果你用的是 Hosted Grafana，直接用一键安装即可；如果你用的是自建实例，可以用 `grafana-cli`。

```
            NEW PLUGIN

            IBM APM Data Source - 该插件从 IBM APM（Application Performance
            Management）系列产品中采集指标，并让你在 Grafana 仪表盘上做可视化。
            插件支持：

                IBM Tivoli Monitoring 6.x
                IBM SmartCloud Application Performance Management 7.x
                IBM Performance Management 8.x（仅 on-premises 版本）

            Install Now

            NEW PLUGIN

            Skydive Data Source - 这是一个数据源插件，从 Skydive 采集指标。
            Skydive 是一个开源的实时网络拓扑与协议分析器。借助 Skydive 的
            Gremlin 查询语言，你可以取出网络中各条 flow 的指标。

            Install now

            UPDATED PLUGIN

            Datatable Panel - 最新一次更新里 Datatable Panel 变化很大，
            以下是 changelog 中的几个重点：

                NEW: 导出选项，支持 Clipboard/CSV/PDF/Excel/Print
                NEW: 列别名（Column Aliasing）—— 修改数据源送来的列名
                NEW: 可以为单元格或整行添加指向其他页面的链接
                NEW: 支持表格内的可点击链接
                BUGFIX: Grafana 部署在子路径下时，CSS 文件现在能正常加载
                NEW: 新增多列排序 —— 按任意数量的列升序/降序排序
                NEW: 列宽提示 —— 为指定名称的列建议宽度
                BUGFIX: 非 JSON 数据源的列现在也可以设置别名

            Update Now

            UPDATED PLUGIN

            D3 Gauge Panel - D3 Gauge Panel 增加了一个新特性：Tick Mapping。
            现在仪表上的刻度可以映射成文字。

            Update Now

            UPDATED PLUGIN

            PNP4Nagios Data Source - PNP 数据源的最新更新增加了对查询中模板变量的
            支持，同时支持查询 warning 与 critical 阈值。

            Update Now
```

本期这「2 新 3 更」正好覆盖了插件的两种类型：**IBM APM** 与 **Skydive** 是数据源插件，决定 Grafana 能不能连上、能查什么；**Datatable** 与 **D3 Gauge** 是面板插件，决定同一份查询结果画成什么样；**PNP4Nagios** 属于前者，它的更新让查询本身变得可参数化。

{{< figure src="/images/posts/grafana/046-timeshiftgrafanabuzz-1w-issue-10/02-plugin-kinds.svg" caption="两类插件的分工：数据源插件把面板查询翻译成外部系统的接口调用，面板插件把返回的时间序列或表格画成图。Grafana 核心只做调度，两头都可替换。" >}}

> 💡 **译注**：这里最容易被忽略的是 Datatable 那条 `BUGFIX: CSS files now load when Grafana has a subpath`。Grafana 默认从站点根路径 `/` 加载插件资源，一旦你把它挂在 `https://example.com/grafana/` 这种子路径下，插件的前端资源就会 404，表现是「面板装上了但样式全丢」。这类问题在插件生态里非常典型：插件作者只在自己根路径的实例上测过，边界条件要靠用户踩出来再修。

#### 本周最有价值贡献者

每周我们会表彰一位对 Grafana 或周边生态做出贡献的人，感谢他们让开源软件变得更好。

```
            Brian Gann

            Brian 是两个 Grafana 插件的维护者，这一周他给两个插件都提交了
            大幅更新（Datatable 与 D3 Gauge 面板插件）；而且他说还有更多要来！
            感谢你的辛苦付出，Brian。
```

#### 本周推文

我们每周都会在 Twitter 上翻找有意思、好看的仪表盘并展示出来！#monitoringLove

蝙蝠侠出现在图里似乎成了一个反复出现的主题！这是 Jakub 应得的那张图，但不是他现在需要的那张。

> Batman visited Neutron grafana last week #OpenStack [pic.twitter.com/uNlK1z40kK](http://pic.twitter.com/uNlK1z40kK)
>
> —— Jakub Libosvar (@cubeeek) 2017 年 8 月 22 日

#### 你觉得怎么样？

以上就是 timeShift 第 10 期的全部内容。请告诉我们做得如何！在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_10&pg=timeshiftgrafanabuzz-1w-issue-10&plcmt=in-text)发帖。帮我们把它做得更好！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_10&pg=timeshiftgrafanabuzz-1w-issue-10&plcmt=in-text)。

---

## 总结

- **这一期的主题是「接入」，不是「功能」**：5 篇社区文章里有 4 篇在解决同一个问题——把一个原本不产出 Prometheus 格式指标的系统（Caché、Zabbix、RRDtool、OceanStor）接到 Grafana 前面。
- **老技术栈并没有被抛弃**：RRDtool、MRTG、Nagios（PNP4Nagios）在 2017 年依然是大量生产环境的实际状态，Grafana 扮演的是「给旧监控换一个前端」的角色，而不是替换它们。
- **数据源插件和面板插件要分开看**：新增的 IBM APM、Skydive 属于前者，决定「能不能连上、能查什么」；Datatable、D3 Gauge 属于后者，决定「数据怎么呈现」。评估一个插件时先分清它补的是哪一头。
- **Datatable 的更新暴露了 Grafana 的一个长期短板**：图能看，但表格数据导不出去。这一版补上 CSV/Excel/PDF 导出，等于承认 Grafana 不只是看图工具，还要参与报表流程。
- **GrafanaCon EU 的时间线值得记下**：2018 年 3 月 1–2 日阿姆斯特丹，2017 年 8 月开征稿——Grafana 从「一个仪表盘项目」走向「有自己大会的生态」，这一步是在这一期宣布的。
- 一句话：这一周 Grafana 没有新版本，但它的边界被五篇文章和五个插件一起往外推了一圈。
