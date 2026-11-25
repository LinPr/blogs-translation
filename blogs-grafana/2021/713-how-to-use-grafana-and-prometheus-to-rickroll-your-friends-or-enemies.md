# 用 Grafana 和 Prometheus 给朋友（或仇人）来一发 Rickroll

> 原文标题：How to use Grafana and Prometheus to Rickroll your friends (or enemies)
> 原文链接：https://grafana.com/blog/how-to-use-grafana-and-prometheus-to-rickroll-your-friends-or-enemies/
> 发布日期：2021-07-31

---

## 核心要点

- 把「样本值」当像素的 y 坐标、时间戳当 x 坐标、样本是否存在当颜色，就能把一张图塞进 Prometheus——用 promtool 回填，视频就是按帧连续排列的 film strip。
- Prometheus UI 只能画黑白，Grafana 的 overrides 可以按标签值上色，于是每个像素亮度被写成一个 `color="0"`～`color="255"` 的标签。
- 全彩走不通是因为 override 数量是乘法：三通道各 256 级需要 16,777,216 条 override；作者改用三个灰度面板并排，让眼睛做混色，只需 768 条。
- 播放靠 grafana-image-renderer 逐个时间窗口 curl 截图，再用 ffmpeg 拼成视频；作者写了 Go 客户端以并发利用集群渲染模式。
- 这条路的成本很高：2 小时 24 FPS 的视频约 175,000 帧，压缩后占 30GB Prometheus 指标，用集群并发 25 渲染了 3 天。

## 导读

这是一篇玩票性质的技术实验，回答的是一个看似荒谬的问题：能不能把视频「存进」Prometheus 再在 Grafana 里放出来？答案是能，而且路径相当清晰——把图像编码成时间序列、用 promtool 回填、再靠 Grafana 按帧截图。读完你能拿到的不是一套生产方案，而是三样东西：一个理解 Prometheus 数据模型（时间戳 + 值 + 标签）的极端视角、一个关于「基数为什么是乘法关系」的具象例子，以及一条用 grafana-image-renderer 做批量出图的可行链路。

---

*Jacob Colvin 是 84.51° 的站点可靠性工程师；84.51° 是一家零售数据科学、洞察与媒体公司。业余时间他喜欢折腾开源和他的 homelab。*

