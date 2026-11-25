# timeShift(GrafanaBuzz, 1w) 第 18 期：4.6.0-beta2 发布、Geoloop 动画面板与一记穿透代理的 cookie 白名单

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 18
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-18/
> 发布日期：2017-10-21

---

## 核心要点

- **Grafana 4.6.0-beta2 发布**，修的是六件小事：ColorPicker 显示、Alerting 测试、CloudWatch 改进、CSV 导出、Text panel 增强、MySQL 的 Annotation 修复，没有新功能。
- **新插件 Geoloop Panel** 把 GeoJSON 几何与时序数据按 feature id 缝在一起，在 5 小时的窗口内循环播放，可用于「一场 5 小时暴雨的降雨强度演进」这类地理动画。
- **Influx Admin Panel** 补上了被 InfluxDB 官方废弃的 Web Admin 界面的能力：看当前正在跑的查询并直接 kill；同版本还迁到 TypeScript 项目骨架，并支持查询里的模板变量。
- **本周贡献来自 Stockholm Go Meetup 的 hackathon**：一个 PR 让白名单内的 cookie 能穿过 Grafana 代理，这是数据源需要 cookie 鉴权时唯一的通路。
- **Oredev 大会 11 月 7–10 日**，Grafana Labs 是赞助方，Carl Bergquist 将演讲「Monitoring for everyone」；GrafanaCon EU 的早鸟票 10 月 31 日截止、CFP 收稿到 10 月底。
- 6 篇社区文章覆盖游戏 AI、ntopng、Centreon、家庭供暖、RuuviTag 传感器与一档播客——Grafana 的用法已经彻底溢出运维场景。

## 导读

这一期在回答「Grafana 生态在 2017 年 10 月中旬长什么样」。产品侧只有一次 beta 发布，六条修复全是边角回归，说明 4.6 已经进入功能冻结、只等收尾的阶段；真正有信息量的是插件与社区两条线。插件侧出现了第一个「会动的」面板 Geoloop——它把动画引入仪表盘，也把「时序数据怎么和地理要素对齐」这个问题摆到了台面上；Influx Admin 则顺势接过了 InfluxDB 官方撤掉的运维界面。社区侧最值得一看的是那个 hackathon PR：白名单 cookie 穿透代理，看起来只是转发几行 HTTP 头，实际决定了 Grafana 能不能对接用 cookie 做鉴权的自建后端。读完你能拿到本周可装的插件清单、4.6 的发布节奏，以及一个关于「代理该不该转发 cookie」的取舍框架。

---

欢迎阅读新一期 timeShift。本周我们发布了 Grafana 4.6.0-beta2，其中包含一批针对 Alerting、Annotation、CloudWatch 数据源以及若干面板的修复。我们也在为 Oredev 做准备——这是北欧最大的技术会议之一，11 月 7–10 日举行。除了赞助之外，我们的 Carl Bergquist 还将带来演讲「Monitoring for everyone」。希望在那里见到你，路过我们的展台打个招呼！

## 最新版本

Grafana 4.6-beta-2 现已可用！Grafana 4.6.0-beta2 带来以下修复：

- ColorPicker 显示
- Alerting 测试
- CloudWatch 改进
- CSV 导出
- Text panel 增强
- MySQL 的 Annotation 修复

想了解最新版本的更多细节，请查看 release notes。

**立即下载 Grafana 4.6.0-beta-2**

> 💡 **译注**：把这六条放在一起看，能读出发布节奏——它们没有一条是「新能力」，全是已有功能的回归与显示问题：ColorPicker 是取色器弹层、Alerting test 是告警规则里的测试按钮、CSV 导出和 Text panel 属于导出与静态文本渲染。beta2 通常意味着功能已经冻结，剩下的窗口只留给回归修复，所以这一版的价值不在「多了什么」，而在「4.6 正式版之前还有多少坑没填」。对生产环境来说，beta 不是升级目标；对想提前验证 4.6 新特性的人，beta2 是第一个可以把日常 dashboard 挂上去跑一轮的版本。

## 来自博客圈

