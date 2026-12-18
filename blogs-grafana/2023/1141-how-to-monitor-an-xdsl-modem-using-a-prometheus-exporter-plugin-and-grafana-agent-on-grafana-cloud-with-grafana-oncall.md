# 如何用 Prometheus Exporter 插件和 Grafana Agent，在 Grafana Cloud 上配合 Grafana OnCall 监控 xDSL 调制解调器

> 原文标题：How to monitor an xDSL Modem using a Prometheus Exporter plugin and Grafana Agent on Grafana Cloud with Grafana OnCall
> 原文链接：https://grafana.com/blog/how-to-monitor-an-xdsl-modem-using-a-prometheus-exporter-plugin-and-grafana-agent-on-grafana-cloud-with-grafana-oncall/
> 发布日期：2023-03-18

---

## 核心要点

- 家用 xDSL 调制解调器只有 60 MB 内存、装不下任何采集程序，但可以通过 SSH 读取 `/proc/tc3162/*` 里的芯片级 DSL 统计。
- 作者的 xdsl-exporter 用两套库拼起来：`go-dsl` 读 SNR / 比特加载等线路指标，重构后的 `rtop` 读 CPU、内存、网络、文件系统。
- 数据链是 SSH → exporter 的 `:9090/metrics` → Grafana Agent 每 15s 抓取 → Grafana Cloud Hosted Prometheus。
- SNR Margin 低于 8 dB 就告警，通过 Grafana OnCall 推到 Telegram，几分钟内配完，不需要自建 Alertmanager。
- 项目仍是 PoC：已知 SSH 连接会断、`info` 指标的 version label 为 null，官方建议把 `Idle Timeout` 设为 0。

## 导读

这是一篇「折腾型」实战：家里宽带老是掉线，与其打电话跟 ISP 扯皮，不如把调制解调器的物理层指标抓出来做证据。难点在于设备资源极度受限——没有磁盘空间装 collector，连 node-exporter 这种「轻量」方案都跑不起来，只能借 SSH 到 `/proc/tc3162/*` 这个伪文件系统里取数。作者从二进制字符串里逆出芯片接口，用 `go-dsl` 与 `rtop` 拼出一个 exporter，再用 Grafana Agent 推到 Grafana Cloud，最后用 OnCall 把 SNR 劣化变成一条能看、能确认、能结单的告警。读完你能照抄整套链路，也能理解「agentless 采集」在受限设备上的取舍。

---

硬件会坏，就像心会碎一样——两者都可能源于复杂的状况。最近我不得不应付很多次短暂的断网，而且很难判断到底是什么导致的：是我的网络服务提供商（ISP），还是我那台又旧又锈的调制解调器撑不住家里的全部流量了？

从劣质线缆设计到恶劣天气，任何因素都可能抬高噪声比——尤其当你的数字数据像我的 xDSL 一样，跑在老旧的铜质电话线上时。

