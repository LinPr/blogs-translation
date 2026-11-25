# Serverless 开源框架：OpenFaaS、Knative 及其他

> 原文标题：Serverless Open-Source Frameworks: OpenFaaS, Knative, & more
> 原文链接：https://www.cncf.io/blog/2020/04/13/serverless-open-source-frameworks-openfaas-knative-more/
> 发布日期：2020-04-13
> 原文作者：Ran Ribenzaft（Epsagon 联合创始人兼 CTO）

---

## 核心要点

- OpenFaaS 的调用链只有三段：API Gateway 按函数名路由，容器内的 Watchdog 把 HTTP 请求转成进程调用，目标 handler 执行完再原路返回。
- OpenFaaS 的自动扩缩容不是内置的 HPA，而是 Prometheus 采集函数指标、AlertManager 触发告警、Gateway 收到告警后再调编排器增减副本。
- Knative 由 Serving、Eventing、Building 三个组件构成，可以分别安装；底层编排仍交给 Kubernetes，路由与高级负载均衡交给 Istio。
- 两者定位不同：OpenFaaS 是开箱即用的 FaaS 平台，装完就能写函数；Knative 更像「在 Kubernetes 上构建、部署、管理 serverless 工作负载」的一套原语。
- OpenFaaS 的硬伤是冷启动时间取决于语言与镜像提供方、函数生命周期受容器约束；Knative 的硬伤是要自己管容器基础设施，不面向终端用户。

## 导读

这篇回答的是「2020 年前后想在自有 Kubernetes 或 Docker Swarm 上跑 serverless，OpenFaaS 和 Knative 到底差在哪、该怎么选」。作者先用一小节快速过一遍 OpenWhisk、Firecracker、Oracle Fn、Kubeless、Fission，把生态位讲清，然后把 OpenFaaS 和 Knative 的架构、组件职责、安装步骤逐条拆开，最后给出两者的优缺点对照与组合使用的建议。读完你能判断自己的场景该用哪个：如果只是想快点把函数跑起来、少折腾配置，选 OpenFaaS；如果已经重度使用 Kubernetes 与 Istio、想要事件驱动且不被云厂商锁定，看 Knative。

---

本文将讨论上面提到的几个框架，并深入 OpenFaaS 与 Knative，介绍它们的架构、主要组件和基础安装步骤。如果你对这个话题感兴趣、并且打算用开源平台开发 serverless 应用，这篇文章能帮你更好地理解这些方案。

过去几年，serverless 架构的流行度增长很快。这项技术的主要优势是：不需要管理基础设施就能创建并运行应用。换句话说，使用 serverless 架构时，开发者不再需要为运行应用而分配资源、扩缩容、维护服务器，也不用管理数据库与存储系统。他们唯一的职责就是写出高质量的代码。

用于构建 serverless 框架的开源项目有很多（Apache OpenWhisk、IronFunctions、Oracle 的 Fn、OpenFaaS、Kubeless、Knative、Project Riff 等）。而且，由于开源平台让 IT 创新变得可及，很多开发者都对开源方案感兴趣。

## OpenWhisk、Firecracker 与 Oracle Fn

在深入 OpenFaaS 和 Knative 之前，先简要描述这三个平台。

Apache OpenWhisk 是一个用于 serverless 计算的开放云平台，它把云计算资源当作服务来使用。与其他开源项目（Fission、Kubeless、IronFunctions）相比，Apache OpenWhisk 的特点是代码库大、功能质量高、贡献者数量多。但这个平台所依赖的工具过于庞大（CouchDB、Kafka、Nginx、Redis、Zookeeper），给开发者带来不少麻烦。此外，这个平台在安全性方面也不完美。

Firecracker 是 Amazon 推出的虚拟化技术。这项技术以极小的开销提供虚拟机，并支持创建与管理隔离的环境和服务。Firecracker 提供名为 micro VM 的轻量级虚拟机，它用基于硬件的虚拟化技术实现完全隔离，同时在性能与灵活性上达到常规容器的水平。对开发者不便的一点是，这项技术的全部开发都是用 Rust 语言写的，并且使用的是一个被裁剪过、只保留最小组件集的软件环境。为了节省内存、缩短启动时间、提高环境安全性，它启动的是一个改造过的 Linux 内核，其中所有多余的东西都被剔除了；相应地，功能与设备支持也被削减。这个项目在 Amazon Web Services 内部开发，目的是提升 AWS Lambda 与 AWS Fargate 平台的性能与效率。

Oracle Fn 是一个开放的 serverless 平台，它为云系统提供额外一层抽象，以实现 Functions as a Service（FaaS）。与 Oracle Fn 中的其他开放平台一样，开发者在单个函数的层面实现逻辑。与已有的商业 FaaS 平台（如 Amazon AWS Lambda、Google Cloud Functions、Microsoft Azure Functions）不同，Oracle 的方案把自己定位为「没有厂商锁定」。用户可以选择任意云服务商来启动 Fn 基础设施，可以组合不同的云系统，也可以在自己的设备上运行这个平台。

