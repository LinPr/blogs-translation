# 关于 kubectl，你可能不知道的九件事

> 原文标题：Some things you didn’t know about kubectl
> 原文链接：https://kubernetes.io/blog/2015/10/some-things-you-didnt-know-about-kubectl_28/
> 发布日期：2015-10-28
> 原文作者：Brendan Burns（Google）

---

## 核心要点

- 1.0 之后新增的 `kubectl run -i --tty` 可以直接在集群中开交互式 shell，等价于 `docker run -i -t busybox sh`，只是容器跑在集群里。
- `kubectl attach -i` 与 `logs -f` 的分界：logs 只能看输出，attach 既能看 stdout/stderr 又能往进程的 stdin 写，适合给跑偏的应用发 ctrl-c。
- `port-forward` 通过 apiserver 建隧道，把本地端口映射到集群内的 Pod，临时调试不必把服务暴露到公网。
- `exec` 在**已存在**的容器里新起进程，`run` 则是新起一个容器——这是两者最容易被混淆的差别。
- `label` 是身份（参与 selector 查询），`annotate` 只是描述性元数据，不参与标签选择；`custom-columns-file` + JSONPath 能自定义 `get` 的输出列。
- `kubectl config use-context` 与 `config view -o jsonpath` 让多集群切换与信息提取各自变成一行命令。

## 导读

这篇文章是 kubectl 的一份「隐藏功能」清单，面向那些天天用 `create -f` 和 `rolling-update`、却没用过其余子命令的人。作者逐个演示了交互式容器、日志、attach、端口转发、exec、标签与注解、自定义输出格式、多集群上下文这几项能力，每项都给出可直接复制的命令和真实交互输出。读完你会知道临时排查一个跑在集群里的服务时该按哪个键，也会看清这些能力背后其实共用同一条经 apiserver 转发的流式链路。

---

