# 我是如何因 Grafana Loki 而爱上日志的

> 原文标题：How I fell in love with logs thanks to Grafana Loki
> 原文链接：https://grafana.com/blog/how-i-fell-in-love-with-logs-thanks-to-grafana-loki/
> 发布日期：2021-03-24

---

## 核心要点

- 一个「只爱指标、不爱日志」的人，因为家里 Wi-Fi 间歇性掉线被迫去收 syslog，最终被 Loki 改造成了日志爱好者。
- 关键卡点是**协议版本**：Promtail 只吃 IETF Syslog（RFC5424），而作者家里多数设备只会吐更老的 RFC3164——中间必须插入 syslog-ng 做转换。
- 粘合方式极简：syslog-ng 监听 UDP 514，转发到 Promtail 的 TCP 1514；Promtail 再用 `relabel_configs` 把 `__syslog_message_hostname` 提升为 `host` 标签，成为 Loki 的索引维度。
- 转折点是 Loki 2.0 的 **logs to metrics**：第一句 LogQL 就一行 `count_over_time(...)`，把原本只能翻的日志变成了「按无线 AP 分组的时间序列」。
- 作者把整套环境开源成 `grafana-loki-syslog-aio` 的 docker-compose 项目，设备指向 `hostname:514`、浏览器开 `hostname:3000` 就能看到总览面板。
- 故障最终定位：**DHCP 重试过高**加上**最小数据速率设置过于激进**，与 Loki 的查询能力直接相关。

## 导读

这是一篇「日志工具如何改变一个人工作方式」的纪实文，回答的是「手上只有 syslog、十几台设备、指标完全帮不上忙时该怎么办」。结论是：不需要上 ELK 那套重型栈，Loki 单二进制 + Promtail + 一个协议转换器就够，而且真正让日志从「存起来备查」变成「能持续观察」的，是 Loki 2.0 引入的日志转指标能力。读完你会拿到一份可直接抄的 syslog 接入配置、理解 RFC3164 与 RFC5424 的兼容坑，以及一个把日志当指标来画面板的具体思路。

---

