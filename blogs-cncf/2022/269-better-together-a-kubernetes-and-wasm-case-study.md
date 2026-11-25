# 强强联合：Kubernetes 与 Wasm 案例研究

> 原文标题：Better together: A Kubernetes and Wasm case study
> 原文链接：https://www.cncf.io/blog/2022/11/17/better-together-a-kubernetes-and-wasm-case-study/
> 发布日期：2022-11-17
> 原文作者：Sean Isom、Colin Murphy（Adobe）

---

## 核心要点

- Adobe 有超过 90% 的容器跑在 Kubernetes 上，统一由 Ethos 平台管理；这次实验是在同一套平台里把 wasmCloud 装进应用的命名空间，而不是另起一套基础设施。
- 用例一：把「抠图」函数用 Rust 重写、编译成 Wasm，作为 wasmCloud actor 按请求瞬时实例化，省掉常驻的基线资源。
- 用例二：用 Helm 把 wasmCloud host 装进目标应用的命名空间（`enableApplierSupport: true` + `wasmcloud.dev/route-to` 标签），用 `wash` 启动 3 个 provider 与 2 个 actor 并完成 link。
- 版本组合：`applier:0.3.0`、`nats_messaging:0.14.5`、`httpserver:0.16.3` 作为 capability provider，`service_applier:0.3.0` 与 `echo:0.3.4` 作为 actor。
- link 建好之后，Kubernetes Applier 会按需自动创建 ClusterIP Service（8080/TCP），用 `kubectl port-forward` 即可访问 actor。
- 剩下没打通的是部分依赖对 Wasm 环境的支持；wasmCloud 已支持 WASI，目标是整条服务在生产环境端到端替换。

## 导读

这是一篇来自最终用户的第一手实验记录：Adobe 既有的 Rust 微服务如何在不推倒 Kubernetes 平台的前提下，被逐步搬进 Wasm。文章给两条路径：单函数级别的「抠图」actor（验证资源效率），以及整条微服务跑在集群内 wasmCloud host 上的路径（验证架构兼容性）。中间那段 step-by-step 很具体——Helm values、`wash` 命令、link 定义、自动建 Service、port-forward 验证，照着抄就能复现。对平台团队来说，它的价值不在结论而在边界：哪些依赖能剥离成 provider、哪些必须等 WASI 补齐，作者说得很直白。

---

> Adobe 超过 90% 的容器计算跑在 Kubernetes 上，由 Adobe 的 Ethos 团队统一管理。把日益多样化的应用混部在同一批集群、并把技术栈统一到 Kubernetes 上，让 Adobe 得以享受规模效应带来的红利。Adobe 的工程经理 Sean Isom 与高级工程师 Colin Murphy 一直在努力提升基础设施效率、性能并降低成本。本文揭示了两个重量级 CNCF 项目——WebAssembly 与 Kubernetes——的早期结合实验，如何带来更强的敏捷性与显著的效率提升。

## 强强联合：用 WebAssembly 在 Kubernetes 中构建高效微服务

### Adobe 与 Kubernetes

Adobe 的 Ethos 项目诞生于「披萨管够的构建之夜」，初衷是找到更好的方式来交付云上软件。围绕容器，我们首先做的是在云上精确复刻开发者本地环境；接着我们建立了一套标准化环境来运行软件——一个最基础的集群化模型。通过构建中心化的基础设施平台，我们既解决了开发者的一部分痛点，也在效率、安全和运维上获得了规模效应。八年过去，Adobe 的 Ethos 平台在 Kubernetes 上承载了 Adobe 超过 90% 的容器，支撑着众多业务单元中各种各样的应用。

多租户集群在运维上有大量好处（灵活性、安全性），但要让缩放与供给特性各不相同的任意负载都高效地使用资源，仍然很棘手。关于容器有一个常见假设：它天然能让你在云上高效运行。但容器最终还是要映射到固定规格的虚拟机上——如果面对的是可以完美装箱的小型敏捷分布式系统，这没问题；可一旦与更大、更单体的系统混在一起，整体效率就会下滑。

