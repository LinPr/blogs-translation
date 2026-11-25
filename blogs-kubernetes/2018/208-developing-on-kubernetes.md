# 在 Kubernetes 上做开发

> 原文标题：Developing on Kubernetes
> 原文链接：https://kubernetes.io/blog/2018/05/01/developing-on-kubernetes/
> 发布日期：2018-05-01

---

## 核心要点

- 开发模式按「代码在哪、集群在哪」分成四类：离线、代理（proxied）、实时（live）、纯在线，选哪类取决于你是单人原型阶段还是在集成一组已稳定的微服务。
- 核心目标是**改动尽量小地接进你现有的工作流**：对习惯了 hot-reload 的开发者，容器 + 镜像仓库 + Deployment + 触发器这一整套是劝退级复杂度。
- 文中逐一评估 5 个工具：Draft、Skaffold、Squash、Telepresence、Ksync，每个都给了明确的「使用影响」（implications）而不是功能列表。
- 分界线是**改代码之后要不要重新构建镜像**：Ksync 用双向文件同步跳过构建（仅开发用、无安全特性），Telepresence 用双向代理把本地容器接进集群，Skaffold 与 Draft 仍然走「构建 + 部署」但把循环自动化。
- Squash 是唯一面向**调试**的工具：需要特权 DaemonSet，把 IDE 断点接到集群里的 Pod，支持 Go、Python、Node.js、Java 与 gdb，前提是镜像里的二进制带调试符号。
- 实战用两个微服务（Go 的 `stock-gen`、Node.js 的 `stock-con`）对比 ksync、Minikube 本地构建、Skaffold 三条路径，其中 Minikube 方案改代码后要手动 `docker build` + `kubectl set image` 两步。

## 导读

这篇文章回答一个很具体的问题：给 Kubernetes 写应用时，怎么保持本地开发的迭代速度？作者先建立坐标系（代码与集群的位置关系决定四种开发模式），再把当时能用的工具逐个摊开，评价方式是「用了它你会付出/获得什么」，而不是罗列特性。真正有价值的是最后的三段动手对比：同一个代码改动（给 `/healthz` 加一个字段），在 ksync、Minikube 本地构建、Skaffold 三种方案下分别需要几步、等多久。读完之后你能判断自己的团队该选「同步文件」「代理网络」还是「自动化构建部署」，也能理解为什么这些工具到今天仍然没有收敛成一种。

---

你怎么开发一个 Kubernetes 应用？也就是说，一个打算跑在 Kubernetes 上的应用，你该怎么写、怎么测？这篇文章聚焦于你独自一人或团队协作时，为了顺利写出 Kubernetes 应用可能想了解的那些挑战、工具与方法。

我们假设你是一名开发者，有自己顺手的编程语言、编辑器/IDE，也有可用的测试框架。总目标只有一个：为 Kubernetes 开发应用时，对你现有工作流的改动要尽可能小。举个例子，如果你是 Node.js 开发者、习惯了热重载（hot-reload）那套——也就是在编辑器里一保存，跑着的应用就自动更新——那么一旦要面对容器与容器镜像、容器仓库、Kubernetes Deployment、触发器等等，不仅让人不知所措，而且真的会把乐趣全磨掉。

下面我们先讨论整体的开发环境配置，然后过一遍这个行当里的工具，最后动手走一遍三个示例工具的完整流程——它们都能让你对着 Kubernetes 做迭代式的本地开发。

## 集群跑在哪？

作为开发者，你需要考虑两件事：你开发时对着的那个 Kubernetes 集群跑在哪，以及你的开发环境放在哪。从概念上分，有四种开发模式：

{{< figure src="/images/posts/kubernetes/208-developing-on-kubernetes/01-dev-four-modes.svg"
    caption="四种开发模式：离线（代码与集群都在本地）、代理（代码在本地，经代理接进远端集群）、实时（构建/部署到远端集群）、纯在线（开发环境与集群都在远端）。" >}}

