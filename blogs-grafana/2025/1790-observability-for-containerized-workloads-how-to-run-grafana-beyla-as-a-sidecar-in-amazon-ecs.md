# 容器化工作负载的可观测性：如何在 Amazon ECS 中以 sidecar 方式运行 Grafana Beyla

> 原文标题：Observability for containerized workloads: How to run Grafana Beyla as a sidecar in Amazon ECS
> 原文链接：https://grafana.com/blog/observability-for-containerized-workloads-how-to-run-grafana-beyla-as-a-sidecar-in-amazon-ecs/
> 发布日期：2025-07-10

---


## 核心要点

- 为了让 Beyla 能把遥测数据发给 Alloy，4318（HTTP）端口必须开放
- 或者，如果你想以 gRPC 格式发送遥测数据，可以暴露 4317 端口，并相应修改 Beyla 的导出设置
- 对我的服务，我选择用负载均衡器指向 8443 端口，因为我的示例 Web 应用跑在 8443 上
- 归根结底，采用这种方式能提升服务可靠性、提高开发者生产力，并通过提供一个专为现代云环境打造的、可扩展的开源可观测性方案来支撑业务敏捷性
- 借助 Beyla 基于 eBPF 的自动插桩，你可以无需改动代码就获得对容器化工作负载的深度可见性，加快上市时间并降低工程开销

## 导读

