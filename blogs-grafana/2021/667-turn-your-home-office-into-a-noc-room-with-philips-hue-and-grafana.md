# 用 Philips Hue 和 Grafana 把家庭办公室变成 NOC 机房

> 原文标题：Turn your home office into a NOC room with Philips Hue and Grafana
> 原文链接：https://grafana.com/blog/turn-your-home-office-into-a-noc-room-with-philips-hue-and-grafana/
> 发布日期：2021-05-28

---

## 核心要点

- 用 Grafana 的 webhook 通知渠道加上一个几十行的 Node.js 服务，就能把告警状态映射成 Philips Hue 灯组的颜色：alerting 变亮红，恢复后变绿。
- 告警只在进入 `alerting` 状态时点亮灯——原文明确说这是有意为之，因为没人想在凌晨三点被告知「一切都好」。
- 做实验用 `TestData DB` 数据源，它产生可预测的脉冲信号，每 30 秒翻转一次状态，不需要真实被监控系统。
- 告警规则每 5 秒评估一次，`For` 设为 `0s`，这样会跳过 pending 状态直接触发通知，观感更即时。
- 仓库提供 `docker-compose.yml` 一键起本地 Grafana 与 webhook，但必须先按 `.env.example` 填好 Hue 的用户名与灯组 ID。

## 导读

这是一篇周末项目式的动手文，但它解决的问题其实很正经：当你不想整天盯着 dashboard 时，怎么让环境的物理状态替你表达系统状态。做法是把 Grafana 的告警通知接到 Philips Hue Bridge，用一个 webhook 服务在 alerting 时把灯打成红色、恢复时变绿。读完你会拿到完整的操作路径——如何通过按 Hue Bridge 上的按钮生成 API 用户、如何配通知渠道、告警规则里的 `For` 为什么设成 `0s`，以及为什么这个设计只在告警时亮灯。

---

我最近弄了两盏 Philips Hue Play 灯来装点家庭办公室，折腾了一阵子 API 之后，我决定做点好玩的：用它们来可视化我监控的某个系统的状态，给自己造一个私人 NOC 机房。

## 它是怎么工作的？

