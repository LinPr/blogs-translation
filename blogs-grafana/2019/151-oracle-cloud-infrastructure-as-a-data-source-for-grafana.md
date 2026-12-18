# 将 Oracle Cloud Infrastructure 作为 Grafana 数据源

> 原文标题：Oracle Cloud Infrastructure as a Data Source for Grafana
> 原文链接：https://grafana.com/blog/oracle-cloud-infrastructure-as-a-data-source-for-grafana/
> 发布日期：2019-02-26

---

## 核心要点

- Oracle 官方发布了 **oci-datasource** 插件，Grafana 6.0 及以上版本执行 `grafana-cli plugins install oci-datasource` 一条命令即可接入 OCI 的预聚合指标。
- 认证直接复用 OCI CLI 的本地配置（`oci setup config` 生成 API signing key），本机跑 Grafana 用用户凭据，跑在 OCI 实例上则可改用 instance principals。
- 权限按最小化设计：新建 `grafana` 组，只授 `read metrics in tenancy` 与 `read compartments in tenancy` 两条 policy，不给写权限。
- 除内置服务指标外，还支持自定义指标命名空间（custom metrics namespace），自建应用上报的数据可以进同一个查询编辑器。
- 模板变量用四个查询函数驱动：`regions()`、`compartments()`、`namespaces()`、`metrics($namespace,$compartment)`，可做级联下拉。

## 导读

这篇是 Oracle 与 Grafana Labs 合作发布 oci-datasource 数据源插件时的官方公告兼上手文档。它回答的是「OCI 上的指标怎么进 Grafana」：不是在 Grafana 侧自建 Prometheus 去抓，而是把 OCI 的 Monitoring API 包装成一个数据源，查询时按需拉取。文章给出了从装插件、做 CLI 认证、配 IAM policy 到配面板和模板变量的完整路径，最后落到自定义指标命名空间。读完你能判断这套方案适合什么场景——尤其是「不想为指标再付一份存储钱」的时候——也能照着把变量和 Dimensions 串起来。

---

