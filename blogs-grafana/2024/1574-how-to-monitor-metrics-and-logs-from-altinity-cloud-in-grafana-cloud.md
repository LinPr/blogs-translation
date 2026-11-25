# 如何在 Grafana Cloud 中监控 Altinity.Cloud 的指标与日志

> 原文标题：How to monitor metrics and logs from Altinity.Cloud in Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-monitor-metrics-and-logs-from-altinity-cloud-in-grafana-cloud/
> 发布日期：2024-09-20

---


## 核心要点

- 接着在第 3 节中为 Prometheus 服务器创建一个 token
- 接着在第 2 节中为 Loki 服务器创建一个 token
- 把该值填入 Environment Configuration 对话框 Logs 标签页的 External Loki URL 字段（见下面图 20）
- 要把环境连接到外部 Loki 服务器，请到 ACM 的环境列表，点击竖排三点图标并从菜单中选择 Edit（如上面图 7 所示）
- 在第 1 节选择 label 时，第 2 节会展示每个 label 的可用取值

## 导读

*Doug Tidwell 是 Altinity 的内容总监，负责为 ClickHouse® 用户（尤其是 Altinity 客户）创作实用内容。他在数据库、CI/CD 系统、开发工具与中间件领域拥有 30 多年经验。*（全文分 7 个小节展开。）

---

在可视化、监控与日志这三件事上，针对 ClickHouse® 集群没有比 Grafana Cloud 更简单的方式了——这是由开源驱动的开放、可组合可观测性栈。

Altinity.Cloud 是一个让你能在公有云或私有云中轻松创建、管理与维护 ClickHouse 集群的平台。Altinity.Cloud 自带监控能力，并且与 Grafana 托管服务（例如 Prometheus 和 Loki）完全兼容。这样一来，用 Grafana Cloud 通过 Prometheus 指标与 Loki 日志可视化 ClickHouse 数据就变得很容易。

本文会带你走完这些步骤：

1. 在 Grafana Cloud 中设置远程 Prometheus 服务
2. 使用 Altinity Cloud Manager（ACM）把 ClickHouse 集群连接到远程 Prometheus 服务
3. 使用 Grafana Cloud 可视化 ClickHouse 发往 Prometheus 的数据
4. 在 Grafana Cloud 中设置远程 Loki 服务
5. 使用 ACM 把 ClickHouse 集群连接到远程 Loki 服务
6. 使用 Grafana Cloud 查看 ClickHouse 发往 Loki 的数据

## 如何在 Grafana Cloud 中设置远程 Prometheus 服务

在 Grafana Cloud 中设置 Prometheus 服务很简单。登录你的 Grafana Cloud 账户（如果还没有，[免费创建一个](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)，说真的）。点击左上角的 **Grafana** 菜单，然后选择 **Connections** 菜单：

在 **Add new connection** 页面，把 `hosted prometheus` 作为连接类型输入。你会看到 **Hosted Prometheus metrics** 的卡片：

点击 **Hosted Prometheus metrics** 卡片。在 Hosted Prometheus metrics 页面，在第 1 节中选择 **From my local Prometheus server**：

在第 2 节中，选择 **Send metrics from a single Prometheus instance**：

接着在第 3 节中为 Prometheus 服务器创建一个 token。先给 token 起个名字；本例使用 `ch-to-prometheus-at-grafana`：

token 名字定好后，点击 **Create token** 按钮。你会看到类似这样的内容：

Grafana Cloud 生成了应写入 Prometheus 配置的 YAML。幸运的是，ACM 让配置 Altinity.Cloud 环境与外部 Prometheus 服务器之间的连接变得很容易。你可能已经猜到，我们需要上面 YAML 片段中的几个值：`url` 字段，以及 `basic_auth` 段里的 `username` 与 `password`。我们还需要新 Prometheus 服务器对应的 Grafana 数据源名称。该数据源会被命名为 `grafana-[accountname]-prom`。本例中就是 `grafana-dougtidwell-prom`。

接下来该配置 Altinity.Cloud 环境了。

## 如何把 Altinity.Cloud 连接到 Grafana Cloud 中的远程 Prometheus 服务

要把你的 Altinity.Cloud 环境连接到外部 Prometheus 服务器，请到 ACM 的环境列表，点击竖排三点图标，然后从菜单中选择 **Edit**：

在 Environment Configuration 对话框中，进入 **Metrics** 标签页，在 **External Prometheus** 区域填入外部 Prometheus 服务器的详细信息：

点击 **OK** 建立连接。ACM 现在就会开始向外部 Prometheus 服务器发送指标数据。

下图示意数据从 ClickHouse 集群流向 Grafana Cloud 中托管的 Prometheus 与 Loki：

