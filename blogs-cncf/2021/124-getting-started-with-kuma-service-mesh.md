# 上手 Kuma 服务网格

> 原文标题：Getting started with Kuma service mesh
> 原文链接：https://www.cncf.io/blog/2021/04/28/getting-started-with-kuma-service-mesh/
> 发布日期：2021-04-28
> 原文作者：Marco Palladino

---

## 核心要点

- Kuma 是 CNCF 的开源服务网格，同一套控制面同时支持 Kubernetes 与虚拟机，本地用 `kumactl` 安装后在 `kuma-system` 命名空间里落地。
- 数据面用 Envoy，但**不需要懂 Envoy**：常见能力都封装成原生策略，超纲部分再用 proxy template 直接改 Envoy 配置，不牺牲逃生通道。
- 开启零信任只需一份 `Mesh` 策略：内置 CA、证书每天轮换（`expiration: 1d`）、CA 证书 10 年（`expiration: 10y`）、RSA 2048，一条 YAML 覆盖整个网格。
- 默认的 `TrafficPermission` 是「全通」——`sources` 与 `destinations` 都匹配 `'*'`，所以 demo 能直接跑；这也意味着**默认没有最小权限**，删掉这条策略流量立刻中断。
- 观测栈一条命令装好（`kumactl install metrics`），Prometheus + Grafana 落在 `kuma-metrics` 命名空间，Grafana 走 3000 端口。
- 整个流程作者用 10 分钟走完：装 Kuma、装 demo、开 mTLS、装 Prometheus/Grafana、开指标。多租户只需在同一个 Kuma 部署上再建 mesh。

## 导读

这是一篇动手向的入门教程：从下载 Kuma、用 `kumactl` 装控制面，到注入 sidecar、开 mTLS、改流量权限，最后接上 Prometheus 和 Grafana 看指标。它想回答的是「一个没碰过服务网格的人，能不能在一刻钟内把零信任和可观测性跑起来」，而作者的结论是能——代价是把复杂度藏进策略 YAML 里。读完你会得到一条可复现的路径，以及几个容易忽略的默认行为（全通流量权限、mTLS 默认关闭）。如果你正在评估「要不要自建网格」，这篇也给了一个判断基线：装起来有多快，和运维起来有多难，是两件事。

---

