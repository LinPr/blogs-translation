# 先启动 Sidecar：如何避开那些坑

> 原文标题：Start Sidecar First: How To Avoid Snags
> 原文链接：https://kubernetes.io/blog/2025/06/03/start-sidecar-first/
> 发布日期：2025-06-03
> 原文作者：Agata Skorupka（The Scale Factory）

---

## 核心要点

- Kubernetes 原生 sidecar（写在 `spec.initContainers` 里并带 `restartPolicy: Always`）只保证「先于主容器启动」，**不保证**「sidecar 就绪后才启动主容器」——kubelet 实际上几乎并行启动两者。
- `readinessProbe` 与 `livenessProbe` 都不会阻塞主容器：前者只影响 Pod 是否进入 Ready，后者只会重启 sidecar 自己。
- 唯一由 kubelet 保证的「门控」手段是给 sidecar 加 `startupProbe`：探测成功前，主容器不会启动。
- `postStart` 生命周期钩子也能实现同样的门控效果，但要在钩子里自己写轮询脚本，效率更低、可读性更差。
- 根本解法仍是改应用代码（启动时带重试/退避），`startupProbe` 只是无法改代码时的兜底。

## 导读

很多人以为写成原生 sidecar 就自动获得了「等 sidecar 好了再拉起主容器」的语义，实际不是。这篇文章用一个会永远探测失败的 readinessProbe 做实验，逐步验证了四种 probe/hook 组合下的真实启动时序，并用一张表把结论固化下来。它还解释了为什么 `startupProbe` 必须加在 sidecar 上而不是主容器上。读完你会清楚：什么时候该用 `startupProbe` 兜底，什么时候该老实回去改应用。

---