作为 [Grafana Labs](https://grafana.com/?pg=how-i-fell-in-love-with-logs-thanks-to-grafana-loki&plcmt=in-text) 的一名高级解决方案工程师，我通常很容易找到技术故障的出路。但最近我家的 Wi-Fi 出了些问题，需要做点排查。这次经历彻底改变了我对日志的看法，我想把故事分享出来，希望能让更多人眼前一亮。（我 1 月曾把这个故事的某个版本发在[个人博客](https://labs.lux4rd0.com/blog/)上。）

先交代点背景：

我一直是个**指标型**的人。我打心底里喜欢图表。我跟日志的有限接触，主要还是在企业 IT 年代——在上百个端点里 grep 一大堆应用日志。你还记得那些建共享 NAS 导出、然后一路写日志直到把文件系统塞满的日子吗？（是啊，我也不记得了……咳咳……）

我家的计算环境里塞满了 10Gb 交换机、多个无线接入点、几盘渲染农场的服务器，还有好几 TB 存储。我一直很难搞清楚网络里新出现的一些问题，也很难随时看到设备到底在干什么。

我的挑战是搞明白：为什么我的无线设备会间歇性连接不稳，以及（如果有的话）哪个无线接入点出的问题最多。但我手上只有 syslog——一个设备用来发送消息和记录事件的标准网络日志协议。指标救不了我。我需要一种能拿到所有这些消息的办法！

一次「Syslog Collector」的网络搜索给了我 342,000 条结果作为起点。那些吸引眼球的「6 个免费 Syslog 服务器」链接大多指向一堆 Windows 工具，而它们每个都只能同时处理少数几台主机。问题在哪？我需要从十几台以上的系统收集数据，而我跑的是 Linux 和 macOS。我想要的是简单，而且我知道找点开源的好东西可能会有用。

## 于是故事变成了我如何爱上日志。还有 Loki。&lt;3

我第一次接触 [Grafana Loki](https://grafana.com/oss/loki/?pg=how-i-fell-in-love-with-logs-thanks-to-grafana-loki&plcmt=in-text) 是在 Grafana Labs 的[最初几天](https://labs.lux4rd0.com/2020/11/journey-into-grafana/)。当你想在微服务场景下把日志和 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-i-fell-in-love-with-logs-thanks-to-grafana-loki&plcmt=in-text)、[Kubernetes](https://kubernetes.io/) 一起发现和消费时，Loki 是个绝佳的方案，它提供了很好的文件与应用端点日志聚合系统。

在我学习 Loki 的一些核心用例时，我并没有立刻意识到它也能用来抓独立的网络日志。但一旦想明白，我立刻就用新部署的 Loki 上手了。

尽管 Loki 的根在 Prometheus 和 Kubernetes，我的目标是搭一个快速起步的独立 syslog 摄取器。Loki 以单二进制方式部署竟然这么容易——无论用命令行还是在 [Docker](https://grafana.com/docs/loki/latest/installation/docker/?pg=how-i-fell-in-love-with-logs-thanks-to-grafana-loki&plcmt=in-text) 里——这意味着我能立刻开始我的项目。部署完 [Promtail](https://grafana.com/docs/loki/latest/clients/promtail/?pg=how-i-fell-in-love-with-logs-thanks-to-grafana-loki&plcmt=in-text)（它负责把日志摄入 Loki）之后，我感觉只花几分钟就要解开我网络里的谜团了。

翻了 [Loki 关于用 Syslog 配置 Promtail 的文档](https://grafana.com/docs/loki/latest/clients/promtail/configuration/?pg=how-i-fell-in-love-with-logs-thanks-to-grafana-loki&plcmt=in-text#syslog)后，我意识到 Promtail 本身**只支持 IETF Syslog（RFC5424）**——这也让我发现，我的设备只支持 RFC3164。幸运的是，我也找到了解决 syslog 困境的最佳办法：[syslog-ng](https://www.syslog-ng.com/)。

syslog-ng 在我这种情况下的用处在于：它可以被启动起来监听 RFC3164（UDP 端口 514），然后把 RFC5424 转发给 1514 端口上的 Promtail——因为我大多数设备只输出旧式 syslog。只需改几处默认配置，我就能把 syslog-ng 和 Promtail 拉到一起，让它们愉快地互相通信。

下图示意这条接入链路：

![syslog 接入链路：设备只吐 RFC3164，syslog-ng 在 UDP 514 收下并转成 RFC5424，经 TCP 1514 交给 Promtail，再由它写入 Loki，最后由 Grafana 用 LogQL 查询。](/images/posts/grafana/623-how-i-fell-in-love-with-logs-thanks-to-grafana-loki/01-syslog-pipeline.svg)

> 💡 **译注**：为什么 Promtail 不直接兼容 RFC3164？因为这两种格式的差别不只是字段多少，而是**结构**：RFC3164 的报文头既没有严格的字段边界，PRI、时间戳、主机名之间允许随意空格，很多设备厂商还各自加了私有前缀，解析时必须靠启发式猜测；RFC5424 则规定了严格的 ABNF 语法与结构化数据（`[key value]`）段，解析结果可预期。Loki 团队选择只实现后者，是为了让 Syslog receiver 的行为确定、标签抽取可依赖——代价就是像作者这样「设备太老」的场景必须外挂一个转换器。这也解释了为什么 syslog-ng 这种看似多余的一层其实不可省略：它承担的是格式归一化，而不是转发。

### syslog-ng 配置

`syslog-ng.conf`：

```conf
source s_local {
    internal();
};

source s_network {
    default-network-drivers(
    );
};

destination d_loki {
    syslog("promtail" transport("tcp") port("1514"));
};

log {
        source(s_local);
        source(s_network);
        destination(d_loki);
};
```

### Promtail 配置

`promtail-config.yml`：

```yaml
server:
  http_listen_port: 9080
  grpc_listen_port: 0

positions:
  filename: /tmp/positions.yaml

clients:
  - url: http://loki:3100/loki/api/v1/push

scrape_configs:

- job_name: syslog
  syslog:
    listen_address: 0.0.0.0:1514
    idle_timeout: 60s
    label_structured_data: yes
    labels:
      job: "syslog"
  relabel_configs:
    - source_labels: ['__syslog_message_hostname']
      target_label: 'host'
```

Promtail 里的这段 relabel 会把向 syslog-ng 发送消息的设备的 hostname 取出来，变成 Loki 用来建索引的 `host` 标签。几分钟之内，我所有主机就已经把 syslog 从网络里流进 Loki，并且能在 [Grafana](https://grafana.com/oss/grafana/?pg=how-i-fell-in-love-with-logs-thanks-to-grafana-loki&plcmt=in-text) 里探索了！

*一张示例面板，展示 Loki 摄取的、由 syslog-ng 转发过来的 syslog。*

> 💡 **译注**：`relabel_configs` 这一步是整个方案的关键，值得单独理解。Loki 与 Elasticsearch 的根本差别在于它**不索引日志正文，只索引标签（label）**——标签组合相同的日志属于同一个 stream，正文被压成 chunk 存进对象存储。所以「哪些字段能成为标签」直接决定了查询能力：如果 hostname 留在正文里，你只能靠全文过滤扫一遍；把它提升为 `host` 标签之后，`{host="ap-2f"}` 就是一个索引级的前缀过滤，代价极低。反过来说，标签也是**基数炸弹**的来源：把 request_id、用户 ID 这种高基数字段写成标签会直接把 index 撑爆。作者这一步选 hostname 是对的，因为它天然是低基数、且正好是他排查问题的分组维度。

## 我梦想中的面板

就在我这一轮网络排查前后，Grafana Labs 的一位首席解决方案工程师 [Ward Bekker](https://grafana.com/author/ward/?pg=how-i-fell-in-love-with-logs-thanks-to-grafana-loki&plcmt=in-text) 给我们团队做了一场关于 [Loki 2.0 发布](https://grafana.com/blog/2020/10/28/loki-2.0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki/?pg=how-i-fell-in-love-with-logs-thanks-to-grafana-loki&plcmt=in-text) 的宣讲。他展示了一些新的面板示例，并且毫不迟疑地对我说：「Dave，你看把日志变成指标有多容易。」他成功吸引了我的注意！

我回到面板搭建的工作上，把（现在已能轻松采集的）所有设备日志接上，用 Loki 刚发布的「logs to metrics」魔法加工了一遍。最终结果就是：按无线接入点分组的、随时间变化的汇总计数！

这是我开启日志转指标之旅的第一句 LogQL 查询：

`count_over_time({host=~"$hostname", job="syslog"}[$__interval] |="$filter")`

下面的例子展示的是：按 hostname（`$hostname`）过滤后随时间变化的日志条数，来源是我的 syslog Promtail job（`syslog`），过滤条件是 Grafana 变量里的自由文本搜索串（`$filter`）`auth_failures`。

> 💡 **译注**：这句查询值得逐段拆开看，因为它一次性用上了 Loki 的几个设计特性。`{host=~"$hostname", job="syslog"}` 是**流选择器**，只做索引级匹配，`=~` 支持正则所以能接 Grafana 的多选变量；`[$__interval]` 是 Grafana 自动算出的区间，保证面板按缩放级别自适应聚合粒度；`|=` 是**行过滤**运算符，表示「正文里包含这个子串」，`$filter` 是变量插值。与 PromQL 最大的区别在最后一段：Prometheus 里你只能对数值做运算，而 LogQL 在这里把「日志行数」变成了一个可聚合的数值——这就是 logs to metrics 的全部含义：**不改变存储，改变的是查询时能问什么问题**。

稍加调整面板后，我就能把另外一些网络设备的其他类型 syslog 消息也可视化出来，比如我的网络网关、服务器的 IPMI 状态和 NAS 详情。我现在可以回翻自己的日志历史，而在此之前，那一片对我完全是不可见的。我还找到了一种从视觉上理解所采集消息频率与类型的办法，以及一个对所有日志做自由文本过滤的简便方式。真是日志**和**指标！

## 把 Grafana、Loki 和 Syslog 整合成一个一体化项目

我上手 Loki、开启日志之旅的过程相当简单，我相信这也体现了把开源方案连起来解决眼前问题有多快多容易，即便是在家庭实验室的场景下。

我想把配置分享出来，让其他抗拒日志的人也能看到光，于是我创建了一个被我称作 Loki Syslog AIO 的「一体化」docker-compose 项目。

这个快速示例项目让你能在一台 Linux 服务器上用 docker-compose 跑起上述所有服务。把你的网络设备指向（`hostname:514`），然后登录 Grafana（`hostname:3000`），你就会看到「Loki Syslog AIO – Overview」面板。

对那些想看幕后细节的人，我为每个主要服务（Grafana、Loki、MinIO、Docker 和主机指标）都附上了预置的性能总览面板。你会在 Loki Syslog AIO – Overview 面板顶部看到通往各「Performance Overview」的下拉链接，也有链接能把你带回起始面板。如果你手边暂时没有 syslog 设备、又想试试这个面板，我还做了一个可选的 syslog 生成器容器。

更多搭建细节与下载，请看我的 [Grafana Loki Syslog AIO GitHub](https://github.com/lux4rd0/grafana-loki-syslog-aio) 仓库。我的 Loki 面板示例也收录在 Grafana 的[社区面板库](https://grafana.com/grafana/dashboards/13766?pg=how-i-fell-in-love-with-logs-thanks-to-grafana-loki&plcmt=in-text)里。

如果你想知道 Loki 到底帮我查出我家实验室服务器掉连接的原因没有，答案是：查出来了！它们与 **DHCP 重试过高**以及**最小数据速率控制上过于激进的设置**有关。谢谢 Loki！

*要想最省事地开始用 Grafana、Prometheus、Loki 和 Tempo 做链路追踪，就用 Grafana Cloud，我们[最近新增了免费套餐并升级了付费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=how-i-fell-in-love-with-logs-thanks-to-grafana-loki&plcmt=in-text)。如果你还没在用 Grafana Cloud，[今天就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)，看看哪个套餐适合你的场景。*

---

## 总结

- **先看协议版本，再动手接**：Promtail 的 syslog receiver 只吃 RFC5424，遇到只吐 RFC3164 的老设备必须前置转换器；这一步不确认，后面所有配置都是白费。
- **转换器选谁不重要，格式归一化这个动作不能省**：syslog-ng 只是作者手边的选择，rsyslog、vector 都能做同样的事，关键是输出必须是严格合法的 RFC5424。
- **标签设计决定查询上限**：把 hostname 从正文提取成 `host` 标签，才能实现索引级过滤并按设备分组；同时要克制，高基数字段绝不能做标签。
- **日志的价值在「能不能持续观察」而不在「存了多少」**：`count_over_time` 一行就把日志接进了指标语义，这是 Loki 2.0 之后才成立的用法，也是文章标题里「爱上」的实际来源。
- **家庭实验室同样适用这套方法**：项目规模小不代表排查逻辑不同，DHCP 重试、无线速率控制这类问题的定位方式与企业环境一致。
- 一句话：不需要重型日志平台，一条 syslog-ng → Promtail → Loki → Grafana 的链路，加上一句 `count_over_time`，就能把「只能 grep 的日志」变成「能盯着的指标」。
