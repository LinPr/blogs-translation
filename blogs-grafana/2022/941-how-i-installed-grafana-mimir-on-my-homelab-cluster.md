# 我是如何在自己的 homelab 集群上安装 Grafana Mimir 的

> 原文标题：How I installed Grafana Mimir on my homelab cluster
> 原文链接：https://grafana.com/blog/how-i-installed-grafana-mimir-on-my-homelab-cluster/
> 发布日期：2022-06-08

---

## 核心要点

- 作者用 4 台 Beelink 迷你主机（每台约等于 Raspberry Pi 4、8GB 内存）搭了一个 k3s 集群，代号「beehive」，填补了「本地 Docker/k3d 太假、云上集群不敢乱动」之间的空白。
- 集群用 Ansible 安装，额外组件是 kube-vip（给控制平面一个可负载均衡的虚拟 IP）与 MetalLB（给 LoadBalancer 类型的 Service 分配 IP 池）。
- Prometheus 用 `kube-prometheus-stack` Helm chart 部署，只需改动 remote write 配置；该 chart 自带 exporter、仪表盘和一个 Grafana Pod，后续 Mimir 与个人仪表盘都复用了这个 Pod。
- Mimir 用 `mimir-distributed` chart 安装，需要定制三处：ServiceMonitor 的 `release: kube-prometheus-stack` 标签、三段对象存储（alertmanager / blocks / ruler）、以及特性与组件副本数。
- 对象存储指向自建 TrueNAS 的 S3，三个 bucket 分别叫 `mimir-alert`、`mimir-ruler`、`mimir-tsdb`；作者删掉了 chart 里的 Go 模板，直接写死 endpoint 与凭据。
- 每节点只有 8GB 内存，开启 memcached 后节点明显吃力，低负载场景完全不需要；组件副本数则直接沿用 chart 默认值，对这个规模属于杀鸡用牛刀。

## 导读

这是一篇踩坑型实践记录：一位刚入职 Grafana、此前只用过私有云和本地机房的工程师，为了真正练熟 Kubernetes，自建了一个 4 节点 homelab 集群，并在上面完整跑通了 Prometheus + Grafana Mimir 的指标链路。文章按「硬件 → k3s → Prometheus → Mimir → 验证」的顺序走了一遍，重点在那些 chart 默认值必须改的地方。如果你也想用一台小集群理解 Mimir 的写入路径和对象存储布局，这篇的配置片段可以直接照抄。

---

今年 1 月入职 Grafana 时，我习惯了私有云和本地机房环境，所以作为 Grafana Mimir 客户团队的高级软件工程师，这里几乎一切都是新的：Golang、Docker、Kubernetes、gRPC、公有云服务等等。

