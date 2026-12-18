# Loki 迈向 GA 之路：Docker 日志驱动插件与 systemd 支持

> 原文标题：Loki’s Path to GA: Docker Logging Driver Plugin & Support for Systemd
> 原文链接：https://grafana.com/blog/lokis-path-to-ga-docker-logging-driver-plugin-support-for-systemd/
> 发布日期：2019-07-16

---

## 核心要点

- 这篇文章介绍两条把日志送进 Loki 的新路径：Docker 日志驱动插件（容器侧推送）和 promtail 的 systemd journal 支持（主机侧抓取）。
- Docker driver 装在 Docker daemon 上，容器一启动就直接把日志发给 Loki，**不落文件**，也不需要像 promtail 那样写配置文件。
- 因为身处 Docker 内部，插件能围绕容器名和 stack 自动做服务发现，从而拿到「按应用过滤」这类检索必需的基本标签。
- 官方把它定位成 AWS ECS 上最省事的接入方式：原本用 Splunk 的用户切换过来可以做到无感。
- systemd 支持则是反向的——用 promtail 把 journal 日志拉进 Loki，覆盖那些不以纯文本文件写日志的遗留软件，由另一位团队成员 Robert Fratto 实现。
- 发表时 Loki 在 GitHub 上有近 6,500 星，GA 在即。

## 导读

2019 年年中，Loki 处在从 KubeCon 首秀走向 GA 的最后一段路上，缺的不是想法而是「能接多少种日志源」。这篇官方短文集中交代了两块补丁：给纯 Docker（不来 Kubernetes 那套）的用户一个装一次就完事的日志驱动，给跑 systemd 服务的老系统一条 promtail 能读 journal 的路。读完你会知道这两条路径各解决谁的痛点、动手要怎么配，以及它们背后的共同判断——日志系统的采纳率取决于接入成本，不取决于查询能力。

---