[**Screeps 与 Grafana：把你的 AI 画成图**](https://screepsworld.com/2017/10/grafana-graphing-your-ai/)：如果你不熟悉 Screeps，它是一款面向程序员的 MMO RTS 游戏——目标是通过给单位编写 AI 来发展你的殖民地。你写 JavaScript 来控制殖民地，代码在一个持续运行、与其他玩家共处的单一实时世界里 7×24 小时跑着。这篇文章带你用 Grafana 把游戏里的各项统计画出来。

[**ntopng 的 Grafana 集成：数据可视化的美感**](http://www.ntop.org/ntopng/ntopng-grafana-integration-the-beauty-of-data-visualizazion/)：我们在 ntop 的朋友做了一份教程，教你把 ntop 的监控数据画进 Grafana。文中走了一遍暴露出来的指标、如何配置 ntopng 数据源插件，以及怎么搭出你的第一块 dashboard。他们还录了一段不错的视频教程。

[**安装 Graphite 与 Grafana 来展示 Centreon 的图**](http://www.bujarra.com/instalando-graphite-grafana-visualizar-las-graficas-centreon/)：这篇文章提供了一份分步指南，把你的 Centreon 数据送进 Graphite，再在 Grafana 里做可视化。

[**Bit v. Byte 第 3 集：Metrics for the Win**](https://www.bitvbyte.com/)：Bit v. Byte 是一档新的每周播客，聊 Web 行业、正在流行与已经在用的工具和技术。这一集深入 metrics，讨论了 Grafana、[Prometheus](/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-18&plcmt=in-text) 以及 NGINX Amplify。

[**Code-Quickie：用 Grafana 可视化供暖**](https://www.frombeyond.de/2017/code-quickie-heizung-visualisieren-mit-grafana/)：冬天要来了，Reinhard 想监控自家锅炉房的各项数据。这篇文章不只讲怎么把数据画出来，还介绍了你可以用在自己家里的各种设备和传感器。

[**RuuviTag 搭配 C.H.I.P - BLE - Node-RED**](https://tobru.ch/ruuvitag-with-c-h-i-p-node-red-influxdb-and-grafana/)：接着上一篇的温度监控话题，Tobias 写了他把新买的 RuuviTag 接到 Grafana 上的过程，用来测量温度、相对湿度、气压等等。

> 💡 **译注**：这六条合起来是一张 2017 年的「Grafana 用法地图」。前三条是经典运维链路——ntopng 出网络流量指标、Centreon 出主机与服务告警、Graphite 作为落库端，Grafana 只负责最后一层呈现；后三条则完全跑出了运维范畴：游戏里的殖民地经济、锅炉房的供回水温度、一块蓝牙温湿度标签。值得注意的是 RuuviTag 那条的技术栈——BLE 采集、Node-RED 做规则与转发、InfluxDB 存储、Grafana 出图，这正是 IoT 场景后来几年反复复制的那套形状。真正的门槛从来不在画图，而在「传感器 → 一个能按时间查询的存储」这段胶水代码。

## GrafanaCon EU：早鸟票即将结束

早鸟折扣很快就要结束，但你还有几天可以锁定更低的价格。我们将在 10 月 31 日关闭早鸟票，所以别等到最后一刻才来享受折扣票价！

另外，提交演讲的时间也还有。我们会一直收稿到 10 月底，欢迎各种规模的技术与非技术演讲。现在就提交 CFP。

**立即获取早鸟票**

## Grafana 插件

本周我们有两个面板的更新，以及一个全新的面板——它可以给你的 dashboard 加点动画。在 Grafana 里安装插件很简单：自建 Grafana 用 `grafana-cli` 工具，如果你用的是 Hosted Grafana，一键即可。

### 新插件

**Geoloop Panel** —— Geoloop 面板是一个简单的可视化工具，把 GeoJSON 与时序数据缝合起来，并循环播放这些地理要素。一个典型用法是展示一场持续 5 小时的暴风雨中降雨强度的变化过程。

> 💡 **译注**：Geoloop 这类面板的难点不在画地图，而在「对齐」：时序数据本身只有时间戳和数值，GeoJSON 只有几何与属性，两者要靠一个共同的键（通常是 feature 的 id 或 name）对上。面板的取值方式是「一次只取一个时刻」——游标停在某个时间点，把该时刻每条序列的值按色阶映射到对应要素上，逐帧渲染、循环播放，静态图表就变成了动画。这也解释了为什么它的例子里是「5 小时的风暴」：动画要有意义，时间窗必须短到人眼能感知变化、又长到能装下一个完整过程；拿它去播一周的指标，只会得到一部没人看得懂的幻灯片。

下图是 Geoloop 一帧的取数路径：数据仍然留在外部时序库里，面板只负责按游标取数、按要素上色。

{{< figure src="/images/posts/grafana/055-timeshiftgrafanabuzz-1w-issue-18/01-geoloop-dataflow.svg" caption="Geoloop 的渲染循环：每一帧在时间轴上取一个时刻的值，按 GeoJSON 要素映射成颜色，然后游标前进重放——数据源、几何、渲染三者解耦。" >}}

**立即安装**

### 更新的插件

**Breadcrumb Panel** —— 这个插件会记录你在一次会话中访问过的 dashboard，并以面包屑的形式展示出来。最新一次更新修复了后退导航与 URL 查询参数相关的一些问题。

**Influx Admin Panel** —— Influx Admin 面板复刻了如今已被废弃的 InfluxDB Web Admin Interface 的功能，特性很多，例如查看当前正在运行的查询，并且可以方便地直接 kill 掉它们。

最新版本中的变更：

- 改为基于 `typescript-template-datasource` 的 TypeScript 项目
- 可选择数据库（Select Databases）—— 仅在 PR#8096 之后可用
- 新增时间格式选项
- 展示响应中的 tag
- 查询支持模板变量

**立即更新**

> 💡 **译注**：Influx Admin 这个面板存在的理由很直接：InfluxDB 1.3 之后把内置的 Web Admin 界面默认关掉、并逐步移除，运维从此少了一个「看看现在有哪些查询在跑、顺手杀掉一条」的入口。插件把它搬回 Grafana 里，好处是查慢查询和看 dashboard 在同一个界面。但要注意那条「仅在 PR#8096 之后可用」——意思是它的选库能力依赖 InfluxDB 侧一个尚未合并的改动，装上就能用全部功能是错觉。至于迁到 `typescript-template-datasource`，属于 2017 年 Grafana 插件生态的一次集体迁移：数据源插件从散装 JS 转向有类型、有构建脚手架的工程结构，代价是老插件需要重写一遍后端查询适配。

## 本周贡献

每周我们都会重点介绍来自我们出色的开源社区的一些重要贡献。感谢你们帮助 Grafana 变得更好！

本周 Stockholm Go Meetup 举办了一场 hackathon，并提交了一个 PR，让白名单中的 cookie 能够穿过 Grafana 代理。感谢所有参与这个 PR 的人！

> 💡 **译注**：为什么「转发 cookie」需要专门提一个 PR？因为 Grafana 的数据源请求是由服务端代理发出的，浏览器里的 cookie 默认不会跟着过去——这既是安全设计（避免把 Grafana 自己的会话凭据泄露给任意外部后端），也是功能限制（有些自建数据源就是靠 cookie 做鉴权的，代理一挡就永远 401）。白名单是这两者之间的折中：只转发你明确点名的 cookie 名，其余一律丢弃。用得对，它是打通鉴权的唯一办法；配置得含糊——比如把 Grafana 自身的会话 cookie 名字也写进去——就等于亲手把凭据递给了后端。

下图对比白名单命中与不命中的两条去向：

{{< figure src="/images/posts/grafana/055-timeshiftgrafanabuzz-1w-issue-18/02-cookie-whitelist-proxy.svg" caption="Grafana 代理的 cookie 过滤：只有白名单内的 cookie 会被转发到数据源后端，其余在代理层就被剥掉，避免会话凭据外泄。" >}}

## 本周推文

我们每周都会翻一遍 Twitter，找一个有意思、好看的 dashboard 展示出来！#monitoringLove

在 Grafana 上看全部的 #kubernetes 开发指标 <https://t.co/lqe5tmkkDG>

> See all #kubernetes development metrics on grafana https://t.co/lqe5tmkkDG pic.twitter.com/NgjEOayTkn
>
> —— Giancarlo Rubio (@gianrubio) 2017 年 10 月 16 日

太棒了——这类公开 dashboard 我们怎么也看不厌！

## 我们需要你的帮助

你有没有一块自己很喜欢的图——因为数据本身漂亮，或者因为它提供了有趣的信息？请联系我们。在 Twitter 上发给我们，或者邮件发一张截图，我们会告诉你这个有趣的实验。

**了解更多**

## Grafana Labs 正在招人！

我们热爱开源软件，也乐于迎接复杂挑战、去构建未来。我们的代码来自世界各地，我们也喜欢和社区一起工作。如果这听起来让你兴奋，那你运气不错——我们正在招人！

**查看我们的开放职位**

## 我们做得怎么样？

告诉我们我们做得如何。在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_18&pg=timeshiftgrafanabuzz-1w-issue-18&plcmt=in-text)发帖。帮我们把这份周报做得更好！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_18&pg=timeshiftgrafanabuzz-1w-issue-18&plcmt=in-text)。

---

## 总结

- **4.6.0-beta2 是一次「收尾版」**：六条修复全是回归与显示问题，说明功能已冻结。想评估 4.6，可以拿 beta2 跑一轮日常 dashboard；想上生产，等正式版。
- **Geoloop 把「时间」变成了第四个可视化维度**：地图管空间、色阶管数值、动画管时间。它的适用边界很清楚——时间窗要短、过程要完整（一场暴雨、一次发布、一段压测），否则动画只是噪声。
- **插件补的是官方撤退留下的空位**：InfluxDB 收掉 Web Admin 之后，看查询、杀查询的入口由 Influx Admin 面板接手；但它的能力受后端 PR 制约，别把「能装」当成「全能」。
- **cookie 白名单是安全与功能的交点**：默认不转发是对的，白名单是唯一的例外通道；配置时只列业务后端的 cookie 名，绝不能把 Grafana 自身的会话 cookie 放进去。
- **周报本身就是生态切片的证据**：从游戏 AI 到锅炉房传感器，六篇文章里只有三篇是传统运维——2017 年底 Grafana 的用户结构，已经在往「任何有时间序列的地方」扩散。
- 一句话：这一周没有大新闻，但「会动的面板」和「能穿透代理的 cookie」这两件小事，各自打开了一扇后来被反复走过的门。
