# Kompose：从 Docker Compose 走向 Kubernetes 的工具

> 原文标题：Kompose: a tool to go from Docker-compose to Kubernetes
> 原文链接：https://kubernetes.io/blog/2016/11/kompose-tool-go-from-docker-compose-to-kubernetes/
> 发布日期：2016-11-22
> 原文作者：Sebastien Goasguen（Skippbox）

---

## 核心要点

- Kompose 把 Docker Compose 的多容器应用直接转成 Kubernetes manifest，一条 `kompose up` 就能把应用在集群里跑起来。
- 默认映射是一对一：每个 Compose service 生成一个 Deployment 和一个 Service，也可以通过 flag 改成 ReplicationController、ReplicaSet 或 DaemonSet。
- 项目已捐给 Kubernetes Incubator，并由 Red Hat 的 Tomas Kral、Suraj Deshmukh 与 Google 的 Janet Kuo 参与改进，接入了 SIG-apps 流程。
- 已支持 Compose v2 格式、PersistentVolumeClaim、单 Pod 多容器，以及把 OpenShift 作为目标 provider。
- `convert` 只生成文件、`up` 直接创建资源，二者的区别决定了要不要走 `kubectl create -f` 这一步。

## 导读

这篇要回答的是一个在 2016 年非常现实的问题：团队的应用已经用 Docker Compose 描述好了，想搬到 Kubernetes 上，难道要把 manifest 全部手写一遍？Kompose 给出的答案是自动转换——把 Compose 的 service 逐条映射成 Deployment 与 Service，用一条命令完成迁移。文章用经典的 Guestbook 示例演示了从 `docker-compose up` 到 `kompose up` 的全过程，读完后你能知道它的默认映射规则、可用 flag、以及哪些 Compose 语义在转换时会丢失。

---