一段时间以来，用创意十足、出人意料的方式播放视频已经成了一种潮流。举几个例子：你能找到把 [Bad Apple](https://youtu.be/FtutLA63Cp8) 通过 [Desmos](https://youtu.be/MVrNn5TuMkY) 一直到[任务管理器](https://youtu.be/sBeI30ccb6g)播放的现成方案。

与此同时，也有一些把图像存进 Prometheus 的项目。我最早是从 [Giedrius 那篇「用 Prometheus 存 ASCII 画」的博客](https://giedrius.blog/2019/09/21/is-it-a-good-idea-to-use-prometheus-for-storing-ascii-paintings/) 接触到这个思路的。后来，[Atibhi Agrawal](https://asquare14.github.io) 给 [promtool 引入了回填 Prometheus 指标的能力](https://github.com/prometheus/prometheus/blob/v2.24.0/docs/storage.md#backfilling-from-openmetrics-format)，让这类项目快得多、也容易得多。再后来，[Łukasz Mierzwa](https://github.com/prymitive) 实现了深色模式，让 Prometheus UI 又多了一种显示选项。

所有这些都意味着——你猜对了——现在是搞点可观测性影音恶作剧的完美时机。

下面你会看到如何用 Grafana 和 Prometheus 做出经典的 Rickroll meme：一个看似无辜的链接，点开却是 Rick Astley 八十年代金曲「Never Gonna Give You Up」的 MV。

## 用 Prometheus 播放视频

要用 Prometheus 播放视频，第一步得先在 Prometheus UI 里显示一张图。做法是：把样本值当成某个像素的 y 坐标，把时间戳当成 x 坐标，把「样本存在与否」当成它的颜色。然后给每个样本一个等于其 y 坐标／值的标签，这样每个值就成了一个独立的维度。比如我们可以手写出 😑：

![把表情符号手写成 Prometheus 时间序列：每个 y 坐标是一条独立序列](https://a-us.storyblok.com/f/1022730/7f3f90528c/prometheus_face_arrow.png)

接下来只需要从图像文件自动生成这些指标，并通过 promtool 回填。我们可以用 Go 的 `image/png` 包，其[文档](https://golang.org/pkg/image/png/#Decode)里就有如何读取每个像素亮度的例子。如果亮度高于 50%，我们就写一条样本；如果低于，就什么都不写。坐标也很直接，只需要把 y 轴翻转一下，因为 png 的左上角是 (0,0)，而我们的原点是左下角。我们还可以预先确定 x 轴上样本之间的间距（尽管一切都是回填的，我仍然管它叫「scrape interval」），然后把 x 坐标乘以这个时间间隔。

![从像素到指标：按亮度阈值决定是否为该像素写一条样本](https://a-us.storyblok.com/f/1022730/5759ab7d9d/prometheus_paint_to_metrics.png)

视频的话，我们只需要对视频里的每一帧连续做这件事。我们可以假设所有图像分辨率相同，这样计算每一帧的起止时间就很简单。本质上，我们是在 Prometheus 里做了一条胶片（film strip）。

![胶片模型：每帧占据一段固定长度的时间窗口，帧与帧之间留有空隙](https://a-us.storyblok.com/f/1022730/86c232ee60/prometheus_film_strip.png)

现在，如果把图表的位置调到正好看到某一帧，那么时间往后移会让我们落在两帧之间，再移一次就落到下一帧。要跳过这些中间态的半帧，可以快速点两次，也可以直接改浏览器里的 [calcShiftRange 函数](https://github.com/prometheus/prometheus/blob/167dfa19afa3c151b9f35991406877dd98507fa9/web/ui/react-app/src/pages/graph/TimeInput.tsx#L42)，让它不要把这个范围除以 2。我们可以录下自己以固定间隔翻帧的过程（之后大概还要把视频加速），也可以在指标加载完成后截图，再用 ffmpeg 把截图转成视频。

下图是整条链路：

{{< figure src="/images/posts/grafana/713-how-to-use-grafana-and-prometheus-to-rickroll-your-friends-or-enemies/01-pipeline.svg" caption="视频帧先被 Go 程序压成 OpenMetrics 文本，由 promtool 回填进 TSDB，再由 grafana-image-renderer 针对每个帧窗口取一次截图。" >}}

## 搬到 Grafana

在 Prometheus UI 里放视频固然很酷，但这个图表的设计本身就是极简的。如果我们想显示某种用黑白——或者说，只用黑白能勉强看懂之外的东西呢？Grafana 非常适合这个任务，因为它的 overrides 允许我们为某个特定指标指定颜色。所以，要让这个方案跑起来，我们只需给指标再加一个标签来定义像素有多亮。比如 `color="0"` 表示黑，`color="255"` 表示白。

然后，为每一种可能的 color 值加一条 override。比如匹配 0 就把颜色设为 rgb(0,0,0)。我在 Grafana UI 里花了大概 2 小时逐条添加 override……逗你的。幸运的是 Grafana 维护了一个 Jsonnet 库 [Grafonnet](https://github.com/grafana/grafonnet-lib)，让创建这个 dashboard 变得轻而易举。我的全部代码都在[这里](https://github.com/MacroPower/prometheus_video_renderer/tree/main/grafana)。

现在，我们用额外的标签再回填一次 Prometheus，然后加载我们[生成的 dashboard](https://xkcd.com/1798/)。

![灰度视频已经在 Grafana 面板里跑起来了](https://a-us.storyblok.com/f/1022730/d2eedcc01c/grafana_xkcd_grayscale.png)

然而，这里的数据比之前多得多。除非你能接受低于 0.1 FPS 的播放速度，否则反复点前进按钮已经不现实了。这时我转向了 [grafana-image-renderer](https://github.com/grafana/grafana-image-renderer)：它让我们可以 curl Grafana，拿到在特定起止时间戳下相当于 dashboard 截图的结果。我们可以用正确的时间发起几千次请求，再用 ffmpeg 把结果转成视频。最终我写了一个小的 Go 程序来辅助这件事，代码在[这里](https://github.com/MacroPower/grafana-image-renderer-sdk-go)。用 Go 还能让我们方便地利用 grafana-image-renderer 的集群渲染模式，并发请求多张图像。

## 上点颜色

> 我猜下一步是设法把 UI 里用的颜色和视频里的颜色映射起来，这样就不只能做黑白视频了 —— @stag1e on Twitter

扩展到全彩应该很简单，对吧？我们只要给红、绿、蓝各来一个标签，或者用一个标签存像素的十六进制色值就行。

然而，这种做法暴露了一个经典问题。单通道从黑到白，256 个可能亮度级别对应 256 条 override。但只要再加一个通道，可能的组合就变成乘法关系。两个通道（比如红和绿）各 256 级，就需要 65,536 条 override。加上第三个通道实现完整 RGB，就需要 16,777,216 条 override。这个量级的指标基数在我这台 Prometheus 实例上可能勉强扛得住，但我对 Chrome 没这么高的期待，而且想象一下到处复制上亿行的 dashboard 也实在没什么吸引力。

这时我想到了另一个方案，它能给出完整 RGB 色彩，而且更重要的是，我觉得那会很酷。

答案是……套娃（screen-ception）。基本上，你所用设备上的像素非常小。把它们放大很多，颜色的混色错觉依然成立。

这里我们有三个独立的通道：

![三个独立通道分在三个高度上：r、g、b 各占一条序列](https://a-us.storyblok.com/f/1022730/d44da8628a/grafana_rgb_1.png)

![把三条通道压到同一高度后，肉眼看到的就近似白色](https://a-us.storyblok.com/f/1022730/e358077ead/grafana_rgb_2.png)

把它们的图叠起来，在我看来就很像白色了！

这样做的结果，本质上就是把之前三个灰度面板并排跑起来。因为所有繁重的乘法运算都由你的眼球完成了，我们每个通道只需要 256 条 override，合计 768 条。于是我们就可以模拟任意多的颜色，彻底摆脱基数爆炸。我们可以复用之前的 Jsonnet，只要生成新的 overrides 和 targets 传给同一个 dashboard 就行。

可能性从此无穷无量。（记得全屏 4K 观看以获得最佳体验。）

下图对比了两条路线在 override 数量上的差别：

{{< figure src="/images/posts/grafana/713-how-to-use-grafana-and-prometheus-to-rickroll-your-friends-or-enemies/02-rgb-compare.svg" caption="单标签存色值时 override 数量随通道数呈乘法增长，拆成三个灰度面板则退化为加法增长，混色交给肉眼完成。" >}}

## 音频

> 下一步是声音吗？—— bbrazil on Reddit

整个项目的最后一步，是为音频找到某种可行的方案。我们没法直接在 Grafana 里播放，除非专门写个插件，而我希望自己的 Grafana 实例尽量保持原样。不过，写一个简单的客户端直接从 Prometheus 读数据并播放是可行的。

仔细想想，Prometheus 其实相当适合存音频。每个音频通道就是一条波形，而波形不过是一串数字。我用 [go-wav](https://github.com/youpy/go-wav) 包把 wav 文件读成一个整数切片，然后把它们连同相关元数据（比如采样率）作为标签一起回填。

任何时候想播放文件，我们都可以用 Prometheus 的 [client_golang](https://github.com/prometheus/client_golang) 按顺序拉回小段数据，用同一个 go-wav 包把时间序列转回 wav，再用 [beep](https://github.com/faiface/beep) 把声音从扬声器播出去。

虽然音频实际上不是通过 Grafana 播放的，但我们仍然可以通过把音频和视频样本完美对齐来获得可视化。这会导致音质相对较差，因为频率实际上被每帧的水平分辨率限制住了。技术上我们可以提高分辨率，或者给视频和音频用不同的 scrape interval，但我不想增加这种复杂度。况且，这样反而让整件事更可信一点！

## 回到原点：Prometheus Dev Summit 录制版

这些努力的集大成之作，就是做出了这个 [Prometheus Dev Summit 视频](https://youtu.be/i0JXjPiJ_So)。这个视频长逾 2 小时、24 FPS，也就是说大约 175,000 帧，相当于压缩后 30GB 的 Prometheus 指标。整个视频用 grafana-image-renderer 集群渲染，最大并发设为 25，花了 3 天才渲染完。

## 结语

这一切之所以可能，是因为许多人做出了大量贡献。如果你就是其中之一，谢谢你。如果没有 2021 年才刚刚引入的那些特性，这个项目大概根本做不成。

最后，如果你想自己试试看，我所有的代码和文档都在[这里](https://github.com/MacroPower/prometheus_video_renderer)。

> 💡 **译注**：这个项目看起来是恶作剧，但它精确踩在 Prometheus 数据模型的三个约束上，所以值得当成一次压力测试来读。第一，Prometheus 只存「时间戳 + float64 值 + 标签集」，图片的二维信息必须自己拆成「标签（y）+ 时间（x）」两个维度，这也解释了为什么横向分辨率被时间轴长度换掉了。第二，序列的代价是**标签组合数**而不是样本数：每个 y 坐标是一条独立序列，768 个亮度标签意味着 768 条序列同时在增长，这正是它在真实环境里会撑爆 TSDB 的原因。第三，Grafana 的 override 是 dashboard JSON 里的静态条目，不是运行时求值，所以「16,777,216 条 override」不只是内存问题，而是浏览器要先解析完这个 JSON 才能画出第一个像素——这就是为什么作者的解法是「减少 override 数量」而不是「升级机器」。

---

## 总结

- **数据模型决定编码方式**：Prometheus 只有「时间序列 + 标签」，因此图像必须拆成 y 坐标做标签、时间轴做 x 坐标，视频则是把帧按时间排成胶片。
- **基数问题是乘法，不是加法**：单通道 256 条 override 尚可忍受，三通道就是 16,777,216 条；作者用三个并排灰度面板把乘法降回加法，代价是分辨率与色准。
- **批量出图靠 grafana-image-renderer**：用带起止时间的 HTTP 请求逐帧取图，再交给 ffmpeg 编码；Go 客户端可用于并发和集群模式。
- **成本要提前算**：175,000 帧 ≈ 30GB 压缩后指标、并发 25 渲染 3 天——这类实验在 homelab 里可行，在生产 Prometheus 上则不可接受。
- **别把它当教程，把它当边界演示**：它展示的是 Prometheus 能承受什么，而不是它该被用来做什么。
