# 如何用 Grafana Cloud 监控一辆 Tesla

> 原文标题：How to monitor a Tesla with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-monitor-a-tesla-with-grafana-cloud/
> 发布日期：2022-06-03

---

## 核心要点

- 整条链路是「Tesla → TeslaFi → Raspberry Pi 上的 teslafi_exporter → 本机 Prometheus → remote_write → Grafana Cloud Prometheus → Grafana 面板」，车本身不直连 Grafana。
- 硬件只要 Raspberry Pi 3 及以上（作者用 1GB 内存的 3 代跑通），存储建议 32GB 以上；Prometheus 用的是 `v2.34.0` 的 armv7 版本。
- TeslaFi 的 API token 是唯一凭据：登录后在 API 页面创建 token，只复制 `Current Token` 那串字符，不要整条链接。
- `prometheus.yml` 里必须同时配好 `scrape_configs`（指向 Pi 的 `9998` 端口）和 `remote_write`（指向 Grafana Cloud 的 Remote Write Endpoint），缺一不可。
- remote_write 的用户名是 Cloud 后台的 `Username/Instance ID`，密码要新生成一个带 **Admin access** 的 API Key，而不是登录密码。
- Grafana Cloud 侧不需要在 Pi 上额外装 Grafana：Pi 只负责采集和转发，出图全在云端完成。

## 导读

这是一位 Grafana Labs 售前工程师的业余项目记录：他买了一辆 Tesla Model 3，发现 TeslaFi 提供了可用的 API，于是想看看能不能把充电状态、OTA 升级结果、当月行驶里程这些数据画进 Grafana。答案是能，但要绕一道——车的数据先进 TeslaFi，再由一台树莓派上的 exporter 变成 Prometheus 指标，最后 remote_write 到 Grafana Cloud。文章是一份可照抄的 step-by-step 指南，包含完整的 `systemd` unit、`prometheus.yml` 和踩坑点。适合想练手「非标准数据源如何接入 Prometheus」的读者。

---

