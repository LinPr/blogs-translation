# k3d 入门：在 Docker 里跑 K3s

> 原文标题：Introduction to k3d: Run K3s in Docker
> 原文链接：https://www.cncf.io/blog/2021/03/16/introduction-to-k3d-run-k3s-in-docker/
> 发布日期：2021-03-16
> 原文作者：Thorsten Klein

---

## 核心要点

- k3d 用 Docker 容器充当 K3s 节点，所以只要装了 Docker，一台机器上就能同时跑多个 K3s 集群、每个集群多个 server/agent 节点。
- K3s 是 CNCF 认证的轻量 Kubernetes 发行版（Sandbox 项目），单个二进制、内存占用低于 512MB。
- 截至 k3d v4.0.0（2021 年 1 月），它覆盖集群与节点的增删启停、内置 registry 管理、Kubeconfig 管理、本地镜像导入。
- `k3d cluster create` 一条命令默认只起 2 个容器（1 个 server + 1 个 serverlb），加上 `--servers 3 --agents 2` 则是 6 个。
- 创建多个 server 时 K3s 会自动带上 `--cluster-init`，把后端存储从 SQLite 换成 etcd——这是"高可用"和"单机玩玩"的分界线。
- 主场景是本地开发（替代 docker-compose 与生产 Kubernetes 之间的落差），也用于 CI 里临时起集群跑集成测试，用完整个删掉、不用操心残留。

## 导读

k3d 解决的问题很具体：本地想要一个和生产形态接近、却能随手删掉的 Kubernetes。它不去模拟 Kubernetes，而是把 K3s 塞进 Docker 容器——于是"集群"变成了一组可以 `create`/`delete` 的容器。这篇文章按"是什么、能干什么、给谁用、怎么用"四段展开，给出命令行、配置文件和三种创建方式，并解释了几个容易被忽略的默认行为：集群名默认 `k3s-default`、Kubeconfig 自动合并、多 server 时换 etcd。读完你能判断 k3d 是否适合你的开发/CI 流程，并且能读懂那条带五个 flag 的典型命令里每个参数在改什么。

---

在这篇博文里，我们要聊 k3d——一个让你在任何装了 Docker 的机器上跑一次性 Kubernetes 集群的工具。我猜你会有哪些疑问，那就直接开始吧！

## k3d 是什么？

