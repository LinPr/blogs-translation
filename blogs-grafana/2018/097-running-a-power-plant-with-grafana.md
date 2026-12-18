# 用 Grafana 运营一座水电站

> 原文标题：Running a power plant with Grafana
> 原文链接：https://grafana.com/blog/running-a-power-plant-with-grafana/
> 发布日期：2018-06-21

---

## 核心要点

- Natel Energy 成立于 2005 年，做水电涡轮和分布式水电系统；它在 GrafanaCon EU 上讲了自己如何用 Grafana 当整座电站的控制界面。
- 换掉的原方案是一套昂贵的平台：数据写进 SQL 库，人要跑脚本、下载、再处理才能看到发生了什么；新方案是 RSLogix → Visual Basic 取数 → InfluxDB → Grafana 的低成本链路。
- 第一个 Grafana 项目是一个简单的 Ajax 面板，把安防摄像头画面和水力系统的实时状态画在一起。
- 针对非时序的性能分析需求，Natel 写了一个 Plot.ly 面板并作为 Grafana 插件开源，关注的是「机器在不同工况下的效率」。
- 缅因州 Freedom Falls 的新电站整套控制系统都换成了 Grafana，因为远程站点网络差、需要远程诊断与专家/新手分权的界面，而 dashboard 作为平台能随需求随时改。
- Natel 反过来把插件回馈给社区，理由是「我们的业务不是画图」。

## 导读

这篇是 GrafanaCon EU 上 Natel Energy 开发者 Ryan McKinley 演讲的整理稿，讲一家工业公司怎么把 Grafana 从「顺手加的一个图表面板」变成「整座水电站的操作界面」。它回答的问题是：当需求不是「看时序曲线」而是「把摄像头画面、水力状态、设备效率、软件许可证占用全塞进一个界面」时，通用 dashboard 工具能撑到什么程度。结论是 Grafana 的插件架构是关键——两三个自写面板就把现成方案补不上的缺口填掉了，代价是得自己维护插件。读完你能看到一个工业控制场景从「Visual Basic 导数据到 InfluxDB」到「远程电站全量上 Grafana」的完整演进，也能理解为什么 Natel 最后选择把插件开源。

---

Natel Energy 是一家成立于 2005 年的水与能源创新公司，做水电涡轮，也设计有韧性的分布式水电系统。在 GrafanaCon EU 的演讲中，Natel 的开发者 Ryan McKinley 带我们看了一家这样的公司如何用 Grafana 帮助运营这些下一代电站。

「这是一种跟你习惯看到的涡轮不一样的模型，」McKinley 说。「通常你看到的是一个轮子在转。我们的涡轮目标是[在更低水头的站点上捕获更多流量]，结果是能用更少的环境代价产出等量的电力。」

McKinley 分享了他在刚加入公司时，俄勒冈州一座电站的工业控制界面长什么样。「我不知道你们有没有见过工业控制 UI，它们会变成这样，」他边说边一页页翻着图表。「好，我们需要一些按钮，那就加点按钮。哦这里还有更多……哦天啊。这东西有点灾难。」

在沿用公司现有的 RSLogix 系统的基础上，McKinley 想出了一个更好的方案。「你得打开 Visual Basic，把 Visual Basic 里的东西写出去到 Influx，送到 Influx，然后在 Grafana 里画出来，」他说。「然后所有人都会印象深刻。现在你有了好处理得多的图表。」