Loki 于去年 12 月在 KubeCon 北美站发布，它是一个[受 Prometheus 启发的服务](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/)，针对存储、搜索与聚合做优化，同时让日志能在 Grafana 里被原生地轻松探索。Loki 被设计成[既可作为微服务、也可作为单体运行](https://grafana.com/blog/2019/04/15/how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths/)，并且[能把日志与指标关联起来](https://grafana.com/blog/2019/05/06/how-loki-correlates-metrics-and-logs--and-saves-you-money/)，从而帮用户省钱。

不到一年，Loki 在 GitHub 上已有近 6,500 颗星，如今正[快速逼近 GA](https://grafana.com/blog/2019/05/23/grafana-labs-at-kubecon-lokis-march-toward-ga/)。在 Grafana Labs，我们一直在努力开发让这一切成为可能的关键特性。接下来几周，我们会陆续介绍其中一些。本文聚焦于：

- [Docker 日志驱动插件](#docker-logging-driver-plugin)
- [对 systemd 的支持](#support-for-systemd)

两者的作用都是扩展用户把日志拉进 Loki 的来源。

![两条路径的方向相反：Docker driver 由容器侧主动推给 Loki，systemd 支持则由 promtail 从主机的 journal 里拉出来，共同点是都把「日志怎么进来」这件事从用户的待办清单上划掉。](/images/posts/grafana/224-lokis-path-to-ga-docker-logging-driver-plugin-support-for-systemd/01-compare.svg)

## Docker 日志驱动插件

### 面向非 Kubernetes 负载

为了把日志发送到 Loki，我们做了 promtail，它还允许你给日志附加标签与信息。当你的负载跑在 Kubernetes 上时，promtail 的日志 tailing 开箱即用——但并非所有人都在用 Kubernetes。

出于各种原因，有些人更愿意只用裸的 Docker。问题在于：不跑在 Kubernetes 上，你就拿不到 promtail 带来的那些好处。在此之前，你既得不到服务发现，也拿不到那些「按应用过滤」所需的标签（而这是搜索日志的基本要求），所以我们为 Loki 做了这个 Docker driver。

### 易用性

Loki 的 Docker driver 是一个插件，你可以把它装到服务器上的 Docker daemon 里。你可以告诉它：运行某个应用时应当使用这个日志驱动。一旦容器启动，日志不会被保存到文件，而是直接发送给 Loki。

由于我们身处 Docker 内部，就能围绕容器名以及它所属的 stack 做服务发现。这让使用 Loki 简单得多，因为你不需要再做任何别的配置——在 daemon 上做一次，之后就随时可用。与 promtail 不同，Docker driver 不需要你配置任何文件。

我们加这个特性，是为了确保无论用户用什么，都能轻松上手。举例来说，Docker driver 是在 ECS 上发送日志最省事的方式。目前正在 ECS 上用 Splunk 的人，切换到 Loki 和我们的日志驱动，体验会是无缝的。

关于 Docker 日志驱动的更多内容，请读[文档](https://github.com/grafana/loki/tree/master/cmd/docker-driver)。

### 配置该驱动

你可以注册一个[免费的 Loki 试用](https://grafana.com/loki#get)来试试新的 Docker driver。

首先需要在宿主机上安装 Docker driver：

```
docker plugin install  grafana/loki-docker-driver:latest --alias loki --grant-all-permissions
```

然后用 Docker 的 log-driver 参数启动容器即可，如下所示：

```
docker run --log-driver=loki \
    --log-opt loki-url="https://<user_id>:@logs-us-west1.grafana.net/api/prom/push" \
    --log-opt loki-retries=5 \
    --log-opt loki-batch-size=400 \
    grafana/grafana
```

这条命令会让 Grafana 容器以 Loki driver 启动，日志发往 `logs-us-west1.grafana.net`（这是我们 [Grafana Cloud](https://grafana.com/cloud) Hosted Logs 的演示端点），批量大小为 400 条，失败时最多重试 5 次。

你可以在 Grafana Cloud 账号的 Hosted Logs Demo 区域找到自己的 `user_id` 和 `password`。

更多配置项请参考 Docker driver 的[文档](https://github.com/grafana/loki/tree/master/cmd/docker-driver)。

> 💡 **译注**：这个 driver 之所以省事，关键在于它把「收集」挪进了 Docker 自身：日志驱动的调用发生在容器写 stdout/stderr 的那一刻，容器的输出不会先落到宿主机的 JSON 文件里再被采集，所以既没有额外磁盘 IO，也没有「文件轮转把日志吃掉」的经典丢日志问题。代价是耦合——driver 配置在 daemon 或容器层面，日志的去向不再由一份集中式配置决定，一旦 Loki 端点不可达，重试与批量策略就只能靠 `loki-retries`、`loki-batch-size` 这类参数兜住。

## 对 systemd 的支持

Docker driver 让日志能从容器推入 Loki，而 systemd 特性方向相反：它用 promtail 把系统上所有 systemd journal 日志拉进 Loki。但两者都让 Loki 能从更多来源获取日志。特别是这项新功能——由另一位 Grafana Labs 成员 [Robert Fratto](https://github.com/rfratto) 实现——帮助用户从遗留负载里取日志，而几乎每家公司都有这类负载。

如果你想要的日志来自并不跑在 Docker 和 Kubernetes 里、而是作为 systemd 服务运行或显式写进 systemd journal 的软件，那它就非常有用。在此之前 promtail 只能读纯文本文件，而并不是所有软件都那样记日志。

下面是在 promtail 配置文件里启用 systemd 支持的示例：

```
server:
  http_listen_port: 9080
  grpc_listen_port: 0

positions:
  filename: /tmp/positions.yaml

clients:
  - url: http://localhost:3100/api/prom/push

scrape_configs:
  - job_name: journal
    journal:
      path: /var/log/journal
      labels:
        job: systemd-journal
    relabel_configs:
      - source_labels: ['__journal__systemd_unit']
        target_label: 'unit'
```

你可以在这份[文档](https://grafana.com/docs/loki/latest/clients/promtail/configuration#example-journal-config)里读到关于该特性的更多内容。

在后续博客中，我们还会介绍 Loki 的其他特性，包括 [loki-canary](https://grafana.com/blog/2019/07/18/lokis-path-to-ga-loki-canary-early-detection-for-missing-logs/)、[pipeline stage](https://grafana.com/blog/2019/07/25/lokis-path-to-ga-adding-structure-to-unstructured-logs/) 以及查询优化。记得回来看更多[关于 Loki 的内容](https://grafana.com/categories/loki/)。

## 总结

- 两条路径解决的是两类用户：纯 Docker 用户（尤其 ECS）用 driver 一步接入，跑传统 systemd 服务的用户靠 promtail 读 journal。
- Docker driver 的价值不在「能发日志」，而在免配置加自动服务发现——容器名和 stack 直接变成可过滤的标签。
- systemd 支持补的是 promtail 的历史短板：它过去只能读纯文本文件，而不少软件只往 journal 写。
- 配置上要留意 `positions` 文件与 `relabel_configs`：前者记录读到哪一行（重启不重复、不丢），后者决定 journal 字段怎么变成可查询的标签。
- 别把 Docker driver 当成 promtail 的替代品：前者只覆盖容器 stdout/stderr，主机侧文件日志、journal 仍然要靠 promtail。
