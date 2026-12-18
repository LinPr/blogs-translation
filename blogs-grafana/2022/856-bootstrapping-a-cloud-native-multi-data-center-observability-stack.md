# 从零搭一套云原生、跨多数据中心的观测栈

> 原文标题：Bootstrapping a cloud native multi-data center observability stack
> 原文链接：https://grafana.com/blog/bootstrapping-a-cloud-native-multi-data-center-observability-stack/
> 发布日期：2022-02-11

---

## 核心要点

- 触发点是 2021 年 3 月 OVHcloud 数据中心大火：很多公司应用跑在两个 DC，观测栈却只有一个，DC 一挂就彻底失去可见性。
- 用 Consul 做服务发现 + prepared query，让 `grafana.service.consul` 这类域名在本地 DC 失联时自动转发到另一个 DC。
- Grafana 自身的高可用靠 MySQL 主主复制（PostgreSQL 没有开源的主主复制，SQLite 是本地文件，都不可选），两个实例各写本地库再互相同步。
- Prometheus 不做复制，改用内置的 Consul SD，每个 DC 只抓本 DC 带 `metrics` tag 的服务；Loki 让 Promtail 双写两个 push 端点。
- Tempo 最麻烦，靠 Grafana Agent v0.14 新增的 Tempo `remote_write` 作代理：trace 先发到 Agent，再由它双写到两个 DC 的 Tempo。
- Alertmanager 反而最简单：加 `--cluster.peer` 参数组成集群后自动去重，Prometheus 侧只需多列一个 target。

## 导读

这篇文章回答一个很具体的问题：当公司应用已经双数据中心部署，观测栈能不能也做到「随便杀掉一个组件、甚至整个机房，仍然看得见应用」？作者的答案是能，但不是靠某一项技术，而是给每种信号单独挑一种复制策略——Grafana 用 MySQL 主主复制共享状态，Prometheus 各自抓本地不做复制，Loki 靠 Promtail 双写，Tempo 靠 Grafana Agent 当代理双写，Alertmanager 靠集群 peer 去重。读完你会拿到每一段的具体配置，也能看清这套「双活」的边界：它换来的是存活能力，代价是两倍的存储与写放大。

---

