# 在 Kubernetes 上用 NGINX 监控微前端

> 原文标题：Monitoring micro-front ends on Kubernetes with NGINX
> 原文链接：https://www.cncf.io/blog/2023/02/01/monitoring-micro-front-ends-on-kubernetes-with-nginx/
> 发布日期：2023-02-01
> 原文作者：Benoit Schipper（HCS Company）

---

## 核心要点

- 核心矛盾：NGINX 的 **stub_status** 模块只在 `/stub_status` 暴露纯文本指标，不是 Prometheus 能直接抓取的 key-value 格式；在 Kubernetes 里 pod 不断漂移，这项监控比物理机时代难得多。
- 解法是 **nginx-prometheus-exporter** 以 sidecar 方式与 NGINX 同 pod 运行，只传一个 `nginx.scrape-uri=http://localhost:8080/stub_status` 参数，即可把指标翻译成 Prometheus 格式并在 **9113** 端口暴露 `/metrics`。
- 只翻译格式还不够——`/stub_status` 与 `/metrics` 若直接对外暴露，任何人知道路径就能读取指标。作者的方案是用 **NGINX Map 模块**按 `$remote_addr` / `$http_x_forwarded_for` 判定来源，越权请求返回 **418**，再经 `error_page` 转到 `@block_traffic` 重写为 `/404` 页面。
- 权限边界很清晰：`/stub_status` 只允许 localhost 的 IPv4/IPv6 地址；`/metrics` 只允许 OpenShift 内部 pod 网络（**172.30/16**）。
- 采集侧靠 OpenShift 的 **ServiceMonitor** 对象声明抓取目标，告警侧靠 **PrometheusRule** + PromQL；告警分两类：针对单个 deployment 的 Specific 告警，和覆盖同类应用的 Generic 告警。
- 作者明确指出局限：用 NGINX Open Source 拿到的指标比 NGINX Plus 少，且目前仍得依赖 sidecar 重新格式化，他希望 NGINX 未来能直接输出可被 Prometheus 抓取的 key-value 指标。

## 导读

这是一篇很典型的 SRE 实战记录：问题不是「不知道怎么监控」，而是「监控数据拿不到手上」。作者把解法拆成三段——格式转换（exporter）、访问控制（map + 418）、采集与告警（ServiceMonitor + PrometheusRule），每一段都给了可以直接照抄的配置思路。它的价值在于那个容易被跳过的中间段：很多人会把 exporter 端点一开了事，然后在安全评审时被打回来。文中那套「用 418 骗过扫描器、把请求重写成 404 页面」的做法，是把安全边界做在既有 NGINX 能力里的一个轻量范式。

---

过去几年里，我接触过多种类 Kubernetes 的发行版。采用 Kubernetes 带来很多好处，也带来很多挑战。传统上，我们把 NGINX 这类 Web 服务器或代理托管在物理服务器上。即使这些服务器被虚拟化，它们仍然是那种「初始搭建之后很少改动」的服务器。服务器跑着稳定的操作系统，偶尔打补丁，然后安安静静地做自己的事。服务器不变，意味着监控它以及其上运行的应用相对容易。

在 Kubernetes 里，服务器一直在变。pod 和 node 会迁移，运行服务器的容器随之前后移动。微服务与微前端让监控环境变得更加动态。很多情况下，我们要监控的不再是一台服务器而是一个服务，不再是一个应用而是由许多小前端组合而成的复合应用。

我的经验是：在 Kubernetes 环境里监控 NGINX Open Source，以及跑在 NGINX Web 服务器与代理上的应用，是很困难的。这篇文章介绍我开发的一个简单方案：创建一个 key-value 对，用它把指标与时间序列数据对上，把这些信息导出到 Prometheus 监控数据库，再在 Grafana 仪表盘中展示。

## 挑战

作为荷兰 HCS Company 的站点可靠性工程师（SRE）与 DevOps 专家，我为国内外许多大型企业搭建并监控过基础设施。在与某个客户的 DevOps 团队合作时，我因为无法方便地采集监控前端所需的指标而感到恼火。我们已经成功用 OpenShift 上的 Prometheus 抓取后端应用的指标，也想对微前端应用做同样的事。

先简单解释一下——采用*微前端*之后，我们不再把完整的前端托管在一台 Web 服务器上，而是按逻辑把它拆成若干部分，分散到 OpenShift 内的多个 pod（deployment）中。这增加了一些复杂度，但也带来以下好处：

