# Kubernetes v1.34：风与意志（Of Wind & Will）

> 原文标题：Kubernetes v1.34: Of Wind & Will (O' WaW)
> 原文链接：https://kubernetes.io/blog/2025/08/27/kubernetes-v1-34-release/
> 发布日期：2025-08-27

---

## 核心要点

- v1.34 共包含 58 项增强，其中 23 项晋级 Stable、22 项进入 Beta、13 项进入 Alpha。
- 头号变化是 DRA：`resource.k8s.io/v1` 晋级 GA，从 v1.34 起 DRA 与已 beta 的 DRA 特性默认启用，不再需要显式开启。
- 稳定版本里的"大件"集中在 API server 与调度：流式 **list** 响应、watch cache 初始化更健壮、按 field/label selector 授权、插件专属的重新入队回调、有序命名空间删除。
- 值得注意的破坏性信号：kubelet 的 `cgroupDriver` 配置项与 `--cgroup-driver` 参数被弃用（最早 v1.36 移除），containerd 1.x 支持将在 v1.35 结束。
- 新 alpha 里最受关注的是 KYAML（kubectl 的新输出格式）、Pod 证书做 mTLS、容器级重启规则、以及从运行时生成的文件加载环境变量。
- 发布周期 15 周（2025-05-19 至 2025-08-27），Kubernetes 收到 106 家公司、491 位个人的贡献；放到整个云原生生态则是 370 家公司、2235 位贡献者。

## 导读

这是 Kubernetes 1.34 的发布公告，也是全系列改动最全的一份清单。它先交代发布主题与三个精选亮点（DRA GA、kubelet 镜像凭据用投影 ServiceAccount token、KYAML），然后按 Stable / Beta / Alpha 三档列出值得关注的增强，最后是弃用与移除、发布团队与项目速度数据。读完之后你应该能判断：升级到这个版本，哪些默认行为会变，哪些开关要在自己集群里提前打开。

---

和之前的版本一样，Kubernetes v1.34 的发布带来了新的稳定、beta 和 alpha 特性。高质量版本的持续交付，印证了我们开发周期的强度和社区充满活力的支持。

这个版本包含 58 项增强。其中 23 项晋级 Stable，22 项进入 Beta，13 项进入 Alpha。

这个版本里还有一些弃用与移除，请务必读到文末「v1.34 的晋级、弃用与移除」一节。

![v1.34 的 58 项增强按成熟度分布：23 项晋级 Stable、22 项进入 Beta、13 项进入 Alpha。](/images/posts/kubernetes/659-kubernetes-v1-34-release/01-enhancements.svg)

## 发布主题与徽标

一次由周遭之风驱动、也由内心之志驱动的发布。

每个发布周期，我们都会继承一些并不真正由我们掌控的风——工具链的状态、文档的状态，以及项目历史上的那些怪癖。有时这些风把帆吹满，有时把船推向侧面，有时干脆停息。

让 Kubernetes 持续前进的不是完美的风，而是我们的水手们的意志：他们调整帆、掌住舵、绘出航线、让船保持稳定。发布之所以发生，不是因为条件总是理想，而是因为那些构建它的人、发布它的人，以及那些熊^、猫、狗、巫师和好奇的心灵，让 Kubernetes 无论风向如何都稳稳航行。

这个版本，**Of Wind & Will（O' WaW）**，致敬塑造了我们的风，也致敬推动我们前行的意志。

^ 哦，你问为什么是熊？继续好奇吧！

## 重点更新聚焦

Kubernetes v1.34 塞满了新特性和改进。以下是发布团队想重点介绍的一小部分更新！

### Stable：DRA 核心晋级 GA

[Dynamic Resource Allocation](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/)（DRA）为选择、分配、共享和配置 GPU、TPU、NIC 以及其他设备提供了更强大的方式。

自 v1.30 发布以来，DRA 一直基于*结构化参数*来申领设备，而这些参数对 Kubernetes 核心是不透明的。这项增强的灵感来自存储卷的动态供应。带结构化参数的 DRA 依赖一组支撑性的 API 类型：`resource.k8s.io` 下的 ResourceClaim、DeviceClass、ResourceClaimTemplate 和 ResourceSlice，同时为 Pod 的 `.spec` 扩展了一个新字段 `resourceClaims`。

`resource.k8s.io/v1` API 已晋级稳定并默认可用。

这项工作属于 [KEP #4381](https://kep.k8s.io/4381)，由 WG Device Management 主导。

### Beta：为 `kubelet` 镜像凭据提供者使用投影 ServiceAccount token

`kubelet` 的凭据提供者用于拉取私有容器镜像，传统上依赖存储在节点上或集群里的长期有效 Secret。这种做法增加了安全风险和管理开销，因为这些凭据不与具体工作负载绑定，也不会自动轮转。

为解决这个问题，`kubelet` 现在可以请求短期的、绑定受众的 ServiceAccount token 来向容器镜像仓库认证。这让镜像拉取可以基于 Pod 自身的身份被授权，而不是基于节点级凭据。

主要收益是安全性的显著提升。它为镜像拉取消除了对长期 Secret 的需求，缩小了攻击面，也简化了管理员和开发者的凭据管理。

这项工作属于 [KEP #4412](https://kep.k8s.io/4412)，由 SIG Auth 和 SIG Node 主导。

### Alpha：支持 KYAML，一种 Kubernetes 方言的 YAML

KYAML 旨在成为更安全、歧义更少的 YAML 子集，专为 Kubernetes 设计。不管你用的是哪个版本的 Kubernetes，从 Kubernetes v1.34 起，你都可以把 KYAML 用作 kubectl 的新输出格式。

KYAML 针对 YAML 和 JSON 各自的具体问题做了回应。YAML 对空白的敏感性要求你小心处理缩进与嵌套，而它可选的字符串引号会导致意料之外的类型强转（例如["挪威问题"](https://hitchdev.com/strictyaml/why/implicit-typing-removed/)）。与此同时，JSON 不支持注释，且对尾随逗号和键必须加引号有严格要求。

你可以写 KYAML 并把它作为输入传给任何版本的 `kubectl`，因为所有 KYAML 文件同时也是合法的 YAML。在 `kubectl` v1.34 上，你还可以通过设置环境变量 `KUBECTL_KYAML=true` 来[请求 KYAML 输出](https://kubernetes.io/docs/reference/kubectl/#syntax-1)（比如 `kubectl get -o kyaml …`）。如果你更习惯，仍然可以要求 JSON 或 YAML 格式的输出。

这项工作属于 [KEP #5295](https://kep.k8s.io/5295)，由 SIG CLI 主导。

> 💡 **译注**：为什么要在 YAML 和 JSON 之外再造一个格式？因为两者在"给人看"这个用途上各有硬伤：YAML 的隐式类型会把 `on`、`yes`、`1.0` 这类字面量悄悄变成布尔或浮点（KYAML 取消隐式类型），JSON 不能写注释、键必须带引号（KYAML 两者都允许）。关键设计是 **KYAML 是 YAML 的子集**，所以任何版本的 kubectl 都能把 KYAML 当 YAML 读——这让新格式能单向下兼容地引入，而不需要所有集群一起升级。

## 晋级 Stable 的特性

*以下是 v1.34 发布后进入稳定的一部分改进。*

### Job 的替换 Pod 延迟创建

默认情况下，当 Pod 开始终止时，Job 控制器会立刻创建替换 Pod，导致两个 Pod 同时运行。在资源紧张的集群里这会造成资源争抢，替换 Pod 可能一直找不到可用节点，直到原 Pod 完全终止。这种情形还可能触发不必要的集群 autoscaler 扩容。

此外，一些机器学习框架（如 TensorFlow 和 [JAX](https://jax.readthedocs.io/en/latest/)）要求每个索引同一时间只能有一个 Pod 在运行，Pod 同时执行就成了问题。

这项特性为 Job 引入了 `.spec.podReplacementPolicy`。你可以选择只在 Pod 完全终止（`.status.phase: Failed`）时才创建替换 Pod。做法是设置 `.spec.podReplacementPolicy: Failed`。

该特性在 v1.28 作为 alpha 引入，在 v1.34 晋级稳定。

这项工作属于 [KEP #3939](https://kep.k8s.io/3939)，由 SIG Apps 主导。

### 从卷扩容失败中恢复

这项特性让用户可以取消底层存储供应商不支持的卷扩容，并用更小的值重试扩容——那个值可能会成功。

该特性在 v1.23 作为 alpha 引入，在 v1.34 晋级稳定。

这项工作属于 [KEP #1790](https://kep.k8s.io/1790)，由 SIG Storage 主导。

### 用 VolumeAttributesClass 修改卷

[VolumeAttributesClass](https://kubernetes.io/docs/concepts/storage/volume-attributes-classes/) 在 v1.34 晋级稳定。VolumeAttributesClass 是一个通用的、Kubernetes 原生的 API，用于修改卷参数（比如预配 IO）。如果供应商支持，它允许工作负载在线纵向扩展卷，以在成本与性能之间取得平衡。

和 Kubernetes 里所有新的卷特性一样，这个 API 通过[容器存储接口（CSI）](https://kubernetes-csi.github.io/docs/)实现。你的供应商专属 CSI 驱动必须支持新的 ModifyVolume API，也就是这项特性在 CSI 侧的那一半。

这项工作属于 [KEP #3751](https://kep.k8s.io/3751)，由 SIG Storage 主导。

### 结构化认证配置

Kubernetes v1.29 引入了一种配置文件格式来管理 API server 的客户端认证，摆脱了此前对大量命令行选项的依赖。

[AuthenticationConfiguration](https://kubernetes.io/docs/reference/access-authn-authz/authentication/#using-authentication-configuration) 类型允许管理员支持多个 JWT 认证器、CEL 表达式校验以及动态重载。

这项变更显著改善了集群认证设置的可管理性与可审计性，并已在 v1.34 晋级稳定。

这项工作属于 [KEP #3331](https://kep.k8s.io/3331)，由 SIG Auth 主导。

### 基于选择器的更细粒度授权

Kubernetes 的授权器（包括 webhook 授权器和内置的 node 授权器）现在可以基于传入请求里的 field 和 label selector 做授权决策。当你发送带选择器的 **list**、**watch** 或 **deletecollection** 请求时，授权层现在可以在评估访问权限时使用这些额外上下文。

举例来说，你可以写一条授权策略，只允许列出绑定到特定 `.spec.nodeName` 的 Pod。客户端（也许是某个节点上的 kubelet）必须指定策略要求的 field selector，否则请求会被禁止。

这项变更使得在"客户端知道如何遵守你设定的限制"的前提下建立最小权限规则变得可行。Kubernetes v1.34 现在在按节点隔离或自定义多租户这类环境中支持更细粒度的控制。

这项工作属于 [KEP #4601](https://kep.k8s.io/4601)，由 SIG Auth 主导。

### 用细粒度控制限制匿名请求

现在你不必再整体启用或禁用匿名访问，而是可以配置一份严格的端点清单，规定哪些端点允许未认证请求。对于依赖匿名访问健康检查或引导端点（如 `/healthz`、`/readyz`、`/livez`）的集群，这提供了一个更安全的替代方案。

有了这项特性，可以在不修改外部探针或引导工具的情况下，避免因 RBAC 误配置而把广泛权限授予匿名用户。

这项工作属于 [KEP #4633](https://kep.k8s.io/4633)，由 SIG Auth 主导。

### 通过插件专属回调实现更高效的重新入队

`kube-scheduler` 现在能更准确地判断何时重试调度此前无法调度的 Pod。每个调度插件现在可以注册回调函数，告诉调度器某个新到的集群事件是否有可能让被拒绝的 Pod 重新变得可调度。

这减少了不必要的重试并提升了整体调度吞吐——尤其是在使用动态资源分配的集群里。该特性还允许某些插件在安全的情况下跳过通常的 backoff 延迟，在特定场景下让调度更快。

这项工作属于 [KEP #4247](https://kep.k8s.io/4247)，由 SIG Scheduling 主导。

### 有序的 Namespace 删除

半随机的资源删除顺序会造成安全缺口或非预期行为，比如 Pod 在其关联的 NetworkPolicy 被删除后仍然存活。

这项改进为 Kubernetes 的[命名空间](https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces/)引入了更有结构的删除流程，以确保资源移除安全且可确定。通过强制执行尊重逻辑与安全依赖的结构化删除顺序，这种做法保证 Pod 先于其他资源被移除。

该特性在 Kubernetes v1.33 引入，在 v1.34 晋级稳定。晋级通过缓解非确定性删除带来的风险提升了安全性与可靠性，也包括 [CVE-2024-7598](https://github.com/advisories/GHSA-r56h-j38w-hrqq) 中描述的漏洞。

这项工作属于 [KEP #5080](https://kep.k8s.io/5080)，由 SIG API Machinery 主导。

### 流式 **list** 响应

在 Kubernetes 中处理大型 **list** 响应过去是个显著的伸缩性挑战。当客户端请求庞大的资源列表（比如上千个 Pod 或自定义资源）时，API server 需要把整个对象集合序列化进一块很大的内存缓冲区再发送。这个过程造成了可观的内存压力，可能导致性能下降，影响集群整体稳定性。

为解决这个限制，引入了一种针对集合（list 响应）的流式编码机制。对 JSON 和 Kubernetes Protobuf 响应格式，该流式机制自动生效，相关特性门控已稳定。

这种做法的主要收益是避免了 API server 上的大块内存分配，从而得到更小、更可预测的内存占用。相应地，集群变得更有韧性、性能更好，在频繁请求大量资源列表的大规模环境中尤其如此。

这项工作属于 [KEP #5116](https://kep.k8s.io/5116)，由 SIG API Machinery 主导。

### 更健壮的 watch cache 初始化

watch cache 是 `kube-apiserver` 内部的缓存层，维护 etcd 中集群状态的最终一致副本。过去，当 `kube-apiserver` 启动时 watch cache 尚未初始化、或需要重新初始化时，会出现问题。

为解决这些问题，watch cache 的初始化过程已被改得更能容忍失败，从而提升控制平面的健壮性，并确保控制器和客户端能可靠地建立 watch。该改进在 v1.31 作为 beta 引入，现在已稳定。

这项工作属于 [KEP #4568](https://kep.k8s.io/4568)，由 SIG API Machinery 和 SIG Scalability 主导。

### 放宽 DNS search 路径校验

此前，Kubernetes 对 Pod DNS `search` 路径的严格校验常常在复杂或遗留网络环境中造成集成困难。这种限制性会阻断组织基础设施所需的配置，迫使管理员去做困难的绕行方案。

为解决这个问题，放宽后的 DNS 校验在 v1.32 作为 alpha 引入，现在已在 v1.34 晋级稳定。一个常见用例是 Pod 需要同时与集群内部服务和外域通信。通过在 Pod 的 `.spec.dnsConfig` 的 `searches` 列表首位设置单个点（`.`），管理员可以阻止系统解析器把集群内部搜索域附加到外部查询上。这样就避免为外部主机名向内部 DNS server 产生不必要的 DNS 请求，提升效率并避免潜在的解析错误。

这项工作属于 [KEP #4427](https://kep.k8s.io/4427)，由 SIG Network 主导。

### Windows `kube-proxy` 支持 Direct Service Return（DSR）

DSR 通过允许经由负载均衡器路由的返回流量绕过负载均衡器、直接响应客户端来提供性能优化，从而减轻负载均衡器的负担并改善整体延迟。关于 Windows 上的 DSR，可以读[Direct Server Return (DSR) in a nutshell](https://techcommunity.microsoft.com/blog/networkingblog/direct-server-return-dsr-in-a-nutshell/693710)。

该特性最初在 v1.14 引入，在 v1.34 晋级稳定。

这项工作属于 [KEP #5100](https://kep.k8s.io/5100)，由 SIG Windows 主导。

### 容器生命周期钩子的 Sleep action

为容器 PreStop 和 PostStart 生命周期钩子引入的 Sleep action，提供了一种直白的方式来管理优雅停机、改善容器生命周期的整体管理。

Sleep action 允许容器在启动之后、或终止之前暂停指定时长。使用负数或零的休眠时长会立即返回，效果等同空操作。

Sleep action 在 Kubernetes v1.29 引入，零值支持在 v1.32 加入。两个特性都在 v1.34 晋级稳定。

这项工作属于 [KEP #3960](https://kep.k8s.io/3960) 和 [KEP #4818](https://kep.k8s.io/4818)，由 SIG Node 主导。

### Linux 节点 swap 支持

历史上，Kubernetes 缺乏 swap 支持会导致工作负载不稳定，因为内存压力下的节点常常不得不突然终止进程。这尤其影响那些内存占用大但很少访问的应用，也阻碍了更优雅的资源管理。

为解决这个问题，v1.22 引入了可配置的按节点 swap 支持。它经历了 alpha 和 beta 阶段，已在 v1.34 晋级稳定。主要模式 `LimitedSwap` 允许 Pod 在现有内存限制之内使用 swap，为问题提供了直接的解决方案。默认情况下，`kubelet` 配置为 `NoSwap` 模式，意味着 Kubernetes 工作负载不能使用 swap。

该特性提升了工作负载稳定性，也允许更高效的资源利用。它使集群能够支持更多种类的应用，在资源受限环境中尤其如此——不过管理员必须考虑 swap 可能带来的性能影响。

这项工作属于 [KEP #2400](https://kep.k8s.io/2400)，由 SIG Node 主导。

### 允许环境变量使用特殊字符

Kubernetes 的环境变量校验规则已放宽，允许变量名包含几乎全部可打印 ASCII 字符，`=` 除外。

这项变更支持工作负载需要在变量名中使用非标准字符的场景——例如 .NET Core 这类框架用 `:` 表示嵌套配置键。

放宽后的校验适用于直接在 Pod spec 中定义的环境变量，也适用于通过 `envFrom` 引用 ConfigMap 和 Secret 注入的环境变量。

这项工作属于 [KEP #4369](https://kep.k8s.io/4369)，由 SIG Node 主导。

### 污点管理从 Node 生命周期中分离

历史上，`TaintManager` 根据节点状况（NotReady、Unreachable 等）给节点打上 NoSchedule 和 NoExecute 污点的逻辑，与 node 生命周期控制器紧密耦合。这种紧耦合让代码更难维护和测试，也限制了基于污点的驱逐机制的灵活性。

这个 KEP 把 `TaintManager` 重构为 Kubernetes controller manager 内部一个独立的控制器。这是一项内部架构改进，目的是提升代码的模块化与可维护性。这项变更让基于污点的驱逐逻辑可以被独立测试和演进，但对污点的使用方式没有直接影响用户的行为。

这项工作属于 [KEP #3902](https://kep.k8s.io/3902)，由 SIG Scheduling 和 SIG Node 主导。

## Beta 中的新特性

*以下是 v1.34 发布后进入 beta 的一部分改进。*

### Pod 级资源 requests 与 limits

为多容器 Pod 定义资源需求一直很难，因为 requests 和 limits 只能按容器设置。
这迫使开发者要么为每个容器超额预配资源，要么一丝不苟地把期望的总资源切分下去，配置变得复杂，还常常导致资源分配效率低下。

为简化这一点，引入了在 Pod 级别指定资源 requests 和 limits 的能力。这让开发者可以为 Pod 定义一个整体资源预算，并在其各容器之间共享。

该特性在 v1.32 作为 alpha 引入，在 v1.34 晋级 beta，HPA 现在也支持 Pod 级资源规格。

主要收益是为多容器 Pod 管理资源提供了更直观、更直接的方式。它确保所有容器使用的资源总量不超过 Pod 定义的 limits，从而实现更好的资源规划、更准确的调度，以及更高效的集群资源利用。

这项工作属于 [KEP #2837](https://kep.k8s.io/2837)，由 SIG Scheduling 和 SIG Autoscaling 主导。

### 用于 `kubectl` 用户偏好的 `.kuberc` 文件

`.kuberc` 配置文件允许你为 `kubectl` 定义偏好，比如默认选项和命令别名。与 kubeconfig 文件不同，`.kuberc` 配置文件不含集群详情、用户名或密码。

该特性在 v1.33 作为 alpha 引入，藏在环境变量 `KUBECTL_KUBERC` 之后。它已在 v1.34 晋级 beta 并默认启用。

这项工作属于 [KEP #3104](https://kep.k8s.io/3104)，由 SIG CLI 主导。

### 外部 ServiceAccount token 签名

传统上，Kubernetes 使用在 `kube-apiserver` 启动时从磁盘加载的静态签名密钥来管理 ServiceAccount token。这项特性引入了 `ExternalJWTSigner` gRPC 服务用于进程外签名，使 Kubernetes 发行版可以对接外部密钥管理方案（例如 HSM、云 KMS）来完成 ServiceAccount token 签名，而不是使用基于磁盘的静态密钥。

该特性在 v1.32 作为 alpha 引入，这项外部 JWT 签名能力在 v1.34 推进到 beta 并默认启用。

这项工作属于 [KEP #740](https://kep.k8s.io/740)，由 SIG Auth 主导。

### beta 中的 DRA 特性

#### 用于安全资源监控的 admin access

DRA 通过 ResourceClaim 或 ResourceClaimTemplate 里的 `adminAccess` 字段支持受控的管理性访问，允许集群运维人员访问已被他人使用的设备，以便监控或诊断。这种特权模式仅限于有权在带 `resource.k8s.io/admin-access: "true"` 标签的命名空间中创建此类对象的用户，确保普通工作负载不受影响。该特性在 v1.34 晋级 beta，通过基于命名空间的授权检查，在保留工作负载隔离的同时提供了安全的自省能力。

这项工作属于 [KEP #5018](https://kep.k8s.io/5018)，由 WG Device Management 和 SIG Auth 主导。

#### ResourceClaim 与 ResourceClaimTemplate 中的优先级备选

工作负载可能在单块高性能 GPU 上跑得最好，但用两块中端 GPU 也许同样能跑。

有了特性门控 `DRAPrioritizedList`（现已默认启用），ResourceClaim 和 ResourceClaimTemplate 获得了一个名为 `firstAvailable` 的新字段。这个字段是一个有序列表，允许用户声明一个请求可以以不同方式被满足，包括在特定硬件不可用时干脆什么都不分配。调度器会按顺序尝试列表中的备选项，因此工作负载会拿到集群中当前可用的最优设备组合。

这项工作属于 [KEP #4816](https://kep.k8s.io/4816)，由 WG Device Management 主导。

#### `kubelet` 上报已分配的 DRA 资源

`kubelet` 的 API 已更新，可以上报通过 DRA 分配的 Pod 资源。这让节点监控代理能够发现某个节点上 Pod 已分配的 DRA 资源。此外，它还使节点组件能够在开发新特性和集成时使用 PodResourcesAPI，并利用这些 DRA 信息。

从 Kubernetes v1.34 开始，该特性默认启用。

这项工作属于 [KEP #3695](https://kep.k8s.io/3695)，由 WG Device Management 主导。

### `kube-scheduler` 非阻塞 API 调用

`kube-scheduler` 在调度周期内发起阻塞式 API 调用，造成性能瓶颈。这项特性引入异步 API 处理，通过带请求去重的优先级队列系统，让调度器在 API 操作于后台完成时继续处理 Pod。关键收益包括降低调度延迟、避免调度器线程在 API 延迟期间被饿死，以及对无法调度的 Pod 立即重试的能力。该实现保持向后兼容，并新增了用于监控未完成 API 操作的指标。

这项工作属于 [KEP #5229](https://kep.k8s.io/5229)，由 SIG Scheduling 主导。

### 变异准入策略

[MutatingAdmissionPolicies](https://kubernetes.io/docs/reference/access-authn-authz/mutating-admission-policy/) 为变异准入 webhook 提供了一种声明式的、进程内的替代方案。这项特性利用 CEL 的对象实例化与 JSON Patch 策略，结合 Server Side Apply 的合并算法。

它允许管理员直接在 API server 中定义变异规则，从而显著简化准入控制。

该特性在 v1.32 作为 alpha 引入，在 v1.34 晋级 beta。

这项工作属于 [KEP #3962](https://kep.k8s.io/3962)，由 SIG API Machinery 主导。

### 可做快照的 API server 缓存

`kube-apiserver` 的缓存机制（watch cache）能高效地服务对最新观测状态的请求。然而，针对先前状态的 **list** 请求（比如通过分页、或通过指定 `resourceVersion`）常常绕过这份缓存，直接从 etcd 服务。这种对 etcd 的直接访问显著增加了性能成本，而且由于传输大块数据造成内存压力，在大型资源上还可能引发稳定性问题。

在默认启用的 `ListFromCacheSnapshot` 特性门控下，只要存在 `resourceVersion` 比请求更早的可用快照，`kube-apiserver` 就会尝试从快照提供响应。`kube-apiserver` 启动时没有快照，每发生一次 watch 事件就创建一个新快照，并保留它们，直到检测到 etcd 被压实、或缓存中充满了超过 75 秒的事件。如果提供的 `resourceVersion` 不可用，服务器会回落到 etcd。

这项工作属于 [KEP #4988](https://kep.k8s.io/4988)，由 SIG API Machinery 主导。

### Kubernetes 原生类型的声明式校验工具

在这个版本之前，Kubernetes 内置 API 的校验规则完全是手写的，这让维护者难以发现、理解、改进和测试它们。也没有单一途径能找到可能适用于某个 API 的所有校验规则。

*声明式校验* 对 Kubernetes 维护者的好处，是让 API 的开发、维护与评审更容易，同时支持程序化检查，从而带来更好的工具与文档。对于使用 Kubernetes 库编写自己代码的人（例如写控制器），新方法通过 IDL 标签来简化新字段的添加，而不再需要复杂的校验函数。这项变更通过自动化校验样板代码来加速 API 创建，并通过在带版本的类型上执行校验来给出更相关的错误信息。

这项增强（在 v1.33 晋级 beta，并在 v1.34 继续为 beta）把基于 CEL 的校验规则带到 Kubernetes 原生类型上。它允许直接在类型定义中定义更细粒度、声明式的校验，改善 API 一致性与开发者体验。

这项工作属于 [KEP #5073](https://kep.k8s.io/5073)，由 SIG API Machinery 主导。

### 用于 **list** 请求的流式 informer

流式 informer 特性自 v1.32 起一直是 beta，在 v1.34 获得了进一步的 beta 完善。这项能力允许 **list** 请求以来自 API server watch cache 的连续对象流形式返回数据，而不是直接从 etcd 拼装分页结果。通过复用 **watch** 操作所用的同一套机制，API server 可以在服务大数据集的同时保持内存占用平稳，避免影响稳定性的分配尖峰。

在这个版本中，`kube-apiserver` 和 `kube-controller-manager` 都默认采用了新的 `WatchList` 机制。对 `kube-apiserver` 而言，这意味着 list 请求被更高效地流式处理；而 `kube-controller-manager` 则受益于一种更省内存、更可预测的 informer 工作方式。这些改进共同降低了大 list 操作期间的内存压力，也提升了持续负载下的可靠性，让 list 流式处理更可预测、更高效。

这项工作属于 [KEP #3157](https://kep.k8s.io/3157)，由 SIG API Machinery 和 SIG Scalability 主导。

### Windows 节点的优雅停机处理

Windows 节点上的 `kubelet` 现在可以检测系统关机事件，并开始优雅地终止正在运行的 Pod。这镜像了 Linux 上已有的行为，有助于确保工作负载在计划内关机或重启时干净退出。

当系统开始关机时，`kubelet` 通过标准的终止逻辑做出反应。它尊重已配置的生命周期钩子和 grace period，给 Pod 留出在节点断电前停止的时间。该特性依赖 Windows 的 pre-shutdown 通知来协调这个过程。这项增强提升了维护、重启或系统更新期间工作负载的可靠性。它现在处于 beta 并默认启用。

这项工作属于 [KEP #4802](https://kep.k8s.io/4802)，由 SIG Windows 主导。

### 原地调整 Pod 资源的改进

原地调整 Pod 资源在 v1.33 晋级 beta 并默认启用，在 v1.34 获得进一步改进，包括支持减少内存用量以及与 Pod 级资源集成。

该特性在 v1.34 仍为 beta。详细用法说明与示例请参考文档：[Resize CPU and Memory Resources assigned to Containers](https://kubernetes.io/docs/tasks/configure-pod-container/resize-container-resources/)。

这项工作属于 [KEP #1287](https://kep.k8s.io/1287)，由 SIG Node 和 SIG Autoscaling 主导。

## Alpha 中的新特性

*以下是 v1.34 发布后进入 alpha 的一部分改进。*

### 用于 mTLS 认证的 Pod 证书

在集群内认证工作负载、尤其是与 API server 通信时，主要依赖 ServiceAccount token。这些 token 虽然有效，但对于为双向 TLS（mTLS）建立强大且可验证的身份并不总是理想，在与期望证书认证的外部系统集成时还会带来挑战。

Kubernetes v1.34 引入了内置机制，让 Pod 可以通过 [PodCertificateRequests](https://kubernetes.io/docs/reference/access-authn-authz/certificate-signing-requests/#pod-certificate-requests) 获取 X.509 证书。`kubelet` 可以为 Pod 请求和管理证书，这些证书随后可用于通过 mTLS 向 Kubernetes API server 和其他服务认证。

主要收益是为 Pod 提供了更健壮、更灵活的身份机制。它提供了一种原生方式来实现强 mTLS 认证，而不必只依赖 bearer token，让 Kubernetes 与标准安全实践对齐，也简化了与具备证书感知能力的可观测性和安全工具的集成。

这项工作属于 [KEP #4317](https://kep.k8s.io/4317)，由 SIG Auth 主导。

### "Restricted" Pod 安全标准现在禁止远程探针

探针和生命周期处理器里的 `host` 字段允许用户指定 `podIP` 之外的实体让 `kubelet` 去探测。

然而，这打开了一条滥用与绕过安全控制的攻击路径，因为 `host` 字段可以被设为**任意**值，包括安全敏感的外部主机，或节点上的 localhost。

在 Kubernetes v1.34 中，只有当 Pod 要么不设置 `host` 字段、要么根本不使用这类探针时，才满足 [Restricted](https://kubernetes.io/docs/concepts/security/pod-security-standards/#restricted) Pod 安全标准。你可以用 *Pod security admission* 或第三方方案来强制 Pod 满足这一标准。由于这些是安全控制，请查阅文档以理解你所选强制机制的局限与行为。

这项工作属于 [KEP #4940](https://kep.k8s.io/4940)，由 SIG Auth 主导。

### 用 `.status.nominatedNodeName` 表达 Pod 的落点意图

当 `kube-scheduler` 绑定 Pod 到节点需要时间时，集群 autoscaler 可能无法理解某个 Pod 即将被绑定到特定节点。于是它们可能误以为该节点利用率不足而将其删除。

为解决这个问题，`kube-scheduler` 现在不仅可以用 `.status.nominatedNodeName` 表示正在进行的抢占，还可以用来表达 Pod 的落点意图。启用 `NominatedNodeNameForExpectation` 特性门控后，调度器会用这个字段表明 Pod 将被绑定到哪里。这把内部预留暴露出来，帮助外部组件做出明智决策。

这项工作属于 [KEP #5278](https://kep.k8s.io/5278)，由 SIG Scheduling 主导。

### alpha 中的 DRA 特性

#### DRA 的资源健康状态

很难知道 Pod 正在使用的设备已经故障或暂时不健康，这让排查 Pod 崩溃变得困难甚至不可能。

DRA 的 Resource Health Status 通过在 Pod 的 status 中暴露分配给该 Pod 的设备的健康状态来改善可观测性。这让识别与不健康设备相关的 Pod 问题原因变得更容易，也能做出恰当响应。

要启用这项功能，必须开启 `ResourceHealthStatus` 特性门控，并且 DRA 驱动必须实现 `DRAResourceHealth` gRPC 服务。

这项工作属于 [KEP #4680](https://kep.k8s.io/4680)，由 WG Device Management 主导。

#### 扩展资源映射

扩展资源映射提供了一种比 DRA 的表达式、灵活式做法更简单的替代方案，给出描述资源容量与消耗的直白方式。这项特性让集群管理员可以把 DRA 管理的资源公布为*扩展资源*，使应用开发者和运维者可以继续用熟悉的容器 `.spec.resources` 语法来消费它们。

这使既有工作负载无需修改就能采用 DRA，简化了应用开发者和集群管理员转向 DRA 的过程。

这项工作属于 [KEP #5004](https://kep.k8s.io/5004)，由 WG Device Management 主导。

#### DRA 可消费容量

Kubernetes v1.33 增加了对资源驱动公布设备可用切片而不是把整块设备当作全有或全无资源的支持。然而这种做法无法处理这样的场景：设备驱动依据用户需求管理设备资源中细粒度、动态的部分，或者独立于 ResourceClaim（受其 spec 与命名空间限制）来共享这些资源。

启用 `DRAConsumableCapacity` 特性门控（在 v1.34 作为 alpha 引入）允许资源驱动在同一设备、甚至设备的同一切片上，跨多个 ResourceClaim 或跨多个 DeviceRequest 共享。

该特性还扩展了调度器，使其支持分配设备资源的一部分——如 `capacity` 字段所定义。

这项 DRA 特性改善了跨命名空间与 claim 的设备共享，并使其贴合 Pod 需求。它让驱动能够执行容量限制、增强调度，并支持诸如带宽感知网络和多租户共享之类的新用例。

这项工作属于 [KEP #5075](https://kep.k8s.io/5075)，由 WG Device Management 主导。

#### 设备绑定条件

Kubernetes 调度器变得更为可靠：它会推迟把 Pod 绑定到节点，直到其所需的外部资源（比如可挂载设备或 FPGA）被确认就绪。

这个延迟机制实现在调度框架的 [PreBind 阶段](https://kubernetes.io/docs/concepts/scheduling-eviction/scheduling-framework/#pre-bind)。在这个阶段，调度器会检查所有必需的设备条件是否满足，然后才继续绑定。这使得与外部设备控制器的协调成为可能，确保调度更稳健、更可预测。

这项工作属于 [KEP #5007](https://kep.k8s.io/5007)，由 WG Device Management 主导。

### 容器重启规则

目前 Pod 内所有容器在退出或崩溃时都遵循同一个 `.spec.restartPolicy`。然而运行多个容器的 Pod 可能对每个容器有不同的重启要求。例如，对于用于执行初始化的 init 容器，你可能不希望在它们失败后重试初始化。类似地，在有着长时间运行训练工作负载的 ML 研究环境中，以可重试退出码失败的容器应快速原地重启，而不是触发 Pod 重建并丢失进度。

Kubernetes v1.34 引入了 `ContainerRestartRules` 特性门控。启用后，可以为 Pod 内每个容器指定 `restartPolicy`。还可以定义 `restartPolicyRules` 列表，根据最后一次退出码覆盖 `restartPolicy`。这提供了处理复杂场景、更好地利用计算资源所需的细粒度控制。

这项工作属于 [KEP #5307](https://kep.k8s.io/5307)，由 SIG Node 主导。

### 从运行时创建的文件加载环境变量

应用开发者长期以来一直要求在声明环境变量方面有更大的灵活性。传统上，环境变量是在 API server 侧通过静态值、ConfigMap 或 Secret 声明的。

在 `EnvFiles` 特性门控之后，Kubernetes v1.34 引入了在运行时声明环境变量的能力。一个容器（通常是 init 容器）可以生成变量并存入文件，随后启动的容器则可以从该文件加载环境变量。这种做法消除了"包装"目标容器入口点的需要，使 Pod 内的容器编排更灵活。

这项特性尤其有利于 AI/ML 训练工作负载——训练 Job 里的每个 Pod 都需要用运行时确定的值来初始化。

这项工作属于 [KEP #3721](https://kep.k8s.io/3721)，由 SIG Node 主导。

> 💡 **译注**：为什么"从文件加载环境变量"要等这么久？因为环境变量在容器启动那一刻就被固定进进程的 `environ`，而 kubelet 必须在下发容器 spec 时就给出确定值。此前唯一的变通是把真正的启动命令包一层 shell 脚本，先 `source` 再 `exec`——这会破坏 PID 1 的信号处理，也让 exec 探针和 `kubectl exec` 的目标变得不确定。把这一步挪到运行时文件里，日志采集、追踪注入这类"启动前必须拿到动态值"的场景才不必再牺牲进程模型。（注：原文此处 KEP 编号写作 #5307，但链接指向 3721，以链接为准。）

## v1.34 的晋级、弃用与移除

### 晋级到稳定

这里列出所有晋级到稳定（也称为*正式可用*）的特性。包含新特性与 alpha 到 beta 晋级的完整更新列表，请看发布说明。

这个版本共有 23 项增强晋级稳定：

- [允许环境变量包含几乎全部可打印 ASCII 字符](https://kep.k8s.io/4369)
- [允许 Job 控制器在 Pod 完全终止后重新创建 Pod](https://kep.k8s.io/3939)
- [允许 PreStop 钩子的 Sleep Action 使用零值](https://kep.k8s.io/4818)
- [API Server tracing](https://kep.k8s.io/647)
- [AppArmor 支持](https://kep.k8s.io/24)
- [按 Field 与 Label Selector 授权](https://kep.k8s.io/4601)
- [从缓存做一致性读取](https://kep.k8s.io/2340)
- [把 TaintManager 与 NodeLifecycleController 解耦](https://kep.k8s.io/3902)
- [从 CRI 发现 cgroup 驱动](https://kep.k8s.io/4033)
- [DRA：结构化参数](https://kep.k8s.io/4381)
- [为 PreStop 钩子引入 Sleep Action](https://kep.k8s.io/3960)
- [Kubelet OpenTelemetry Tracing](https://kep.k8s.io/2831)
- [Kubernetes VolumeAttributesClass ModifyVolume](https://kep.k8s.io/3751)
- [节点内存 swap 支持](https://kep.k8s.io/2400)
- [只对已配置的端点允许匿名认证](https://kep.k8s.io/4633)
- [有序的命名空间删除](https://kep.k8s.io/5080)
- [kube-scheduler 中用于精确重新入队的插件级回调函数](https://kep.k8s.io/4247)
- [放宽 DNS search 字符串校验](https://kep.k8s.io/4427)
- [健壮的 Watchcache 初始化](https://kep.k8s.io/4568)
- [LIST 响应的流式编码](https://kep.k8s.io/5116)
- [结构化认证配置](https://kep.k8s.io/3331)
- [Windows kube-proxy 支持 Direct Service Return（DSR）与 overlay 网络](https://kep.k8s.io/5100)
- [支持从卷扩容失败中恢复](https://kep.k8s.io/1790)

### 弃用与移除

随着 Kubernetes 的发展与成熟，为了改善项目整体健康，一些特性可能被弃用、移除，或被更好的特性替代。关于这个流程的更多细节，见 Kubernetes 的[弃用与移除策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)。Kubernetes v1.34 包含若干项弃用。

#### 手工配置 cgroup 驱动被弃用

历史上，配置正确的 cgroup 驱动一直是运行 Kubernetes 集群的用户的一个痛点。

Kubernetes v1.28 增加了一种方式，让 `kubelet` 可以查询 CRI 实现、找出该用哪个 cgroup 驱动。这种自动检测现在被**强烈推荐**，对其的支持已在 v1.34 晋级稳定。

如果你的 CRI 容器运行时不支持上报它所需的 cgroup 驱动，你应该升级或更换容器运行时。

`kubelet` 配置文件中 `cgroupDriver` 配置项现在被弃用。对应的命令行选项 `--cgroup-driver` 此前已被弃用，因为 Kubernetes 建议改用配置文件。

配置项与命令行选项都将在未来的版本中移除，该移除不会早于 v1.36 次版本。

这项工作属于 [KEP #4033](https://kep.k8s.io/4033)，由 SIG Node 主导。

#### Kubernetes 将在 v1.36 结束对 containerd 1.x 的支持

虽然 Kubernetes v1.34 仍支持 containerd 1.7 及其他 containerd LTS 版本，但作为自动 cgroup 驱动检测的后果，Kubernetes SIG Node 社区已正式议定 containerd v1.X 的最终支持时间表。

最后提供该支持的 Kubernetes 版本将是 v1.35（与 containerd 1.7 的 EOL 对齐）。这是一个提前的警示：如果你在使用 containerd 1.X，请考虑尽快切换到 2.0+。

你可以监控 `kubelet_cri_losing_support` 指标来判断集群中是否有节点正在使用即将过期的 containerd 版本。

这项工作属于 [KEP #4033](https://kep.k8s.io/4033)，由 SIG Node 主导。

#### `PreferClose` 流量分布被弃用

Kubernetes [Service](https://kubernetes.io/docs/concepts/services-networking/service/) 里的 `spec.trafficDistribution` 字段让用户表达流量应如何路由到 Service 端点的偏好。

[KEP-3015](https://kep.k8s.io/3015) 弃用 `PreferClose`，并引入两个额外的值：`PreferSameZone` 和 `PreferSameNode`。`PreferSameZone` 是既有 `PreferClose` 的别名，用于澄清其语义。`PreferSameNode` 允许在可能时把连接投递到本地端点，不可能时回落到远端端点。

该特性在 v1.33 引入，位于 `PreferSameTrafficDistribution` 特性门控之后。它已在 v1.34 晋级 beta 并默认启用。

这项工作属于 [KEP #3015](https://kep.k8s.io/3015)，由 SIG Network 主导。

## 发布说明

Kubernetes v1.34 发布的全量细节请看我们的[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.34.md)。

## 获取方式

Kubernetes v1.34 可在 [GitHub](https://github.com/kubernetes/kubernetes/releases/tag/v1.34.0) 或 [Kubernetes 下载页面](https://kubernetes.io/releases/download/)下载。

要开始使用 Kubernetes，可以看这些[交互式教程](https://kubernetes.io/docs/tutorials/)，或用 [minikube](https://minikube.sigs.k8s.io/) 运行本地 Kubernetes 集群。你也可以用 [kubeadm](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/create-cluster-kubeadm/) 轻松安装 v1.34。

## 发布团队

Kubernetes 之所以成为可能，全靠其社区的支持、承诺与努力。每个发布团队都由专注的社区志愿者组成，他们一起构建构成你所依赖的 Kubernetes 发布的众多部件。这需要来自社区各个角落的人的专业技能，从代码本身到文档与项目管理。

[我们缅怀 Rodolfo "Rodo" Martínez Vega](https://github.com/cncf/memorials/blob/main/rodolfo-martinez.md)，一位专注的贡献者，他对技术与社区建设的热情在 Kubernetes 社区留下了印记。Rodo 在多个发布周期中担任 Kubernetes 发布团队成员，包括 v1.22-v1.23 和 v1.25-v1.30，展现了对项目成功与稳定的坚定承诺。

除了发布团队的贡献，Rodo 还深度参与了 Cloud Native LATAM 社区的培育，帮助弥合这一领域中的语言与文化障碍。他在 Kubernetes 文档西班牙语版本和 CNCF 词汇表上的工作，体现了他让知识可被全世界西班牙语开发者获取的执着。Rodo 的遗产通过他指导过的无数社区成员、他帮助交付的版本，以及他帮助培育的充满活力的 LATAM Kubernetes 社区延续下去。

我们要感谢整个[发布团队](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.34/release-team.md)为向社区交付 Kubernetes v1.34 而付出的无数小时。发布团队的成员从第一次做 shadow 的新人，到历经多个发布周期锤炼的资深团队负责人。特别要感谢我们的发布负责人 Vyom Yadav，感谢他引导我们走过一个成功的发布周期，感谢他亲力亲为解决问题的作风，也感谢他带来的推动社区前行的能量与关怀。

## 项目速度

CNCF 的 K8s [DevStats](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&var-period=m&var-repogroup_name=All) 项目汇总了一批与 Kubernetes 及各子项目速度相关的有趣数据点。这涵盖从个人贡献到参与贡献的公司数量，展示了演进这个生态所投入努力的深度与广度。

在 v1.34 发布周期内（从 2025 年 5 月 19 日到 2025 年 8 月 27 日，共 15 周），Kubernetes 收到了来自多达 106 家公司和 491 位个人的贡献。在更广的云原生生态中，这个数字上升到 370 家公司，共计 2235 位贡献者。

注意，"贡献"计入的是有人提交 commit、做代码评审、评论、创建 issue 或 PR、评审 PR（包括博客与文档），或对 issue 和 PR 发表评论。

如果你有兴趣贡献，请访问贡献者网站上的[入门指南](https://www.kubernetes.dev/docs/guide/#getting-started)。

本数据的来源：

- [为 Kubernetes 贡献的公司](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&from=1747609200000&to=1756335599000&var-period=d28&var-repogroup_name=Kubernetes&var-repo_name=kubernetes%2Fkubernetes)
- [生态整体贡献](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&from=1747609200000&to=1756335599000&var-period=d28&var-repogroup_name=All&var-repo_name=kubernetes%2Fkubernetes)

## 活动更新

探索即将举行的 Kubernetes 与云原生相关活动，包括 KubeCon + CloudNativeCon、KCD 以及全球其他值得关注的会议。保持关注，也参与到 Kubernetes 社区中来！

**2025 年 8 月**

- [**KCD - Kubernetes Community Days: Colombia**](https://community.cncf.io/events/details/cncf-kcd-colombia-presents-kcd-colombia-2025/)：2025 年 8 月 28 日 | 哥伦比亚，波哥大

**2025 年 9 月**

- [**CloudCon Sydney**](https://community.cncf.io/events/details/cncf-cloud-native-sydney-presents-cloudcon-sydney-sydney-international-convention-centre-910-september/)：2025 年 9 月 9–10 日 | 澳大利亚，悉尼
- [**KCD - Kubernetes Community Days: San Francisco Bay Area**](https://community.cncf.io/events/details/cncf-kcd-sf-bay-area-presents-kcd-san-francisco-bay-area/)：2025 年 9 月 9 日 | 美国，旧金山
- [**KCD - Kubernetes Community Days: Washington DC**](https://community.cncf.io/events/details/cncf-kcd-washington-dc-presents-kcd-washington-dc-2025/)：2025 年 9 月 16 日 | 美国，华盛顿特区
- [**KCD - Kubernetes Community Days: Sofia**](https://community.cncf.io/events/details/cncf-kcd-sofia-presents-kubernetes-community-days-sofia/)：2025 年 9 月 18 日 | 保加利亚，索非亚
- [**KCD - Kubernetes Community Days: El Salvador**](https://community.cncf.io/events/details/cncf-kcd-el-salvador-presents-kcd-el-salvador/)：2025 年 9 月 20 日 | 萨尔瓦多，圣萨尔瓦多

**2025 年 10 月**

- [**KCD - Kubernetes Community Days: Warsaw**](https://community.cncf.io/events/details/cncf-kcd-warsaw-presents-kcd-warsaw-2025/)：2025 年 10 月 9 日 | 波兰，华沙
- [**KCD - Kubernetes Community Days: Edinburgh**](https://community.cncf.io/events/details/cncf-kcd-uk-presents-kubernetes-community-days-uk-edinburgh-2025/)：2025 年 10 月 21 日 | 英国，爱丁堡
- [**KCD - Kubernetes Community Days: Sri Lanka**](https://community.cncf.io/events/details/cncf-kcd-sri-lanka-presents-kcd-sri-lanka-2025/)：2025 年 10 月 26 日 | 斯里兰卡，科伦坡

**2025 年 11 月**

- [**KCD - Kubernetes Community Days: Porto**](https://community.cncf.io/events/details/cncf-kcd-porto-presents-kcd-porto-2025/)：2025 年 11 月 3 日 | 葡萄牙，波尔图
- [**KubeCon + CloudNativeCon North America 2025**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)：2025 年 11 月 10-13 日 | 美国，亚特兰大
- [**KCD - Kubernetes Community Days: Hangzhou**](https://sessionize.com/kcd-hangzhou-and-oicd-2025/)：2025 年 11 月 15 日 | 中国，杭州

**2025 年 12 月**

- [**KCD - Kubernetes Community Days: Suisse Romande**](https://community.cncf.io/events/details/cncf-kcd-suisse-romande-presents-kcd-suisse-romande/)：2025 年 12 月 4 日 | 瑞士，日内瓦

你可以在[这里](https://community.cncf.io/events/#/list)找到最新的活动详情。

## 即将举行的发布网络研讨会

欢迎在 **2025 年 9 月 24 日（周三）16:00（UTC）** 与 Kubernetes v1.34 发布团队成员一起，了解本次发布的亮点。更多信息与注册请访问 CNCF Online Programs 站点上的[活动页面](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cloud-native-live-kubernetes-v134-release/)。

## 参与其中

参与 Kubernetes 最简单的方式，就是加入众多与你兴趣相符的[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）。有想向 Kubernetes 社区广播的内容？在我们的每周[社区例会](https://github.com/kubernetes/community/tree/master/communication)以及下面的渠道说出你的声音。感谢你一直以来的反馈与支持。

- 在 Bluesky 上关注 [@Kubernetesio](https://bsky.app/profile/kubernetes.io) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 参与社区讨论
- 在 [Slack](http://slack.k8s.io/) 加入社区
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)
- 在[博客](https://kubernetes.io/blog/)上读更多 Kubernetes 动态
- 了解 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)的更多信息

## 总结

- **先看默认行为，再看新特性**。这个版本真正的风险点在"默认打开"：DRA 及其 beta 特性无需 opt in，`.kuberc` 默认被读取——升级前应确认驱动版本与镜像里的 `$HOME/.kube`。
- **控制平面的内存模型有实质变化**。流式 **list** 编码、可快照的 watch cache、流式 informer 三件事叠在一起，把"大 list 把 apiserver 内存打爆"这个老问题从架构上拆掉了。
- **授权粒度变细，但前提是客户端配合**。基于 selector 的策略要求客户端主动带上策略指定的 selector，否则请求被禁止——所以它是收紧而非宽松，升级前要检查依赖 list 全量的组件。
- **kubelet 侧的清理已经开始**。`cgroupDriver` 配置项和 `--cgroup-driver` 都被弃用，containerd 1.x 的支持在 v1.35 结束；这两条对自建集群的运维影响比任何新特性都直接。
- **这是一份清单，不是一份教程**。想把某个特性用起来，得顺着每个条目的 KEP 链接读实现细节与已知限制。