开发者和企业越来越在意厂商锁定（vendor lock-in）与云蔓延（cloud sprawl）。如果采用一项新技术意味着将来可能因为专有标准而无法迁出，公司就会犹豫。同时，要跟踪并管理一份不断变长的供应商与服务清单，本身也成了难题。正是出于这个考虑，Oracle 把 [Oracle Cloud Infrastructure](https://cloud.oracle.com/en_US/cloud-infrastructure) 服务的数据与指标开放出来，可用开源工具做分析与插桩。我们选择了 Grafana 这个领先的开源分析与监控平台，因为它在业内的普及度，也因为它已经给 Oracle Cloud Infrastructure 客户群带来了相当大的需求。

我们很高兴宣布 [Oracle Cloud Infrastructure Data Source for Grafana](https://grafana.com/plugins/oci-datasource?pg=oracle-cloud-infrastructure-as-a-data-source-for-grafana&plcmt=in-text) 正式可用。Grafana 是一个面向时间序列数据的开源可视化与告警工具，它从设计之初就采用插件架构，可以采集众多不同来源的数据并呈现在同一块 dashboard 上。这种做法恰好对治云蔓延：给跨供应商的资源提供一个统一视图。

Oracle 为 Oracle Cloud Infrastructure 的各服务与资源提供开箱即用的聚合指标，也提供通过 API 发现并获取指标的能力。我们与 Grafana 团队紧密合作开发了这个插件。这项开发工作之外，还有另一件事与之互补：在 Oracle Cloud Infrastructure 内部利用开源技术 [Prometheus](https://grafana.com/oss/prometheus/?pg=oracle-cloud-infrastructure-as-a-data-source-for-grafana&plcmt=in-text)。把 Oracle Cloud Infrastructure API 暴露为一个 Grafana 数据源之后，你就可以在自己的 Grafana 实例里可视化 Oracle Cloud Infrastructure 的数据，用它做出漂亮又实用的 dashboard。

### 获取插件

要[安装该数据源](https://grafana.com/plugins/oci-datasource/installation?pg=oracle-cloud-infrastructure-as-a-data-source-for-grafana&plcmt=in-text)，请确认你运行的是 [Grafana 6.0](https://grafana.com/get?pg=oracle-cloud-infrastructure-as-a-data-source-for-grafana&plcmt=in-text) 或更高版本。用 [grafana-cli 工具](https://grafana.com/docs/plugins/installation/?pg=oracle-cloud-infrastructure-as-a-data-source-for-grafana&plcmt=in-text)从命令行安装 Oracle Cloud Infrastructure Data Source for Grafana：

```
grafana-cli plugins install oci-datasource
```

插件会被装进 Grafana 的插件目录，默认位置是 /var/lib/grafana/plugins。[关于该 CLI 工具的更多信息](https://grafana.com/docs/plugins/installation/?pg=oracle-cloud-infrastructure-as-a-data-source-for-grafana&plcmt=in-text)。另外，如果你运行的是更早的 Grafana 版本，也可以手动[下载 .zip 包](https://grafana.com/api/plugins/oci-datasource/versions/1.0.0/download?pg=oracle-cloud-infrastructure-as-a-data-source-for-grafana&plcmt=in-text)并解压到你的 /grafana/plugins 目录。

### 用 Oracle Cloud Infrastructure CLI 做认证

要把指标拉进 Grafana，首先得通过 Oracle Cloud Infrastructure API 的认证。为此我们会用 [Oracle Cloud Infrastructure CLI](https://docs.cloud.oracle.com/iaas/Content/API/Concepts/cliconcepts.htm)，在承载 Grafana 的本地环境与 Oracle Cloud Infrastructure 之间完成认证。该 CLI 基于 Python（2.7.5 或 3.5 及以上版本），可在 Mac、Windows、Linux 上运行。它让你不必打开 Oracle Cloud Infrastructure 控制台，直接在命令行里完成 Oracle Cloud Infrastructure 上的操作，底层靠的是发起 [REST 调用](https://docs.cloud.oracle.com/iaas/Content/API/Concepts/usingapi.htm)。

先从[安装 Oracle Cloud Infrastructure CLI](https://docs.cloud.oracle.com/iaas/Content/API/SDKDocs/cliinstall.htm)开始。按安装提示把 CLI 装到本地环境。安装完成后，用 `oci setup config` 命令让 CLI 带你走一遍首次配置流程。它会要求你输入与 Oracle Cloud Infrastructure tenancy（租户）相关的各项凭据，其中包括一个用于 API 签名的公钥。如果你还没有通过控制台上传这个 API 签名公钥，请按[这里的说明](https://docs.us-phoenix-1.oraclecloud.com/Content/API/Concepts/apisigningkey.htm#How2)操作。这些信息应当来自同一个用户，也就是你前面为其创建 policy 的那个用户。

### 身份与访问管理（IAM）

要把指标拉进 Grafana，需要一个具备相应权限的 Oracle Cloud Infrastructure 用户。在 Oracle Cloud Infrastructure 控制台的 **Identity > Groups** 下点击 **Create Group**，新建一个名为 `grafana` 的组。把在 Oracle Cloud Infrastructure CLI 里配置的那个用户加入新创建的组。

*（截图：在 Identity > Groups 中新建组）*

确认你位于 root compartment（根隔间）。在 **Policy** 标签页下点击 **Create Policy**，创建一条允许该组从你的 tenancy 读取指标的 policy。加入以下 policy 语句：

- `allow group grafana to read metrics in tenancy`
- `allow group grafana to read compartments in tenancy`

*（截图：创建允许读取指标的 policy）*

### 配置 Grafana

登录 Grafana，在 Home Dashboard 上点击页面左侧的齿轮图标，然后点击 **Add data source**。

*（截图：添加数据源入口）*

数据源类型选择 **oracle-oci-datasource**。

*（截图：选择 oracle-oci-datasource 类型）*

填写你的 **Tenancy OCID**、**Default Region** 和 **Environment**。**Environment** 选 **local**。

*（截图：填写 Tenancy OCID 等字段）*

点击 **Save & Test**，返回 home dashboard。

### 查询编辑器

插件配置好之后，你就可以用查询编辑器为 Oracle Cloud Infrastructure 资源绘图了。返回 Home Dashboard，点击 **New Dashboard**，在可选的 dashboard 类型里选 **Graph**。点击 **Panel Title** 再点 **Edit**，把指标加到 dashboard 上。在可选列表中选择相应的 **Region**、**Compartment**、**Namespace** 和 **Metric**。

*（截图：查询编辑器里选择 Region / Compartment / Namespace / Metric）*

### Dimensions

Dimensions（维度）可以用来给图加上更细的限定。要使用 dimensions，新建一张图或打开已有的图，点击 **Metrics** 标签页。选好变量之后，点击 **Dimensions** 旁的 **+**，从列表里选一个 tag filter。例如从列表中选 `availabilityDomain`。接着点击 **select tag value**，在随之填充出来的 tag 值列表中选择。如果你选的是 `availabilityDomain`，应该能看到与你当前已部署服务所在的可用域对应的值，例如 `US-ASHBURN-AD-1`。

*（截图：在 Dimensions 中选择 availabilityDomain 的取值）*

### 模板（Templating）

[Dashboard Templating](https://grafana.com/docs/reference/templating/?pg=oracle-cloud-infrastructure-as-a-data-source-for-grafana&plcmt=in-text) 让你可以动态地与图交互，从而随时切换图、查看环境中更多的信息。使用 query 模板会生成一份动态的变量列表供选择，用户可以快速在 region、compartment 或其他变量之间切换，如下例所示。

*（截图：模板变量在下拉中切换 region）*

要配置 templating，点击上一步 dashboard 创建页面右上角的齿轮图标，进入 **Settings** 页面。点击 **Variables** 标签，再点击 **Add variable** 按钮，把 **region** 变量加到这一页。给变量命名 `region`，数据源列表里选 **oracle-oci-datasource**，**Query** 处填 `regions()`。

*（截图：新建 region 模板变量）*

页面会加载该变量可用取值的预览。向下滚动并点击 **Add**，就为 regions 建好了一个模板变量。对其余 Oracle Cloud Infrastructure 变量重复这一过程：

|  |  |
| --- | --- |
| 名称 | Query |
| region | `regions()` |
| compartment | `compartments()` |
| namespace | `namespaces()` |
| metric | `metrics($namespace,$compartment)` |

最终效果如下：

*（截图：级联下来的四个变量）*

### 自定义指标与命名空间

Oracle Cloud Infrastructure 允许创建自定义的指标命名空间，用来接收默认提供的原生 Oracle Cloud Infrastructure 资源之外的数据来源。例如，可以给某个应用做插桩，采集各项操作的统计信息。上报自定义指标的资源必须能向 Oracle Cloud Infrastructure 认证，方式是前面提到的 Oracle Cloud Infrastructure CLI 认证，或者用 [instance principals](https://docs.cloud.oracle.com/iaas/Content/Identity/Tasks/callingservicesfrominstances.htm)。下例中你可以看到从 **Namespace** 下拉里选择 `custom_namespace` 的选项。

*（截图：选择 custom_namespace）*

你也能在 **Metric** 下拉里看到两个自定义指标 `CustomMetric` 和 `CustomMetric2`。

*（截图：自定义指标出现在 Metric 下拉中）*

关于这套方案的更多信息，可以看 Grafana Labs 站点上的 [Oracle Cloud Infrastructure Data Source for Grafana 页面](https://grafana.com/plugins/oci-datasource?pg=oracle-cloud-infrastructure-as-a-data-source-for-grafana&plcmt=in-text)，以及一份 [Readme](https://github.com/oracle/oci-grafana-plugin/blob/master/Readme.md)，其中有指向 Oracle Cloud Native Labs 页面上详细安装演练的链接。想了解 Oracle 在开源与云原生领域的更多贡献，请访问 <http://cloudnative.oracle.com/>。

> 💡 **译注**：为什么做成「数据源插件」而不是「把 OCI 指标导出到 Prometheus 再查」？因为两者的成本模型完全不同。导出意味着指标要离开 OCI 的监控后端、另行落一份存储；而数据源插件只是把 OCI Monitoring API 包在 Grafana 的查询接口后面——只有打开 dashboard 或刷新时才发查询，指标本身一直留在云上，Grafana 侧不产生存储成本。代价是这条链路的可用性绑在 API 上：每次刷新都是一次 REST 调用，维度（Dimensions）展开得越多、面板越多、自动刷新越频繁，就越容易撞到 API 的调用配额与限流，所以它适合「看趋势和排障」，不适合当高频采集的长期存储用。

下图示意 OCI 指标进入 Grafana 的路径：

![插件在查询时按需调用 OCI Monitoring API，指标不落 Grafana 本地，认证靠 API signing key 或 instance principals。](/images/posts/grafana/151-oracle-cloud-infrastructure-as-a-data-source-for-grafana/01-flow.svg)

## 总结

- 这套方案的本质是「查询联邦」而非「指标采集」：Grafana 不存数据，每次刷新都实时打 OCI Monitoring API。好处是零额外存储成本、接入快；代价是 dashboard 的响应速度和可查询的时间范围都受 API 限流与保留期约束。
- IAM 那两条 policy 是全部权限边界，只读、只在 tenancy 级别。别图省事给 `manage all-resources in tenancy`——一个可视化插件不需要写权限。
- 认证方式要按部署位置选：Grafana 跑在自己机器上就用 CLI 的 API key 配置文件；跑在 OCI 实例上则用 instance principals，可以完全省掉静态密钥。
- 模板变量是有顺序的：`metrics($namespace,$compartment)` 依赖前两个变量，所以变量声明顺序即级联顺序，顺序反了下拉会是空的。
- 最容易卡住的一步往往不是插件而是 `oci setup config`：公钥没上传到控制台、或者填的 tenancy/user OCID 与 policy 授权的那份不一致，`Save & Test` 都会直接报认证失败，且错误信息不会告诉你是哪一项错了。
