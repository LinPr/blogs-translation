# 我们如何用 Grafana + Prometheus 告警彻底消灭「证书过期」导致的服务中断

> 原文标题：How we eliminated service outages from ‘certificate expired’ by setting up alerts with Grafana and Prometheus
> 原文链接：https://grafana.com/blog/how-we-eliminated-service-outages-from-certificate-expired-by-setting-up-alerts-with-grafana-and-prometheus/
> 发布日期：2020-11-26

---

## 核心要点

- 整套方案「低代码」：复用现成的 [blackbox exporter](https://github.com/prometheus/blackbox_exporter)，只写两份配置，不需要自己开发 exporter。
- 关键指标只有一个：`probe_ssl_earliest_cert_expiry`，减去 `time()` 就是剩余秒数，不需要额外的计算脚本。
- 用 Grafana 7 的 table panel 把证书剩余时间、`probe_http_status_code`、五段连接耗时放进同一行，靠 **Outer join**（按 `instance`）+ **Organize Fields** 两个 transform 实现。
- 告警规则 `probe_ssl_earliest_cert_expiry - time() < 86400 * 30`，配 `for: 5m`，30 天预警；改天数只需改表达式末尾的乘数。
- 过期后的兜底告警是 `probe_ssl_earliest_cert_expiry - time() < 0`，作为「不幸已经发生」的兜底通知。

## 导读

这篇文章回答的是一个每年都会重演的问题：证书到期时间明明写在日历上，为什么还是会把服务搞挂。OpenAdvice 的答案不是加强流程，而是把「还剩几天」变成一个被持续采集的时序指标，再用 30 天提前量自动告警——把依赖人记忆的事情交给 Prometheus。读完你能拿到一份可以直接抄的配置：blackbox exporter 的模块定义、Prometheus 的 relabel 写法、以及 Grafana 7 里把六条查询拼成一行的 transform 组合。

---

*在 Grafana Labs，我们很幸运能与全球众多合作伙伴共事。从这些合作中，我们得到很多灵感——Grafana 和 Prometheus 可以怎样巧妙地用于服务监控与可用性。我们看到了合作伙伴 OpenAdvice 为其客户群设计的这个用例，觉得实在太好，不该藏着。告别那种「关键指标缺失、花好几个小时排查服务可用性问题，最后才发现不过是某个端点的证书过期了」的漫长折磨吧——最糟的是，你还会发现它本来完全可以避免！下面我们把 Malte 请出来，讲讲你怎么自己落地这套方案！*

大家好！我叫 Malte，是德国 [OpenAdvice](http://www.openadvice.de) 的顾问。我们为客户提供开源和商业的监控解决方案。两种情况下我们都用 Grafana 做 dashboard，所以与 Grafana Labs 合作、为 DACH 地区提供 on-premise 的 Grafana Enterprise，是顺理成章的一步。

大多数客户都有一个共同点：或多或少，证书过期都造成过问题。理论上不该如此——确切的到期日期是已知的，更新流程也是已知的。但问题依然存在！

这篇博客给出一个简单而有效的方案：用 [Prometheus](https://grafana.com/oss/prometheus?pg=how-we-eliminated-service-outages-from-certificate-expired-by-setting-up-alerts-with-grafana-and-prometheus&plcmt=in-text) 监控证书到期时间，用 [Grafana](https://grafana.com/oss/grafana?pg=how-we-eliminated-service-outages-from-certificate-expired-by-setting-up-alerts-with-grafana-and-prometheus&plcmt=in-text) 可视化，并借助 Grafana 7 里[新版 table 可视化](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/?pg=how-we-eliminated-service-outages-from-certificate-expired-by-setting-up-alerts-with-grafana-and-prometheus&plcmt=in-text#ux-enhancements-and-unified-data-model)的能力。

效果长这样——一眼看尽所有证书：距离过期还有多久、HTTP 响应码，以及连接相关的指标。

## 导出与抓取指标

幸运的是，已经有一个现成的 [blackbox exporter](https://github.com/prometheus/blackbox_exporter) 可用，它提供了我们收集这些数据所需的一切，所以这是个「低代码」实现。我们只需要操心配置，不用自己写 exporter！

blackbox exporter 用来监控 HTTP(S) 页面。通过监控一个 `[host:port]` 组合，我们可以拿到 SSL 证书信息，从中自动获取到期日期，并用 `probe_ssl_earliest_cert_expiry` 指标算出剩余时间。

blackbox exporter 的配置非常简单，由两部分组成：

1. 首先是 [blackbox.yml](https://github.com/prometheus/blackbox_exporter/blob/master/blackbox.yml) 本身：只要配置下面这个 module 就能导出指标。

   ```yaml
   modules:
     http_2xx:
       prober: http
       http:
         preferred_ip_protocol: "ip4"
         tls_config:
           insecure_skip_verify: true
   ```

2. 然后更新 Prometheus 服务端的抓取目标，为 blackbox exporter 加一个 scrape job（[prometheus.yml](https://github.com/prometheus/prometheus/blob/2bd510a63e48ac6bf4971d62199bdb1045c93f1a/documentation/examples/prometheus.yml)），把这些指标采集回来。

   ```yaml
   - job_name: 'blackbox'
     metrics_path: /probe
     params:
       module: [http_2xx]
     static_configs:
       - targets:
         - https://websrv01.openadvice.de
         - https://www.openadvice.de
         - https://oa-win2016-oa.int.openadvice.de
         - https://portal.openadvice.de
         - https://xwiki.int.openadvice.de
     relabel_configs:
       - source_labels: [__address__]
         target_label: __param_target
       - source_labels: [__param_target]
         target_label: instance
       - target_label: __address__
         replacement: <blackboxexporter_IP>:9115  # Blackbox exporter 抓取地址
   ```

从这两段配置你可以看到，我们正在从多个 HTTPS 端点及其关联证书抓取指标。随着服务增长，增加更多 target、监控更多 URL 非常简单，而且可以在你的 provisioning pipeline 里自动化。

> 💡 **译注**：这里的三条 `relabel_configs` 是整套方案能跑起来的关键，也是最容易被抄错的地方。平时 `__address__` 就是「被抓取的机器」，但 blackbox exporter 是**探针而非数据源**：它自己去探目标，Prometheus 只是来问结果。所以要把真实目标塞进 `__param_target`（变成 `/probe?target=...` 的查询参数），再把 `__address__` 改写为 exporter 自己的地址——否则 Prometheus 会直接去抓那个 HTTPS 页面，拿到一坨 HTML 而不是指标。最后把 `__param_target` 复制到 `instance`，是为了让最终指标上的 `instance` 标签显示真实目标名，而不是 exporter 的 IP，否则所有 target 在面板上会长得一模一样。

`insecure_skip_verify: true` 也值得单独说一句：探针只关心「证书什么时候过期」，不关心「证书是否被信任」。打开校验会让自签名的内部站点直接探测失败，反而采不到到期时间——用在这里是刻意的取舍，不要顺手抄到需要严格校验的场景。

## 在一张面板里汇总

既然指标已经有了，就能很快在 Grafana 里做可视化。我们在 Grafana 7 里做了一个新的 table 面板，把所有相关指标放进同一张表。

下面逐步说明，同时我们也把这张表做成的 dashboard 上传到了开源 Grafana dashboard 仓库：[Dashboard ID: 13230](https://grafana.com/grafana/dashboards/13230?pg=how-we-eliminated-service-outages-from-certificate-expired-by-setting-up-alerts-with-grafana-and-prometheus&plcmt=in-text)。欢迎导入、探索，并改成你自己的版本！

### 几条 Prometheus 查询

这个例子里我们把查询保持得很简单。

**剩余时间：**

`probe_ssl_earliest_cert_expiry-time()`

> 💡 **译注**：`probe_ssl_earliest_cert_expiry` 是 exporter 探到的**证书绝对到期时间**（Unix 时间戳秒），不是「还剩多少天」。减去 `time()` 之后得到的是「还能活多少秒」，单位是秒不是天——要显示成人类可读的天数，得在面板里设 unit 为 `s` 并让 Grafana 做换算，或者在表达式里除以 86400。搞错这一点，你看到的就是一个几十亿的数字。

**HTTP 状态码：**

`probe_http_status_code`

**所有 HTTP 耗时查询：**

`probe_http_duration_seconds{phase="resolve"}`

`probe_http_duration_seconds{phase="connect"}`

`probe_http_duration_seconds{phase="tls"}`

`probe_http_duration_seconds{phase="processing"}`

`probe_http_duration_seconds{phase="transfer"}`

### 一两个 transformation

我们还用上了 Grafana 7 新的「Transform」能力：以 `instance` 字段做 **Outer join**，把所有查询的结果合并到同一行显示。

**Organize Fields** transform 则用来筛选面板里显示哪些列。

### 再来点 series override

table 可视化里我们最喜欢的新功能之一，是每一列都可以设「Cell Display Mode」。我们给「Certificate expires in」和「HTTP Code」两列选了醒目的背景色；连接性能那几列用「LCD Gauge」，既清晰又有种复古的好看 :)

下图是这条链路的数据流向：

![证书到期监控链路：blackbox exporter 主动探测每个 HTTPS 端点，一次 probe 同时产出证书到期时间与 resolve/connect/tls/processing/transfer 五段耗时，Prometheus 只负责抓取与求值，Grafana 再把多行结果 join 成一行。](/images/posts/grafana/550-how-we-eliminated-service-outages-from-certificate-expired-by-setting-up-alerts-with-grafana-and-prometheus/01-cert-flow.svg)

## 告警

上面几节里，我们为 HTTPS 连接做了一张漂亮的 table 面板。它视觉冲击力很强，但我们不会一直盯着 dashboard 看，所以仍然需要「证书快过期时」的通知。为此我们在 Prometheus 配置文件里定义了下面这条告警：

```yaml
- name: ssl_expiry
  rules:
  - alert: Ssl Cert Will Expire in 30 days
    expr: probe_ssl_earliest_cert_expiry - time() < 86400 * 30
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "SSL certificate will expire soon on (instance {{ $labels.instance }})"
      description: "SSL certificate expires in 30 days\n  VALUE = {{ $value }}\n  LABELS: {{ $labels }}"
```

当然，你可以很容易地把告警改成别的天数，只需要调整表达式末尾的乘数，比如改成 10 天：

`expr: probe_ssl_earliest_cert_expiry - time() < 86400 * 10`

别忘了同步改掉告警名称和描述 :)

而在「不幸已经发生」的情况下——证书真的过期了——你需要另一条通知。可以看看 [Alertmanager 配置](https://prometheus.io/docs/alerting/latest/configuration/)，了解能把告警发到哪些渠道：

`expr: probe_ssl_earliest_cert_expiry - time() < 0`

> 💡 **译注**：30 天和 0 这两条规则的分工不是冗余，而是把「有时间修」和「已经在挂」分成两种响应级别。30 天那条的 `for: 5m` 也不只是为了防抖：blackbox 探针可能偶发失败，没有 `for` 的话一次探测抖动就能把值班的人半夜叫起来。真正的坑在于**这条规则依赖 probe 成功**——如果某个端点彻底连不通，`probe_ssl_earliest_cert_expiry` 会直接缺失（无数据），而不是变成 0，于是「证书过期告警」不会响。「服务挂了」必须另外用 `up == 0` 或 `probe_success == 0` 来兜，这是这类探针式监控最常见的盲区。

## 结论

用 Prometheus + Grafana 监控证书和连接，是任何通过 HTTPS 提供服务的人都该做的事。

用更早版本的 Grafana 也能做出类似效果，但有了 Grafana 7 的功能，我们可以把所有东西放进一张紧凑的 table，而不会让 dashboard 在视觉上过载；证书和连接的问题扫一眼就能跳出来！

如果对本文有任何疑问、有更多想法，或者在集成时需要帮助，欢迎联系我们：

[OpenAdvice 网站](http://www.openadvice.de)

[OpenAdvice 的 LinkedIn](https://www.linkedin.com/company/openadvice/)

OpenAdvice 技术联系人：[Malte Grimm](mailto:mgrimm@openadvice.de)

OpenAdvice 商务联系人：[Jeanette Fürst](https://www.linkedin.com/in/jeanette-fuerst/)

---

## 总结

- **把「人记日历」换成「机器看指标」**：证书到期本来就是确定性事件，唯一的不确定性在执行，所以正确的落点是持续采集 + 自动告警，而不是加一条 checklist。
- **实现成本几乎全在配置**：blackbox exporter 已经有了，你只需要一个 module 定义和一段 relabel；这也意味着它可以被完全纳入 provisioning pipeline，跟着服务一起长。
- **Grafana 7 的 transform 是这张面板的支点**：Outer join 把六条独立查询按 `instance` 拼成一行，Organize Fields 再裁掉噪声列；没有这两个能力，同样的信息要摊成六张表。
- **告警要成对设计**：「30 天预警」负责留出修的时间，「小于 0」负责事后兜底；两条用的都是同一个指标，改天数只改乘数。
- **最大的盲区是探针自身失败**：probe 打不通时指标缺失而非归零，证书告警不会触发——必须用 `probe_success` / `up` 单独兜住「根本探不到」这种情况。
- 一句话：这套方案的本质不是「监控证书」，而是把一件低频、致命、且完全可预测的事故，转化成一条提前 30 天就会响的时序规则。
