# 如何在 Grafana 里监控你最喜欢的 YouTube 频道

> 原文标题：How to monitor your favorite YouTube channels in Grafana
> 原文链接：https://grafana.com/blog/how-to-monitor-your-favorite-youtube-channels-in-grafana/
> 发布日期：2024-04-13

---


## 核心要点

- 关键点在于 N 个数据源 + 1 个 Mixed 面板 + 两步 Transformation：数据源数量随频道线性增长，但面板始终只有一个
- %3Aquality(90)%2F&w=3840&q=75)
- 它的 channel ID 是 UCYCwgQAMm9sTJv0rgwQLCxw
- 播放列表就是 list= 后面那串，所以本例中是 PLDGkOdUX1UjpDYrCX89-qzAUQR2y44eoi
- 1. 看起来不值得花这个力气

## 导读

过去几个月，我痴迷地追着 Russ Cook（人称「The Hardest Geezer」）看他跑完整个非洲大陆的行程。（[他最近达成了目标。](https://www.cnn.com/2024/04/08/sport/russ-cook-project-africa-finished-spt-intl/index.html)）我通过[他 YouTube 频道上发布的视频](https://www.youtube.com/channel/UCKyGSGxBLHvOZt002P9ZK4w)追踪他的进展，更新很规律，所以我总会期待新一集发布。（全文分 5 个小节展开。）

---

作为 Grafana Labs 的软件工程师，我一天里会反复看自己的 home dashboard。我在上面可视化很多东西 —— 我的训练、我待审的 pull request、[Grafana 博客更新](https://grafana.com/blog/?pg=blog&plcmt=body-txt)、每日问候，以及最新的 xkcd 漫画 —— 但说实话，还有一件重要的事情我幻想能加进去：新 YouTube 视频的更新。

事实证明这是可以做到的，而且你根本不需要 YouTube 账号！事实上，你甚至不需要对 YouTube 做任何需要认证的 API 调用，因为频道本身就是以 RSS feed 形式暴露的。

如果你读到这儿，觉得在 Grafana 里监控 YouTube 频道更新有点小题大做，那其实它有很多实用的理由 —— 而且这些理由并不是为了逃避正经工作：

- 如果你的电脑或手机收不到 YouTube 通知，你可以用 Grafana 在你最喜欢的 YouTuber 发布新视频时给你发告警。
- 你可以订阅多个 YouTube 播放列表，在一个地方获取所有更新。
- 如果你喜欢与专业领域相关的 YouTube 频道（[Grafana Labs 就有一个](https://www.youtube.com/@Grafana)），你可以在 home dashboard 上看到他们最新视频的更新，不错过任何消息。

说清楚一点：你不能在 Grafana 里观看视频。你只是盯着「发布了什么」。

背景介绍到此为止。下面是我的仪表盘长什么样，YouTube 更新在左上角的面板里：

%3Aquality(90)%2F&w=3840&q=75)

接下来我会带你一步步搭出这样一个面板。

## 你需要准备什么

- 一个可以安装插件的 Grafana 实例 —— 外加访问 [Article Panel](https://github.com/tskarhed/article-panel) 的权限
- 一位你最喜欢的 YouTuber
- 一杯茶
- 一个在你搞完之后跟你击掌的朋友

## 开始动手

如前所述，所有 YouTube 频道与播放列表都暴露 RSS feed。前期工作里最难的部分，是找到你想用的 channel ID 或 playlist ID。

feed URL 的格式是这样的：

<https://www.youtube.com/feeds/videos.xml?channel_id=CHANNEL_ID>

<https://www.youtube.com/feeds/videos.xml?playlist_id=PLAYLIST_ID>

以 Grafana 的 YouTube 频道为例，<https://www.youtube.com/feeds/videos.xml?channel_id=UCYCwgQAMm9sTJv0rgwQLCxw> 就是那个 feed。它的 channel ID 是 `UCYCwgQAMm9sTJv0rgwQLCxw`。

或者假设你是 YouTuber [The Primeagen](https://www.youtube.com/@ThePrimeagen) 的超级粉丝 —— 他是前 Netflix 员工，为各种编码相关的热门观点提供一站式内容。他有两个频道 —— [ThePrimeTimeagen](https://www.youtube.com/@ThePrimeTimeagen) 的内容也很棒。要找到相关的 account ID（对这个或其他任何账号都一样），你需要打开那个 YouTube 频道，然后释放你内心的黑客技能。在页面上点右键，然后在弹出的菜单里点 **View page source**。（当代码出现在你眼前时，想象你能感受到绿色字符缓缓落下，就像《黑客帝国》里 Neo 慢动作躲子弹那样。）

别费劲去从你看到的一堆标记里找含义。改用 Ctrl+F 搜索 `title="RSS"` 或 `channel_id`，你会找到带有 RSS feed URL 的 link 元素。它看起来大概是这样：

%3Aquality(90)%2F&w=3840&q=75)

`title=RSS` 旁边那个 `href` 里的 URL 就是 RSS feed。

要拿到播放列表的 RSS feed，做法稍有不同。打开你最喜欢的播放列表 —— 我的是 [Grafana 的 Demos & Tutorials](https://www.youtube.com/playlist?list=PLDGkOdUX1UjpDYrCX89-qzAUQR2y44eoi)。URL 长这样：

<https://www.youtube.com/playlist?list=PLDGkOdUX1UjpDYrCX89-qzAUQR2y44eoi>

播放列表就是 `list=` 后面那串，所以本例中是 `PLDGkOdUX1UjpDYrCX89-qzAUQR2y44eoi`。把上面 feed 格式里的 `PLAYLIST_ID` 换成你选中 URL 里的 ID，就会得到类似这样：

<https://www.youtube.com/feeds/videos.xml?playlist_id=PLDGkOdUX1UjpDYrCX89-qzAUQR2y44eoi>

## 把 feed 接进 Grafana

在 Grafana 里，你可以用 [Volkov Labs 的 RSS/Atom feed 数据源插件](https://grafana.com/grafana/plugins/volkovlabs-rss-datasource/?pg=how-to-monitor-your-favorite-youtube-channels-in-grafana&plcmt=in-text)来添加 RSS feed。安装好插件后，进入 **Data sources** 添加一个新数据源。类型选择 RSS/Atom，起一个合适的名字，把上一步找到的 feed URL 粘贴进去。

%3Aquality(90)%2F&w=3840&q=75)

然后保存并测试。

遗憾的是，你想订阅的每个频道都得单独建一个数据源。

## 添加多个 feed

假设你已经为最重要的创作者都添加了数据源。下面是我的：

%3Aquality(90)%2F&w=3840&q=75)

那么，怎么在仪表盘上给它们应有的位置？

RSS/Atom 插件的建议是用 Dynamic Text 面板插件来展示 RSS feed，但那意味着你要写 HTML 与 CSS。说实话，我不想那么做，原因有几点：

1. 看起来不值得花这个力气。
2. 很难在视觉上融进 Grafana。
3. CSS 还得做些响应式的工作，这就又回到了上面第 1 点。

默认的 News 面板在视觉上与 Grafana 很契合，但它不能配置数据源。所以我复制了 News 面板并使用了 panel data，给这个新面板取名叫 [Article panel](https://github.com/tskarhed/article-panel)。

要把这些 RSS feed 合并并在一处可视化，你必须使用内置的 `"-- Mixed --"` 数据源。它让每个查询都能单独指定数据源。

编辑面板时，对每个数据源依次做如下操作：

1. 点 **Add query**
2. 选择与你频道对应的数据源
3. Request 选择 **Items**
4. Filter by Date 填 **published**
5. 点 **Transformations**

   1. 添加 **Merge**
   2. 添加 **Sort by - published**，并勾选 **Reverse** 单选按钮

%3Aquality(90)%2F&w=3840&q=75)

现在，你会在单个面板里拿到所有正确的数据。

在 Article 面板的选项里，你可以从下拉菜单中选择以下字段：

%3Aquality(90)%2F&w=3840&q=75)

这张表可以作为配置面板选项的好参考：

|  |  |
| --- | --- |
| Panel option | Field name from RSS feed |
| Date field | published |
| Title field | title |
| Link field | link |
| Image URL field | media:group:media:thumbnail:url |
| Description field | media:group:media:description |

下面是在 Grafana 里编辑面板时更新的显示效果。多数据源的查询编辑器在底部。

%3Aquality(90)%2F&w=3840&q=75)

## 任务完成

现在你应该能在自己的仪表盘里拥有一个 YouTube 更新流了。希望你觉得它像我一样有用。我喜欢的一点是，我不再需要猜新视频什么时候发布，直接一眼就能看到。

另外，到这会儿你那杯茶应该已经喝完了 —— 如果你还记得需要一杯茶的话。而且你现在也有资格去找那位朋友击掌了。恭喜！

下图把这个方案的数据链路串起来：

```
  YouTube                           Grafana 实例
  ┌──────────────────────┐        ┌────────────────────────────────┐
  │  频道 / 播放列表        │        │  Data source ①  channel A      │
  │  ┌────────────────┐  │  RSS   │  Data source ②  channel B      │
  │  │ /feeds/videos  │──┼───────▶│  Data source ③  playlist C     │
  │  │  .xml          │  │  (无认证)│        │                       │
  │  │ ?channel_id=…  │  │        │        ▼                       │
  │  └────────────────┘  │        │  Panel: Article                │
  │  也支持 playlist_id=… │        │  data source = "-- Mixed --"   │
  └──────────────────────┘        │        │                       │
                                  │        ▼                       │
                                  │  Transformations               │
                                  │   ① Merge（合并所有 feed）      │
                                  │   ② Sort by - published        │
                                  │      + Reverse（最新在前）      │
                                  │        │                       │
                                  │        ▼                       │
                                  │  字段映射：                     │
                                  │   date        ← published      │
                                  │   title       ← title          │
                                  │   link        ← link           │
                                  │   image URL   ← media:group:   │
                                  │                 media:         │
                                  │                 thumbnail:url  │
                                  │   description ← media:group:   │
                                  │                 media:         │
                                  │                 description    │
                                  └────────────────────────────────┘
```

关键点在于 **N 个数据源 + 1 个 Mixed 面板 + 两步 Transformation**：数据源数量随频道线性增长，但面板始终只有一个。

> 💡 **译注**：几个要点。第一，**`"-- Mixed --"` 是 Grafana 的特殊数据源名**，前后那串 `--` 是它名字的一部分而不是 Markdown 分隔符，代码里写作 `"-- Mixed --"` 时需要带引号。它的作用是让同一个面板的多个 query 各自指向不同数据源 —— 这正是「多个 RSS 数据源合并到一个面板」的前提。第二，**为什么必须先 Merge 再 Sort**：`Merge` 把多个 query 的结果帧拼成一张宽表（按时间戳对齐），如果顺序反了，Sort 只作用在单个 query 的结果上，合并后顺序又会乱掉。第三，**`media:group:media:thumbnail:url` 里的冒号不是命名空间**，它是 YouTube 的 Media RSS 扩展（`media:` 前缀）里嵌套元素的扁平化路径写法 —— 看到一串冒号别以为是 YAML 或 Go 的包路径。第四，**RSS 方案的限制**：feed 里只有最近约 15 条视频，且不带观看数、点赞数这类统计（那需要走 YouTube Data API 并申请配额），所以这个方案适合「有没有新视频」，不适合「视频表现如何」。第五，**每个频道一个数据源**是 RSS/Atom 插件当前的设计限制（数据源里写死了 URL），换频道的代价就是新建一个数据源，而不是改个变量。

*想把你的 Grafana 故事与仪表盘分享给社区？给我们写封邮件：* *[stories@grafana.com](mailto:stories@grafana.com)**。*

---

## 总结

**关键结论**

- 关键点在于 N 个数据源 + 1 个 Mixed 面板 + 两步 Transformation：数据源数量随频道线性增长，但面板始终只有一个
- %3Aquality(90)%2F&w=3840&q=75)
- 它的 channel ID 是 UCYCwgQAMm9sTJv0rgwQLCxw

**行文脉络**

- 你需要准备什么
- 开始动手
- 把 feed 接进 Grafana
- 添加多个 feed
- 任务完成

*（本段由正文结构与核心要点自动整理。）*
