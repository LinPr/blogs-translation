# Fission：为 Kubernetes 提供 Serverless 函数即服务

> 原文标题：Fission: Serverless Functions as a Service for Kubernetes
> 原文链接：https://kubernetes.io/blog/2017/01/fission-serverless-functions-as-service-for-kubernetes/
> 发布日期：2017-01-30
> 原文作者：Soam Vasani（Platform9 Systems）

---

## 核心要点

- Fission 是一个构建在 Kubernetes 之上的 FaaS / Serverless 函数框架，让用户用函数直接创建 HTTP 服务，在源码层面工作、多数情况下屏蔽容器镜像。
- 采用「环境镜像 + 动态加载器」的混合方案：镜像里预置语言运行时与常用依赖，函数代码在运行时被拷进容器动态加载，用户通常不必自己构建镜像。
- 冷启动靠「预热容器池」压到约 100ms 量级（NodeJS / Python），做法是不新建容器，而是复用池中已运行的实例。
- 架构拆成三个微服务：Controller（保存函数、路由、触发器、环境镜像）、Pool Manager（空闲容器池与函数加载、空闲回收）、Router（HTTP 入口，按需向 Pool Manager 申请实例）。
- 当时（2017 年 1 月）仍是 early alpha，一个函数对应一个容器，多实例自动伸缩与一 Pod 承载多函数都还在路线图上。

## 导读

这篇文章回答的问题是：在 Kubernetes 上做 FaaS，究竟该把哪一层交给 Kubernetes、哪一层自己实现？Fission 的选择是——容器编排、调度、网络全部让 Kubernetes 负责，自己只做「把函数变成服务」和「管理这些服务的生命周期」两件事，并把复用已运行容器作为压制冷启动的核心手段。文章从设计取舍（源码级接口还是镜像级接口）一路讲到 Router、Pool Manager、Controller 的请求路径，最后给出当时的 roadmap。读完后你能理解 2017 年前后 Serverless on Kubernetes 的典型工程取舍，也能看清「冷启动」为什么本质上是资源利用率与延迟之间的一笔交易。

---

