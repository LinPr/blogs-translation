# 如何在 Grafana 中构建终极 March Madness Dashboard

> 原文标题：How to build the ultimate March Madness dashboard in Grafana
> 原文链接：https://grafana.com/blog/how-to-build-the-ultimate-march-madness-dashboard-in-grafana/
> 发布日期：2025-03-18

---


## 核心要点

- Values：01、02、03、...、31
- 示例：/game/6442188
- Rows/Roots: $.teams\[1].playerStats
- 2. 用与第 2 步相同的方法通过 Infinity 插件引入数据
- 但在这份激动之中，你最不希望的就是因为忙着第 100 次刷新 ESPN 而错过关键时刻

## 导读

March Madness 来了！压哨绝杀、黑马童话，当然还有各种竞猜签表。但在这份激动之中，你最不希望的就是因为忙着第 100 次刷新 ESPN 而错过关键时刻。（全文分 3 个小节展开。）

---

不如自己在 Grafana 里建一个实时 March Madness Dashboard？有 NCAA 比赛直播数据、实时球员数据和 jumbotron 风格记分牌，你就能掌握所有赛况——不用刷新。

本指南中，我将带你走过如何创建终极追踪体验。你将学到如何：

🏀 用日期选择器动态拉取直播赛程

🏀 跟踪所选比赛的实时球员数据

🏀 设计一块看起来就像球馆里出来的 jumbotron 风格记分牌

开球！

## 开始：安装 Infinity 插件

