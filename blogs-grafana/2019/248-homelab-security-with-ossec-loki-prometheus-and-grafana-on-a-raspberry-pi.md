# 用 OSSEC、Loki、Prometheus 和 Grafana 在树莓派上做家庭实验室安全监控

> 原文标题：Homelab Security with OSSEC, Loki, Prometheus, and Grafana on a Raspberry Pi
> 原文链接：https://grafana.com/blog/homelab-security-with-ossec-loki-prometheus-and-grafana-on-a-raspberry-pi/
> 发布日期：2019-08-23

---

## 核心要点

- OSSEC 的告警只以邮件形式实时推送，事后想按时间回看就只能 ssh 上去翻日志；把 `alerts.json` 送进 Loki、把计数器交给 Prometheus，就能在 Grafana 里做长期趋势视图。
- 整条链路全部跑在一块树莓派上：Promtail 同时尾随 OSSEC 的 JSON 告警与纯文本防火墙日志，并用 pipeline stages 抽 label、导出 Counter 指标。
- 关键技巧是 Promtail 的 `metrics` stage：它不额外起 exporter，直接复用刚打好的 label 生成 `ossec_alerts_total`、`ossec_firewall_total`，让 Prometheus 从 Promtail 的 `:8080` 抓取。
- 级别（level）被 `printf "%02s"` 补齐到两位宽度，纯粹是为了让 Grafana 按字符串排序时仍保持「数值越大越严重」的顺序（Go 里 0 标志对字符串无效，补的是空格）。
- 作者明确说明这不是生产级部署：所有东西都放在 `/home/pi` 下、目录结构不统一、Grafana/Prometheus 解压到带版本号的目录而 Loki/Promtail 没有，升级会很麻烦。
- 硬件瓶颈是内存而不是 CPU：15 台主机跑在 1 GB RAM 的 2B 上勉强够用，作者建议上 4 GB 的树莓派 4。

## 导读

这篇是「一个人、一块树莓派、一套能长期用的安全告警视图」的完整搭建记录。它要解决的问题很朴素：OSSEC 只在告警发生时发邮件，出事之后想回溯「过去 30 天有多少次登录失败、哪些主机在被扫端口」就完全没有抓手。作者的解法是把告警当日志灌进 Loki、把计数交给 Prometheus，再在 Grafana 里拼两张 dashboard。读完你能拿到六份可直接抄的 systemd unit、一份带 `metrics` stage 的 Promtail 配置、以及一份刻意关掉 auth 的单机 Loki 配置——还有作者本人在文中反复强调的那些「别照搬到生产」的坑。

---