[Fission](https://github.com/fission/fission) 是一个构建在 Kubernetes 之上的 Functions as a Service（FaaS）/ Serverless 函数框架。

Fission 让你可以轻松地用函数在 Kubernetes 上创建 HTTP 服务。它在源码层面工作，并且在大多数情况下把容器镜像屏蔽掉了。它还降低了 Kubernetes 的学习曲线——你不需要对 Kubernetes 了解太多，也能做出有用的服务。

使用 Fission 时，你只需创建函数，然后用一个 CLI 把它们添加进去。你可以把函数关联到 HTTP 路由、Kubernetes 事件或其它触发器上。Fission 目前支持 NodeJS 和 Python。

函数在触发器被触发时才会被调用，并且只在运行时消耗 CPU 和内存。空闲的函数不消耗任何资源，占用的只有存储。

**为什么要在 Kubernetes 上做一个 FaaS 框架？**

我们认为，业界需要一个能跑在多样基础设施上的 FaaS 框架，无论是公有云还是本地机房。接下来我们得决定：是从零开始自己写，还是构建在已有的编排系统之上。答案很快就清楚了——我们不该从零开始，否则最终只是把集群管理、调度、网络管理等等重新发明一遍。

Kubernetes 提供了一个强大而灵活的编排系统，一套完整的 API，背后还有强大且仍在成长的社区。构建在它之上意味着 Fission 可以把容器编排的功能留给 Kubernetes，自己专注于 FaaS 特性。

我们不想单独搞一个 FaaS 集群的另一个原因是：FaaS 只有与其它基础设施配合才最有用。举例来说，它可能很适合作一个小型 REST API，但它需要与其它服务配合来存储状态。FaaS 也非常适合作为事件处理器，去处理来自存储、数据库以及 Kubernetes 自身的通知。而 Kubernetes 正是让这些服务得以互操作的好平台。

**部署与使用 Fission**

Fission 可以用一条 `kubectl create` 命令安装：具体步骤见[项目 README](https://github.com/fission/fission#get-and-run-fission-minikube-or-local-cluster)。

下面是你写一个 "hello world" HTTP 服务的方式：

```
$ cat > hello.py

def main(context):

   print "Hello, world!"

$ fission function create --name hello --env python --code hello.py --route /hello

$ curl http://<fission router>/hello

Hello, world!
```

把函数加载进容器、把请求路由到它等等这些事情，都由 Fission 负责。下一节我们会讲得更细。

**Fission 在 Kubernetes 上如何实现**

从核心上说，一个 FaaS 框架必须做两件事：（1）把函数变成服务；（2）管理这些服务的生命周期。

达成这两个目标有很多种方式，每一种都有不同的取舍。框架应该在源码层面工作，还是在 Docker 镜像层面工作（或者像 "buildpacks" 那样介于两者之间）？函数第一次运行时可接受的额外开销是多少？这里做出的选择会影响平台灵活性、易用性、资源占用与成本，当然还有性能。

**打包、源码与镜像**

我们的目标之一是让新用户能非常容易地上手 Fission。我们选择在源码层面工作，这样用户就不必去处理构建容器镜像、把镜像推到 registry、管理 registry 凭据、镜像版本管理等等事情。

然而，容器镜像是打包应用最灵活的方式。一个纯源码级的接口无法让用户打包二进制依赖，举例来说就做不到。

所以 Fission 采用了混合方案——容器镜像里带一个用于函数的动态加载器。这个方案让大多数用户能纯粹在源码层面使用 Fission，同时在需要时又能自定义容器镜像。

这些镜像在 Fission 里被称为 "environment images"，它们包含该语言的运行时（如 NodeJS 或 Python）、一组常用依赖，以及一个用于函数的动态加载器。如果这些依赖对用户正在写的函数来说够用，就不需要重新构建镜像。否则，可以修改依赖列表并重建镜像。

这些环境镜像也是 Fission 中唯一与语言相关的部分。它们对框架的其余部分呈现统一接口。这个设计让 Fission 可以很容易地扩展到更多语言。

**冷启动性能**

Serverless 函数的目标之一是：只在运行时才占用 CPU / 内存资源。这优化了函数的资源成本，但代价是从空闲状态启动时会有一些性能开销（也就是「冷启动」开销）。

冷启动开销在很多场景中都很重要。特别是在交互式用例里——比如 Web 应用或移动应用，用户正等着操作完成——几秒钟的冷启动延迟是不可接受的。

为了优化冷启动开销，Fission 会为每种环境维护一个正在运行的容器池。当一个函数请求进来时，Fission 不必部署新容器——它只需挑一个已经在运行的容器，把函数拷进去、动态加载，再把请求路由到那个实例。这个过程的开销对 NodeJS 和 Python 函数来说在 100ms 量级。

> 💡 **译注**：为什么「预热容器池」能把冷启动从数秒压到 100ms？因为函数框架真正的耗时大头不在执行函数本身，而在容器拉起、镜像拉取、进程初始化这几步「慢路径」；这些事一旦提前在池里做完，请求到来时只剩「拷代码 + 动态加载」这一步内存操作。代价则是池里那些空闲容器依然占着内存和镜像空间——这正是标题所说「只在运行时消耗资源」的一个有意让步：为了实现毫秒级响应，宁可让一部分资源处于待命状态。

**Fission 在 Kubernetes 上如何工作**

Fission 被设计成一组微服务。Controller 跟踪函数、HTTP 路由、事件触发器与环境镜像。Pool Manager 管理空闲环境容器的池子、把函数加载进这些容器，以及在函数实例空闲时把它们杀掉。Router 接收 HTTP 请求并把它们路由到函数实例，必要时向 Pool Manager 申请一个实例。

Controller 对外提供 fission API，其它所有组件都 watch Controller 来获取更新。Router 以 Kubernetes Service 的形式暴露，类型是 LoadBalancer 或 NodePort，取决于 Kubernetes 集群托管在哪里。

Router 收到请求时，先查一份缓存，看这个请求是否已经有可以路由过去的服务。如果没有，它就查出这个请求对应的函数，并向 poolmgr 申请一个实例。poolmgr 持有一个空闲 Pod 池；它挑一个，把函数加载进去（方式是向 Pod 里的 sidecar 容器发一个请求），再把该 Pod 的地址返回给 Router。Router 把请求代理到这个 Pod。这个 Pod 会被缓存起来服务后续请求，如果它空闲了几分钟，就会被杀掉。

{{< figure src="/images/posts/kubernetes/135-fission-serverless-functions-as-service-for-kubernetes/01-request-path.svg" caption="Router 命中缓存就直接代理；未命中才向 Pool Manager 申请实例，由 sidecar 把函数加载进已运行的 Pod，加载开销因此收敛到约 100ms。" >}}

（目前 Fission 一个函数对应一个容器；自动伸缩到多个实例计划在后续版本提供。把函数 Pod 复用来承载多个函数也在计划中，适用于对隔离性没有要求的场景。）

**Fission 的用例**

**Bots、Webhook、REST API**
Fission 很适合用来做小型 REST API、实现 webhook，以及为 Slack 或其它服务写聊天机器人。

作为一个简单 REST API 的例子，我们做了一个小的留言板（guestbook）应用：它用函数来读写留言板，并与一个 redis 实例配合来记录状态。你可以在 [Fission 的 GitHub 仓库](https://github.com/fission/fission/tree/master/examples/python/guestbook)里找到这个应用。

这个应用包含两个端点——GET 端点从 redis 列出留言条目并渲染成 HTML。POST 端点向 redis 的留言列表添加一条新条目。就这么简单：没有 Dockerfile 要维护，更新应用只是调用一下 fission function update。

**处理 Kubernetes 事件**
Fission 也支持基于 Kubernetes watch 来触发函数。举例来说，你可以设置一个函数去 watch 某个 namespace 下所有匹配某个 label 的 Pod。这个函数会在它的 context 里收到序列化后的对象以及 watch 事件类型（added / removed / updated）。

这些事件处理函数可以用来做简单的监控——比如每当集群里新增一个 Service，就发一条 Slack 消息。也有更复杂的用例，比如通过 watch Kubernetes 的 Third Party Resources 来写一个自定义 controller。

**状态与路线图**

Fission 目前（2017 年 1 月）还处于 early alpha。它还没准备好用于生产环境。我们在寻找早期采用者和反馈。

Fission 接下来会做什么？我们正在让 Kubernetes 上的 FaaS 更方便、更易用、更容易集成。未来几个月我们会加入单元测试支持、与 Git 的集成、函数监控与日志聚合。我们也在做与其它事件来源的集成。

创建更多语言环境也在进行中。目前支持 NodeJS 和 Python。C# .NET 的初步支持由 Klavs Madsen 贡献。

你可以在我们的 GitHub [issues](https://github.com/fission/fission/issues) 和 [projects](https://github.com/fission/fission/projects) 上看到当前的路线图。

**参与进来**

Fission 是开源的，由 [Platform9 Systems](http://platform9.com/fission) 在开放环境中开发。来 [GitHub](https://github.com/fission/fission) 看看我们；如果你想聊聊，欢迎加入我们的 slack 频道。我们也在 twitter 上：[@fissionio](https://twitter.com/fissionio)。

- [下载](http://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 关注 Twitter [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- Fission 的边界划得很清楚：编排、调度、网络交给 Kubernetes，自己只实现「函数到服务的转换」与「服务生命周期管理」，这是 2017 年在小团队里做 FaaS 的合理切法。
- 源码级接口是易用性的来源，却不是能力的上限；「环境镜像 + 动态加载器」让二进制依赖仍有出口，也把语言相关部分收敛到一个可扩展点。
- 冷启动优化不是消灭开销，而是把开销提前：池化的空闲容器换来了 100ms 级响应，代价是常驻资源占用。
- 三个组件的分工值得记住：Controller 持有 API 对象，Router 无状态且只做路由与代理，Pool Manager 负责池与加载——真正的状态在 API 对象和 Router 的缓存里，而不是在某个进程内。
- 这篇的时间边界要记住：early alpha、单函数单容器、无自动伸缩，把它当成形态说明而不是生产方案；后续版本才补上多实例与 Pod 复用。
