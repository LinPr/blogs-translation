# Plexporters，Energize：我们如何用 Grafana 监控 Plex

> 原文标题：Plexporters, Energize: How we monitor Plex with Grafana
> 原文链接：https://grafana.com/blog/plexporters-energize-how-we-monitor-plex-with-grafana/
> 发布日期：2023-04-29

---


## 核心要点

- 基于媒体转码、或客户端以默认 720p 串流等指标触发告警
- 所以当 12 月的黑客松到来时，我们内部 homelab Slack 频道里的一些人决定看看能否从自己的 Plex Media Server 中提取指标
- 例如，给定一个体积较大的 H.265 MKV 文件，Plex 可以实时把它转码成 4Mbps 的 H.264 MP4，让通过蜂窝网络串流的设备原生播放
- 在上图中，我们能看到有非零量的 4K 内容正在被转码
- 因为我们的播放计数指标是从值 1 开始的（用户播放时就设为 1），从技术上讲并不存在「增长」

## 导读

作为一名 Grafanista，你总会找到值得可视化的东西——数据库、微服务、[经典电子游戏](https://grafana.com/blog/2022/03/31/can-grafana-run-doom/?pg=blog&plcmt=body-txt)等等。这属于我们[「大帐篷」理念](https://grafana.com/blog/2022/04/04/welcome-to-grafanas-big-tent-a-podcast-about-people-community-tech-and-tools-around-observability/?pg=blog&plcmt=body-txt)的一部分。所以当 12 月的黑客松到来时，我们内部 homelab Slack 频道里的一些人决定看看能否从自己的 [Plex Media Server](https://www.plex.tv/your-media/) 中提取指标。（全文分 3 个小节展开。）

---

我们都在运行与朋友和家人共享的服务器，也很好奇能否找到更好的方式去弄明白：

- 哪些内容热门、哪些内容无人问津，可以考虑删除
- 观看高峰时段是什么时候，以便尽量减少中断
- 我们是否在不压榨硬件的前提下获得了最佳体验

起初，我们考察了 [Tautulli](https://tautulli.com/)，很多 Plex 管理员对它并不陌生。这是一个强大的工具，能帮助监控服务器、记录各类统计——以及更多、更多功能。事实上，它的功能集可能有点让人应接不暇。

我们想要一种简单的方式把指标送进 Prometheus，同时还要有能组合成仪表盘的构建块，但看过的方案似乎都无法满足需求。算下来，这看起来就是个值得做的项目！

接下来是最困难的部分：[给它起名字](https://xkcd.com/910/)。经过反复斟酌——差点错过截止时间——隆重介绍 The Plexporters！

## 它像 Tautulli，但是为 Grafana 而生

由于黑客松项目只有一周时间，我们决定尝试复刻 Tautulli 的图表——它们把播放行为拆解为多个有用的维度。我们想回答的问题包括：

- **在我们开放访问权限的朋友中，哪些内容受欢迎？** 这有助于识别可以[优化](https://support.plex.tv/articles/213095317-creating-optimized-versions/)以获得更好串流体验的内容。
- **使用了哪些客户端平台？** 有些客户端在直接播放（direct play）内容方面表现更好。
- **谁在最多地使用我们的服务器？** 我们主要在服务本地流量，还是远程串流可能正在挤占上行带宽？

我们首先要做的是设计想要导出的指标。

对于播放指标，Tautulli 同时展示播放时长与播放次数。我们通过导出 `play_seconds_total` 与 `plays_total` 两个指标来表达这一点。给指标附加标签后，就可以按任何想要的方式可视化播放情况！

接下来我们需要接入 Plex 的 websocket，以「观察」服务器上发生的事情。Plex 自己的仪表盘正是用同一机制向客户端推送实时通知。某些事件需要从服务器再拉取更多数据才能填充所有标签；另一些则需要在 exporter 内部做聚合，才能形成围绕播放会话的完整指标。

最后，我们可以把这些拼成一个仪表盘。信不信由你，下面这些图表全都由同一个指标生成！

下图示意 Plex 指标从产生到可视化的路径：

```
   Plex Media Server        plex-exporter              Prometheus        Grafana
  ┌────────────────┐      ┌──────────────────┐      ┌───────────┐    ┌─────────┐
  │ websocket 事件 │─────▶│ 解析事件          │      │           │    │         │
  │ 播放 / 暂停 /  │      │ + 补充会话标签    │─────▶│ TSDB      │───▶│ 仪表盘  │
  │ 停止           │      │ + 聚合为指标      │ /metrics│          │    │ 图表    │
  └────────────────┘      │ play_seconds_total│ scrape └───────────┘    └─────────┘
                          │ plays_total       │
                          └──────────────────┘
```

exporter 主动监听 Plex 的事件流，在 scrape 时动态暴露指标，因此不会留下大量过期序列。

### 按时长排序的片名

在这里，我们能看到某个时间窗口内最受欢迎的内容。对 `play_seconds_total` 求和并按片名分组，就得到了基础图表。得益于随指标导出的标签，我们还能显示出内容到底是剧集还是电影。

有一处对 Plex 范式的偏离对我们很有帮助：我们把媒体类型层级从「父级 / 祖父级」反转为「子级 / 孙级」。在前者中，叶子节点才是要展示的对象，但我们希望根节点成为主要数据点——我们更关心播放的是哪部剧，而不是某一季或某一集。这些细节仍然存在于导出的标签里，但这一改动让渲染这类图表变得简单得多。

### 按时长排序的平台

这个仪表盘帮助回答「人们在用什么设备？」这个问题。它建立在与片名排行图完全相同的指标之上——`play_seconds_total`！通过按 `device_type` 分组，它能回答一个截然不同的问题。如果有人想进一步深挖具体的设备型号，那也作为标签暴露出来了。

### 按源分辨率统计的时长

Plex 的魔力之一，是让你只存一份媒体文件，就能在多种设备上用其原生支持的编解码器播放，同时只占用相对较少的带宽。例如，给定一个体积较大的 H.265 MKV 文件，Plex 可以实时把它转码成 4Mbps 的 H.264 MP4，让通过蜂窝网络串流的设备原生播放。

这很不错，但「能这么做」不代表「应该这么做」。如果你的服务器能用上硬件加速转码，那可能问题不大。然而，CPU 转码很容易让哪怕是最强壮的服务器也跪下来。在上图中，我们能看到有非零量的 4K 内容正在被转码。由于体积与编解码的原因，即使有硬件加速，这也会限制服务器服务其他客户端的能力。

## 挑战

在设计指标、构建仪表盘的过程中，我们意识到媒体服务器的运作方式与 Web 服务器等其他类型的服务器不同。它们的内容与使用模式天然容易产生高基数与大量一次性事件，必须从一开始就把这些因素考虑进去。

### 基数

导出指标时，[基数](https://grafana.com/blog/2022/02/15/what-are-cardinality-spikes-and-why-do-they-matter/?pg=blog&plcmt=body-txt)是一个重要考量。一个拥有大量内容与用户的媒体服务器包含许多高基数值，比如用户名、电影名、剧集编号。如果把这些值当作指标标签，除非妥善管理，否则活动序列数会变得非常高。

> 💡 **译注**：Cardinality（基数）指标签组合的数量。每个唯一标签组合都会在 TSDB 中生成一条独立时间线（active series），基数越高，内存与索引开销越大。这就是为什么用户名、片名这类几乎唯一的取值不适合直接做标签。

通常，应用有了指标就会在其整个生命周期内持续导出。这对 Web 服务器上持续发生的 HTTP 错误计数很有效，但 Plex 服务器上媒体的使用模式不一样。媒体通常是被零散消费的：热门新片上线初期会被频繁观看，之后越来越冷。这意味着播放一次视频可能无意中留下一条指标，即使再也没人播放，它也会持续存在数周甚至数月。为避免这种情况，我们使用 [Prometheus Go Client 库](https://github.com/prometheus/client_golang)导出一组动态指标，在条目变陈旧时自动移除。这样活动序列数保持在较低水平，既提升性能也降低成本。

进一步说，我们来对比两种做法。用标准的 `promauto` 方式，可以创建并填充一个带片名与剧集编号两个标签的简单播放计数器：

```
   // 启动时
   metricPlayCount = promauto.NewCounterVec(prometheus.CounterOpts{
       Name: "play_count",
   }, []string{"title", "episode"})

   // 收到播放事件时
   metricPlayCount.WithLabelValues(title, episode).Inc()
```

如果我们播放了三个视频，应用导出的指标会是这样：

```
play_count{title="video1",episode="1"} 1
play_count{title="video2",episode="2"} 1
play_count{title="video3",episode="3"} 1
```

隐患就在这里。即使这些视频再也没人播放，这些指标也会一直导出到应用重启为止，占用指标数据库空间、浪费资源。如果我们再把真正想要的标签都加上——类型、用户名、码率、分辨率等等——就会发生基数爆炸和指标陈旧问题。

因此我们改用了一种动态导出、允许在数据陈旧时裁剪的方案。做法是先创建一个指标描述符，然后在 scrape 过程中用它即时导出。这些能力在 Prometheus Go client 库中都已提供。

```
   // 启动时
   metricPlayCountDesc = prometheus.NewDesc(
       "play_count",
       "Total play counts",
       []string{"title", "episode", ...  },
       nil,
   )

   server := NewServer(...)
   metrics.Register(server)

   // 在 /metrics 端点被 scrape 时自动调用
   func (s *Server) Collect(ch chan<- prometheus.Metric) {
    for _, session := range activeSessions {

          // 为每个活动会话导出一条播放计数
          ch <- prometheus.MustNewConstMetric(
              metricPlayCountDesc,
              prometheus.CounterValue,
              value,
              session.title, session.episode, ...
              )
       }
   }
```

如果我们播放了三个视频，应用会像之前那样导出指标：

```
play_count{title="video1",episode="1"...} 1
play_count{title="video2",episode="2"...} 1
play_count{title="video3",episode="3"...} 1
```

但过一段时间会话不再活跃后，这些指标就不再导出了，下游系统因此很开心。

```
 // 稍后：video1、2、3 的指标不再导出
play_count{title="video4",episode="4"...} 1
```

### 聚合稀疏事件

如上一节所述，媒体消费的指标不遵循 API 服务器等系统的模式，它们往往度量的是零散且独一无二的事件。这在编写 PromQL 做聚合时会带来一个小陷阱。

假设我们要计算每个用户的总播放次数。直觉会让我们写成：

```promql
sum(increase(play_count[$__rate_interval])) by (user)
```

然而它不会按你预期的方式工作，而是返回全零。因为我们的播放计数指标是从值 1 开始的（用户播放时就设为 1），从技术上讲并不存在「增长」。这些指标以值 1 被创建，然后一直停在那里。要绕过这个问题，只需在结果上加 1。

```promql
sum(increase(play_count[$__rate_interval])+1) by (user)
```

## 下一步

在这次黑客松期间，我们成功构建了可用于监控媒体服务器的东西，但还有很大成长空间。以下是我们期待加入的部分改动：

- 自动化的 Plex 登录与服务器发现。
- 基于媒体转码、或客户端以默认 720p 串流等指标触发告警。
- 兼容其他媒体服务器，如 [Jellyfin](https://jellyfin.org/) 或 [Emby](https://emby.media/)。
- 独立的二进制发布与 ARM 兼容构建。
- 更多仪表盘组件。

这个 Prometheus Plex exporter 项目已经[开源](https://github.com/jsclayton/prometheus-plex-exporter)，社区可以参与改进、贴合自身需求。我们在这个 homelab 项目上合作得很愉快，也期待看到其他人如何贡献、继续扩展它的能力。

---

## 总结

**关键结论**

- 基于媒体转码、或客户端以默认 720p 串流等指标触发告警
- 所以当 12 月的黑客松到来时，我们内部 homelab Slack 频道里的一些人决定看看能否从自己的 Plex Media Server 中提取指标
- 例如，给定一个体积较大的 H.265 MKV 文件，Plex 可以实时把它转码成 4Mbps 的 H.264 MP4，让通过蜂窝网络串流的设备原生播放

**行文脉络**

- 它像 Tautulli，但是为 Grafana 而生
- 挑战
- 下一步

*（本段由正文结构与核心要点自动整理。）*
