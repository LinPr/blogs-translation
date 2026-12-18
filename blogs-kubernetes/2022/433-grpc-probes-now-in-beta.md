# Kubernetes 1.24：gRPC 容器探针进入 beta

> 原文标题：Kubernetes 1.24: gRPC container probes in beta
> 原文链接：https://kubernetes.io/blog/2022/05/13/grpc-probes-now-in-beta/
> 发布日期：2022-05-13
> 原文作者：Sergey Kanzhelev (Google)

---

## 核心要点

- Kubernetes 1.24 中 gRPC 探针功能进入 beta，默认可用（`GRPCContainerProbe` 特性门控默认开启），无需暴露 HTTP 端点、也不需要镜像里有可执行文件。
- 支持为 gRPC 应用配置 startup、liveness、readiness 三类探针，kubelet 原生通过 gRPC 查询应用状态。
- 该特性在 1.23 以 alpha 引入、默认关闭；1.24 起默认开启，各厂商的 1.24 集群开箱即用。
- 相比 `grpc_health_probe` 的 exec 探针方案，它省掉了镜像里约 10MB 的额外可执行文件，也避免了 exec 探针每次都要新起进程的开销。
- 已有 3,626 个 Dockerfile 和 6,621 个 YAML 文件用到 `grpc_health_probe`，说明社区确实需要原生支持。
- 已知限制：不支持需要客户端认证的服务、不校验服务端证书、无法忽略特定错误类型、无法在单次探测中链式检查多个服务。

## 导读

在 1.24 之前，要在 Kubernetes 上给 gRPC 应用做健康检查，几乎只能靠 `grpc_health_probe` 这个额外二进制配合 exec 探针——镜像变大、每次探测多起一个进程，高负载时还会因为进程起不来而误判。1.24 把 gRPC 探针做进了 kubelet，beta 且默认开启。这篇文章交代了这项能力的历史包袱、怎么用 `agnhost` 镜像在十分钟内跑通一个最小示例，以及几个必须提前知道的限制。如果你正在迁移遗留的 `grpc_health_probe` 配置，这篇是操作手册。

---

随着 Kubernetes 1.24 发布，gRPC 探针功能进入 beta，并且默认可用。现在你可以为 gRPC 应用配置 startup、liveness 和 readiness 探针，既不需要暴露任何 HTTP 端点，也不需要镜像里带一个可执行文件。Kubernetes 可以原生地通过 gRPC 连接到你的工作负载并查询它的状态。

*更新：本文发布之后，该特性已在 v1.27 晋升为 GA，不再需要开启任何特性门控。*

## 一些历史

让管理系统检查应用是否健康、是否已正常启动、以及应用自己是否认为自己可以接收流量，是很有用的。在加入 gRPC 支持之前，Kubernetes 已经允许你通过三种方式做健康检查：在容器镜像内运行一个可执行文件、发起 HTTP 请求、或者检查 TCP 连接是否成功。

