# 10 款关键 Kubernetes 工具，以及如何调试它们

> 原文标题：10 critical Kubernetes tools and how to debug them
> 原文链接：https://www.cncf.io/blog/2022/09/15/10-critical-kubernetes-tools-and-how-to-debug-them/
> 发布日期：2022-09-15

---

## 核心要点

- Kubernetes 周边工具数以百计，但调试入口可以归成两类：**流量类**（服务网格与 Ingress 控制器）和**基础设施管理类**（包管理、配置管理、IaC）。
- Istio 的 `istioctl proxy-status` / `proxy-config` 能一眼看到整个网格的配置同步状态；`debug` 只是五种日志级别之一，信息量最大但噪声也最多。
- Linkerd 的默认调试手段是 debug sidecar：`linkerd inject --enable-debug-sidecar` 就地重注入，不必改镜像；HTTP 应用看 metrics，gRPC 应用看 tracing。
- NGINX 的 `debug` 级日志必须在**编译期**带 `--with-debug`，编译完还要用 `nginx -V` 反查确认——这是最常被跳过的一步。
- Helm 的 `--debug` 搭配 `--dry-run` 让服务端渲染模板并回传 manifest；Terraform 则用 `TF_LOG` / `TF_LOG_CORE` / `TF_LOG_PROVIDER_<name>` 分级开日志，Pulumi 直接复用这套规则。
- Kustomize 自身几乎没有日志/追踪文档，实际做法是把调试下推给应用：在 `deployment.yml` 里设 `LOG_LEVEL=DEBUG`，删掉旧资源后重新 apply 整个 kustomization。

## 导读

这篇来自 Rookout 的客座文章把 Kubernetes 生态里最容易踩坑的十款工具按用途切成两组——管流量的（Istio、Linkerd、Consul、NGINX、Traefik）和管基础设施的（Helm、Terraform、Kustomize、Ansible、Pulumi），然后逐一给出「怎么打开它的调试开关」。它的立场很明确：单个工具的内部控制面可观测性都够用，真正难的是拼出一张跨全栈的完整视图，所以先学会每个工具的调试入口，再谈统一的可观测性平台。读完你手里会有一份可直接抄的命令清单，以及几个容易混淆的工具边界（比如 NGINX Ingress Controller 与 NGINX Service Mesh 不是一回事）。

---

Kubernetes 既是革命性的，也是「*扩散性*」的。它是一次彻底的重构，要求一整套全新的配套与支撑工具，去覆盖并撑起整个生态。专为 k8s 设计的工具——开源的与商业的——数以百计。

挑选 Kubernetes 技术栈看起来是件苦差事，因为这个生态实在太大了。把所有工具及其调试方法都罗列一遍，超出了本文的范围。以开发者为中心的可观测性，要求把这一堆嘈杂的工具简化掉。要获得 Kubernetes 部署的完整视图并对其进行调试，需要一套更直接、更高效的、跨越单个工具的总体工具与策略。话虽如此，大多数单个工具都提供了内部可观测性，知道怎么把它挖出来，对开发者来说就是一种优势。

想把每一类工具都写成彻底的入门指南是不可能的，但这份清单会覆盖其中最基础的必备项，以及每一类里的主要玩家。

## 调试 Kubernetes 的服务网格与 Ingress 控制器

我们已经有编排和部署工具了，为什么还需要听起来重复的东西？这要回到 Kubernetes 在微服务之间做协调的核心问题。服务网格和 Ingress 控制器是可配置的抽象层，用来控制进出 Kubernetes 以及在 Kubernetes 内部流动的流量。

服务网格协调 Kubernetes 内部服务与服务之间的通信（即东西向流量）。

Ingress 控制器协调流入（ingress）以及可能流出（egress）Kubernetes 的流量（即南北向流量）。在 Kubernetes 里，你用 Kubernetes API 来配置和部署它们。它们会：

1. 接收 ingress（入向）流量，并通过负载均衡把它路由到 pod
2. 监控 pod，自动更新负载均衡规则
3. 管理与集群外部服务通信的 egress（出向）流量

是否真的需要这两类工具，是可以争论的——所以实际上这两类里的所有工具都在互相竞争。此外，你还可以把 API Gateway 也扔进这个混合体，它和 Ingress 控制器一样，可能同时管 ingress 和 egress 流量。

三大服务网格是 Istio、Linkerd 和 Consul。它们都用一个「控制面（control plane）」管理集群级的数据流量，用一个「数据面（data plane）」直接处理网格内服务之间的数据处理功能。