k3d 是一个小程序，用来在 Docker 里运行 [K3s](https://k3s.io/) 集群。K3s 是一个轻量、通过 CNCF 认证的 Kubernetes 发行版，属于 Sandbox 项目。它面向低资源环境设计，以单个二进制形式分发，内存占用低于 512MB。想进一步了解 K3s，可以去看[文档](https://rancher.com/docs/k3s/latest/en/)，或者这篇[博文](https://rancher.com/blog/2019/2019-02-26-introducing-k3s-the-lightweight-kubernetes-distribution-built-for-the-edge/)和[视频](https://www.youtube.com/watch?v=hMr3prm9gDM)。

k3d 使用一个由 [K3s 仓库](https://github.com/rancher/k3s)构建的 [Docker 镜像](https://hub.docker.com/r/rancher/k3s/tags)，在任何装有 Docker 的机器上用容器拉起多个 K3s 节点。这样一来，一台物理机（或虚拟机，我们称之为 Docker Host）就能同时运行多个 K3s 集群，每个集群里各有多个 server 与 agent 节点。

## k3d 能做什么？

截至 2021 年 1 月发布的 k3d v4.0.0 版本，k3d 的能力可以归结为下面几项：

- 创建 / 停止 / 启动 / 删除 / 扩容 / 缩容 K3s 集群（以及单个节点）
  - 通过命令行 flag
  - 通过配置文件
- 管理并操作可供集群使用的容器镜像仓库（registry）
- 管理各集群的 Kubeconfig
- 把本地 Docker daemon 里的镜像导入到集群内运行的容器运行时

显然远不止这些，每一项都可以做非常细粒度的调整。

## k3d 用来干什么？

k3d 的主要场景是本地 Kubernetes 开发——麻烦少、资源占用低。k3d 最初开发的意图，是给开发者一个简单工具，能在自己的开发机上跑一个轻量 Kubernetes 集群，从而在接近生产的环境里获得快速迭代（而不是本地跑 docker-compose、生产上跑 Kubernetes 那种落差）。

随着时间推移，k3d 也演变成运维人员用来在隔离环境里验证某些 Kubernetes（尤其是 K3s）特性的工具。比如用 k3d 很容易创建多节点集群，在上面部署点东西，然后直接停掉一个节点，看 Kubernetes 如何反应、是否会把你应用重新调度到其它节点。

此外，你也可以在持续集成系统里用 k3d：快速拉起集群、部署测试栈、跑集成测试，跑完把整个集群下线。不用操心正经的清理，也不用担心残留。

我们还提供了 `k3d-dind` 镜像（就像电影《盗梦空间》里的梦中梦中梦，我们这里是容器中的容器中的容器）。用它你可以造一个 docker-in-docker 环境，在里面跑 k3d，再由 k3d 在 Docker 里拉起 K3s 集群。也就是说，你的 Docker 宿主上只跑一个容器（k3d-dind），而它内部跑着整个 K3s/Kubernetes 集群。

## 我该怎么用 k3d？

1. [安装 k3d](https://k3d.io/#installation)（以及 [kubectl](https://kubernetes.io/docs/tasks/tools/install-kubectl/)，如果你想用它）
   **注意**：要跟着本文操作，请至少使用 k3d v4.1.1
2. 试试下面任意一个示例，或者用文档、CLI 帮助文本自己摸索（`k3d [command] --help`）

### "简单"的方式

```
k3d cluster create
```

这一条命令会拉起一个 K3s 集群，包含两个容器：一个 Kubernetes control-plane 节点（server），以及它前面的一个负载均衡器（serverlb）。它把这两个容器放进一个专用 Docker 网络，并把 Kubernetes API 暴露在 Docker 宿主上一个随机挑中的空闲端口上。它还在后台创建一个命名 Docker volume，为后续导入镜像做准备。

默认情况下，如果你不提供名字参数，集群会被命名为 `k3s-default`，容器会以 `k3d-<-role>-<#>` 的形式出现，所以在这个例子里就是 `k3d-k3s-default-serverlb` 和 `k3d-k3s-default-server-0`。

k3d 会等到一切就绪，从集群里取出 Kubeconfig 并合并进你的默认 Kubeconfig（通常是 `$HOME/.kube/config`，或者你的 `KUBECONFIG` 环境变量指向的任何路径）。

别担心，这个行为也可以调整。

用 `kubectl` 看看你刚才创建了什么、有哪些节点：`kubectl get nodes`。

k3d 也提供了一些命令来列出你的产物：`k3d cluster|node|registry list`。

### "简单但讲究"的方式

`k3d cluster create mycluster --api-port 127.0.0.1:6445 --servers 3 --agents 2 --volume '/home/me/mycode:/code@agent[*]' --port '8080:80@loadbalancer'`

这一条命令会拉起一个含六个容器的 K3s 集群：

- 1 个负载均衡器
- 3 个 server（control-plane 节点）
- 2 个 agent（旧称 worker 节点）

用 `--api-port 127.0.0.1:6445`，你告诉 k3d 把 Kubernetes API 端口（内部是 `6443`）映射到 `127.0.0.1`/localhost 的 `6445` 端口。这意味着你的 Kubeconfig 里会有这样一条连接串：`server: https://127.0.0.1:6445`，用来连这个集群。

这个端口是从负载均衡器映射到宿主系统的。从那里，请求会被代理到你的 server 节点，实际上模拟了生产搭建——生产里 server 节点也可能挂掉，你会希望故障转移到另一个 server。

`--volume /home/me/mycode:/code@agent[*]` 把你本地目录 `/home/me/mycode` 绑定挂载到所有 agent 节点（`[*]`）内的 `/code` 路径。把 `*` 换成索引（这里是 0 或 1）就可以只挂到其中某一个。

这个告诉 k3d 该把卷挂到哪些节点的说明叫"node filter"，它也被用于其它 flag，比如做端口映射的 `--port`。

{{< figure src="/images/posts/cncf/112-introduction-to-k3d-run-k3s-in-docker/02-topology.svg"
    caption="一条 create 命令产出的容器拓扑：serverlb 对外暴露 API 与 ingress 端口，server 组承载 control-plane，agent 组跑业务负载。" >}}

这样，`--port '8080:80@loadbalancer'` 把你本地宿主的 `8080` 端口映射到负载均衡器（serverlb）上的 `80` 端口，可用于把 HTTP ingress 流量转发进集群。举个例子，你现在可以往集群里部署一个 Web 应用（Deployment），通过 Ingress 以 `myapp.k3d.localhost` 这样的域名对外暴露（Service）。

然后（前提是已经设置好把该域名解析到你本地宿主 IP），你就可以把浏览器指向 `http://myapp.k3d.localhost:8080` 访问你的应用。流量从你的宿主出发，经过 Docker 桥接接口到达负载均衡器，再从那里被代理进集群，经由 Ingress 和 Service 抵达你的应用 Pod。

{{< figure src="/images/posts/cncf/112-introduction-to-k3d-run-k3s-in-docker/01-traffic.svg"
    caption="入站流量路径：宿主 8080 → Docker 桥接 → serverlb 的 80 → Ingress 按域名路由 → Service → Pod。" >}}

**注意**：你必须设置某种机制把 `myapp.k3d.localhost` 解析到你本地宿主 IP（`127.0.0.1`）。最常见的方式是在 `/etc/hosts` 文件（Windows 上是 `C:\Windows\System32\drivers\etc\hosts`）里加一条形如 `127.0.0.1 myapp.k3d.localhost` 的记录。但这不支持通配符条目（`*.localhost`），用久了会有点麻烦，所以你可以看看 [`dnsmasq`（MacOS/UNIX）](https://en.wikipedia.org/wiki/Dnsmasq)或 [`Acrylic`（Windows）](https://stackoverflow.com/a/9695861/6450189)这类工具来减轻负担。

**提示**：在某些系统上（至少包括 SUSE Linux 和 openSUSE 在内的 Linux 发行版）可以安装 `libnss-myhostname` 包，让 `*.localhost` 域名自动解析到 `127.0.0.1`——如果你更愿意通过 Ingress 测试（那需要设置域名），这样就不必折腾 `/etc/hosts` 了。

这里有一点值得注意：如果你创建了不止一个 server 节点，K3s 会被传入 `--cluster-init` flag，这意味着它会用 etcd 替换内部的 datastore（默认是 SQLite）。

> 💡 **译注**：为什么多 server 就必须换 etcd？默认的 SQLite datastore 是进程内嵌的，只属于单个 K3s server 进程，另一个 server 节点根本读不到同一份数据，也就无从谈一致性。etcd 是独立的、带 Raft 共识的分布式 KV 存储，多个 server 可以连同一套 etcd 做选主与写入，这才是 control-plane 高可用的前提。反过来说，单 server 的 k3d 集群用 SQLite 完全够，也省资源——所以"要不要 etcd"其实是"要不要 >1 个 server"的直接后果。

### "配置即代码"的方式

从 k3d v4.0.0（2021 年 1 月）起，我们支持用配置文件把原先通过命令行 flag 做的所有配置都变成代码（很快可能还会支持更多）。截至本文写作时，用于校验配置文件的 JSON-Schema [可以在仓库里找到](https://github.com/rancher/k3d/blob/092f26a4e27eaf9d3a5bc32b249f897f448bc1ce/pkg/config/v1alpha2/schema.json)。

下面是一个配置文件的例子：

```
# k3d configuration file, saved as e.g. /home/me/myk3dcluster.yaml
apiVersion: k3d.io/v1alpha2 # this will change in the future as we make everything more stable
kind: Simple # internally, we also have a Cluster config, which is not yet available externally
name: mycluster # name that you want to give to your cluster (will still be prefixed with `k3d-`)
servers: 1 # same as `--servers 1`
agents: 2 # same as `--agents 2`
kubeAPI: # same as `--api-port 127.0.0.1:6445`
 hostIP: "127.0.0.1"
 hostPort: "6445"
ports:
 - port: 8080:80 # same as `--port 8080:80@loadbalancer
 nodeFilters:
 - loadbalancer
options:
 k3d: # k3d runtime settings
   wait: true # wait for cluster to be usable before returining; same as `--wait` (default: true)
   timeout: "60s" # wait timeout before aborting; same as `--timeout 60s`
 k3s: # options passed on to K3s itself
   extraServerArgs: # additional arguments passed to the `k3s server` command
     - --tls-san=my.host.domain
   extraAgentArgs: [] # addditional arguments passed to the `k3s agent` command
 kubeconfig:
   updateDefaultKubeconfig: true # add new cluster to your default Kubeconfig; same as `--kubeconfig-update-default` (default: true)
   switchCurrentContext: true # also set current-context to the new cluster's context; same as `--kubeconfig-switch-context` (default: true)
```

假设我们把它保存为 `/home/me/myk3dcluster.yaml`，就可以用它来配置一个新集群：

`k3d cluster create --config /home/me/myk3dcluster.yaml`

注意你仍然可以额外传参数或 flag，它们会优先生效（或者与配置文件里的内容合并）。

## 用 k3d 还能做什么？

k3d 的用法还可以更多，包括：

- 创建集群时同时创建一个由 k3d 管理的容器 **registry**
- 用该集群做带**热代码重载**的快速开发
- 把 k3d 与 `Tilt`、`Skaffold` 等开发工具组合使用
  - 两者都能利用 `k3d image import` 导入镜像的能力
  - 两者也都可以改用 k3d 管理的 registry 来加速开发循环
- 在 CI 系统里用 k3d（我们有一个 [PoC](https://github.com/iwilltry42/k3d-demo/blob/main/.drone.yml)）
- 用这个很棒的[社区维护的 vscode 扩展](https://github.com/inercia/vscode-k3d)把它接进 vscode 工作流
- 用它来[搭建 K3s 高可用](https://rancher.com/blog/2020/set-up-k3s-high-availability-using-k3d)

你可以在[这个 demo 仓库](https://github.com/iwilltry42/k3d-demo)里用准备好的脚本自己试这些，或者看我们在[某次 meetup](https://www.youtube.com/watch?v=d9JRb4fk5ag&feature=youtu.be) 上的演示。

除此之外，请记住 k3d 是一个[社区驱动](https://github.com/rancher/k3d/blob/main/CONTRIBUTING.md)的项目，所以我们随时欢迎你在 [Issues](https://github.com/rancher/k3d/issues)、[Pull Requests](https://github.com/rancher/k3d/issues)、[Discussions](https://github.com/rancher/k3d/discussions) 和 [Slack](https://slack.rancher.io/) 上找我们！

准备好试试 k3d 了吗？[从下载 K3s 开始](https://github.com/k3s-io/k3s/releases)。

---

## 总结

- **k3d 不是另一个 Kubernetes 发行版**，它是 K3s 的容器化包装：节点即容器，所以"起一个集群"等价于"起几个容器"，`k3d cluster delete` 就是干净下线。
- **默认行为要记住三条**：名字默认 `k3s-default`、容器名形如 `k3d-<cluster>-<role>-<#>`、Kubeconfig 自动合并进 `$HOME/.kube/config` 并切换 context 到新集群。原有集群的 context 会被顶掉，别在 CI 和本地共用同一份 Kubeconfig 时忽略这一点。
- **node filter（`@loadbalancer`、`@server[*]`、`@agent[0]`）是 k3d 的核心语法**，`--volume` 与 `--port` 都靠它指定挂载/映射到哪一类节点，写错方括号里的索引，卷就挂到了你以为不是的地方。
- **多 server 会自动切换到 etcd**，这是高可用的前提，也意味着资源开销上升；单机开发场景留 1 个 server 就好。
- **Ingress 走通需要 DNS 配合**：k3d 只负责端口映射，`myapp.k3d.localhost` 解析到 `127.0.0.1` 得自己解决（`/etc/hosts`、`dnsmasq` 或 `libnss-myhostname`）。
- **适合的边界**：本地开发和 CI 集成测试很合适；但它是开发/测试工具，不是生产方案——没有真实的多机故障域，也别拿它验证网络性能。