如果存在一种更轻量的模型，能随流量几乎瞬时伸缩，从而提供比粗粒度容器更灵活的调度空间呢？这让我想起 Docker 之父 Solomon Hykes 的那句话：

> *“如果 2008 年就有 WASM + WASI，我们根本不需要发明 Docker。它的重要性就在于此。服务端的 WebAssembly 是计算的未来。”*

过去 5 年，Adobe 在 Wasm 上投入很大，目的是把原生代码库带入浏览器里的一等应用。随着云原生社区在「浏览器之外」的 Wasm 场景上做了大量工作，我们开始实验：这些收益能否直接在 Kubernetes 里拿到。

### 把 Wasm 从浏览器带到后端

早在 Wasm 之前，Adobe 就是「把桌面应用搬上 Web」的先行者，用过 Web Workers、PNaCl，甚至把 C++ 转译成 JavaScript，以便在浏览器里复用原生代码库。随着 Wasm 在 threads 等特性上完成标准化、Wasm 开发者工具不断改善，我们在这条通往 Web 的路上持续前进，最终有了新版基于 Web 的 Photoshop。Wasm 让我们得以保留同一份 C++ 核心代码库——编译到桌面、移动端和浏览器。

与此同时，近十年来我们一直在优化 Web 服务的使用效率：提升客户端应用利用率、优化自动伸缩与装箱、把浪费降到最低。在这套平台的最新迭代中，我们已经在 Kubernetes 上专注了三年多（此前是 DC/OS 和原生 Mesos）。而让容器更高效，正是下一阶段演进的基础——看看除容器之外，是否还有其他架构能承载高可用、大规模的云服务。

为什么？因为我们意识到架构正在变化。随着服务端 WebAssembly 技术成熟，我们很好奇 Wasm 能否与容器化服务一同活在 Kubernetes 里，在不放弃既有投入的前提下拿到效率与性能收益。

> 💡 **译注**：为什么 Wasm 模块不能自己联网，非要绕一层 capability provider？因为 Wasm 的沙箱只允许调用宿主显式授予的接口，actor 拿不到 socket、文件句柄这类系统资源；HTTP 服务、消息队列、数据库全部由 provider 以「能力」的形式注入。这样做的好处是同一份 Wasm 模块可以跑在 Kubernetes、边缘设备甚至浏览器里，行为由链接进来的 provider 决定；代价是每接一个外部系统就要多一个 provider，移植时必须先把依赖逐项剥离出去——这正是文中「把原生依赖剥离成 capability provider」那一步的由来。

我们启动了若干早期项目，用来揭示「Kubernetes + Cosmonic 的开源分布式应用平台 wasmCloud」组合起来的潜在效率。

### 用例 1：在 wasmCloud 中运行单个函数

我们开始合作，把一个现成的「图片去背景」函数改写成 Rust，并移植到 wasmCloud。Colin 做了一次很有说服力的 demo，你可以在其中看到 a）原始版本，以及 b）编译成 Wasm 后作为 wasmCloud Actor 运行的版本。

在这个用例里，我们可以瞬时启动一个 actor 来处理请求，内存占用极低，而不必运行一个需要常驻基线资源的服务。函数可以很容易地被派发到设备端或云端执行。这让云资源的使用效率极高，同时促进了代码与模块在多种计算架构之间的复用。

这个早期可用的模型引起了其他团队的兴趣。关注点也随之转向：如何用同样的方式在生产环境运行更复杂的系统。

### 用例 2：在 Kubernetes 集群中以服务形式运行 wasmCloud

在把单个函数移植成 wasmCloud actor 上取得一些成果后，我们想验证：能否把一个当前跑在 Kubernetes 里的完整微服务改到 Wasm 上运行？在不从根本上改变服务架构或云平台架构的前提下，还能不能拿到 Wasm 的效率与性能优势？

我们发现最直接的路径是：在某个 Kubernetes 集群里直接用现有的 Rust 服务跑起 wasmCloud。我们可以把原生依赖剥离成 capability provider，并让 Rust 代码以 `wasm32-unknown-unknown` 目标复用。这样移植到 wasmCloud 就非常容易，接下来只需在 Kubernetes 里安装 wasmCloud。

### 分步操作