在 [Skippbox](http://www.skippbox.com/)，我们开发了 **kompose**——一个把你的 Docker Compose 应用自动转换成 Kubernetes manifest 的工具。它让你用一条 `kompose up` 命令就能在 Kubernetes 集群上启动一个 Compose 应用。我们非常高兴把 kompose 捐给了 [Kubernetes Incubator](https://github.com/kubernetes-incubator)。下面是关于它的简要介绍，以及促使我们开发它的一些动因。

Docker 对开发者来说很棒。它让每个人都能快速上手一个已经打包进 Docker 镜像、并在 Docker registry 上可用的应用。为了构建多容器应用，Docker 开发了 Docker Compose（也叫 Compose）。Compose 接受一份基于 yaml 的多容器应用描述，用一条 `docker-compose up` 就能启动所有需要的容器。但 Compose 只能在本地或 Docker Swarm 集群上工作。

可如果你想用 Swarm 之外的东西呢？比如 Kubernetes。

Compose 格式并不是定义分布式应用的标准。于是你就只能在你选定的容器编排器上把应用 manifest 重写一遍。

我们把 kompose 看作一个绝佳的方式：既能把 Kubernetes 的原则介绍给 Docker 用户，也能让人把应用从 Docker Swarm 轻松迁移到 Kubernetes 上做生产运维。

这个夏天，在 Red Hat 的 Tomas Kral、Suraj Deshmukh 以及 Google 的 Janet Kuo 的帮助下，Kompose 换上了新档位。他们与我们自己的 kompose 首席开发者 Nguyen An-Tu 一起，让 kompose 变得更加令人期待。我们在 SIG-apps 内把 Kompose 提给了 Kubernetes Incubator，并获得了 Kubernetes 社区的批准；现在你可以在 [Kubernetes Incubator](https://github.com/kubernetes-incubator/kompose) 里找到 kompose。

Kompose 现在支持 Docker Compose v2 格式，最近还加了 persistent volume claim，以及单个 Pod 内多个容器。它也可以用来面向 OpenShift 部署，只要指定一个不同于默认 Kubernetes 的 provider。Kompose 现在也进了 Fedora 的软件包，我们期待在接下来几周里看到它进入 CentOS 的发行版。

kompose 是一个单一的 Golang 二进制文件，你可以自行构建，或者从 [GitHub 上的 release](https://github.com/kubernetes-incubator/kompose) 安装。我们跳过构建说明，直接进入示例。

让我们实际跑一遍！

**用 Docker 跑的 Guestbook 应用**

Guestbook 应用已经成为 Kubernetes 的经典示例。在 Docker Compose 格式下，**guestbook** 可以用这样一份极简文件启动：

```
version: "2"

services:

  redis-master:

    image: gcr.io/google\_containers/redis:e2e

    ports:

      - "6379"

  redis-slave:

    image: gcr.io/google\_samples/gb-redisslave:v1

    ports:

      - "6379"

    environment:

      - GET\_HOSTS\_FROM=dns

  frontend:

    image: gcr.io/google-samples/gb-frontend:v4

    ports:

      - "80:80"

    environment:

      - GET\_HOSTS\_FROM=dns
```

它由三个 service 构成。一个 redis-master 节点；一组可以扩缩的 redis-slave，它们通过 DNS 名找到 redis-master；以及一个把自己暴露在 80 端口上的 PHP frontend。最终得到的应用让你可以留短留言，留言保存在 redis 集群里。

要在一个干净的 Docker 主机上用 docker-compose 把它跑起来，执行：

```
$ docker-compose -f docker-guestbook.yml up -d

Creating network "examples\_default" with the default driver

Creating examples\_redis-slave\_1

Creating examples\_frontend\_1

Creating examples\_redis-master\_1
```

到目前为止一切顺利，这就是纯粹的 Docker 用法。现在我们来看看怎么把它搬到 Kubernetes 上，而不用重写任何东西。

**用 'kompose' 跑 Guestbook**

Kompose 目前有三个主要命令：`up`、`down` 和 `convert`。为了简单起见，这里只演示一种用法——把 Guestbook 应用启动起来。

与 docker-compose 类似，我们可以用 `kompose up` 命令指向描述 Guestbook 应用的 Docker Compose 文件。像这样：

```
$ kompose -f ./examples/docker-guestbook.yml up

We are going to create Kubernetes deployment and service for your dockerized application.

If you need more kind of controllers, use 'kompose convert' and 'kubectl create -f' instead.

INFO[0000] Successfully created service: redis-master

INFO[0000] Successfully created service: redis-slave

INFO[0000] Successfully created service: frontend

INFO[0000] Successfully created deployment: redis-master

INFO[0000] Successfully created deployment: redis-slave

INFO[0000] Successfully created deployment: frontend

Application has been deployed to Kubernetes. You can run 'kubectl get deployment,svc' for details.
```

kompose 自动把 Docker Compose 文件转换成了 Kubernetes 对象。默认情况下，它为每个 **compose** service 创建一个 Deployment 和一个 Service。此外，它还自动探测到你当前的 Kubernetes endpoint，并把资源创建在上面。可以用一组 flag 来生成 ReplicationController、ReplicaSet 或 DaemonSet，而不是 Deployment。

就这样！没别的事要做，转换自动完成了。

{{< figure src="/images/posts/kubernetes/122-kompose-tool-go-from-docker-compose-to-kubernetes/01-flow-convert.svg" caption="kompose 的转换是逐条映射：Compose 里的每个 service 对应一套 Deployment 与 Service，生成的产物既可以落盘成文件，也可以直接创建到当前探测到的集群上。" >}}

现在，如果你对 Kubernetes 已经有一点了解，应该熟悉 `kubectl` 这个客户端，可以检查集群上创建了什么。

```
$ kubectl get pods,svc,deployments

NAME                             READY        STATUS        RESTARTS     AGE

frontend-3780173733-0ayyx        1/1          Running       0            1m

redis-master-3028862641-8miqn    1/1          Running       0            1m

redis-slave-3788432149-t3ejp     1/1          Running       0            1m

NAME                             CLUSTER-IP   EXTERNAL-IP   PORT(S)      AGE

frontend                         10.0.0.34    \<none\>        80/TCP       1m

redis-master                     10.0.0.219   \<none\>        6379/TCP     1m

redis-slave                      10.0.0.84    \<none\>        6379/TCP     1m

NAME                             DESIRED      CURRENT       UP-TO-DATE

AVAILABLE   AGE

frontend                         1            1             1            1           1m

redis-master                     1            1             1            1           1m

redis-slave                      1            1             1            1           1m
```

确实，你看到了三个 service、三个 Deployment，以及由此产生的三个 Pod。要快速访问这个应用，在本地访问 *frontend* service，就能享受 Guestbook 应用了——只不过这次是从一个 Docker Compose 文件启动的。

> 💡 **译注**：`kompose up` 与 `kompose convert` 的差别不只是「一步」和「两步」，而是「谁来承担创建的责任」。`up` 会探测当前 kubeconfig 指向的集群并直接创建对象，适合本地或演示环境快速验证；`convert` 只输出文件，让你能先审查、再进 Git、再按自己的流程（GitOps、Helm、CI）应用。生产场景里通常只用 `convert`，因为转换结果需要人工核对——尤其是端口、副本数、环境变量这些 Compose 有、而 Kubernetes 语义略有不同的字段。

希望你通过这次快速浏览对 kompose 有了兴趣。它还有更多令人兴奋的特性，比如创建不同类型的资源、生成 Helm chart，甚至把实验性的 Docker bundle 格式作为输入。可以看看 Lachlan Evenson 关于[结合 Kubernetes 使用 Docker bundle](https://deis.com/blog/2016/push-docker-dab-kubernetes-cluster/) 的博客。要看整体演示，请看我们在 [KubeCon](https://www.youtube.com/watch?v=zqUfPPNVjI8&index=42&list=PLj6h78yzYM2PqgIGU1Qmi8nY7dqn9PCr4) 的演讲。

去 [Kubernetes Incubator](https://github.com/kubernetes-incubator/kompose) 看看 kompose 吧，它会帮你轻松地把 Docker Compose 应用搬到生产环境的 Kubernetes 集群上。

- [下载](http://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 关注 Twitter [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- Kompose 解决的是迁移第一步的机械劳动，而不是语义等价：Compose 的 service 直接被映射成 Deployment + Service，能跑起来，但不等于按 Kubernetes 最佳实践设计。
- 默认一对一映射会带来一些副作用：Compose 里靠 DNS 互相发现的写法，在 Kubernetes 里需要 Service 名与端口配合才能成立，原文的 Guestbook 之所以能直接跑，靠的是两者恰好一致。
- `up` 适合验证、`convert` 适合生产：前者直连当前上下文创建资源，后者把产物交给你审查和纳入版本控制。
- 单 Pod 多容器、PVC、OpenShift provider 这些支持是逐步加进来的，说明 Compose 到 Kubernetes 之间没有无损映射，只能按需补齐。
- 它最容易踩的坑是「以为转换完就迁移完了」：资源限额、健康检查、副本策略这些 Compose 里没有的东西，转换器不会替你凭空造出来。
