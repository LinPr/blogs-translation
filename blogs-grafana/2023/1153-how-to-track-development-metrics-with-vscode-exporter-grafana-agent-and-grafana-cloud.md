# 如何用 VSCode Exporter、Grafana Agent 和 Grafana Cloud 追踪开发指标

> 原文标题：How to track development metrics with VSCode Exporter, Grafana Agent, and Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-track-development-metrics-with-vscode-exporter-grafana-agent-and-grafana-cloud/
> 发布日期：2023-04-05

---

## 核心要点

- VSCode Exporter 是一个 VS Code 扩展，统计「按文件 / 按项目」的编码时间、新增行数、调试与编辑时长，并暴露成 Prometheus 兼容端点。
- 该扩展默认在 `9931` 端口暴露指标，端口可在 VS Code 设置里修改，改完需执行 Reload Window 才生效。
- Grafana Agent 用 5 秒的 `scrape_interval` 抓取 `localhost:9931`，再通过 `remote_write` 把数据推到 Grafana Cloud。
- 需要在配置里手填三项：Grafana Cloud 用户名、API key、remote write 端点；`instance` 标签用于区分机器或操作系统。
- 用 Grafana 9.1 引入的 Public Dashboards 可以把仪表盘公开分享，作者把它挂到了 GitHub 个人主页上作为作品集。

## 导读

把「我今天写了多少代码、调试了多久」这类自我量化数据采集成时序指标，听起来像玩具项目，但这篇文章给出了一条完整可用的链路：VS Code 扩展采集 → Grafana Agent 抓取转发 → Grafana Cloud 存储与展示 → Public Dashboards 公开分享。作者不仅给了可直接照抄的 Agent 配置，还说明了哪些字段必须自己填。读完你能在一小时内搭好一套属于自己的开发指标看板。

---

作为一名开发者，我一直在想怎样才能让自己在项目上的工作更好、更快、更有条理。这些年来我学到，追踪开发指标是一种非常有效的办法。

通过持续关注诸如「在特定项目上工作了多少时间」「在特定技术上花了多少时间」这类指标，我能更好地理解自己的工作流，也能发现潜在的瓶颈和可以优化的环节。不仅如此，把开发指标可视化到仪表盘上，还让我能方便地向雇主、朋友和同行透明地展示自己在做什么。

