# 用 Istio 和 Grafana Cloud 把应用日志变成指标

> 原文标题：Transforming application logs into metrics with Istio and Grafana Cloud
> 原文链接：https://grafana.com/blog/transforming-application-logs-into-metrics-with-istio-and-grafana-cloud/
> 发布日期：2022-02-12

---

## 核心要点

- Istio 的 Envoy sidecar 会把每次请求写进 access log，URL 里就带着 `?tags=formal` 或 `?tags=geek`——业务问题所需的原料在日志里已经齐了。
- Promtail 的 `pipeline_stages` 能在推送日志的同一趟里做 `regex` 提取 → `labels` 打标 → `metrics` 聚合，指标前缀 `analytics_`、类型 `Counter`、动作 `action: inc`。
- 产出的 `analytics_filter` 指标由 Prometheus 抓取（`sum(rate(analytics_filter[30s])) by (filter)`），经 remote_write 进 Grafana Cloud；日志本身同时进 Grafana Cloud 的 Loki。
- 示例环境需要：Kubernetes 集群（示例用 Kind）、`istioctl` 1.12.1、Helm、Grafana Cloud 免费账号；创建 API key 时角色必须选 `MetricsPublisher`。
- 备选路径是用 Grafana Agent 一体化替代 Prometheus + Promtail 两套部署，它自带服务发现、WAL、remote_write 与 Promtail 能力。

## 导读

这篇文章要解的是一个很常见的矛盾：业务问题（哪类袜子被筛得最多）需要的维度信息只存在于访问日志里，而看板和告警需要的是指标。作者的解法是不额外部署一套解析服务，而是让 Promtail 在「转发日志」的路上顺手把日志解析成 counter——日志照旧进 Loki，指标同时进 Prometheus。整条链路从 Istio access log 一直走到 Grafana Cloud 上的一块面板，每一步都给了可直接照抄的配置与查询语句。读完你不仅能复现这个「日志转指标」的套路，也能判断它什么时候该用、什么时候该换成 Grafana Agent 那套更省事的一体化方案。

---