- **隔离与更小的爆炸半径**——如果组成前端的某个 deployment 或 pod 挂了，只有前端的那一部分不可用，其余部分继续运行。
- **更简单的排查与更安全的发布**——使用微前端也意味着，对前端的任何改动都是相对整体前端代码库中更小的上下文来发布的。这让问题排查更容易，投产也更安全。

*（注：想进一步了解微前端，我推荐 Michael Geers 的[这篇](https://micro-frontends.org/)文章。）*

那么问题在哪？NGINX 的 [Stub Status 模块](https://nginx.org/en/docs/http/ngx_http_stub_status_module.html)通过一个 HTTP 端点暴露指标，按惯例是 **/stub_status**。不幸的是，这些指标并不是 Prometheus 抓取与存储所需的 key-value 格式：

## 解决方案

所以我必须找到一种重新格式化指标的办法。每当我遇到这类问题，我都会想：「一定有人碰到过同样的问题！」确实有人碰到过——我在 [NGINX 的 GitHub 仓库](https://github.com/nginxinc)里找到了 [**nginx-prometheus-exporter**](https://github.com/nginxinc/nginx-prometheus-exporter) 项目。

NGINX Prometheus Exporter 以 sidecar 容器的形式运行在与 NGINX 容器相同的 pod 中——那个 NGINX 容器正承载着我们微前端的一部分。读完文档后，我在 NGINX 配置里暴露了 [**/stub_status**](http://nginx.org/en/docs/http/ngx_http_stub_status_module.html) 端点。然后我启动了一个 deployment，初始化我们的微前端 pod，其中包含 **nginx-prometheus-exporter** 容器。以下是 YAML 格式部署模板的相关部分：

*图（原文配图）：K8s 部署模板中的 exporter sidecar 配置*

如上面的配置图所示，我唯一需要传的东西是给 args 加上 `nginx.scrape-uri=http://localhost:8080/stub_status` 参数，它告诉 NGINX Prometheus Exporter 去抓取 **/stub_status** 端点。pod 变成 healthy 之后，我很高兴地看到 NGINX Prometheus Exporter 找到了 **/stub_status** 端点，并提取出一份漂亮的 key-value 对列表。接着我用 Prometheus 抓取 NGINX Prometheus Exporter 在 **9113** 端口暴露的 **/metrics** 端点。在 pod 里跑一条简单的 curl 就让我看到了下面这些指标：`curl -s localhost:9113/metrics | grep ^nginx`。皆大欢喜！

```
$ curl -s localhost:9113/metrics | grep ^nginx
nginx_connections_accepted 11
nginx_connections_active 1
nginx_connections_handled 11
nginx_connections_reading 0
nginx_connections_waiting 2
nginx_connections_writing 1
nginx_http_requests_total 9001
nginx_up 1
```

到这里，你可能会想「大功告成！」但我担心的是，**/stub_status** 和 **/metrics** 两个端点都暴露在外，任何知道它们的人都能访问。我希望只有被授权的人才能看到指标，因为指标可以被用于恶意目的，通常也应该留在组织内部。**/metrics** 端点需要能从 OpenShift 集群内部访问，这样我才能用 [ServiceMonitor](https://docs.openshift.com/container-platform/4.11/rest_api/monitoring_apis/servicemonitor-monitoring-coreos-com-v1.html) 对象来定义 Prometheus 可以抓取指标的端点。

为了保持简单，我想用 NGINX 已有的能力。首先，我需要区分目的地为 **/stub_status** 和 **/metrics** 的流量。我决定使用 [NGINX Map 模块](http://nginx.org/en/docs/http/ngx_http_map_module.html)，因为它允许我根据其他变量的值来给变量赋值。如下面的配置片段所示，我针对到达这个微前端 pod 的网络流量，基于 $remote_addr 或 $http_x_forwarded_for 变量的值来设置变量：

- 对 **/stub_status** 端点，我把变量命名为 $block_outside_pod，只允许来自 localhost 的 IPv4 与 IPv6 地址的流量。
- 对 **/metrics** 端点，我把变量命名为 $block_outside_platform，只允许来自 OpenShift 集群内部 pod 网络（**172.30/16** 段地址）的流量。

一旦 [map](https://nginx.org/en/docs/http/ngx_http_map_module.html#map) 块把 $remote_addr 或 $http_x_forwarded_for 变量设为 0 或 1，我就能在 NGINX 的 [location](https://nginx.org/en/docs/http/ngx_http_core_module.html#location) 块里用这些变量来做流量路由。我在 **/stub_status** 与 **/metrics** 端点的 location 块里使用 [if](https://nginx.org/en/docs/http/ngx_http_rewrite_module.html#if) 指令，判断 $block_outside_pod 与 $block_outside_platform 变量被赋的值。如果值为 1，该 NGINX location 块返回错误码 418；如果值为 0，则允许流量通过到 **/stub_status** 或 **/metrics** 端点。通过 [error_page](http://nginx.org/en/docs/http/ngx_http_core_module.html#error_page) 指令，我把 418 消息路由到另一个 NGINX location 块 **@block_traffic**，在那里我改写 URL，使任何打到 **/stub_status** 或 **/metrics** 的流量按 [rewrite](http://nginx.org/en/docs/http/ngx_http_rewrite_module.html) 与 [proxy_pass](http://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_pass) 指令来处理。

下图把这条链路完整画出来：

{{< figure src="/images/posts/cncf/302-monitoring-micro-front-ends-on-kubernetes-with-nginx/01-guard-flow.svg"
    caption="端点保护链路：map 按来源地址算出 0/1，越权请求返回 418，再由 error_page 转到 @block_traffic 重写为 /404 页面。" >}}

这意味着当用户请求 **/stub_status** 或 **/metrics** 时，他们得到的是 **/index.html** 页面。在这个示例配置里，用户会被重定向到 Web 服务器的根路径。但在我们的微前端应用里，我们用这条 rewrite 指令把请求路由到 8080 端口上的 **/404** 页面：

*图（原文配图）：/404 重写相关的 NGINX location 配置*

结果就是，用户看到一个漂亮的 **/404** 页面，并且仍然停留在 Web 应用的上下文里。在这套方案中，任何试图访问 **/stub_status** 或 **/metrics** 端点的终端用户请求都会被「骗过」并被重新路由——此处无内容可看 😉。

现在我们已经解决了「只允许 NGINX Prometheus Exporter 抓取 **/stub_status**、只允许平台级 Prometheus 服务器抓取 **/metrics**」的选择性放行问题，就可以采集所需信息并加以利用了。首先，我们创建一个 ServiceMonitor 对象（如下面的配图所示），用于抓取 NGINX Prometheus Exporter 容器在 9113 端口暴露的 **/metrics** 端点。（*关于 ServiceMonitor 对象的更多信息，参见* [*OpenShift 文档*](https://docs.openshift.com/container-platform/4.11/monitoring/managing-metrics.html)*。*）

*图（原文配图）：ServiceMonitor 对象定义*

现在 Prometheus 知道去哪里找端点，从而可以从为终端用户提供内容的 NGINX pod 上采集 key-value 对。在这个例子里，Prometheus 把信息存进它的时间序列数据库。NGINX Prometheus Exporter 既可以抓取 NGINX Open Source，也可以抓取 F5 NGINX 的商业产品 NGINX Plus。用 NGINX Open Source 拿到的指标比 NGINX Plus 少，但在大多数情况下，NGINX Open Source 提供的指标已经足够起步了。

下图是从数据源到展示的完整链路：

{{< figure src="/images/posts/cncf/302-monitoring-micro-front-ends-on-kubernetes-with-nginx/02-metrics-path.svg"
    caption="指标链路：NGINX 在同 pod 的 sidecar 里暴露 /stub_status，exporter 在 9113 端口转成 /metrics，Prometheus 抓取后写入 TSDB 供 Grafana 展示。" >}}

## 生成告警

回顾一下整体方案：我们暴露指标、保护指标端点使 OpenShift 集群之外的人无法采集，最后让 Prometheus 去抓取这些指标端点（对应上面两张图）。

现在终于可以收获成果，把这些指标数据用于洞察或告警。在 OpenShift 中，我们用 YAML 格式的 PrometheusRule 文件定义告警。[PrometheusRule](https://docs.openshift.com/container-platform/latest/monitoring/managing-alerts.html) 通过 Prometheus 查询语言 [PromQL](https://prometheus.io/docs/prometheus/latest/querying/basics/) 让 Prometheus 按特定条件发送告警。

用 Prometheus 可以设置很多类型的告警。我通常把自己的告警分成两类：

**Specific 告警**——针对单个 deployment，例如 **micro-front-end-app1**。

**Generic 告警**——针对同一类型的所有 deployment，我指的是 OpenShift 集群上暴露同一类指标的所有应用。一个典型的类型就是所有微前端应用。Generic 告警扩展性好：任何具有同类指标的新应用都会自动适用这些告警。

下面这个 Specific 告警示例，报告的是 OpenShift 集群内某个特定 deployment 挂掉了。

*图（原文配图）：Specific 告警的 PrometheusRule 定义*

Generic 告警的一个例子是度量同一类型的所有应用、而不是针对某个具体应用。下面这条告警检查 NGINX 是否已经无法处理任何连接。`{{ $labels.job }}` 变量用于报告受影响的具体应用。

*图（原文配图）：Generic 告警的 PromQL 表达式*

告警是避免整天盯着仪表盘确认一切正常的好方法。但在排查或分析应用、微服务时，仪表盘同样很有价值。我常用的指标可视化应用是 [Grafana](https://grafana.com/)。在用新指标创建 Grafana 仪表盘时，我总是从探索数据开始。然后我会创建一个简单的仪表盘来可视化数据，从我已经设置好的告警相关的数据开始。这样做是因为它能让我在一个总览里看清生产告警发生时到底在发生什么。

在生产环境使用某个仪表盘之前，务必让至少一位其他人评审并理解它。不是每个人的思维方式都一样。以我的经验，这有助于仪表盘在团队或组织内被接受。

> 💡 **译注**：为什么这里要用 418 而不是 403？418（I'm a teapot）在语义上「不正确」，但这正是它的用处：403/401 会明确告诉扫描器「这里有个受保护的资源」，而 418 配合重写成 404 页面，让请求方得到的是一个看起来完全正常的、应用自己的「页面不存在」响应。攻击者无法区分「你越权了」和「这里本来就没东西」。反过来说，这也意味着**别在日志里把 418 和真实 404 混在一起**，否则你自己排查时也会被这套伪装骗到——建议给 `@block_traffic` 单独打 access log 标记。

## 结论

未来我希望 NGINX 能允许直接从 NGINX 抓取 key-value 格式的指标，而不必依赖一个 sidecar 容器把 NGINX Open Source 或 NGINX Plus 提供的信息重新格式化成可用的 key-value 对、再交给 Prometheus 或其他时间序列数据库抓取。这会让 NGINX 用户更容易对自己的部署获得更深入的洞察。（给 NGINX 产品团队的强烈暗示！）

感谢阅读。请查看我们的 Git 仓库（<https://gitlab.com/hcs-company/hcs-nginx-container-deployment-reference>），里面有在 OpenShift 上验证这套方案所需的全部内容，从基础镜像到指标采集再到创建 Grafana 仪表盘。祝玩得开心！如果有问题或想了解更多，欢迎联系我。

## 关于作者

**姓名**：Benoit Schipper，站点可靠性工程师

邮箱：[benoit.schipper@hcs-company.com](mailto:benoit.schipper@hcs-company.com)LinkedIn：<https://www.linkedin.com/in/benoitschipper>公司：HCS-Company / 荷兰阿姆斯特丹

## 总结

- **先解决格式，再解决权限**：stub_status 的纯文本格式是硬伤，没有 exporter 就没有后续；但只做 exporter 等于把两个内部端点挂到了公网上。
- **在既有组件里做访问控制**：Map 模块 + `if` + `error_page` 是纯 NGINX 配置层的能力，不需要引入 sidecar 网关或网络策略，适合改造遗留 NGINX 配置。
- **地址段要按平台实际情况填**：文中 `172.30/16` 是 OpenShift 的默认 pod 网段，换到 EKS、GKE 或自建集群必须替换，否则 `/metrics` 会全部被挡掉。
- **Specific 与 Generic 两类告警分工明确**：前者用于已知关键 deployment 的精确告警，后者按指标类型覆盖所有同类应用，新增应用自动纳入。
- **仪表盘是给人看的**：作者强调投产前必须让第二个人评审，这条建议比任何 PromQL 技巧都更能提升实际可用性。
- **方案的代价**：一个 pod 里多一个 sidecar 容器，多一份资源开销与镜像维护；NGINX Plus 原生指标更全，但需要商业授权。