确保已安装 Helm，并持有可用的 Kubernetes 集群凭证。对我们来说，这意味着[配置 kubectl 使用已认证的 kubeconfig.yaml](https://kubernetes.io/docs/tasks/access-application-cluster/configure-access-multiple-clusters/)。另外，本示例中我们会把 wasmCloud 的 Helm chart [直接安装到目标应用的命名空间](https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces/#setting-the-namespace-preference)。

通常按照文档里那一步用 Helm 安装 wasmCloud 就够了。不过我们想略微定制，以启用 Kubernetes Applier 来引导应用部署。先创建一个自定义的 `values.yaml`：

```yaml
wasmcloud:
  enableApplierSupport: true
  customLabels:
    wasmcloud.dev/route-to: "true"
```

然后用 helm 部署（`RELEASE_NAME` 自行选择）：

```
$ helm install <RELEASE_NAME> wasmcloud/wasmcloud-host -f values.yaml
```

最后验证安装，取出 Deployment 的名字：

```
$ kubectl get deployments

NAME                            READY   UP-TO-DATE   AVAILABLE   AGE

wasmcloud-test-wasmcloud-host   1/1     1            1           4m32s
```

再把 4000 端口转发到本地：

```
$ kubectl port-forward deployment/wasmcloud-test-wasmcloud-host 4000

Forwarding from 127.0.0.1:4000 -> 4000

Forwarding from [::1]:4000 -> 4000

Handling connection for 4000
```

然后在常用浏览器里访问 `localhost:4000`，就能看到 wasmCloud 控制台，随时可以运行你的第一个应用——而这一切都发生在既有的 Kubernetes 命名空间里。

目前这还是最简的引导式基础设施：它在 Kubernetes 里把 wasmCloud host 跑在服务自身的命名空间中，与既有服务并排。长期来看，更高效的做法是在集群里维护一个 wasmCloud host 池，为任意数量的客户端应用提供支撑。

我们还在用 Cosmonic 的 Taylor Thomas 写的一个顺手的 wasmCloud Actor——wasmCloud Kubernetes Applier——把其他 actor 部署到我们刚刚在 Kubernetes 内搭好的 wasmCloud 基础设施上。来看看：

[Applier 的代码在这里](https://github.com/cosmonic/kubernetes-applier/tree/main/service-applier)，不过你也可以用 `wash` 命令，不必为了用 applier 而克隆仓库。

我们先把示例 `echo` actor 跑起来。需要创建若干 provider 和 actor，再用 link 定义把它们连接起来。先启动 actor 与 provider（[使用当前最新版本](https://github.com/wasmCloud/capability-providers#first-party-capability-providers)）：

```
$ wash ctl start provider wasmcloud.azurecr.io/applier:0.3.0

$ wash ctl start provider wasmcloud.azurecr.io/nats_messaging:0.14.5

$ wash ctl start provider wasmcloud.azurecr.io/httpserver:0.16.3

$ wash ctl start actor wasmcloud.azurecr.io/service_applier:0.3.0

$ wash ctl start actor wasmcloud.azurecr.io/echo:0.3.4
```

接下来把 service applier actor 链接到 NATS provider。你可以用 `wash` 命令完成，但用转发到 `localhost:4000` 的 wasmCloud UI 会更省事。先链接 service-applier 与 NATS，Contract ID 为 `wasmcloud:messaging`，Values 为 `SUBSCRIPTION=wasmbus.evt.default,URI=nats://localhost:4222`。

再让 service-applier actor 连接 applier provider，这次只需要 Contract ID（`cosmonic:kubernetes_applier`）。

最后把 Echo actor 链接到 httpserver actor，Contract ID 为 `wasmcloud:httpserver`，Values 为 `ADDRESS=0.0.0.0:8080`。

注意，这一步（以及前面的命令）也可以用 wash 完成：

```
$ wash ctl link put MBCFOPM6JW2APJLXJD3Z5O4CN7CPYJ2B4FTKLJUR5YR5MITIU7HD3WD5 VAG3QITQQ2ODAOWB5TTQSDJ53XK3SHBEIFNK4AYJ5RKAX2UNSCAPHA5M wasmcloud:httpserver 'ADDRESS=0.0.0.0:8080'

⡃⠀ Defining link between MBCFOPM6JW2APJLXJD3Z5O4CN7CPYJ2B4FTKLJUR5YR5MITIU7HD3WD5 and VAG3QITQQ2ODAOWB5TTQSDJ53XK3SHBEIFNK4AYJ5RKAX2UNSCAPHA5M …

Published link (MBCFOPM6JW2APJLXJD3Z5O4CN7CPYJ2B4FTKLJUR5YR5MITIU7HD3WD5) <-> (VAG3QITQQ2ODAOWB5TTQSDJ53XK3SHBEIFNK4AYJ5RKAX2UNSCAPHA5M) successfully
```

这条 link 会自动在 8080 端口上创建一个 Kubernetes Service：

{{< figure src="/images/posts/cncf/269-better-together-a-kubernetes-and-wasm-case-study/01-wasmcloud-in-k8s.svg"
    caption="wasmCloud host 以 Deployment 跑在目标命名空间里：httpserver provider 接住 Service 转来的流量，经 link 交给 echo actor；service_applier 通过 applier provider 调 kube-apiserver，把 Service 建出来。" >}}

```
$ kubectl get svc

NAME                                                       TYPE        CLUSTER-IP     EXTERNAL-IP   PORT(S)                    AGE

mbcfopm6jw2apjlxjd3z5o4cn7cpyj2b4ftkljur5yr5mitiu7hd3wd5   ClusterIP   10.96.170.75   <none>        8080/TCP                   10s
```

最后验证一切正常：把新 Service 的 8080 端口转发出来，访问 `localhost:8080` 就能看到 wasmCloud actor 在工作。

```
$ kubectl port-forward svc/mbcfopm6jw2apjlxjd3z5o4cn7cpyj2b4ftkljur5yr5mitiu7hd3wd5 8080

Forwarding from 127.0.0.1:8080 -> 8080

Forwarding from [::1]:8080 -> 8080

Handling connection for 8080

…

$ curl localhost:8080

{"body":[],"method":"GET","path":"/","query_string":""}
```

我们很期待尽快分享更多进展。整条服务的代码都已移植，只差一些依赖需要在 Wasm 环境里跑通。既然 wasmCloud 已经推出对 WASI 的支持，剩下的阻塞项应该能清掉，让服务端到端跑起来。最终目标是在生产环境整体替换这条服务，看看会浮现出怎样的性能与效率提升（以及这种模式能否扩展到更多服务）。

## 小结

WebAssembly 在后端的一大优势是：它能在保持与 Kubernetes 兼容的同时，安全地带来高性能与高效率。因此像我们这样在 Kubernetes 运维、合规与自动化上有巨大投入的场景，可以把 WebAssembly 直接集成进既有基础设施——今天就用上新技术，同时清楚未来的形态可能完全不同。

## 总结

- **不是替换，而是并置**：Adobe 的路径是在既有命名空间里跑一个 wasmCloud host，容器与 Wasm 模块长期共存。这样才可能在「90% 容器已在 K8s 上」的组织里真正落地。
- **Wasm 的收益点是「没有常驻基线」**：actor 按请求瞬时实例化，抠图这类低频、短时函数不必占着一份常驻资源；这是容器粒度做不到的。
- **移植的关键动作是「剥离原生依赖」**：把原生库改成 capability provider，业务代码编到 `wasm32-unknown-unknown`，剩下的就是 link 定义。文章里 3 个 provider + 2 个 actor 的版本组合可以直接照抄。
- **Kubernetes Applier 是这套方案的粘合剂**：link 建好后它自动创建 ClusterIP Service，于是 Wasm 模块对外看起来就是一个普通的 K8s 服务，`port-forward`、Service 发现这些既有习惯不用变。
- **踩坑点在于依赖生态**：作者的进度卡在「部分依赖还需要在 Wasm 环境里可用」，WASI 的推进是解锁条件。评估时应当先盘点依赖里有多少是不可替换的原生库。
- **一句话概括**：这不是让 Wasm 取代 Kubernetes，而是让 Kubernetes 多出一种更轻的调度单元。
