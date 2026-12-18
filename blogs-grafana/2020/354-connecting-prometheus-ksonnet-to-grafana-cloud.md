# 把 Prometheus-Ksonnet 连接到 Grafana Cloud

> 原文标题：Connecting Prometheus-Ksonnet to Grafana Cloud
> 原文链接：https://grafana.com/blog/connecting-prometheus-ksonnet-to-grafana-cloud/
> 发布日期：2020-02-25

---

## 核心要点

- 用 Tanka + prometheus-ksonnet 装出来的监控栈只适合单集群自用；多集群统一视图、长期存储、监控数据自身的高可用这三件事它都解决不了。
- Grafana Cloud Hosted Prometheus 补的正是这三块：接收多个集群的指标、做长期存储、本身按高可用设计。
- 接入方式是标准的 `remote_write`：写入地址以 `/api/prom/push` 结尾，读取地址以 `/api/prom` 结尾，用 `user ID` + API Key 做 basic auth。
- 必须给 Prometheus 加一个 `external_labels`（这里叫 `cluster`），否则多集群数据混在一起无法区分，仪表盘也没法按集群切换。
- 改动集中在 `environments/default/main.jsonnet` 的三处：`remote_write`、`external_labels`、以及在 Grafana 里自动加上指向 Cloud 的数据源。

## 导读

这篇是前一篇 Tanka + prometheus-ksonnet 教程的续篇，回答的问题是「本地那套装得好好的监控，什么时候不够用了、怎么接上托管服务」。结论很短：单集群、短期保留没问题，一旦要跨集群看板、要长留存、要监控系统自己不挂，就得把指标再 remote write 一份到 Grafana Cloud。读完你能拿到一份可以直接对照改的 `main.jsonnet`，也会明白为什么「给指标打上集群标签」这件事必须在写入端就做掉。

---

