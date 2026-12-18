# 在 HashiCorp Nomad 上运行 OpenTelemetry Demo 应用

> 原文标题：Running the OpenTelemetry Demo App on HashiCorp Nomad
> 原文链接：<https://opentelemetry.io/blog/2022/otel-demo-app-nomad/>
> 发布日期：文中未注明

---

## 核心要点

- Demo App 是一个天文商店电商应用，展示如何使用 OpenTelemetry 对多语言分布式系统进行插桩
- 多工作负载支持：容器、虚拟机、独立二进制程序
- Nomad 是 HashiCorp 的容器编排和调度平台，是 Kubernetes 的轻量级替代方案
- 简单易用：单一二进制文件，配置简洁
- 高性能：轻量级设计，资源占用少

## 导读

各位……我超激动，因为我终于做了一项在我技术愿望清单上的事。上周，我开始把 [OpenTelemetry Demo App](https://opentelemetry.io/docs/demo/) 的 [Helm Charts](https://github.com/open-telemetry/opentelemetry-helm-charts/tree/146b47dd310628c8a8d0b0a19ff1e813560b2599/charts/opentelemetry-demo?from_branch=main) 翻译成 [HashiCorp](https://hashicorp.com) [Nomad][] 的 job spec。今天我将谈谈如何用我最爱的 Hashi-in-a-box 工具 [HashiQube](https://rubiksqube.com/#/) 在 Nomad 上运行 OpenTelemetry Demo App。（全文分 4 个小节展开。）

---

走起！

![Aerial view of Toronto, Canada at night](toronto-cityscape.jpg 'Aerial view of Toronto, Canada at night')

## 部署

> 💡 **译注**：把 OTel Demo 从 Kubernetes 搬到 Nomad，真正要验证的是「OTel 的部署契约依赖了平台哪些能力」：K8s 自带 Service/DNS/ConfigMap/Ingress 一整套，而 Nomad 只有调度和分配，网络与服务发现要另外用 Consul。所以这个 demo 的价值不在「跑起来」，而在于把那些平时被平台隐藏的胶水层显式写出来——这正是 vendor-neutral 的试金石。

### 前提假设

继续之前，我假设你对以下内容有基本了解：

- **[Nomad][]**。若不了解，可看我写的 [Nomad 入门帖](https://storiesfromtheherd.com/just-in-time-nomad-80f57cd403ca)。[Daniela Baron](https://danielabaron.me) 的[这篇博文](https://danielabaron.me/blog/nomad-tips-and-tricks/)也很棒。
- **[可观测性](https://opentelemetry.io/docs/concepts/observability-primer/#what-is-observability)**（o11y）和 **[OpenTelemetry](https://opentelemetry.io/docs/what-is-opentelemetry/)**（OTel）。若不了解，请看 [Observability primer](https://opentelemetry.io/docs/concepts/observability-primer/)。

### 前置条件

要运行本教程示例，你需要：

- [Docker](https://www.docker.com)（撰写时版本为 20.10.21）
- [Vagrant](https://vagrantup.com)（撰写时版本为 2.3.1）

### 教程仓库

下面是今天教程要用的仓库：

- 我修改过的 [HashiQube 仓库](https://github.com/avillela/hashiqube)（[servian/hashiqube](https://github.com/servian/hashiqube) 的 fork）。如好奇，可看[我对 hashiqube 所做的修改](https://github.com/avillela/hashiqube/commits)。
- 我的 [Nomad Conversions](https://github.com/avillela/nomad-conversions) 仓库

### HashiQube 设置

开始前友情提醒：HashiQube 默认在 Docker 上运行 [Nomad][]、[Vault](https://www.vaultproject.io) 和 [Consul](https://consul.io)。此外，我们将向 Nomad 部署 21 个 job spec。这意味着我们需要相当多的 CPU 和 RAM，请确保在 Docker Desktop 中分配了足够资源。供参考，我使用 M1 MacBook Pro，8 核、32GB RAM。我的 Docker Desktop 资源设置如下：

- **CPU：** 3
- **内存：** 9.5GB
- **Swap：** 3GB

如需直观参考，这是我的 Docker Preferences Resources 设置截图：

![Screen capture of Docker Desktop resources preferences](docker-desktop-resources-config.png 'Screen capture of Docker Desktop resources preferences')

更多请查阅 Docker 文档中关于 [Mac](https://docs.docker.com/desktop/settings/mac/)、[Windows](https://docs.docker.com/desktop/settings/windows/) 和 [Linux](https://docs.docker.com/desktop/settings/linux/) 资源设置的说明。

#### 1- 更新 /etc/hosts

我们使用 [Traefik](https://traefik.io) 负载均衡器暴露服务，并以 localhost 的子域名访问。为确保能访问 Traefik 暴露的服务（以及 Traefik dashboard 本身），你需要在宿主机上的 `/etc/hosts` 中添加以下条目：

```properties
127.0.0.1   traefik.localhost
127.0.0.1   otel-demo.localhost
```

#### 2- 用 HashiQube 配置本地 Hashi 环境

按照详细的[快速入门说明](https://github.com/avillela/hashiqube#quickstart)启动 HashiQube。

> **注意：** 若遇卡壳，务必查看 [Gotchas](https://github.com/avillela/hashiqube#gotchas) 章节。

一旦一切启动运行（顺带说一句会耗时数分钟），你会在启动序列末尾看到以下内容，表示一切就绪：

![Screen capture of the tail-end of the HashiQube startup sequence, displaying the URLs for Nomad, Nomad Documentation, Traefik, and Traefik documentation](hashiqube-startup-sequence.png 'Screen capture of the tail-end of the HashiQube startup sequence')

现在可通过以下 URL 访问各应用：

- **Vault：** <http://localhost:8200>
- **Nomad：** <http://localhost:4646>
- **Consul：** <http://localhost:8500>
- **Traefik：** <http://traefik.localhost>

别忘了下载安装 [Nomad CLI](https://developer.hashicorp.com/nomad/downloads) 和 [Vault CLI](https://developer.hashicorp.com/vault/downloads)。

如需 SSH 进入 HashiQube，在宿主机打开新终端窗口运行：

```shell
vagrant ssh
```

#### 3- 部署 OTel Demo App

终于可以部署 OTel Demo App 了！

首先克隆仓库并进入工作目录：

```shell
git clone https://github.com/avillela/nomad-conversions.git
cd nomad-conversions
```

接下来，在 Nomad 中启用 [Memory Oversubscription](https://developer.hashicorp.com/nomad/docs/commands/operator/scheduler/set-config#memory-oversubscription)。这是一次性设置。

```shell
nomad operator scheduler set-config -memory-oversubscription true
```

Memory Oversubscription 允许 Nomad 使用超过 job 分配额的内存。例如，考虑 `resources` stanza 中的以下设置：

```hcl
resources {
   cpu    = 55
   memory = 1024
   memory_max = 2048
}
```

我们为 job 分配了 55Mz 处理能力（`cpu`）和 1024MB RAM（`memory`）。在此情况下，当 Memory Oversubscription 启用且 job 需要超过分配的 1024MB 时，Nomad 会为该 job 最多分配 2048MB RAM（`memory_max`）。注意，若未启用 Memory Oversubscription，Nomad 会忽略 `memory_max`。

接下来部署服务：

```shell
nomad job run -detach otel-demo-app/jobspec/traefik.nomad
nomad job run -detach otel-demo-app/jobspec/redis.nomad
nomad job run -detach otel-demo-app/jobspec/ffspostgres.nomad
nomad job run -detach otel-demo-app/jobspec/otel-collector.nomad
nomad job run -detach otel-demo-app/jobspec/adservice.nomad
nomad job run -detach otel-demo-app/jobspec/cartservice.nomad
nomad job run -detach otel-demo-app/jobspec/currencyservice.nomad
nomad job run -detach otel-demo-app/jobspec/emailservice.nomad
nomad job run -detach otel-demo-app/jobspec/featureflagservice.nomad
nomad job run -detach otel-demo-app/jobspec/paymentservice.nomad
nomad job run -detach otel-demo-app/jobspec/productcatalogservice.nomad
nomad job run -detach otel-demo-app/jobspec/quoteservice.nomad
nomad job run -detach otel-demo-app/jobspec/shippingservice.nomad
nomad job run -detach otel-demo-app/jobspec/checkoutservice.nomad
nomad job run -detach otel-demo-app/jobspec/recommendationservice.nomad
nomad job run -detach otel-demo-app/jobspec/frontend.nomad
nomad job run -detach otel-demo-app/jobspec/loadgenerator.nomad
nomad job run -detach otel-demo-app/jobspec/frontendproxy.nomad
nomad job run -detach otel-demo-app/jobspec/grafana.nomad
nomad job run -detach otel-demo-app/jobspec/jaeger.nomad
nomad job run -detach otel-demo-app/jobspec/prometheus.nomad
```

由于我们以[detached 模式](https://developer.hashicorp.com/nomad/docs/commands/job/run#detach)运行 job，Nomad 不会等当前 job 成功部署后再启动下一个。这意味着你的输出会类似这样：

```yaml
Job registration successful
Evaluation ID: d3eaa396-954e-241f-148d-6720c35f34bf
Job registration successful
Evaluation ID: 6bba875d-f415-36b7-bfeb-2ca4b9982acb
Job registration successful
Evaluation ID: 16dc8ef8-5e26-68f4-89b6-3d96b348775b
Job registration successful
Evaluation ID: 34de0532-a3b5-8691-bf18-51c0cc030573
Job registration successful
Evaluation ID: 7310e6a2-9945-710b-1505-c01bd58ccd35
...
```

提醒，`Evaluation ID` 在你的机器上会不同。

#### 4- 在 Nomad 中查看！

部署进行时，可前往 <http://localhost:4646> 的 Nomad UI 查看进展：

![Screen capture of jobs view in Nomad. Some jobs have started, and others are still starting up.](nomad-jobs-startup.png 'Screen capture of jobs view in Nomad. Some jobs have started, and others are still starting up.')

所有服务完全启动需要一些时间（有时长达 10 分钟），因为 Nomad 需要下载镜像并初始化服务，请耐心等待！由于某些服务依赖其他服务才能运行，你可能会看到一些服务处于悬空状态，或上下波动一段时间，如上图所示。不要慌！一切都会好的！

当所有 job 启动运行后，你会看到一切都变绿，像这样：

![Screen capture of jobs view in Nomad, with all jobs started](nomad-started.png 'Screen capture of jobs view in Nomad, with all jobs started')

你也可以到 <http://localhost:8500> 的 Consul 查看服务健康度：

![Screen capture of Consul service health. All services healthy.](consul-service-health.png 'Screen capture of Consul service health. All services healthy.')

默认情况下，不健康的服务显示在顶部并带红色 "x"。由于上图中没有任何恼人的红色 "x"，我们知道服务状态良好！

#### 5- 访问 OTel Demo App

OTel Demo App 使用 [Envoy](https://www.envoyproxy.io) 暴露多个前端服务：web 商店、[Jaeger](https://www.jaegertracing.io/)、[Grafana](https://grafana.com/)、Load Generator 和 Feature Flag。这些均由 [frontendproxy](https://github.com/avillela/nomad-conversions/blob/1d160b0b63ceb5f7cddda795fa54cdcf067c47d5/otel-demo-app/jobspec/frontendproxy.nomad?from_branch=main) 服务管理。Traefik 通过 `otel-demo.localhost` 地址提供 [frontendproxy](https://github.com/avillela/nomad-conversions/blob/1d160b0b63ceb5f7cddda795fa54cdcf067c47d5/otel-demo-app/jobspec/frontendproxy.nomad?from_branch=main) 服务。

这通过 [frontendproxy.nomad](https://github.com/avillela/nomad-conversions/blob/cefe9b9b12d84fb47be8aa5fc67b1b221b7b599b/otel-demo-app/jobspec/frontendproxy.nomad#L19-L24) 的 `service` stanza 中如下代码片段配置：

```hcl
tags = [        "traefik.http.routers.frontendproxy.rule=Host(`otel-demo.localhost`)",
    "traefik.http.routers.frontendproxy.entrypoints=web",
    "traefik.http.routers.frontendproxy.tls=false",
    "traefik.enable=true",
]
```

注意 `Host` 设为 `otel-demo.localhost`。

各服务通过以下 URL 访问。

**Web 商店：** <http://otel-demo.localhost/>

![Screen capture of the Demo App Web Store UI](otel-demo-app-ui.jpg 'Screen capture of the Demo App Web Store UI')

尽情探索琳琅满目的望远镜与配件，买上几件吧。😉🔭

**Jaeger UI：** <http://otel-demo.localhost/jaeger/ui/>

![Screen capture of the Jaeger UI](jaeger.png 'Screen capture of the Jaeger UI')

上面的截图中，我们可以看到来自 [checkoutservice](https://github.com/avillela/nomad-conversions/blob/f546f9079a97fcbdfc814b82dbe6eec8a5005d7d/otel-demo-app/jobspec/checkoutservice.nomad?from_branch=main) 的一条示例 Trace。

**Grafana：** <http://otel-demo.localhost/grafana/>

![Screen capture of one of the OpenTelemetry dashboard on Grafana](grafana-1.png 'Screen capture of one of the OpenTelemetry dashboard on Grafana')

![Screen capture of the recommendationservice metrics dashboard on Grafana](grafana-2.png 'Screen capture of the recommendationservice metrics dashboard on Grafana')

Demo App 自带两个 Grafana dashboard，展示用 OpenTelemetry 发射的 Metrics。

**Feature Flags UI：** <http://otel-demo.localhost/feature/>

![Screen capture of featureflagservice UI](featureflag.png 'Screen capture of featureflagservice UI')

**Load Generator UI：** <http://otel-demo.localhost/loadgen/>

![Screen capture of loadgenerator UI](loadgen.png 'Screen capture of loadgenerator UI')

## 踩坑

虽然我认为已基本理顺在 Nomad 上运行 OTel Demo App 的诸多问题，但部署服务时还是遇到了一些小波折。

### 服务有时无法连接到 Collector

尽管所有服务看起来都正常启动，某些情况下部分服务似乎无法连接到 OTel Collector。我还没完全搞清楚原因，目前我只是重启 [otel-collector.nomad](https://github.com/avillela/nomad-conversions/blob/ed12ec3d4092a7816aadd2d761a98f9ef51dfb74/otel-demo-app/jobspec/otel-collector.nomad?from_branch=main)。如果 Webapp UI 看起来有点怪（比如缺商品或货币），我也会重启 [frontend.nomad](https://github.com/avillela/nomad-conversions/blob/add469c5ad127cfb0956fd3da49c8a65160e1281/otel-demo-app/jobspec/frontend.nomad?from_branch=main)。判断服务是否未向 Collector 发送遥测的好指标是看 Jaeger 中显示的服务数量，应看到 14 个服务，包括 `jaeger-query`。

![Screen capture of Jaeger service list drop-down](jaeger-service-list.png 'Screen capture of Jaeger service list drop-down')

### 宿主机内存不足

是的……尽管我的机器配置强劲，宿主机有时也会内存不足。我在 Chrome 和 Safari 开了一堆标签页，这大概无济于事。而且说实话：HashiQube + Nomad 中 21 个 job 确实挺吃内存。我对 HashiQube 和 Docker 的内存设置做了些调整以尽量减少内存问题，但万一内存怪兽找上你，我建议关闭浏览器和其他应用，再重新打开以释放一些内存。如果你也遇到，请告诉我！

## 进行中的工作

请记住这个项目仍在进行中。如果你有任何改进建议，或想就 Nomad jobspec 进一步合作，请[联系我](https://www.linkedin.com/in/adrianavillela/)！

## 最后的感想

好了，各位，就是这样！你现在有了一个把 [OpenTelemetry Demo App](https://opentelemetry.io/docs/demo/kubernetes-deployment/)（一个运行 OpenTelemetry 的多微服务应用）部署到 HashiCorp Nomad 的示例。主要亮点：

- 我们用 [HashiQube](https://github.com/avillela/hashiqube) 通过 Nomad 在 Docker 中搭建了本地 HashiCorp 环境，从而能用 [Traefik](https://traefik.io) 作为负载均衡器在 Nomad 上运行 OTel Demo App。
- 我们通过访问 [frontendproxy](https://github.com/avillela/nomad-conversions/blob/cefe9b9b12d84fb47be8aa5fc67b1b221b7b599b/otel-demo-app/jobspec/frontendproxy.nomad) 暴露的以下服务，看到了 OTel Demo App 的实际运行：[Web 商店](http://otel-demo.localhost/)、[Grafana](http://otel-demo.localhost/grafana/)、[Jaeger](http://otel-demo.localhost/jaeger/ui)、[Feature Flags UI](http://otel-demo.localhost/feature/) 和 [Load Generator UI](http://otel-demo.localhost/loadgen/)。

收尾前，我要向 HashiCorp 的 [Luiz Aoqui](https://www.linkedin.com/in/luizaoqui/) 致以巨大感谢，他帮我调整了 Nomad jobspec；也要感谢 [Riaan Nolan](https://www.linkedin.com/in/riaannolan/) 对 HashiQube 的持续工作。（顺带一提，[Luiz][] 和 [Riaan][] 都是我 [On-Call Me Maybe 播客] 的嘉宾！）

最后，送你一张 Phoebe 这只小老鼠从粉色篮子里探出头的照片。是不是超可爱？🥰

![Light brown and white rat peering out of a pink wicker basket](phoebe-basket.jpg 'Phoebe the rat peers out of a pink wicker basket')

Peace, love, and code. 🦄 🌈 💫

---

对 Nomad 上的 OTel Demo App 有疑问？欢迎通过 [Mastodon](https://hachyderm.io/@adrianamvillela) 或 [LinkedIn](https://www.linkedin.com/in/adrianavillela) 联系。

---

OpenTelemetry 社区始终欢迎贡献！[加入我们](https://opentelemetry.io/community/#special-interest-groups)！如果你用 Mastodon，请关注 [OpenTelemetry on Mastodon](https://fosstodon.org/@opentelemetry)。

[Luiz]:
  https://open.spotify.com/episode/7ww8y3fy49MgEbcyFGvsNV?si=BMvp8u-dRgyPEkTkYxfDAA
[nomad]: https://www.nomadproject.io
[On-Call Me Maybe Podcast]: https://open.spotify.com/show/4ZI6pQwChwm4sVULdtHFMe
[Riaan]:
  https://open.spotify.com/episode/5YrBEsXoJV3UjrHRrLRqBP?si=BpWISRD0SLytJF-vJ02sSA

---

## 总结

**关键结论**

- Demo App 是一个天文商店电商应用，展示如何使用 OpenTelemetry 对多语言分布式系统进行插桩
- 多工作负载支持：容器、虚拟机、独立二进制程序
- Nomad 是 HashiCorp 的容器编排和调度平台，是 Kubernetes 的轻量级替代方案

**行文脉络**

- 部署
- 踩坑
- 进行中的工作
- 最后的感想

*（本段由正文结构与核心要点自动整理。）*
