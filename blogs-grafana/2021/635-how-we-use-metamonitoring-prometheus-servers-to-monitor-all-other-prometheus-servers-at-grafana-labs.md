# Grafana Labs 如何用「元监控」Prometheus 监控所有其他 Prometheus

> 原文标题：How we use metamonitoring Prometheus servers to monitor all other Prometheus servers at Grafana Labs
> 原文链接：https://grafana.com/blog/how-we-use-metamonitoring-prometheus-servers-to-monitor-all-other-prometheus-servers-at-grafana-labs/
> 发布日期：2021-04-09

---

## 核心要点

- 监控系统自己挂了，谁来告警？答案是元监控：Grafana Labs 用少数几个地理分布的 metamonitoring Prometheus，跨集群抓取所有其他 Prometheus，并且互相抓取。
- 原有架构是「每集群一对 Prometheus HA + 全局 Alertmanager 集群（EU/US 两地）+ PagerDuty」，能扛单实例故障，但扛不住成对挂掉、整个集群失联，或 Alertmanager/PagerDuty 整体故障。
- 跨集群抓取要过两关：网络（全球互联的 VPC + VPN fabric，Prometheus 一般跑在 9090）与认证（GKE 自 1.12 起禁用 basic auth，只能用 service account 的 bearer token）。
- token 统一存 Vault：每个集群建一个 cluster-wide 权限的 service account，由小进程把 token 写进 Vault；Grafana 改过的 Pentagon fork 再把 Vault 里的 secret 映射成 Kubernetes secret 挂进 Prometheus。
- 告警链路的完整性靠反向心跳验证：一条 `expr: vector(1)` 的 `AlwaysFiringAlert` 每 15 分钟经 Alertmanager 发往 PagerDuty，PagerDuty 转发给 Dead Man's Snitch 并在 10 分钟后自动解决；Snitch 要求每小时至少收到一次，收不到就报警。

## 导读

这篇文章回答的是一个监控体系里最容易被忽略的问题：如果 Prometheus、Alertmanager、PagerDuty 这条链断在某一环，你怎么知道自己已经瞎了。Grafana Labs 的答案是两层：一层是把 Prometheus 撒到多个集群、让它们互相盯着（元监控），另一层是让一条「永远在 firing」的告警持续走完整条链路，末端用 Dead Man's Snitch 做反向判断。读完你能拿到这套方案的完整落地细节——跨集群服务发现怎么过网络和认证关、token 怎么用 Vault 和 Pentagon 注入、心跳的 `repeat_interval` 与自动解决时间为什么要这样配。

---

监控领域有个大问题可以概括成一句话：谁来看守看守者？如果你依赖 Prometheus 做监控，而监控本身挂了，你怎么知道？

答案是「元监控」（metamonitoring）这个概念。在 Grafana Labs，少数几个地理分布的 metamonitoring Prometheus 会跨集群监控所有其他 Prometheus，同时也互相监控；而它们的告警链路由一个类似「死人开关」（dead man's switch）的机制兜底。

本文讲我们是怎么想出这套方案的。

作为可观测性领域的领先者，我们原本的架构已经相当扎实。每个 Kubernetes 集群里有一对 Prometheus 做 HA，同时我们运行一个全局 Alertmanager 集群，实例分处 EU 与 US。这对 Prometheus 会发现并抓取集群内所有服务，服务通过内置的 Kubernetes 服务发现找到。也正因如此，Prometheus 实例之间、以及它们与集群内任何 Alertmanager 之间也会互相抓取。告警从任意 Prometheus 实例发往所有 Alertmanager 实例，由 Alertmanager 集群做全局去重，最后送到 PagerDuty 做进一步升级。

挺扎实，对吧？这套架构里坏掉几个元件我们承受得起。比如 Prometheus 对里挂了一个实例，我们会收到通知；或者某个 Alertmanager 实例不再发告警，我们还能从另一个实例收到。

但如果灾难降临，多个实例同时死掉，或者整个集群对外网络中断呢？看看这些场景该怎么处理：

- 一对 Prometheus HA 两个成员同时故障，或整个 Kubernetes 集群故障（两者等价）

  ***谁来看守看守者？***
- 全局 Alertmanager 集群故障

  ***如果看守者看到了问题，谁来吹哨？***
- PagerDuty 故障

  ***哨子没了怎么办？***

