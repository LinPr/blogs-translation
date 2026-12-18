# 用树莓派、Grafana 和 Prometheus 监控家里的用电

> 原文标题：Learn how to monitor your energy use at home with a Raspberry Pi, Grafana and Prometheus
> 原文链接：https://grafana.com/blog/learn-how-to-monitor-your-energy-use-at-home-with-a-raspberry-pi-grafana-and-prometheus/
> 发布日期：2021-04-16

---

## 核心要点

- 整套方案只有两块硬件：一块 Raspberry Pi 和一台 Emporia Vue 2 电表，软件全部免费（Grafana Cloud 免费账号 + Raspberry Pi OS + HomeAssistant + Prometheus）。
- 关键的一步是兜底：Emporia Vue 的指标只能通过厂商云 API 拿到，所以树莓派上必须跑 HomeAssistant 做中间层，由它去拉数据、再由 Prometheus 来 scrape。
- Prometheus 不把数据存在本地，而是用 `remote_write` 直推到 Grafana Cloud 的托管 Prometheus，本地只做采集与转发。
- Grafana Cloud 免费额度是 10,000 个 active series（Prometheus/Graphite）加 50GB Loki 日志，家用这个量级远用不满。
- 作者的真实发现：热水器一个月吃掉约 50% 的电费——监控的价值不在于画出曲线，而在于这个结论能直接改变行为。

## 导读

这篇是一个「周末项目」式的实操记录，回答的是：家里电费莫名偏高时，怎么用一套几乎零成本的开源栈查出到底是哪台设备在耗电。作者的结论是，难点不在 Grafana 配置，而在数据的入口——Emporia Vue 2 的用电指标只能从厂商云 API 取，所以必须用 HomeAssistant 当中间层，让 Prometheus 去 scrape，再 remote_write 到 Grafana Cloud。读完你会拿到一条可以照抄的完整链路：硬件怎么装、Grafana Cloud 的 remote_write 凭据怎么取、树莓派的 `docker-compose` 怎么起、HomeAssistant 的长期访问令牌怎么生成，以及最后直接导入哪块现成 dashboard。

---