> 💡 **译注**：南北向（north-south）指集群与外部世界之间的流量，客户端在集群外；东西向（east-west）指集群内部服务之间的流量。之所以要区分，是因为两者的关注点完全不同——前者关心 TLS 终止、路由规则、限流，后者关心 mTLS、重试、超时、服务发现。Ingress 控制器和服务网格在功能上有重叠（都能做负载均衡），但解决的是不同方向的流量问题，所以才会有「是不是两个都要」的争论。

{{< figure src="/images/posts/cncf/252-10-critical-kubernetes-tools-and-how-to-debug-them/01-traffic.svg"
    caption="南北向流量由 Ingress 控制器在集群边界收口，东西向流量由服务网格的 sidecar 在 Pod 之间接管；两者功能有重叠，但作用域不同。" >}}

## 1. 调试 Istio

用下面任意一条命令，都能对 Istio 网格里的流量有个不错的全局认识：

```
istioctl proxy-status
```

```
istioctl proxy-config
```

你也可以翻 debug 日志。注意 `debug` 只是 Istio 五种可选日志输出级别之一，另外四种是 `none`、`error`、`warn` 和 `info`。请记住，debug 会给出最多数据，而且有些开发者觉得 Istio 在日志方面信息密度过高。

下面的例子定义了要分析的不同范围：

```
istioctl analyze --log_output_level klog:debug,installer:debug,validation:debug,validationController:debug
```

## 2. Linkerd 中的调试

默认的调试方式是使用调试容器（debug sidecar）。不过 Linkerd 的调试方式会随应用类型不同而不同。

