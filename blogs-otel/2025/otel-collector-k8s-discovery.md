# OpenTelemetry Collector 基于 Kubernetes 注解的服务发现

> 原文标题：Kubernetes annotation-based discovery for the OpenTelemetry Collector
> 原文链接：<https://opentelemetry.io/blog/2025/otel-collector-k8s-discovery/>
> 发布日期：2025-03-04

---

## 核心要点

- K8s observer 通知 receiver creator 关于 K8s 集群中出现的对象，并提供它们的全部信息
- 除 K8s 对象元数据外，observer 还提供已发现的、Collector 可连接的端点信息
- 当通过 Kubernetes API 发现一个暴露端口 80（NGINX 的已知端口）且名称匹配 nginx 关键字的 Pod 时，以上配置会被启用
- 在这篇博文中，我们将探索 Collector 一项新增功能，让动态工作负载发现变得更简单，为管理员和用户提供无缝体验
- 既然端点信息由 Kubernetes observer 提供，用户唯一需要显式提供的就是应使用哪个 receiver/scraper 从已发现端点抓取数据

## 导读

K8s observer 通知 receiver creator 关于 K8s 集群中出现的对象，并提供它们的全部信息；除 K8s 对象元数据外，observer 还提供已发现的、Collector 可连接的端点信息；当通过 Kubernetes API 发现一个暴露端口 80（NGINX 的已知端口）且名称匹配 nginx 关键字的 Pod 时，以上配置会被启用。全文分 3 个小节展开。

---