*注：Grafana Beyla [已捐赠](https://grafana.com/blog/2025/05/07/opentelemetry-ebpf-instrumentation-beyla-donation/?pg=observability-for-containerized-workloads-how-to-run-grafana-beyla-as-a-sidecar-in-amazon-ecs&plcmt=in-text)给 OpenTelemetry，新项目名为 OpenTelemetry eBPF Instrumentation。Beyla 将继续作为 Grafana Labs 对该上游项目的发行版存在。*（全文分 3 个小节展开。）

---

[Grafana Beyla](https://grafana.com/oss/beyla-ebpf/?pg=blog&plcmt=body-txt) 是一个基于 eBPF 的开源自动插桩工具，帮你轻松开始应用可观测性，无需修改应用代码即可监控并可视化 Trace。[Amazon Elastic Container Service（ECS）](https://aws.amazon.com/ecs/)则是 AWS 上全托管的容器编排服务。

本文探讨如何把 Grafana Beyla 与 Amazon ECS 集成，以增强 Amazon 托管容器化环境中的应用可观测性。借助 Beyla 基于 eBPF 的自动插桩，你可以无需改动代码就获得对容器化工作负载的深度可见性，加快上市时间并降低工程开销。

具体来说，我们会讲清在 ECS [task](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_definitions.html)（ECS 集群中最小的执行单元，可以把 ECS task 理解成 Kubernetes 的 pod）中把 Beyla 作为 [sidecar](https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/) 运行的配置要求。

在下面的示例中，我们使用跑在 [Amazon Elastic Compute Cloud（EC2）](https://aws.amazon.com/ec2/)上的 ECS——这个区分很重要，因为 Beyla 不支持 [AWS Fargate](https://aws.amazon.com/fargate/) 上的 ECS。原因是 Fargate 中的 ECS 不支持 eBPF，而这正是 Beyla 用来插桩应用的技术。我们还会用 [Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt)——一个内置 Prometheus pipeline、支持指标/日志/Trace/Profile 的开源 OpenTelemetry collector——把所有遥测数据发到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)。

关于这个主题的更多信息以及本文的部分代码示例，可以在[这个 GitHub 仓库](https://github.com/mwimpelberg28/ecsbeyla/tree/main)中找到。

## 在 ECS 中运行 Alloy

Grafana Beyla 作为默认的基于 eBPF 的应用自动插桩方案，已在 Alloy 中可用。以下步骤会通过 Alloy 在 ECS 中搭起一个 OpenTelemetry listener。你也可以直接在应用里把 Trace 发送到 [OpenTelemetry protocol（OTLP）](https://opentelemetry.io/docs/specs/otel/protocol/)端点，但在这个示例中，我们用的是带 OpenTelemetry listener 的 Alloy，端口为 gRPC 的 4317 或 HTTP 的 4318。

在 [AWS Systems Manager Parameter Store](https://docs.aws.amazon.com/systems-manager/latest/userguide/systems-manager-parameter-store.html)中创建配置文件，并从 ECS task definition 引用它。如果你要把遥测数据发到 Grafana Cloud，那么该服务**必须**位于可访问互联网的子网中。

```json
 "secrets": [
                {
                    "name": "ALLOY_CONFIG_CONTENT",
                    "valueFrom": "collector-config"
                }
            ],
```

运行该 task 的 [IAM role](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html)也必须拥有读取 parameter store 的权限。为了让 Beyla 能把遥测数据发给 Alloy，4318（HTTP）端口必须开放。或者，如果你想以 gRPC 格式发送遥测数据，可以暴露 4317 端口，并相应修改 Beyla 的导出设置。

```json
{
                    "name": "http",
                    "containerPort": 4318,
                    "hostPort": 4318,
                    "protocol": "tcp",
                    "appProtocol": "http"
                }
```

最后，Alloy 会使用带 DNS 名称的[服务发现](https://aws.amazon.com/blogs/aws/amazon-ecs-service-discovery/)，这样 Beyla 就能把遥测数据发给它。

## 用 Beyla 运行示例应用

在这个示例中，我们借用现有的、用 Go 写的[示例应用](https://github.com/mariomac/goblog)。在 task definition 中必须指定参数 `"pidMode": "task"`。这让 Beyla 能读取同一服务中其它容器的进程 ID（PID）。在 Docker 或 Kubernetes 中，这个选项等价于把 Beyla sidecar 容器的 PID 模式设为与被插桩服务相同。

```json
 "pidMode": "task",
```

还必须传入相应的 Beyla 参数，以及 Alloy 的 receiver 地址。

```json
"environment": [
                {
                    "name": "BEYLA_EXECUTABLE_NAME",
                    "value": "goblog"
                },
                {
                    "name": "BEYLA_OPEN_PORT",
                    "value": "8443"
                },
                {
                    "name": "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT",
                    "value": "http://alloy-receiver.alloy:4318"
                }
            ],
```

对我的服务，我选择用负载均衡器指向 8443 端口，因为我的示例 Web 应用跑在 8443 上。此外，该服务**必须**与 Alloy 在同一个命名空间，这样才能与 receiver 通信。

数据进入 [Grafana Cloud Traces](https://grafana.com/products/cloud/traces//?pg=blog&plcmt=body-txt)（由 Grafana Tempo 驱动的全托管分布式追踪系统）后，你可以把它与来自任何来源的所有其它 Trace 一起查询，以监控并优化应用性能。下面的示例展示了 TraceQL 结果，而指标也会[从 Cloud Traces 自动生成](https://grafana.com/docs/grafana-cloud/send-data/traces/metrics-generator/?pg=blog&plcmt=body-txt)，从而支撑 [Grafana Cloud Application Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/?pg=blog&plcmt=body-txt)。

## 小结

把 Grafana Beyla 与 Amazon ECS 集成，通过大幅简化通往健壮应用可观测性的路径，带来立竿见影且长期的业务价值。归根结底，采用这种方式能提升服务可靠性、提高开发者生产力，并通过提供一个专为现代云环境打造的、可扩展的开源可观测性方案来支撑业务敏捷性。

想了解更多，请查看 [Grafana Beyla](https://grafana.com/docs/beyla/latest/?pg=blog&plcmt=body-txt) 和 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt) 的文档，以及[这个 GitHub 仓库](https://github.com/mwimpelberg28/ecsbeyla/tree/main)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

下图示意 ECS task 内部的组件关系：

```
 ┌──────────────────────────── ECS Task（pidMode = "task"）─────────────────────────────┐
 │                                                                                      │
 │  ┌────────────────────────┐        ┌────────────────────────────────────────────┐    │
 │  │ 应用容器                │        │ Beyla sidecar 容器                          │    │
 │  │ goblog :8443           │◀──eBPF─│ BEYLA_EXECUTABLE_NAME=goblog               │    │
 │  │                        │  观测   │ BEYLA_OPEN_PORT=8443                       │    │
 │  │ （代码零修改）           │        │ 共享 PID namespace → 能看到应用进程          │    │
 │  └────────────────────────┘        └───────────────────┬────────────────────────┘    │
 │                                                        │ OTLP/HTTP :4318             │
 │                                                        ▼                             │
 │                                    ┌────────────────────────────────────────────┐    │
 │                                    │ Alloy receiver 容器                         │    │
 │                                    │ ALLOY_CONFIG_CONTENT ← Parameter Store      │    │
 │                                    │ service discovery: alloy-receiver.alloy     │    │
 │                                    └───────────────────┬────────────────────────┘    │
 └────────────────────────────────────────────────────────┼─────────────────────────────┘
                                                          │ 需可访问互联网
                                                          ▼
                                          ┌──────────────────────────────┐
                                          │ Grafana Cloud Traces (Tempo) │
                                          │  · TraceQL 查询               │
                                          │  · 自动生成 metrics           │
                                          │  · Application Observability │
                                          └──────────────────────────────┘

 关键约束：
   ✗ AWS Fargate 不支持 eBPF → 只能用 EC2 启动类型的 ECS
   ✓ 同 task 内共享 PID namespace（pidMode=task）才能观测到应用进程
   ✓ 应用容器、Beyla、Alloy 需在同一命名空间/服务发现范围内
```

> 💡 **译注**：**为什么 Fargate 不行**，是理解这套方案的关键。eBPF 需要加载内核程序并挂载到内核的 hook 点（系统调用、socket 等），这要求容器具备 `CAP_BPF`/`CAP_SYS_ADMIN` 之类的能力、能访问内核的 BPF 文件系统，并且内核版本足够新。Fargate 是"无服务器容器"，它刻意屏蔽了节点与内核的控制权——你连宿主机都摸不到。所以这不是 Beyla 的限制，而是**eBPF 类工具在托管容器平台上的普遍限制**。同理，GKE Autopilot 之类的环境也有类似约束。

> 💡 **译注**：`pidMode: "task"` 是 sidecar 模式的必要条件，本质是**共享 PID 命名空间**。Beyla 要"附着"到目标进程上去观测它，就必须能在自己的 `/proc` 里看到那个进程的 PID。如果每个容器有独立的 PID namespace，Beyla 就只看到自己和 1 号进程，根本无法观测邻居。这和 Kubernetes 中 sidecar 共享 Pod 的 PID namespace 是同一回事。

> 💡 **译注**：**为什么要用 sidecar 而不是直接装在宿主机上**？宿主机级安装（DaemonSet / 主机 agent）覆盖范围大、开销低，适合全集群采集；sidecar 的优势是**生命周期与工作负载绑定**——应用扩展几个副本就带几个 Beyla，缩容就一起销毁，配置跟应用走，权限也能按 task 级隔离。代价是每个 task 多一个容器的内存占用。ECS 的 task 粒度正好对应这个模式。

> 💡 **译注**：文中"该服务必须位于可访问互联网的子网"这句是个容易踩的坑。ECS 的自定义配置常放在私有子网（通过 NAT 出网或干脆不出网），但遥测要发到 Grafana Cloud 就必须有出网路径——要么走 NAT Gateway，要么走 VPC endpoint（如果用的是 AWS 内的接收端）。很多"数据没上来"的问题最后都是**网络路由**问题，而不是配置语法问题。

> 💡 **译注**：注意"Trace 进入 Cloud Traces 后**自动生成 metrics**"这一点。这是 Grafana Cloud 的 trace-to-metrics 能力：从 span 数据里按服务、操作、状态码等维度聚合出 rate/error/duration 指标。它的价值在于：不必为 RED 指标额外做埋点或维护 recording rules，Application Observability 视图可以直接基于这些派生指标工作。代价是你要接受"指标是别人替你定好的维度和聚合方式"。

---

## 总结

**关键结论**

- 为了让 Beyla 能把遥测数据发给 Alloy，4318（HTTP）端口必须开放
- 或者，如果你想以 gRPC 格式发送遥测数据，可以暴露 4317 端口，并相应修改 Beyla 的导出设置
- 对我的服务，我选择用负载均衡器指向 8443 端口，因为我的示例 Web 应用跑在 8443 上

**行文脉络**

- 在 ECS 中运行 Alloy
- 用 Beyla 运行示例应用
- 小结

*（本段由正文结构与核心要点自动整理。）*