大约半年前，我决定在家里做个小项目：把我对 IoT 的兴趣，和在 Grafana Labs 做解决方案工程师的经验凑在一起。我注意到自己的电费一直很高，于是打算用一块 Raspberry Pi，加上 [Prometheus](https://grafana.com/oss/prometheus/?pg=learn-how-to-monitor-your-energy-use-at-home-with-a-raspberry-pi-grafana-and-prometheus&plcmt=in-text) 和 Grafana，来监控我的用电量，搞清楚房子里到底是哪一部分在耗电。

4 月 8 日我们办了一场关于[用 Grafana Cloud 监控树莓派](https://grafana.com/blog/2021/04/07/learn-how-to-monitor-your-raspberry-pi-with-grafana-cloud-during-this-weeks-live-webinar/?pg=learn-how-to-monitor-your-energy-use-at-home-with-a-raspberry-pi-grafana-and-prometheus&plcmt=in-text)的 webinar，之后我就想把项目笔记分享出来，万一有人正想找下一个软件实验的点子呢。

## 我在监控什么？

- 家里当前耗电最多的 Top 5 设备
- 当天的用电量
- 最近 7 天的电能消耗
- 本周的功率尖峰
- 以及更多

硬件

- Raspberry Pi（或者任意一台服务器）
- [Emporia Vue 2 energy monitor](https://www.emporiaenergy.com/blog/introducing-emporia-vue)

软件

- [免费的 Grafana Cloud 账号](https://grafana.com/signup/cloud/?pg=learn-how-to-monitor-your-energy-use-at-home-with-a-raspberry-pi-grafana-and-prometheus&plcmt=in-text)
- [Raspberry Pi OS](https://www.raspberrypi.org/software/operating-systems/)
- [HomeAssistant](https://www.home-assistant.io/)
- Prometheus

## 架构图

原文配了一张手绘架构图，这里按同样的组件关系重画成矢量图，方便看清每一步的边界：

![采集链路：Emporia Vue 2 在配电箱里采样，HomeAssistant 通过厂商云 API 取数，Prometheus 再从 HomeAssistant scrape，最后 remote_write 到 Grafana Cloud。](/images/posts/grafana/640-learn-how-to-monitor-your-energy-use-at-home-with-a-raspberry-pi-grafana-and-prometheus/01-flow.svg)

简单解释一下上面这张图：右边是我的 Raspberry Pi，里面跑着两个容器化的应用——HomeAssistant 和 Prometheus。HomeAssistant 从 Emporia Vue 的云 API 抓取用电指标；Prometheus 随后去 scrape 这些已经存进 HomeAssistant 的指标，并把它们 remote write 到我的[免费 Grafana Cloud stack](https://grafana.com/signup/cloud/?pg=learn-how-to-monitor-your-energy-use-at-home-with-a-raspberry-pi-grafana-and-prometheus&plcmt=in-text)。然后我用 Grafana 做可视化，数据源用的就是 Grafana Cloud 里默认就有的 Prometheus data source。

> 💡 **译注**：这个架构里最容易看错的一层是 HomeAssistant 的位置——它既是「智能家居控制台」，在这里又被当成一个 Prometheus exporter。之所以绕这一道，是因为 Emporia Vue 2 没有直接暴露本地接口，数据只能经过厂商云端；HomeAssistant 的 Emporia 集成负责那次需要账号鉴权的云调用，再由它自己的 `/api/prometheus` 端点把指标以 Prometheus 格式吐出来。代价是链路上多了两跳和一次云往返，所以数据天然有分钟级延迟——看趋势完全够，做实时功率保护就不行。作者在文中也提到，他打算写一个直接从 Emporia Vue API scrape 的 exporter，写完之后 HomeAssistant 这一层就可以去掉。

顺带说一句，我打算写一个 Prometheus exporter，直接从 Emporia Vue 的 API 抓数据。写完之后我就不需要 HomeAssistant 了，这个 exporter 会取代它的位置。

## 安装 Emporia Vue 2

首先，你需要把 Emporia Vue 2 装到家里的配电箱里。Emporia Vue 的 App 里有很详细的说明和重要的安全信息，所以慢一点、把说明全读完——不过装起来其实挺容易的。他们甚至还提供了一个链接，可以约一位持证电工上门安装，如果你更希望别人来动手的话。

下图是它应该装成什么样（我自己的接线可没这么整齐 😀）：

![Emporia Vue 2 在配电箱里的接线示意](https://a-us.storyblok.com/f/1022730/85dc47e88d/homeenergywiring.png)

## 配置 Grafana Cloud

下一步是配好 Grafana 和 Prometheus。我选择了 [Grafana Cloud](https://grafana.com/products/cloud/?pg=learn-how-to-monitor-your-energy-use-at-home-with-a-raspberry-pi-grafana-and-prometheus&plcmt=in-text)——它自带托管的 Grafana 与 Prometheus 服务——用来做数据存储和数据可视化。你可以注册一个永久免费账号，附带 10,000 个 active series 的 Prometheus 或 Graphite 指标额度，以及 Loki 的 50GB 日志额度，对这个监控方案来说绝对绰绰有余。

创建好 Grafana Cloud 账号后，你会被重定向到 onboarding 引导页。找到 Prometheus（如下图），点击 continue 去配置它。

![Grafana Cloud onboarding 里的 Prometheus 入口](https://a-us.storyblok.com/f/1022730/b2cdc5accb/homeenergyscreen.png)

接着会进入一个页面，里面有你的 instance url、Username/InstanceID 和 API Key。往下滚一点，会看到一个叫 Prometheus Remote\_Write Configuration 的字段。后面我们编辑 prometheus.yml 文件时要用到这份配置。

![Prometheus Remote_Write 配置与凭据](https://a-us.storyblok.com/f/1022730/378f0fe0ea/homeenergyconfig.png)

在同一个页面上你还能创建 API Key，用来填上面 remote\_write 配置里的 password 字段。要创建 key，点击 API Key 字段里那个蓝色的「generate key」链接。这个链接一开始不太容易看见，所以这里放一张截图：

![API Key 字段里的 generate key 链接](https://a-us.storyblok.com/f/1022730/c476d21555/homeenergypassword.png)

## 配置树莓派

你需要让一块树莓派跑起来，操作系统要能跑 Docker。我给自己的装了 Raspberry PI OS。想快速搭好，可以看[这份简易安装指南](https://medium.com/@mkmety/beginners-guide-to-installing-raspberry-pi-os-on-a-raspberry-pi-6d437ce2f54b)。

在 HomeAssistant 和 Prometheus 跑起来之前，你得先下载并[安装 docker 与 docker-compose](https://devdojo.com/bobbyiliev/how-to-install-docker-and-docker-compose-on-raspberry-pi)。然后从我的 GitHub 下载这几个文件，用来完成安装：

1. [prometheus.yml](https://github.com/afreels95/HomeEnergyUsage/blob/main/prometheus.yml)（Prometheus 配置文件，告诉 Prometheus 从哪里 scrape 指标、以及怎么把它们发到 Grafana Cloud）
2. [docker-compose.yml](https://github.com/afreels95/HomeEnergyUsage/blob/main/docker-compose.yml)（docker-compose 的启动脚本，会替你安装并运行 HomeAssistant 和 Prometheus）
3. [configuration.yml](https://github.com/afreels95/HomeEnergyUsage/blob/main/configuration.yml)（HomeAssistant 配置文件，已经打开了原生 Prometheus 指标的开关）

编辑 prometheus.yml，填入你自己的 Grafana Cloud url、userid 和 API key，让指标进到你自己的账号。

## 配置 HomeAssistant

在浏览器里访问树莓派的 IP:8123（例如 192.168.2.2:8123），就能看到 HomeAssistant 首页。现在你必须创建一个 access token，这样 Prometheus 才有权限从 HomeAssistant API scrape 指标。

### 长期访问令牌（Long Lived Access Token）

1. 在左下角选中你的用户名
2. 滚到页面最底部
3. 选择 Create Token
4. 把这个 token 存进你的密码管理器（它之后就不会再显示了）
5. 把 token 填进 prometheus.yml 里 homeassistant 那段 scrape config

创建好登录账号之后，照着[这些说明](https://github.com/magico13/ha-emporia-vue)把 Emporia Vue 接到 HomeAssistant。做完这一步，你应该就能看到指标被发布到 Grafana Cloud 了！

## 收尾

执行下面这条命令，安装并启动 HomeAssistant 与 Prometheus 这两个容器。

`docker-compose up-d`

## 运行 Grafana

难的部分已经过去了，现在登录你的 Grafana 云实例，导入这块[用电量 dashboard](https://grafana.com/grafana/dashboards/13950?pg=learn-how-to-monitor-your-energy-use-at-home-with-a-raspberry-pi-grafana-and-prometheus&plcmt=in-text)。如果前面每一步都做对了，你应该能在 dashboard 上看到实时的用电数据。

*我家的用电量 dashboard*

![作者家里的用电量 dashboard](https://a-us.storyblok.com/f/1022730/b23e1c3883/homeenergydashboard.png)

搞定了！希望你喜欢这篇博客，也对自己的电费单——以及 Prometheus 和 Grafana——有了更好的理解。如果你也给自己搭了一套，欢迎[联系我](mailto:austin.freels@grafana.com)告诉我进展如何。我自己学到的教训是：热水器每个月大约用掉我 50% 的电费！该洗冷水澡了……

> 💡 **译注**：原文这里有个容易照抄出错的细节：`docker-compose up-d` 是原文里的笔误，正确写法是 `docker-compose up -d`（`-d` 表示 detached，后台运行）。直接复制原文那条命令，docker-compose 会把它当成一个名为 `up-d` 的子命令而报错。这类「教程里的命令本身跑不通」是抄作业时最常见的一类坑，遇到先跑 `docker-compose up --help` 确认参数，别怀疑自己的环境。

*上手 Grafana、* *[Prometheus](https://grafana.com/oss/prometheus?pg=learn-how-to-monitor-your-energy-use-at-home-with-a-raspberry-pi-grafana-and-prometheus&plcmt=in-text)**、* *[Loki 做日志](https://grafana.com/oss/loki/?pg=learn-how-to-monitor-your-energy-use-at-home-with-a-raspberry-pi-grafana-and-prometheus&plcmt=in-text)**，以及* *[Tempo 做链路追踪](https://grafana.com/oss/tempo/?pg=learn-how-to-monitor-your-energy-use-at-home-with-a-raspberry-pi-grafana-and-prometheus&plcmt=in-text)* *最简单的方式就是 Grafana Cloud，而且* *[我们最近刚上了一个新的免费套餐、也升级了付费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=learn-how-to-monitor-your-energy-use-at-home-with-a-raspberry-pi-grafana-and-prometheus&plcmt=in-text)**。如果你还没在用 Grafana Cloud，* *[今天就可以免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)* *，看看哪个套餐符合你的场景。*

---

## 总结

- **数据入口决定了整个架构**：Emporia Vue 2 只能走厂商云 API，才逼出「HomeAssistant 当 exporter、Prometheus 去 scrape」这条两跳链路；换成有本地接口的电表，同一套可视化可以少一层。
- **免费额度是真的够用**：10,000 个 active series，一个家庭几十路电路连零头都用不到；这个方案的成本只有硬件（树莓派 + 电表）。
- **remote_write 是这套方案的关键设计**：本地 Prometheus 不做长期存储，数据一进 Grafana Cloud 就有保留期、有 Grafana 直接读，省掉了自己管磁盘和 Thanos/Victoriametrics 这类长期存储的活。
- **照着抄之前先核对命令**：原文的 `docker-compose up-d` 少了空格，正确写法是 `docker-compose up -d`。
- **监控的产出是决策而非曲线**：作者最后真正拿到的是「热水器占电费约 50%」这一个数字，它比任何精美的面板都更能省钱。
- 一句话：家用能源监控真正的门槛在「怎么把非标准设备的数据弄成 Prometheus 能 scrape 的格式」，Grafana 那一段反而是最省事的。