在[《Kubernetes 多容器 Pod 概览》](https://kubernetes.io/blog/2025/04/22/multi-container-pods-overview/)这篇博客里，你已经了解了多容器 Pod 的职责、主要架构模式，以及它们在 Kubernetes 中的实现方式。本文要讲的重点是：如何确保 sidecar 容器先于主应用启动。这件事比你想的要复杂得多！

## 简单回顾

先提醒一下读者：[Kubernetes v1.29.0](https://kubernetes.io/blog/2023/12/13/kubernetes-v1-29-release/) 增加了对 [sidecar 容器](https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/)的原生支持——现在可以把它们定义在 `.spec.initContainers` 字段里，但需要设置 `restartPolicy: Always`。下面的 Pod manifest 片段展示了这一点：

```
initContainers:
  - name: logshipper
    image: alpine:latest
    restartPolicy: Always # this is what makes it a sidecar container
    command: ['sh', '-c', 'tail -F /opt/logs.txt']
    volumeMounts:
    - name: data
        mountPath: /opt
```

用 `.spec.initContainers` 块定义 sidecar，与传统的、在 `.spec.containers` 里放多个容器的多容器 Pod 相比，有什么特别之处？关键在于：所有 `.spec.initContainers` 都**总是**在主应用**之前**启动。而如果你定义的是 Kubernetes 原生 sidecar，它们会在主应用**之后**终止。此外，与 [Job](https://kubernetes.io/docs/concepts/workloads/controllers/job/) 一起使用时，sidecar 容器在所属 Job 完成后仍应保持存活，甚至可能继续重启；Kubernetes 原生 sidecar 容器不会阻塞 Pod 的完成。

想了解更多，可以阅读官方教程 [Pod sidecar 容器](https://kubernetes.io/docs/tutorials/configuration/pod-sidecar-containers/)。

## 问题所在

现在你知道了：用这种原生方式定义 sidecar，它总会在主应用之前启动。但从 [kubelet 源码](https://github.com/kubernetes/kubernetes/blob/537a602195efdc04cdf2cb0368792afad082d9fd/pkg/kubelet/kuberuntime/kuberuntime_manager.go#L827-L830)可以看出，这通常意味着两者几乎是并行启动的，而这并不总是工程师想要的效果。我真正关心的是：能否把主应用的启动推迟到 sidecar **不只是启动了、而是已经完全运行并就绪可服务**之后？

这可能有点棘手，因为 sidecar 的问题在于它没有明显的成功信号——这一点和 init container 相反，后者被设计成只运行一段确定的时间。对 init container 来说，退出码 0 就是毫无歧义的「我成功了」；而对 sidecar 来说，有太多时间点都可以说「这东西正在跑」。

「前一个容器就绪后才启动下一个」是优雅部署策略的一部分，它保证启动过程有正确的顺序和稳定性。这其实也正是我期望 sidecar 容器具备的行为，用来覆盖「主应用依赖 sidecar」这种场景。比如，如果 sidecar 不可用、无法处理请求，应用可能会直接报错（例如用 DataDog 打日志的情况）。当然，可以改应用代码（而且这实际上才是「最佳实践」解法），但有时改不了——本文就聚焦于这种情况。

我会讲一些你可能尝试过的办法，并指出哪些做法真正有效。

## Readiness probe

为了检验 Kubernetes 原生 sidecar 是否会把主应用的启动推迟到 sidecar 就绪之后，我们来做一个简短的实验。首先，我模拟一个永远不会就绪的 sidecar 容器——实现方式是一个永远不会成功的 readiness probe。提醒一下，[readiness probe](https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/)检查的是容器是否已准备好开始接收流量，从而决定该 Pod 能否作为 Service 的后端。

（与标准 init container 不同，sidecar 容器可以配置 [probe](https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/)，这样 kubelet 就能监督 sidecar，并在出问题时介入。例如在 sidecar 容器健康检查失败时重启它。）

```
apiVersion: apps/v1
kind: Deployment
metadata:
  name: myapp
  labels:
    app: myapp
spec:
  replicas: 1
  selector:
    matchLabels:
      app: myapp
  template:
    metadata:
      labels:
        app: myapp
    spec:
      containers:
        - name: myapp
          image: alpine:latest
          command: ["sh", "-c", "sleep 3600"]
      initContainers:
        - name: nginx
          image: nginx:latest
          restartPolicy: Always
          ports:
            - containerPort: 80
              protocol: TCP
          readinessProbe:
            exec:
              command:
              - /bin/sh
              - -c
              - exit 1 # this command always fails, keeping the container "Not Ready"
            periodSeconds: 5
      volumes:
        - name: data
          emptyDir: {}
```

结果是：

```
controlplane $ kubectl get pods -w
NAME                    READY   STATUS    RESTARTS   AGE
myapp-db5474f45-htgw5   1/2     Running   0          9m28s

controlplane $ kubectl describe pod myapp-db5474f45-htgw5 
Name:             myapp-db5474f45-htgw5
Namespace:        default
(...)
Events:
  Type     Reason     Age               From               Message
  ----     ------     ----              ----               -------
  Normal   Scheduled  17s               default-scheduler  Successfully assigned default/myapp-db5474f45-htgw5 to node01
  Normal   Pulling    16s               kubelet            Pulling image "nginx:latest"
  Normal   Pulled     16s               kubelet            Successfully pulled image "nginx:latest" in 163ms (163ms including waiting). Image size: 72080558 bytes.
  Normal   Created    16s               kubelet            Created container nginx
  Normal   Started    16s               kubelet            Started container nginx
  Normal   Pulling    15s               kubelet            Pulling image "alpine:latest"
  Normal   Pulled     15s               kubelet            Successfully pulled image "alpine:latest" in 159ms (160ms including waiting). Image size: 3652536 bytes.
  Normal   Created    15s               kubelet            Created container myapp
  Normal   Started    15s               kubelet            Started container myapp
  Warning  Unhealthy  1s (x6 over 15s)  kubelet            Readiness probe failed:
```

从这些日志可以明显看出，只有一个容器处于就绪状态——而我知道那不可能是 sidecar，因为我特意定义成它永远不会就绪（你也可以在 `kubectl get pod -o json` 里查看容器状态）。我还看到 myapp 在 sidecar 就绪之前就已经启动。这不是我想要的结果；在这个例子里，主应用容器对 sidecar 有硬依赖。

## 换成 startup probe 试试？

为了确保 sidecar 在主应用容器启动之前就已就绪，我可以定义一个 `startupProbe`。它会推迟主容器的启动，直到命令成功执行（返回 `0` 退出码）。如果你好奇我为什么把它加在 `initContainer` 上，那我们来分析一下把它加到 myapp 容器上会发生什么：那样我就无法保证探测在主应用代码之前运行——而主应用代码有可能在 sidecar 尚未运行时就直接报错。

```
apiVersion: apps/v1
kind: Deployment
metadata:
  name: myapp
  labels:
    app: myapp
spec:
  replicas: 1
  selector:
    matchLabels:
      app: myapp
  template:
    metadata:
      labels:
        app: myapp
    spec:
      containers:
        - name: myapp
          image: alpine:latest
          command: ["sh", "-c", "sleep 3600"]
      initContainers:
        - name: nginx
          image: nginx:latest
          ports:
            - containerPort: 80
              protocol: TCP
          restartPolicy: Always
          startupProbe:
            httpGet:
              path: /
              port: 80
            initialDelaySeconds: 5
            periodSeconds: 30
            failureThreshold: 10
            timeoutSeconds: 20
      volumes:
        - name: data
          emptyDir: {}
```

结果是 2/2 个容器都已就绪并在运行，而且从事件中可以推断出主应用是在 nginx 已经启动之后才启动的。但为了确认它是否真的等了 sidecar 就绪，我们把 `startupProbe` 换成 exec 类型的命令：

```
startupProbe:
  exec:
    command:
    - /bin/sh
    - -c
    - sleep 15
```

然后运行 `kubectl get pods -w` 实时观察两个容器的就绪状态是否要等 15 秒之后才一起变化。事件再次确认主应用是在 sidecar 之后启动的。
这说明：只要 `startupProbe.httpGet` 配置正确，用 `startupProbe` 就能把主应用的启动推迟到 sidecar 就绪之后。它不算最优，但确实有效。

> 💡 **译注**：为什么加在 sidecar 上的 `startupProbe` 能拦住同 Pod 的主容器？因为 Kubernetes 把「带 `restartPolicy: Always` 的 init container」当作**可重启的初始化步骤**来处理：kubelet 会依次推进初始化容器，只有当当前这个 sidecar 的 `startupProbe` 通过之后，它才被视为「已启动完成」，才会继续创建下一个初始化容器、最后创建主容器。换句话说，`startupProbe` 在这里不是「健康检查」，而是复用了 kubelet 的**启动顺序推进机制**当闸门。这也解释了为什么它必须加在 sidecar 上——加在主容器上时，主容器已经被创建、命令已经跑起来了，探测晚一步就失去意义。

下图对比这三种方式在启动时序上的差别：

![readinessProbe 只是个状态标记，kubelet 该起主容器还是照起；startupProbe 是真正的闸门，探测通过前主容器根本不会被创建。](/images/posts/kubernetes/649-start-sidecar-first/01-probe-gating.svg)

## 那 postStart 生命周期钩子呢？

有意思的是：用 `postStart` 生命周期钩子块也能达到目的，但我得自己写一个迷你 shell 脚本，效率更低。

```
initContainers:
  - name: nginx
    image: nginx:latest
    restartPolicy: Always
    ports:
      - containerPort: 80
        protocol: TCP
    lifecycle:
      postStart:
        exec:
          command:
          - /bin/sh
          - -c
          - |
            echo "Waiting for readiness at http://localhost:80"
            until curl -sf http://localhost:80; do
              echo "Still waiting for http://localhost:80..."
              sleep 5
            done
            echo "Service is ready at http://localhost:80"
```

## Liveness probe

一个有意思的练习是检查 sidecar 容器在 [liveness probe](https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/)下的行为。
liveness probe 的行为和配置方式与 readiness probe 类似——区别只在于它不影响容器的就绪状态，而是在探测失败时重启容器。

```
livenessProbe:
  exec:
    command:
    - /bin/sh
    - -c
    - exit 1 # this command always fails, keeping the container "Not Ready"
  periodSeconds: 5
```

在像前面 readiness probe 那样配置好 liveness probe 之后，用 `kubectl describe pod` 查看 Pod 事件，可以看到 sidecar 的重启次数大于 0。然而主应用既没有被重启，也完全没有受到影响，尽管我清楚（在我们假想的最坏场景里）当 sidecar 不在、无法处理请求时，它可能会报错。

那如果我用 `livenessProbe` 但不带 `postStart` 生命周期钩子呢？两个容器会立刻都变成就绪：一开始，这种行为与完全不配置额外 probe 没有区别，因为 liveness probe 根本不影响就绪状态。过一段时间后，sidecar 会开始自己重启，但这不会影响主容器。

## 结论汇总

下表汇总了各种启动行为：

| Probe/Hook | sidecar 是否先于主应用启动？ | 主应用是否等待 sidecar 就绪？ | 检查不通过时会怎样？ |
| --- | --- | --- | --- |
| `readinessProbe` | **是**，但几乎是并行（实际上等于**否**） | **否** | sidecar 不就绪；主应用继续运行 |
| `livenessProbe` | 是，但几乎是并行（实际上等于**否**） | **否** | sidecar 被重启，主应用继续运行 |
| `startupProbe` | **是** | **是** | 主应用不会启动 |
| postStart | **是**，主应用容器在 `postStart` 完成后启动 | **是**，但需要你自己提供判断逻辑 | 主应用不会启动 |

总结一下：sidecar 常常是主应用的依赖，因此你可能想把主应用的启动推迟到 sidecar 健康之后。
最理想的模式是两个容器同时启动、并由应用容器逻辑在各层做延迟处理，但这并不总是可行。如果你确实需要门控，就必须对 Pod 定义做恰当的定制。好消息是，这既简单又快速，上面已经给你备好了配方。

祝部署愉快！

---

## 总结

- **原生 sidecar 的保证只到「顺序」为止。** `initContainers` 保证先启动、`restartPolicy: Always` 保证不退出，但两者叠加并不等于「主容器等 sidecar 就绪」，kubelet 的实现里两者几乎同时拉起。
- **`readinessProbe` 管的是「能不能接流量」，不是「能不能启动」。** 它只影响 Pod 的 Ready 状态和 Service 后端，绝不会阻塞同 Pod 内的其他容器。
- **`livenessProbe` 更没戏。** 它只会重启被探测的容器本身，主容器完全无感；用它来同步启动顺序是常见误解。
- **`startupProbe` 是唯一由 kubelet 保证的门控手段**，而且必须加在 sidecar 上——加在主容器上就失去了「保证先于应用代码运行」的意义。
- **`postStart` 能替代，但更差。** 需要自己写轮询脚本、把 `curl` 之类的工具塞进镜像、失败时语义也不如 probe 清晰。
- **最后仍应优先改应用。** 启动阶段对 sidecar 的重试与退避是更干净的解法；probe 门控只适合「代码动不了」的场景。
