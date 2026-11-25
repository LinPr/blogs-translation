# 给我看看（会议的）钱：如何在 Grafana 中实时监控一场会议的成本

> 原文标题：Show me the (meeting) money: How to monitor the real-time costs of a meeting in Grafana
> 原文链接：https://grafana.com/blog/show-me-the-meeting-money-how-to-monitor-the-real-time-costs-of-a-meeting-in-grafana/
> 发布日期：2025-10-17

---


## 核心要点

- 我还在做咨询的时候，我们有个「3 倍规则」，说的是一个人的实际小时成本大约是其薪水/时薪的三倍
- Grafana 以 JSON 形式拉取那份数据，dashboard 每 5 秒刷新一次，让一切保持动态
- 如果你不知道每人每小时的平均成本（你很可能不知道），我建议从 200 美元/小时左右开始
- 会议这么常见，我猜我们并不是唯一做过成本计算工具的人
- 这场会本来可以只发一封邮件

## 导读

我还在做咨询的时候，我们有个「3 倍规则」，说的是一个人的实际小时成本大约是其薪水/时薪的三倍；Grafana 以 JSON 形式拉取那份数据，dashboard 每 5 秒刷新一次，让一切保持动态；如果你不知道每人每小时的平均成本（你很可能不知道），我建议从 200 美元/小时左右开始。全文分 2 个小节展开。

---

这场会本来可以只发一封邮件。

这句话我们大多数人在职业生涯某个时刻都说过（至少想过）。对我来说，这个顿悟发生在多年前，当时我在一家政府机构工作。我经常参加冗长、没有议程、看起来毫无进展的会议。我不确定自己为什么在那里。而且因为骨子里我是个工程师，我开始琢磨：这些会议到底花了组织多少钱？不只是抽象的"生产力小时"，而是实打实的美元和美分。

几个简单的数学公式之后，我和几位同事开始动手写一个 Perl 脚本来找出答案。快进到今天，我负责 Grafana Labs 的开发者倡导团队，最近我把那个老 Perl 脚本重新构想成了一个 Grafana dashboard。

本文我们会走一遍这个 dashboard——叫做 **Meeting Cost Calculator**（会议成本计算器）——以及它如何帮你把任意一场业务会议的实时成本可视化到分。

完整披露：这个概念最初是同事之间的一个玩笑。它只是一种有趣、轻松的方式来监控会议的实时成本，**不是**用来评判别人怎么开会的。主要是希望你能把它分享给团队，一起乐一乐，顺便在过程中学到一点 Grafana 的东西。