这篇博客中，我会解释如何用 VSCode Exporter 追踪指标；如何用 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt) 和 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 展示指标；以及如何在 Grafana 中用 [Public Dashboards](https://grafana.com/docs/grafana/next/dashboards/dashboard-public/?pg=blog&plcmt=body-txt) 功能把它们分享出去。

## VSCode Exporter 是什么？

VSCode Exporter 是一个强大的工具，让你直接在 Visual Studio Code（VS Code）编辑器里追踪各种开发指标。它的工作方式是分析编辑器事件，并把数据以 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 兼容格式导出。

用 VSCode Exporter，你可以追踪这些指标：

- 按文件统计的时间
- 按项目统计的时间
- 新增行数
- 调试花费的时间
- 编辑花费的时间

完整指标列表请见 [VSCode Exporter 仓库](https://github.com/guicaulada/vscode-exporter)。

## 配置 VSCode Exporter

要开始用 VSCode Exporter，你需要安装这个 VS Code 扩展。在 Visual Studio Code Marketplace 中搜索「VSCode Exporter」即可。

VSCode Exporter 默认会自动把指标导出到一个 Prometheus 兼容端点，端口是 `9931`。你可以在 VS Code 设置里改端口：打开设置，在 UI 中搜索「VSCode Exporter」，找到后就能修改端口并开启调试日志。任何新设置要生效，都需要重载 VS Code 窗口。Windows 上按 `Ctrl + Shift + P`，Mac 上按 `Cmd + Shift + P`，然后搜索「Reload Window」命令即可。

## 用 Grafana Agent 和 Grafana Cloud 展示指标

配好 VSCode Exporter 之后，你就可以用 [Grafana Agent](https://grafana.com/docs/grafana-cloud/data-configuration/agent/?pg=blog&plcmt=body-txt) 采集这些指标，并把它们导出到一个 Prometheus 实例。再配合 [Grafana Cloud](https://grafana.com/docs/grafana-cloud/?pg=blog&plcmt=body-txt)，你就能把它们展示在一个漂亮的仪表盘上。

整条链路只有四段，每一段之间都是标准接口，因此可以逐段替换：

![开发指标采集链路：VS Code 扩展在 9931 端口暴露 Prometheus 兼容指标，Grafana Agent 抓取后经 remote_write 推到 Grafana Cloud，最终由 Public Dashboards 对外展示。](/images/posts/grafana/1153-how-to-track-development-metrics-with-vscode-exporter-grafana-agent-and-grafana-cloud/01-metrics-pipeline.svg)

要开始用 Grafana Agent，你需要在与 VS Code 相同的机器上安装它。按 [Grafana 提供的安装说明](https://grafana.com/docs/agent/latest/set-up/?pg=blog&plcmt=body-txt)操作即可。

之后，你需要把它配置成从你的 Prometheus 端点采集指标。在 Grafana Agent 配置文件中加入如下配置：

```yaml
metrics:
  wal_directory: /tmp/grafana-agent-wal
  configs:
    - name: vscode
      scrape_configs:
        - job_name: vscode
          scrape_interval: 5s
          static_configs:
            - targets:
                - localhost:9931
              labels:
                instance:
                job: vscode
      remote_write:
        - basic_auth:
            password:
            username:
          url:
```

这段配置指定 Grafana Agent 从运行在 `localhost:9931` 的 Prometheus 端点采集指标，并通过 HTTPS 认证把它们导出到一个远端端点。如果你想给 VSCode Exporter 换端口，必须先在 VS Code 设置里改好，再同步改这里的配置。

上面的文件里有几个变量需要你手动修改。在 remote write 设置中，你要配置 Grafana Cloud 的用户名、API key 和 remote write 端点。在 `instance` 标签上，如果你想区分不同操作系统上花的时间，或者对比不同硬件之间的数据，就把值改成能标识这台跑着 VS Code 的机器的字符串。

要确认你的用户名和 URL，先进入 **Cloud Portal**，然后在 Prometheus 区块里点击 **Send Metrics**。

接下来，你需要在 Grafana Cloud 中创建一个仪表盘来展示指标。登录 Grafana Cloud 账号，点击 **Create Dashboard** 按钮。然后你就可以往仪表盘里添加各种面板，以最符合你使用场景的方式展示指标。如果你不知道从哪开始，可以试试[这个基础的 VSCode Exporter 仪表盘](https://grafana.com/grafana/dashboards/18169-vscode-exporter/?pg=blog&plcmt=body-txt)。

我自己创建的下方这个仪表盘，展示了我在工作上花了多少时间（一个面板按项目展示，另一个按文件扩展名细分），以及我在编辑、调试或编译上花了多少时间。里面还有代码行变更的数据，可以按一天中的具体时段可视化，也可以按选定时间范围看总量。

仪表盘里的信息可以用来帮你找出自己在一天中哪个时段更高产，也能识别出拖慢生产力的长时间编译。对于社区里的开发者来说，它也是一种分享活跃项目、以及近期在特定编程语言和技术上经验的好办法。

> 💡 **译注**：为什么值得把这套链路拆成「扩展 → Agent → Cloud」而不是让扩展直接推远端？因为 `remote_write` 的职责（批量、重试、WAL 缓冲、多租户凭证）交给 Agent 之后，编辑器进程不必关心网络抖动和凭证管理；即使 Grafana Cloud 暂时不可达，指标也会先落到 `wal_directory` 里，恢复后再补发。

## 分享你的仪表盘

[Grafana 9.1](https://grafana.com/blog/2022/08/16/grafana-9.1-release/?pg=blog&plcmt=body-txt) 发布时带来的很棒的新增功能之一，就是 [Public Dashboards 功能](https://grafana.com/blog/2022/08/17/new-in-grafana-9.1-share-your-grafana-dashboard-with-anyone-via-public-dashboards/?pg=how-to-track-development-metrics-with-vscode-exporter-grafana-agent-and-grafana-cloud&plcmt=in-text)。用起来很简单：创建好仪表盘后，点击 **Share** 按钮，选择 **Public dashboard**，确认窗口里的声明，然后打开 **Enabled** 开关。

## 最后的一些想法

观察自己的开发指标，为我的工作带来了有价值的洞察，也提升了我的生产力和效率。它帮我更好地安排任务优先级，并相应调整时间安排。

我把自己的开发指标 Grafana 仪表盘链接放到了 GitHub 个人主页上——我觉得这对开发者来说是个聪明的主意。GitHub 本身已经会展示你在不同仓库的贡献，但社区会欣赏这种额外的透明度。另外我也喜欢的一点是，当有人想和我合作时，他们能看到我近期在不同编程语言和技术上的经验，也能了解我在项目上投入了多少活跃开发时间。这是对我作品集的一个很好补充，因为它表明我是数据驱动、且透明的。

希望这篇文章对你有帮助。如果你想了解更多我在做的事，欢迎[看看我的仪表盘](https://guicaulada.grafana.net/public-dashboards/e00f2ad838544b02826e8c075c05df45)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路和仪表盘最简单的方式。我们有慷慨的永久免费额度，以及适配各种使用场景的套餐。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **链路三段式**：VS Code 扩展负责采集（`localhost:9931`）→ Grafana Agent 负责抓取与转发（`scrape_interval: 5s` + `remote_write`）→ Grafana Cloud 负责存储与展示。
- **三个必填项**：`remote_write` 的 `username` / `password`（API key）/ `url`，都要从 Cloud Portal 的 Prometheus → Send Metrics 里取。
- **改端口要两边同步**：VS Code 设置里改完需 Reload Window，Agent 配置里的 `targets` 也要跟着改。
- **`instance` 标签决定横比能力**：填机器标识后，才能比较不同操作系统或不同硬件上的开发时长。
- **分享零成本**：Grafana 9.1 起用 Public Dashboards 即可对外公开只读看板，适合挂在 GitHub 主页当作品集；注意公开意味着数据对外可见，敏感项目名需先脱敏。
