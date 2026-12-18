# 我是如何用 Grafana Cloud 和 Prometheus 监控 OpenWrt 路由器的

> 原文标题：How I monitor my OpenWrt router with Grafana Cloud and Prometheus
> 原文链接：https://grafana.com/blog/how-i-monitor-my-openwrt-router-with-grafana-cloud-and-prometheus/
> 发布日期：2021-02-10

---

## 核心要点

- 路由器上不需要跑 Prometheus：装 6 个 `prometheus-node-exporter-lua*` 包，让 node exporter 监听局域网口 9100，由局域网内一台 Linux 主机去抓。
- 关键配置是 `/etc/config/prometheus-node-exporter-lua` 里的 `listen_interface 'lan'`——这里必须写 OpenWrt 的接口名而不是 IP 地址，接口名列表在 `/etc/config/network` 里找。
- 抓到的指标通过 Prometheus 的 `remote_write` 推到 `https://prometheus-us-central1.grafana.net/api/prom/push`，用 Grafana Cloud 的 UserID 加 API Key 做 basic auth。
- 云端面板不用自己画：导入社区仪表盘 11147 即可，它的查询正好对应这套 exporter 输出的指标。
- 整套流程作者花了大约两小时；若路由器存储和内存足够，可以直接跑完整版 `node_exporter`（Tom Wilkie 提供了 OpenWrt init.d 脚本），能力更强但消费级机型通常装不下。

## 导读

家里一台 OpenWrt 路由器，想知道它的 WiFi、NAT 流量、连接数到底怎么波动，但路由器上既没有空间也没有必要跑一整套 Prometheus。这篇教程给出的路径是：路由器只负责暴露指标，抓取交给局域网里一台常开的 Linux 机器，再由它 remote_write 到免费的 Grafana Cloud，最后导入现成面板。读完你能照着抄完这四步，也会知道中间唯一真正容易踩的坑——`listen_interface` 要填接口名而不是 IP。

---

