# Grafana 1.5.4 发布

> 原文标题：Grafana 1.5.4 released.
> 原文链接：https://grafana.com/blog/grafana-1-5-4-released/
> 发布日期：2014-05-14

---

## 核心要点

- v1.5.4 已可下载，内容是一批小功能与增强，完整 changelog 见下载页。
- 最值得记的一项改动是未保存变更追踪：未保存就切换 dashboard，或关闭标签页/窗口时，会弹出警告。
- 大功能的进度被拖慢了，原因不是技术：作者要准备 Monitorama PDX 演讲并在美国待一周，下周还有另一场会议演讲。
- 作者当时只有晚上和周末能投入 Grafana，6 月之后情况会变——从 7 月起他将全职做 Grafana 及相关工作。
- [play.grafana.org](https://play.grafana.org) 线上 playground 与 demo 站已经上线。

## 导读

这篇是 1.5.4 的发布公告，同时夹带了一段项目节奏说明。技术上只有一件事有实际价值：Grafana 开始跟踪「面板改过但没保存」这个状态，在切走或关页面时拦一下——在当年全靠手动点保存、又没有草稿机制的情况下，这是真实的丢工作量场景。另一半信息是关于人的：作者解释了为什么一堆 pull request 卡着没人 review，以及 7 月转全职这个转折点。读完你能判断 1.5.4 要不要升，也能理解 2014 年年中 Grafana 的开发节奏为何偏慢。

---

今天发新版本！v1.5.4 现在可以[下载](/get?pg=grafana-1-5-4-released&plcmt=in-text)。

一些小功能与增强。完整 changelog 见下载页。

比较值得一提的改动是未保存变更追踪。现在如果你改了 dashboard 却没保存就切到别的 dashboard，或者关闭标签页/窗口，都会收到警告。

> 💡 **译注**：Grafana 的 dashboard 编辑长期是「改在内存里、点一次保存才落盘」的模式，没有自动保存也没有草稿。一次误点侧边栏里的另一个 dashboard，前面十几分钟的图表调整就全没了，而且没有任何提示。未保存变更追踪的实现方式是监听编辑状态并在离开时挂 `beforeunload`，看似小事，但它是 Grafana 后来「保存/放弃/复制」三选一对话框的雏形。

大功能与改进的进度一直很慢。有一批 pull request 在等待 review。主要原因是准备 Monitorama PDX 的会议演讲，以及在美国的那一周。下周我在另一个会议上还有一场演讲，同样会挤占 Grafana 的时间。目前我只有晚上和周末能花在 Grafana 上。

6 月之后这一切都会变。从 7 月起，我会全职做 Grafana 以及 Grafana 相关的事情。

如果你还没注意到——现在有了一个[线上 playground 与 demo 站点](https://play.grafana.org)。

---

{{< figure src="/images/posts/grafana/003-grafana-1-5-4-released/01-unsaved-changes.svg" caption="未保存改动的两种离开路径：关闭页面或切换 dashboard 时，1.5.4 先把改动记下来再决定是否提示。" >}}

## 总结

- **升级理由只有一条**：未保存变更警告能救回误切页面丢掉的编辑，其余都是小修补，可以跟着升但不必着急。
- **公告里的「进度慢」是可信的自我说明**：一批 PR 卡在 review，原因是作者只有业余时间，而不是方向摇摆。
- **7 月是分水岭**：转全职意味着后续版本的节奏和功能密度会明显不同，读 2014 年下半年的发布说明时可对照这条时间线。
- **playground 值得记一笔**：这是 Grafana 第一个官方在线试用环境，此前想试功能只能自己搭 Graphite 或 InfluxDB。
- 一句话：1.5.4 是一次小步发布，但它标记了 Grafana 从「业余项目」走向「全职产品」的前夜。
