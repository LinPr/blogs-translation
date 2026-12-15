# 用全新的 Prometheus/Grafana Mix-in 监控你的 ClickHouse Cloud 服务

> 原文标题：Monitor your ClickHouse Cloud services with the new Prometheus/Grafana Mix-in
> 原文链接：https://clickhouse.com/blog/monitor-with-new-prometheus-grafana-mix-in
> 发布日期：2025-05-12
> 原文作者：Vlad Seliverstov

---

## 核心要点

- ClickHouse Cloud 正式发布 **Prometheus/Grafana mix-in**：一套预配置的 Grafana 面板加抓取配置，与我们工程团队监控云端每一个实例所用的内部面板几乎完全一致。
- 它走的是 Cloud API 提供的 **Prometheus 兼容端点**（`/v1/organizations/<Organization ID>/prometheus`），一次抓取即可联邦该组织下**所有服务**的指标，无需逐实例配置。
- Cloud API 端点优雅处理了服务状态相关的边界情况：服务停服时抓取不会失败，也不会阻止服务进入 idle。
- ClickHouse 自身发出**超过 1000 个**指标，逐个抓取既无意义又费钱；端点上的 `filtered_metrics=true` 参数把它收敛到 **125 个「关键任务」指标**，这正是我们在内部实际使用的集合。
- 接入成本很低：Prometheus 侧只需一段 `scrape_configs`（含 `basic_auth` 与 `honor_labels: true`），Grafana 侧可直接导入 dashboard ID **23415** 或 mix-in 仓库里的 `dashboard.json`。

## 导读

这是一篇发布公告加接入指南：ClickHouse 把自己内部用来监控云端每个实例的 Grafana 面板，连同 Prometheus 抓取端点一起，打包成了公开的 mix-in。文章先解释了为什么要做这件事——客户的栈里往往有几十上百个服务，逐个组件换工具去监控并不现实；而早期「直接抓每个实例的 system 表」的做法既不顺手，也不懂服务状态，服务停着就会抓失败、还妨碍它 idle。于是 Cloud API 提供了一个会做联邦、也懂状态的 Prometheus 端点，再叠加一个把上千指标筛到 125 个的 `filtered_metrics` 参数。最后是三步走的上手流程：配置 Prometheus、重启并确认 target 变绿、导入 Grafana 面板。读完之后你可以直接把这套面板接到自己的 Prometheus + Grafana 上，看到和 ClickHouse 官方一致的曲线。

---

我们很高兴地宣布发布全新的 ClickHouse Cloud Prometheus/Grafana mix-in，它的目标是让监控 ClickHouse Cloud 服务这件事尽可能简单。这个 mix-in 复用了我们已有的 Prometheus 兼容 API 端点，把 ClickHouse 指标抓取到你现有的 Prometheus 与 Grafana 体系中，再配上一块预先配置好的面板，就能实时看到服务健康度与性能。这套 mix-in 与我们的工程团队用来监控云上每一个实例的内部面板几乎一模一样。