多年来我一直用 [OSSEC](https://www.ossec.net/) 这个应用监控我的家庭网络。它的输出主要是邮件告警，用来近实时地看事件非常合适。本文中，我会展示如何用 Loki、Prometheus 和 Grafana 为这些告警构建一个良好的、能反映长期趋势的高层视图。

换句话说，再也不用 ssh 登录进去、在日志里翻找或查看告警了！

{{< figure src="/images/posts/grafana/248-homelab-security-with-ossec-loki-prometheus-and-grafana-on-a-raspberry-pi/01-flow.svg" caption="同一块树莓派上的两条链路：OSSEC 的告警与防火墙日志经 Promtail 的 pipeline 进入 Loki，Promtail 与 ossec-metrics 暴露的计数端点由 Prometheus 抓取，Grafana 同时查询两个数据源。" >}}

下面是最终 dashboard 的几个例子（原为截图，此处从略）。

## 搭建过程

这套方案涉及好几个活动部件，我会逐个过一遍它们的搭建。但首先要有一块运行 Raspbian 的树莓派。（我用的是不带 UI 的最小安装，以节省资源。）如果你的主机很多，大概会想要较新的 3B+ 或 4 型号。我的网络上大约有 15 台主机，跑在一台较老的 2B 上（四核、1 GB 内存），目前一切正常。看起来内存才是紧张的资源，弄一块 4 GB 内存的树莓派 4 应该是个好主意。

**免责声明：**

这个项目对我来说是玩 Loki、顺便解决一个有趣问题的机会。这里的东西不是生产级质量的。我会把所有东西都跑在 `pi` 用户的家目录 `/home/pi` 下，而不是 `/usr/bin`、`/srv`、`/var/run` 这类更合适的目录。此外我的目录结构也不完全一致：Grafana 和 [Prometheus](/oss/prometheus/?pg=homelab-security-with-ossec-loki-prometheus-and-grafana-on-a-raspberry-pi&plcmt=in-text) 被解压到带版本号的目录，Loki/Promtail 则没有，因此升级组件会有点繁琐。如果你打算把这套系统用到自己的业务里，请花时间把东西放到该放的位置，并用正确的参数去设置数据目录等。

### OSSEC

这里给不熟悉的人一个最基础的 OSSEC 安装。我用的是安装脚本，它会从源码编译 OSSEC。

Raspbian 应该已经装好了包含编译器的 `build-essentials` 包。不幸的是 OSSEC 的文档没有跟上 3.3.0 版本，它多了一步：下载 PCRE。（也可以用系统软件包来做这件事，但我在 Raspbian 上没找到合适的包。）更多信息见 [这个 issue](https://github.com/ossec/ossec-hids/issues/1663)。

```
wget https://github.com/ossec/ossec-hids/archive/3.3.0.tar.gz
tar -zxvf 3.3.0.tar.gz
wget https://ftp.pcre.org/pub/pcre/pcre2-10.32.tar.gz
tar -xzf pcre2-10.32.tar.gz -C ossec-hids-3.3.0/src/external
cd ossec-hids-3.3.0/
sudo ./install.sh
```

按提示操作，你需要选择 `server` 类型。

OSSEC 装好之后，要改配置才能启用 JSON 输出。由于 OSSEC 的所有文件都归 root 所有，切到 root 用户会方便些。

```
sudo su -
```

在 `<global>` 段里编辑 `/var/ossec/etc/ossec.conf`，加上 `<jsonout_output>yes</jsonout_output>`：

```
<ossec_config>
  <global>
    <email_notification>yes</email_notification>
    <email_to>email@email.com</email_to>
    <smtp_server>127.0.0.1</smtp_server>
    <email_from>ossecm@email.com</email_from>
    <jsonout_output>yes</jsonout_output>
  </global>
...
```

**注意：** 这些不是有效的邮件配置。如果你想收到邮件，得把它们改成适用于你环境的值。

现在可以（重新）启动 OSSEC 了：

```
/var/ossec/bin/ossec-control restart
```

你可以在 `/var/ossec` 目录里翻一翻，看看 `/var/ossec/logs/ossec.log` 确认 OSSEC 是否正常运行。也可以看 `/var/ossec/logs/alerts/alerts.json`，希望里面有告警条目。

为了更好的效果，你还需要在其他电脑上配置 OSSEC agent。这超出了本文范围，但流程基本和安装 server 一样：在 agent 机器上下载 OSSEC tar.gz，运行安装脚本时选择 `agent`。有些发行版（包括 Windows）可能有预编译的二进制或软件包可用。更多信息见 [OSSEC 下载页](https://www.ossec.net/downloads/)。

### Promtail

OSSEC 装好了，该开始添加我们的组件了。先从 Promtail 开始：

```
cd
mkdir promtail
cd promtail
wget https://github.com/grafana/loki/releases/download/v0.3.0/promtail_linux_arm.gz
gunzip promtail_linux_arm.gz
chmod +x promtail_linux_arm
```

接下来要写配置文件。用你喜欢的编辑器在同一个目录里创建 `promtail.yml`：

```
server:
    http_listen_port: 8080
    grpc_listen_port: 0

positions:
    filename: /var/ossec/logs/alerts/promtail_positions.yaml

clients:
    - url: http://localhost:3100/api/prom/push

scrape_configs:
    - job_name: ossec_alerts
      pipeline_stages:
          - json:
                expressions:
                    # Extract the timestamp, level, group, and host from the JSON into the extracted map
                    timestamp: TimeStamp
                    level: rule.level
                    group: rule.group
                    host: hostname
          - regex:
                # The host is wrapped in parens, extract just the string and essentially strip the parens
                source: host
                expression: '^\((?P<host>\S+)\)'
          - template:
                # Pad the level with leading zeros so that grafana will sort the levels in increasing order
                source: level
                template: '{{ printf "%02s" .Value }}'
          - labels:
                # Set labels for level, group, and host
                level: ""
                group: ""
                host: ""
          - timestamp:
                # Set the timestamp
                source: timestamp
                format: UnixMs
          - metrics:
                # Export a metric of alerts, it will use the labels set above
                ossec_alerts_total:
                    type: Counter
                    description: count of alerts
                    source: level
                    config:
                        action: inc
      static_configs:
          - targets:
                - localhost
            labels:
                job: ossec
                type: alert
                __path__: /var/ossec/logs/alerts/alerts.json
    - job_name: ossec_firewall
      pipeline_stages:
          - regex:
                # The firewall log is not JSON, this regex will match all the parts and extract the groups into extracted data
                expression: '(?P<timestamp>\d{4} \w{3} \d{2} \d{2}:\d{2}:\d{2}) (?P<host>\S+) {0,1}\S{0,} (?P<action>\w+) (?P<protocol>\w+) (?P<src>[\d.:]+)->(?P<dest>[\d.:]+)'
          - regex:
                # This will match host entries that are wrapped in parens and strip the parens
                source: host
                expression: '^\((?P<host>\S+)\)'
          - regex:
                # Some hosts are in the format `ossec -> ...` this will match those and only return the host name
                source: host
                expression: '^(?P<host>\S+)->'
          - template:
                # Force the action (DROP or ALLOW) to lowercase
                source: action
                template: "{{ .Value | ToLower }}"
          - template:
                # Force the protocol to lowercase
                source: protocol
                template: "{{ .Value | ToLower }}"
          - labels:
                # Set labels for action, protocol, and host
                action: ""
                protocol: ""
                host: ""
          - timestamp:
                # Set the timestamp, we have to force the timezone because it doesn't exist in the log timestamp, update this for your servers timezone
                source: timestamp
                format: "2006 Jan 02 15:04:05"
                location: "America/New_York"
          - metrics:
                # Export a metric of firewall events, it will use the labels set above
                ossec_firewall_total:
                    type: Counter
                    description: count of firewall events
                    source: action
                    config:
                        action: inc
      static_configs:
          - targets:
                - localhost
            labels:
                job: ossec
                type: firewall
                __path__: /var/ossec/logs/firewall/firewall.log
```

这份配置会尾随 JSON 格式的告警日志和非 JSON 的防火墙日志，设置一些便于查询的 label，并导出指标供 Prometheus 抓取。

{{< figure src="/images/posts/grafana/248-homelab-security-with-ossec-loki-prometheus-and-grafana-on-a-raspberry-pi/02-fanout.svg" caption="Promtail 的分叉点：同一次 pipeline 解析出的 label 一路写进 Loki 变成日志索引，一路由 metrics stage 汇总成 Counter 暴露给 Prometheus。" >}}

为了确保 Promtail 重启后总能起来，我们还会配一个 systemd service，在同一个目录里创建 `promtail.service`：

```
[Unit]
Description=Promtail Loki Agent
After=loki.service

[Service]
Type=simple
User=root
ExecStart=/home/pi/promtail/promtail
WorkingDirectory=/home/pi/promtail/
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

复制这个文件（systemd 不允许用软链接；我们 enable 服务时 systemd 不会跟随软链接）：

```
sudo cp /home/pi/promtail/promtail.service /etc/systemd/system/promtail.service
```

### Loki

和 Promtail 非常类似，我们下载并安装 Loki：

```
cd
mkdir loki
cd loki
wget https://github.com/grafana/loki/releases/download/v0.3.0/loki_linux_arm.gz
gunzip loki_linux_arm.gz
chmod +x loki_linux_arm
```

然后在同一个目录里写 Loki 配置文件 `loki-config.yaml`：

```
auth_enabled: false

server:
    http_listen_port: 3100

ingester:
    lifecycler:
        address: 127.0.0.1
        ring:
            kvstore:
                store: inmemory
            replication_factor: 1
        final_sleep: 0s
    chunk_idle_period: 1m
    chunk_retain_period: 30s

schema_config:
    configs:
        - from: 2018-04-15
          store: boltdb
          object_store: filesystem
          schema: v9
          index:
              prefix: index_
              period: 168h

storage_config:
    boltdb:
        directory: /home/pi/loki/index

    filesystem:
        directory: /home/pi/loki/chunks

limits_config:
    enforce_metric_name: false
    reject_old_samples: true
    reject_old_samples_max_age: 168h

chunk_store_config:
    max_look_back_period: 0

table_manager:
    chunk_tables_provisioning:
        inactive_read_throughput: 0
        inactive_write_throughput: 0
        provisioned_read_throughput: 0
        provisioned_write_throughput: 0
    index_tables_provisioning:
        inactive_read_throughput: 0
        inactive_write_throughput: 0
        provisioned_read_throughput: 0
        provisioned_write_throughput: 0
    retention_deletes_enabled: true
    retention_period: 720h
```

这份配置指定日志保留 30 天。如果你想让保留时间更长或更短，可以改 `retention_period`。

我们还要给 Loki 创建一个 systemd service：

```
[Unit]
Description=Loki Log Aggregator
After=network.target

[Service]
Type=simple
User=pi
ExecStart=/home/pi/loki/loki_linux_arm -config.file loki-config.yaml
WorkingDirectory=/home/pi/loki/
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

然后复制这个文件：

```
sudo cp /home/pi/loki/loki.service /etc/systemd/system/loki.service
```

### Prometheus

```
cd
wget https://github.com/prometheus/prometheus/releases/download/v2.11.1/prometheus-2.11.1.linux-armv7.tar.gz
tar -zxvf prometheus-2.11.1.linux-armv7.tar.gz
```

对 Prometheus，我们会修改已有的 `prometheus.yml`，让它看起来像这样：

```
# my global config
global:
    scrape_interval: 15s # Set the scrape interval to every 15 seconds. Default is every 1 minute.
    evaluation_interval: 15s # Evaluate rules every 15 seconds. The default is every 1 minute.
    # scrape_timeout is set to the global default (10s).

# Alertmanager configuration
alerting:
    alertmanagers:
        - static_configs:
              - targets:
                # - alertmanager:9093

# Load rules once and periodically evaluate them according to the global 'evaluation_interval'.
rule_files:
    # - "first_rules.yml"
    # - "second_rules.yml"

# A scrape configuration containing exactly one endpoint to scrape:
# Here it's Prometheus itself.
scrape_configs:
    # The job name is added as a label `job=<job_name>` to any timeseries scraped from this config.
    - job_name: "prometheus"

      # metrics_path defaults to '/metrics'
      # scheme defaults to 'http'.

      static_configs:
          - targets: ["localhost:9090"]
    - job_name: "ossec"
      static_configs:
          - targets: ["localhost:8080"]
    - job_name: "ossec-metrics"
      static_configs:
          - targets: ["localhost:7070"]
    - job_name: "loki"
      static_configs:
          - targets: ["localhost:3100"]
```

这里真的只是底部多了三段抓取配置。

和其他组件一样，我们给它建一个 systemd service；不过因为我是从解压出来的（带版本号的）目录里运行 Prometheus，我另外建了一个目录来放 service 文件：

```
cd
mkdir prometheus
cd prometheus
```

编辑 `prometheus.service`，内容如下：

```
[Unit]
Description=Prometheus Metrics
After=network.target

[Service]
Type=simple
User=pi
ExecStart=/home/pi/prometheus-2.11.1.linux-armv7/prometheus --storage.tsdb.retention.time=30d
WorkingDirectory=/home/pi/prometheus-2.11.1.linux-armv7/
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

复制这个文件：

```
sudo cp /home/pi/prometheus/prometheus.service /etc/systemd/system/prometheus.service
```

### Grafana

```
cd
wget https://dl.grafana.com/oss/release/grafana-6.3.3.linux-armv7.tar.gz
tar -zxvf grafana-6.3.3.linux-armv7.tar.gz
```

我没有改 Grafana 的配置，只创建了 systemd service。和 Prometheus 一样，它会放在自己的目录里：

```
cd
mdkir grafana
cd grafana
```

创建 `grafana.service`，内容如下：

```
[Unit]
Description=Grafana UI
After=network.target

[Service]
Type=simple
User=pi
ExecStart=/home/pi/grafana-6.3.3/bin/grafana-server
WorkingDirectory=/home/pi/grafana-6.3.3/
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

复制这个文件：

```
sudo cp /home/pi/grafana/grafana.service /etc/systemd/system/grafana.service
```

### OSSEC-metrics

我还想让 dashboard 显示已连接和未连接的 agent 数量。这件事光靠尾随 OSSEC 的输出日志做不到，所以我写了一个小应用去执行一些 OSSEC 命令并解析输出，叫 [ossec-metrics](https://github.com/slim-bean/ossec-metrics)。它的安装和其他组件一样：

```
cd
mkdir ossec-metrics
cd ossec-metrics
wget https://github.com/slim-bean/ossec-metrics/releases/download/v0.1.0/ossec-metrics-linux-armv7.gz
gunzip ossec-metrics-linux-armv7.gz
chmod +x ossec-metrics-linux-armv7
```

它没有配置文件。我们只需要在同一个目录里创建 `ossec-metrics.service`，内容如下：

```
[Unit]
Description=Ossec Metrics exposes OSSEC info for prometheus to scrape
After=network.target

[Service]
Type=simple
User=root
ExecStart=/home/pi/ossec-metrics/ossec-metrics-linux-armv7
WorkingDirectory=/home/pi/ossec-metrics/
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

复制这个文件：

```
sudo cp /home/pi/ossec-metrics/ossec-metrics.service /etc/systemd/system/ossec-metrics.service
```

## 运行

全部装好之后，就该启动服务了。首先需要 reload systemd 让它发现新的 service 文件：

```
sudo systemctl daemon-reload
```

然后我建议一次启动一个服务，并检查输出里有没有报错：

```
sudo systemctl start prometheus
sudo systemctl status prometheus
```

如果一切正常，你会在输出里看到下面这行，以及最近的日志：

```
Active: active (running) since Thu 2019-08-22 08:54:03 EDT; 2h 10min ago
```

如果服务启动失败，可以看 `status` 的输出，也可以去 `/var/log/syslog` 里找更多信息。

假设一切正常，继续启动其他服务。

```
sudo systemctl start loki
sudo systemctl status loki
sudo systemctl start promtail
sudo systemctl status promtail
sudo systemctl start ossec-metrics
sudo systemctl status ossec-metrics
sudo systemctl start grafana
sudo systemctl status grafana
```

一切工作正常之后，就可以把所有服务设为开机启动：

```
sudo systemctl enable prometheus
sudo systemctl enable loki
sudo systemctl enable promtail
sudo systemctl enable ossec-metrics
sudo systemctl enable grafana
```

## Dashboard

做了这么多，终于到了能看到回报的一步！

在浏览器里访问你树莓派的 IP 地址 `http://192.168.1.100:3000`

**注意：** 你的 IP 大概率不一样；但一定要加上 `:3000` 端口！

登录 Grafana，添加两个新的数据源。先加一个 `Prometheus` 数据源：

再加一个 `Loki` 数据源：

现在你可以导入我创建的两张 dashboard：把鼠标悬停在左侧面板的 + 上，选择 `Import`。

对于 OSSEC Trends 这张 dashboard，粘贴[这份 JSON](https://gist.github.com/slim-bean/0212bfc7d5754cb23eab2eeafb6dd68b)，加载并保存。

对于 OSSEC Summary 这张 dashboard，同样回到 + 菜单里的 `Import`，粘贴[这份 JSON](https://gist.github.com/slim-bean/8c240883b9410fca825cb2750ae06748)。

## 结论

希望你现在也能在便宜的树莓派上拥有自己的 OSSEC 服务器，配上好看的视图，并且能轻松访问历史事件！

当然，你不一定非要在树莓派上跑这套东西；借助 Loki 的可扩展性，你能存储的事件数量没有上限。

顺着这条链路回看，整篇文章真正做的只有一件事：把「只在邮件里出现过一次」的告警，变成 Grafana 里随时能按时间轴回看的两条曲线。

> 💡 **译注**：这里最容易被忽略的是「同一份数据被用了两次」。Promtail 的 `metrics` stage 不写日志进 Loki，而是把刚抽出来的 label 组合成 Prometheus Counter 暴露在 `:8080/metrics` 上——于是「最近 5 分钟防火墙 DROP 次数」这种问题交给 Prometheus 用 PromQL 算，「某个具体事件到底长什么样」才去 Loki 里查原文。这正是 2019 年 Loki 主打的 logs-metrics 关联思路：不要把日志拿去当指标算，而是从日志里顺手生成指标。另外要注意 `retention_period: 720h` 与 `--storage.tsdb.retention.time=30d` 是两个独立设置，日志和指标各存 30 天。

## 总结

- 这套方案的价值不在「装了什么」，而在于把原本只存在邮件里的事件变成了可长期查询的时间序列：日志给出细节，Counter 给出趋势，两者用同一批 label 对齐。
- Promtail 的 `metrics` stage 是全文最值得抄走的一段：不用部署额外 exporter，就能把日志里的字段直接变成 Prometheus 指标。
- 三条容易踩的坑：OSSEC 3.3.0 需要手动补 PCRE；防火墙日志没有时区，必须用 `location` 显式指定；systemd 不跟随软链接，`*.service` 必须用 `cp` 而不能 `ln -s`。
- 作者自己承认的边界很清楚：全在 `/home/pi`、目录结构不一致、Loki `auth_enabled: false`、grafana/loki 的单副本 inmemory ring——这些都只适合单人局域网环境。
- 资源瓶颈是内存：15 台主机靠 1 GB RAM 还能跑，但作者建议换 4 GB 的树莓派 4；他没有拆分各组件的内存占用，别把这条建议当成精确的容量规划依据。
- 想复用这套东西，最省事的路径是先拿作者的两份 dashboard JSON 导入，确认数据源通了，再回头改采集端。

---

> 原文作者：Ed Welch