Kubeless 是一套支持在你的集群里部署 serverless 函数的基础设施，它让我们能在 Python、Node.js 或 Ruby 代码里同时响应 HTTP 与事件触发。Kubeless 是一个用 [Kubernetes](https://epsagon.com/blog/development/how-to-guide-debugging-a-kubernetes-application/) 核心功能（如 Deployment、Service、ConfigMap 等）构建的平台。这让 Kubeless 的基础代码量很小，也意味着开发者不必把 Kubernetes 内核里已经存在的那些调度逻辑代码重写一遍。

Fission 是一个在 Kubernetes 之上提供 serverless 架构的开源平台。Fission 的优势之一是它接管了 Kubernetes 中大部分自动扩缩容资源的任务，把你从手动资源管理中解放出来。第二个优势是你不会被绑定到某一个供应商，只要对方支持 Kubernetes 集群（以及你的应用可能提出的其他特定要求），你就可以自由迁移。

## 使用 OpenFaaS 和 Knative 的主要好处

OpenFaaS 和 Knative 是公开可用、免费的开源环境，用于创建与托管 serverless 函数。这些平台让你可以：

- 减少空闲资源。
- 快速处理数据。
- 与其他服务互联。
- 在大量请求密集处理时做负载均衡。

然而，尽管这两个平台以及 serverless 计算整体都有优势，开发者在开始实现之前必须先评估应用的逻辑。这意味着你必须先把逻辑拆成独立的任务，然后才能开始写代码。

为了讲清楚，我们分别来看这两个开源 serverless 方案。

## 用 OpenFaaS 构建和部署 serverless 函数

OpenFaaS 的主要目标是用 Docker 容器简化 serverless 函数，让你能运行复杂而灵活的基础设施。

#### OpenFaaS 的设计与架构

OpenFaaS 的架构基于云原生标准，包含以下组件：API Gateway、Function Watchdog，以及容器编排器 Kubernetes、Docker Swarm、Prometheus 和 Docker。按照下面这张架构图，开发者使用 OpenFaaS 时，流程从安装 Docker 开始，到 Gateway API 结束。

{{< figure src="/images/posts/cncf/060-serverless-open-source-frameworks-openfaas-knative-more/01-openfaas-flow.svg" caption="一次函数调用要穿过 Gateway → 容器内 Watchdog → handler 三层；旁边的 Prometheus/AlertManager 是扩缩容的判断链路，与请求路径并行。" >}}

Gateway 本身不执行函数，它只维护「函数名 → 副本」的路由表；真正把 HTTP 请求翻译成函数调用的是每个容器里的 Watchdog。

#### API Gateway

通过 API Gateway，系统提供到所有函数所在位置的路由，并通过 Prometheus 采集云原生指标。

客户端到函数的路由由 Gateway 统一承担。

#### Function Watchdog

每个容器里都集成一个 Watchdog 组件，用来支撑 serverless 应用，并在用户与函数之间提供统一接口。

Watchdog 接口是 OpenFaaS 的适配层。

Watchdog 的主要任务之一是：把到达 API Gateway 的 HTTP 请求组织好，并调用被选中的那个应用。

#### Prometheus

这个组件让你在任何时刻拿到指标的变化趋势，可以与其他指标做比较、做转换，并以文本或图表的形式查看，全程不用离开 Web 界面的主页。Prometheus 把采集到的指标存在内存里，在达到给定的大小上限或经过一定时间之后再落盘。

> 💡 **译注**：这里说 Prometheus 在 OpenFaaS 里同时扮演两个角色，一是「函数指标的唯一来源」，二是「扩缩容的触发链路起点」。Gateway 把每次调用的调用量、耗时写进 Prometheus，AlertManager 按规则判断某函数是否超过阈值并发出告警，Gateway 收到告警后才去调编排器改副本数。所以 OpenFaaS 的自动扩缩容本质上是「告警驱动的」，规则写错（比如阈值设得太钝）会直接表现为扩容不生效，而不是像 HPA 那样有一个独立的控制器在盯着指标。

Docker Swarm 与 Kubernetes

Docker Swarm 和 Kubernetes 是编排引擎。API Gateway、Function Watchdog 以及一个 Prometheus 实例都运行在这些编排器之上。产品开发建议用 Kubernetes，本地创建函数用 Docker Swarm 更合适。

此外，所有开发出来的函数、微服务和产品都存放在 Docker 容器里，Docker 容器是 OpenFaaS 平台的基础，让开发者和系统管理员能用容器开发、部署、运行 serverless 应用。

### 在 Docker 上安装 OpenFaaS 的要点

OpenFaaS 的 API Gateway 依赖所选 Docker 编排器提供的内置功能。为此，API Gateway 会连接所选编排器对应的插件，把各种函数指标记录到 Prometheus，并基于 Prometheus 通过 AlertManager 发来的告警来扩缩容函数。

举例来说，假设你在 Linux 机器上工作，想用 OpenFaaS 在 Docker 集群的某个节点上写一个简单函数。你只需要按下面的步骤做：

- 安装 Docker CE 17.05 或更新版本。
- 运行 Docker：

```
$ docker run hello-world
```

- 初始化 Docker Swarm：

```
$ docker swarm init
```

- 从 GitHub 克隆 OpenFaaS：

```
git clone https://github.com/openfaas/faas && \
  cd faas && \
  ./deploy_stack.sh
```

- 登录 UI 门户 http://127.0.0.1:8080。

现在 Docker 已经就绪，之后写函数时不必再装一遍。

### 准备用于构建函数的 OpenFaaS CLI

要开发函数，你需要用脚本安装最新版的命令行工具。用 brew 的话是 `$ brew install faas-cli`；用 curl 的话是 `$ curl -sL https://cli.get-faas.com/ | sudo sh`。

### OpenFaaS 支持的多种编程语言

要用 CLI 里的模板创建并部署函数，你几乎可以用任何编程语言写 handler。例如：

- 创建新函数：

```
$ faas-cli new --lang <prog language> <function name>
```

- 生成 stack 文件与目录：

```
$ git clone https://github.com/openfaas/faas \
 cd faas \
 git checkout 0.6.5 \
 ./deploy_stack.sh
```

- 构建函数：

```
$ faas-cli build -f <stack file>
```

- 部署函数：

```
$ faas-cli deploy -f <stack file>
```

### 从 OpenFaaS UI 测试函数

你可以通过 OpenFaaS 用户界面用几种方式快速测试函数，如下所示：

- 打开 OpenFaaS UI：

http://127.0.0.1:8080/ui/

- 使用 curl：

```
$ curl -d "10" http://localhost:8080/function/fib
```

- 使用 UI

乍看之下一切都很简单。但你仍然要处理很多细节，尤其当你必须用 Kubernetes、需要很多函数，或者要给 FaaS 主代码库添加额外依赖的时候。

GitHub 上有一个[完整的 OpenFaaS 开发者社区](https://github.com/openfaas/faas/tree/master/sample-functions)，你也能在那里找到有用的信息。

## OpenFaaS 的优点与缺点

OpenFaaS 简化了系统的构建。修复错误变得更容易，给系统添加新功能也比单体应用快得多。换句话说，OpenFaaS 让你可以在任何时间、任何地点运行任何编程语言的代码。

但它也有缺点：

- 某些编程语言的冷启动时间很长。
- 容器启动时间取决于提供方。
- 函数的生命周期有限，这意味着并非所有系统都能按 Serverless 的方式工作。（使用 OpenFaaS 时，计算容器无法长期把可执行的应用代码保存在内存里。平台会自动创建并销毁它们，因此无法保持无状态。）

> 💡 **译注**：「冷启动」在这里之所以被单独列为缺点，是因为 OpenFaaS 的伸缩粒度是容器而不是进程：缩容到零之后，下一次调用必须等 Docker/Kubernetes 拉起容器、加载镜像、启动 Watchdog、再启动 handler，这几步串起来就是延迟。镜像越大、语言运行时越重（JVM 尤其明显），这段时间越长；而商业 FaaS 平台通常会用预热池把这段延迟藏起来，自建方案没有这层缓冲。

## 用 Knative 部署和运行函数

Knative 让你可以开发并部署基于容器的 server 应用，并且能在云厂商之间方便地迁移。Knative 是一个刚开始流行、但今天已经让开发者非常感兴趣的开源平台。

### Knative 的架构与组件

Knative 架构由 Building、Eventing 和 Serving 三个组件构成。

{{< figure src="/images/posts/cncf/060-serverless-open-source-frameworks-openfaas-knative-more/02-knative-layers.svg" caption="Building、Serving、Eventing 是三层职责划分，不是一条调用流水线；三者可独立安装，容器调度仍由 Kubernetes 负责。" >}}

#### Building

Knative 的 Building 组件负责确保集群内的容器构建可以直接从源码启动。这个组件基于已有的 Kubernetes 原语工作，并对它们做扩展。

#### Eventing

Knative 的 [Eventing 组件](https://github.com/knative/eventing)负责通用的事件订阅、投递与事件管理，并在松耦合的架构组件之间建立通信。此外，这个组件还允许你对服务端的负载做弹性伸缩。

#### Serving

Serving 组件的主要目标是支撑 serverless 应用与功能的部署、从零开始的自动扩缩容、为 Istio 组件做路由与网络编程，以及已部署代码与配置的快照。Knative 用 Kubernetes 作为编排器，由 Istio 承担查询路由与高级负载均衡的职责。

### 用 Knative 写最简单函数的例子

你可以用几种方法在 Knative 上创建 server 应用。具体选哪种取决于你已有的技能，以及你对各种服务的使用经验，包括 Istio、Gloo、Ambassador、Google（尤其是 Kubernetes Engine）、IBM Cloud、Microsoft Azure Kubernetes Service、Minikube 和 Gardener。

你只需要为 Knative 的每个组件选择对应的安装文件。三个必需组件的主要安装文件链接如下：

|  |  |
| --- | --- |
| **Serving 组件** | [https://github.com/knative/serving/releases/download/v0.7.0/serving.yaml](https://github.com/knative/serving/releases/download/v0.7.0/serving.yaml) [https://github.com/knative/serving/releases/download/v0.7.0/monitoring.yaml](https://github.com/knative/serving/releases/download/v0.7.0/monitoring.yaml) |
| **Building 组件** | [https://github.com/knative/build/releases/download/v0.7.0/build.yaml](https://github.com/knative/build/releases/download/v0.7.0/build.yaml) |
| **Eventing 组件** | [https://github.com/knative/eventing/releases/download/v0.7.0/release.yaml](https://github.com/knative/eventing/releases/download/v0.7.0/release.yaml) [https://github.com/knative/eventing/releases/download/v0.7.0/eventing.yaml](https://github.com/knative/eventing/releases/download/v0.7.0/eventing.yaml) |

这些组件各自都有一组对象来描述。关于这些组件的语法与安装的更详细信息，可以在 [Knative 自己的开发站点](https://knative.dev/docs/)上找到。

## Knative 的优点与缺点

Knative 有不少优点。与 OpenFaaS 一样，Knative 让你用容器创建 serverless 环境。这反过来让你得到一个本地的事件驱动架构，不受公有云服务的限制。Knative 还能自动化容器构建过程，从而提供自动扩缩容。因此，serverless 函数的容量基于预定义的阈值和事件处理机制。

此外，Knative 让你可以在内部、在云上或者在第三方数据中心创建应用。这意味着你不会被绑定到任何一家云厂商。而且由于它基于 Kubernetes 和 Istio 运行，Knative 的采用率和采用潜力都更高。

Knative 的一个主要缺点是必须自行管理容器基础设施。简单说，Knative 并不面向终端用户。但也正因为如此，市面上出现了更多商业托管的 Knative 方案，比如 Google Kubernetes Engine 以及 IBM Cloud Kubernetes Service 的 Managed Knative。

## 结论

尽管开源 serverless 平台越来越多，OpenFaaS 和 Knative 仍会继续在开发者中获得青睐。值得注意的是，这两个平台不容易直接比较，因为它们是为不同任务设计的。

与 OpenFaaS 不同，Knative 不是一套完整的 serverless 平台，它更适合被定位为创建、部署和管理 serverless 工作负载的平台。不过从配置与维护的角度看，OpenFaaS 更简单。用 OpenFaaS 不需要像 Knative 那样把各个组件分别安装，而且如果所需组件已经装好，你也不必为了新开发去清理之前的设置和资源。

不过如前所述，OpenFaaS 的一个显著缺点是容器启动时间取决于提供方，而 Knative 不绑定任何单一云方案供应商。基于两者的优缺点，组织也可以选择把 Knative 与 OpenFaaS 一起用，以有效达成不同的目标。

## 总结

- OpenFaaS 的价值在于「少折腾」：一条 `deploy_stack.sh` 就能在 Docker Swarm 或 Kubernetes 上跑起来，函数用任意语言写 handler，剩下的路由、指标、扩缩容都由 Gateway + Watchdog + Prometheus 这条链路接管。
- 但这条链路是「告警驱动」的，Prometheus 采集、AlertManager 判断、Gateway 执行三步任一环节配置不到位，扩缩容就不会生效——排查时应该从告警规则看起，而不是先怀疑函数代码。
- Knative 的三个组件是分层职责而非一条流水线：Building 管源码到镜像，Serving 管部署与路由，Eventing 管事件连接，可以只装其中一两个。
- 选型的分界线是「你要不要管基础设施」：不想管、且能接受冷启动与容器生命周期限制，选 OpenFaaS；已经在 Kubernetes + Istio 上、需要事件驱动与云厂商无关性，选 Knative。
- 容易踩的坑是两者的「自动扩缩容」语义并不相同：OpenFaaS 按告警触发、粒度是容器副本，Knative Serving 按请求并发从零扩起，用同一套压测指标去评估两者会得出误导性的结论。