[Kuma](https://kuma.io/) 是一个开源的 [CNCF](https://www.cncf.io/) [服务网格](https://konghq.com/learning-center/service-mesh/what-is-a-service-mesh/)，支持包括 Kubernetes 和虚拟机在内的各种环境。这篇 Kuma 服务网格教程会演示上手有多容易。

## 下载 Kuma

先把 [Kuma 下载](https://kuma.io/install/latest/)到你惯用的环境。本教程里我用的是 macOS。

下载完成后你就有了 `kumactl`——Kuma 在每次下载中都附带的内置 CLI。另外建议准备一个跑在 minikube 上的空 Kubernetes 集群。

## 安装 Kuma

Kuma 在 Kubernetes、VM 和其他环境上支持[多种安装方式](https://kuma.io/install/)。本教程用 `kumactl` 安装 Kuma 控制面，然后把输出通过管道喂给 Kubernetes。这样做实际上就是在安装控制面。开箱即用，它会在 Kubernetes 里新建一个名为 `kuma-system` 的命名空间。在我的例子里，`kuma-system` 命名空间中有一个服务，还有一块是控制面。

[演示视频：安装 Kuma](https://www.cncf.io/wp-content/uploads/2021/04/Kuma-get-started-2.mp4)

Kuma 支持把 [Envoy](https://www.envoyproxy.io/) 作为数据面代理技术，但并不要求你具备 Envoy 专业知识。Kuma 把最常见的用例抽象成原生策略，你直接用就行。如果某个能力 Kuma 没有原生策略支持，你可以用 proxy template 策略下沉到低层，修改底层的 Envoy 配置。也就是说，只要 Envoy 能做到而 Kuma 的原生策略没覆盖，你依然可以通过 proxy template 配置触达整个 Envoy 生态。

下图是这套控制面 / 数据面关系：

{{< figure src="/images/posts/cncf/124-getting-started-with-kuma-service-mesh/01-control-data-plane.svg"
    caption="策略只在控制面提交一次，Kuma CP 将其翻译为 xDS 下发给每个 Envoy sidecar；业务流量经 sidecar 转发，mTLS、流量权限与指标都在这一层生效。" >}}

## 查看服务网格状态

Kuma 跑起来之后，你可以把 Kuma 提供的 GUI 端口转发出来，快速看一眼网格状态。此时 5681 端口应该是空的。

```bash
$ kubectl port-forward svc/kuma-control-plane -n kuma-system 5681:5681
```

[演示视频：查看网格状态](https://www.cncf.io/wp-content/uploads/2021/04/Kuma-get-started-3.mp4)

Kuma 还暴露 HTTP API，你可以用它查看资源状态，包括系统上运行的所有 mesh。Kuma 是多 mesh 架构：一家公司只需要部署一份 Kuma，就能拥有任意多个相互隔离的 mesh。

访问 `http://localhost:5681/gui` 就能看到 Kuma 开箱自带的 GUI。这个 GUI 就构建在上面提到的同一个 HTTP API 之上。

你也可以用 `kumactl` CLI 查看资源状态。`kumactl` 消费的同样是那个 HTTP API，只是换了个入口。

如果 Kuma 跑在 Kubernetes 上，此时你应该已经能看到 Kubernetes 资源了。你还拥有服务网格平台自带的内置 CLI、HTTP API 和 GUI，全都是开箱即用。在我的例子里是 standalone 部署，也就是只用一个集群。

## 其他部署 Kuma 的方式

部署 Kuma 还有很多别的方式。比如可以按 multi-zone 模式部署。multi-zone 模式让你在单个集群里支撑多个 zone，每个 zone 既可以是 Kubernetes 环境，也可以是 VM 环境。你还可以混搭多云容器与虚拟机。

## 连接一个应用

本教程要接入的 [Kuma 示例应用](https://github.com/subnetmarco/kuma-demo)会在 [Redis](https://redis.io/) 上对一个计数器做自增。

现在安装这个应用。在 Kuma 里创建服务时，你可以给命名空间打上注解，指示 Kuma 自动注入 sidecar 代理。

[演示视频：部署示例应用](https://www.cncf.io/wp-content/uploads/2021/04/Kuma-get-started-4.mp4)

查看 Kubernetes 命名空间时，你应该能看到新的应用。

此时 GUI 里应该开始出现数据面代理，但它们还是离线状态。这是因为你的服务尚未就绪。Kuma 会检查底层服务的状态以及 Envoy 的状态。Kuma 有深度状态检查，能在出问题时告诉你问题出在哪、什么时候出的。

现在 Pod 应该已经初始化完成。在我的例子里，每个 Pod 有两个容器，其中一个是注入的 Envoy sidecar。

刷新 GUI，你应该看到数据面代理上线。

## 配置数据面代理

在 GUI 里可以看到你拥有多少个 mesh。我的例子里只有一个，即 `default` mesh，而且一切都是关闭的，没有任何数据面代理。

[演示视频：数据面代理模式](https://www.cncf.io/wp-content/uploads/2021/04/Kuma-get-started-5.mp4)

在数据面代理模式的支持上，Kuma 相当全面。接入 Kuma 的服务可以是内部的也可以是外部的，因为它是一套可直接用于生产的完整[开源服务网格](https://konghq.com/videos/service-mesh-driver-digital-transformation/)方案。

在 Kuma 里，你可以给工作负载打自定义标签，并在策略里用这些标签来选择网格行为。

看内部服务时，你应该能看到 demo app 服务、一个数据面代理和一个 Redis 服务。

接下来把 demo 应用暴露在 5000 端口。

如果我在例子里加载 5000 端口，就能看到 demo 应用。我还可以自动生成一些流量，这样一旦我打断这些流量，立刻就能看到结果。

流量能通，是因为 Kuma 默认的流量权限允许从任意来源到任意目的地的所有流量。

## 启用零信任安全

```
apiVersion: kuma.io/v1alpha1
kind: TrafficPermission
mesh: default
metadata:
  name: allow-all-traffic
spec:
  sources:
    - match:
        kuma.io/service: '*'
  destinations:
    - match:
        kuma.io/service: '*'
```

另外，Kuma 默认关闭了双向 TLS（mTLS）。这意味着我的服务流量是明文传输的。

在 Kuma 里，你可以通过一条 mTLS 策略一键启用[零信任安全](https://konghq.com/blog/zero-trust-service-mesh-security/)。启用之后，系统会自动保护网格内的所有服务。

你可以选择不同的证书颁发机构（CA）。Kuma 提供内置 CA，你也可以自带 CA。我的 Kubernetes 例子里，我用 `kubectl` 在 `default` mesh 上应用一份新资源，用内置 backend 启用 mTLS 并自动创建 CA。然后我让 Kuma 每天自动轮换数据面代理证书。

```
apiVersion: kuma.io/v1alpha1
kind: Mesh
metadata:
  name: default
spec:
  mtls:
    enabledBackend: ca-1
    backends:
      - name: ca-1
        type: builtin
        dpCert:
          rotation:
            expiration: 1d
        conf:
          caCert:
            RSAbits: 2048
            expiration: 10y
```

只应用一条策略，Kuma 就开箱完成了 CA 的准备和证书轮换。即便你在多个服务间有几十万个数据面，用 Kuma 落地零信任也就是这么简单。

在 Kubernetes 上你可以用 `kubectl`。但因为 Kuma 也支持虚拟机，你同样可以用 universal 模式运行——只需要用 `kumactl` 应用一份简单的 YAML 声明式配置。本示例跑在 Kubernetes 上，所以我打开编辑器把这份策略 echo 进去，再粘贴到终端里启用 mTLS。

[演示视频：启用 mTLS](https://www.cncf.io/wp-content/uploads/2021/04/Kuma-get-started-7.mp4)

你要做的只是应用这份配置。刷新之后就能看到 `default` mesh 上 mTLS 已启用。

> 💡 **译注**：为什么 Kuma 把 mTLS 做成「一条 `Mesh` 策略」而不是逐服务开关？因为零信任的前提是**没有例外**——只要有一个服务还是明文，攻击者就能从它横向移动，加密其余 99% 的服务等于白做。把开关放在 mesh 级别，语义上强制「整网开或整网关」，就不存在漏配。反过来说，这份策略的代价也很直白：它会覆盖所有数据面，包括你还没准备好的那些，所以生产环境应当先在非关键 mesh 上验证证书轮换周期（`expiration: 1d` 意味着任何未正确集成的数据面一天内就会掉线）。

## 编辑流量权限

前面说过，计数器能自增是因为 Kuma 开箱启用了流量权限——但这并非必须如此。流量权限让你决定网格内哪个服务可以访问什么。如果你把 mesh 里的这条流量权限删掉，流量会自动中断。

[演示视频：删除流量权限](https://www.cncf.io/wp-content/uploads/2021/04/Kuma-get-started-8.mp4)

要让流量恢复，你必须在流量权限里重新放行。在我的例子里，创建好命令并用 `kubectl` 应用即可。

[演示视频：恢复流量权限](https://www.cncf.io/wp-content/uploads/2021/04/Kume-get-started-9.mp4)

之后你应该看到流量自动恢复。

## 用 Prometheus 和 Grafana 启用可观测性

把服务信息可视化到 [Grafana](https://grafana.com/) 面板上通常很有用。为了简化这件事，Kuma 提供了针对可观测性、指标和 trace 日志的不同策略，可以在 [Prometheus](https://prometheus.io/) 和 Grafana 上启用一组默认指标。

做法是用 `kumactl install metrics` 安装 Kuma 开箱自带的 Prometheus 和 Grafana。安装完成后，系统会在 Kubernetes 里新建一个名为 `kuma-metrics` 的命名空间。

[演示视频：安装 metrics 组件](https://www.cncf.io/wp-content/uploads/2021/04/Kuma-get-started-10-1.mp4)

安装过程中，你会看到服务陆续出现在 Kuma GUI 里，这样就能识别出所有正在运行的服务以及它们关联的数据面代理。

## 流量指标策略

接下来看 `TrafficMetrics` 策略，它让你在 Kuma 内启用指标的自动采集。先新增一条 metrics 条目来启用指标，更新 `kubectl` 配置里的策略，再回到 mesh 页面就能看到指标已启用。

[演示视频：启用指标采集](https://www.cncf.io/wp-content/uploads/2021/04/Kuma-get-started-11.mp4)

指标启用后就可以做可视化了。Kuma 自带 Grafana 面板，可以直接用来看流量。把 Grafana 暴露出来，就能在 `kuma-metrics` 命名空间里通过 3000 端口访问。

在我的例子里，我能看到这个 mesh 最近五分钟的状态以及数据面的数量，也能看到流经 Envoy 的字节数。

接着可以看服务之间的流量。我的例子里看的是 demo 应用前端到 Redis 服务的流量。

你也可以逐个数据面查看。Redis 收到了大量请求。

Kuma CP 还允许你观察服务网格的真实状态，包括控制面为 Envoy 生成 xDS 配置需要多长时间。你甚至可以测量服务网格自身的性能。

## 开始 Meshing 吧！

十分钟里，我装好了 Kuma、装好了 demo 应用、启用了零信任安全、安装并启用了 Grafana 与 Prometheus，还开启了可观测性。

### ***轻松纳入其他开发团队***

如果你有其他团队也在用这套服务网格，而你想给他们分配一个相互隔离的 mesh，Kuma 可以做到。

配置方式：进入策略页面，浏览 mesh 策略。在 mesh 策略里，你可以在同一个 Kuma 部署之上按需创建任意多个服务网格。这是个多租户系统。

新建的服务网格会出现在 Kuma GUI 里。

[演示视频：创建新 mesh](https://www.cncf.io/wp-content/uploads/2021/04/Kuma-get-started-13.mp4)

用 Kuma 给团队按需分配任意多个服务网格，就是这么简单。

## 加入 Kuma 社区

可以通过 Kuma 的社区渠道联系：[GitHub](https://github.com/kumahq/kuma)、[Slack](https://chat.kuma.io/)、[Meetup](https://www.meetup.com/members/121234612/) 以及[社区例会](https://kuma.io/community/)。

你也可以了解企业版产品，比如 [Kong Mesh](https://konghq.com/kong-mesh/)。这些产品在 Kuma 之上扩展并创新，用来满足你可能遇到的企业级需求。

---

## 总结

- **控制面与数据面的分工是这个方案的核心**：`kumactl`/`kubectl` 只提交策略，Kuma CP 负责翻译成 xDS，Envoy sidecar 负责执行。你写的 YAML 从不直接落到业务代码里，所以迁移和回滚都只是换策略。
- **默认行为要当成「危险默认」来看**：`TrafficPermission` 的 `'*'` → `'*'` 是全通，mTLS 默认关闭。demo 一跑就通，不代表生产可以直接用；上线前必须把权限改成白名单，并确认 mTLS 已覆盖所有 mesh。
- **proxy template 是逃生通道，也是负债**：它让你不用等 Kuma 支持新特性，但一旦下沉到 Envoy 原生配置，就失去了 Kuma 的版本兼容保证，升级时要重点回归。
- **可观测性依赖一条 `TrafficMetrics` 策略的存在**：没启用它，sidecar 不会产出指标，Grafana 面板会是空的。这套「策略即开关」的模型贯穿始终，排查问题时先查策略有没有生效。
- **适用边界**：这篇是 2021 年的入门演示，用的是当时版本的 `kuma.io/v1alpha1` 策略 API；后续版本把流量权限等能力整合进了 `MeshTrafficPermission` 等新资源，实际动手请对照当前版本的官方文档。
- **一句话**：Kuma 把服务网格的复杂度从「运维 Envoy」搬到了「写策略」——门槛降低了，但策略本身成了新的关键配置，需要像代码一样被 review 和版本管理。
