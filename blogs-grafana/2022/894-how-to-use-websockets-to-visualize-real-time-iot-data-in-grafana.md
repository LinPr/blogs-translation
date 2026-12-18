# 用 WebSocket 在 Grafana 里可视化实时 IoT 数据

> 原文标题：How to use WebSockets to visualize real-time IoT data in Grafana
> 原文链接：https://grafana.com/blog/how-to-use-websockets-to-visualize-real-time-iot-data-in-grafana/
> 发布日期：2022-04-06

---

## 核心要点

- Golioth 的 WebSocket 数据源插件是开源的（`golioth/grafana-websocket-plugin`），能连任何以 JSON 输出数据的 WebSocket 源，已在 Grafana 插件目录上架。
- 关键是**不轮询**：数据一到达面板就刷新，因此既适合持续高频流，也适合「很久才来一条」的告警类稀疏数据。
- 配置分四步：装插件 → 在 Golioth Console 拿 WebSocket URL 与 API key → 配数据源（Host + `x-api-key` 请求头）→ 配面板（Path + Fields 的 JSONPath）。
- URL 要用 `wss://api.golioth.io/v1/ws/`，注意 `wss://` 前缀和 `ws/` 后缀；Host 只写到通用端点，具体项目路径 `/projects/environment-monitor` 留到面板的 Path 里填。
- 字段用 JSONPath 直接取，例如 `$.result.data.data.environment.temp` 与 `$.result.data.timestamp`；调试时先在 Fields 里只填 `$` 看完整 JSON 包。
- 实时数据的调试有个前提：只有设备真的在发新包，面板才会变——静止的图不代表配置错了，可能只是没数据。

## 导读

Golioth 的开发者关系工程师 Mike Szczys 在这里讲清了一件小事：Grafana 的面板数据不一定非得从时序数据库里查，也可以直接从一条 WebSocket 长连接上「流」进来。文章以 Golioth 的 IoT 平台为例，从安装插件、申请 API key、配置数据源到用 JSONPath 取字段，四步走完一个实时温度面板，并解释了为什么「不轮询」在处理稀疏、突发的设备数据时特别有价值。想做实时看板又不想先搭一套 TSDB 的人，这篇文章给了最短路径。

---