我成为开源软件的爱好者和用户已经很多很多年了，早到「open source（[开源](https://opensource.org/osd)）」这个词还没被定义、我们还管它叫「[free software](https://www.debian.org/social_contract.html#guidelines)（自由软件）」的时候。只要条件允许，我都希望自己能掌控设备上运行的软件。

举一个例子：我的互联网路由器跑的是 [OpenWrt](https://openwrt.org/)，这是一个自由/开源的 Linux 操作系统，设计目标是替换路由器厂商预装的软件。你可以在[大量受支持的设备](https://openwrt.org/toh/start)上安装 OpenWrt。装上之后，你往往会得到更好的稳定性，以及原厂固件里没有的额外配置选项。

本文要讲的是：如何用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-i-monitor-my-openwrt-router-with-grafana-cloud-and-prometheus&plcmt=in-text) 来监控我那台运行 OpenWrt 的 Linksys WRT1900AC 路由器的运行状况。

## 前置条件

要把指标发到 Grafana Cloud，我先得注册一个 [Grafana Cloud](https://grafana.com/docs/grafana-cloud/quickstart/?pg=how-i-monitor-my-openwrt-router-with-grafana-cloud-and-prometheus&plcmt=in-text) 账号并完成初始化。它提供[免费套餐](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)，对这类个人项目来说正合适。我很早以前就注册过了，所以今天真正要做的只是准备一个 Prometheus 配置 YAML 文件，并在里面记下我的 Grafana Cloud 用户名，以及用它替代密码的 API key。

你还得有一台配置正确、正在运行 OpenWrt 的路由器，以及局域网内一台能跑 Prometheus 的系统，由它从路由器抓取指标并转发到 Grafana Cloud。

## 与 OpenWrt 交互

除了基础操作系统，OpenWrt 项目还提供了一大批软件[包](https://openwrt.org/packages/start)，你可以安装它们来定制硬件用途和软件行为。这些包大多带有相当多的配置选项。今天的目标就靠它们实现。

与 OpenWrt 交互来安装软件包有两种方式：直接用 ssh 登录路由器，或者使用已安装的 Web UI —— Luci。用 ssh 连接会给你一个 [Busybox](https://busybox.net/about.html) shell，里面包含标准 UNIX 工具中比较有用的一部分。

如果你更喜欢图形界面，[Luci](https://openwrt.org/docs/guide-user/luci/luci.essentials) 提供的界面与原厂固件类似，导航起来很直观。

## 从 OpenWrt 路由器暴露指标

首先要搞清楚的是：怎么从路由器上导出有用的指标。我希望它们是 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-i-monitor-my-openwrt-router-with-grafana-cloud-and-prometheus&plcmt=in-text) 格式的，这样在 Grafana Cloud 里做可视化最简单。幸运的是，OpenWrt 的包管理器里就有 Prometheus node exporter 相关的包。

我们走命令行。需要安装几个包，包括一个 Prometheus node exporter 和一组针对具体指标的 exporter，分别是：

- prometheus-node-exporter-lua
- prometheus-node-exporter-lua-nat_traffic
- prometheus-node-exporter-lua-netstat
- prometheus-node-exporter-lua-openwrt
- prometheus-node-exporter-lua-wifi
- prometheus-node-exporter-lua-wifi_stations

安装用的是 OpenWrt 自带的 [Opkg 包管理器](https://openwrt.org/docs/guide-user/additional-software/opkg)。先更新包列表：

`opkg update`

然后安装我们需要的包：

```
opkg install prometheus-node-exporter-lua \
prometheus-node-exporter-lua-nat_traffic \
prometheus-node-exporter-lua-netstat \
prometheus-node-exporter-lua-openwrt \
prometheus-node-exporter-lua-wifi \
prometheus-node-exporter-lua-wifi_stations
```

还有其他可用的 Prometheus exporter 包，甚至还有 Prometheus 本体的包——前提是你的路由器有足够大的存储和内存来跑完整版（那样你就可以直接从路由器 remote_write 到 Grafana Cloud 了！）。我之所以选这一组，是因为我找到了[这个社区贡献的仪表盘](https://grafana.com/grafana/dashboards/11147?pg=how-i-monitor-my-openwrt-router-with-grafana-cloud-and-prometheus&plcmt=in-text)，它已经预配置好使用这组 exporter 输出的指标。

默认情况下，我们装的 node exporter 会把数据导出到 localhost 的 9100 端口的 `/metrics`。先测试它是否按预期导出数据。这条命令能跑之前，你可能需要先安装 curl 工具。如果一切正常，你会看到好几屏结构化指标滚动而过。

`curl localhost:9100/metrics`

这很好，但外部抓不到它，而且对我们大多数人来说，路由器上的空间也不够跑一个 Prometheus 实例。所以需要让这些指标通过一个局域网可访问的 IP 地址暴露出来。

为此，我们要编辑 `/etc/config/prometheus-node-exporter-lua`。顺便说一句，OpenWrt 自带的是 BusyBox 版的 vi，如果不记得怎么用就复习一下（不过优秀的 SRE 至少该会点基本功，对吧？）。

把文件内容改成这样：

```
config prometheus-node-exporter-lua 'main'
        option listen_ipv6 '0'
        option listen_port '9100'
        option listen_interface 'lan'
```

很想在 `listen_interface` 里直接填一个 IP 地址，但那不会生效。这个字段需要的是 OpenWrt 的接口名。可用的命名接口列表可以在 `/etc/config/network` 文件里找到。

编辑完 `/etc/config/prometheus-node-exporter-lua` 之后，必须重启服务才能加载新配置：

`/etc/init.d/prometheus-node-exporter-lua restart`

我路由器在局域网里的 IP 是 192.168.1.1。现在局域网内任何人都可以通过 192.168.1.1:9100/metrics 访问这些指标。在浏览器里打开这个地址，看到的就是一整页 Prometheus 文本格式的样本：先是 `# HELP` 与 `# TYPE` 注释行，接着是 WiFi、netstat、NAT 流量等各个 exporter 输出的指标，格式和标准 node exporter 一致。

## 用 Prometheus 抓取 OpenWrt 指标

最终目标是把指标送到 Grafana Cloud。为此，首先要从局域网内部那个 URL 抓取指标。正如我在[个人博客](https://matthewhelmke.net/2020/12/monitoring-my-ups-with-grafana-cloud/)里提到的，我已经在局域网的一台 Linux 工作站上跑着 Prometheus，并用它把其他指标发到我的 Grafana Cloud 实例。

Prometheus 可以通过一个叫 remote write 的特性，把指标推送到远端位置。要配置 remote write 把指标发到 Grafana Cloud，我得先注册一个 [Grafana Cloud](https://grafana.com/docs/grafana-cloud/quickstart/?pg=how-i-monitor-my-openwrt-router-with-grafana-cloud-and-prometheus&plcmt=in-text) 账号并完成初始化。我很早以前就做过了，所以今天真正要做的只是编辑 Prometheus 的配置 YAML 文件，插入下面这段代码。当然，我把里面的用户名换成了自己的 Grafana Cloud 用户名，密码位置填的是 API key。

下面就是要加到 `prometheus.yaml` 配置末尾、通过 `remote_write` 把指标推到我 Grafana Cloud 账号的代码：

```
  remote_write:
        - url: https://prometheus-us-central1.grafana.net/api/prom/push
          basic_auth:
            username: [Your Grafana Cloud UserID]
            password: [Your Grafana Cloud API Key]
```

同时，我还新增了一个 `job_name` 段：

```
  - job_name: OpenWrt
    static_configs:
      - targets: [192.168.1.1:9100']
```

![指标链路：路由器上的 Lua node exporter 暴露 9100，局域网内的 Prometheus 抓取后 remote_write 到 Grafana Cloud，面板在云端渲染。](/images/posts/grafana/593-how-i-monitor-my-openwrt-router-with-grafana-cloud-and-prometheus/01-metrics-path.svg)

## 在 Grafana Cloud 中查看指标

过一会儿，指标就会开始出现在 Grafana Cloud 里。我登录后进入 Dashboards → Manage，点 Import，填入前面提到的那个社区 OpenWrt 面板的 URL：[https://grafana.com/grafana/dashboards/11147](https://grafana.com/grafana/dashboards/11147?pg=how-i-monitor-my-openwrt-router-with-grafana-cloud-and-prometheus&plcmt=in-text)。

导入之后，路由器侧的指标就出现在面板上，看到的正是该社区面板定义的那几行图。

> 💡 **译注**：为什么这里要绕一道「局域网里的 Prometheus」？因为 Prometheus 的模型是拉取而非推送：Grafana Cloud 在公网上，没法主动伸进你家内网去抓 `192.168.1.1:9100`，而路由器又太小、跑不动 Prometheus 本体。于是必须有一个内网常开进程充当中转：它拉路由器，再用 `remote_write` 把样本推出去。代价是家里多一台常开的机器；收益是路由器侧只留几十 KB 的 Lua exporter，存储、查询、告警全在云端。这也解释了后文 Tom Wilkie 那套 init.d 脚本的价值——如果路由器能跑完整版 `node_exporter`，中转机仍然需要，但指标口径会和社区面板、Prometheus 生态完全对齐。

## 后记

整个过程花了我大约几个小时。本来可以更快，但有些细节得我自己摸索，我把它们记录并分享在这篇博文里。

写完这篇文章之后我才知道，Grafana Labs 自家的 [Tom Wilkie](https://grafana.com/author/tom/?pg=how-i-monitor-my-openwrt-router-with-grafana-cloud-and-prometheus&plcmt=in-text) 为 OpenWrt 写了一个 [init.d 脚本](https://github.com/prometheus/node_exporter/pull/1680)，让你可以在路由器上方便地跑完整版 [Prometheus node_exporter](https://github.com/prometheus/node_exporter)，而不必用上面这些 Lua 版本。此外，他还为 [dnsmasq_exporter](https://github.com/google/dnsmasq_exporter) 写了[类似的脚本](https://github.com/google/dnsmasq_exporter/pull/8)，因为 OpenWrt 本来就安装并运行着 [Dnsmasq](http://www.thekelleys.org.uk/dnsmasq/doc.html)。

Wilkie 这套方法唯一的障碍是：大多数普通/消费级设备，比如我那台用了六年的 [v1 Linksys WRT-1900ac](https://openwrt.org/toh/hwdata/linksys/linksys_wrt1900ac_v1)，没有足够的存储空间或内存来跑完整版的 Prometheus exporter。不过，对于那些在存储和内存更充裕的设备上运行 OpenWrt 的人来说，这显然更强大，值得一试。

---

## 总结

- **分工要清楚**：路由器只做「暴露指标」这一件事，抓取和远端写入交给内网常开主机，存储与可视化交给 Grafana Cloud。消费级路由器跑不动 Prometheus 本体，硬上只会 OOM。
- **`listen_interface` 是全文唯一的硬坑**：填 IP 不生效，必须填 `/etc/config/network` 里定义的接口名（这里是 `lan`）；改完必须 `/etc/init.d/... restart` 才生效。
- **面板先选再装 exporter**：作者挑这 6 个包，是因为社区面板 11147 的查询正好对应它们的输出；反过来先随便装 exporter，面板大概率是空的。
- **Lua exporter 与完整版 `node_exporter` 的取舍**：前者几十 KB、口径是 OpenWrt 定制指标，后者指标口径与 Prometheus 生态一致但需要存储和内存，WRT1900AC 这类老机型装不下。
- 一句话：路由器上装 6 个 Lua exporter，内网 Prometheus 抓一次再 remote_write，就得到一套几乎零成本的 OpenWrt 观测面板。