```
  Altinity.Cloud 环境                   Grafana Cloud
  ┌────────────────────────┐         ┌────────────────────────┐
  │  ClickHouse cluster    │         │  Hosted Prometheus     │
  │  ┌──────────┐          │ metrics │  (grafana-<acct>-prom) │
  │  │  maddie-na│──────────┼────────▶│                        │
  │  └──────────┘          │         └───────────┬────────────┘
  │  ┌──────────┐          │                     │
  │  │  testms  │          │         ┌───────────▼────────────┐
  │  └──────────┘          │  logs   │  Hosted Loki           │
  │                        │────────▶│  (grafana-<acct>-logs) │
  │  ACM: External         │         └───────────┬────────────┘
  │  Prometheus / Loki URL │                     │
  └────────────────────────┘                     ▼
                                        ┌────────────────────┐
                                        │  Grafana dashboards│
                                        │  Explore / Metrics │
                                        └────────────────────┘
```

ACM 只需填一次外部端点，之后采集侧由平台自动完成。

## 如何使用 Grafana Cloud 可视化 Prometheus 数据

无论你 Altinity.Cloud 环境的指标是被推送到 Prometheus 服务器，还是 Prometheus 服务器从你的环境抓取指标，我们都想探索这些数据。Grafana Cloud 让这件事变得简单：我们只需要探索 Prometheus 数据源（本例中为 `grafana-dougtidwell-prom`）。

进入 Grafana 菜单，然后选择 **Metrics** 菜单：

Metrics 页面让你无需编写 PromQL 查询就能查看 Altinity.Cloud 环境的指标。点击 **New metric exploration** 按钮来探索一组新的指标。点击后你会看到所有 Prometheus 数据源的列表：

我们选择 `grafanacloud-dougtidwell-prom` 服务器，就会看到一个满是实用指标的仪表盘：

初始展示包含诸如 `Apiserver_request_tota`l 这样的指标——它是按每个 verb、HTTP 响应码及其他类别拆分的 apiserver 请求计数器；还包括 `Clickhouse_operator_pod_add_events`——它是 Altinity Kubernetes Operator for ClickHouse 运行期间新增 Kubernetes pod 数量的计数器。

每个可视化都标注了指标本身的名称。把鼠标悬停在圆圈里的 i 上，可以看到该图表的更多信息：

发往 Prometheus 服务器的每个指标都附有一个或多个 label。我们可以通过选择一个或多个 label 来过滤看到的内容。点击 **Add label** 按钮为查询添加 label。点击该按钮后，你会看到该服务器上所有指标 label 的下拉列表：

选定 label 后，你会得到该 label 所有取值的下拉列表：

（这里使用的 Altinity.Cloud 环境包含名为 `maddie-na` 与 `testms` 的 ClickHouse 集群。）

页面会被过滤为只展示带有所选 label 与取值的可视化。在本例中，就是所有 `clickhouse_altinity_com_chi` 标签值为 `maddie-na` 的内容：

所以现在我们已经成功创建了一个 Prometheus 服务器并把它连接到你的 ClickHouse 集群。接下来把注意力转向 Loki……

## 如何在 Grafana Cloud 中设置托管日志服务

指标有助于理解系统的整体健康状况，但当我们需要深入排查时就需要日志。为此，我们将在 Grafana Cloud 中配置你的托管日志服务器——它由开源日志聚合工具 Grafana Loki 驱动。首先进入左上角的 Grafana 菜单，像上面图 1 那样选择 **Connections** 菜单。

在 **Add new connection** 页面，把 hosted logs 作为连接类型输入。你会看到 Hosted Loki 的卡片：

点击 **Hosted logs** 卡片。在 Hosted logs 页面，在第 1 节中选择 **Send logs from a standalone host**：

接着在第 2 节中为 Loki 服务器创建一个 token。先给 token 起个名字；本例使用 `ch-to-loki-at-grafana`：

token 名字定好后，点击 **Create token** 按钮。你会看到类似这样的内容：

通常使用外部 Loki 服务器会涉及用 `promtail` agent 把本地 ClickHouse 日志发送到 Loki 服务器。在创建新 token 时，Grafana 会生成一个用于配置 `promtail` 的 YAML 文件。幸运的是，`promtail` 已由 Altinity.Cloud 部署在 `altinity-cloud-system` namespace 中：

```
kubectl get pods --namespace altinity-cloud-system | grep promtail
promtail-4kgcx                1/1     Running            0            2d4h
promtail-4lgb7                1/1     Running            0            100m
promtail-7wm8b                1/1     Running            0            3d22h
promtail-d2n5g                1/1     Running            0            3d21h
promtail-mj6qv                1/1     Running            0            3d22h
```

我们需要从 YAML 文件里取的信息只有上面图 19 高亮出的 URL 值。把该值填入 Environment Configuration 对话框 Logs 标签页的 External Loki URL 字段（见下面图 20）。一旦 URL 在 ACM 中定义好，`promtail` 就会被自动配置。

接下来该在 ACM 中配置你的外部 Loki 服务器了。

## 如何把 Altinity.Cloud 连接到 Grafana Cloud 中的托管日志服务

把 Loki 与你的 ClickHouse 集群集成，是在 ACM 的环境级别完成的。要把环境连接到外部 Loki 服务器，请到 ACM 的环境列表，点击竖排三点图标并从菜单中选择 Edit（如上面图 7 所示）。你会看到 Environment Configuration 对话框，进入 **Logs** 标签页：