[Kubernetes](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 尤其有挑战性。在 [Grafana Mimir](https://github.com/grafana/mimir) 和 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=blog&plcmt=body-txt) 相关工作中，我体验到的 k8s 是两种极端。做本地开发时，我把所有东西跑在 Docker 或 k3d 里，想怎么破坏、怎么调试都行——这对写代码很好，但我体会不到操作一个「真实」集群的感觉。

另一个极端是云上集群，它们非常真实、性能也相当好。但目标是不破坏 SLO，所以我与这些集群的交互方式，基本是小心翼翼地按计划滚动发布新版本和变更。

我需要的是一条中间路线，用来加速提升 Kubernetes 能力：一个物理多节点集群，规模不大但不至于太玩具，可以反复把东西弄坏。

于是有了我的 homelab 集群，也就是「beehive」。

## Homelab 配置

这就是「beehive」。

它之所以叫这个名字，是因为用的是 Beelink 迷你主机，以及我儿子帮我搭的自制乐高机架。我觉得蜂巢也是描述 Kubernetes 集群的恰当比喻：一片繁忙景象，每只工蜂（微服务）各司其职，每个蜂房格子（Pod）都独享它需要的资源，而整体被隐式地编排着，效率极高。

## 硬件配置

我原本打算搭一个基于树莓派的集群；但眼下树莓派几乎买不到，除非你愿意出远高于零售价的价格。于是我买了 4 台 Beelink 迷你主机当 Kubernetes 节点。每台大致相当于一台 Raspberry Pi 4。

我不熟悉 Beelink 这个牌子，所以特地把它与广为人知的 Raspberry Pi 4B 做了规格对比。最终我很庆幸选择了 Beelink 主机，原因如下：

1. 它的价格虽然高于 8GB Raspberry Pi 4B 的零售价，但与当前这种供应紧张的市场里树莓派分销商的价格相当，甚至更低。
2. 我对 CPU 性能很满意。开启 turbo 后，Beelink 的主频高出 53%；同样重要的是，它有更大的 L1、L2 缓存，而这些缓存的命中性能对微服务的整体 CPU 表现至关重要。
3. 与上一点相关，采用 x86\_64 微架构意味着工作负载可以通过 SSE、AVX 等利用向量化指令。我们使用的很多软件都是针对 x86\_64 CPU 的 SIMD 优化编译的。现代 ARM CPU 有名为 Neon 的 SIMD 单元，但代码必须专门针对它编译。像 crc32 这样的操作在 RPC 和存储类工作负载中无处不在，向量化指令能大幅加速它们。
4. Beelink 自带 SSD，少买一样东西。
5. Beelink 自带机箱、风扇等，我唯一需要动手做的就是那个乐高「机架」。

homelab 基础设施的另一块关键拼图，是我去年自建的 TrueNAS 服务器。除了 70TB 存储（可用 42TB），它为 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)提供 S3 存储、为 Kubernetes 卷提供 NFS 存储、跑了一个 Nexus 私有 Docker 镜像仓库，还运行着 Pi-Hole（DNS）和 Traefik（反向代理）的虚拟机。下面是 homelab 配置示意图：

![homelab 数据链路：4 台 Beelink 组成 k3s 集群（kube-vip + MetalLB），Prometheus 抓取指标后经 remote write 推给 Mimir，Mimir 把 TSDB 块写入 TrueNAS 提供的 S3。](/images/posts/grafana/941-how-i-installed-grafana-mimir-on-my-homelab-cluster/01-homelab-flow.svg)

## 安装 Kubernetes

作为完全的新手，我先加入了 Grafana Labs 内部的 #homelab Slack 群，向同事们提问。Ed Welch 给了我很多好建议——事实上，我起意搭 homelab 集群，就是因为开会时看到他背景里那台 5 节点树莓派集群。他建议我用 k3s 这个发行版，它是为资源受限节点优化的。

定了 k3s 之后，我看了大量 YouTube 视频。就像那句老话「量两次，切一次」，在 YouTube 教程这里变成了「看三遍，部署两遍」——因为第一次你肯定会搞错。有两个频道特别有帮助：

- [Techno Tim](https://www.youtube.com/c/TechnoTimLive) —— homelab 一切，k3s 搭建
- [TechWorld with Nana](https://www.youtube.com/c/TechWorldwithNana) —— k8s 一切

我给 Beelink 节点装了 Ubuntu Server，然后参照一份用 Ansible 安装 k3s 的教程，装出了一个完整配置的 k3s HA 集群，还带上了 kube-vip 和 MetalLB 这些额外好东西。

kube-vip 和 MetalLB 解决了我此前手工搭 k3s 时遇到的问题：一是缺少一个代表整个集群的单一 IP，用来在前端把请求负载均衡到控制平面；二是缺少一组可分配给 LoadBalancer 类型 Service 的 IP，使这些服务能从集群外部访问。

到这里我已经有一个能正常工作的集群了，于是尝试用 Helm chart 装了 MySQL 和 MongoDB。我甚至开始用那个 MySQL 部署，往里灌我早前用 OpenWeatherMap API 写的 Go 程序采集的天气和空气质量数据。

## 安装 Prometheus

我决定通过 Helm 安装 [Prometheus operator](https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack)。和装 k3s 一样，Prometheus 也花了几次尝试和重启，才弄成我想要的样子。我最终是按一份视频教程走完的。

我对 chart 默认值做的唯一改动就是配置 remote write，因为我知道接下来要装 Grafana Mimir。

用 **kube-prometheus-stack** 这个 Helm chart 部署 Prometheus 有两个好处：

1. 它预置了一批用于监控 Kubernetes 和节点的 exporter 与仪表盘，还自带一个已经把仪表盘都准备好的 Grafana Pod。我后来就用这个 Pod 承载 Mimir 仪表盘和我自己的仪表盘。
2. 通过 ServiceMonitor 配置，很容易追加 exporter 并让 Prometheus 抓取它们的指标。上面链接的那个视频还有一个「第二部分」，演示了如何为 MongoDB 做这件事。我跟完教程后，用同样的流程把 MySQL 指标加进了 Prometheus。Mimir 的 Helm chart 也是用 ServiceMonitor 把指标喂给 Prometheus 的。

operator 和额外的 exporter 都装好之后，我通过端口转发确认既能连上 Prometheus、也能连上 Grafana Pod，并跑了几条查询。最后，终于轮到 Grafana Mimir 了。

## 安装 Grafana Mimir

安装 [Mimir Helm chart](https://github.com/grafana/helm-charts/tree/main/charts/mimir-distributed) 只要两行：

```
❯ helm repo add grafana https://grafana.github.io/helm-charts

❯ helm install mimir grafana/mimir-distributed -f mimir.yaml
```

不过 values 文件里有一些[配置细节](https://grafana.com/docs/mimir/latest/operators-guide/deploying-grafana-mimir/?pg=blog&plcmt=body-txt)需要按你的集群覆写。在我这里是这几处：

- 给 Prometheus 用的 ServiceMonitor
- 对象存储
- 特性与组件副本数

### ServiceMonitor

先从 ServiceMonitor 说起，因为它最直接。下面是 values 文件里相关的部分。

```
serviceMonitor:
  enabled: true
  namespace: default
  namespaceSelector:
    matchNames:
      - default
  labels:
    release: kube-prometheus-stack
```

关键在于 `release: kube-prometheus-stack` 这个标签——正是它让 Prometheus operator 能发现该抓取哪些 exporter 服务。这部分可能因 Prometheus 的部署方式不同而略有差异。

装好之后，我在 Prometheus 界面里确认 Mimir 的指标正在被抓取。然后按照 [Grafana Mimir 文档](https://grafana.com/docs/mimir/latest/operators-guide/visualizing-metrics/installing-dashboards-and-alerts/?pg=blog&plcmt=body-txt)里的说明生成 Mimir 仪表盘。这个过程产出了一组 JSON 文件，我把它们导入到由 Prometheus operator 创建的那个 Grafana Pod 里。

### 对象存储

存储配置的修改方式是：把 values 文件 `mimir->config` 段落里那段完整的多行字符串复制出来，然后按需修改。有三部分需要配置，对应三个使用对象存储的组件：*alertmanager\_storage*、*blocks\_storage* 和 *ruler\_storage*。三个的改法一样，这里用较短的 ruler\_storage 段落来演示。

默认段落长这样：

```
{{- if .Values.minio.enabled }}
ruler_storage:
  backend: s3
  s3:
    endpoint: {{ .Release.Name }}-minio.{{ .Release.Namespace }}.svc:9000
    bucket_name: {{ include "mimir.minioBucketPrefix" . }}-ruler
    access_key_id: {{ .Values.minio.accessKey }}
    secret_access_key: {{ .Values.minio.secretKey }}
    insecure: true

{{- end }}
```

而为 TrueNAS 服务器上的 S3 bucket 定制之后，它变成了这样：

```
ruler_storage:
  backend: s3
  s3:
    endpoint: 192.168.4.200:29000
    bucket_name: mimir-ruler
    access_key_id: mimir
    secret_access_key: NOT_MY_ACTUAL_SECRET_KEY

    insecure: true
```

可以看到，我去掉了 Go 模板，改用我在 TrueNAS 服务器上配置的 endpoint、bucket 名和 S3 凭据。我建了三个独立的 bucket，分别叫 *mimir-alert*、*mimir-ruler* 和 *mimir-tsdb*。

装完 Helm chart 并等了一会儿之后，我就能从对象存储的 Web 界面看到数据开始出现在 bucket 里：

![Mimir 的对象存储要分三段配：alertmanager_storage、blocks_storage、ruler_storage 各有一段 s3 stanza，默认都指向 chart 内置的 minio，需要分别改成自己的 endpoint 与 bucket。](/images/posts/grafana/941-how-i-installed-grafana-mimir-on-my-homelab-cluster/02-object-storage.svg)

> 💡 **译注**：为什么必须改三处而不是一处？因为 Alertmanager 的状态、TSDB 的长期块、ruler 的规则与状态是三条独立的持久化路径，在 Mimir 里对应三组配置结构，各自可以落到不同的 bucket 甚至不同的存储后端。只改 `blocks_storage` 的话，告警静默历史和 recording rules 仍会写进 chart 自带的 minio——而 minio 默认是临时卷，Pod 重建就没了。

### 特性与组件副本数

我试过开启 memcached，也试过调整 ingester 的数量。前者的开关在 values 文件的 *memcached*、*memcached-queries* 和 *memcached-metadata* 三段里可以单独控制。最终我的节点对 memcached 相当不满——每节点只有 8GB 内存，实在没有余量。而且以我要施加的低负载水平，也确实不需要 memcached。

组件副本数对我而言基本是个谜，因为我此前只在笔记本上或企业级集群里用过 Mimir。Helm chart 仓库里有一些针对不同规模集群的现成模板。为简单起见，我沿用了默认值，到目前为止运行良好——虽然对我这个小集群来说有点过度配置了。

终于，Grafana Mimir 在 beehive 上跑起来了。

## 上手试试

看过 Mimir 的仪表盘、也看着对象存储开始被填满之后，我决定做一个总览状态仪表盘。这个仪表盘展示了整体硬件利用率、温度、组件副本数以及其他关于 Grafana Mimir 的基本信息。

除了让我一眼看到集群和 Mimir 的健康状况，把这个仪表盘放在一边、每 30 秒刷新一次，也顺便给 Mimir 制造了一些查询负载。（顺便说一句，忽略那个 active series 数字，我的查询写错了。）

写这篇文章时，我已经把旧配置拆掉，正在试验一套略有不同的 Prometheus + Grafana Mimir 组合。从内存使用情况能看出不均衡：beehive3 同时跑着 Prometheus operator 和一个 ingester，我不喜欢这样。这正是拥有这样一个 homelab 集群的好处——我可以想拆多少次就拆多少次、想重建多少次就重建多少次，而每次都能学到新东西。

## 写在最后

从零搭起一个 Kubernetes 集群并安装 Grafana Mimir，让我对我们[最新的开源产品](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=blog&plcmt=body-txt)及其价值有了更深的理解。从运维角度，它也给了我校准性能预期的一个基线——知道在这个集群规模下该期待什么样的表现。现在再看我们的云上集群，我对数据如何流经各个组件有了更多洞察，也对它们扩展得如此之好多了几分敬意。

最后，我玩得非常开心。

感谢所有耐心回答我无数问题的人，尤其是 Ed Welch、Patrick Oyarzun、Krajo Krajcsovits、Tyler Reid，以及我的经理 Matt Mendick。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、链路和仪表盘最简便的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)！*

## 总结

- **homelab 的价值在「中间规模」。** Docker/k3d 太轻、云集群不敢动，一个 4 节点物理集群刚好能承载真实的多副本拓扑，又能随便拆——这正是理解 Mimir 组件行为的最低成本方式。
- **chart 默认值几乎一定要改三处**：ServiceMonitor 的 `release` 标签（否则 Prometheus 发现不到目标）、三段对象存储（否则数据写进临时 minio）、组件副本数（按集群规模取舍）。
- **内存是最先撞到的墙。** 每节点 8GB 时 memcached 直接把节点压垮，而 Mimir 的默认副本数在这个规模下纯属过度配置——小集群要先做减法。
- **`kube-prometheus-stack` 顺手解决了 Grafana。** 它自带的 Grafana Pod 已经装好了 Kubernetes 仪表盘，Mimir 的仪表盘 JSON 直接导进去即可，省掉一次单独部署。
- **remote write 是关键的那一处配置。** 装 Prometheus 时唯一需要动的就是它，因为下游 Mimir 的接收端必须提前想好。
- 一句话：先让链路通（k3s → Prometheus → Mimir → S3），再去调优副本数与缓存。
