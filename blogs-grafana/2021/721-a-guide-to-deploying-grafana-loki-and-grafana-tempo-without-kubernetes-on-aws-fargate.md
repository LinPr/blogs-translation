# 在 AWS Fargate 上部署 Grafana Loki 与 Grafana Tempo：不用 Kubernetes 的实践指南

> 原文标题：A guide to deploying Grafana Loki and Grafana Tempo without Kubernetes on AWS Fargate
> 原文链接：https://grafana.com/blog/a-guide-to-deploying-grafana-loki-and-grafana-tempo-without-kubernetes-on-aws-fargate/
> 发布日期：2021-08-12
> 原文作者：Zach Swanson

---

## 核心要点

- Loki 与 Tempo 都继承自 Cortex 的核心模块：写入走 distributor → ingester → 存储后端，读取走 query-frontend → querier，每个环节都能独立伸缩。
- Fargate 上没有 ConfigMap、没有 EFS，配置靠「Grafana 官方镜像 + Gomplate 渲染 Go 模板」解决，配置值来自 AWS Parameter Store。
- 服务发现用 AWS ECS Service Discovery（CloudMap）给 memberlist 提供 Route53 A/SRV 记录，替代 Kubernetes 的 headless Service。
- Fargate 1.4.0 把容器网卡挪到了 `eth1`，不显式配置 `interface_names` 就会出现「memberlist 里成员都在、彼此却完全不通」。
- ALB 按 path 分流：`/loki/api/v1/query*` 转发到 query-frontend，`/loki/api/v1/tail` 转发到 querier（WebSocket）。
- 无持久盘的 ingester 必须靠 trap SIGTERM + `stop_timeout`（上限 120 秒）+ `/ingester/flush_shutdown` 端点把未刷盘的 chunk 写进 S3，否则重启即丢数据。

## 导读

这篇是 Seniorlink 的实战记录，回答的是「团队还用着 EC2、暂时不上 Kubernetes，能不能把 Loki 和 Tempo 跑在 AWS Fargate 上」。答案是能，但要自己补上 Kubernetes 帮你做掉的那几件事：配置注入、服务发现、入口分流、以及最危险的优雅关停。作者把每个坑都落在了具体的 Terraform 片段和 Loki 配置项上，包括 Fargate 1.4.0 的 `eth1` 网卡陷阱和 ingester 未刷盘 chunk 的丢失风险。读完你能照着搭出一套纯 Fargate 的日志与链路后端，并知道哪几个参数不填就会在生产上出事。

---

在 Seniorlink，我们提供服务和技术的支持，帮助家庭照护他们在家中的亲人。过去两年我们把项目扩展到全美，因此观察应用系统的需求也随之增长。