![一个 Grafana dashboard，展示会议每秒成本、会议总成本，以及一个……](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x1032%2F53e75e9da6%2Fcost-of-meetings-dashboard-screenshot.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

## 那次同步会议花了多少？！细看 dashboard 怎么工作

大体上，Meeting Cost Calculator dashboard 做的事就跟它名字说的一样：实时告诉你，你的会议正在花掉多少钱（在《Office Space》里 Peter Gibbons 那双警觉而疲惫的眼睛注视之下）。

会议这么常见，我猜我们并不是唯一做过成本计算工具的人。这里的不同之处当然在于，我们的 dashboard 用 Grafana 帮你通过抓眼的可视化快速、轻松地跟踪这些成本。

要开始使用这个 dashboard，你需要先填两个简单的输入：

- 会议中的**参会人数**
- **每人每小时的平均成本**

如你在上面的截图所见，这些值——它们是 [Grafana variables](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=blog&plcmt=body-txt)——可以在 dashboard 的顶栏填写。会议的每小时成本就是参会人数乘以时薪，用简单数学就能一路算到每秒成本。

如果你不知道每人每小时的平均成本（你很可能不知道），我建议从 **200 美元/小时**左右开始。听起来可能偏高，但它涵盖的不只是薪水，还包括福利、办公设备开销之类。我还在做咨询的时候，我们有个「[3 倍规则](https://www.reddit.com/r/consulting/comments/1668yqi/comment/jykq89t/?utm_source=share&utm_medium=web3x&utm_name=web3xcss&utm_term=1&utm_content=share_button)」，说的是一个人的实际小时成本大约是其薪水/时薪的三倍。

要在会议进行中开始计算实时成本，只需点击写着 **Click here to reset the dashboard** 的那段文字。然后，根据你的输入，dashboard 会显示你已经在会里待了多少秒、会议的每秒成本，以及到目前为止的整体会议成本。

一旦你把显示调成想要的样子，就可以复制粘贴 dashboard 的完整 URL（其中包含你的变量值）并分享给同事，一起实时跟踪你们正在开的这场会。

在幕后，有一个微服务计算持续产生的成本，把每人每秒费率乘以已流逝的秒数，并记录 dashboard 是什么时候被重置的（也就是会议什么时候开始）。Grafana 以 JSON 形式拉取那份数据，dashboard 每 5 秒刷新一次，让一切保持动态。

这展示了在许多 Grafana dashboard 里都会用到的常见技巧：可视化来自任意可访问微服务的数据。欢迎你查看各个 panel 的定义，更好地感受它是怎么工作的！

下图示意这个 dashboard 的数据链路：

```
   会议开始
      │
      ▼
 ┌─────────────────────────────────────────────────────────────────┐
 │ Grafana Dashboard：Meeting Cost Calculator                       │
 │                                                                 │
 │  顶栏变量（Grafana variables）：                                  │
 │    attendees = 6         avg_hourly_cost = $200                 │
 │         │                        │                              │
 │         └──────────┬─────────────┘                              │
 │                    ▼                                            │
 │        每小时成本 = 6 × $200 = $1,200/h                          │
 │        每秒成本   = $1,200 / 3600 ≈ $0.333/s                     │
 │                                                                 │
 │  [Click here to reset the dashboard] ──► 记录 start 时间戳        │
 │                                                                 │
 │  每 5 秒刷新一次                                                  │
 └────────────────────┬────────────────────────────────────────────┘
                      │  拉取 JSON
                      ▼
 ┌─────────────────────────────────────────────────────────────────┐
 │ 微服务（计算持续成本）                                            │
 │                                                                 │
 │   elapsed = now - reset_time                                    │
 │   cost    = per_person_per_sec × attendees × elapsed             │
 │                                                                 │
 │   返回  { "seconds": 1830, "per_second": 0.333,                  │
 │           "total": 610.00 }                                     │
 └─────────────────────────────────────────────────────────────────┘
                      │
                      ▼
   面板显示：已开会 1830 秒 · $0.333/秒 · 累计 $610.00
```

**要点**：**Grafana 在这里只做两件事——渲染和刷新**。**所有业务计算都在那个微服务里**。**这也是"可视化任意可访问的微服务"这个技巧的核心**：**Grafana 不限于看时序数据库，任何能返回 JSON 的 HTTP 端点都能变成 panel 的数据源**。

### 附赠 panel：Business Buzzword Bingo

*让我们回过来看。低垂的果实。有很多活动部件。*

*呃……BINGO？*

我们都会不时用用企业套话，那为什么不顺便玩一下？

Meeting Cost Calculator dashboard 里的 Business Buzzword Bingo（商务黑话宾果）panel 让你就能这么做：它展示一组短语，当你在会上听到它们时，就可以在自己的宾果卡上勾掉。

这个组件还不是多人对战的（暂时），但它是个给会议增添趣味的好办法——甚至可能让我们对自己说太多遍「synergy（协同）」之类的话负点责任。

![「Meeting Buzzword Bingo」panel 的截图，包含「low hanging fruit」等短语](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F838x942%2F4a535aea1b%2Fmeeting-buzzword-bingo-2.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

## 今天就开始跟踪会议成本

Meeting Cost Calculator dashboard **今天就在 [Grafana Play](https://play.grafana.org/d/bedn3ke4t1uyoa/meeting-cost-calculator) 上可用**，那是我们用来测试和学习 Grafana 的公共沙箱环境。我们鼓励你查看 panel 定义，看看它是怎么搭出来的。你也可以复制 JSON 定义并导入到你自己的 Grafana 实例，随意定制这个 dashboard。

去调整平均小时成本、加上你自己的表情包，甚至用团队最喜欢的黑话扩充宾果板（你懂的，就是那些词）。

如果你真的做了自己的版本，请在 [Grafana Community Forum](https://community.grafana.com/?pg=show-me-the-meeting-money-how-to-monitor-the-real-time-costs-of-a-meeting-in-grafana&plcmt=in-text) 上分享给我们。我们很想看看你的成果。如果你为自己的团队做过别的会议成本计算器，我们也很想听。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

**Tags**：[Grafana](https://grafana.com/tags/grafana?pg=show-me-the-meeting-money-how-to-monitor-the-real-time-costs-of-a-meeting-in-grafana) · [Dashboard](https://grafana.com/tags/dashboard?pg=show-me-the-meeting-money-how-to-monitor-the-real-time-costs-of-a-meeting-in-grafana)

> 💡 **译注**：**这篇文章虽然是个玩笑项目，但它示范的其实是一个在真实场景里非常有用的 Grafana 用法：把 Grafana 当作「任意 JSON API 的通用前端」，而不只是时序数据库的查询界面**。**很多人对 Grafana 的默认印象是"给 Prometheus 画图"，于是遇到非时序数据（比如本文的会议成本、或者更实际的：CI/CD 流水线状态、许可证剩余数量、批处理任务的进度百分比、财务系统的当日支出）时会想"这不适合 Grafana"**。**但 Grafana 的数据源插件体系允许你用 **Infinity**、**JSON API** 这类数据源直接请求任意 HTTP 端点，把返回的 JSON 用 JSONPath 映射到 panel 字段**。**本文这个 dashboard 的关键设计**——**每 5 秒刷新 + 后端只返回三个数字（`seconds`、`per_second`、`total`）**——**正是这类用法的最佳实践**：**让 Grafana 做它擅长的事（渲染、刷新、阈值着色、告警），把业务逻辑留在后端**。**反过来的做法（在 Grafana 里用复杂表达式拼业务逻辑）会带来两个问题**：**一是逻辑不可测试、不可复用**；**二是换展示工具时必须重写**。**另一个值得注意的细节是「点链接重置」这个交互**：**它用 Grafana 的 text panel 加一个带参数的 URL 链接来实现"按钮"效果，这其实是 Grafana 在缺少原生按钮组件时的一种变通**。**如果你想做更正规的交互，可以用 **dashboard 变量 + `__url_time_range` 或者 data links**，但那种"hack 一点、但极其有效"的做法在 Grafana 社区里非常常见**——**比如用 text panel 嵌 HTML 放公司 logo、或者放一条带说明的警示语**。

> 💡 **译注**：**作者提到的「3 倍规则」（rule of 3）值得展开一下，因为它解释了为什么可观测性成本讨论里"人头成本"和"账单成本"经常对不上**。**直觉上我们会觉得一个工程师的成本就是他工资除以工时，但实际的总成本包含**：**薪水 + 社保/医保/退休金（通常 20%–35%）+ 办公位置与设备 + 软件许可证（IDE、云开发环境、SaaS 工具）+ 管理开销（经理、HR、财务的分摊）+ 招聘与培训成本**。**再加一层隐性的**：**协作损耗**——**一个 6 人会议不是花掉 6 份时间，而是让 6 个人同时停止产出，且其中往往有 4 个人本可以继续干活**。**这就是为什么"这场会值不值得开"这个问题的正确答案常常是"不值"**：**不是因为它花的绝对金额大，而是因为**这些钱是不可回收的、且没有替代收益**。**从这个角度，这个玩笑 dashboard 意外地戳中了一个真实的组织问题**：**会议成本之所以被忽视，不是因为它小，而是因为它**不可见**——**它不出现在任何账单上**。**可观测性的一个基本洞察在这里同样成立**：**不可见的成本不会被优化**。**顺带说，这也解释了为什么 Grafana 这类工具在"FinOps"叙事里越来越重要**（见 1852 篇关于 Cost Management 的讨论）：**把成本从"月底的一张发票"变成"实时的一条曲线"，本身就会改变人的行为**。

> 💡 **译注**：**最后那句「Grafana 在幕后只做渲染和刷新，所有计算在微服务里」看似轻描淡写，但它其实点出了 dashboard 设计里一个反复出现的架构选择，值得对比一下**。**在可观测性的典型场景里，我们把计算**下推**到查询引擎**：**PromQL 在 Mimir 里算、LogQL 在 Loki 里算、TraceQL 在 Tempo 里算**——**因为数据量太大，把原始数据搬到浏览器不现实**。**但这个 dashboard 是反过来的**：**数据量极小（就三个数字），所以把计算放在后端反而更简单**。**判断标准是什么**？**是**数据量与计算复杂度的乘积**：**如果结果集很小但计算复杂（比如要联合多个系统的数据做加权），放后端**；**如果结果集可能很大但计算简单（比如 `rate()` 聚合），放查询引擎**。**最糟的情况是**两头都不占**：**把大量原始数据拉到浏览器再用前端表达式算**——**这会同时付出带宽和浏览器 CPU 的代价，而且通常没有缓存**。**另一个细节是刷新频率**：**每 5 秒一次对于"会议成本"是合适的（人对钱的感知不需要亚秒级），但如果这是"生产环境错误率"，5 秒可能太慢**。**Grafana 的刷新间隔应该跟**人做决策的节奏**对齐，而不是跟数据产生的速度对齐**——**这是个常被忽略的调优点，尤其是在大屏（TV mode）场景下，几十个大屏每 5 秒全量刷新会给后端带来不必要的压力**。

---

## 总结

**关键结论**

- 我还在做咨询的时候，我们有个「3 倍规则」，说的是一个人的实际小时成本大约是其薪水/时薪的三倍
- Grafana 以 JSON 形式拉取那份数据，dashboard 每 5 秒刷新一次，让一切保持动态
- 如果你不知道每人每小时的平均成本（你很可能不知道），我建议从 200 美元/小时左右开始

**行文脉络**

- 那次同步会议花了多少？！细看 dashboard 怎么工作
- 今天就开始跟踪会议成本

*（本段由正文结构与核心要点自动整理。）*