![Prometheus mixin for ClickHouse monitoring new title.png](https://clickhouse.com/uploads/Prometheus_mixin_for_Click_House_monitoring_new_title_d712c6d71a.png)

### 为什么要发布它

监控对于维持 ClickHouse 部署的健康与性能至关重要。Cloud Console 里的监控页提供了很多有用信息，但我们的许多客户维护着由几十个（甚至上百个）独立服务组成的复杂技术栈。与其为每个组件换一套不同的监控工具，不如像 Prometheus 和 Grafana 这样的方案——它们能在一个集中的地方收集并查看整个栈的指标，用起来轻松得多。

把 ClickHouse Cloud 的指标抓进 Prometheus，一直以来都有不同程度的支持。ClickHouse 提供 Prometheus 友好的输出格式，存放指标的 system 表也能通过 HTTP 直接查询。但说实话，这种方式不太顺手：每个 ClickHouse 实例都必须单独抓取；而且具体到 ClickHouse Cloud，抓取端并不知道服务处于什么状态，意味着服务停着的时候抓取会失败，还可能妨碍它进入 idle。为了解决这些问题，我们在 Cloud API 里引入了一个 Prometheus 端点，它能（1）把 ClickHouse Cloud 组织下所有服务发出的指标联邦起来；（2）优雅地处理与服务状态相关的边界情况。

这个 Prometheus API 端点一上线就大受欢迎——目前已有客户用它监控生产环境中数以千计的 ClickHouse Cloud 服务。而把这些指标变得更容易获取之后，很快又暴露出另一个问题：ClickHouse 发出的指标**超过一千个**，我们看到很多用户在苦恼到底哪些才是真正值得监控的。对大多数人来说，从每个 ClickHouse Cloud 服务的每个副本上抓取数千个指标，既荒唐又昂贵。举例来说，`ClickHouseProfileEvents_RegexpWithMultipleNeedlesGlobalCacheHit` 这样的指标对日常监控基本没有意义。我们最初的解法是给 Prometheus 端点加一个可选的 `filtered_metrics` 参数，把 1000 多个可用指标压缩到 125 个更易管理的「关键任务」指标。这些指标正是我们在 ClickHouse Cloud 内部主要通过 Grafana 来监控和调试内部实例与客户实例时使用的那一批。

那么问题自然就来了：*为什么不把我们内部的 Grafana 面板配置作为公开模板发布出去呢？* 于是就有了这篇文章。

### 上手：搭好 mix-in

*（说明：本节假定你已经同时运行着 Prometheus 和 Grafana）*

#### 配置 Prometheus

1. **更新你的 Prometheus 配置（`prometheus.yml`）**

    加入下面这段抓取配置。它让 Prometheus 能抓取你组织下所有服务的指标。记得把 `<Organization ID>`、`<API Key ID>` 和 `<API Key Secret>` 替换成真实的凭据。`honor_labels: true` 保证 ClickHouse Cloud 提供的标签被保留下来，这对我们的面板来说是必需的。

    ```yaml
    scrape_configs:
      - job_name: "My ClickHouse Org"
        static_configs:
          - targets: ["api.clickhouse.cloud"]
        scheme: https
        metrics_path: "/v1/organizations/<Organization ID>/prometheus"
        params:
          filtered_metrics: ["true"]
        basic_auth:
          username: <API Key ID>
          password: <API Key Secret>
        honor_labels: true
    ```

2. **重启 Prometheus 实例**

    配置更新后，重启 Prometheus 让改动生效。

3. **确认 Prometheus 工作正常**

    如果配置无误，你应该能开始看到 ClickHouse Cloud 指标被抓取进来。到 Prometheus 的 Web 界面里查看「targets」页面即可确认，你看到的应该类似下图：

    ![prom1.png](https://clickhouse.com/uploads/prom1_2021803bf1.png)

#### 配置 Grafana 并导入 mix-in

1. **给 Grafana 添加 Prometheus 数据源（如果还没加过）**

    在 Grafana 菜单里进入「Data sources」，新增一个「Prometheus」数据源，填入你的 Prometheus 主机与凭据：

    ![prom2.png](https://clickhouse.com/uploads/prom2_ef6e394a56.png)

2. **导入面板**

    在面板创建界面选择「Import a dashboard」，把下面这个 URL 粘到输入框里：[https://grafana.com/grafana/dashboards/23415-prom-exporter-instance-dashboard-v2/](https://grafana.com/grafana/dashboards/23415-prom-exporter-instance-dashboard-v2/)

    ![import-via-grafana-url.png](https://clickhouse.com/uploads/import_via_grafana_url_85f8f5903a.png)

    另一种做法是把 JSON 内容直接从我们的 mix-in 仓库里粘过来：
    [https://github.com/ClickHouse/clickhouse-mixin/blob/main/dashboard.json](https://github.com/ClickHouse/clickhouse-mixin/blob/main/dashboard.json)

    ![prom3.png](https://clickhouse.com/uploads/prom3_dfff1eaf48.png)

3. **查看你的指标**

    如果一切正常，你应该立刻就能在导入的面板里看到 ClickHouse Cloud 服务的指标。

    ![prom4.png](https://clickhouse.com/uploads/prom4_50347e738a.png)

> 💡 **译注**：这里有两点容易被忽略。第一，`filtered_metrics=true` 不只是「少抓一些」，它决定了面板能不能用——公开的 dashboard 是按那 125 个指标的命名写的，如果抓到的是全量指标，曲线不会报错但会大面积空白，让人误以为采集坏了。第二，`honor_labels: true` 必须开：Prometheus 默认会在冲突时给指标加上 `exported_` 前缀并重写 `instance`/`job`，而 ClickHouse Cloud 的面板依赖它自己下发的服务、副本标签来区分时间序列；不保留这些标签，同一块面板里所有服务就会被混成一条曲线。

### 结语

这个 mix-in 应该能帮你完全按照我们的方式监控 ClickHouse Cloud 服务。和往常一样，我们很欢迎反馈——如果你对改进我们的可观测性体验有任何诉求或建议，随时联系我们。

---

## 总结

- **这是一个「把我们自己的面板给你」的发布**，不是新功能：mix-in 由 Grafana 面板（dashboard ID 23415）加 `prometheus.yml` 抓取片段组成，来源是 ClickHouse 工程团队监控云端每个实例的内部配置。
- **抓取入口是 Cloud API，而非逐实例直连**：`api.clickhouse.cloud/v1/organizations/<Organization ID>/prometheus` 一次就把组织下所有服务联邦进来，省掉了逐实例配置，也避免了对停服实例做无效抓取。
- **`filtered_metrics=true` 是必须项**：它把 1000 多个指标收敛到 125 个关键指标，既降低抓取与存储开销，也是公开面板能正常出图的前提。
- **`honor_labels: true` 与 `basic_auth` 是配置的两个关键点**：前者保住 ClickHouse Cloud 下发的标签（面板靠它区分服务与副本），后者用 API Key ID / Secret 完成认证。
- **适用边界**：本文假定你已经自建了 Prometheus 与 Grafana；如果你只想在 ClickHouse 官方控制台里看，Cloud Console 的监控页已经够用，不必引入这套栈。
