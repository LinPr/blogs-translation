# 如何用 Grafana Cloud 连接并监控你的树莓派

> 原文标题：How to connect and monitor your Raspberry Pi with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-connect-and-monitor-your-raspberry-pi-with-grafana-cloud/
> 发布日期：2021-01-27

---

## 核心要点

- Grafana Cloud 免费套餐永久提供 10000 条 Prometheus/Graphite series、50GB 日志、500 VUh 的 k6 测试额度、14 天保留期和 3 个团队成员名额。
- 整条链路只需三步：在 Cloud Portal 装 Linux Server 集成、在树莓派上装 Grafana Agent、确认指标已上报。
- 树莓派上要把命令里的 `amd64` 换成 `armv6`、`armv7` 或 `arm64`，取决于具体型号和系统是 32 位还是 64 位。
- 不用 Agent 和集成的话，得自己完成 6 个步骤：找 Prometheus、装、找 exporter、改配置、配 remote_write、建面板。
- 集成安装完成后，预置的 Linux 服务器仪表盘叫 **Nodes**，开箱就能看到 CPU、内存等系统指标。

## 导读

树莓派便宜、小巧、24 小时开机，是很适合拿来做「一直在跑」的监控实验的设备，但给自己搭一套 Prometheus + exporter + 面板的栈并不轻松。这篇教程走的是托管路线：用免费的 Grafana Cloud 账号，装一个 Linux Server 集成，再在树莓派上跑起 Grafana Agent，指标就 remote_write 进云端，预置面板直接可用。读完你会有完整的操作路径——包括树莓派特有的 ARM 架构坑——以及为什么这条路比自建栈省事。

---

