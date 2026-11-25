# 如何让 Ingress NGINX Controller 的指标量既可控又有意义

> 原文标题：How to keep Ingress NGINX Controller metric volumes manageable and still meaningful
> 原文链接：https://grafana.com/blog/how-to-keep-ingress-nginx-controller-metric-volumes-manageable-and-still-meaningful/
> 发布日期：2025-04-30

---


## 核心要点

- 这意味着如果你把 Deployment 扩到五个 pod，你会看到大约 5 倍的指标数量——每个 pod 一套
- 再叠加高流量工作负载、多租户环境或大规模 Kubernetes 集群，这种粒度会导致唯一指标序列的爆炸式增长
- 它通过 Prometheus 指标提供了强大的可观测性，但同时也因产生过多时间序列而臭名昭著
- 能导致高基数（cardinality）的各个方面
- 这是默认行为，会显著影响时间序列总数

## 导读

[Ingress NGINX Controller](https://github.com/kubernetes/ingress-nginx) 是 Kubernetes 中广泛使用的组件，用于管理 HTTP 与 HTTPS 流量路由。它通过 Prometheus 指标提供了强大的可观测性，但同时也因产生过多时间序列而臭名昭著。（全文分 4 个小节展开。）

---

根因在于 controller 打标签的方式——它从多个维度跟踪请求：ingress 名称、host、path、状态码、上游响应时间。再叠加高流量工作负载、多租户环境或大规模 Kubernetes 集群，这种粒度会导致唯一指标序列的爆炸式增长。

本文中，我们会剖析推动指标增长的关键因素，并提出在保留关键可观测性信号的前提下缓解该问题的实用策略。我们也会看看 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中可用于减少指标杂乱与成本的工具。

## 导致指标量巨大的因素

我们先回顾 Ingress-NGINX 指标设计中可能导致高基数（cardinality）的各个方面。

### 每个请求带有多个标签

请求指标包含 HTTP path、状态码、method、host、ingress 名称等属性的标签。每个可选值很多的标签都会乘以指标序列总数。例如，controller 会按 path、status、method 对 HTTP 请求计数器和直方图打标签。这是默认行为，会显著影响时间序列总数。

现实中，环境里总有大量不同的 URL、状态码与 method。这会让 `nginx_ingress_controller_request_duration_seconds` 这类直方图指标爆炸成数千条序列，因为 path+status+method 的每个组合的每个 bucket 都会成为一条独立指标。

### 按 host 的指标

默认情况下，controller 会[用请求的 hostname 给请求指标打标签](https://kubernetes.github.io/ingress-nginx/user-guide/monitoring/#wildcard-ingresses)。在多租户集群或服务多个域名的集群中，每个 host 都会新增一个标签值。

对于通配符 host 的 ingress（当 ingress 配置为匹配所有子域名时），有一个刻意的保护措施来防止指标基数爆炸：controller 会避免发出按 host 的指标，因为潜在的 host 标签值是无界的。但如果启用了按 host 指标，一个通配符 ingress 可能为流量中出现过的每一个唯一 host 生成指标。如果客户端使用各种不同的子域名，这可能轻易导致数万条序列。

### path 标签的粒度

历史上，controller 曾把精确的请求路径作为指标标签，但出于基数考虑这一做法被改掉了。今天 Ingress-NGINX 只使用配置的 ingress path 规则（而非完整 URL）作为指标标签，并且默认禁用根路径之外的按 path 指标。结果就是：除非你在 Ingress 中显式配置了多条 path 规则（现实中并不算罕见），否则所有请求可能都被归到一个通用 path 标签下（例如 path=“/”）。这就是为什么许多用户无论实际请求 URL 是什么，在指标里都只看到 “/”。这是一个安全权衡：限制 path 标签以阻止指标爆炸，代价是失去对各个子路径的可见性。

### 多副本带来的重复指标

Ingress controller 几乎总是以多副本方式运行以实现高可用。每个 controller pod 会产生自己的一套指标，通常通过 `controller_pod` 之类的标签区分。这意味着如果你把 Deployment 扩到五个 pod，你会看到大约 5 倍的指标数量——每个 pod 一套。

在默认部署模型下，所有 controller 都会上报所有 ingress，因此同一批计数器在每个实例上重复。虽然 `controller_pod` 标签让你能按实例下钻，但它也成倍增加了存储在 Prometheus 中的时间序列总数。在架构改为集中式指标采集之前，水平扩展天然会让指标数量随 controller pod 数线性增长。

总结来说，指标数量随唯一标签值的数量**乘性**增长。随着集群与 ingress 规则扩张，这个数字会迅速膨胀。

## 缓解指标爆炸的策略（同时保留可观测性）

所幸，有几种方法可以在不丢失全部有用可见性的前提下，减少 Ingress-NGINX 产生的指标数量。以下是一些推荐策略：

### 利用命令行参数

Ingress-NGINX 提供了[关闭某些标签的 flag](https://github.com/kubernetes/ingress-nginx/blob/main/docs/user-guide/cli-arguments.md)：

- **用 `--metrics-per-host=false` 禁用按 host 指标。** 这会停止按请求 hostname 给指标打标签。你仍然能得到按 ingress 对象的指标（以及总量），但同一 ingress 上的多个 host 会被聚合。这在多 host 环境下能大幅削减序列数（代价是无法按 host 区分流量）。
- **保持 path 标签为禁用状态。** 这是默认行为；除非你强烈需要按不同 URL path 拆分指标，否则不要启用任何已废弃的按 path 指标选项。controller 刻意把一条 ingress 规则上的所有流量报成一个 path，以避免 Prometheus 过载。如果你确实需要 path 级洞察，可以考虑只把有限的一组已知路径定义为独立的 ingress 规则，或者改用日志/Trace 获取更细的 URL 数据。
- **按类别聚合状态码。** 在较新版本中，你可以用 `--report-status-classes=true` 运行 controller，让它把 HTTP 响应报成 2xx、3xx、4xx、5xx 分组，而非每一个具体状态码。也就是说，每个 ingress 的“成功”“重定向”“客户端错误”“服务器错误”各一条时间序列（共四类），而不是可能有几十条序列（200、201、204、301、302、404、500、502 等）。这在保留高层错误率可见性的同时，极大降低 `nginx_ingress_controller_requests` 这类指标的基数。
- **控制直方图的 bucket 配置。** 多个内置选项让用户可以控制直方图 bucket 的行为。例如原生直方图可用 `--bucket-factor` 或 `--max-buckets`，而“经典”直方图可用 `--time-buckets`、`--length-buckets` 与 `--size-buckets`。

### 聚合指标以降低基数

控制指标增长的一个强力手段是使用 Prometheus recording rule 或外部工具，对高基数数据做预聚合。例如，你可以按 host 与 path 求和，记录下按 ingress 的总量，并在 dashboard 中使用这些记录指标而非原始指标。思路是用更少的维度来分解指标。Grafana 提供了多种处理这类聚合的工具，我们会在下一节介绍。

### 聚焦关键指标

最后，这听起来很明显，但值得审视一下哪些指标对你的可观测性目标真正必要。你可能并不需要 controller 提供的每一个指标。社区最佳实践建议聚焦一个核心集合（例如请求速率、成功/错误率、延迟分位数、连接数），并容忍对很少用到的标签可见性较低。

如果某些标签（如 method 或细分状态码）对你的监控或告警没用，就丢掉它们。类似地，如果你从不为响应大小直方图绘图，可以整体禁用这部分指标。通过把指标集合裁剪到关键信号，你在真正重要的地方保留了可观测性，同时避免用低价值数据压垮系统。

组合应用以上策略，你可以大幅减少 controller 生成的时间序列数量，同时仍捕获关键的流量与性能数据。例如，你可以关闭 host 指标、聚合状态码类别来运行 controller，并设置一条 Prometheus recording rule 汇总按 ingress 的流量。

结果是一个精简的指标足迹，覆盖每个 ingress 的整体吞吐、错误率与延迟——足以支撑告警与 dashboard——而没有每个 host/path/status 组合的爆炸式增长。

## 如何用 Grafana Cloud 控制指标增长

虽然刚刚讨论的所有策略都可以在 controller 或 Prometheus 层面实施，Grafana Cloud 还提供了专门构建的工具，在缓解 NGINX ingress controller 基数问题与控制摄取成本方面非常有效。

### 基数管理 dashboard

如果你想优化指标基数，首先需要理解哪些指标贡献了最多的量。Grafana Cloud 提供一组[基数管理 dashboard](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/analyze-costs/metrics-costs/prometheus-metrics-costs/cardinality-management/?pg=how-to-keep-ingress-nginx-controller-metric-volumes-manageable-and-still-meaningful&plcmt=in-text)，帮你分析发送到 [Grafana Cloud Metrics](https://grafana.com/products/cloud/metrics/?pg=how-to-keep-ingress-nginx-controller-metric-volumes-manageable-and-still-meaningful&plcmt=in-text) 的时间序列数据中，指标与标签是如何分布的。这些 dashboard 还提供指标的使用情况信息，帮你了解存在 Grafana Cloud 的指标中哪些真正被用到。

### Adaptive Metrics

[Adaptive Metrics](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-metrics/?pg=how-to-keep-ingress-nginx-controller-metric-volumes-manageable-and-still-meaningful&plcmt=in-text) 是一项基数优化特性，让你通过聚合来识别并消除未使用的时间序列指标数据。推荐规则会基于你云环境中的使用情况，指出哪些指标应当聚合。借助基数管理 dashboard 发现的信息，用户也可以手动添加规则——即便某些活跃序列确实在你的 Grafana 栈中被使用。

### Kubernetes Monitoring Helm chart

Grafana Cloud 中的 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=how-to-keep-ingress-nginx-controller-metric-volumes-manageable-and-still-meaningful&plcmt=in-text) 使用一个开箱即用的 [Helm chart](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/configuration/helm-chart-config/helm-chart/?pg=how-to-keep-ingress-nginx-controller-metric-volumes-manageable-and-still-meaningful&plcmt=in-text)，提供多种优化数据抓取过程的能力。例如，借助 [autoDiscovery](https://github.com/grafana/k8s-monitoring-helm/tree/main/charts/k8s-monitoring/charts/feature-annotation-autodiscovery) 特性，你可以控制抓取哪些 Kubernetes 对象。你也可以提高特定 target 的抓取间隔，以减少数据点数量。

## 为指标基数管理找到正确的平衡

高指标基数是监控 Kubernetes ingress controller 时的已知挑战。Ingress-NGINX 提供丰富的指标，但不加控制就可能压垮 Prometheus 并影响性能。理解这些指标如何生成（以及哪些标签驱动基数）是第一步。在此基础上，你可以做出有依据的决策：禁用不必要的标签、启用内置优化（如状态码类别）、实施聚合以控制数据量。

关键在于在可观测性与成本/复杂度之间取得平衡。你需要保留能让你洞察系统健康与 SLI 的指标，同时裁掉或合并那些过于细粒度的指标。遵循本文所述的推荐做法与最佳实践，你可以让指标既可控又有意义。这将确保你的监控持续有效，并让 Ingress-NGINX controller 即便在集群增长时也能高效运行。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册！*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

下图示意 Ingress-NGINX 的指标基数是如何被各个标签维度"乘"起来的：

```
                      一个 ingress 规则
                             │
        ┌────────────────────┼────────────────────┐
        ▼                    ▼                    ▼
   path 规则数          status 码数           method 数
   （默认 1 个 "/"）   （2xx/3xx/4xx/5xx     （GET/POST/…
                        或每个具体码）        PUT/DELETE）
        │                    │                    │
        └──────────┬─────────┴────────────────────┘
                   ▼
            ┌──────────────┐        × host 数（--metrics-per-host）
            │ 唯一序列数   │        × pod 副本数（controller_pod）
            │  = 各维度积 │        × 直方图 bucket 数
            └──────────────┘
                   │
                   ▼
        未治理：数千 → 数万条 series / 每 ingress
        治理后：按 ingress 聚合的 4 类状态码 × 少量 bucket
```

> 💡 **译注**：这张"乘法表"是理解整篇文章的关键——基数不是加法，而是**各标签维度的笛卡尔积**。因此单个改动（比如开 `--metrics-per-host=false`）的收益取决于该维度原本的取值数：在托管上千域名的集群里收益巨大，在单域名环境里几乎为零。做优化前应先看基数管理 dashboard，找到真正的最大因子。

> 💡 **译注**：`--report-status-classes=true` 的取舍值得单独说明：它把"502 vs 503 vs 504"合并成一个"5xx"。对告警来说这没问题（错误率上涨就报警），但如果你依赖区分 499（客户端主动断开）与 500（服务端错误）来定责，合并后就无法区分了。此时更合适的做法是：保留聚合指标用于告警，需要细分时去查日志或 Trace。

> 💡 **译注**：`path="/"` 这个现象常被误解为"配置错了"，其实它是设计使然——Ingress-NGINX 只在 ingress 里显式声明了多条 path 规则时才产出多个 path 标签值。想按真实 URL 分析流量，正确工具是访问日志或 Trace，而不是榨取指标标签。

---

## 总结

**关键结论**

- 这意味着如果你把 Deployment 扩到五个 pod，你会看到大约 5 倍的指标数量——每个 pod 一套
- 再叠加高流量工作负载、多租户环境或大规模 Kubernetes 集群，这种粒度会导致唯一指标序列的爆炸式增长
- 它通过 Prometheus 指标提供了强大的可观测性，但同时也因产生过多时间序列而臭名昭著

**行文脉络**

- 导致指标量巨大的因素
- 缓解指标爆炸的策略（同时保留可观测性）
- 如何用 Grafana Cloud 控制指标增长
- 为指标基数管理找到正确的平衡

*（本段由正文结构与核心要点自动整理。）*