我加入 Grafana Labs 的主要原因之一，是 Grafana 能覆盖的使用场景和目标实在太广。你不仅可以用它[监控 Kubernetes 环境](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt?)，或者在同一个视图里同时看 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 的指标、[Jaeger](https://grafana.com/go/webinar/introduction-to-distributed-tracing/?pg=blog&plcmt=body-txt) 的 trace、[Elasticsearch](https://grafana.com/blog/2021/07/29/how-were-working-with-the-elastic-team-to-make-the-elasticsearch-data-source-for-grafana-even-more-powerful/?pg=blog&plcmt=body-txt) 的日志；它还能帮你[维持一个蜂群的健康](https://grafana.com/go/grafanaconline/2020/whats-the-bee-weather-how-to-correct-particulate-matter-readings-in-grafana-of-course/?pg=blog&plcmt=body-txt)，或者[跑 Doom](https://grafana.com/blog/2022/03/31/can-grafana-run-doom/?pg=blog&plcmt=body-txt)。秉持 Grafana 所信奉的 Big Tent 哲学（我们那档新[播客](https://grafana.com/blog/2022/04/04/welcome-to-grafanas-big-tent-a-podcast-about-people-community-tech-and-tools-around-observability/?pg=blog&plcmt=body-txt)的名字也来源于此），可能性是无穷的。

这也正是本文的灵感来源。

多年来我一直想拥有一辆 Tesla。这个品牌所承载的创新与技术令人惊叹，也一直吸引着我。幸运的是，去年夏天在全球最火热的汽车市场里，我偶然入手了一辆 Tesla Model 3。用下来的体验是——好玩、快、以及蠢（当我老婆坐在副驾、而我能开启放屁模式时，我会怀疑自己为什么买了这辆车）。

*原文配图：作者的 Tesla Model 3。*

时间快进到今年三月，我以高级解决方案工程师的身份加入 Grafana。我迫切想更深入地了解 Grafana，又发现 Tesla 的 API 是开放可用的，觉得这是个不错的学习机会。而且，把能采集到的各种使用洞察都看一眼，应该挺有意思——从 OTA（over-the-air）升级有没有成功，到跟踪充电状态、上个月开了多少英里、有没有哪扇门忘了锁，等等。

现在我想把这段经验分享给现在或未来的 Tesla 车主。

（如果想看另一种用 Grafana 分析电动车数据的做法，[可以看看 Ed Welch 是怎么折腾他的 Nissan Leaf 的](https://grafana.com/go/grafanaconline/2020/nissan-leaf-cloud-all-the-things/?pg=blog&plcmt=body-txt)。）

## 你需要准备什么

- 一台 Raspberry Pi 3 或更高版本（我用的是只有 1GB 内存的 3 代，没有任何问题；存储建议 32GB 以上），以及操作这台 Pi 所需的配件，比如鼠标/键盘等。
- 装好并可用的软件：

  - 已安装 Raspberry Pi OS
  - Git
  - `./setup.sh`
  - wget
- 一辆 Tesla
- 一个 [TeslaFi 账号与订阅](https://teslafi.com/)

另外还需要：

- 一个 [Grafana Cloud 账号](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)
- [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)（装在树莓派本地）
- 这个 [teslafi_exporter](https://github.com/neredera/teslafi_exporter)

## 第 1 步：在 Grafana Cloud 上准备好 Grafana 和 Prometheus

首先，在 Grafana Cloud 上开一个账号，这样才能可视化 Tesla 的数据。（已有账号可以跳过；没有的话，[在这里免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。）

等 Grafana Cloud 里的 Prometheus 和 Grafana 都跑起来了，就可以专心搞树莓派和 TeslaFi 的数据采集了。

## 第 2 步：在树莓派上本地安装 Prometheus

如下图所示，你还需要在 Pi 上跑一个 Prometheus 实例。数据先落到本机实例，再通过 `remote_write` 发到 Grafana Cloud 里那个更大、高可用、更稳定的 Prometheus 实例。

![数据路径：TeslaFi 轮询车辆状态并通过 HTTP 暴露指标，Pi 上的 Prometheus 抓取 exporter 的 9998 端口，再用 remote_write 把样本推给 Grafana Cloud 的 Prometheus，Grafana 从云端查询出图。Pi 只承担采集与转发，不落长期存储。](/images/posts/grafana/936-how-to-monitor-a-tesla-with-grafana-cloud/01-metrics-path.svg)

先要能通过 ssh 或直接操作访问 Pi 的命令行。我的 Pi 没有接有线键盘和外接显示器，所以是用 headless 方式配好 ssh 的。我是照着[这篇文章](https://desertbot.io/blog/headless-raspberry-pi-3-bplus-ssh-wifi-setup)弄起来的。

安装 Prometheus 可以直接从[官网](https://prometheus.io/download/)下载。注意下载与你的 Pi 兼容的版本。我这台是较老的 32 位型号，所以装的是 armv7。接下来的几步基于这份[有用的指南](https://pimylifeup.com/raspberry-pi-prometheus/)。

先执行：

```
sudo apt-get update

wget https://github.com/prometheus/prometheus/releases/download/v2.34.0/prometheus-2.34.0.linux-armv7.tar.gz
```

然后解压：

```
tar -xzvf prometheus-2.34.0.linux-armv7.tar.gz
```

重命名目录：

```
 mv prometheus-2.34.0.linux-armv7/ prometheus/
```

创建 service 文件：

```
sudo vi /etc/systemd/system/prometheus.service
```

把下面内容写进文件：

```
[Unit]
Description=Prometheus Server
Documentation=https://prometheus.io/docs/introduction/overview/
After=network-online.target

[Service]
User=pi
Restart=on-failure

ExecStart=/home/pi/prometheus/prometheus \
  --config.file=/home/pi/prometheus/prometheus.yml \
  --storage.tsdb.path=/home/pi/prometheus/data

[Install]
WantedBy=multi-user.target
```

按 `esc` 保存文件，然后输入 `:wq!`。

现在可以启用这个服务了。

```
sudo systemctl enable prometheus
```

再启动 Prometheus。

```
sudo systemctl start prometheus
```

查看 Prometheus 是否在运行：

```
sudo systemctl status prometheus
```

你应该会看到类似这样的输出：

*原文配图：`systemctl status prometheus` 的输出，显示 active (running)。*

你也可以访问 `9090` 端口的 Web UI 来确认 Prometheus 在跑，也就是 **`your_pi_IP_address:9090`**。

按 **CTRL + C** 可以退出这个输出视图。

现在可以先把 Prometheus 停一下。

`sudo systemctl stop prometheus`

## 第 3 步：配置 [teslafi_exporter](https://github.com/neredera/teslafi_exporter)

为 teslafi 建一个目录：

```
mkdir teslafi
cd teslafi
```

然后克隆 teslafi_exporter 仓库：

```
git clone https://github.com/neredera/teslafi_exporter.git
```

接下来，你需要去 TeslaFi 拿 API token。虽然也有办法直接访问 Tesla 的 API，但走 TeslaFi 更省事。

登录后可以在[这里](https://teslafi.com/api.php)访问 TeslaFi 的 API 页面。如果还没有 token 就创建一个，然后复制 `Current Token` 对应的那串数字/字母，不要复制整条链接，也不要复制页面上更靠下的内容。（文中给出的这个是示例，仅供参考。）

*原文配图：TeslaFi API 页面上的 Current Token 字段。*

回到命令行，进入 `teslafi_exporter.service` 文件。

```
cd teslafi
cd teslafi_exporter
vi teslafi_exporter.service
```

`teslafi_exporter.service` 文件里你需要改三处：`WorkingDirectory` 和 `ExecStart` 里的文件路径，以及刚从 TeslaFi 拿到的 token。把 token 粘到 `enter_token_here` 的位置。配置看起来应该像这样（token 已替换）：

```
[Unit]
Description=Prometheus exporter for TeslaFi
After=multi-user.target

[Service]
Type=simple
User=teslafi_exporter
WorkingDirectory=/home/pi/teslafi/teslafi_exporter
ExecStart=/home/pi/teslafi/teslafi_exporter/exporter.py --teslafi_api_token enter_token_here
StandardInput=tty-force

[Install]
WantedBy=multi-user.target
```

保存文件：

`Esc` 然后 `:wq!`

## 第 4 步：配置 prometheus.yml

最后要处理的是 `prometheus.yml`，它在 `prometheus` 目录下。

在这个 `.yml` 里，你要加一个抓取目标位置，以及一段 `remote_write` 配置，用来把数据发到 Grafana Cloud 的 Prometheus 实例。

最终配置大致如下：

```
vi prometheus.yml

global:
  scrape_interval: 120s
  evaluation_interval: 120s

scrape_configs:

  - job_name: teslafi
    static_configs:
    - targets: ['your_raspberrypi_ip:9998']

remote_write:
- url: https://your_prometheus_url_here
  basic_auth:
    username: your_username_here
    password: your_password_here
```

要拿到 `remote_write` 段所需的 url、用户名和密码，请进入 Cloud 管理后台：**[https://grafana.com/orgs/your_org_name_here](https://grafana.com/orgs/your_org_name_here?pg=how-to-monitor-a-tesla-with-grafana-cloud&plcmt=in-text)**

*原文配图：Cloud 管理后台里的 Prometheus 实例详情入口。*

点击 **Prometheus** → **Details**。

复制 **Remote Write Endpoint**，填进 `prometheus.yml` 配置里的 url 段。

复制 **Username/Instance ID**，填进配置里的 **username** 段。

在 Cloud 管理后台的 **Password/API** Key 处，点击蓝色的 `generate now` 链接。给 API Key 起个名字，并选中 **Admin access**。然后复制这个 API key，填进配置里的 **Password** 段。

现在按 `esc` 然后 `:wq!` 保存配置。

配置部分就完成了！

> 💡 **译注**：为什么要在 Pi 上再跑一个 Prometheus，而不是让 exporter 直接把数据发到 Grafana Cloud？因为 `remote_write` 是 Prometheus 的推送协议，exporter 只会「暴露一个 `/metrics` 页面等人来抓」，它没有主动推送的能力。本机 Prometheus 在这里扮演的是采集代理：它按 `scrape_interval` 去抓 `:9998`，把抓到的样本写进 WAL，再由 `remote_write` 异步发出去。这个多出来的一层还顺带解决了网络抖动问题——Cloud 短暂不可达时样本先在本地排队，恢复后补发，而不是直接丢点。代价是 Pi 上会有一份本地 TSDB，SD 卡长期写入容易损坏，生产环境建议把 `--storage.tsdb.path` 指到外接盘，或者干脆缩短保留期。

## 第 5 步：启动各实例

到这一步，把所有服务启动起来之后，你应该就能在 Grafana 里看到数据了。

先进入 `prometheus` 目录启动 Prometheus：

```
sudo systemctl start prometheus
```

查看它是否启动，执行：

```
sudo systemctl status prometheus
```

你应该会看到和之前一样的 **Active** 响应。

接着启动 teslafi_exporter。进入 `teslafi_exporter` 目录。

用下面命令修改 `setup.sh` 的权限：

```
chmod +x setup.sh
```

然后启动 exporter：

```
sudo ./setup.sh
```

确认 exporter 已激活并在运行。

```
sudo systemctl status teslafi_exporter.service
```

进入 Grafana，打开 **Explore**，选择 **grafanacloud-yourorgname-prom** 数据源。展开 **Metrics explorer**，这时应该能看到数据，并且 `teslafi` 的 label 已经可用。

*原文配图：Grafana Explore 里出现 teslafi 相关指标。*

恭喜！TeslaFi 的数据现在已经被抓取，可以在你的 Grafana Cloud 和 Prometheus 部署里使用了。

## 后续还有

那么这些数据能画出什么？我正在写另一篇博客，专门讲如何把这些能力做成仪表盘。先剧透一下：

*原文配图：正在制作的 Tesla 仪表盘截图。*

感谢阅读。如果有问题，可以在 GitHub（@stewam7）或 Twitter（@stew_grafana）上找我。

*Grafana Cloud 是上手 metrics、logs、traces 和仪表盘最简单的方式。我们提供慷慨的永久免费层，以及适配各种用例的付费方案。[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

## 总结

- **先认清链路的边界。** Tesla 本身并不直连 Grafana；真正被采集的对象是 TeslaFi 这个第三方服务，`teslafi_exporter` 只是把它的 API 转成 Prometheus 格式。理解这一点，任何「API 提供数据、但你不想自己写 collector」的场景都能照搬这套模式。
- **Pi 上不要装 Grafana。** 树莓派只做两件事：抓 exporter、`remote_write` 转发。把存储与查询放到 Cloud 上，既省资源也避开 SD 卡写坏的风险。
- **`scrape_configs` 与 `remote_write` 各司其职。** 前者决定「从哪儿取」，后者决定「往哪儿送」；只配前者数据留在本地，只配后者没有任何数据可送。
- **凭据容易搞错的三处。** `remote_write` 的 password 是带 Admin access 的 API Key 而不是登录密码；token 只复制 `Current Token` 字符串；`service` 文件里的两处路径必须与实际目录一致。
- **采样间隔给到 120 秒是合理的。** 车辆状态本身变化不快，TeslaFi 也有调用频率限制，过密的抓取既无收益还容易触发限流。

一句话概括：这不是一篇关于 Tesla 的文章，而是一个「如何把带 API 的第三方服务接进 Prometheus 生态」的最小完整范例。