在 **External Loki URL** 字段中，以 `https://username:password@lokiurl.com/api/prom/push` 的格式填入外部 Loki 服务器的 URL。URL、用户名与密码都来自上面 Grafana Cloud 生成的 YAML 文件。你需要把用户名与密码作为 URL 的一部分，并使用 `/api/prom/push` 端点访问 Loki API。

点击 **OK** 保存设置。日志消息现在就会从你的 ClickHouse 集群发送到远程 Loki 服务器。

## 如何使用 Grafana Cloud 可视化日志数据

Loki 服务器配置好后，我们来看看 ACM 从你的 ClickHouse 集群发送的数据。进入左上角的 Grafana 菜单，点击 **Data sources** 菜单：

数据源列表出现后，你会看到每个数据源的卡片。其中一个或多个会带 Loki logo。我们要找的那个会命名为 `grafanacloud-[accountname]-logs`：

点击 **Explore** 按钮打开该数据源：

Loki 中的日志消息由时间戳、若干 label（名/值对）以及消息正文组成。点击 **Label browser** 按钮可以看到 Loki 服务器上可用的 label：

这里我们选择了两个 label：`namespace` 与 `pod`。在第 1 节选择 label 时，第 2 节会展示每个 label 的可用取值。而且当你在第 2 节选择具体取值后，其他 label 下的可用取值也会随之变化。举例来说，点击 namespace 标签下的取值 `altinity-maddie-na`，pod 标签下除 `clickhouse-operator-7778d7cfb6-9q8m`l 之外的所有取值都会被移除。选中这两个取值后，第 3 节的 LogQL 选择器会变成：

```
{namespace="altinity-maddie-na",pod="clickhouse-operator-7778d7cfb6-9q8ml"}
```

要查看匹配该选择器的日志，点击 **Show Logs** 按钮。你会看到来自 Loki 服务器的所有匹配消息：

展示内容还包括一张随时间变化的日志消息数量图表：

> 💡 **译注**：LogQL 是 Loki 的查询语言，语法受 PromQL 启发，分两段——前面是带 label 的日志流选择器 `{...}`，后面是管道（如 `| json`、`|="error"`）用于过滤和解析。上面这条只有选择器，是典型的「先框定日志流」用法。

至此，我们已经在 Grafana Cloud 中配置好一个托管 Prometheus 服务器和一个托管 Loki 服务器，并用 ACM 把 ClickHouse 集群连接到相应服务，从而可以在 Grafana 仪表盘中可视化指标与日志。

## 进一步了解 Grafana Cloud 与 Altinity

Grafana Labs 遵循「大帐篷」（big tent）理念，让组织拥有自己的可观测性策略、自由选择自己的工具，并能够把所有数据汇聚到一个视图中——无论数据在哪里。无论你是用内置开源工具来搭建对 Altinity.Cloud 的监控，还是直接利用面向 ClickHouse 集群的[开箱即用 Grafana Cloud 方案](https://grafana.com/blog/2023/05/30/how-to-start-monitoring-your-clickhouse-instance-or-cluster-with-grafana-cloud/?pg=blog&plcmt=body-txt)，你都可以在 [Grafana Cloud 文档](https://grafana.com/blog/2023/05/30/how-to-start-monitoring-your-clickhouse-instance-or-cluster-with-grafana-cloud/?pg=blog&plcmt=body-txt)中进一步了解 Grafana Cloud 如何把所有数据汇聚到一个平台。

无论你想怎么运行 ClickHouse，**Altinity** 都能提供你所需的支持，把低成本的开源实时分析能力加到你的应用中。我们的理念是开源是更优越的软件开发方式，我们也倡导在整个现代数据栈中采纳它。关于把 ClickHouse 集群连接到 [Grafana Cloud](https://docs.altinity.com/altinitycloud/administratorguide/integrations/grafana/)、[Prometheus](https://docs.altinity.com/altinitycloud/administratorguide/integrations/prometheus/) 与 [Loki](https://docs.altinity.com/altinitycloud/administratorguide/integrations/loki/) 的全部细节，见 [Altinity.Cloud 文档](https://docs.altinity.com)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度，以及适合各种用例的方案。* *[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 接着在第 3 节中为 Prometheus 服务器创建一个 token
- 接着在第 2 节中为 Loki 服务器创建一个 token
- 把该值填入 Environment Configuration 对话框 Logs 标签页的 External Loki URL 字段（见下面图 20）

**行文脉络**

- 如何在 Grafana Cloud 中设置远程 Prometheus 服务
- 如何把 Altinity.Cloud 连接到 Grafana Cloud 中的远程 Prometheus 服务
- 如何使用 Grafana Cloud 可视化 Prometheus 数据
- 如何在 Grafana Cloud 中设置托管日志服务
- 如何把 Altinity.Cloud 连接到 Grafana Cloud 中的托管日志服务
- 如何使用 Grafana Cloud 可视化日志数据
- 进一步了解 Grafana Cloud 与 Altinity

*（本段由正文结构与核心要点自动整理。）*