简单说，Prometheus → Alertmanager → PagerDuty 这条链上任何一个环节彻底断掉，我们就收不到通知。这种全局性故障很罕见，但确实会发生。发生的时候，原因往往是滚动发布新配置——因为我们想要同构的 Prometheus 配置，所以配置通常是一次性推到全球所有实例的。随着我们越来越多地做持续部署，这类问题可能比手工发布时更容易被忽略。

Prometheus 通常跑在集群内部，但要让跨集群的服务发现工作起来，我们得跨过几道坎。

### 网络

在 Grafana Labs，我们有一套全球跨集群网络。它让不同集群里的服务可以互相通信。这套 setup 是 Google 上基于路由的 legacy 网络与 VPC，加上通往我们 Azure 网络的 VPN 隧道组合而成，共同构成一张全球网络 fabric。

这套网络的主要用途之一就是我们的全局 Alertmanager 部署：它让 Alertmanager 在把告警升级到 PagerDuty 之前可以互相 gossip，也让所有 [Prometheus](https://www.youtube.com/watch?v=B_CDeYrqxjQ) 能把告警发给这些实例。考虑到这一点，我们直接允许 metamonitoring 的 Prometheus 发现并抓取所有互联集群里的所有 Prometheus——这些实例一般监听在 9090 端口。

下图是这套抓取关系——注意它是「少数盯多数」的结构，而不是每个集群自成一体：

{{< figure src="/images/posts/grafana/635-how-we-use-metamonitoring-prometheus-servers-to-monitor-all-other-prometheus-servers-at-grafana-labs/01-topology.svg" caption="少数几个元监控 Prometheus（HA pair）跨集群抓取每个集群里的 Prometheus HA pair；元监控实例之间也互相抓取，任意一个集群整体失联都能被其他实例发现。" >}}

### 认证

集群外的 Prometheus 要用 Kubernetes 服务发现，就得跟 Kubernetes API 通信，而这必须经过认证。Prometheus 支持两种向 Kubernetes 集群认证的方式：basic auth 或 bearer token。由于 basic auth 攻击面更大，GKE 从 1.12 版本起已禁用 basic auth，于是集群外的 Prometheus 就只剩 bearer token 认证一条路。bearer token 由 token controller 为某个 Kubernetes service account 创建。

这道坎我们用 [Vault](https://www.vaultproject.io/) 解决。我们用 Vault 管理 secret，而它本来就跨集群可用，是完美的候选。我们创建一个拥有 cluster-wide 权限的 service account，再部署一个小进程把 token 送进 Vault。

所需的 cluster-wide 权限：

- get/list/watch Pods（用于 Prometheus 服务发现）
- TokenReview 能力（用于 Vault 认证）

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: metamonitoring-sd-prometheus
rules:
  - apiGroups:
      - ""
    resources:
      - pods
    verbs:
      - get
      - watch
      - list
  - apiGroups:
      - authentication.k8s.io
    resources:
      - tokenreviews
    verbs:
      - create
  - apiGroups:
      - authentication.k8s.io
    resources:
      - subjectaccessreviews
    verbs:
      - create
```

我们还需要一条 Vault policy，把这个 service account 限制在只写路径上。下面这份 Terraform 样例就能做到。（注意路径，它是我们配合 Pentagon 的部署所特有的。）

```
## path "secret/data//<destination_cluster_name>/*"
resource "vault_policy" "metamonitoring" {
  name   = "metamonitoring"
  policy = <<EOT
    path "secret/data/metamonitoring/dev-us-central1/*"{
      policy = "write"
    }
    EOT
}
resource "vault_kubernetes_auth_backend_role" "metamonitoring-dev-us-central1" {
  backend                          = vault_auth_backend.dev-us-central1-k8s.path
  role_name                        = "metamonitoring"
  bound_service_account_names      = ["metamonitoring-sd-prometheus"]
  bound_service_account_namespaces = ["metamonitoring"]
  token_ttl                        = 3600
  token_policies                   = ["metamonitoring"]
}
```

有了这些，我们就可以把 service account token 写进 Vault。每个集群都重复一遍这个流程。

> 💡 **译注**：这里选的路径值得留意——`policy = "write"` 而不是 read，配的是 `bound_service_account_namespaces`。也就是说，集群内那个负责上传 token 的小进程只能往固定路径写，读不回来；真正需要读 token 的 Prometheus 在另一个集群里，通过 Vault 的 Kubernetes auth 换一个短期凭证（`token_ttl = 3600`，一小时过期）来读。为什么要绕这一圈：token 一旦以 Kubernetes secret 形式落在集群里，就等于把「能发现 Pod」的能力交给了任何一个能读 secret 的人；走 Vault 至少让凭证有 TTL、有审计、可以按集群吊销。这也解释了为什么整套方案离不开 Vault——它不是可选的存储，而是这套跨集群信任的唯一收口。

### 把一切拼起来

现在凭证集中在 Vault，Prometheus 也能访问所有其他 Prometheus，接下来要把它们串起来。由于增删集群是很罕见的事，我们选择静态列出集群，同时留下改进空间，将来也可以做动态集群发现。

要拉取 Vault 里的 secret，我们用的是自己修改过的 [Pentagon](https://github.com/grafana/pentagon) fork。它会把 Vault 路径上的 secret 映射成它所在 namespace 里的 Kubernetes secret。基于静态的集群列表，我们把每个集群的 service account token 从对应 Vault 路径映射成 Kubernetes secret，再挂载进 Prometheus 容器供其使用。

```
{
  _config+:: {
    namespace: 'metamonitoring',
    cluster_name: 'dev-us-central1',
    clusters: {
      'dev-us-central2': { server: 'https://1.1.1.2' },
      'dev-us-central3': { server: 'https://1.1.1.3' },
    },
    pentagon_mappings+:: [
      self.pentagonKVMapping(
        'secret/data/%(namespace)s/%(cluster_name)s/%(cluster)s' % $._config { cluster: c },
        'metamonitoring-%s' % c
      )
      for c in std.objectFields($._config.clusters)
    ],
  },
}
```

既然所有 secret 在 Kubernetes 集群里都齐了，就可以部署 Prometheus 了。我们基于静态集群列表生成抓取配置，并引用挂载进容器的这些 secret。

```
{
  prometheus_config+:: {
    scrape_configs: [
      {
        job_name: 'prometheus-%s' % c,
        kubernetes_sd_configs: [
          {
            role: 'pod',
            api_server: $._config.clusters[c].server,
            bearer_token_file: '/secrets/%s/token' % c,
            tls_config: {
              ca_file: '/secrets/%s/ca.crt' % c,
              insecure_skip_verify: false,
            },
          },
        ],
        bearer_token_file: '/secrets/%s/token' % c,
        tls_config: {
          ca_file: '/secrets/%s/ca.crt' % c,
          insecure_skip_verify: false,
        },
        relabel_configs:
          config.relabel_configs
          + [
            {
              target_label: 'cluster',
              replacement: c,
            },
          ],
      }
      for c in std.objectFields($._config.clusters)
    ],
  },
}
```

现在 metamonitoring Prometheus 就位了，它能发现并抓取所有集群里的所有 Prometheus。

## 链路断了，谁来吹哨

我们还想验证整条链路的完整性，从 Prometheus 到 Alertmanager 再到 PagerDuty。这条链上任何一环没有把告警传下去，我们都要收到通知。为此我们用了一个叫 [Dead Man's Snitch](https://deadmanssnitch.com/) 的服务——一种类似死人开关的机制，用来监控「本该定时发生」的任务。

我们实现了一条始终在 firing 的 Prometheus 告警规则，让它持续走完整条链路：

```
groups:
 - name: metamonitoring
    rules:
    - alert: AlwaysFiringAlert
        annotations:
            message: Always firing alert for Prometheus metamonitoring.
        expr: vector(1)
        for: 1m
```

在 Alertmanager 里，我们把这条告警每 15 分钟路由一次到 PagerDuty，本质上就是造一个心跳：

```
route:
  receiver: pd-AlwaysFiring-Heartbeat
  repeat_interval: 15m
  continue: false
  match_re:
    alertname: AlwaysFiringAlert
```

PagerDuty 被配置成把这条告警转发给 Dead Man's Snitch，并在 10 分钟后自动解决它，从而保证 Alertmanager 的下一个重复间隔会触发一条新的告警。反过来，Dead Man's Snitch 被配置成期望每小时至少收到一次告警。

> 💡 **译注**：这套设计的关键是「把告警反过来用」。正常告警的逻辑是「有事发生 → 发消息」，这里变成「没事发生 → 也要有消息」，靠的是持续存在的假告警加上 `repeat_interval`：只要链路活着，心跳就一定会到。三个时间参数必须错开——`repeat_interval` 15 分钟产生一次，PagerDuty 在 10 分钟后自动 resolve（保证下次重复能被当作新告警而不是重发被抑制），Snitch 的容忍窗口是 1 小时（所以要攒够 4 次心跳才判死）。如果 Snitch 的窗口小于 `repeat_interval`，链路正常也会误报；反过来窗口太大，真断了要等一小时才发现。

下图是完整的心跳路径，注意它的终点不是人，而是「有没有按时到」这件事本身：

{{< figure src="/images/posts/grafana/635-how-we-use-metamonitoring-prometheus-servers-to-monitor-all-other-prometheus-servers-at-grafana-labs/02-heartbeat.svg" caption="AlwaysFiringAlert 每 15 分钟经 Alertmanager 发往 PagerDuty，PagerDuty 在 10 分钟后自动解决并转发给 Dead Man's Snitch；Snitch 每小时未收到心跳即报警。" >}}

## 最后，这条心跳链路

现在这条链是完全冗余的。Prometheus 以 HA 对的形式运行，而且成对地理分布——我们的全局 Alertmanager 部署同样如此。PagerDuty 采用 active-active 架构（见他们的 [FAQ](https://www.pagerduty.com/faq/)）。

有了这套配置，前面提到的几个场景都覆盖到了：

- 一对 Prometheus HA 两个成员同时故障，或整个 Kubernetes 集群故障（两者等价）

  ***谁来看守看守者？*** 元监控的 Prometheus 服务器地理分散、互相监控。如果一个集群挂了，另一个会发出告警。如果所有 Prometheus 或所有集群都挂了，AlwaysFiringAlert 就不再 firing，Alertmanager 停止向 PagerDuty 发心跳，Dead Man's Snitch 就会吹哨。
- 全局 Alertmanager 集群故障

  ***如果看守者看到了问题，谁来吹哨？*** 如果全局 Alertmanager 集群挂了，Alertmanager 会停止向 PagerDuty 发心跳，Dead Man's Snitch 就会吹哨。
- PagerDuty 故障

  ***哨子没了怎么办？*** 如果 Dead Man's Snitch 收不到来自 PagerDuty 的消息，Dead Man's Snitch 自己会吹哨。

## 参考资料

工具：

- [Prometheus](https://prometheus.io/)
- [PagerDuty](https://www.pagerduty.com/)
- [Vault](https://www.vaultproject.io/)
- [Grafana 的 Pentagon fork](https://github.com/grafana/pentagon)
- [Dead Man's Snitch](https://deadmanssnitch.com/)

Jsonnet 库：

- [Prometheus Metamonitoring](https://github.com/grafana/jsonnet-libs/tree/master/prometheus-metamonitoring)
- [Pentagon](https://github.com/grafana/jsonnet-libs/tree/master/pentagon)

---

## 总结

- **元监控解决的是一类特殊故障：静默**。单实例故障靠 HA 和 Alertmanager 去重就能覆盖；真正危险的是「链路上所有环节一起没了」，此时唯一的信号是「本该来的告警没来」。
- **两层防御缺一不可**：跨集群、跨地域的元监控 Prometheus 负责发现「某个集群瞎了」；Dead Man's Snitch 负责发现「整条告警链路瞎了」。只做前者，Alertmanager 或 PagerDuty 整体故障仍然无人知晓。
- **跨集群抓取的真实成本在认证，不在网络**：9090 端口的连通只是一条防火墙规则；GKE 禁用 basic auth 之后，token 的生成、分发、轮转与最小权限才是主工程量，这也是全文用 Vault + Pentagon 占掉一半篇幅的原因。
- **静态集群列表是有意的取舍**：集群增删罕见，静态列表换来了配置的可预测与可 review；代价是新增集群要改 Jsonnet，作者也明说这里是留给动态发现的改进空间。
- **时间参数要成套设计**：`repeat_interval: 15m`、PagerDuty 的 10 分钟自动解决、Snitch 的 1 小时窗口，三者相互约束；改任何一个都要重算另外两个，否则不是误报就是发现得太晚。
- 一句话：看守看守者的办法，不是再加一层监控，而是让「沉默」本身成为一种告警。
