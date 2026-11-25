# Pro Tips：用 Prometheus 与 Grafana 监控用电量

> 原文标题：Pro Tips: Using Prometheus and Grafana for Monitoring Power Usage
> 原文链接：https://grafana.com/blog/pro-tips-using-prometheus-and-grafana-for-monitoring-power-usage/
> 发布日期：2018-11-02
> 原文作者：Erwin de Keijzer（Snow）

---

## 核心要点

- 荷兰咨询公司 Snow 的 Linux 工程师 Erwin de Keijzer 在 GrafanaCon EU 上讲了怎么用 Raspberry Pi Zero + USB2 P1 线从荷兰智能电表读出全部读数，再到 Prometheus、Grafana 出图。
- 目标很朴素：洗衣机剩余时间永远不准（本该结束 2 分钟后回去还剩 15 分钟，拖到近半小时），于是想从功率曲线上判断机器是否洗完。
- 结论是**失败**的——功率曲线不是线性的，没有清晰的「结束」断崖，也就没法靠它做完成通知。
- 意外收获有两个：把电表读数与实时电流做 `derivative` 对比，两者能对上，差异来自电表每 20 秒才上报一次；夜间每 60–90 分钟一次的功率尖峰被定位到冰箱。
- 用 Go 写的 [prometheus-p1-exporter](https://github.com/gnur/prometheus-p1-exporter)（基于 `promhttp`）把 P1 口数据转成指标，Grafana 前挂 Caddy 提供带 TLS 的私有访问入口。

## 导读

这是 GrafanaCon EU 一场演讲的文字版记录，讲一个工程师把家里的智能电表接进 Prometheus 和 Grafana 的全过程，以及他为什么最终没达到目的。真正有价值的地方不在于「我又搭了一套监控」，而在于它把一个常被忽略的前提摊开了：功率曲线能不能当作状态信号，取决于负载本身有没有清晰的阶段边界，而家用电器恰好没有。你会看到一条完整的采集链路是怎么从电表的 P1 口一路搭到浏览器里的，也会看到 `derivative` 这类 PromQL 变换在「两条数据源互相印证」时的用法。读完你对自己家里那点数据该怎么采、能得出什么结论，会有一个更清醒的判断。

---

当然，全世界有成千上万的技术人员在用 [Prometheus](/oss/prometheus/?pg=pro-tips-using-prometheus-and-grafana-for-monitoring-power-usage&plcmt=in-text) 和 Grafana 监控他们的业务系统。但把这些技术用在家里呢？

Erwin de Keijzer 是荷兰咨询公司 [Snow](https://snow.nl/) 的 Linux 工程师，他在 [GrafanaCon EU 上讲了一场](https://www.youtube.com/watch?v=wtna51BLYMc)，内容是：他如何用 Prometheus 和 Grafana 监控……自家洗衣机的用电量。他打趣说：「比起 GrafanaCon 上前面那些演讲，这个的规模小了点。」

下图是他搭出来的采集链路：

{{< figure src="/images/posts/grafana/127-pro-tips-using-prometheus-and-grafana-for-monitoring-power-usage/01-flow.svg" caption="智能电表经 P1 口把读数交给 Raspberry Pi 上的 exporter，Prometheus 抓取这些指标，Grafana 负责查询作图；Caddy 只是给这套私有面板套一层带 TLS 的入口。" >}}

#### 甩干环节

Erwin 遇到的问题，很多人听着都耳熟：他洗衣机的倒计时根本不准。「本该结束两分钟后我回去看，还剩 15 分钟，」他说。「再过 10 分钟回去，还剩 10 分钟……最后比它该完成的时间晚了快半小时。」

那一个工程师能怎么办？「我想过在里面装个摄像头，或者干脆买台带 API 的新洗衣机，」他说。「但我又是个抠门的人，所以想用手头现成的东西搞定。于是我想，不如先监控一下我的用电量，看看能不能从出来的图里判断洗衣机洗完了没有。」

Erwin 住在荷兰，他把 Raspberry Pi Zero 通过一根 USB2 P1 线接到智能电表上，这样电表采集的所有数据都能落到树莓派里。他用 Go 写了一个 [exporter](https://github.com/gnur/prometheus-p1-exporter)，基于 [promhttp 库](https://github.com/prometheus/client_golang)，从 P1 口取数据、存下来，并把指标暴露出去供 Prometheus 抓取。

在[演讲](https://www.grafanacon.org/2018/presentations/Erwin_de_Keijzer.pdf)里，Erwin 展示了他智能电表的图。「你能看到一些尖峰，我这里用了 4 千瓦。这大概是因为（洗衣机）启动时要 3 千瓦，」他说。「还有些别的东西在跑，我不太确定是什么。所以我把 Prometheus 装在另一台闲置的 [Intel NUC](https://www.intel.com/content/www/us/en/products/boards-kits/nuc.html) 上。这样采集有了，但 Prometheus 自带的图存不下来，于是 Grafana 登场了。」下图是 Prometheus 默认图，显示了 4kW 的峰值。

#### Grafana 登场

用 Grafana，Erwin 做了几张图来对比燃气用量和气温。「我感兴趣的是，外面很冷的时候我会不会用更多燃气，」他说。（结论是：没有相关性。）「我还想要一个能查看自己用 Grafana 做的那些图的办法，于是 [Caddy](https://caddyserver.com/) 也来了。」Caddy 是一个开源项目，能提供一个带 TLS 加密的 Web 服务器。

那么这些图能告诉他洗衣机洗完了吗？「图不是线性的，」他说，带着点失望。「没有明确的截止点能说明它洗完了。所以我基本上在『洗衣机洗完后通知我』这件事上失败了。」

话虽如此，他确实得到了两张关于用电量的有意思的图，也从中读出了一些洞察。

#### 你家冰箱在跑吗？

第一张图显示了实时电流和电表上报值。「用 Prometheus 可以对图做导数（derivative），所以这张图是电表上报值和实时电流的对比，你能看到它们是对得上的，」他说。「两者之间有很小的差异，这也说得通，因为智能电表每 20 秒才上报一次数值。」

实时电流与电表上报值对比

有趣的是，这张图显示夜里每隔 60–90 分钟就有一些尖峰。夜里是什么在耗电？他的冰箱。「有一次我夜里醒着，听到它启动了，」Erwin 说。「我就想，『哦，拿手机看下图吧。』」

第二张值得一提的图是谷电与峰电的测量。「我发现我有两块表，而且周末全是谷电，」他说。「我还注意到圣诞节是谷电，看起来 1 月 1 日也是谷电。所以我现在知道了什么时候省钱、什么时候不省。」

峰电与谷电用量

尽管他还是得亲自起来跑去洗衣房看洗衣机有没有洗完，Erwin 现在至少有了一个安全、私有的 Web 界面来查看自己的用电量。如果你也想搭一套自己的用电监控，可以在 [Twitter](https://twitter.com/erwindekeijzer) 和 [Github](https://github.com/gnur) 上找到他。

> 💡 **译注**：这场演讲最实用的一个细节是「电表每 20 秒上报一次」对结论的影响。智能电表走的是低速串行协议，读数本身就是离散快照，所以拿它做「瞬时功率」时会出现锯齿；Erwin 用 `derivative()` 把累计电量换算成瞬时功率再跟电流对比，两条曲线对得上但存在小幅偏差，这个偏差正是采样周期造成的，而不是测量错误。类似的判断在做任何监控时都成立：先把采集周期算清楚，再决定能从中推出什么结论——采样间隔比你要观测的现象还粗时，再漂亮的图也只会给出伪结论。

#### 视频：用 Prometheus 与 Grafana 监控用电量

## 总结

- 采集链路可以很土：电表 P1 口 → Raspberry Pi → Go exporter → Prometheus → Grafana，每一环都是现成的东西，缺的只是把它们接起来的那点代码。
- 「能不能从指标里推出状态」这个假设要先验证再投入。洗衣机功率曲线没有清晰边界，所以基于它的完成通知注定失败——这不是 Grafana 的问题，是负载本身不提供这个信号。
- 反过来，图仍然能回答别的问题：把电表累计读数与实时电流做 `derivative` 对比，两条独立来源互相印证，差异量还能倒推出采样周期。
- 两台设备的分工值得抄：采集侧放在树莓派这类常开低功耗设备上，Prometheus 和 Grafana 放在另一台机器上，避免采集与存储互相争资源。
- 把 Grafana 暴露到公网的私有面板前先套一层 Caddy 拿 TLS，属于成本极低、收益明确的一步；这一步在 2018 年的家庭部署里还不是默认做法。
