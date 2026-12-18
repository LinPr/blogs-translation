# 用 Grafana Agent 抓取 Azure 指标并监控 AKS

> 原文标题：Scrape Azure metrics and monitor AKS using Grafana Agent
> 原文链接：https://grafana.com/blog/scrape-azure-metrics-and-monitor-aks-using-grafana-agent/
> 发布日期：2023-04-08

---

## 核心要点

- 借助 Grafana Agent 0.32 新集成的 `azure_exporter`，可以直接把 Azure 资源（如 AKS 集群）的指标抓取到 Grafana Cloud Metrics，而不必依赖 Azure Monitor 数据源插件
- 相比 Azure Monitor 插件，`azure_exporter` 能自选要抓的指标与维度（示例中只抓 10 个 node 级指标），并按 60s 间隔采集，控制更细、开销更低
- 配置需要三样 Azure 侧凭据：client ID（application ID）、client secret、tenant（directory）ID，外加 subscription ID；Agent 通过 `AZURE_TENANT_ID` / `AZURE_CLIENT_ID` / `AZURE_CLIENT_SECRET` 三个环境变量读取
- 抓到的指标统一走 Prometheus remote write 推到 Grafana Cloud，意味着同一份数据可以用 PromQL 查询，也能跨云、跨本地基础设施复用同一套采集配置
- 示例 PromQL 用 `avg by (node) (azure_microsoft_containerservice_managedclusters_node_cpu_usage_millicores_average_millicores{})` 看 AKS 各节点平均 CPU（millicores）

## 导读

AKS 这类托管 Kubernetes 的痛点在于：控制面不让你碰，节点指标又藏在 Azure 的监控体系里，想和业务指标放进同一个 TSDB 做联合查询就得额外折腾。这篇教程给出的解法是让 Grafana Agent 通过 `azure_exporter` 主动去 Azure API 拉指标，再 remote write 到 Grafana Cloud Metrics。文章交代了完整的七步流程，包括 Azure AD 应用注册与授权、remote write 凭据获取、Agent 配置与环境变量、以及最后在 Explore 里建面板。如果你正打算把 AKS 监控收进现有的 Prometheus 体系，可以直接照着做。

---

随着越来越多的组织采用 Microsoft Azure Kubernetes Service（AKS）这类云服务，监控并管理这些服务的性能与可靠性变得愈发重要。如果你今天正在使用 AKS，那么 Grafana Cloud 能提供你监控分布式应用所需的灵活性、性能与可视化能力。