[kubectl](https://kubernetes.io/docs/reference/kubectl/) 是用来和 Kubernetes 集群打交道的命令行工具。很多人每天都在用它把容器化的工作负载部署到生产集群。但 kubectl 能做的事远不止 `kubectl create -f` 或 `kubectl rolling-update`。在容器编排与管理这件事上，kubectl 称得上是一把万能工具。下面我们介绍一些你也许还没见过的 kubectl 功能。

## 运行交互式命令

从 1.0 版本起 kubectl 里就有 `kubectl run` 了，但最近我们给它加上了在集群中运行交互式容器的能力。这意味着在 Kubernetes 集群里开一个交互式 shell 就这么简单：

```
$> kubectl run -i --tty busybox --image=busybox --restart=Never -- sh
Waiting for pod default/busybox-tv9rm to be running, status is Pending, pod ready: false
Waiting for pod default/busybox-tv9rm to be running, status is Running, pod ready: false
$> # ls 
bin dev etc home proc root sys tmp usr var 
$> # exit
```

上面这条 `kubectl` 命令等价于 `docker run -i -t busybox sh`。遗憾的是，我们在 kubectl 1.0 里误把 `-t` 用作了 template 的简写，因此必须为现有的 CLI 用户保留向后兼容。不过现有 `-t` 的用法已被标记为弃用，我们最终会把 `--tty` 缩短成 `-t`。

在这个例子里，`-i` 表示你希望为容器分配 `stdin` 并开启交互式会话，`--restart=Never` 表示你退出终端后容器不应被重启，`--tty` 则要求为该会话分配一个 TTY。

## 查看 Pod 的日志

有时你只是想盯住服务器里正在发生什么。这时该用的子命令是 `kubectl logs`。加上 `-f` 参数就能把新日志实时流到终端里，就像 `tail -f` 一样。

```
$> kubectl logs -f redis-izl09
```

## 附加到已存在的容器

除了交互式地执行命令，你现在还可以附加到任何正在运行的进程上。和 `kubectl logs` 一样，你能拿到 stderr 与 stdout 数据；但用 attach 时，你还能把终端的 stdin 发给那个程序。这在交互式调试时非常好用，甚至只是给一个行为异常的应用发一个 ctrl-c 也很方便。

```
$> kubectl attach redis -i

1:C 12 Oct 23:05:11.848 # Warning: no config file specified, using the default config. In order to specify a config file use redis-server /path/to/redis.conf

                _._                
           _.-``__''-._            
      _.-`` `. `_. ''-._ Redis 3.0.3 (00000000/0) 64 bit
  .-`` .-```. ```\/ _.,_ ''-._     
 ( ' , .-` | `, ) Running in standalone mode
 |`-._`-...-` __...-.``-._|'` _.-'| Port: 6379
 | `-._ `._ / _.-' | PID: 1
  `-._ `-._ `-./ _.-' _.-'         
 |`-._`-._ `-.__.-' _.-'_.-'|      
 | `-._`-._ _.-'_.-' | http://redis.io
`-._ `-._`-.__.-'_.-' _.-'         
 |`-._`-._ `-.__.-' _.-'_.-'|      
 | `-._`-._ _.-'_.-' |             
  `-._ `-._`-.__.-'_.-' _.-'       
      `-._ `-.__.-' _.-'           
          `-._ _.-'                
              `-.__.-'             

1:M 12 Oct 23:05:11.849 # Server started, Redis version 3.0.3
```

## 把 Pod 的端口转发到本机

经常会有这样的需求：因为安全原因，你不想把集群里的应用暴露到公网，但又希望临时和它通信。`port-forward` 命令正是为此而生——它让你把本机的一个端口，安全地通过 Kubernetes API server 转发到集群中运行的 Pod。例如：

```
$> kubectl port-forward redis-izl09 6379
```

这会在你本机打开 6379 端口，并把发往该端口的通信转发到集群里的 Pod 或 Service。举例来说，你可以用 `telnet` 命令去戳一戳集群里的 Redis 服务：

```
$> telnet localhost 6379 
INCR foo
:1
INCR foo 
:2
```

## 在已有容器里执行命令

除了能附加到容器内已存在的进程，`exec` 命令还允许你在已存在的容器里派生新进程。这对调试很有用，也能让你在不打断运行中服务的前提下查看 Pod 内部的情况。`kubectl exec` 与 `kubectl run` 的区别在于：它是在一个*已存在*的容器里执行命令，而不是为执行命令新起一个容器。

```
$> kubectl exec redis-izl09 -- ls /
bin
boot
data
dev
entrypoint.sh
etc
home
```

> 💡 **译注**：为什么 `exec` / `attach` / `port-forward` 都要绕经 apiserver，而不是让 kubectl 直连节点？因为直连意味着要把 kubelet 的端口暴露到集群外，并为每台节点单独管理凭据与网络策略。走 apiserver 转发后，认证、授权（RBAC）、审计只需在唯一入口做一次，kubectl 也只需持有一份 kubeconfig。代价是 apiserver 要承担流量中转，排障流量很大时它会先成为瓶颈。这四种能力共用下面这条链路：

![logs、attach、exec、port-forward 都由 kubectl 经 apiserver 建立到 kubelet 的流式连接，再进入 Pod 内的容器，本地不直连节点。](/images/posts/kubernetes/036-some-things-you-didnt-know-about-kubectl_28/01-flow.svg)

## 添加或删除 Label

有时你会想动态地给 Pod、Service 或 Replication controller 添加或删除 label。也许你想把一个已有的 Pod 加入某个 Service，或者把一个 Pod 从某个 Service 里移出去。不管目的是什么，都可以用 `kubectl label` 子命令轻松地动态增删 label：

```
$> kubectl label pods redis-izl09 mylabel=awesome 
pod "redis-izl09" labeled
```

## 给对象加注解

和 label 一样，你可以用 `kubectl annotate` 子命令给 API 对象增删 annotation。与 label 不同的是，annotation 的作用是帮助描述对象，而**不**用于通过 label 查询来识别 Pod（[关于 annotation 的更多细节](https://kubernetes.io/docs/concepts/overview/working-with-objects/annotations/)）。例如，你可以给 Pod 加一个图标 URL 的 annotation，供 GUI 展示 Pod 时使用。

```
$> kubectl annotate pods redis-izl09 icon-url=http://goo.gl/XXBTWq
pod "redis-izl09" annotated
```

## 输出自定义格式

有时你想自定义 kubectl 汇总对象时显示的字段。这时可以用 `custom-columns-file` 格式：它接收一个用于渲染输出的模板文件，模板里同样用 JSONPath 表达式指定 API 对象中的字段。例如，下面的模板先显示重启次数，再显示对象名：

```
$> cat cols.tmpl
RESTARTS                                   NAME
.status.containerStatuses[0].restartCount .metadata.name
```

把这个模板传给 `kubectl get pods` 命令，你就能得到一份只显示指定字段的 Pod 列表。

```
$> kubectl get pods redis-izl09 -o=custom-columns-file --template=cols.tmpl
RESTARTS           NAME  
 0                  redis-izl09  
 1                  redis-abl42
```

## 轻松管理多个 Kubernetes 集群

如果你在跑多个 Kubernetes 集群，就会知道管理不同集群的凭据是件麻烦事。用 `kubectl config` 系列子命令，在集群之间切换就这么简单：

```
$> kubectl config use-context
```

不确定有哪些集群可用？可以用下面的命令查看当前已配置的集群：

```
$> kubectl config view
```

呼，输出一大堆文本。要把它收窄到我们真正关心的内容，可以用 JSONPath 模板：

```
$> kubectl config view -o jsonpath="{.context[*].name}"
```

嗯，好多了。

## 结论

以上就是你可以在 Kubernetes 集群和 kubectl 命令行上做的、新鲜有趣的那些事。如果你刚接触 Kubernetes，可以看看 [Google Container Engine](https://cloud.google.com/container-engine/)，或者了解[上手 Kubernetes 的其他方式](https://kubernetes.io/docs/tutorials/kubernetes-basics/)。

## 总结

- kubectl 不只是「提交 YAML 的客户端」：日志、附加、执行、端口转发都是走 apiserver 的流式通道，这让临时排障不再需要把服务暴露出去或 SSH 进节点。
- 选对子命令的关键是分清「有没有新容器」：`run` 新起容器，`exec` 在已有容器里起进程，`attach` 只是接到已有进程上，`logs` 只读输出。
- label 与 annotation 的分工必须记清：前者参与 selector，改动它会改变 Service 的成员资格；后者是给人和工具看的描述信息，改它不影响调度与路由。
- 一个历史包袱值得注意：`-t` 在 1.0 里被占给了 template，所以交互式 TTY 必须写全 `--tty`；在老脚本里看到 `-t` 不要误当成 TTY。
- 这些能力都依赖 apiserver 做代理，因此权限与网络策略只需对 apiserver 开口；反过来说，apiserver 本身不可用时这些调试手段会一并失效。