*Bram Vogelaar 是 [The Factory](https://www.thefactory.nl/) 的 DevOps 云工程师，他最近在 Grafana Labs 的 EMEA meetup 上做了一场可观测性入门分享。*

当我和客户交流时，他们可能会说自己的应用跑在两个数据中心里，但稍微多问几句就会发现，他们的观测栈其实只存在于其中一个。

这个发现去年三月狠狠击中了我。欧洲最大的云服务商之一 OVHcloud 旗下一个数据中心[发生大火](https://www.reuters.com/article/us-france-ovh-fire/millions-of-websites-offline-after-fire-at-french-cloud-services-firm-idUSKBN2B20NU)，造成大规模中断，法国政府等知名客户都在受影响之列。

事故第二天，负责质量管理的同事问我：我们能不能扛住类似的灾难？这促使我开始研究，如何把单一的观测栈演进成跨多个数据中心的高可用形态。

所幸我们用的工具——做追踪的 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 和做日志的 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)——本身就能在微服务架构里做复制。但我们能不能在多个数据中心里跑多份实例？我们现在的状态，算不算「可以比较从容地」丢掉一个组件、甚至一整个园区？（也就是说，我们还有能力看到应用里正在发生什么吗？）

在最近一场 Grafana Labs EMEA meetup 上，我把我们部署的这套云原生多数据中心观测栈完整讲了一遍，所以上面所有问题的答案都是「能」。

下面是整个过程的拆解。

## 引入 Consul

我演进后的观测栈引入了 [Consul](https://www.hashicorp.com/products/consul)——一个由 HashiCorp 构建和维护的开源服务发现工具，内置键值存储与服务网格能力。

我们可以用下面这段 JSON，把 Grafana 声明成 Consul 里的一个服务：

```
{
	"service": {
		"checks": [{ "http": "http://localhost:3000", "interval": "10s" }],
		"id": "grafana",
		"name": "grafana",
		"port": 3000,
		"tags": ["metrics"]
	}
}
```

它让 Consul 通过向本机发一个 HTTP 请求来检查服务健康状态，并在健康时把这个服务通告给平台上其他地方。配置好之后，我们就可以像查询任何 DNS 服务器一样查询 Consul，问它某个服务在哪里。

```
dig @127.0.0.1 -p 8600 grafana.service.consul ANY
```

你甚至可以把 Consul 接进数据中心的 bind 或 unbound DNS 服务器。

## 连接 Consul 集群

Consul 可以通过联邦（federating）集群的方式具备多数据中心感知能力，但它做键值存储与服务查询时，始终只用本地数据中心的集群数据。在我们的例子里，有两个数据中心——姑且就叫 DC1 和 DC2——它们已经连通。

连通之后，两个 Consul 集群彼此知道对方存在，但一次 DNS 查询不会自动从一个集群跑到另一个集群去。为此我们需要一个 prepared query，用 curl 向 Consul server POST 下面这段 JSON 就能建出来。

```
curl http://127.0.0.1:8500/v1/query --request POST --data @- << EOF
{
    "Name": "grafana",
    "Service": {
        "Service": "grafana"
        "Failover": {
            "Datacenters": ["dc2"]
        }
    }
}
EOF
```

上面这个名为 "grafana" 的 prepared query 会把两个集群配好，使得 DC1 出故障时，DNS 请求被转发到 DC2。对 DC2 里的 Grafana 服务，我们建一个方向相反的同款查询。无论哪种情况，只要服务出现中断，就会自动切到另一端，除了 Consul 判定本地数据中心里服务已挂所需的那一小段时间之外，没有人会注意到。

下图是这条 DNS 查询的走向：

![prepared query 让同一个服务域名在本地 DC 健康时直连本地实例，本地失联时才把查询转发到另一个 DC，因此故障转移对调用方是透明的。](/images/posts/grafana/856-bootstrapping-a-cloud-native-multi-data-center-observability-stack/01-failover.svg)

## 连接 Grafana 实例

接着我需要某种办法让两个 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 实例互相通信。Grafana 有三种数据库后端：SQLite、PostgreSQL 和 MySQL。SQLite 用的是磁盘上的本地文件，显然不具备扩展性。PostgreSQL 没有开源的主主复制方案，所以总会存在一个主数据中心和一个从数据中心，写入数据存在延迟。于是我选的数据库是 [MySQL](https://grafana.com/docs/grafana/latest/datasources/mysql/?pg=blog&plcmt=body-txt)，它支持主主复制。这样 Grafana 始终写本地 MySQL，本地数据再被复制到另一个实例，反之亦然。

> 💡 **译注**：为什么这里非「主主复制」不可？因为 Grafana 的状态不是只读的——看板、数据源、用户、告警规则都写在数据库里。如果只有一个主，那么从数据中心的那台 Grafana 在故障切换前是只读或者完全不可用的，等于「高可用」只保住了数据、没保住写入能力。主主复制让两边都能写，代价是冲突处理：MySQL 的 auto-increment 需要配置 `auto_increment_increment` 与 `auto_increment_offset` 让两侧 ID 段错开，否则并发写入会撞主键。原文没有展开这层，但它正是「主主」在生产里最容易踩的坑。

接下来是更新 Grafana 里的数据源。与其把它们直接指向本地的 Loki 或 Prometheus，你可以直接用 prepared query 生成的 DNS 条目（例如用 `loki.query.consul:3100` 代替 `192.168.43.40:3100`）。

## 连接 Prometheus

[Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 的高可用该怎么做？做联邦？读两次？写两次？

针对这个方案，我的提议是：Prometheus 恰好内置了 Consul 服务发现选项。所以与其维护一长串要抓取的目标，我改掉了 DC1 的配置，让它用本地 Consul 集群去发现 DC1 里所有声明了 "metrics" tag 的服务，然后抓取它们。于是 Consul 里带正确 tag 的一切都会自动被抓进 Prometheus，你从那里开始搭看板。对 DC2，我们复制这份配置，把 DC1 换成 DC2。

```
- job_name: DC1
  scrape_interval: 10s
  consul_sd_configs:
      - server: localhost:8500
        datacenter: dc1
        tags:
            - metrics
- job_name: DC2
  ...
```

## 连接 Grafana Loki

对 Grafana Loki 来说，方案很简单：你可以配置本地 [Promtail](https://grafana.com/docs/loki/latest/clients/promtail/?pg=blog&plcmt=body-txt)，让它把日志推到两个端点。（注意：这里我用 IP 地址而不是查询出来的域名，因为我想确保它确实被写了两次。）

```
clients:
- url: https://192.168.43.40:3100/loki/api/v1/push
- url: https://192.168.43.41:3100/loki/api/v1/push
```

## 连接 Grafana Tempo

Grafana Tempo 是整套栈里最难配的。我们反复问着和前面一样的问题：发两次？写两次？读两次？

然后问题变成：我们是不是该引入一个代理？

[Grafana Agent](https://grafana.com/docs/agent?pg=blog&plcmt=body-txt) 的配置就在这里登场：

```
tempo:
    configs:
    - name: default
      receivers:
          zipkin:
      remote_write:
      - endpoint: 192.168.43.41:55680
      - endpoint: 192.168.43.40:55680
```

在 [Grafana Agent](https://grafana.com/docs/tempo/latest/configuration/grafana-agent/?pg=blog&plcmt=in-text) v0.14 里，他们为 Tempo 发布了 `remote_write`，这让它成为一个出色的代理，也正是我们需要的。

在我们的用法里，所有追踪 agent 都不再直接推给 Tempo，而是把 Grafana Agent 当作端点，再由它 remote write 到我的两个 Tempo 实例。这需要配置上做点改动：Grafana Agent 现在有一个 receiver，在这个例子里是 [Zipkin](https://grafana.com/docs/grafana/latest/datasources/zipkin/?pg=blog&plcmt=body-txt)，我往里写，它往两个不同的端点写。一个是本地数据中心，另一个是第二个（故障转移）数据中心。

接下来我们还要为 [OpenTelemetry](https://grafana.com/blog/2021/09/23/intro-to-distributed-tracing-with-tempo-opentelemetry-and-grafana-cloud/?pg=bootstrapping-a-cloud-native-multi-data-center-observability-stack&plcmt=in-text) 数据用一个 receiver，监听不同的端点与端口，所以务必把防火墙相应放开。（相信我，那是我人生中再也拿不回来的两小时！）

```
distributor:
    receivers:
        zipkin:

distributor:
    receivers:
        otlp:
            protocols:
                grpc:
```

## 连接 Alertmanager

Alertmanager 的高可用要简单得多！你只要加一个额外参数，大意是说「我是一个集群，我的同伴在下面这些端口上」。之后它们开始互相通信并对告警去重。在 Prometheus 侧，你需要在 `prometheus.yaml` 里多加一个 target。

```
[Unit]
ExecStart=/usr/local/bin/alertmanager \
--config.file=/etc/alertmanager/alertmanager.yaml \
--storage.path=/var/lib/alertmanager \
--cluster.advertise-address=192.168.43.40:9094 \
--cluster.peer=192.168.43.41:9094

alerting:
  alertmanagers:
  - static_configs:
      - targets:
        - 192.168.43.40:9093
        - 192.168.43.41:9093
```

## 结论

![两个数据中心里完全对等部署的观测栈](https://a-us.storyblok.com/f/1022730/ec6062cd65/multi-cloud-observability-stack-diagram.jpg)

在完全复制的观测部署里，我没有把所有代码行都拷一遍，因为那基本会变成一团乱麻。我改为只补上必要的额外配置行和全部关键组件，让同一套栈在两个不同数据中心里跑起来。现在我可以杀掉任何一个元素、或者整个数据中心，而心里清楚自己仍有一套能完整工作的观测栈。

整套复制关系汇总如下：

![五种组件、五种复制策略：Grafana 靠 MySQL 主主复制，Prometheus 各自抓本地不做复制，Loki 与 Tempo 靠写入端双写，Alertmanager 靠集群 peer 去重。](/images/posts/grafana/856-bootstrapping-a-cloud-native-multi-data-center-observability-stack/02-replication.svg)

*关注 GitHub 上的 [Grafana Agent 开源项目](https://github.com/grafana/agent)，并加入 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=bootstrapping-a-cloud-native-multi-data-center-observability-stack&plcmt=in-text) 的 [#agent](https://grafana.slack.com/archives/C01050C3D8F) 频道参与讨论。*

*想和社区分享你的 Grafana Agent 技巧？写信到 [stories@grafana.com](mailto:stories@grafana.com)。*

## 总结

- **核心思路是「每种信号单独选复制策略」**：没有一套通用开关能把整套栈变双活，Grafana、Prometheus、Loki、Tempo、Alertmanager 各自的最优解并不相同。
- **写放大是明码标价的代价**：Promtail 双写、Agent 双写、MySQL 主主复制，都意味着每个字节存两份、每条日志跨 DC 传两次。作者是刻意选择「宁可多写，也要确保写两次」的。
- **Prometheus 是这套设计里的例外**：它不复制数据，每个 DC 用 Consul SD 只抓本地的目标。因此两个 DC 的指标并非互为副本，杀掉一个 DC 时你看到的是「另一个 DC 的视图」，而不是「完整视图的备份」。
- **最容易踩的坑在防火墙与端口**：Grafana Agent 同时开 Zipkin 与 OTLP receiver、监听不同端口，配置对了但防火墙没放开，表现就是「trace 发出去没回来」，作者为此花了两小时。
- 一句话：这套方案换来的是「杀掉任一组件的存活能力」，付出的则是双份存储、双份跨 DC 流量，以及一份需要人工维护对称性的配置。