本文会演示如何配置 [Grafana Agent](https://grafana.com/docs/grafana-cloud/data-configuration/agent/)，使用新发布的 [azure_exporter](https://grafana.com/docs/agent/latest/configuration/integrations/azure-exporter-config/) 来抓取 Microsoft Azure 的指标，具体来说是抓 AKS 的指标。此外，我们还会探讨这种做法的优势，并展示如何轻松地在 [Grafana Cloud](https://grafana.com/products/cloud/) 里把这些指标可视化出来。

## 为什么应该用 Grafana Agent 采集 Azure 指标

先来看看配置 Grafana Agent 从 Azure 采集指标有哪些好处，以及为什么把指标存进 [Grafana Cloud Metrics](https://grafana.com/blog/2022/09/16/grafana-cloud-metrics-a-guide-to-what-metrics-to-monitor-and-best-practices/) 可能比使用 Grafana 的 Azure Monitor 插件更合适。

以下是抓取 Azure 指标并存进 Grafana Cloud Metrics 的三个主要好处：

1. **灵活性。** Grafana 提供了一个灵活的平台，用于可视化和分析来自各类数据源的数据。借助 azure_exporter，你可以抓取 Azure 指标并存到 Grafana Cloud Metrics 中，便于分析和可视化。
2. **更好的性能。** Grafana Cloud Metrics 是为高性能与高可靠性设计的。它提供了一个可扩展、高可用的平台来存储和查询指标，从而更快地分析与排障。
3. **更好的可视化。** 借助 Grafana Cloud Metrics，你可以创建带丰富可视化的自定义仪表盘，帮助你监控和排查 Azure 服务。

### Grafana Agent 对比 Grafana 的 Azure Monitor 插件

在 Grafana Labs，我们秉持「大帐篷」（big tent）理念，也就是在用户所在之处与他们相遇。所以正如刚才提到的，你完全可以用 [Azure Monitor 插件](https://grafana.com/docs/grafana/latest/datasources/azure-monitor/)来跟踪你的 AKS 集群。但我们认为，用 Grafana Agent 配合 azure_exporter 集成比用 Azure Monitor 插件有几项优势：

1. **更强的控制力。** 用 Grafana Agent，你可以只抓自己关心的指标；而 Azure Monitor 插件可能会采集比你需要更多的指标。
2. **更好的性能。** Grafana Agent 采集和发送指标的效率比 Azure Monitor 插件更高。
3. **更强的灵活性。** Grafana Agent 可以配合任何云厂商或本地基础设施使用，而 Azure Monitor 插件被限制在 Azure 之内。
4. **更好的集成。** Grafana Agent 可以把指标发送到任何兼容 Prometheus 的存储，而 Azure Monitor 插件被限制在 Azure Monitor 之内。

> 💡 **译注**：这两条路线的本质区别是「拉」还是「查」。Azure Monitor 插件是个数据源插件，查询时由 Grafana 后端去调 Azure Monitor API，数据留在 Azure，指标口径与保留期由 Azure 决定；而 `azure_exporter` 是把指标**物化**成 Prometheus 时序写进你自己的 TSDB，于是可以用 PromQL、可以设长期保留、可以和集群里的 `kube_*` / 业务指标做联合查询与告警。代价是要自己管 Agent 和凭据，并且多一份存储成本——这也是文中强调「只抓关心的指标」的原因：抓多少就付多少存储。

下图示意完整链路——Agent 主动轮询而非查询时回源，是这条路线的关键差别：

![Grafana Agent 用 azure_exporter 轮询 Azure 指标 API，抓到的指标再经 Prometheus remote write 落到 Grafana Cloud Metrics，最终由 Grafana 用 PromQL 查询。](/images/posts/grafana/1156-scrape-azure-metrics-and-monitor-aks-using-grafana-agent/01-data-flow.svg)

## 如何配置 Grafana Agent 抓取 Azure 指标

既然讲清了为什么该用 Grafana Agent 来帮忙监控 AKS 集群，接下来就动手。按以下步骤用 azure_exporter 集成配置 Grafana Agent 抓取 Azure 指标。

### 1. 下载并安装 Grafana Agent 0.32

第一步是在系统上安装 Grafana Agent 0.32。下载链接与安装说明见 [Grafana 文档](https://grafana.com/docs/agent/latest/set-up/install-agent-linux/)。

### 2. 创建 Grafana Agent 配置所需的 Azure 认证信息

要配置 Grafana Agent 抓取 Azure 指标，你需要提供以下属性的值：client ID（application ID）、client secret 和 tenant（directory）ID。这些值可以从 Azure 门户获取。

获取步骤如下：

1. 登录 [Azure 门户](https://portal.azure.com/)。
2. 创建一个用于集成的 Azure 应用：

   1. 在左侧菜单中点击 **Azure Active Directory**。
   2. 在 Azure Active Directory 面板的「Manage」下选择 **Roles and administrators**。
   3. 在「Roles and administrators」面板的搜索栏里搜索「Directory Readers」，然后点击 **Directory Readers** 角色。
   4. 在「Directory Readers」面板顶部点击 **+ Add assignments**。
   5. 在「Select」搜索栏里搜索你先前创建的 Azure 应用名称，从列表中选中它，然后点击面板底部。
3. 在 App registrations 面板中选择相应的应用。
4. 点击 **Certificates & secrets**（如果你还没有 client secret，就创建一个）。
5. 在 Client secrets 下点击 **New client secret**。输入名称与过期时间后点击 **Add**。把 client secret 的值复制粘贴到打开的文件中，并标注这个值。

### 3. 从 Microsoft Azure 获取 subscription ID

进入 [Azure 门户](https://portal.azure.com/#home)，选择 **Subscription**，记下 subscription ID。

### 4. 获取 Grafana Cloud 中 Prometheus remote write 端点的用户名、密码和 URL

接下来需要拿到 Grafana Cloud 里 Prometheus remote write 端点的用户名、密码和 URL。Grafana Agent 会把抓到的指标发到这个端点。这些值可以在 [Grafana Cloud Metrics 设置页](https://grafana.com/auth/sign-in/?plcmt=top-nav&cta=myaccount)找到。

记下 remote write 端点与用户名，必要时生成一个新密码。

### 5. 用以下配置来配置 Grafana Agent（/etc/grafana-agent.yaml）

这一步对搭建一套可靠高效的 Azure 资源监控体系至关重要。该配置声明了 azure_exporter 集成，将其启用并设定为每 60 秒抓取一次指标。配置里还包含了指定的 Azure subscription 与资源类型，以及要从 Azure 服务抓取的指标列表。它还指定了资源标签与维度以进一步细化采集到的数据，并给出了把数据发送到 Prometheus remote write URL 的细节，出于安全考虑使用 basic authentication。

```
integrations:
  azure_exporter:
    enabled: true
    scrape_interval: 60s
    subscriptions:
      - asd09j3fd-d82j-dj9a-8271-ac828ckj238fs
    resource_type: microsoft.containerservice/managedclusters
    metrics:
      - node_cpu_usage_millicores
      - node_cpu_usage_percentage
      - node_disk_usage_bytes
      - node_disk_usage_percentage
      - node_memory_rss_bytes
      - node_memory_rss_percentage
      - node_memory_working_set_bytes
      - node_memory_working_set_percentage
      - node_network_in_bytes
      - node_network_out_bytes
    included_resource_tags:
      - environment
    included_dimensions:
      - node
      - nodepool
  prometheus_remote_write:
  - basic_auth:
      password: IjoiZGM0ZGIxNzVmMTNhYzVjOThlNjI0MDI5MWEyZTYzZT
      username: u295281
    url: https://prod-10-prod.grafana.net/api/prom/push
```

把用户名、密码、URL 和 subscription ID 替换成前面步骤中取到的值。

### 6. 为运行 Grafana Agent 的用户设置以下 Bash 环境变量

```
export AZURE_TENANT_ID="s72kf9s7-s92j-8vk2-9fk2-8fj2gd2aj2kf2"
export AZURE_CLIENT_ID="8fk28ajf-8f2k-a82k-k40a-8ff21v72ja92l"
export AZURE_CLIENT_SECRET="t27YD9bAblsATMd9a9asd8adkkX.GcYb"
```

把值替换成先前从 Azure 门户收集的，然后重启 agent。

> 💡 **译注**：凭据放在环境变量里而不是写进 YAML，是因为 `azure_exporter` 走的是 Azure SDK 的标准认证方式，而这三个环境变量正是 SDK 默认识别的入口。SDK 还会依次尝试托管身份、Azure CLI 登录态等其他来源，所以只把这三个值放进环境变量就够用；反过来，如果 Agent 以 systemd 服务运行，`/etc/grafana-agent.yaml` 里配好了却仍报认证失败，多半是这三个 `export` 只加到了你的交互 shell，没加进服务的 `Environment=` 或 `EnvironmentFile=`。

### 7. 在 Grafana Cloud 中创建仪表盘来可视化抓到的指标

现在我们已经配置好 Grafana Agent 去抓取 Azure 指标并发送到 Grafana Cloud 的 Prometheus remote write 端点，接下来可以在 Grafana Cloud 里创建仪表盘来可视化这些指标了。

创建仪表盘，按以下步骤操作：

1. 登录你的 Grafana Cloud 账号，从左侧菜单中选择 **Explore**。
2. 在 Explore 视图中你会看到可用数据源列表。选择你先前配置的 Prometheus 数据源。
3. 用查询编辑器构建查询。例如，你可以用下面的查询展示 AKS 集群中所有节点的平均 CPU 使用率：`avg by (node) (azure_microsoft_containerservice_managedclusters_node_cpu_usage_millicores_average_millicores{})`。这个查询计算 AKS 集群所有节点以 millicores 计的平均 CPU 使用量，并按 node 分组结果。
4. 查询构建好后，点击 **Add to dashboard** 创建新的仪表盘面板。你可以通过选择不同的可视化选项、修改面板标题、添加注解来定制面板。
5. 重复这些步骤，为你关心的其他指标创建更多面板。
6. 所有面板创建完成后，点击 **Save** 保存仪表盘。之后你可以在 Grafana Cloud 界面的「Dashboards」菜单里访问这个仪表盘。

## 打造强大的仪表盘，获得更好的洞察

通过把 Grafana Agent 与 azure_exporter 集成搭配使用，你可以比用 Azure Monitor 插件更高效地采集和发送指标，同时拥有更强的控制力与灵活性。这种做法与 Grafana Cloud Metrics 集成得更好，让你能构建强大的仪表盘，并深入了解基础设施的性能表现。

*[Grafana Cloud](https://grafana.com/products/cloud/) 是上手指标、日志、trace 与仪表盘最轻松的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user)！*

---

## 总结

- **`azure_exporter` 是对「云上指标进 Prometheus 体系」这个问题最直接的答案**：它用 Azure SDK 调 Azure Monitor 的指标 API，把结果转成 Prometheus 格式，因此 AKS 节点指标可以和集群内的 `kube_*`、业务指标放在同一个 TSDB 里查询与告警。
- **指标白名单是省钱的关键**：示例里只列了 10 个 node 级指标并过滤了 `environment` 标签与 `node` / `nodepool` 维度。Azure 的指标名很长、基数容易失控，不加限制地全量抓会让 remote write 流量与存储账单一起膨胀。
- **凭据要走环境变量，且要落到服务里**：`AZURE_TENANT_ID` / `AZURE_CLIENT_ID` / `AZURE_CLIENT_SECRET` 是 Azure SDK 默认识别的三个变量；改成 systemd 运行时别忘了写进 unit 文件，否则交互 shell 里能跑、服务里认证失败。
- **指标名是拼出来的**：`azure_<resource_type>_<metric>_average_<unit>` 这种构造方式意味着换资源类型或换聚合方式时要重新确认序列名，别按印象手写。
- 一句话：这是篇纯操作型教程，价值在于把 Azure AD 授权、remote write 凭据、Agent 配置、环境变量、建面板这五件琐事串成了一条能跑通的路径。