Grafana 自带一些挺有意思的通知能力，比如 [Pagerduty](https://grafana.com/docs/grafana/latest/alerting/notifications/?pg=turn-your-home-office-into-a-noc-room-with-philips-hue-and-grafana&plcmt=in-text#pagerduty)、[Opsgenie](https://grafana.com/docs/grafana/latest/alerting/notifications/?pg=turn-your-home-office-into-a-noc-room-with-philips-hue-and-grafana&plcmt=in-text#opsgenie) 和 [webhook](https://grafana.com/docs/grafana/latest/alerting/notifications/?pg=turn-your-home-office-into-a-noc-room-with-philips-hue-and-grafana&plcmt=in-text#webhook)。我们这里用 webhook，也就是「通过 HTTP 把状态变化的信息发到一个自定义端点」。

收到通知后，我们的 webhook 会和 Hue Bridge 通信。当它收到告警通知时，会把配置好的灯组打开并调成亮红色。如果随后收到「OK」通知，它会把颜色改成更让人安心的绿色。

webhook 的代码在 <https://github.com/Elfo404/grafana-hue-notifier>。它是一个简单的 node.js 应用，负责与 Philips Hue Bridge 的 API 交互。

下图是整条链路。Grafana 侧是告警规则，webhook 服务是仓库里那个 Node.js 应用，最后由 Hue Bridge 把颜色落到灯组上；两段都用 HTTP，只是 Hue 侧走的是本地 REST API。

```
┌───────────────────────┐         ┌───────────────────────┐         ┌───────────────────────┐
│ Grafana               │         │ webhook 服务          │         │ Hue Bridge            │
│ 告警规则，每 5s 评估  │   ──▶   │ POST /hue             │   ──▶   │ 灯组：亮红 / 绿色     │
│ 状态 alerting / ok    │         │ 按 state 选颜色       │         │ 物理光照              │
└───────────────────────┘         └───────────────────────┘         └───────────────────────┘
```

> 💡 **译注**：这个项目之所以能成立，关键在于 Grafana 的 webhook 通知是**状态驱动**而非**事件驱动**：它每次都会把当前状态（alerting / ok / no_data）整体 POST 过去，接收方只需做一次无状态的映射，不需要维护「这条告警是不是已经通知过」的记忆。正因如此，那个 Node.js 服务才能只有几十行——它没有任何状态机，收到什么颜色就设什么颜色。

为了简便，我们用 `TestData DB`。这是 Grafana 的一个数据源，会生成随机数据，非常适合测试用途。

## 用 Docker compose 文件快速上手

如果你只想快速试一下，仓库里有一个 `docker-compose.yml`，会启动一个本地 Grafana 实例，并预先配置好 webhook 以及上面展示的一切。

启动容器之前，务必创建 `.env` 文件（可以复制 `.env.example`），并把里面的环境变量替换成[下面的 webhook 配置说明](#webhook-setup)中生成的值。

更新完 `.env` 之后，直接运行 `docker-compose up`，一切就该能跑起来了。

## 让 Grafana 与 Hue Bridge 处在同一网络

这是更简单的上手方式。如果你已经在做家庭自动化，那你很可能已经在网络的某个地方跑着 Grafana 了。

### 构建 webhook 的 Docker 镜像

克隆 <https://github.com/Elfo404/grafana-hue-notifier> 并运行 `docker build -t grafana-hue-notifier`。

### 配置 webhook

Hue 的部分 API 需要认证。这涉及按下 Hue Bridge 上的大按钮，为 webhook 生成一个新用户。

前面构建的镜像里也包含了一个为你生成用户的脚本。

按下 Hue Bridge 的按钮，然后运行 `docker run --net=host grafana-hue-notifier npm run setup`。

命令会把新建用户的用户名，以及一份灯组列表及其 ID 打印到控制台，把它们抄进下一步的环境变量即可。

你可以用 `PORT=3001 HUE_USERNAME=<username> HUE_GROUP_ID=<your-hue-group-id> docker run --net=host grafana-hue-notifier` 来运行 webhook。

> 💡 **译注**：这里 `--net=host` 不是随手加的。Hue Bridge 用的是本地链路发现协议（SSDP/mDNS 广播）来定位自己，容器走默认的 bridge 网络时收不到这些广播，脚本会找不到桥；用 host 网络让容器直接待在宿主机的网络命名空间里，发现才能成功。这也是为什么后面配通知渠道时可以直接写 `http://localhost:3001/hue`。

### 配置通知渠道

我们要做的第一件事，是在 Grafana 里创建一个通知渠道，把状态更新发给我们的 webhook。

随便给渠道起个名字，在 **Type** 下拉框里选 `Webhook`，然后设置 webhook 监听的 URL：`http://localhost:3001/hue`。

### 配置数据源与告警

如上所述，为保持简单我们用 [TestData DB](https://grafana.com/docs/grafana/latest/datasources/testdata/?pg=turn-your-home-office-into-a-noc-room-with-philips-hue-and-grafana&plcmt=in-text)，但这个 webhook 对任何支持告警的数据源都能用，所以你可以随意挑更适合自己需求的那个。

进入 **Configuration** -> **Data sources** -> **Add Data source**，选 `TestData DB`，给它起个名字，点击 **Save**。

现在我们在一份 dashboard 里新建一块面板，并用之前创建的通知渠道建一条告警。这个例子里我们用一段可预测的脉冲作为查询，它每 30 秒翻转一次状态。

这个演示里，我们每 5 秒评估一次告警规则，并把 For 设为 `0s`。

这个值表示 Grafana 在发出通知之前会持续评估配置的告警规则多久。设成 `0s` 就跳过了「pending」状态。

## 🎉 大功告成！

现在一切都该跑起来了！

我们刚创建的告警规则会每 5 秒评估一次，一旦告警进入「alerting」状态，Grafana 就会调用我们的 webhook，然后我们就应该看到灯亮起并变成亮红色。

注意，只有当通知状态是「alerting」时灯才会亮，因为我敢打赌没人喜欢凌晨三点接到电话说「嘿！这儿一切都好！」

*上手 Grafana 与可观测性最简单的方式是 [Grafana Cloud](https://grafana.com/products/cloud?pg=turn-your-home-office-into-a-noc-room-with-philips-hue-and-grafana&plcmt=in-text)，我们[提供免费与付费方案来满足各种使用场景](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=turn-your-home-office-into-a-noc-room-with-philips-hue-and-grafana&plcmt=in-text)。如果你还没在用 Grafana Cloud，[今天就免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)。*

---

## 总结

- **物理指示灯是 dashboard 的低带宽替代品**：它不传达细节，只传达「有事 / 没事」，而这恰好是值班时最需要一眼确认的信息。
- **webhook 让 Grafana 能驱动任何东西**：一个 HTTP 端点就能把告警接到灯具、继电器、喇叭或者自建系统，不需要写 Grafana 插件。
- **只在 alerting 时亮灯是个有意的设计决定**：持续亮绿灯会让人失去对颜色的敏感度，也违背 NOC 里「安静即正常」的约定。
- **`For: 0s` 是演示用的设置**：它跳过 pending 直接触发，便于观察；真实环境里应该留出确认时间，避免抖动引发通知风暴。
- **障碍通常不在 Grafana 一侧**：真正花时间的是 Hue Bridge 的认证（按按钮生成用户）与容器网络模式（`--net=host`）这两处细节。