[树莓派](https://www.raspberrypi.org/)是一款流行且便宜的设备，有各种形状和形态。它是很受欢迎的爱好者工具，通常买来跑各种软件实验。但别误会：尽管树莓派体积很小，它是一台功能完整的计算机！由于成本低、体积小，树莓派是一台能力很强、效率很高、占地极小的设备，这使它成为跑一个「永久在线」的监控实验的完美候选。

## 你喜欢哪种口味的 Pi？

让树莓派跑起来相当直接：先买任意一款可用的[硬件](https://www.raspberrypi.org/products/)，然后安装你选的操作系统。说到操作系统，可选的范围非常广。你可以用官方支持的 [Raspberry Pi OS](https://www.raspberrypi.org/software/)，也可以完全换一个，比如任何其他兼容的 Linux 发行版。常见的替代方案是 [Ubuntu for Raspberry Pi](https://ubuntu.com/raspberry-pi)，当然还有[其他选择](https://www.raspberrypi.org/software/operating-systems/)。

本文假设你已经有一台树莓派，并且已经装好能运行 Linux 操作系统。接下来，我们会把你的树莓派连接到一个免费的 Grafana Cloud 账号，用来收集和可视化系统指标。Grafana Cloud 是开始观测指标、日志、追踪并创建仪表盘的最简单方式。当你[注册一个 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user)，可以永久免费获得以下全部内容：

- 10000 条 Prometheus 或 Graphite 指标的 series
- 50GB 日志
- 500 VUh 的 k6 测试额度
- 指标与日志保留 14 天
- Synthetic monitoring（合成监控）
- 最多 3 个团队成员的访问权限

账号还附带 14 天的 [Grafana Cloud Pro](https://grafana.com/products/cloud/pricing/) 免费试用，它提供更高的存储上限，以及一系列面向团队协作的高级功能，比如更长的数据保留期、高级认证、报表和使用洞察。14 天结束后，你可以决定是否付费继续使用升级后的 Pro 套餐，或者自动转为免费套餐——免费套餐依然相当不错。

我们开始吧。

## 注册 Grafana Cloud

要注册 Grafana Cloud 账号：

1. 打开 [https://grafana.com/products/cloud/](https://grafana.com/products/cloud/)
2. 点击横幅上的 **Start for free**。
3. 按提示完成账号设置，并进入 [Cloud Portal](https://grafana.com/docs/grafana-cloud/cloud-portal/)。

## 配置预置仪表盘

Grafana Cloud 自带一个预置仪表盘库，以及成套的指标和告警规则，它们被打包成「集成（integration）」，让各种系统和服务的监控变得更容易。

要安装 Linux Server 集成（它能让 Grafana Cloud 接收树莓派发来的指标）：

1. 登录 [Grafana.com](https://grafana.com/) 进入 [Cloud Portal](https://grafana.com/docs/grafana-cloud/cloud-portal/)，点击 Grafana 卡片里的 **Log In**（如果你不是刚注册完就操作的话）。

2. 第一次从 Cloud Portal 登录 Grafana 时，会自动进入 **Walkthrough**。
3. 如果这不是你第一次登录，就把鼠标悬停在左栏的 **Integrations** 图标上（图标是一个闪电），然后点击 **Walkthrough**。

4. 你会看到可用[集成](https://grafana.com/docs/grafana-cloud/integrations/#currently-available-integrations)的列表。选择 **Linux Server**，然后滚动到列表底部点击 **Next step**。

5. 要安装 Linux 集成，你必须先在树莓派上安装并配置 **Grafana Agent**。在 Choose your OS 下点击 **Other Distribution**，按给出的说明操作。这些说明还会帮你生成 agent 配置文件。

   > ***注意：*** *在树莓派上，你可能需要把命令里出现的 `amd64` 替换成 `armv6`、`armv7` 或 `arm64`，具体取决于你用的是哪款树莓派，以及操作系统是 32 位还是 64 位。一般来说 64 位系统可以用 `amd64`。各型号树莓派使用哪种 Arm 架构，可以看这个[维基百科页面](https://en.wikipedia.org/wiki/Raspberry_Pi#Specifications)的列表。*

6. 你输入的最后一条命令会在树莓派上把 agent 跑起来。
7. agent 安装完成并运行后，点击 **Check Connection** 确认它正在正常向 Grafana Cloud 发送指标。等一切跑通之后，你可能会想[把 agent 配置成服务](https://grafana.com/docs/grafana-cloud/agent/agent_as_service/)，这样系统每次启动就不用再从命令行手动拉起它。
8. 如果指标已经在接收，你会收到一条通知。点击 **Next**。

9. 点击 **See the dashboard** 查看你的仪表盘列表。

10. Linux 服务器仪表盘叫 **Nodes**，点击它打开。

{{< figure src="/images/posts/grafana/582-how-to-connect-and-monitor-your-raspberry-pi-with-grafana-cloud/01-pi-pipeline.svg"
    caption="树莓派上的 Grafana Agent 负责采集并 remote_write 到 Grafana Cloud 的托管 Prometheus/Loki，预置的 Nodes 面板再从这里查询。" >}}

> 💡 **译注**：这里的「集成」不只是一个仪表盘模板，它同时下发了三样东西：Grafana Agent 的采集配置（抓取哪些 exporter 指标）、`remote_write` 的目标与凭据、以及配套的面板与告警规则。正因为配置由云端生成，树莓派侧才只需要装一个 agent 而不必手写 Prometheus 的 scrape 配置；代价是采集项被集成限定住了，想加自定义指标还是得自己改 agent 配置。

## 小结

树莓派的灵活性正是它适合折腾家庭项目的原因。而说到监控它，结论也一样：可选方案太多了。但过多的选项和配置无疑让这件事变得令人生畏，尤其当你的最终目的并不是监控树莓派本身，而是拿它去做别的事——比如搭一套[酸种酵头监控系统](https://grafana.com/blog/2020/06/17/how-to-monitor-a-sourdough-starter-with-grafana/)。

所以，虽然配合 Grafana Cloud 使用 [agent 和集成](https://grafana.com/docs/grafana-cloud/quickstart/agent_linuxnode/)并非监控树莓派的唯一方法——特别是当你已经相当熟悉 Grafana 和 Prometheus 生态时——但它确实比自建整套栈更简单、更快，就像这篇[替代指南](https://grafana.com/docs/grafana-cloud/quickstart/noagent_linuxnode/)展示的那样。举例来说，如果你想在不使用 agent 和 Linux 集成的情况下监控机器，你得：

1. 找到适合你操作系统的 Prometheus 发行包。
2. 自己安装并配置 Prometheus。
3. 找到适合你的机器和操作系统的 exporter。
4. 安装并更新你的 Prometheus 配置。
5. 手动配置 Prometheus 的 `remote_write` 来连接 Grafana Cloud。
6. 创建仪表盘和可视化，从你的数据源里查询。

简而言之，当你在 Grafana Cloud 里安装 Grafana Agent 和 Linux 节点集成时，配置、指标采集、指标推送和仪表盘都替你做好了，而且我们一直在努力把流程做得更简单。这样你就能省下更多时间，专注于你为树莓派准备的那些酷点子！

---

## 总结

- **托管路线省掉的是「胶水」**：agent 由云端配置驱动，采集项、remote_write 目标、面板规则一次下发，树莓派侧只剩装和跑。
- **ARM 架构是树莓派唯一的额外坑**：`amd64` 在 32 位系统上不可用，要按型号换成 `armv6`/`armv7`/`arm64`，装错了 agent 起不来。
- **先验证连通性再谈面板**：`Check Connection` 通过说明指标已进入托管 Prometheus；这一步不过，看板一定是空的。
- **建议尽早配成系统服务**：命令行手动启动的 agent 重启即失效，长期监控必须让它随系统自启。
- **代价是灵活性**：集成限定了采集内容，要加自己的指标仍需改 agent 配置，这一点与自建 Prometheus 并无本质区别。
- 一句话：这条路把「搭一套 Prometheus 栈」压缩成了「装一个 agent」，适合把树莓派当传感器而不是当监控系统本身。