从 [Grafana Loki](https://grafana.com/oss/loki/?pg=a-guide-to-deploying-grafana-loki-and-grafana-tempo-without-kubernetes-on-aws-fargate&plcmt=in-text) 和 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=a-guide-to-deploying-grafana-loki-and-grafana-tempo-without-kubernetes-on-aws-fargate&plcmt=in-text) 发布起，我们就一直在密切关注它们的发展；我们计划用 Loki 替换掉一套昂贵又难维护的 Graylog（Elasticsearch）集群，并引入基于 Tempo 的分布式链路追踪来提升服务可观测性。

Loki 和 Tempo 都从 Cortex 继承了核心模块，架构模式也很相似。数据经 distributor 和 ingester 写入存储后端，读取则经 query frontend 和 query worker。系统里的每个环节都可以独立伸缩。理解这套系统架构以及写入、读取两条路径的流向，对你实施 AWS Fargate 部署会有极大帮助。

![纯 Fargate 部署的组件关系：ALB 按路径把写入与查询分流到不同 target group，CloudMap 为 memberlist 提供可解析的地址，ingester 把 chunk 刷进 S3 —— 这也是「没有持久盘时必须优雅关停」的根源。](/images/posts/grafana/721-a-guide-to-deploying-grafana-loki-and-grafana-tempo-without-kubernetes-on-aws-fargate/01-topology.svg)

我们的应用目前仍主要部署在 EC2 上。无论规模还是复杂度，都还没到适合上 Kubernetes 的程度，但我们希望 Loki/Tempo 的部署尽可能「无状态、可随时重建」。最终我们为两套系统都选择了纯 AWS ECS Fargate 部署。Fargate 是 AWS 的 serverless 容器编排方案，能让我们跑容器负载而不用操心宿主机管理。

不过 Grafana Labs 团队主要是面向 Kubernetes 部署来开发的，所以这篇文章会讲一讲在 AWS Fargate 上部署 Loki 或 Tempo 时要克服哪些挑战。Fargate 没有现成的 Helm 或 Jsonnet 配置可以拉下来直接用；我们只能研究 Grafana Labs 团队的系统，再把它重新组织进自己的 AWS 基础设施。

## 任务配置

部署到 Fargate 的第一个挑战，是服务的配置。

Kubernetes 提供了很多往 Pod 里塞数据的办法（ConfigMap、Secret、InitContainer 等等），但在 Fargate 上，除非你依赖 EFS（NFS 挂载），存储都是临时的。

Fargate 的 Task Definition 接受环境变量和 secret，但其他一切东西都得打进镜像，或者运行时再拉。我们不想为了几个配置文件就用 EFS——又贵又笨重，也不想为了从 S3 拉配置而安装 AWS CLI。Loki/Tempo 的配置复杂到把每一项都写成 CLI 参数既繁琐又容易出错。我们的做法是以 Grafana 官方 Docker 镜像为基础层，配一份模板化的配置文件（用 Go template 语法），再加一个 [Gomplate](https://gomplate.ca/)——一个能用多种数据源渲染 Go 模板的小工具。

镜像随后发布到我们的 AWS 镜像仓库（AWS ECR）。Loki 和 Tempo 原生并不支持通过环境变量配置，但 Gomplate 让我们绕过了这个限制，使 Fargate Task 能方便地把 AWS 里的数据填进服务配置。

所有 Loki 与 Tempo 服务都可以共用同一份配置文件，只要用命令行参数或环境变量指定 `target` 微服务即可，所以你只需要维护一份配置。

```
chunk_store_config:
  chunk_cache_config:
    redis:
      endpoint: "{{ .Env.REDIS_ENDPOINT }}:6379"
      expiration: 6h
```

容器启动时，一个 entrypoint 脚本会运行 gomplate，用 AWS ParameterStore 里的值渲染出配置文件，然后启动 Loki 或 Tempo 作为容器的主进程。我们在镜像里加了 [tini](https://github.com/krallin/tini)，由它作为 PID 1 管理容器，并把 SIGTERM、SIGKILL 信号捕获后转发给应用。我们的 Loki 与 Tempo 镜像用的是同一套模式。

```
#!/bin/sh
/etc/loki/gomplate -f /etc/loki/loki.tmpl -o /etc/loki/loki-config.yml --chmod 640
loki -config.file /etc/loki/loki-config.yml
```

> 💡 **译注**：为什么非要 `tini`？容器里的 PID 1 有特殊语义：它必须负责回收僵尸进程，并且要自己处理信号——如果 PID 1 是被 shell 或 entrypoint 脚本占着，内核默认不会对「没有安装 handler 的 SIGTERM」做任何终止动作，Kubernetes/Fargate 发出的停止信号就可能被无声吞掉。tini 只做两件事：转发信号、收割子进程，正好补上这个洞。对 ingester 这种「被 SIGKILL 就会丢未刷盘 chunk」的组件，这一步是数据安全的前提而不是可选项。

## 服务发现

当 Loki 和 Tempo 以分布式方式运行时，它们必须在服务对等节点之间协调数据与活动。底层的 Cortex 库支持多种方式，比如 etcd、Consul，或者 Gossip Memberlist。

Memberlist 最接近 Kubernetes 提供的 headless Service，但在 Fargate 上，你需要额外引入几个部件。AWS ECS Discovery（也就是 AWS CloudMap）为 Fargate 部署提供了类似机制。ECS Discovery 把一个 ECS 服务关联到一条 Route53 A 记录或 SRV 记录（想让端口也可被发现就用 SRV），并在容器启动时自动注册/注销目标。

先创建一个用于服务发现的 namespace，然后为每个服务创建一份 discovery 定义，最后让 Fargate 服务引用这个 ECS Discovery namespace。下面是这段配置的 Terraform 示例片段。配置完成后，Memberlist 会引用一条 CloudMap DNS 记录，其中包含所有已注册 Fargate Task 的 IPv4 地址。

```
resource "aws_service_discovery_private_dns_namespace" "this" {
  name = ecs.yourdomain.com
  vpc  = data.aws_vpc.this.id
}
resource "aws_service_discovery_service" "ingester" {
  name = "ingester"

  dns_config {
    namespace_id   = aws_service_discovery_private_dns_namespace.this.id
    routing_policy = "MULTIVALUE"
    dns_records {
      ttl  = 5
      type = "A"
    }
  }
  health_check_custom_config {
    failure_threshold = 5
  }
}
```

有一点必须注意：Loki 和 Tempo 里有几个服务会查询容器的网络设备来发现自己的 IP，再注册进 memberlist。这个查询走的是 Cortex 库，默认找的设备是 `eth0`。Fargate 1.4.0（现在 AWS 默认选中的「latest」就是它）把 eth0 当成 AWS 内部设备，而把容器的外部网络接口挪到了 `eth1`。表现出来的现象是：容器都加入了 memberlist，但彼此完全无法通信——因为注册上去的地址是容器内部 IP，不是真正的网络 IP。如果你在 memberlist 里看到不匹配 VPC 子网 CIDR 的条目，那就是踩上这个坑了！解决办法是在 Loki/Tempo 配置里指定首选网络设备（如果你用的是 Fargate 1.4.0）。

```
ingester:
  lifecycler:
    # for faragate 1.4.0 use eth1; use the default for other platforms
    interface_names: ["eth1"]
```

## API 入口

Loki 或 Tempo 跑起来之后，你还需要有办法把流量路由到对应的服务，让 Grafana、Promtail 或 Grafana Agent 能访问到这些微服务后端。因为要按路径分发流量，我们用上了 AWS Application Load Balancer。Loki 和 Tempo 的配置会因各自的 API 而略有差异，具体差别请参考各自的 Grafana 文档；下面这段路由配置，能让 Grafana 从单一入口访问分布式的 query-frontend 与 querier 服务。

```
resource "aws_alb_listener_rule" "query_frontend" {
  listener_arn = aws_alb_listener.https.arn
  action {
    type             = "forward"
    target_group_arn = aws_alb_target_group.query_frontend.arn
  }
  condition {
    path_pattern {
      values = [
        "/loki/api/v1/query",
        "/loki/api/v1/query_range",
        "/loki/api/v1/label*",
        "/loki/api/v1/series"
      ]
    }
  }
}

resource "aws_alb_listener_rule" "querier_tail_websocket" {
  listener_arn = aws_alb_listener.https.arn
  action {
    type             = "forward"
    target_group_arn = aws_alb_target_group.querier.arn
  }
  condition {
    path_pattern {
      values = [
        "/loki/api/v1/tail"
      ]
    }
  }
}
```

> 💡 **译注**：为什么 `/tail` 要单独一条规则？因为 `tail` 是 Loki 的实时日志跟随接口，底层是长连接 WebSocket，连接会一直挂着直到客户端断开。把它和短查询混在同一个 target group 里，长连接会持续占用 query-frontend 的连接名额和负载均衡配额，最终把普通查询也拖慢甚至拖挂。按路径拆开之后，两类流量可以各自设置超时、各自的伸缩策略。

## 启动与优雅关停

如果你需要修改官方 Loki 或 Tempo 镜像来做初始化和配置脚本，那么还必须确保处理好信号捕获。前面提过，[tini](https://github.com/krallin/tini) 是个很轻量的好选择，但如果更符合你们组织的习惯，你也可以自己写一个捕获 SIGTERM 的脚本。

```
#!/bin/sh
pid=0
sigterm_handler() {
  if [ $pid -ne 0 ]; then
    kill -TERM "$pid"
    wait "$pid"
  fi
  exit 143;
}

trap 'kill ${!}; sigterm_handler' TERM
# add your tasks here
pid="$!"
echo "PID=$pid"

# wait forever
while true
do
  tail -f /dev/null & wait ${!}
done
```

优雅关停对 Loki 和 Tempo 的 ingester 尤其重要：它们身上可能有还没写进后端的、未填满的 chunk。取决于你的日志/链路量和配置，这些 chunk 可能在 ingester 上停留一小时甚至更久。在没有持久化存储的纯 Fargate 部署里，这就是个问题。

Kubernetes 里的 ingester 可以用 persistent volume claim，在重启或关停之间无损恢复数据。在 Fargate 上，第一步是捕获并转发 SIGTERM，让 ingester 有足够时间把 chunk 刷到存储。第二步是调大 ECS Container Definition 里的 `stop_timeout` 参数。AWS 允许的最大值是 120 秒，超过之后 Fargate 会发出最终的 SIGKILL 结束任务。

Loki 和 Tempo 的服务 API 最近还新增了一个 [flush 端点](https://grafana.com/docs/loki/latest/api/?pg=a-guide-to-deploying-grafana-loki-and-grafana-tempo-without-kubernetes-on-aws-fargate&plcmt=in-text#post-ingesterflush_shutdown)，用于强制 ingester 把 chunk 提交到后端存储（我们的场景是 AWS S3）并关闭该 ingester。我们强烈建议把这个端点接进你的 init 系统或自动化流程，以避免数据丢失。

> 💡 **译注**：为什么「先刷盘再退出」在 Fargate 上比在 Kubernetes 上更关键？Kubernetes 的 ingester 通常挂 PVC，进程被强杀之后，未刷盘的 chunk 还在磁盘上，重启后能被恢复；而 Fargate 的容器存储随任务销毁，SIGKILL 之后那些 chunk 就彻底没了。所以在这里，`stop_timeout` 与 flush 端点不是「优化项」，而是保证不丢数据的唯一手段——而且它只给你 120 秒。

## 结语

在 Seniorlink，我们已经在生产环境用 AWS Fargate 跑 Loki 一年多了，大约四个月前开始部署 Tempo，同时把 OpenTelemetry 链路追踪集成进应用。我们的 Loki 服务目前每秒摄入约 1000 行日志，Tempo 从当前这批已插桩的应用里平均每秒摄入 250 个 span、50 条 trace。引入 Grafana、Loki 和 Tempo 之后，我们获得了观察应用行为的统一视图，也缩短了应用排障的分析时间。

---

## 总结

- **架构认知是部署的前提**：写入路径（distributor → ingester → S3）和读取路径（query-frontend → querier）是两条独立的伸缩链路；在 Fargate 上要为每条路径单独建 target group 与 ALB 规则，而不是塞进一个服务里。
- **配置注入用镜像+模板，别硬扛 EFS**：Gomplate 渲染 Go 模板 + Parameter Store 是这套方案的核心技巧，一份配置配 `target` 参数就能跑所有角色。代价是每次改配置都要重新构建镜像。
- **最容易踩的坑是 `eth1`**：Fargate 1.4.0 起容器外部网卡不再叫 `eth0`，不设 `interface_names: ["eth1"]` 就会出现 memberlist 全员在线但互相不通的诡异现象。
- **数据安全全押在关停流程上**：无 PVC 意味着未刷盘 chunk 只存在于容器内存盘。必须同时做到 tini 转发 SIGTERM、`stop_timeout` 拉满 120 秒、以及主动调用 `/ingester/flush_shutdown`，三者缺一都可能丢数据。
- **适用边界**：这套方案适合规模还没到 Kubernetes、但希望部署无状态可重建的团队。一旦你需要滚动升级时的容量保证、或需要比 120 秒更长的优雅关停窗口，就该认真考虑迁移到有持久卷的编排平台了。
