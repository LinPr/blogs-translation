# 企业与开发者为什么应该采用 gVisor 这类技术来加强容器安全

> 原文标题：Por qué las Empresas y Desarrolladores Deberían Adoptar Tecnologías como gVisor para Aumentar la Seguridad de sus Contenedores
> 原文链接：https://www.cncf.io/blog/2024/09/19/por-que-las-empresas-y-desarrolladores-deberian-adoptar-tecnologias-como-gvisor-para-aumentar-la-seguridad-de-sus-contenedores/
> 发布日期：2024-09-19
> 原文作者：Gerardo Lopez Falcon

---

## 核心要点

- 传统容器共享宿主内核：一个容器被攻破，攻击者就有机会触达内核、进而横向影响同节点的其他容器。
- gVisor 的做法是在应用与宿主内核之间插入一层用 Go 实现的用户态内核（Sentry），自行处理大部分 syscall，从而压缩宿主内核的暴露面。
- 三大收益：隔离更硬、与 Docker / Kubernetes 集成成本低、运行时攻击（提权、内核漏洞利用）的成功率下降。
- 落地只需两步：在节点上安装 runsc，再让 Docker 用 `--runtime=runsc`、或让 Kubernetes Pod 通过 `runtimeClassName: gvisor` 指定运行时。
- 同类方案还有 Kata Containers（轻量 VM + 容器体验）与 Firecracker（microVM hypervisor，AWS Lambda / Fargate 在用），可以组合使用。

## 导读

容器安全的老问题是「共享内核」：镜像隔离做得再好，syscall 还是直通宿主内核，一个内核漏洞就可能让隔离全线失效。这篇文章介绍 gVisor 这条路线——不换虚拟化，而是在用户态重新实现一层内核来接管 syscall。文章覆盖了威胁模型、gVisor 的机制与收益、Docker 与 Kubernetes 的最小落地步骤，以及与 Kata Containers、Firecracker 的定位差异。适合正在评估「多租户场景要不要加一层沙箱」的平台团队作为选型入门。

---

在当今的软件开发世界里，容器已经改变了企业和开发者部署、管理应用的方式。但伴随这项新技术而来的，还有新的安全威胁。容器的普及与其共享本质，让运行时安全成为首要关切。这正是 **gVisor** 这类技术登场的地方——它提供额外的一层安全与隔离，保护应用及其数据免受运行时攻击。

> 💡 **译注**：为什么「共享内核」这件事如此关键？容器本质上是宿主内核上的一组 namespace + cgroup 约束，隔离由内核自己保证。一旦应用能触发内核里的内存破坏类漏洞（提权、容器逃逸），隔离边界就等同于失效——因为攻防双方站在同一层。gVisor 的取舍是：不追求「完全隔离」（那是 VM 的路线），而是把攻击者能接触到的内核接口缩小到极小，让逃逸需要攻破的攻击面从「整个 Linux 内核」降到「一层用 Go 写的、受限的 syscall 实现」。

### 当前态势：容器中的漏洞

容器为运行应用提供了轻量、高效的环境。然而和任何技术一样，它们并非没有风险。传统容器虽然比裸机或虚拟机上运行的应用更安全，但它们共享宿主操作系统的内核。这意味着一旦某个容器被攻破，攻击者就有可能访问内核，以及其他容器或共享资源。

容器上最常见的攻击包括：

- **权限提升（privilege escalation）：** 攻击者从被攻破的容器获得对底层操作系统的访问权。
- **内核漏洞利用：** 利用宿主内核漏洞发起的攻击。
- **运行时代码注入：** 在应用运行期间注入恶意代码。

下图对比了两种隔离路径的差别——关键就在于 syscall 是否直达宿主内核：

{{< figure src="/images/posts/cncf/938-por-que-las-empresas-y-desarrolladores-deberian-adoptar-tecnologias-como-gvisor-para-aumentar-la-seguridad-de-sus-contenedores/01-compare.svg"
    caption="传统容器（runc）的 syscall 直达宿主内核，内核漏洞即逃逸风险；gVisor（runsc）由用户态 Sentry 接管 syscall，把宿主内核的暴露面压到极小。" >}}

### 用 gVisor 这类技术缓解威胁

为应对这些风险，容器领域出现了多种专门的安全方案，其中 **gVisor** 是最突出的一种。

#### 什么是 gVisor？

gVisor 是 Google 开发的容器运行时，目标是在容器与宿主内核之间提供更强的隔离。它不直接与宿主共享内核，而是充当一层中间层，自行实现相当一部分系统调用（syscall），并不完全依赖内核。这缩小了攻击面，因为容器不再直接与底层操作系统交互。