对大多数应用来说，这些检查已经够用。如果你的应用提供了用于健康（或就绪）检查的 gRPC 端点，把 `exec` 探针改造成 gRPC 健康检查是很简单的事。在[《Health checking gRPC servers on Kubernetes》](https://kubernetes.io/blog/2018/10/01/health-checking-grpc-servers-on-kubernetes/)这篇文章里，Ahmet Alp Balkan 描述了具体做法——这套机制至今仍然有效。

有一个常用的工具可以帮助实现这件事，它于 2018 年 8 月 21 日被[创建](https://github.com/grpc-ecosystem/grpc-health-probe/commit/2df4478982e95c9a57d5fe3f555667f4365c025d)，首个版本发布于 [2018 年 9 月 19 日](https://github.com/grpc-ecosystem/grpc-health-probe/releases/tag/v0.1.0-alpha.1)。

这种为 gRPC 应用做健康检查的方式非常流行。在 GitHub 上做基本搜索（本文写作时）可以发现 [3,626 个 Dockerfile](https://github.com/search?l=Dockerfile&q=grpc_health_probe&type=code) 和 [6,621 个 yaml](https://github.com/search?l=YAML&q=grpc_health_probe&type=Code) 文件用到了 `grpc_health_probe`。这很好地说明了该工具的普及程度，以及原生支持的必要性。

Kubernetes v1.23 引入了一个 alpha 质量的实现，用 gRPC 原生查询工作负载状态。由于是 alpha 特性，它在 v1.23 版本中默认关闭。

## 使用该特性

我们构建 gRPC 健康检查的方式与其他探针类似，相信如果你熟悉 Kubernetes 里的其他探针类型，会觉得它[很容易使用](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/#define-a-grpc-liveness-probe)。相比依赖 `grpc_health_probe` 可执行文件的变通方案，原生支持的健康探针有许多好处。

使用原生 gRPC 支持，你不需要下载并把 `10MB` 的额外可执行文件塞进镜像。exec 探针通常比一次 gRPC 调用更慢，因为它们需要实例化一个新进程来运行可执行文件。这也让这类检查在边界场景下更不可靠——比如 Pod 正跑在资源上限上、起新进程已经困难的时候。

不过也有几个限制。由于为探针配置客户端证书很麻烦，需要客户端认证的服务不被支持。内置探针也不检查服务端证书，会忽略相关问题。

内置检查还无法配置成忽略某些类型的错误（`grpc_health_probe` 对不同错误会返回不同的退出码），也无法在一次探针里"链式"对多个服务执行健康检查。

不过这些限制对 gRPC 来说都挺常规，而且都有简单的变通办法。

## 自己动手试试

### 集群层面准备

你今天就可以试这个特性。要试用原生 gRPC 探针，你可以自己起一个启用了 `GRPCContainerProbe` 特性门控的 Kubernetes 集群，[可用的工具](https://kubernetes.io/docs/tasks/tools/)很多。

由于 `GRPCContainerProbe` 特性门控在 1.24 中默认开启，很多厂商会开箱即用支持该功能。所以你也许只需要在你选的平台上创建一个 1.24 集群。有些厂商允许在 1.23 集群上启用 alpha 特性。

例如，在本文写作时，你可以在 GKE 上起一个测试集群快速验证。其他厂商可能也有类似能力，尤其是当你在 Kubernetes 1.24 发布很久之后才读到这篇文章时。

在 GKE 上使用下面的命令（注意，版本指定为 `1.23`，并带上了 `enable-kubernetes-alpha`）：

```
gcloud container clusters create test-grpc \
    --enable-kubernetes-alpha \
    --no-enable-autorepair \
    --no-enable-autoupgrade \
    --release-channel=rapid \
    --cluster-version=1.23
```

你还需要配置 `kubectl` 以访问该集群：

```
gcloud container clusters get-credentials test-grpc
```

### 试用该特性

我们来创建一个 Pod，测试 gRPC 探针如何工作。这个测试中我们使用 `agnhost` 镜像。这是 Kubernetes 维护的镜像，可用于各种工作负载测试。例如，它有一个很有用的 [grpc-health-checking](https://github.com/kubernetes/kubernetes/blob/b2c5bd2a278288b5ef19e25bf7413ecb872577a4/test/images/agnhost/README.md#grpc-health-checking) 模块，会暴露两个端口——一个提供健康检查服务，另一个是 HTTP 端口，用来响应 `make-serving` 和 `make-not-serving` 命令。

下面是一个 Pod 定义示例。它启动 `grpc-health-checking` 模块，暴露 `5000` 和 `8080` 端口，并配置 gRPC readiness 探针：

```
---
apiVersion: v1
kind: Pod
metadata:
  name: test-grpc
spec:
  containers:
  - name: agnhost
    # image changed since publication (previously used registry "k8s.gcr.io")
    image: registry.k8s.io/e2e-test-images/agnhost:2.35
    command: ["/agnhost", "grpc-health-checking"]
    ports:
    - containerPort: 5000
    - containerPort: 8080
    readinessProbe:
      grpc:
        port: 5000
```

把它保存为 `test.yaml`，你就可以创建 Pod 并检查其状态。如下面这段输出所示，Pod 会处于就绪状态。

```
kubectl apply -f test.yaml
kubectl describe test-grpc
```

输出会包含类似这样的内容：

```
Conditions:
  Type              Status
  Initialized       True
  Ready             True
  ContainersReady   True
  PodScheduled      True
```

现在我们把健康检查端点的状态改成 NOT\_SERVING。为了调用 Pod 的 HTTP 端口，我们先创建一个端口转发：

```
kubectl port-forward test-grpc 8080:8080
```

你可以用 `curl` 调用命令……

```
curl http://localhost:8080/make-not-serving
```

……几秒钟后端口状态就会切换为未就绪。

```
kubectl describe pod test-grpc
```

此时的输出会包含：

```
Conditions:
  Type              Status
  Initialized       True
  Ready             False
  ContainersReady   False
  PodScheduled      True

...

  Warning  Unhealthy  2s (x6 over 42s)  kubelet            Readiness probe failed: service unhealthy (responded with "NOT_SERVING")
```

一旦切回去，大约一秒后 Pod 就会回到就绪状态：

```
curl http://localhost:8080/make-serving
kubectl describe test-grpc
```

输出表明 Pod 已重新变为 `Ready`：

```
Conditions:
  Type              Status
  Initialized       True
  Ready             True
  ContainersReady   True
  PodScheduled      True
```

![原生 gRPC 探针的一次探测：kubelet 直接对容器端口发起 gRPC 健康查询，按返回的 SERVING / NOT_SERVING 改写 Pod 的 Ready 条件。](/images/posts/kubernetes/433-grpc-probes-now-in-beta/01-probe-path.svg)

Kubernetes 上这一新的内置 gRPC 健康探测，让通过 gRPC 实现健康检查比依赖独立 `exec` 探针的旧方案容易得多。请阅读官方[文档](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/#define-a-grpc-liveness-probe)了解更多，并在该特性晋升 GA 之前提供反馈。

![两种实现方式的取舍：原生探针去掉了镜像里的额外二进制和每次探测的进程开销，代价是不支持客户端认证、证书校验与错误类型区分。](/images/posts/kubernetes/433-grpc-probes-now-in-beta/02-exec-vs-native.svg)

> 💡 **译注**：exec 探针的代价不止是镜像大 10MB。每次探测 kubelet 都要在容器里 fork/exec 一个进程，在 CPU 已经被限流打满的 Pod 里，这个进程可能迟迟起不来甚至超时——于是探针判失败、容器被杀，形成"越忙越被杀"的雪崩。原生 gRPC 探针把这次交互变成 kubelet 到容器端口的一次网络调用，不占用容器内进程名额，也不受容器 PID 1 状态的直接影响，这才是它在生产环境真正的价值。

## 小结（原文）

Kubernetes 是一个流行的工作负载编排平台，我们根据反馈和需求添加特性。像 gRPC 探针支持这样的特性是一个小改进，却能让许多应用开发者的日子更好过、让应用更有韧性。现在就去试，并在特性进入 GA 之前给出反馈。

---

## 总结

- **1.24 是这项能力真正可用的起点**：1.23 的 alpha 默认关闭，1.24 的 beta 默认开启；作者当时仍在号召社区在 GA 前反馈，而 1.27 确实把它推到了 GA。
- **它解决的是"探针怎么打电话"而不是"应用怎么变健康"**：应用侧仍要实现标准 gRPC Health Checking 协议（`grpc.health.v1.Health`），只是不再需要 `grpc_health_probe` 这个中转。
- **镜像瘦身与探测开销是主要收益**：省掉约 10MB 二进制，并避免每次探测起一个进程；对资源吃紧的 Pod 而言，后者比前者更重要。
- **四项限制要提前评估**：需要 mTLS 客户端认证的服务、依赖服务端证书校验的服务、需要按错误类型区分的场景、以及需要一次探测覆盖多个服务的场景，都还得留在 exec 方案上。
- **`agnhost` 是最小验证路径**：`grpc-health-checking` 模块用 HTTP 端点控制 `make-serving` / `make-not-serving`，可以完整演示 Ready 条件在 `True` 与 `False` 之间的切换。
- 一句话概括：把"gRPC 应用的健康检查"从一条社区工具的变通做法，变成了 Kubernetes 的一等公民。