不少工具支持纯离线开发，包括 Minikube、Docker for Mac/Windows、Minishift，以及下面我们会详细讨论的那些。有时，比如在微服务环境里某些微服务已经跑在集群中了，那么代理式配置（把流量转发进集群、也从集群转发出来）会更合适，Telepresence 就是这一类工具的例子。实时（live）模式本质上是指你对着远端集群做构建和/或部署；而纯在线模式则是开发环境和集群都在远端，例如 [Eclipse Che](https://www.eclipse.org/che/docs/che-7/introduction-to-eclipse-che/) 或 [Cloud 9](https://github.com/errordeveloper/k9c) 就是这种情况。现在我们仔细看看离线开发的基础：在本地跑 Kubernetes。

[Minikube](/docs/getting-started-guides/minikube/) 是那些倾向于在本地 VM 里跑 Kubernetes 的人的热门选择。更近一些，Docker for [Mac](https://docs.docker.com/docker-for-mac/kubernetes/) 和 [Windows](https://docs.docker.com/docker-for-windows/kubernetes/) 开始把 Kubernetes 作为实验性组件提供（在 "edge" 渠道里）。相比 Docker 桌面版，你可能更愿意用 Minikube 的一些理由：

- 你本地已经装好并跑着 Minikube 了
- 你想等到 Docker 提供稳定版组件再说
- 你是 Linux 桌面用户
- 你是 Windows 用户，但没有带 Hyper-V 的 Windows 10 Pro

跑本地集群能让人离线工作，也不必为使用云资源付费。云厂商的费用通常还算便宜，也有免费额度，但有些人宁愿避免走「找经理审批这笔开销」的流程，也避免意外产生费用——比如周末忘了关集群。

有些开发者更喜欢用远端 Kubernetes 集群，通常是为了获得更大的算力与存储容量，也更容易支撑协作式工作流。这意味着你要拉一个同事来帮忙排查问题时更方便，团队内共享应用访问也更简单。此外，对某些开发者来说，尽可能贴近生产环境可能是关键，尤其是涉及外部云服务时——比如说，专有数据库、对象存储、消息队列、外部负载均衡器或邮件投递系统。

总结一下，对着本地集群开发和对着远端集群开发都有充分理由。这在很大程度上取决于你处在哪个阶段：从早期原型和/或单打独斗，到在集成一组更稳定的微服务。

现在你对运行环境的各种选项有了基本概念，接下来看怎么迭代式地开发并部署你的应用。

## 这个行当里的工具

我们接下来要过一遍那些让你能在 Kubernetes 上开发应用的工具，重点是对你现有工作流的影响最小。我们会尽量给出不带偏见的描述，也包括从一般意义上使用各个工具会带来的影响。

注意这是个很棘手的领域：即便是像 JSON vs YAML vs XML、或者 REST vs gRPC vs SOAP 这样的成熟技术之争，结论也在很大程度上取决于你的背景、偏好和组织环境。在 Kubernetes 生态里比较工具就更难了，因为一切都演进得极快，几乎每周都有新工具发布；光是写这篇文章的过程中，[Gitkube](https://gitkube.sh/) 和 [Watchpod](https://github.com/MinikubeAddon/watchpod) 就冒出来了。为了覆盖这些新工具以及相关的既有工具——比如 [Weave Flux](https://github.com/weaveworks/flux) 和 OpenShift 的 [S2I](https://docs.openshift.com/container-platform/3.9/creating_images/s2i.html)——我们计划在你正在读的这篇之后，再写一篇后续文章。

### Draft

[Draft](https://github.com/Azure/draft) 旨在帮你上手把任意应用部署到 Kubernetes。它能对「你的应用是用什么语言写的」做出启发式判断，并生成 Dockerfile 和一个 Helm chart。接着它替你跑构建，通过 Helm chart 把产出的镜像部署到目标集群。它还让用户可以非常方便地把端口转发到 localhost。

带来的影响：

- 用户可以随意定制 chart 与 Dockerfile 模板，甚至可以做一个[自定义 pack](https://github.com/Azure/draft/blob/master/docs/reference/dep-003.md)（含 Dockerfile、chart 等等）以备将来复用
- 要猜出任意一个应用该怎么构建并不简单，有些情况下用户可能需要手动调整 Draft 生成的 Dockerfile 和 Helm chart
- 在 [Draft 0.12.0](https://github.com/Azure/draft/releases/tag/v0.12.0) 及更早版本中，用户每次想测试一处改动，都要等 Draft 把代码复制到集群、然后跑构建、推镜像、发布更新后的 chart；这虽然算是及时，但结果是用户每改动一次（无论有没有提交到 git）都会产生一个镜像
- 到 Draft 0.12.0 为止，构建是在本地执行的
- 用户没有选择余地，部署只能用 Helm
- 它能监视本地改动并触发部署，但这个特性默认不开
- 它允许开发者使用本地或远端 Kubernetes 集群
- 部署到生产要靠用户自己，Draft 作者推荐他们的另一个项目——Brigade
- 可以用来替代 Skaffold，也可以和 Squash 配合使用

更多信息：

- [Draft: Kubernetes container development made easy](https://kubernetes.io/blog/2017/05/draft-kubernetes-container-development)
- [Getting Started Guide](https://github.com/Azure/draft/blob/master/docs/getting-started.md)

### Skaffold

[Skaffold](https://github.com/GoogleCloudPlatform/skaffold) 的目标是为 CI 集成提供可移植性，可对接不同的构建系统、镜像仓库和部署工具。它和 Draft 不同，但某种程度上可以相提并论。它有生成 manifest 的基础能力，但那不是它的显著特性。Skaffold 是可扩展的，让用户在「构建并部署应用」的每一步里自行挑选工具。

带来的影响：

- 设计上是模块化的
- 不绑定 CI 厂商，用户不需要 Docker 或 Kubernetes 插件
- 没有 CI 也能用，也就是说可以从开发者自己的笔记本上跑
- 它能监视本地改动并触发部署
- 它允许开发者使用本地或远端 Kubernetes 集群
- 可以用它部署到生产，用户可以自行配置具体怎么做，并为每个目标环境提供不同形态的流水线
- 可以用来替代 Draft，也可以和大多数其他工具配合使用

更多信息：

- [Introducing Skaffold: Easy and repeatable Kubernetes development](https://cloudplatform.googleblog.com/2018/03/introducing-Skaffold-Easy-and-repeatable-Kubernetes-development.html)
- [Getting Started Guide](https://github.com/GoogleCloudPlatform/skaffold#getting-started-with-local-tooling)

### Squash

[Squash](https://github.com/solo-io/squash) 由一个与 Kubernetes 完全集成的调试服务器和一个 IDE 插件组成。它让你能设断点，做那些你用 IDE 调试应用时早已习惯的所有好玩的事。它把 IDE 的调试体验与你的 Kubernetes 集群桥接起来，允许你把调试器附加到跑在集群里的某个 Pod 上。

带来的影响：

- 可以独立于你选的其他工具使用
- 需要一个特权 DaemonSet
- 与流行的 IDE 集成
- 支持 Go、Python、Node.js、Java 和 gdb
- 用户必须确保容器镜像里的应用二进制是用调试符号编译的
- 可以和这里描述的任何其他工具组合使用
- 既可用于本地 Kubernetes 集群，也可用于远端集群

更多信息：

- [Squash: A Debugger for Kubernetes Apps](https://www.youtube.com/watch?v=5TrV3qzXlgI)
- [Getting Started Guide](https://squash.solo.io/overview/)

### Telepresence

[Telepresence](https://www.telepresence.io/) 用双向代理把跑在开发者工作站上的容器与远端 Kubernetes 集群连起来，模拟集群内环境，并提供对 config map 和 secret 的访问。它通过消除「把应用部署到集群」这一步来缩短容器应用开发的迭代时间，并利用本地容器抽象出网络与文件系统接口，让应用看起来就像跑在集群里一样。

带来的影响：

- 可以独立于你选的其他工具使用
- 和 Squash 一起用是可能的，只是 Squash 得用于集群里的 Pod，而常规/本地调试器要用于那个经 Telepresence 连到集群的本地容器
- Telepresence 会引入一些网络延迟
- 它通过一个 side-car 进程——基于 SSH 的 sshuttle——提供连通性
- 还提供一种侵入性更强的依赖注入模式，用 LD\_PRELOAD/DYLD\_INSERT\_LIBRARIES 实现
- 它最常见的使用场景是远端 Kubernetes 集群，但本地集群也能用

更多信息：

- [Telepresence: fast, realistic local development for Kubernetes microservices](https://www.telepresence.io/)
- [Getting Started Guide](https://www.telepresence.io/tutorials/docker)
- [How It Works](https://www.telepresence.io/discussion/how-it-works)

### Ksync

[Ksync](https://github.com/vapor-ware/ksync) 在你的本地机器与跑在 Kubernetes 里的容器之间同步应用代码（以及配置），类似于 OpenShift 里 [oc rsync](https://docs.openshift.com/container-platform/3.9/dev_guide/copy_files_to_container.html) 所做的事。它通过消除构建和部署步骤来缩短应用开发的迭代时间。

带来的影响：

- 它绕过了容器镜像构建和版本控制
- 编译型语言的用户得在 Pod 里跑构建（待确认）
- 双向同步——远端文件会被复制到本地目录
- 每次远端文件系统更新，容器都会被重启
- 没有安全特性——仅用于开发
- 使用了 [Syncthing](https://github.com/syncthing/syncthing)，一个做点对点同步的 Go 库
- 需要在集群里跑一个特权 DaemonSet
- 节点必须使用带 overlayfs2 的 Docker——写作时不支持其他 CRI 实现

更多信息：

- [Getting Started Guide](https://github.com/vapor-ware/ksync#getting-started)
- [How It Works](https://github.com/vapor-ware/ksync/blob/master/docs/architecture.md)
- [Katacoda scenario to try out ksync in your browser](https://www.katacoda.com/vaporio/scenarios/ksync)
- [Syncthing Specification](https://docs.syncthing.net/specs/)

## 动手实战

后面实战环节要用的应用是一个简单的[股市模拟器](https://github.com/kubernauts/dok-example-us)，由两个微服务组成：

- `stock-gen` 微服务用 Go 编写，随机生成股票数据，并通过 HTTP endpoint `/stockdata` 暴露出来。
- 第二个微服务 `stock-con` 是个 Node.js 应用，它消费来自 `stock-gen` 的股票数据流，通过 HTTP endpoint `/average/$SYMBOL` 以移动平均的形式提供聚合结果，另外还有 `/healthz` 健康检查 endpoint。

总体来看，这个应用的默认搭建是这样的：

{{< figure src="/images/posts/kubernetes/208-developing-on-kubernetes/02-app-topology.svg"
    caption="实战用的股市模拟器：stock-gen 生成数据，stock-con 消费并暴露 /average 与 /healthz；三个方案都通过 kubectl port-forward 把 9898 端口转出来，用 watch curl 观察 /healthz 的变化。" >}}

下面我们会针对上面讨论过的工具做一个有代表性的实战：ksync、用本地构建的 Minikube，以及 Skaffold。对每个工具我们都做同样的两件事：

- 搭好相应工具，包括为部署和本地消费 `stock-con` 微服务做准备。
- 做一次代码更新，也就是改动 `stock-con` 微服务里 `/healthz` endpoint 的源码，然后观察更新。

注意目标 Kubernetes 集群我们一直用的是本地 Minikube；如果你想跟着做，ksync 和 Skaffold 也可以对着远端集群使用。

## 实战：ksync

作为准备，先安装 [ksync](https://vapor-ware.github.io/ksync/#installation)，然后执行下面几步来准备开发环境：

```
$ mkdir -p $(pwd)/ksync
$ kubectl create namespace dok
$ ksync init -n dok
```

基础搭好之后，我们就可以让 ksync 的本地客户端 watch 某个 Kubernetes namespace，然后创建一个 spec 来定义我们想同步什么（本地目录 `$(pwd)/ksync` 与容器里的 `/app`）。注意目标 Pod 是通过 selector 参数指定的：

```
$ ksync watch -n dok
$ ksync create -n dok --selector=app=stock-con $(pwd)/ksync /app
$ ksync get -n dok
```

现在部署股票生成端和股票消费端两个微服务：

```
$ kubectl -n=dok apply \
      -f https://raw.githubusercontent.com/kubernauts/dok-example-us/master/stock-gen/app.yaml
$ kubectl -n=dok apply \
      -f https://raw.githubusercontent.com/kubernauts/dok-example-us/master/stock-con/app.yaml
```

两个 Deployment 都创建好、Pod 都跑起来之后，我们把 `stock-con` 服务转发出来供本地消费（在另一个终端会话里）：

```
$ kubectl get -n dok po --selector=app=stock-con  \
                     -o=custom-columns=:metadata.name --no-headers |  \
                     xargs -IPOD kubectl -n dok port-forward POD 9898:9898
```

这样我们应该就能从本机消费 `stock-con` 服务了；做法是定期检查 `healthz` endpoint 的响应，像这样（在另一个终端会话里）：

```
$ watch curl localhost:9898/healthz
```

现在改动 `ksync/stock-con` 目录里的代码，比如更新 [`service.js` 里的 `/healthz` endpoint 代码](https://github.com/kubernauts/dok-example-us/blob/2334ee8fb11f8813370122bd46285cf45bdd4c48/stock-con/service.js#L52)，给 JSON 响应加一个字段，然后观察 Pod 如何被更新、`curl localhost:9898/healthz` 的响应如何变化。整体上最后你应该得到类似这样的结果。

### 实战：用本地构建的 Minikube

下面这些需要 Minikube 已经跑起来，我们会利用 Minikube 内部的 Docker daemon 在本地构建镜像。作为准备，执行：

```
$ git clone https://github.com/kubernauts/dok-example-us.git && cd dok-example-us
$ eval $(minikube docker-env)
$ kubectl create namespace dok
```

现在部署股票生成端和股票消费端两个微服务：

```
$ kubectl -n=dok apply -f stock-gen/app.yaml
$ kubectl -n=dok apply -f stock-con/app.yaml
```

两个 Deployment 都创建好、Pod 都跑起来之后，我们把 `stock-con` 服务转发出来供本地消费（在另一个终端会话里），并检查 `healthz` endpoint 的响应：

```
$ kubectl get -n dok po --selector=app=stock-con  \
                     -o=custom-columns=:metadata.name --no-headers |  \
                     xargs -IPOD kubectl -n dok port-forward POD 9898:9898 &
$ watch curl localhost:9898/healthz
```

现在改动 `stock-con` 目录里的代码，比如更新 [`service.js` 里的 `/healthz` endpoint 代码](https://github.com/kubernauts/dok-example-us/blob/2334ee8fb11f8813370122bd46285cf45bdd4c48/stock-con/service.js#L52)，给 JSON 响应加一个字段。代码改完之后，最后一步是构建一个新容器镜像并触发一次新部署，如下所示：

```
$ docker build -t stock-con:dev -f Dockerfile .
$ kubectl -n dok set image deployment/stock-con *=stock-con:dev
```

整体上最后你应该得到类似这样的结果。

### 实战：Skaffold

要做这个实战，你得先安装 [Skaffold](https://github.com/GoogleContainerTools/skaffold#installation)。装好之后，可以按下面几步准备开发环境：

```
$ git clone https://github.com/kubernauts/dok-example-us.git && cd dok-example-us
$ kubectl create namespace dok
```

现在部署股票生成端（但先不部署股票消费端微服务，那个交给 Skaffold）：

```
$ kubectl -n=dok apply -f stock-gen/app.yaml
```

注意我们最初执行 `skaffold dev` 时遇到了一个认证错误，需要按 [Issue 322](https://github.com/GoogleContainerTools/skaffold/issues/322) 里的说明打一个补丁。本质上就是把 `~/.docker/config.json` 的内容改成：

```
{
   "auths": {}
}
```

接下来，我们不得不稍微修改 `stock-con/app.yaml` 才能让它和 Skaffold 配合工作：

给 `stock-con` 的 Deployment 和 Service 都加上 `namespace` 字段，值为 `dok`。
把容器 spec 的 `image` 字段改成 `quay.io/mhausenblas/stock-con`，因为 Skaffold 会动态管理容器镜像 tag。

改完后的 `app.yaml` 里 stock-con 部分是这样的：

```
apiVersion: apps/v1beta1
kind: Deployment
metadata:
  labels:
    app: stock-con
  name: stock-con
  namespace: dok
spec:
  replicas: 1
  template:
    metadata:
      labels:
        app: stock-con
    spec:
      containers:
      - name: stock-con
        image: quay.io/mhausenblas/stock-con
        env:
        - name: DOK_STOCKGEN_HOSTNAME
          value: stock-gen
        - name: DOK_STOCKGEN_PORT
          value: "9999"
        ports:
        - containerPort: 9898
          protocol: TCP
        livenessProbe:
          initialDelaySeconds: 2
          periodSeconds: 5
          httpGet:
            path: /healthz
            port: 9898
        readinessProbe:
          initialDelaySeconds: 2
          periodSeconds: 5
          httpGet:
            path: /healthz
            port: 9898
---
apiVersion: v1
kind: Service
metadata:
  labels:
    app: stock-con
  name: stock-con
  namespace: dok
spec:
  type: ClusterIP
  ports:
  - name: http
    port: 80
    protocol: TCP
    targetPort: 9898
  selector:
    app: stock-con
```

开始开发之前最后一步是配置 Skaffold。所以，在 `stock-con/` 目录下创建一个 `skaffold.yaml`，内容如下：

```
apiVersion: skaffold/v1alpha2
kind: Config
build:
  artifacts:
  - imageName: quay.io/mhausenblas/stock-con
    workspace: .
    docker: {}
  local: {}
deploy:
  kubectl:
    manifests:
      - app.yaml
```

现在我们准备好开始开发了。在 `stock-con/` 目录里执行：

```
$ skaffold dev
```

上面的命令会触发一次 `stock-con` 镜像构建，然后一次部署。等 `stock-con` 这个 Deployment 的 Pod 跑起来之后，我们再次把 `stock-con` 服务转发出来供本地消费（在另一个终端会话里），并检查 `healthz` endpoint 的响应：

```
$ kubectl get -n dok po --selector=app=stock-con  \
                     -o=custom-columns=:metadata.name --no-headers |  \
                     xargs -IPOD kubectl -n dok port-forward POD 9898:9898 &
$ watch curl localhost:9898/healthz
```

如果你现在改动 `stock-con` 目录里的代码，比如更新 [`service.js` 里的 `/healthz` endpoint 代码](https://github.com/kubernauts/dok-example-us/blob/2334ee8fb11f8813370122bd46285cf45bdd4c48/stock-con/service.js#L52)，给 JSON 响应加一个字段，你应该会看到 Skaffold 察觉到改动，创建一个新镜像并部署它。最终屏幕看起来大概是这样。

到这儿你应该对这些不同工具如何让你在 Kubernetes 上开发应用有了感觉；如果你想进一步了解相关工具或方法，可以看看下面这些资源：

- Shahidh K Muhammed 的博客文章 [Draft vs Gitkube vs Helm vs Ksonnet vs Metaparticle vs Skaffold](https://blog.hasura.io/draft-vs-gitkube-vs-helm-vs-ksonnet-vs-metaparticle-vs-skaffold-f5aa9561f948)（2018-03）
- Gergely Nemeth 的博客文章 [Using Kubernetes for Local Development](https://nemethgergely.com/using-kubernetes-for-local-development/index.html)，聚焦 Skaffold（2018-03）
- Richard Li 的博客文章 [Locally developing Kubernetes services (without waiting for a deploy)](https://hackernoon.com/locally-developing-kubernetes-services-without-waiting-for-a-deploy-f63995de7b99)，聚焦 Telepresence
- Abhishek Tiwari 的博客文章 [Local Development Environment for Kubernetes using Minikube](https://abhishek-tiwari.com/local-development-environment-for-kubernetes-using-minikube/)（2017-09）
- Aymen El Amri 的博客文章 [Using Kubernetes for Local Development — Minikube](https://medium.com/devopslinks/using-kubernetes-minikube-for-local-development-c37c6e56e3db)（2017-08）
- Alexis Richardson 的博客文章 [GitOps - Operations by Pull Request](https://www.weave.works/blog/gitops-operations-by-pull-request)（2017-08）
- Tirumarai Selvan 的演讲稿 [GitOps: Drive operations through git](https://docs.google.com/presentation/d/1d3PigRVt_m5rO89Ob2XZ16bW8lRSkHHH5k816-oMzZo/)，聚焦 Gitkube（2018-03）
- 演讲稿 [Developing apps on Kubernetes](https://speakerdeck.com/mhausenblas/developing-apps-on-kubernetes)，Michael Hausenblas 在 CNCF 巴黎 meetup 上的分享（2018-04）
- YouTube 视频：
  - [TGI Kubernetes 029: Developing Apps with Ksync](https://www.youtube.com/watch?v=QW85Y0Ug3KY)
  - [TGI Kubernetes 030: Exploring Skaffold](https://www.youtube.com/watch?v=McwwWhCXMxc)
  - [TGI Kubernetes 031: Connecting with Telepresence](https://www.youtube.com/watch?v=zezeBAJ_3w8)
  - [TGI Kubernetes 033: Developing with Draft](https://www.youtube.com/watch?v=8B1D7cTMPgA)
- SIG Apps 2018 年 [Kubernetes Application Survey](https://docs.google.com/spreadsheets/d/12ilRCly2eHKPuicv1P_BD6z__PXAqpiaR-tDYe2eudE/edit) 的原始回答

以上就是这篇关于「如何在 Kubernetes 上开发应用」的文章的全部内容，希望你能有所收获；如果你有反馈，或者想指出某个你觉得有用的工具，请通过 Twitter 告诉我们：[Ilya](https://twitter.com/errordeveloper) 和 [Michael](https://twitter.com/mhausenblas)。

> 💡 **译注**：这五个工具真正的分水岭不是「快不快」，而是**它们把哪一层搬到了本地**。ksync 搬的是文件系统（所以绕过镜像构建，代价是容器反复重启、且完全没有安全边界）；Telepresence 搬的是网络栈（本地进程借集群的 DNS 与 Service 访问，因此延迟与依赖注入模式成了代价）；Skaffold 和 Draft 什么都不搬，只把「构建 → 打 tag → 改 Deployment → 等 rollout」这条机械链路自动串起来。为什么这个区分重要？因为它决定了你面对的是**假环境还是真环境**：ksync 与 Skaffold 里你的代码最终确实跑在集群里，只是送达方式不同；而 Telepresence 里应用进程根本没进集群，某些行为（Pod 的 service account、节点本地磁盘、cgroup 限制）在本地是复现不出来的。这也是为什么原文对 Telepresence 特别点出「使用远端集群更常见」——代理模式的价值恰恰在于让你能碰真实依赖。

---

## 总结

1. **先定模式，再挑工具**。四种模式（离线 / 代理 / 实时 / 在线）不是工具分类，而是「你的代码在哪、你的集群在哪」的组合。单人做原型时离线最省事；一旦要接真实的外部数据库、对象存储、负载均衡器，远端集群带来的环境一致性就开始压倒本地便利性。
2. **迭代速度的瓶颈是镜像构建，不是编码**。所以所有工具都在绕这一层：ksync 直接同步文件、Telepresence 用代理把本地容器接进集群，只有 Skaffold/Draft 老老实实保留「构建镜像」这一步，但把后续的部署与 tag 管理自动化。
3. **Skaffold 的定位是「可移植的拼装件」**。它不绑定 CI 厂商、不需要 Docker 或 Kubernetes 插件，构建、推送、部署三段都能替换工具，因此既能从笔记本上用，也能直接用于生产发布——这是它比 Draft 更长寿的设计选择。
4. **调试是独立需求，Squash 解决的是另一件事**。它不加快迭代，而是把 IDE 断点接进集群里的 Pod；代价是特权 DaemonSet，以及镜像里的二进制必须带调试符号。这个前提在优化过的生产镜像里通常不成立，所以它主要用在开发/预发环境。
5. **2018 年的工具已经开始向 GitOps 收敛**。原文末尾列的参考资源里，Alexis Richardson 的 GitOps 文章与 OpenShift S2I 都被点了名，作者也明说 Weave Flux、Gitkube 要留到后续文章——这预示了之后几年「以 git 为唯一事实来源、由集群内控制器拉取变更」成为主流。
6. **三条实战路径的代价可以数出来**。同一个 `/healthz` 改动，ksync 是「保存即生效」但会重启容器；Minikube 本地构建要手动跑 `docker build` + `kubectl set image`；Skaffold 一条 `skaffold dev` 全包，代价是需要先按 Issue 322 处理认证、并把 image 字段换成自己可控的仓库。这条对比比任何功能表都更能说明选型。
