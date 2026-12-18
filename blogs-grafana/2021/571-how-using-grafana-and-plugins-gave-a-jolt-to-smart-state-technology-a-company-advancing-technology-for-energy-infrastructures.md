# 用 Grafana（和插件）为能源基础设施公司 Smart State Technology 注入活力

> 原文标题：How using Grafana (and plugins) gave a jolt to Smart State Technology, a company advancing technology for energy infrastructures
> 原文链接：https://grafana.com/blog/how-using-grafana-and-plugins-gave-a-jolt-to-smart-state-technology-a-company-advancing-technology-for-energy-infrastructures/
> 发布日期：2021-01-07

---

## 核心要点

- 荷兰公司 Smart State Technology（SST）用 Grafana 做智能电网的高级测量方案：lab 工作站、笔记本电脑，以及装在低压变电站里的嵌入式机器上都跑 Grafana。
- 数据量级来自传感器本身：一个电压/电流传感器从 4000 Hz 原始采样，衍生出 50 Hz phasor 与 1 Hz 谐波畸变等大量（计算得出的）测量值；仅荷兰就有数千个变电站。
- 选 Grafana 而不是自研 Flask/Django 站点的理由很实际：data sources、panels 开箱即用，插件生态可直接复用，dashboard「看起来够专业」。
- 关键插件是 FlowCharting：把设计图与可视化（含参数化）合在同一张类似 [draw.io](http://draw.io) 的图里，技师能看懂接线关系，工程师能拿到数据。
- 技术栈是 Python/Flask 提供 JSON datasource 与 Web Server、C++/Python 写 DSP、InfluxDB 存实时数据、ZeroMQ + CBOR 做进程间通信。
- SST 明确提出了两个待补的能力：插件里嵌入更多 JS 以便自定义计算，以及未来能从 dashboard 下发控制指令（需要 data-sinks 概念与完整鉴权）。

## 导读

这是一篇用户案例，回答的是「Grafana 在工业/电力这种非典型 IT 场景里能撑到什么程度」。SST 的做法不是把 Grafana 当只读看板，而是把电气接线图、相量图、DSP 处理流程都画进 dashboard，让工程师在同一个界面里既看拓扑又看数值。读完你能看到插件体系在利基行业的真实杠杆——FlowCharting 与 SVG 插件承担了绝大部分「定制可视化」的需求——也能看到它的天花板：面板内不能随意跑自定义计算，也还不能反向控制设备。

---

[Smart State Technology](https://smartstatetechnology.nl/)（SST）是一家位于荷兰的公司，为智能电网开发先进且面向未来的技术方案。他们的使命是强化关键能源基础设施：提供连接产业与研究的创新能源方案，同时确保社会能充分享受可持续能源的未来。

SST 独特的[平台化方案](https://smartstatetechnology.nl/?advanced-grid-solutions)帮助电力公司把配电网改造成可持续的数字能源系统，并配以安全、维持高服务质量的 IT 基础设施。

这家公司做了一大批工具，用于分析测量数据、可视化结果和相量绘图（phasor plotting）。

支撑他们查看这些测量结果的是什么？当然是 Grafana。

这段关系始于 SST 的一个需求：这家由 Dennis Bijwaard 和 Omar Mansour 于 2016 年创立的公司，需要为自己内部的研发工程师（软件与电气方向），以及其他研究项目合作方的研发工程师（软件、电气与电力方向），做出带实时数据更新的 Web 可视化。

“我们考虑过用定制 SVG 编辑器来搭建数据流，也考虑过用 Flask 或 Django 后端做定制网站，”Bijwaard 回忆道。他的职责包括内核驱动、分布式通信、DSP 流程、实时数据库以及 Grafana。“我们最终选了 Grafana，因为它开箱就提供大量功能（data sources、panels 等），而且社区活跃且在成长。”

Bijwaard（他自称“不是 JavaScript 和视觉特效的高手”）还很欣赏一点：Grafana 的很多功能可以通过插件轻松复用，而且 dashboard“有专业的观感”。又因为 Grafana 搭起来太容易，他说自己一分钟都没浪费就把可用系统跑了起来。他们得到的支持响应很快，与 Grafana Labs 团队成员的互动也很有成效。

“能直接接触到[插件]的开发者/维护者，让讨论问题和提新特性都更容易，更新一出来也能马上测试，”Bijwaard 说。

## 充分释放潜力

SST 在多种不同的机器上使用 Grafana：实验室工作站、笔记本电脑，以及运行在低压变电站里的嵌入式机器。

由于数据来自各个变电站，他们要消费的指标量非常大。一个电压/电流传感器会产生一系列（计算得出的）测量值，从 4000 Hz 原始采样到 50 Hz 相量，再到 1 Hz 谐波畸变。一个变电站可能有多个间隔（field，1 个进线 + 多个出线）需要测量——而仅荷兰就有数千个变电站。

“我们密集地用 Grafana 做 Smart Grid dashboard，展示我们的低压传感器的工作状态，并用上了 flowcharting、SVG 和 JSON data source 这些插件，”Bijwaard 说。

更具体地说，他们的 Grafana dashboard 可视化了：

- 测量点的地理位置（[alexandra-trackmap](https://grafana.com/grafana/plugins/alexandra-trackmap-panel?pg=how-using-grafana-and-plugins-gave-a-jolt-to-smart-state-technology-a-company-advancing-technology-for-energy-infrastructures&plcmt=in-text)）
- 变电站功率/电压/电流总览（flowcharting 插件）
- 变电站馈线总览（flowcharting）与历史测量值（graph）

他们还用自己的 JSON data source 做了实时 dashboard，用来展示：

- 最近 3 秒的电压/电流/功率数值快照（graph panel）
- 以旋转箭头表示的电压/电流/功率相量（[SVG 插件](https://grafana.com/grafana/plugins/marcuscalidus-svg-panel?pg=how-using-grafana-and-plugins-gave-a-jolt-to-smart-state-technology-a-company-advancing-technology-for-energy-infrastructures&plcmt=in-text)）
- 最近 2 个周期（50 Hz）的（4 kHz）原始采样（不带 x 轴的 graph panel）
- 谐波（[plotly panel](https://grafana.com/grafana/plugins/natel-plotly-panel?pg=how-using-grafana-and-plugins-gave-a-jolt-to-smart-state-technology-a-company-advancing-technology-for-energy-infrastructures&plcmt=in-text)）
- 展示完整处理流程及其中间输出的 DSP flow dashboard

Bijwaard 觉得 [FlowCharting 插件](https://grafana.com/grafana/plugins/agenty-flowcharting-panel?pg=how-using-grafana-and-plugins-gave-a-jolt-to-smart-state-technology-a-company-advancing-technology-for-energy-infrastructures&plcmt=in-text)特别有用。“它的好处是，我们能把设计和可视化——包括参数化——合并在同一类图里，而这些图我们都能用 [draw.io](http://draw.io) 画出来。”

SST 在 Grafana 之外还用了多种技术：Python/Flask 做 Web Server 与监听实时测量值的 JSON datasource；C++ 和 Python 写软件 DSP；InfluxDB 作为实时数据库；ZeroMQ 负责软件 DSP 之间的实时通信；CBOR 负责 ZMQ 上的二进制消息。

“我们用 SSH 端口转发把 Grafana 的 TCP/IP 端口隧道到实验室，再用 Apache 反向代理把多个 Grafana 实例组合成一个网站，用 URL 里不同路径区分不同实例，”Bijwaard 补充道。他们用 FlowCharting 和面板超链接在不同的 dashboard 与 Grafana 实例之间跳转。SST 还写了一个解析器，从 DSP flow 图里提取链接和参数，以便用给定参数执行那些（C++/Python）DSP，并订阅传感器、工作站等上面被链接的 DSP 输出。

下图把这条测量与取数链路摊开：

![SST 的取数链路：实时测量由 JSON data source 插件从 Flask 端点拉进 Grafana，浏览器端再由 SVG / FlowCharting / plotly 插件负责相量、接线图与谐波的渲染。](/images/posts/grafana/571-how-using-grafana-and-plugins-gave-a-jolt-to-smart-state-technology-a-company-advancing-technology-for-energy-infrastructures/01-query-path.svg)

> 💡 **译注**：这里有个值得注意的架构选择——SST 没有把测量数据塞进任何「Grafana 官方支持」的时序库路径，而是自己写了一个 JSON data source 插件去拉 Flask 端点。这样做绕开了 InfluxDB 的写入延迟，能做到 3 秒级甚至更细的快照，代价是每块面板的查询压力都落在自己的 Flask 服务上，无法享受 Loki/Mimir 那类后端查询下推。同时也能看出为什么他们反复提「插件里能写多少 JS」：真正吃紧的不是取数，而是浏览器端对单个数据点做自定义变换（比如把复数相量转成极坐标的幅值与角度），这类计算当时只能在 SVG 插件里用 JavaScript 完成。

## 带电的图表

在 2020 年 11 月的一场 [United Grid 网络研讨会](https://united-grid.eu/webinar-advanced-measurement-solution/)上，Bijwaard 和 Mansour 讲了他们的工作，Bijwaard 还做了现场演示，展示 SST 如何把 Grafana 用在一套部署于 lab-house 与荷兰埃因霍温低压变电站的高级测量方案中。

原文此处是一张变电站总览截图。它包含一台输入变压器（F0）、一条被测量的母线（功率分配器），以及若干同样被测量的出线馈线。图的下方是各传感器的 RMS 值、有功功率和无功功率。

在原文的这张馈线详图里，用户能看到各条线路的功率与电流值，以及电流、电压、功率的历史曲线。

比如通过观察频率偏差随时间的变化，他们可以发现规律，并了解什么时候能耗更高、什么时候更低。

原文的实时视图展示了母线上的电压、每条线路最近三秒的 RMS 值（或称电压）、频率，以及相量表示。右侧是原始信号最近几个周期的波形，下方是谐波。

“这些实时信息有助于识别信号中短时的变化，而谐波则给出了 50 Hz 交流频率各倍频的快速总览，”Bijwaard 说。“时间上的变化和谐波可以用来分析电能质量问题，比如三相不平衡、过压/欠压等。电压/电流相量能一眼看出信号的相位与幅值，功率相量则把有功、无功和功率因数放在同一张图里。”

原文最后给出的是 SST lab-house 测量结果的总览。

## 为未来加码

SST 在不断改进可视化并新增 dashboard。“我们想再上一个层级，展示相互连接的变电站的总览以及它们之间的交互，”Bijwaard 说。

为了实现这一点，他希望未来的 Grafana 版本能放宽「插件里能嵌入多少代码」的限制。（目前，SVG 插件是他们唯一拥有完整 JavaScript 控制权、可以操作指标的面板。）

“有些情况下，预置的计算和 transform 不够用，”Bijwaard 解释道。“如果我们能从已有指标算出自己的指标（比如通过 JavaScript），那会非常好——比如用相量（一个复数）的两个值算出它的极坐标形式，作为新的角度和幅值指标。”

这家公司目前正在与关键插件的开发者沟通，讨论对双方都有益的新特性。

虽然 Grafana 在监控这件事上很好地服务了 SST（而监控基本是单向过程，从传感器流向用户），但他们也希望有一天能用 dashboard 向变电站下发配置/控制指令。

“当然，这需要整条链路上有恰当的认证与授权角色，”Bijwaard 说。“如果能在 data sources 之外再加上 data-sinks 的概念，那就太好了。”

与此同时，SST 正把 Grafana 集成进他们的新项目 [FairPlay](https://smartstatetechnology.nl/?fairplay)，该项目涉及农业区域可再生能源发电与用电的分布式控制。他们希望能给出测量区域的总览、每个农场的测量值、分布式控制算法的结果与收益等等。

“Grafana 帮我们以低代码、可扩展且面向未来的方式，用有限的投入开发出了测量平台的 Web 视图，”Bijwaard 说。“dashboard 让我们同时获得电气信号及其派生测量值的历史与实时洞察，并且可以扩展到多种用途。未来，我们希望受益于 Grafana 本身以及众多插件的发展，持续扩展和改进 dashboard。”

---

## 总结

- **插件是这个案例的真正主角**：FlowCharting 负责接线图、SVG 负责相量、plotly 负责谐波、自研 JSON data source 负责取数，四者拼出了 Grafana 原生面板给不出的视图。
- **工业场景对「实时」的定义不同**：3 秒快照、2 个 50 Hz 周期、4 kHz 原始采样，这些都不是常规的「每分钟一个点」，需要绕开标准数据源直接读实时端点。
- **部署方式比想象中土**：Grafana 跑在嵌入式机器上，SSH 端口转发 + Apache 反代把多个实例拼成一个网站——成本低，但可观测性要靠人盯。
- **能力边界很明确**：面板内缺少通用的自定义指标计算，且不支持反向写回，因此「控制」这一步只能等 data-sinks 一类的机制。
- 一句话：SST 把 Grafana 用成了电气工程师的「示波器 + 接线图 + 报表」，而插件是他们补齐行业语义的唯一途径。