在我工作的公司 Trendyol（一家电商平台），我们几乎每天每小时都在用自建的 [Grafana](https://grafana.com/oss/grafana)。有天早上洗澡时我冒出个念头：为什么不把调制解调器上的 xDSL 指标抓出来，这样就能真正确定它到底怎么了？

我之前从没用过 [Grafana Cloud](https://grafana.com/products/cloud/)，但我觉得这是个绝佳的试用机会（而且它是[免费](https://grafana.com/auth/sign-up/create-user)的！）。通过观察数据，我能更细致地盯住调制解调器状态，也能快速发现异常。灵感之一来自 Matthew Helmke 那篇很棒的博客[《我如何用 Grafana Cloud 和 Prometheus 监控我的 OpenWrt 路由器》](https://grafana.com/blog/2021/02/09/how-i-monitor-my-openwrt-router-with-grafana-cloud-and-prometheus/)。

在这篇文章里，我会讲述这 24 小时里发生了什么，以及我最后是怎么做出这个的：

太炫了，对吧？

拿上咖啡，放点喜欢的 lo-fi 音乐，慢慢看。

## 背景知识

在资源受限的设备上开发是件难事，尤其是低端调制解调器这类 RAM、CPU 和存储都很有限的设备。我的 xDSL 调制解调器是 ASUS DSL-AC51，它有「震撼的」60 MB 内存，其中约 95% 常驻占用。很遗憾，由于资源吃紧，在里面装并运行一个程序几乎不可能（如果是 [OpenWRT](https://openwrt.org/start) 就另当别论了）。

现在很多调制解调器——包括我这台——都支持 SSH 和 Telnet，所以我想：为什么不借它把调制解调器的全部指标抓出来？我知道可以很方便地通过协议发命令，再把结果解析成可读格式。那如果把这些人类可读的格式转成 Prometheus 能读的格式呢？嗯……听着就很香！

## 开始动手

通常我开始一个项目时，会先 Google 一下我的想法，看看有没有人做过类似的事，但这次没找到多少。于是我决定，下一步先搞清楚我的调制解调器是怎么读出 DSL 统计、再打印到管理界面上的。我在 Super User 上找到一个很具体的答案，[讲的是如何在基于 Linux 的 DSL 调制解调器上访问 SNR 诊断信息](https://superuser.com/a/1259937/976105)。作者 Jono 注意到有个叫「spectrum」的应用，我就从这里入手。

旁注：如果你要跟着做这个项目，请在调制解调器管理页面上启用 SSH。另外最好创建一个 RSA key。

1. SSH 登录调制解调器：`$ ssh 192.168.1.1`
2. 运行 ps 命令：`$ ps auxw`
3. 会看到一个叫「spectrum」的进程

我需要搞明白 spectrum 是怎么工作的：它在底层调用了哪个二进制？它怎么和固件交互？

我在 GitHub 上找到了自己的开源固件 [asuswrt-rt](https://github.com/smx-smx/asuswrt-rt)，然后搜索「spectrum」这个关键字。我在前端代码里找到了一些文件名，位于 [Main\_Spectrum\_Content.asp](https://github.com/smx-smx/asuswrt-rt/blob/81404a37312b7707c29de12c3a38ef7e50eea3c8/filesystem/boaroot/cgi-bin/Main_Spectrum_Content.asp#L28-L30)，它们大多以 `/var/tmp/spectrum-*` 为前缀。我执行了 `$ ls /var/tmp`，但在我的文件系统里找不到这些文件。也许它们被回收了，或者我有权限问题——我不确定。我只确定一件事：我离答案更近了。

仓库里还有个脚本 [filesystem/usr/script/check\_spectrum.sh](https://github.com/smx-smx/asuswrt-rt/blob/81404a37312b7707c29de12c3a38ef7e50eea3c8/filesystem/usr/script/check_spectrum.sh)。它做的事很简单：检查守护进程是否在跑，如果没跑就执行 `/userfs/bin/spectrum &`。

我的下一步是跳到源码 `./filesystem/userfs/bin/`，找到并下载「spectrum」。

我执行 `$ strings ~/Downloads/spectrum` 检查二进制里的硬编码字符串，然后看到了非常有价值的东西！

```
cat /proc/tc3162/adsl_showbpc_us > /var/tmp/spectrum-bpc-us
cat /proc/tc3162/adsl_showbpc_ds > /var/tmp/spectrum-bpc-ds
cat /proc/tc3162/vdsl_showbpc_us > /var/tmp/spectrum-bpc-us
cat /proc/tc3162/vdsl_showbpc_ds > /var/tmp/spectrum-bpc-ds
cat /proc/tc3162/adsl_showsnr > /var/tmp/spectrum-snr
cat /proc/tc3162/vdsl_showsnr > /var/tmp/spectrum-snr
```

天哪！spectrum 其实就是一个简单的守护进程，一个包在 `$ /proc/tc3162/*` 命令外面的壳。那 `tc3162` 是什么？[TC3162](http://en.techinfodepot.shoutwiki.com/wiki/TrendChip) 是 TrendChip 的 ADSL2/2+ SoC 处理器，一个用于 ADSL 宽带接入网关的高度集成方案。此时我迫不及待想在 `/proc/tc3162` 下执行 `ls`，看看能挖到什么金子。下面是这颗芯片暴露给内核的一些配置和数值：

这就是 TC3162 固件的伪文件系统，我们可以读取它并提取指标。注意这些文件并不是可执行文件。不过因为我不熟悉内部机制，我猜是 TC3162 芯片执行了某些命令，并把结果作为输出写进这个目录。

你是不是和我想的一样？来抓它们！

在专门为 TC3162 写一个自定义 scraper 之前，我想先在整个 GitHub 上搜一下，看是否已经有库处理这类东西。我想找一个更通用、支持更多厂商的方案。用 [GitHub Code Search](https://cs.github.com/) 我直接查了 `"/proc/tc3162/vdsl_showsnr"`。看看我搜到了什么：

对！我跳进[实际项目](https://github.com/janh/go-dsl)，它在 Mozilla 旗下开发、由 Jan Hoffmann 编写，带一个 xDSL Stats Parser。它的说明写着：「go-dsl 是一个读取基础 xDSL 统计数据的库，也包括 bitloading、SNR、QLN 和 Hlog 数据，并支持多种调制解调器。」我不确定它最初的用途，但它跑在 `3e8.eu/go/dsl`。

我的下一步是找一个 exporter，用来抓 CPU、MEM、网络和文件系统指标。我搜了 `ssh exporters`，落到 Grafana 社区的一页：[《Remote Server Monitoring over SSH》](https://community.grafana.com/t/remote-server-monitoring-over-ssh/64281)。作者 Dennis Hoer 提到一个叫 **[rtop](http://www.rtop-monitor.org/)** 的工具，并解释说它是「一个简单、无 agent 的远程服务器监控工具，跑在纯 SSH 上。它不需要在被监控服务器上安装任何软件，工作方式是建立一个 SSH 会话，在远程服务器上执行命令来收集系统指标」。

不过出于种种原因，它并不是我这个项目需要的那把翻盘点。

接下来我有两条路：去 GitHub 的汪洋里再找一个类似项目，或者从零重构整个代码库、维护自己的 fork。我决定做一次小型外科手术——重构。我本来觉得 [node-exporter](https://github.com/prometheus/node_exporter) 是完美选择，但不幸的是它[并不支持](https://github.com/prometheus/node_exporter/issues/2457)远程 SSH，而我又无法在调制解调器上装任何二进制，因为根本没有磁盘空间。

## 实现

要继续推进，我得从零写一个 Prometheus Exporter。Prometheus Exporter 弥补了 Prometheus 与那些不以 Prometheus 格式暴露指标的应用程序之间的鸿沟。一旦你暴露一个 `/metrics` 端点，就能把应用的指标导出、导入到 Prometheus。这样你就能用任何方式采集任何想要的指标。（如果你需要，这里有一份[编写 Prometheus Exporter 的指南](https://prometheus.io/docs/instrumenting/writing_exporters/)。）

#### 引入 go-dsl

第一步是引入 **go-dsl**。它设计得很好，初始化客户端很容易。我在 main.go 里引入了所有客户端：

```
_ "3e8.eu/go/dsl/broadcom"
_ "3e8.eu/go/dsl/draytek"
_ "3e8.eu/go/dsl/fritzbox"
_ "3e8.eu/go/dsl/lantiq"
_ "3e8.eu/go/dsl/mediatek"
_ "3e8.eu/go/dsl/sagemcom"
_ "3e8.eu/go/dsl/speedport"
```

给 **go-dsl** 客户端提供必要配置之后，你只需按下面这样拿到当前数据：

```
if err := e.dsl.UpdateData(); err != nil {
    return err
}

status := e.dsl.Status()
```

用 **status** 结构体访问所有当前数据。

#### 重构 rtop

我花了将近半天时间来重构 **rtop**，让它能作为依赖使用、并在初始化时带上可配置项。我还改了一堆东西以保持向后兼容：对 Go modules、包系统做了明显调整，修了些小 bug，补上缺失的 fallback 命令，用 <https://charm.sh/> 做渲染，等等。（你可以[在这里](https://github.com/Dentrax/rtop/commit/65d9232dd7e995329b13c311918fadb6d073f013)找到这次重构的提交。）

结果是：

```
8 files changed, 808 insertions(+), 433 deletions(-)
```

现在它可以作为公共库使用了。

#### 初始化 Prometheus Exporter

我基本遵循了[用 Prometheus 客户端库给代码打点的一般规则](https://prometheus.io/docs/practices/instrumentation/)，并把项目初始化成 **[cobra](https://github.com/spf13/cobra)** 应用，以便更好地管理命令与参数。然后我用 [exporter-toolkit](https://github.com/prometheus/exporter-toolkit) 库来做一个有韧性的 Web 服务器。[client\_golang](https://github.com/prometheus/client_golang) 包是另一个必备的核心库。[common](https://github.com/prometheus/common/) 包则是配置管理、日志、路由等场景的正解。（一个很好的起步参考是 [minecraft-prometheus-exporter](https://github.com/dirien/minecraft-prometheus-exporter)，由 [Engin Diri](https://twitter.com/_ediri) 创建。）

在初始化 **rtop** 和 **go-dsl** 客户端之后，我就能在真正的 exporter 逻辑里用它们了。以下是我采取的步骤：

#### 1. 定义指标

```
var uptime *prometheus.Desc
uptime = prometheus.NewDesc(
         prometheus.BuildFQName(Namespace, SubsystemDsl, "uptime"),
         "Uptime of the DSL modem.",
         []string{"uptime"},
         nil,
        ),
```

#### 2. 描述指标

```
func (e *Exporter) Describe(descs chan<- *prometheus.Desc) {
descs <- e.uptime
}
```

#### 3. 采集指标

```
func (e *Exporter) Collect(metrics chan<- prometheus.Metric) {
metrics <- prometheus.MustNewConstMetric(e.uptime, prometheus.UntypedValue, 1, "my_status")
}
```

你想定义多少指标都行。在 `main()` 函数里，基本上是后台跑一个 Web 服务器、用 `prometheus.MustRegister(exporter)` 把 exporter 注册给 Prometheus，并处理中断信号、客户端初始化和日志接口。

就这样！写 exporter 就是这么简单。感谢 Prometheus 团队打造了这么好的开发者体验。源码见本文末尾。

## 配置

我们的 exporter 怎么和调制解调器通信？当然是 SSH！因此我们需要登录调制解调器界面启用 SSH，并设置好我们的新密钥。

#### 在调制解调器上启用 SSH

要做到这点，你需要一台正确配置并正在运行的 xDSL 调制解调器。此外，你应当用 [ssh-keygen](https://www.ssh.com/academy/ssh/keygen) 生成新的 SSH 密钥对，用于免密登录：

```
$ ssh-keygen -t rsa -f ~/.ssh/id_rsa_modem -q -N ''
```

取出你的公钥，粘贴到调制解调器设置里的 **Authorized Keys**：

```
$ cat ~/.ssh/id_rsa_modem.pub
```

另外别忘了把 **Idle Timeout** 设为 0，因为 **go-dsl** 目前还不支持自动重连。

当前支持的客户端有：Broadcom、DrayTek（Telnet）、FRITZ!Box、Lantiq、MediaTek、Sagemcom 和 Speedport。

#### 准备你的 Grafana Cloud 账号

如果你还没有 [Grafana Cloud](https://grafana.com/docs/grafana-cloud/quickstart/) 账号，需要先[注册一个](https://grafana.com/auth/sign-up/create-user)，再按指引完成配置。

另一个重要步骤是在 Grafana Cloud 上创建一个 Prometheus 实例。在左侧栏找到 **Integrations and Connections** 标签，进入 **Hosted Prometheus metrics** 服务。确认转发方式选择的是 **Via Grafana Agent**。

生成你的 **API key**，存到安全的地方。同时复制 **Remote write endpoint**，后面会用到。

选好平台之后，就可以从那里下载 Grafana Agent 二进制。另外别忘了给 GitHub 上的 [grafana/agent](https://github.com/grafana/agent) 点个星！

#### 准备 Grafana Agent

你需要准备一个配置文件交给 agent：

```
metrics:
  wal_directory: /tmp/grafana-agent-wal
  configs:
    - name: integrations
        remote_write:
              - basic_auth:
                    password: $API_KEY
                    username: $USERNAME
              url: $REMOTE_WRITE_ENDPOINT
       scrape_configs:
             - job_name: integrations/xdsl
               metrics_path: /metrics
               scrape_interval: 15s
               static_configs:
                     - targets: ['localhost:9090']
server:
  http_listen_port: 12345
  log_level: debug
```

你应该按自己的配置定制这些变量——把环境变量替换成实际值即可。请注意 **xdsl-exporter** 在 `9090` 端口的 `/metrics` 端点暴露指标。把上面的配置保存为 `config.yml`。

## 让它跑起来

是时候把抽象工作变成可触摸的东西了。我们要运行 exporter，然后在 Grafana Cloud 上看到所有指标。

**前置条件**

- [Go](https://go.dev/dl/)
- [Grafana-Agent](https://github.com/grafana/agent/releases)

首先运行 **xdsl-exporter**：

```
$ git clone git@github.com:Dentrax/xdsl-exporter.git
$ cd xdsl-exporter
$ go run . --target-client mediatek_ssh --target-ssh-key-path ~/.ssh/id_rsa_modem
```

然后运行 **grafana-agent**：

```
$ ./agent-darwin-amd64 --config.file config.yml
```

你可以定义一个服务让这些程序在开机后自动启动：`systemsd` 服务、Brew services，或者用启动项来运行脚本。如果你已经有家用服务器，部署会容易得多。

#### 在 Grafana Cloud 上创建 xDSL Exporter 仪表盘

要创建新仪表盘，前往 <https://USERNAME.grafana.net/dashboards>。点击 **New** 并选择 **Import**。从[这里](https://grafana.com/grafana/dashboards/16838-dsl/)下载 JSON 文件并导入。

起飞时刻！打开你的 xDSL 仪表盘，应该能看到类似这样的东西：

如果你对 xDSL 术语稍有了解，我已经能看到你脸上的笑容了！最重要的几个值是 SNR Margin、Line Attenuation 和丢包（CRC、FEC）。把它们放在一起可视化真的很有用。

下图是整条链路的形态：

![xDSL 监控数据链路：exporter 通过 SSH 读取 TC3162 芯片暴露的 /proc 数据，转成 Prometheus 指标，由 Grafana Agent 每 15s 抓取并 remote_write 到 Grafana Cloud。](/images/posts/grafana/1141-how-to-monitor-an-xdsl-modem-using-a-prometheus-exporter-plugin-and-grafana-agent-on-grafana-cloud-with-grafana-oncall/01-flow.svg)

## 附加内容：Grafana OnCall 与告警

第一次探索 Grafana Cloud 时，我注意到 [Grafana 有自己的告警管理系统](https://grafana.com/products/alerting/)。这意味着我不再需要自己维护 AlertManager 了。

我也很喜欢新的 [Grafana OnCall](https://grafana.com/products/oncall/) 管理工具。它配置简单，并能与 Slack、SMS、Telegram、Microsoft Teams 等通知渠道无缝集成。而且它免费！在这个演示里，我们用 Telegram，因为它是我日常用的应用。五分钟就能配好。

#### 初始设置

[Grafana 有官方 YouTube 频道](https://www.youtube.com/c/Grafana)，上面有一些很有用的视频，其中之一是[《On-call management with Grafana OnCall》](https://www.youtube.com/watch?v=f03sDAkFgYM)。建议你在继续之前先看看。

我需要做的是为 [SNR margin](https://networkengineering.stackexchange.com/questions/43791/what-is-snr-margin-and-line-attenuation) 下降创建一条告警。

SNR margin 是指超出可靠通信所需最低强度的额外信号强度，用来保证连接稳定一致。一般建议 SNR margin 至少 6 dB，以确保连接稳定可靠。

在我自己的家庭网络里，我希望这个值至少在 8 以上，因为网络已经开始掉线了。所以我为此专门设了一条告警。

在仪表盘左侧栏点击 **Grafana OnCall** 图标，然后进入 **Integration** 页面定义新集成。

这一步你应该配置 Grafana Alerting 集成。接着点击 **New integration for receiving alerts** 按钮打开 **Create Integration** 页面。

几秒后，右侧会弹出一个窗口。记下 webhook URL 备用。读完说明后点击 **Open Escalations Settings** 按钮。

用这个标签页创建一个 **New escalation chain**。我把自己的命名为「xDSL」。

创建完新的升级链后，进入 **ChatOps** 标签页。这个演示里我选了 Telegram，但你也可以选择其他通知方式。点击 **Connect Telegram Channel** 按钮，会弹出这个窗口：

很酷，对吧？Grafana 的引导做得非常好。

完成全部九个步骤后，回到 **Integrations** 标签页，把你的 Telegram 加到升级链里：

准备好之后发一条测试通知。如果你成功在频道里收到它，那就该定义新告警了。

#### 定义一条简单告警

Grafana 有一个视频叫[《How to create an alert in Grafana》](https://www.youtube.com/watch?v=h2daQ8mQ2pM)，可以在继续之前看看。

在 Grafana 仪表盘上，点击左侧栏的 **Alerts** 图标。要定义一条简单告警规则，点击 **New Alert Rule** 按钮。记住我们用的是 **Grafana Managed Alerts**，所以要选这一项。然后选正确的 **Prometheus Data Source**。

我会用 `xdsl_dsl_snr_margin_downstream` 这个指标来检查 SNR Margin 是否降到 8 以下。目前每 `1m` 评估一次、持续 `5m` 就够了。

由于这个指标在 `dsl` 子命名空间下，我给它建了一个 `DSL Monitoring` 组。你也可以为 `rtop` 子命名空间的指标另建一个 `RTOP Monitoring`。填上 Dashboard UID 和 Panel ID 会提升体验，让人从事件通知一键跳到对应仪表盘。最后，记得给告警写一个清晰的 **Summary**。

保存、退出，然后等告警……

成功了！效果非常好！

在刮风下雨的日子里，SNR Margin 会掉到 7 这么低，网络中断就不可避免了——而那正是这么一个日子。

收到告警后，点击 **Acknowledge** 按钮，表示你已经收到并理解了告警、正在采取行动。现在打电话给 ISP 说：「嘿，由于 DSL 线路噪声非常不稳定，我没法在家办公了。能不能帮我调一下线路参数？」

等他们采取必要措施、刷新了你的网络线路之后，点击 **Resolve** 按钮。

## 收尾

从零实现一个 Prometheus Exporter 对我来说非常有趣。而当我能把自己暴露的指标在 Grafana 仪表盘上画出来时，我成了世界上最快乐的人。现在我可以非常清楚地看到调制解调器上发生的一切，遇到网络问题时也能准确地把情况传达给 ISP。

回顾这个项目可以怎么改进，我觉得用预定义的告警配置文件会更好维护。定义告警很有趣，但一条条手工建并不可持续。补一些单元测试也不错。

还有一些已知问题，比如 SSH 连接会掉、*info* 指标里的 version label 是 *null*。我也很期待支持带 ONT/GPON 监控的光纤调制解调器。这个 PoC 项目还是个宝宝，欢迎贡献。

如果你喜欢这个项目、想给我点赞，请在 [GitHub](https://github.com/Dentrax/xdsl-exporter) 上给它一个 ⭐️——也别忘了分享。（想了解我的其他项目，可以在 [Twitter](https://twitter.com/furkanturkaI) 关注我。）我期待你的反馈，随时 ping 我。祝你度过安全而高效的一天！

> 💡 **译注**：为什么这类设备必须走「agentless + SSH」而不是装 node-exporter？因为 exporter 的定位是*旁路进程*——它跑在能跑 Go 二进制的机器上（这里是一台旧笔记本或家用服务器），只把被监控设备当成「能执行命令的黑盒」。好处是零侵入、无需磁盘空间；代价是每次都开 SSH 会话、解析纯文本输出，指标粒度受限于 `/proc` 里有什么，且连接稳定性要自己兜。这也解释了文中两个坑：SSH 会断（所以 `Idle Timeout=0`）、`info` 指标 label 为 null（`strings` 逆出来的字段并非都有值）。

*想把你的 Grafana 故事和仪表盘分享给社区？给我们写信：[stories@grafana.com](mailto:stories@grafana.com)。*

---

## 总结

- **受限设备上的采集范式**：不装 agent，用 SSH + `/proc/tc3162/*` 这种芯片级伪文件系统取数；exporter 跑在旁路机器上，把解析结果转成 Prometheus 指标。
- **两库分工要清楚**：`go-dsl` 负责 DSL 物理层（SNR、bitloading、QLN、Hlog），`rtop` 负责主机资源（CPU/MEM/网络/文件系统）；两者都通过同一条 SSH 通道工作。
- **链路是标准的 pull → push**：Agent 每 15s 抓 exporter 的 `:9090/metrics`，再 `remote_write` 到 Grafana Cloud，云侧负责存储与看板。
- **告警的关键阈值是 SNR margin**：低于 6 dB 通常就不稳，作者把自家阈值设到 8 dB，为天气劣化留出提前量；配合 OnCall 的 Acknowledge / Resolve 形成闭环。
- **别把它当生产方案**：这是 PoC，SSH 断连、label 缺失、无单测都是已知债；真要用，先把告警配置文件和重连逻辑补上。
- 一句话概括：当设备小到装不下采集器时，「SSH 进去读 `/proc`」依然是最省事的可观测性入口。