LLMS 索引：[llms.txt](https://opentelemetry.io/llms.txt)

---

在容器和 [Kubernetes](https://kubernetes.io/) 的世界中，可观测性至关重要。用户需要随时了解工作负载的状态。换言之，他们需要对"移动目标"的可观测性。

这正是 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 及其 [receiver creator](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/v0.117.0/receiver/receivercreator) 组件发挥作用的地方。用户可以遵循最小权限原则，以自服务方式在集群层面设置相当复杂的监控场景。

> 💡 **译注**：receiver creator 是一个“元 receiver”：它自己不采集任何数据，只订阅 observer（这里是 k8s_observer）推送的端点事件，为每个命中 rule 的端点动态实例化一个真正的 receiver 并启动它的采集循环。之所以需要这一层，是因为 Collector 的 pipeline 在启动时就已固定，没有动态生成，Pod 一漂移就只能改配置、重启 Collector。

自服务方式很好，但它究竟能做到什么程度？在这篇博文中，我们将探索 Collector 一项新增功能，让动态工作负载发现变得更简单，为管理员和用户提供无缝体验。

## 容器与 Pod 的自动发现

运行在容器和 Pod 上的应用是监控系统的"移动目标"。借助自动发现，Collector 这类监控代理可以跟踪容器和 Pod 层面的变化，并动态调整监控配置。

如今 Collector——具体来说是 receiver creator——已经能提供这种体验。使用 receiver creator，可观测性用户可以定义依赖环境条件的配置"模板"。例如，作为可观测性工程师，你可以配置 Collector，当 NGINX Pod 部署到集群时启用 [NGINX receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/v0.117.0/receiver/nginxreceiver)。以下配置可实现这一点：

```yaml
receivers:
  receiver_creator:
    watch_observers: [k8s_observer]
    receivers:
      nginx:
        rule: type == "port" && port == 80 && pod.name matches "(?i)nginx"
        config:
          endpoint: 'http://`endpoint`/nginx_status'
          collection_interval: '15s'
```

当通过 Kubernetes API 发现一个暴露端口 `80`（NGINX 的已知端口）且名称匹配 `nginx` 关键字的 Pod 时，以上配置会被启用。

这很好用，作为管理可观测性解决方案的 SRE 或平台工程师，你可以依赖它满足用户对 NGINX 工作负载的监控需求。但如果另一个团队想监控不同类型的工作负载，比如 Apache 服务器呢？他们需要通知你的团队，你需要用一个新的条件配置块更新配置、走 pull request 和 review 流程，最后部署它。这个部署还要求 Collector 实例重启才能使新配置生效。对某些团队来说这个过程可能不算什么，但肯定还有改进空间。

那么，作为 Collector 用户，如果你只需启用自动发现，然后让集群用户通过给 Pod 打注解来告诉 Collector 如何监控他们的工作负载呢？这听起来很棒，而且其实并不新鲜。OpenTelemetry 已经通过 [Kubernetes operator](https://opentelemetry.io/docs/platforms/kubernetes/operator/automatic/) 支持自动插桩，用户只需给 Pod 打注解即可自动插桩应用。此外，可观测性行业的其他监控代理也已支持该功能，用户对此很熟悉。

这些动机促使 OpenTelemetry 社区（[GitHub issue](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/17418)）为 Collector 创建类似功能。我们很高兴地分享，基于 Kubernetes 注解的自动发现现已得到 Collector 支持（[GitHub issue](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/34427)）！

## 解决方案

该解决方案构建在 [Kubernetes observer](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/v0.117.0/extension/observer/k8sobserver) 和 [receiver creator](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/v0.117.0/receiver/receivercreator) 已有功能之上。

K8s observer 通知 receiver creator 关于 K8s 集群中出现的对象，并提供它们的全部信息。除 K8s 对象元数据外，observer 还提供已发现的、Collector 可连接的端点信息。这意味着每个已发现的端点都可能被某个抓取 receiver 用来采集指标数据。

每个抓取 receiver 都有一个默认配置，仅有一个必填字段：`endpoint`。既然端点信息由 Kubernetes observer 提供，用户唯一需要显式提供的就是应使用哪个 receiver/scraper 从已发现端点抓取数据。该信息可以在 Collector 上配置，但如前所述，这不方便。定义哪个 receiver 可用于从特定 Pod 抓取遥测数据，更自然的位置是 Pod 本身。Pod 的注解是放置此类细节的自然之处。既然 receiver creator 可以访问注解，它就能用 receiver 的默认配置和已发现的端点实例化相应的 receiver。

以下注解告诉 receiver creator 这个特定 Pod 运行 NGINX，可使用 [NGINX receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/v0.117.0/receiver/nginxreceiver) 从中抓取指标：

```yaml
io.opentelemetry.discovery.metrics/scraper: nginx
```

除此之外，还需要用以下注解显式启用该 Pod 上的发现：

```yaml
io.opentelemetry.discovery.metrics/enabled: 'true'
```

在某些场景下，receiver 的默认配置不适合连接特定 Pod。此时可以在另一个注解中定义自定义配置：

```yaml
io.opentelemetry.discovery.metrics/config: |
  endpoint: "http://`endpoint`/nginx_status"
  collection_interval: '20s'
  initial_delay: '20s'
  read_buffer_size: '10'
```

需要指出的是，注解中定义的配置不能让 receiver creator 指向另一个 Pod。Collector 会拒绝此类配置。

除指标抓取外，基于注解的发现还支持使用 filelog receiver 进行日志采集。以下注解可用于在特定 Pod 上启用日志采集：

```yaml
io.opentelemetry.discovery.logs/enabled: 'true'
```

与指标类似，可提供可选配置，形式如下：

```yaml
io.opentelemetry.discovery.logs/config: |
  max_log_size: "2MiB"
  operators:
  - type: container
    id: container-parser
  - type: regex_parser
    regex: '^(?P<time>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) (?P<sev>[A-Z]*) (?P<msg>.*)$'
```

如果需要更改 filelog receiver 的 operators 列表，必须重新定义完整列表（包括默认的 container parser），因为列表类型的配置字段在合并到默认配置结构时会被整体替换。

发现功能必须在 receiver creator 中通过添加以下配置字段显式启用：

```yaml
receivers:
  receiver_creator:
    watch_observers: [k8s_observer]
    discovery:
      enabled: true
```

## 试试看

如果你是在 Kubernetes 上使用 OpenTelemetry Collector 的用户，并且觉得这个新功能有趣，请参阅 [Receiver Creator configuration][] 章节了解更多。

试一试，并通过 [CNCF Slack workspace](https://slack.cncf.io/) 的 `#otel-collector` 频道告诉我们你的想法。

[Receiver Creator configuration]:
  https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.117.0/receiver/receivercreator/README.md#generate-receiver-configurations-from-provided-hints

---

## 总结

**关键结论**

- K8s observer 通知 receiver creator 关于 K8s 集群中出现的对象，并提供它们的全部信息
- 除 K8s 对象元数据外，observer 还提供已发现的、Collector 可连接的端点信息
- 当通过 Kubernetes API 发现一个暴露端口 80（NGINX 的已知端口）且名称匹配 nginx 关键字的 Pod 时，以上配置会被启用

**行文脉络**

- 容器与 Pod 的自动发现
- 解决方案
- 试试看

*（本段由正文结构与核心要点自动整理。）*