比如，你会用 [metrics 来调试 HTTP 应用](https://linkerd.io/2.11/tasks/books/)，而对 [gRPC 应用请求 tracing](https://linkerd.io/2.11/tasks/debugging-your-service/)。

1. 调试 [502](https://linkerd.io/2.11/tasks/debugging-502s/)，即 bad gateway 响应
2. 调试[控制面端点](https://linkerd.io/2.11/tasks/using-debug-endpoints/)
3. 用 metrics [调试 HTTP 应用](https://linkerd.io/2.11/tasks/books/)
4. 用请求追踪[调试 gRPC 应用](https://linkerd.io/2.11/tasks/debugging-your-service/)

关于 [Linkerd 的调试容器/sidecar](https://linkerd.io/2.11/tasks/using-the-debug-container/)：

```
kubectl -n <appname> get deploy/<appservicename> -o yaml \
  | linkerd inject --enable-debug-sidecar - \
  | kubectl apply -f -
```

## 3. Consul 中的调试

Consul 的[调试命令](https://www.consul.io/commands/debug)极其简单。用 `-capture` 指定你想分析什么，再加上间隔、时长、API、[Go pprof 包](https://pkg.go.dev/net/http/pprof)等参数。

```
consul debug -capture agent -capture host -capture logs -capture metrics -capture members -capture pprof -interval=30s -duration=2m -httpaddr=126.0.0.1:8500
```

## 4. NGINX Ingress Controller

NGINX 有意思的地方在于，它有两个名字相近的工具很容易搞混：[NGINX Ingress Controller](https://github.com/nginxinc/kubernetes-ingress) 和 [NGINX Service Mesh](https://www.nginx.com/products/nginx-service-mesh/)。本节只讲 Ingress 控制器。想弄清楚 NGINX 如何摆放这两个工具，看它们的架构图最直观。

*（原文配图：NGINX 架构图，Ingress 控制器 vs 服务网格。来源：NGINX 文档）*

这里有两类日志可选：针对 NGINX Ingress 控制器*本身*的日志，***和/或*** 更强大的 NGINX 整体日志。

### 用 NGINX Ingress 日志调试

你可以通过在 Kubernetes deployment 的 `-args` 部分加上 `--v=5`，把日志级别调到 [debug](https://kubernetes.github.io/ingress-nginx/troubleshooting/)。请注意，NGINX 的部署必须是在用 `--with-debug` 构建出来的，之后才能有 debug 日志。

```
kubectl edit deployment nginx-ingress-controller
```

```
   spec:
      containers:
      - args:
        - /nginx-ingress-controller
        - --v=5
```

### 用 NGINX 通用错误日志调试

配置 NGINX 日志时，你必须把 error log 配起来，它对调试最重要。

但在那之前，你需要确认 NGINX（如果用的是开源版）在编译时就带上了调试选项（是的，这感觉多此一举，但现状就是如此，因为 NGINX 想控制自己到底花多少代价去存日志数据。当然，这个选项本可以默认打开，可惜我们不住在那个平行宇宙里）。

首先，下载开源的 NGINX 版本，然后开始编译。

```
nginx -V 2>&1 | grep arguments
```

加上 `--with-debug` 参数：

```
./configure --with-debug
```

编译：

```
sudo make
```

安装：

```
sudo make install
```

然后重启。

接下来是第二阶段：复查这次安装的 `--with-debug` 是否可用：

```
nginx -V 2>&1 | grep -- '--with-debug'
```

打开 NGINX 配置文件：

```
sudo vi /etc/nginx/nginx.conf
```

设置 `debug` 参数：

```
error_log  /var/log/nginx/error.log debug;
```

[NGINX 文档](https://docs.nginx.com/nginx/admin-guide/monitoring/debugging/)里还有更多选项。最后一件事：你也可以改用 Syslog，需要加 `syslog:` 前缀，然后指定服务器（IP、UNIX socket 或域名）。

```
error_log  syslog:server=130.78.244.101 debug;
access_log syslog:server=130.78.244.102 severity=debug;
```

> 💡 **译注**：为什么 `--with-debug` 必须在编译期决定？因为 NGINX 把 debug 日志的格式化代码和字符串常量一起编进了二进制——关掉这个选项，二进制里就没有对应的日志文本，运行期再怎么设 `debug` 级别也只会输出占位符。这也是为什么发行版仓库里的 nginx 包通常不带 debug，你要么自己编译，要么用官方 nginx-debug 包。

## 5. 在 Traefik（Ingress 控制器）中调试

Traefik 的 Kubernetes Ingress 控制器是另一个 Ingress 控制器选项。它管理 Kubernetes 集群服务——也就是说，它通过支持 Ingress 规范来管理对集群服务的访问。别把它和这家公司的其他工具混起来：Traefik Mesh 和 Traefik Gateway。

和 NGINX 一样，你可以只开 Traefik Ingress 的日志，也可以只开 *通用* Traefik 日志和调试，或者两个都开。

### Traefik 调试日志

你可以配置 [debug 级别的 Traefik 日志](https://doc.traefik.io/traefik/observability/logs/)，也可以通过 [Traefik API 调试](https://doc.traefik.io/traefik/operations/api/)来调试。两种都能用下面三种方式之一完成：Traefik CLI、`.yaml` 配置文件，或 `.toml` 配置文件。

就日志而言，这是个三步走的小流程：1. 设 `filepath`；2. 设 `format`（`json` 或 `text`）；3. 设 `level`。下面这个例子演示在 Traefik CLI 里怎么做，但你也可以用 YAML 或 TOML 配置文件。

```
--log.filePath=/path/to/traefik.log
--log.format=json
--log.level=DEBUG
```

`DEBUG` 是 Traefik 六个日志级别之一，但默认是 `ERROR`（其余是 `PANIC`、`FATAL`、`WARN` 和 `INFO`）。

### Traefik API 调试

在 CLI 里把 API 打开：

```
--api=true
```

然后针对 Kubernetes 和其他容器编排器或基础设施管理器（Docker Swarm、Docker 等），你有不同的配置选项。当然，这里给一个基于 [Traefik 文档](https://doc.traefik.io/traefik/operations/api/)的 Kubernetes CRD 示例（YAML）：

```
apiVersion: traefik.containo.us/v1alpha1
kind: IngressRoute
metadata:
  name: traefik-dashboard
spec:
  routes:
  - match: Host(`traefik.progress-regress-we-all-scream-4-ingress.com`) #这明显是个示例，请不要访问这个 URL，如果它真实存在且不安全，本人概不负责
    kind: Rule
    services:
    - name: api@internal
      kind: TraefikService
    middlewares:
      - name: auth
---
apiVersion: traefik.containo.us/v1alpha1
kind: Middleware
metadata:
  name: auth
spec:
  basicAuth:
    secret: someFancyShmancySecretiveIngressiveSecretNameShorterThanThis
```

然后在 CLI 里把它设成调试模式：

```
--api.debug=true
```

## 用于基础设施管理的 Kubernetes 工具

包管理器、基础设施即代码（Infrastructure-as-Code）、配置管理器、自动化引擎等等。这是个相当庞杂的类别，因为很多竞争工具对同样的任务采取不同的方式，有时它们不是直接竞争，而是互为补充。

*一张（非穷尽的）维恩图，比较各种 Kubernetes 自动化、打包和配置工具（Gedalyah Reback）*

因此，这些工具中的很多都可能做别的东西做不了的事。同时，虽然你通常也能把它们扩展去做其他类型的任务，但相比某个替代方案，那可能非常困难。正因为这种重叠，Kubernetes 的架构图看起来会像弗兰肯斯坦式的拼装应用。

| | **Helm** | **Ansible** | **Terraform** | **Pulumi** | **Kustomize** |
| --- | --- | --- | --- | --- | --- |
| **主要定位** | 包管理器 | 配置管理 | Infrastructure-as-Code | Infrastructure-as-Code | 配置管理 |
| **配置管理** | 是 | 是 | 否 | 是 | 是 |
| **资源编排** | 是\* | 是 | 是 | 是 | 是\* |
| **包管理器** | 是 | 否 | 否 | 否 | 是 |
| **应用部署** | 是 | 是 | 是\*\*\* | 是 | 是\*\* |

\* 配合 [Crossplane](https://crossplane.io/)，Helm 和 Kustomize 可以编排云资源
\*\* `kubectl apply -k`（[文档](https://kubernetes.io/docs/tasks/manage-kubernetes-objects/kustomization/)）
\*\*\* 用 terraform provider 编排 K8S 资源，实质上就是部署

不过，每个用例都不同。无论你最终用了这些工具中的哪一个、或者多少个，你都应该知道该在哪里、以及如何调试它们。

用 Pulumi，你可以用完整的编程语言来编写——或者说定义——你的基础设施：Go、Python、C#、原生 JS 和 TypeScript。Terraform 用 HCL 定义基础设施，再用一个 JSON 状态文件来跟踪它。而 Ansible 用 YAML 定义基础设施，本质上是无状态的。选项从这里继续展开。

{{< figure src="/images/posts/cncf/252-10-critical-kubernetes-tools-and-how-to-debug-them/02-tool-map.svg"
    caption="十款工具按调试入口分成两层：管流量的控制面（Ingress 控制器、服务网格）和管基础设施的声明式工具（包管理、配置管理、IaC），每类各有自己的日志开关。" >}}

## 6. 调试 [Helm](https://helm.sh/docs/chart_template_guide/debugging/#helm)

Helm 已经成为很多人眼里事实上的 Kubernetes 包管理器。它为 Kubernetes 部署使用复杂模板，称之为 Helm Chart。为部署而模板化或构建 chart 本身就是个过程。有几种方法可以[调试 Helm 模板](https://helm.sh/docs/chart_template_guide/debugging/#helm)。

### `--debug` 标志

首先，看看你已经装了哪些模板：

```
helm get manifest
```

然后让服务端渲染模板并把 manifest 一起返回：

```
helm install --dry-run --debug
```

或者……

```
helm template -debug
```

你也可以在大多数其他命令上使用 `--debug` 标志。它会为你在做的事给出更啰嗦的日志响应。你可以像这样把这些日志导到特定文件：

```
helm test -f -debug > debuglogs.yaml
```

## 7. 调试 [Terraform](https://www.terraform.io/internals/debugging)

Terraform 并非原生为 Kubernetes 设计，但它已经成了一个流行选项。Terraform 使用一套它称之为 provider 的支撑包体系，并且构建了自己的 [Kubernetes provider](https://registry.terraform.io/providers/hashicorp/kubernetes/latest)。它用 HashiCorp Configuration Language（HCL）来部署和管理 Kubernetes 资源、集群、API 等等。

另一种选择是，你可能更愿意通过 `hashicorp/helm` 这样的 provider 来工作，它比原生的 Kubernetes 选项更强大。你可以把 Terraform 日志设到若干级别之一，包括 debug。调试 Terraform [provider](https://www.terraform.io/plugin/debugging) 或插件集成也有特定策略。

### Terraform 调试日志

你可以用 `TF_LOG` 或 `TF_LOG_CORE` 记录 Terraform 本身，用 `TF_LOG_PROVIDER` 记录 Terraform 及所有 provider。你也可以把日志设置收窄到某一个特定 provider：`TF_LOG_PROVIDER_<providername>`。

```
TF_LOG_PROVIDER=DEBUG
```

作为可选项，你可以用 stderr 输出日志，但在 Terraform 里不能用 stdout，因为它是专用通道。

你可以用原生的 **tflog** 包做结构化日志，然后设置日志级别。取决于你用的是 framework 还是 SDK 版 Terraform 插件，你可以设定哪些上下文会产生 debug 日志。参考下面这个来自 Terraform 文档的例子：

```
apiContext := tflog.SetField(ctx, "url", "https://www.example.com/my/endpoint")

tflog.Debug(ctx, "Calling database")
tflog.Debug(apiContext, "Calling API")
```

## 8. 调试 Kustomize

从拼写你大概已经猜到，这个是 Kubernetes 原生的。Kustomize 是一个配置管理器，名字来自 customizing config files。它不依赖 Helm 那样的模板化，而是偏好严格使用 YAML 文件，甚至用 YAML 文件去配置其他 YAML 文件。

现在，对任何想调试 Kustomize 本身（而不是 kubectl 和其他部件）的人来说，事情更麻烦。有点像在《旧约》里找「地狱」这个词，想找到关于 Kustomize 自身日志、追踪、尤其是调试的任何文档几乎是不可能的。要求给 Kustomize 专门提供日志的呼声已经有一段时间了，但确实存在一些[变通办法](https://www.digitalocean.com/community/tutorials/how-to-manage-your-kubernetes-configurations-with-kustomize)。

你可以在应用的 `deployment.yml` 文件里把 `log_level` 设成 debug。

```
       env:
        - name: LOG_LEVEL
          value: "DEBUG"
```

之后，你要加上 `kustomization.yml` 文件，删掉原有资源，再重新部署应用。

## 9. 调试 Ansible

你必须先启用调试设置，它默认是关的。接着就可以使用 debugger 关键字，如下例所示（来自 [Ansible 文档](https://docs.ansible.com/ansible/latest/user_guide/playbooks_debugger.html)）：

```
- name: Execute a command
  ansible.builtin.command: "false"
  debugger: on_failed
```

在 `ansible.cfg` 的 `[defaults]` 段里全局启用它：

```
[defaults]
enable_task_debugger = True
```

## 10. 调试 Pulumi

Pulumi 是较新的成员，主要是一个 IaC 工具。它的工作方式是把 Kubernetes API 暴露成 SDK，用容器和 Kubernetes 集群等基础设施来部署、进而管理 IaC。话虽如此，Pulumi 尽量与生态里已广泛使用的工具协同，所以它沿用 `TF_LOG` 及其规则，就像在 Terraform 里一样。

Pulumi 也有原生日志配置，可以用常规编程语言来操作，而不是 CLI/领域特定语言。这个例子覆盖 Java。

此外，你还可以使用 [Pulumi Debug API](https://www.pulumi.com/docs/reference/pkg/nodejs/pulumi/pulumi/log/#debug)。Pulumi 的文档用了这种多选题式的例子，在参数里列出不同选项：

```
debug(msg: string, resource?: resourceTypes.Resource, streamId?: undefined | number, ephemeral?: undefined | false | true): Promise<void>
```

## 调试 Kubernetes 工具是一场探险

每个工具调试其服务和实现的方式都不止一种。有些对 debug 日志有不同的处理方式，另一些则把追踪收集作为选项。以开发者为中心的可观测性，要求你找到那些能给出最清晰答案、最容易配置的选项。同时，一些相互竞争的工具也很可能在同一套 Kubernetes 栈里协作。希望这份概览能让你大致了解外面有什么，以及你会想用哪些工具做 Kubernetes 调试。

但要真正获得整个 Kubernetes 栈上正在发生什么的完整视图，需要一个真正跨越全局的工具。Rookout 以开发者为中心的可观测性为先，让 Kubernetes 调试与可观测性这场探险轻松一些。Rookout 让你同时调试多个实例、识别哪些集群需要你的关注，并把容器化应用的映射可视化出来。Rookout SDK 可以在代码层面与所有主流 Kubernetes 引擎协作：GKE、AKS 和 AWS EKS。看看我们的教程[在飞行中调试 Kubernetes](https://www.rookout.com/blog/debugging-kubernetes-applications-on-the-fly/)，并订阅我们的邮件列表获取更多更新。

---

## 总结

- **先分类，再找开关**：十款工具其实只有两种调试模型——控制面自己暴露状态（`istioctl proxy-status`、`consul debug`、Traefik API），或者把日志级别抬上去（NGINX、Helm、Terraform、Ansible）。前者看的是「配置有没有下发」，后者看的是「请求怎么走的」，别用错。
- **编译期与运行期的分野是最大的坑**：NGINX 的 `--with-debug` 不编进去，运行期设 `debug` 级别只会拿到占位符；同理 Helm 的 `--dry-run` 是为了看渲染结果而不是运行结果。
- **调试手段要跟着协议走**：Linkerd 对 HTTP 应用推荐 metrics、对 gRPC 应用推荐 tracing；Traefik 的日志和 API 调试是两条独立路径，可以只开一条。
- **Kustomize 是例外**：它没有自己的调试开关，实际做法是把可观测性下推到被部署的应用（`LOG_LEVEL=DEBUG`），再整体重建资源。
- **单工具可见 ≠ 全栈可见**：每个工具都能告诉你自己那一层发生了什么，但跨层的因果链要靠统一的、以开发者为中心的可观测性来拼，这也是原文最后的落脚点。