*Mike Szczys 是 [Golioth](https://golioth.io/) 的开发者关系工程师。他对微控制器的深爱始于 2000 年代初，最初源于想让自己做的 BEAM 机器人更有用。不读数据手册的时候，他在威斯康星州麦迪逊市当一名管弦乐手。*

在 [Golioth](https://golioth.io/) 这个商用 IoT 开发平台上，我们很喜欢用 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 的能力来轻松可视化 IoT 部署中的数据——那些场景里有几十、几百甚至上千台设备在上报。我们的平台会与你在现场的所有设备建立安全连接，因此不仅能方便地采集数据，还提供多种方式把它无缝接到其他平台上。

WebSocket 是 Golioth 提供实时数据的途径之一。为了把这些数据画成图，我们写了一个 Grafana 插件，它可以连接任何使用 JSON 格式的 WebSocket 数据源。

因为 WebSocket 无需轮询就能送来实时数据，所以当你[使用这个新的 WebSocket 数据源插件](https://blog.golioth.io/how-to-connect-live-golioth-iot-data-to-grafana-cloud-using-websockets/)时，只要有新数据进来，Grafana 面板就会自动更新。无论你是在盯一条持续的数据流，还是想立刻看到偶尔才到达一次的告警数据的结果，实时监控都变得很简单。

![实时 IoT 数据通路：现场设备把数据上报给 Golioth，Grafana 通过 WebSocket 数据源维持一条 wss 长连接订阅数据流，用 JSONPath 取出字段后直接喂给面板，无需轮询、无需中间数据库。](/images/posts/grafana/894-how-to-use-websockets-to-visualize-real-time-iot-data-in-grafana/01-data-path.svg)

## WebSocket 与 Grafana 入门

[新的 WebSocket 数据源插件](https://grafana.com/grafana/plugins/golioth-websocket-datasource/?pg=blog&plcmt=body-txt)已经可以在 Grafana 中使用，按常规的插件流程就能添加，下面我会逐步走一遍。（我们还发布了[一个 WebSocket demo](https://blog.golioth.io/using-websockets-with-grafana-golioth-demo/)，展示了从设备发送数据到用 Grafana 可视化的完整流程。）这个插件是开源的，[代码在 GitHub 上](https://github.com/golioth/grafana-websocket-plugin)。

### 第 1 步：添加 WebSocket 数据源插件

1. [登录](https://grafana.com/auth/sign-in?pg=blog&plcmt=body-txt) Grafana，如果还没有账号就[注册 Grafana Cloud](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。
2. （可选）如果你被重定向到 [grafana.com/orgs/](https://grafana.com/orgs/?pg=how-to-use-websockets-to-visualize-real-time-iot-data-in-grafana&plcmt=in-text)，点击 Grafana 标题下方的 “log in”。
3. 点击左侧边栏的齿轮图标，选择 [Plugins](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)。
4. 在 Search Grafana plugins 搜索框里搜 WebSocket。
5. 点击 [WebSocket API](https://grafana.com/grafana/plugins/golioth-websocket-datasource/?pg=blog&plcmt=body-txt) 卡片，然后点击 Install via [Grafana.com](https://grafana.com/?pg=how-to-use-websockets-to-visualize-real-time-iot-data-in-grafana&plcmt=in-text)。

   - 在下一个界面点击 “Install plugin” 按钮。
6. 回到 Grafana dashboard 里的 WebSocket 插件页面。
7. 刷新页面，你现在会看到一个 “Create a WebSocket API data source” 按钮。

### 第 2 步：拿到 WebSocket URL 和 API key

这个 WebSocket 插件是通用的，任何向其他网站提供 WebSocket 输出的源都能用。我们会演示 [Golioth](https://golioth.io) 的流程，因为这是我们平台向 Grafana 这类站点提供的标准输出之一。如果你想在不产生任何数据的情况下看完整流程，请查看前面提到的 Golioth 博客上的 [demo](https://blog.golioth.io/using-websockets-with-grafana-golioth-demo/)，或者按 [Golioth 入门指南](https://docs.golioth.io/getting-started)开始产生数据。

要在 [Golioth Console 上生成 API key](https://console.golioth.io/api-keys)，你需要知道自己的 WebSocket URL。界面上显示的是 API URL，但我们要用 WebSocket 版本：`wss://api.golioth.io/v1/ws/`（注意 `wss://` 前缀和 `ws/` 后缀）。建议把 host URL 保持在较通用的端点上，而不是直接指向你想访问的那份具体数据。这样在配置面板时会灵活得多。

在这里你可以看到，Path 条目 `/projects/environment-monitor` 稍后会在配置 Grafana 面板的 Path 设置时用到。通过在配置中采用这种思路，你的数据源就可以用于访问多个项目或设备的端点。

这一步需要更多帮助的话，可以参考我们的指南 [Golioth IoT WebSocket access using Grafana Cloud](https://blog.golioth.io/how-to-connect-live-golioth-iot-data-to-grafana-cloud-using-websockets/)。否则，请查阅你所使用平台自己的 Webhook API 文档。

> 💡 **译注**：为什么要把「通用 host + 具体 path」这种拆法单独强调？因为数据源在 Grafana 里是可复用的配置单元——如果 host 里写死了 `/projects/environment-monitor`，那每换一个项目就得新建一个数据源、重填一次 API key。把变化的维度（项目、设备、stream）下沉到面板的 Path 里，一个数据源就能服务所有查询，这也正是 Grafana 里把「连接信息」和「查询参数」分开的通用惯例。

### 第 3 步：配置 WebSocket 数据源

插件被选为数据源之后，给它起一个描述性的名字。

在 Host 字段填入你的 WebSocket URL。如果 WebSocket 服务需要自定义请求头或查询参数，你也需要在 Grafana 数据源里补上对应的 header。因为 Golioth 用 API key 管理访问，你可以看到我把 “x-api-key” 加成了 header，值就填保存下来的 API key。

点击 “Save & test” 之后，你应该会看到一条成功消息。现在可以添加面板来可视化流入的数据了。

### 第 4 步：配置面板显示数据

1. 用左侧边栏的 + 图标添加一个新面板。
2. 在 “Data source” 菜单里，选择你刚配置好的 WebSocket 数据源。
3. 在 Path 标签页的 Path 字段里填入目标端点。

   - 如前所述，Golioth API key 界面会提示这个 Path。我要访问的是流式数据，所以再追加一段：`/projects/environment-monitor/stream`
4. 用 Fields 标签页从端点的 JSON 包里挑选数据。

   - 我把 Fields 配成捕获一项数据和时间戳：`$.result.data.data.environment.temp`、`$.result.data.timestamp`

下面是一个面板的示例：

配置正确时，Grafana 会自动把你的数据映射到一种可视化格式。不过，在 Edit Panel 窗口顶部切换成 Table 视图，对配置 Fields 会非常有帮助。

先打开 table 视图，在 fields 标签页里只填 `$`。每次收到 WebSocket 更新时，你应该就能看到完整的 JSON 包出现。记住这是实时数据，必须先有新数据包发过来，它才会出现在这里。

这样就完成了！

## 实时带来的好处

管理成批的远程硬件时，能看到数据心跳进来，就等于对设备健康状况拿到了即时反馈。能用 Grafana 实时可视化，会给任何盯着数据的人带来这种安心感，也是向客户展示当前状况的直接证据。

[Golioth 提供免费的 Dev Tier](https://golioth.io/)，你可以立刻开始搭建自己的 IoT 设备群。很快就会有设备上线并产生数据——正好是试用这个新 WebSocket 插件的机会！

*想把你的 Grafana 故事和 dashboard 分享给社区？给我们发邮件：[stories@grafana.com](mailto:stories@grafana.com)。*

## 总结

- **适用场景是「流」而非「查」**：只要你有一个持续或稀疏地吐 JSON 的 WebSocket 端点，就能跳过 TSDB 直接做面板，这是这套方案最大的价值。
- **配置的真正难点在 Fields**：Path 决定订阅哪个端点，Fields 决定从 JSON 包里取哪几个字段做序列；调试时先用 `$` 打印完整包，再写具体 JSONPath。
- **`x-api-key` 走 header**：插件支持自定义 header，所以认证不必塞进 URL，这也让数据源可以安全地复用。
- **实时面板的「不更新」要先排查数据源**：WebSocket 是被动接收的，设备不发包面板就不会变，这和轮询式数据源的行为不同，容易误判成配置错误。
- **边界**：本文只覆盖 Golioth 这一种实现，但插件本身对任何输出 JSON 的 WebSocket 服务通用；其余平台的认证与路径格式需要各自查文档。
- **一句话**：把「连接」和「查询」分层——统一的 wss host 加数据源级凭据，加上面板级的 Path 与 Fields——是这套实时可视化能横向扩展的关键。