#### gVisor 的收益：

1. **更强的隔离：** gVisor 在容器与宿主操作系统之间构建了更坚固的沙箱。即使攻击者攻破了容器，要访问宿主内核也更加困难。
2. **与 Docker 和 Kubernetes 兼容：** gVisor 可以很方便地集成进 Docker、Kubernetes 这类主流平台，对已经在用它们的开发者和企业来说门槛不高。
3. **降低运行时风险：** 通过拦截系统调用并在受控环境中执行，gVisor 把权限提升、内核漏洞利用这类运行时攻击的可能性降到最低。

下图展示了 gVisor 的拦截层落在哪里：

{{< figure src="/images/posts/cncf/938-por-que-las-empresas-y-desarrolladores-deberian-adoptar-tecnologias-como-gvisor-para-aumentar-la-seguridad-de-sus-contenedores/02-intercept.svg"
    caption="gVisor 的层级：应用 syscall 先进入用户态 Sentry，文件访问经 Gofer 代理，宿主内核只看到极少量受控调用。" >}}

### 容器安全领域的其他技术

除 gVisor 之外，云原生生态中还有其他方案也在改善容器安全：

- **Kata Containers：** 把轻量虚拟机的隔离性与容器的效率结合起来，增强容器与宿主之间的隔离。
- **Firecracker：** 被 AWS Lambda 和 Fargate 使用，是一个为 microVM 设计的 hypervisor，用于在大规模环境中隔离函数与容器。

这些技术各自提供了加强容器环境安全的不同思路，也可以组合使用，以获得更好的应用防护。

### 在云原生架构中落地 gVisor

把 gVisor 集成进基于 Kubernetes 或 Docker 的基础设施，步骤相当直接：

#### 在 Docker 中：

1. 在宿主系统上安装 gVisor。
2. 配置 Docker，把 runsc（gVisor）运行时作为传统 runc 运行时的替代选项。

用 runsc 作为运行时来启动容器：

```
docker run --runtime=runsc -it alpine
```

#### 在 Kubernetes 中：

1. 在集群的每个节点上安装 gVisor。
2. 配置 Kubernetes 的 `RuntimeClass`，让部分 Pod 使用 gVisor 作为运行时。

更新 Pod 的 manifest，改用新的 `RuntimeClass`：

```
apiVersion: v1
kind: Pod
metadata:
  name: secure-pod
spec:
  runtimeClassName: gvisor
  containers:
  - name: my-app
    image: alpine
```

完成这些配置后，容器就会跑在 gVisor 上，获得更强的保护。

### 行动号召

企业和开发者现在就该在容器安全的演进上迈出下一步。随着越来越多组织把应用迁移到云上、采用容器，威胁也在演进。采用 **gVisor** 这类方案，不仅能缓解运行时风险，也能让你对应用的安全性更有信心。

如果你是使用容器的开发者或企业，不要等到攻击发生后才强化安全。今天就把 **gVisor** 落地，在应用的整个生命周期里保护它。去探索如何用更强的隔离与运行时安全来改进你的云原生架构。

### 还在等什么？

今天就开始探索 **gVisor** 以及其他容器安全技术吧！提升应用安全性，保护你的基础设施，在威胁日益密集的环境中确保业务连续性。

---

## 总结

- **威胁模型的起点是共享内核**：容器隔离由内核自身实现，因此内核漏洞或配置不当（如特权容器）会直接瓦解隔离，这是加沙箱的唯一理由。
- **gVisor 不是虚拟机**：它用用户态内核接管 syscall，换来更小的宿主内核暴露面，代价是 syscall 兼容性与部分性能；对 syscall 用得刁钻的应用（重度依赖 ioctl、特殊文件系统语义）要先做兼容性验证。
- **Kata Containers 是另一条轴**：它走轻量 VM 路线，隔离更彻底、兼容性更好，但启动与内存开销高于 gVisor；Firecracker 则是这条轴上的 microVM hypervisor，适合大规模函数计算场景。
- **落地成本低不等于零成本**：`RuntimeClass` 让你可以只给不可信工作负载打上 `gvisor` 标签，其余 Pod 继续跑 runc，按需分层的做法比全网切换更现实。
- **常见坑**：节点上必须装好 runsc 并注册 RuntimeClass，否则 Pod 会卡在调度或启动阶段；另外 gVisor 对部分内核特性不支持，不要默认「换个 runtime 就行」。
- 一句话概括：gVisor 用一层用户态内核买来更小的攻击面，适合多租户、跑不可信代码这类「隔离比性能更重要」的场景。