在[上一篇文章](https://grafana.com/blog/2020/02/10/monitoring-setup-made-simple-with-tanka-and-the-prometheus-ksonnet-library/)里，我们演示了如何用 prometheus-ksonnet 库配合 Tanka [安装 Prometheus 和 Grafana](https://grafana.com/blog/2020/02/10/monitoring-setup-made-simple-with-tanka-and-the-prometheus-ksonnet-library/)。这套东西很适合起步，把一套管理良好的监控装起来，但有时候对于监控更大的集群来说还不够。

如果你有多个集群想在同一个仪表盘上看，或者需要长期存储，或者需要监控数据本身具备高可用，那么这套安装单独用就不够了。

好在 Grafana Labs 提供的 [Grafana Cloud](https://grafana.com/products/cloud/) Hosted [Prometheus](https://grafana.com/oss/prometheus/) 产品把这些问题都解决了：它支持长期存储、能接收来自多个集群的指标，而且本身就是按高可用设计的。

把 Prometheus-Ksonnet 接到 Grafana Cloud 上也很简单，这篇博客就来讲怎么接。

## 分步操作

1. 登录 [grafana.com](/) 或创建一个账号。

2. 点击「Hosted Metrics」。

3. 点击「Create Hosted Metrics Instance」。

4. 起个名字，backend 类型选 `Prometheus`，然后点击「Create Hosted Metrics Instance」。

5. 接下来需要记下几个稍后会复用的配置值。在「Grafana Data Source settings」下：*把 URL 抄下来，它是以* *`/api/prom`* *结尾的*。记下你的 `user ID`（是一个数字）。在 `password` 那一栏点击「Generate now」。

6. 给这个 key 起个名字（比如 `prometheus-ksonnet`），角色选 `EditorViewer`，然后点击「Create API Key」。

7. 屏幕上会显示一个 API key，记下来。（别担心，截图里显示的 key 都是无效的。）

8. 在「Sending Data to Prometheus」这一节里，你会看到一段 YAML。从中取出 URL，它以 `/api/prom/push` 结尾。

9. 现在编辑你的 `environments/default/main.jsonnet`。

   它大概长下面这样，只是要把示例里的 URL、user ID 和 API key 换成你自己的值：

   ```jsonnet
   local prometheus = import 'prometheus-ksonnet/prometheus-ksonnet.libsonnet';

   prometheus {
     _config+:: {
       namespace: 'default',
       cluster_name: 'grafana',

       prometheus: {
         cluster: 'my-cluster',
         read_url: 'https://prometheus-us-central1.grafana.net/api/prom',
         write_url: 'https://prometheus-us-central1.grafana.net/api/prom/push',
         user: '10449',
         key: '<your-api-key>',
       },
     },

     prometheus_config+:: {
       global: {
         external_labels: {
           cluster: $._config.prometheus.cluster,
         },
       },
       remote_write+: [
         {
           url: $._config.prometheus.write_url,
           basic_auth: {
             username: $._config.prometheus.user,
             password: $._config.prometheus.key,
           },
         },
       ],
     },

     grafana_datasource_config_map+: $.grafana_add_datasource_with_basicauth(
       'grafana-cloud',
       $._config.prometheus.read_url,
       $._config.prometheus.user,
       $._config.prometheus.key,
     ),
   }
   ```

   这里我们往配置里加了几样东西。给 Prometheus 增加了 `remote write` 配置，让它能找到 Grafana Cloud 并把数据写过去；给我们的 Grafana 实例增加了一个数据源。除此之外，我们还给 Prometheus 的指标加了一个外部标签，用来标记集群名。这意味着我们可以区分来自不同集群的指标，也可以在仪表盘上做一个模板变量，在不同集群之间切换。

> 💡 **译注**：`external_labels` 是 Prometheus 在**发送**数据前统一附加的标签，只在 remote write、federation、告警外发这几条出站路径上生效，不参与本地的查询与去重。这解释了为什么它必须在这里配、而不是在 Grafana 查询里补：一旦成百上千个集群的数据都涌进同一个 Hosted Prometheus，`job`、`instance` 这类标签几乎必然重名、甚至时间序列会互相覆盖，只有写入端打的集群标签才能保证「my-cluster 的 up 指标」和「另一个集群的 up 指标」是两条不同序列，且能作为索引被高效过滤。等数据落库之后再想区分，就只能靠猜。

有了这个 Grafana 实例，我们现在既能查询集群内的本地 Prometheus，*也*能查询 Grafana Cloud 的 Hosted Prometheus 实例。如果后者里面存着其他集群的数据，我们就可以从任意一个 Grafana 实例访问到那些数据。

![接入路径：集群内 Prometheus 抓取并求值告警规则，通过带 basic auth 的 remote_write 推送到 Grafana Cloud 的 /api/prom/push；同一个集群标签让 Grafana 侧可以用模板变量区分数据来源。](/images/posts/grafana/354-connecting-prometheus-ksonnet-to-grafana-cloud/01-remote-write.svg)

## 想了解更多？

想判断 Grafana Cloud——这个高可用、快速、全托管的日志与指标平台——是否适合你的组织，[点这里了解更多](https://grafana.com/products/cloud/)。

准备好现在就试试？

[注册 Grafana Cloud](https://grafana.com/auth/sign-up/create-user)

## 总结

- **先判断「本地装的那套还够不够」**：单集群、短期保留、不要求监控自身高可用，prometheus-ksonnet 完全够用；一旦出现多集群统一看板、长留存、监控系统自身容灾这三种需求中的任意一条，才值得接托管。
- **接入只动三个地方**：`prometheus_config.remote_write`（往哪写）、`global.external_labels`（怎么写才能区分）、`grafana_datasource_config_map`（从哪读）。其余配置交由 prometheus-ksonnet 的默认值，不要为了接 Cloud 去改抓取配置。
- **集群标签必须在写入端加**：`external_labels` 只在出站路径生效，落库后无法补救。省掉这一行的后果是多集群数据在同一份存储里靠 `job`/`instance` 撞名，仪表盘上看不出数据来自谁。
- **read URL 与 write URL 不是同一个端点**：`/api/prom` 用于查询、`/api/prom/push` 用于写入，抄错会得到 404 或 401，而这两类错误在 Tanka 的 diff 里看不出来。
- **API Key 按最小权限发放**：示例用了 `EditorViewer` 角色，key 一旦泄露等同于可读写你的指标数据，不要提交进 Git。
- 一句话：这篇讲的是「本地监控不动，旁路复制一份到托管端」，而不是把监控整体搬上云。