开始之前，登录你的 [Grafana Cloud](https://grafana.com/docs/grafana-cloud/?pg=how-to-build-the-ultimate-march-madness-dashboard-in-grafana&plcmt=in-text) 账号，进入 Connections 面板。（如果你还没用 Grafana Cloud，今天就注册一个[永久免费账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！）在那里搜索 Infinity 插件并点击相应卡片。

![](https://grafana.com/media/blog/2025/03/march-madness/march-madness-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

安装完成后，创建一个数据源。与许多其他 Grafana 插件不同，[Infinity 数据源插件](https://grafana.com/grafana/plugins/yesoreyeram-infinity-datasource/?pg=how-to-build-the-ultimate-march-madness-dashboard-in-grafana&plcmt=in-text)在这一步不需要任何配置。你可以在之后使用该数据源时，在 [Explore](https://grafana.com/docs/grafana/latest/explore/?pg=how-to-build-the-ultimate-march-madness-dashboard-in-grafana&plcmt=in-text) 模式或编辑 Dashboard 时轻松完成这些配置。

## 创建我们的 March Madness 记分牌

现在 Infinity 数据源插件已配置好，可以开始搭建 Dashboard 了。

### 第 1 步：创建日期选择变量

你希望 Dashboard 能动态拉取赛程，所以让我们为"月"和"日"创建日期选择变量。

创建变量：

1. 进入 **Dashboard Settings** > **Variables**。
2. 点击 **Add Variable**。
3. 配置：

   - Type：`Custom`
   - Name：`Day`
   - Values：`01`、`02`、`03`、`...`、`31`
4. 点击 **Save**。

对 Month 重复该过程（Values：`01`-`12`）。

这样用户就能从下拉菜单选择日期并动态获取赛程！

![](https://grafana.com/media/blog/2025/03/march-madness/march-madness-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 第 2 步：用 Infinity 插件获取实时 NCAA 比赛数据

现在你配置 Infinity 插件，以获取所选日期的实时 NCAA 比赛数据。

1. 点击 **Add visualization** 新建一个 panel。
2. 选择 Infinity 插件作为数据源。
3. 把 URL 改成你的 JSON——它可以从 NCAA 网站获取，并加入第 1 步的日期变量：

   - `https://data.ncaa.com/casablanca/scoreboard/basketball-men/d1/2025/${Month}/${Day}/scoreboard.json`
4. 把 panel 的可视化改为 table。
5. 添加一个新的 transformation 以抽取需要展示的字段：

   - Extract fields

     1. Source：`game`
     2. Format：`JSON`
     3. Add path：

     - `away.names.short`
     - `away.score`
     - `home.score`
     - `home.names.short`
     - `currentPeriod`
     - `contestClock`
     - `url`

- 把 alias 改成你想要的列名。
- 打开 "Replace all fields"。

现在，每当你在变量中更改日期，赛程就会自动更新！

![](https://grafana.com/media/blog/2025/03/march-madness/march-madness-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 第 3 步：拉取所选比赛的球员数据

记分牌做好后，你可以创建一个 panel 来展示所选比赛的球员数据。该 API 返回详细的球员统计，例如：

- 得分
- 助攻
- 篮板
- 失误
- 上场时间

首先，你需要在 Grafana 中创建一个新变量以获取 box score 数据。

1. 进入 **Dashboard Settings** > **Variables**。
2. 点击 **Add Variable**。
3. 配置：

   - Type：`Textbox`
   - Name：`GameID`
4. 点击 **Save**。
5. 从赛程 panel 的 url 列中填入比赛 ID

   - 示例：/game/6442188

接下来，配置 Infinity 插件以获取所选比赛的实时球员数据。

1. 点击 **Add visualization** 新建一个 panel。
2. 选择你的 Infinity 数据源。
3. 把 URL 改成你的 JSON——它可以从 NCAA 网站获取，并加入上面创建的 `GameID` 变量：

   - URL：[[https://data.ncaa.com/casablanca/$`GameID/boxscore.json](https://data.ncaa.com/casablanca/$%60GameID/boxscore.json)]([https://data.ncaa.com/casablanca/game/`$GameID/boxscore.json](https://data.ncaa.com/casablanca/game/%60$GameID/boxscore.json))
   - `Rows/Roots: $.teams\[1].playerStats`
   - `Rows/Roots: $.teams\[0].playerStats`
4. 把 panel 的可视化改为 table。
5. 添加一个新的 transformation 来组织需要展示的字段：

   - Organize fields by name

     1. 调整顺序
     2. 给列加标签
     3. 隐藏不想看到的统计列

现在，选一个日期和一场比赛——球员数据立即更新！

![](https://grafana.com/media/blog/2025/03/march-madness/march-madness-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 第 4 步：打造终极 jumbotron 记分牌

是时候让它活起来了！用 Grafana 的 [canvas panel](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/canvas/?pg=how-to-build-the-ultimate-march-madness-dashboard-in-grafana&plcmt=in-text) 设计一块完全定制、动态的记分牌。

首先，安装 canvas panel：

1. 在 Grafana 中进入 **Configuration** > **Plugins**。
2. 搜索 "canvas panel" 并安装。

接下来，创建自定义 jumbotron 记分牌：

1. 向 Dashboard 添加一个新的 canvas panel。
2. 用与第 2 步相同的方法通过 Infinity 插件引入数据。
3. 添加另一个 transformation 以按所选比赛过滤

   - Filter data by values

     - Add condition

       1. Field：`url`
       2. March：`is equal`
       3. Value：`$GameID`
4. 在 panel 选项下，把背景改成你为 jumbotron 选的图片：

   - Image source：`Fixed`
   - Image size：`Original`
5. 现在把所有你想展示的元素加进来：

   - Elements：Add item：Metric Value

     1. Select field：`away.names.short`
     2. 对你想在 jumbotron 上看到的每个字段重复

> **提示：** 用这张[示例 canvas 背景图](https://i.postimg.cc/c1wnFqNV/HOME-TEAM-3.png)快速起步。

BOOM！就是这样。你的 March Madness jumbotron 记分牌上线了！

![](https://grafana.com/media/blog/2025/03/march-madness/march-madness-5.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## March Madness Dashboard 的进阶特性

借助 Grafana 的 Infinity 插件与 canvas panel，你现在拥有一个完全交互、实时的 March Madness Dashboard。枯燥的比分跟踪没了——只需选日期、选比赛，看着数据滚滚而来！

你甚至还能加入动态元素，例如：

- 对比分做颜色编码（例如领先队伍绿色、落后队伍红色）。
- 用条件格式为比分更新加动画。
- 动态高亮每场比赛的得分王。

下面是我加上视觉定制后所做的 Dashboard 示例：

![](https://grafana.com/media/blog/2025/03/march-madness/march-madness-6.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

现在去把你这份技术加持的 March Madness 装置秀给朋友看，好好享受比赛吧！

### 晋级下一轮

准备继续跳舞吗？在 Grafana 中可视化数据的方式太多了，为什么不走得更远？这里还有几个点子，让你的 Dashboard 成为夺冠热门：

🏀 跟踪多赛季的球队历史表现。

🏀 为比分胶着的比赛启用 Grafana 通知。

🏀 把 Dashboard 投到大屏上，打造终极体育酒吧体验！

如果你想和 Grafana 社区里的其他人一起享受这份激动，[报名参加我们 3 月 27 日的 Sweet 16 观赛派对](https://events.grafana.com/grafana-march-madness-party?pg=how-to-build-the-ultimate-march-madness-dashboard-in-grafana&plcmt=in-text)，共度一个篮球、社交与可观测性的夜晚。我们将在 Hoboken、费城、亚特兰大与湾区举办活动，额外福利是：所有来宾都将进入专属抽奖，有机会赢取两张某场分区决赛的门票。别错过你的机会！

下图示意这个 Dashboard 的数据流：

```
     用户选择               Infinity 数据源                    Grafana 渲染
 ┌──────────────┐      ┌────────────────────────┐      ┌──────────────────────┐
 │ $Month / $Day│─────▶│ scoreboard.json        │─────▶│ Table（赛程）        │
 └──────────────┘      │  └ Extract fields      │      └──────────┬───────────┘
                       └────────────────────────┘                 │ 取 url 列
                                                                  ▼
 ┌──────────────┐      ┌────────────────────────┐      ┌──────────────────────┐
 │ $GameID      │─────▶│ boxscore.json          │─────▶│ Table（球员数据）    │
 │ （Textbox）  │      │  └ Organize fields     │      └──────────────────────┘
 └──────────────┘      └────────────────────────┘
                                                                  │
                       ┌────────────────────────┐                 ▼
                       │ Filter: url == $GameID │      ┌──────────────────────┐
                       └────────────────────────┘      │ Canvas panel         │
                                                        │  └ 背景图 + 队伍名/比分│
                                                        └──────────────────────┘
```

关键点在于：变量驱动 URL，URL 驱动查询，查询结果再被 transformation 与 filter 整形——整条链路都是声明式的，所以换一场比赛不需要改任何配置。

> 💡 **译注**：Infinity 数据源的价值在于把"任意 HTTP JSON/CSV/XML/GraphQL"包装成 Grafana 的一个数据源，于是不需要中间服务就能接第三方 API。它的代价是把数据整形的负担移到 transformation 上——本例中的 Extract fields、Organize fields、Filter data by values 都是 Grafana 的通用 transformation，值得熟悉。

---

## 总结

**关键结论**

- Values：01、02、03、...、31
- 示例：/game/6442188
- Rows/Roots: $.teams\[1].playerStats

**行文脉络**

- 开始：安装 Infinity 插件
- 创建我们的 March Madness 记分牌
- March Madness Dashboard 的进阶特性

*（本段由正文结构与核心要点自动整理。）*