McKinley 的第一个 Grafana 项目，是为这座电站做的一个[简单的 Ajax 面板](https://grafana.com/plugins/ryantxu-ajax-panel?pg=running-a-power-plant-with-grafana&plcmt=in-text)。「这里展示的是我们有一堆安防摄像头，在显示电站的运行情况，」他说。「那就把这些画面和我们水力系统当时在做什么一起画出来。我们团队对此非常兴奋，因为之前我们有一套非常昂贵的平台，数据写进 SQL 数据库，人们得跑脚本、下载下来、做一些处理，才能看到发生了什么。我们用非常简单的东西替换掉了它。」

下图示意这套替换前后的数据链路：

![Natel 的做法是把工业控制器里的值经一层轻量脚本写进 InfluxDB，再由 Grafana 直接查询作图；被替换掉的是「写 SQL 库 → 人跑脚本 → 下载处理」的离线链路。](/images/posts/grafana/097-running-a-power-plant-with-grafana/01-flow.svg)

接下来，针对使用非时序数据做数据/性能分析的需求，McKinley 做了一个 [Plot.ly 面板](https://grafana.com/plugins/natel-plotly-panel?pg=running-a-power-plant-with-grafana&plcmt=in-text)，Natel 已经把它作为 Grafana 插件公开。「对我们来说，我们非常关心机器在不同工况下的效率，所以是非时序的，」他说。

对于缅因州 Freedom Falls 的一座新电站——一个网络连接很差的远程站点——McKinley 得到了把整套控制系统和平台都升级一遍的机会。「凭着早期用 Grafana 的经验，我大力推动真正把 Grafana 当作我们的 UI，」他说。「所以我们基本上把一切都换掉了。」

新的控制系统需要远程监控与诊断、直接的系统控制，以及为专家与新手操作员区分界面。此外，「我们的需求一直在变，所以 dashboard 作为一个平台非常有用，」他说。「不管你是什么需求，都很容易改过来。」

Natel 内部最受欢迎的 Grafana 图表之一，是追踪某个实体建模软件包许可证占用情况的图：「它会显示某个时间点谁签出了许可证。顶部有个按钮写着『我要那个许可证』，点了之后会给所有人发一条 Slack 通知。大家对它相当兴奋。」

> 💡 **译注**：这个「许可证看板」值得多想一层，因为它说明了 Grafana 的定位边界在哪里。许可证占用是典型的状态型数据——只有「被谁持有、何时到期」几个字段，画成时序曲线并没有意义；真正有价值的是「当前状态 + 一个动作按钮」。Natel 的实现方式是拿 Grafana 当壳：面板负责展示与交互，动作通过 webhook 打到 Slack，真正的占锁逻辑仍在外部系统里。这也是工业场景常见的折中——不要指望 dashboard 承担业务逻辑，它只负责把状态摆到人眼前、把动作递出去。

现成方案里没有能同时满足新系统所有需求的东西，但 McKinley 通过 Grafana 强大的插件基础设施「把所有的框都打上了勾」。于是 Natel 也在回馈开源社区。「我们在全公司上下都用 Grafana，」McKinley 说。「我的目标一直是：Grafana 为我们造了一些很好的工具。我们的业务不是画图，那就把它交出去[给社区]。」

查看 [Natel Energy 的全部 Grafana 插件](https://grafana.com/orgs/natel?pg=running-a-power-plant-with-grafana&plcmt=in-text)。

下载[演讲幻灯片](https://grafana.com/files/grafanacon_eu_2018/Ryan_McKinley_GrafanaCon_EU_2018.pdf?pg=running-a-power-plant-with-grafana&plcmt=in-text)。

## 总结

- 关键判断不是「Grafana 能不能画工业数据」，而是「能不能当控制系统的人机界面」；Natel 的答案是可以，前提是接受插件化带来的自维护成本。
- 被替换掉的老方案真正的问题不是界面丑，而是「人跑脚本 → 下载 → 处理」这条离线链路让观测延迟到失去意义；把数据实时写进 InfluxDB 才是价值来源。
- 非时序需求（机器效率）要靠 Plot.ly 这类专用面板补，说明单一的面板类型无法覆盖工业场景，插件是必需品而非加分项。
- 远程站点、弱网、专家/新手分权这三条需求，指向的是同一个结论：界面要能随组织与工况变化频繁改动，硬编码的 HMI 很难跟上。
- 容易踩的坑：把业务动作（申请许可证）塞进 dashboard，会让 Grafana 变成隐形的业务系统入口；Natel 用 Slack 通知把动作转发出去，是更安全的边界划法。