*Antonio Berben 是 [solo.io](http://solo.io/) 的 Field Engineer，负责 [Gloo Mesh](https://www.solo.io/products/gloo-mesh/)（基于 Istio）与 [Gloo Edge](https://www.solo.io/products/gloo-edge)（基于 Envoy）。他是 Kubernetes 爱好者，最喜欢的一句话是 David Livingstone 的「I will go anywhere, provided it be forward」。可以在 [Twitter](https://twitter.com/antonio_berben) 上找到并关注 Antonio。*

*Kim Uyttebrouck 是一位经验丰富的管理者，在职业与个人生活中都有与成功团队共事的可靠记录。他是常驻比利时鲁汶的 DevOps 爱好者，喜欢了解新技术。业余时间他为短距离铁人三项做训练。*

**你真的知道你的客户在找什么吗？**

要发现新的商业机会，一条路径是：分析你的系统、采集你真正需要的数据，然后用一张信息量充足的图把它可视化出来！

日志痕迹是很好的起点，因为它们通常包含关于客户兴趣的有用信息。你只需要把它们转换一下。

这篇博客会展示如何把 Promtail 采集到的 Istio 访问日志原始数据，转换成有价值的指标，并在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 里可视化。

## 场景

假设你的电商平台在卖不同款式的袜子。客户可以按自己的兴趣筛选袜子目录。你想弄清楚，被「formal（正式）」或「geek（极客）」筛得最多的是哪一款。

![袜子商店的目录页与筛选条件](https://a-us.storyblok.com/f/1022730/a1f6ee65ac/logs-to-metrics-istio-sock-shop.png)

你的架构会是这样：

![访问日志经 Promtail 转成指标，再经 Prometheus 进入 Grafana Cloud](https://a-us.storyblok.com/f/1022730/82d2f72ee3/logs-to-metrics-istio-architecture.png)

下图把这条链路上每一跳的职责标了出来：

![日志与指标是同一条管道上的两种产物：Promtail 一边把原始日志推给 Loki，一边在 pipeline_stages 里累加 counter 并暴露在 /metrics 上供 Prometheus 抓取。](/images/posts/grafana/857-transforming-application-logs-into-metrics-with-istio-and-grafana-cloud/01-pipeline.svg)

## 动手搭起来！

前置条件：

- Kubernetes 集群，例如 [Kind](https://kind.sigs.k8s.io/)
- Istioctl（本例使用 1.12.1 版本）
- Helm
- Grafana Cloud 免费账号

先来配置你的 Grafana Cloud 栈：

- 如果还没有账号，先创建一个[免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。
- 用已有的凭据（Google、Github 等）注册，创建账号，并在 Grafana Cloud Portal 上获得属于你的栈。

![Grafana Cloud Portal](https://a-us.storyblok.com/f/1022730/4e71508789/logs-to-metrics-istio-grafana-cloud-portal.png)

- 你还需要创建一个**带指标推送权限**的 Grafana Cloud API key！
- 点 Prometheus 旁边的 "Send Metrics"，进入 Grafana Cloud 的 Prometheus 配置页。
- 向下滚动找到 Password/API key 区块。

![Prometheus 配置页上的 Password/API key 区块](https://a-us.storyblok.com/f/1022730/4709ff7425/logs-to-metrics-istio-password-api-key.png)

- 点蓝色文字 "Generate now"。在新窗口里创建 API key 时，务必在 Role 下拉列表中选择 "MetricsPublisher"。

![创建 API key 时选择 MetricsPublisher 角色](https://a-us.storyblok.com/f/1022730/dc5b2d0ebe/logs-to-metrics-istio-create-api-key.png)

- 重要提示：Grafana Cloud 的 Prometheus 配置页里还包含把 Prometheus 指标发到 Grafana Cloud 所需的以下信息：

  - Remote Write Endpoint
  - Username / Instance ID
- 回到 Grafana Cloud Portal，点 Loki 旁边的 "Send Logs"。

在 "Using Grafana with Logs" 页面上，滚动找到 Grafana Data Source 设置。部署 Promtail 时你需要用到其中的 User 值。

![Loki 数据源设置中的 User 值](https://a-us.storyblok.com/f/1022730/ce19a098c2/logs-to-metrics-istio-grafana-data-source-settings.png)

接下来，在 Kubernetes 集群上安装 Helm 仓库。

```
helm repo add grafana https://grafana.github.io/helm-charts
helm repo add bitnami https://charts.bitnami.com/bitnami
helm repo update
```

安装 Istio operator。

```
istioctl operator init
kubectl apply -f - <
export GC_API_KEY=
export REMOTE_WRITE_ENDPOINT=

kubectl create ns logging

kubectl create secret generic kubepromsecret \
  --from-literal=username=${GC_PROMETHEUS_USERNAME} \
  --from-literal=password=${GC_API_KEY} \
  -n logging

helm upgrade --install prometheus -n logging bitnami/kube-prometheus --version 6.6.0 -f - <
export GC_API_KEY=
export GC_LOKI_URL=

kubectl create secret generic kubelokisecret \
  --from-literal=username=${GC_LOKI_USER} \
  --from-literal=password=${GC_API_KEY} \
  -n logging

helm upgrade --install promtail -n logging grafana/promtail --version 3.8.1 -f - <geek)"
          - regex:
              expression: ^.*GET \/category.html\?tags=(?Pformal)"
          - labels:
              filter:
          - metrics:
              filter:
                prefix: 'analytics_'
                type: Counter
                description: "Total count of filtered results"
                source: filter
                config:
                  action: inc
serviceMonitor:
  enabled: true
  namespaceSelector: {}
  annotations: {}
  labels: {}
  interval: 10s
  scrapeTimeout: 5s
EOF
```

> 💡 **译注**：为什么这段配置值得单独拿出来说？因为把日志转成指标最容易犯的错，是在 Grafana 里写查询时临时解析——那样每次刷新都要扫日志，成本高且不可复用。Promtail 的 `pipeline_stages` 把解析、打标、聚合三件事放在了**数据进入系统的入口**，指标只算一次、之后随便查；顺带还把 `filter` 做成了 label，于是 `by (filter)` 这种按业务维度切分的聚合才成立。代价也要看清：label 的取值必须是低基数（这里只有 formal / geek 两种），如果拿 URL 全路径或用户 ID 当 label，就会直接把 Prometheus 的序列数撑爆。
>
> 另外要提醒一句：原文这两处代码块在官网页面上是被截断的——Helm 的 heredoc 正文（`<<EOF` 之后的部分）以及 Promtail 配置里 `<filter>` 之类的捕获组名，都在 HTML 转义时丢了，`kubectl apply -f - <` 后面直接断掉。上面按官网可见内容原样保留，请以[原文链接](https://grafana.com/blog/transforming-application-logs-into-metrics-with-istio-and-grafana-cloud/)和 [Promtail 文档](https://grafana.com/docs/loki/latest/clients/promtail/)为准补全，不要照抄残缺片段。

上面那段 Promtail 配置里的 `pipeline_stages` 拆开看就是四个阶段：

![同一行日志依次流过 regex 提取、labels 打标、metrics 累加三个阶段：日志本身继续送往 Loki，counter 从这里分叉出去被 Prometheus 抓走。](/images/posts/grafana/857-transforming-application-logs-into-metrics-with-istio-and-grafana-cloud/02-pipeline-stages.svg)

把 Prometheus 和 Promtail 都做端口转发。

```
kubectl -n logging port-forward svc/prometheus-kube-prometheus-prometheus 9090:9090
kubectl -n logging port-forward ds/promtail 9080:9080
```

## Grafana 看板

我们来浏览一下目录页，用「**formal**」或「**geek**」筛选几款袜子（这样才会产生所需的流量）。

在浏览器里打开 <http://localhost:9080/metrics> 查看 Promtail 的指标，搜索与 **analytics\_filter** 相关的条目。

在 <http://localhost:9090> 上，执行 **analytics\_filter** 时 Prometheus 会在 graph 区域把指标画出来。这些条目随后会被转发到 Grafana Cloud。

> *补充说明：另一种搭法是使用 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=body-txt)，它把 Prometheus 的服务发现、WAL 与 remote_write 能力打包在一起而无需本地 TSDB，同时还打包了 Promtail。参见 [Grafana Agent 快速上手指南](https://grafana.com/docs/grafana-cloud/kubernetes/agent-k8s/?pg=blog&plcmt=body-txt)。*

现在到 Grafana Cloud 上查看数据！在 Grafana Cloud Portal 上点 "Log In" 就能登录 Grafana 开始使用。在 Grafana 的 General/Home 页面，你可以新建一块看板来可视化生成的指标。

![Grafana Cloud 的 Home 页面](https://a-us.storyblok.com/f/1022730/4e73116990/logs-to-metrics-istio-grafana-cloud-home.png)

点 "Add a new panel"，给新建的看板添加一个面板。

![添加新面板](https://a-us.storyblok.com/f/1022730/0ff8b781a3/logs-to-metrics-istio-grafana-dashboard-add-panel.png)

接着定义查询。在 "Data source" 下拉菜单里选择 **grafanacloud-<你的 grafana-cloud 栈名>-prom**，把 Prometheus 设为数据源。

![选择 Grafana Cloud 的 Prometheus 数据源](https://a-us.storyblok.com/f/1022730/7767eff8a0/logs-to-metrics-istio-grafana-panel-data-source.png)

快完成了。定义你的查询，顺便给面板起个标题。这里你会用到：

```
sum(rate(analytics_filter[30s])) by (filter)
```

![在面板里定义查询](https://a-us.storyblok.com/f/1022730/1cdb208b0b/logs-to-metrics-istio-grafana-define-query.png)

点击 "Apply"（页面右上角）。就完成了！

![Grafana Cloud 里按 filter 分组的筛选次数曲线](https://a-us.storyblok.com/f/1022730/b40a24c849/logs-to-metrics-istio-grafana-dashboard.png)

你还可以再加一个面板来可视化日志。选择 **grafanacloud-<你的 grafana-cloud 栈名>-logs**，把 Loki 设为数据源。把 Visualization 选成 Table 或 Logs，然后定义查询，例如 `{filter="geek"}`。

![用 Loki 数据源查看原始日志](https://a-us.storyblok.com/f/1022730/8ae8fa2feb/logs-to-metrics-istio-grafana-data-source-loki.png)

## 最后几点想法

所以最终的结果，是让你能看清「formal」和「geek」两类袜子各自的走势。这些指标的可视化无疑会帮你更好地理解客户在找什么，并引导你做出带来更多收入的业务决策。

[How to turn application logs into useful metrics with Gloo Edge and Grafana](https://www.solo.io/blog/how-to-turn-application-logs-into-useful-metrics-with-gloo-edge-and-grafana/) 是一个真实用例：Promtail 被 [Gloo Edge](https://docs.solo.io/gloo-edge/latest/) 用来发现其组件 ExtAuth 的边角情况，产出的指标被用于发出信号并对配置错误告警。

知道了这个套路，你就可以用同一套配置从日志里拿到指标——不只为了做某种分析，也为了在 DevOps 意义上更好地理解你的系统是怎么运转的。

## 总结

- **成本结构变了，不是消失了**：解析从「每次查询时做」挪到「入站时做一次」，查询变便宜了，但 Promtail 侧多了一份常驻的 CPU 与内存开销，且指标一旦算错，历史数据里不会自动纠正。
- **`filter` 这个 label 是全案的支点**：`labels` 阶段把 URL 参数提成 label，才有后面 `by (filter)` 的分组；label 取值必须是低基数枚举值，否则序列数会失控。
- **两条数据流互不替代**：指标适合看趋势与告警，Loki 里的原始日志适合回溯「这一条具体请求是什么」，作者最后特意加了 Loki 面板正是这个原因。
- **生产环境建议先看 Grafana Agent**：示例里 Prometheus 与 Promtail 是两套 Helm 部署，Agent 把两者合一，少一个组件、少一份配置漂移。
- 一句话：日志转指标不是「再建一套流水线」，而是让已有采集端在转发日志的路上顺手多产出一份聚合结果。
