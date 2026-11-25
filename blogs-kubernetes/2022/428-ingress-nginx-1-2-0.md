# Ingress-NGINX v1.2.0：把安全基线抬高

> 原文标题：Increasing the security bar in Ingress-NGINX v1.2.0
> 原文链接：https://kubernetes.io/blog/2022/04/28/ingress-nginx-1-2-0/
> 发布日期：2022-04-28
> 原文作者：Ricardo Katz (VMware), James Strong (Chainguard)

---

## 核心要点

- Ingress 是集群里最常被攻击的组件之一：它对外暴露 HTTP 反向代理，同时又有读取 TLS 证书 Secret 的权限，一旦 `nginx.conf` 生成过程缺少净化，就等于把整个容器文件系统摆在公网面前。
- v1.2.0 给出的不是"根治"而是"降风险"：把 NGINX 进程 `chroot()` 进一个极简文件系统，让 `alias /;` 这类配置最多只能列出一个只剩 `bin`、`dev`、`etc`、`lib`、`opt`、`proc`、`run`、`tmp`、`usr`、`var` 的空壳目录树。
- chroot 是**可选开启**的：镜像 tag 加 `-chroot` 后缀（如 `controller-chroot:v1.2.0`），Pod 模板里在 `NET_BIND_SERVICE` 之外追加 `SYS_CHROOT` capability，Helm 用户只需设 `controller.image.chroot: true`。
- 第二个改动是**默认开启、可关闭**的 *deep inspector*：在 reconcile 过程中以及 validating admission webhook 里，检查 Ingress 对象的所有字段是否包含危险指令或正则。
- deep inspector 目前只覆盖 Ingress 字段本体，注解（annotation）的校验还是走原有路径，项目计划在后续版本把两者合并进 deep inspection。
- 代价是 CPU：要匹配对象里的所有字符串，因此提供 `--deep-inspect=false` 开关；项目的终点是把控制面与数据面拆成两个进程，从而顺带支持 Gateway API。

## 导读

这篇文章讲的不是某个新功能，而是一个被安全评估逼出来的架构妥协：Ingress-NGINX 把 NGINX 和 controller 塞在同一个容器里，两者共享文件系统与 ServiceAccount token，于是"配置文件没净化干净"直接升级成了"文件系统可被读取"。作者先说明为什么短期只能选 `chroot()` 而不是拆进程，再给出开启方式与真实的风险对比表，最后介绍默认开启的 deep inspector 及其 CPU 代价。读完你会知道这个版本要不要动、要动哪两处，以及 `SYS_CHROOT` 为什么可能得先问集群管理员。

---

[Ingress](/docs/concepts/services-networking/ingress/) 可能是 Kubernetes 中最容易被攻击者瞄准的组件之一。一个 Ingress 通常定义了一个暴露到互联网的 HTTP 反向代理，其中承载着多个网站，并且对 Kubernetes API 拥有某种特权访问（例如读取与 TLS 证书及其私钥相关的 Secret）。

尽管它是你架构中的风险组件，它仍然是正确暴露服务最流行的方式。

Ingress-NGINX 参与过的安全评估发现了一个大问题：在把配置转换成 `nginx.conf` 文件之前，我们并没有做完整的净化处理，这可能导致信息泄露风险。

我们理解这一风险以及修复它的真实必要性，但这件事并不容易做，所以在当前的 v1.2.0 版本中，我们换了一种思路来**降低（而不是消除！）**这一风险。

## 认识 Ingress NGINX v1.2.0 与 chroot 后的 NGINX 进程

主要挑战之一是：Ingress-NGINX 把 Web 代理服务器（NGINX）和 Ingress controller（那个能访问 Kubernetes API 并生成 `nginx.conf` 文件的组件）跑在一起。

于是 NGINX 对 controller 的文件系统拥有同样的访问权限（还有 Kubernetes service account token，以及容器里的其他配置）。拆分这两个组件是我们的最终目标，但项目需要快速响应，这就引出了使用 `chroot()` 的想法。

先看看这次改动之前，一个 Ingress-NGINX 容器长什么样：

{{< figure src="/images/posts/kubernetes/428-ingress-nginx-1-2-0/01-before-chroot.svg"
    caption="改动前：NGINX 与 controller 是同一个容器里的两个进程，共享同一份文件系统、同一个 ServiceAccount token，以及同一份写入的 nginx.conf。" >}}

如你所见，提供 HTTP 代理服务的正是那个（不是 Pod，是容器！）同时监听 Ingress 对象、并写入容器卷的容器。

现在，认识一下新的架构：

{{< figure src="/images/posts/kubernetes/428-ingress-nginx-1-2-0/02-after-chroot.svg"
    caption="改动后：controller 容器在启动 NGINX 时调用 chroot()，把 NGINX 关进一个只含运行所需文件的新根目录，NGINX 再也看不到 controller 的 token 与二进制。" >}}

这一切意味着什么？简单总结就是：我们把 NGINX 服务隔离成了 controller 容器内部的一个"容器"。

严格来说并不完全准确，但要想理解这里到底做了什么，最好先理解 Linux 容器（以及内核 namespace 等底层机制）是怎么工作的。你可以在 Kubernetes 术语表里读到关于 cgroups 的内容：[`cgroup`](/docs/reference/glossary/?fundamental=true#term-cgroup)，也可以在 NGINX 项目的文章 [What Are Namespaces and cgroups, and How Do They Work?](https://www.nginx.com/blog/what-are-namespaces-cgroups-how-do-they-work/) 中进一步了解 cgroups 如何与 namespace 交互。（阅读时请记住，Linux 内核 namespace 与 [Kubernetes namespace](/docs/concepts/overview/working-with-objects/namespaces/) 是两回事。）

## 少废话，要用这套新做法我需要做什么？

虽然这提升了安全性，但我们在本版本中把该特性做成了**可选开启（opt-in）**，以便你有时间为自己的环境做正确调整。这项新特性只在 Ingress-NGINX controller v1.2.0 及之后的版本中可用。

要在部署中启用这项特性，需要做两处改动：

- 在容器镜像名后追加 `-chroot` 后缀。例如：`gcr.io/k8s-staging-ingress-nginx/controller-chroot:v1.2.0`
- 在 Ingress controller 的 Pod 模板中，找到你添加 `NET_BIND_SERVICE` capability 的位置，并追加 `SYS_CHROOT` capability。编辑 manifest 之后，你会看到类似这样的片段：

```
capabilities:
  drop:
  - ALL
  add:
  - NET_BIND_SERVICE
  - SYS_CHROOT
```

如果你用官方 Helm chart 部署 controller，那么修改 `values.yaml` 里的以下设置：

```
controller:
  image:
    chroot: true
```

Ingress controller 通常是集群范围（cluster-wide）部署的（IngressClass API 是集群级资源）。如果你管理着 Ingress-NGINX controller，但并不是整个集群的运维者，那么在部署中启用 `SYS_CHROOT` capability 之**前**，先与集群管理员确认你是否有权使用它。

> 💡 **译注**：为什么非得额外加一个 capability？Linux 把 root 的特权拆成了一组 capability，`chroot(2)` 对应的正是 `CAP_SYS_CHROOT`；而官方 manifest 里写着 `drop: [ALL]`，即先把所有 capability 丢掉，再按需逐个加回。所以只加 `NET_BIND_SERVICE` 是不够的，进程会直接拿到 `EPERM`。至于"先问集群管理员"，是因为 capability 白名单往往是集群级策略：在 Pod Security Standards 的 `Baseline` 级别下 `SYS_CHROOT` 属于默认允许的集合，但到了 `Restricted` 级别，容器只允许回加 `NET_BIND_SERVICE`，这时候带 `SYS_CHROOT` 的 Pod 会被准入直接拒绝——镜像换好了、Pod 却起不来，是这类改动最常见的翻车方式。

## 好吧，但这到底是怎么提升 Ingress controller 的安全性的？

看看下面这段配置，想象一下它出于某种原因被加进了你的 `nginx.conf`：

```
location /randomthing/ {
      alias /;
      autoindex on;
}
```

如果你部署了这段配置，别人就可以访问 `http://website.example/randomthing`，从而拿到 Ingress controller 整个文件系统的目录列表（以及对它的访问能力）。

现在，你能看出下面两份列表里，chroot 与非 chroot 的 Nginx 有什么区别吗？

| 没有额外 `chroot()` | 有额外 `chroot()` |
| --- | --- |
| `bin` | `bin` |
| `dev` | `dev` |
| `etc` | `etc` |
| `home` |  |
| `lib` | `lib` |
| `media` |  |
| `mnt` |  |
| `opt` | `opt` |
| `proc` | `proc` |
| `root` |  |
| `run` | `run` |
| `sbin` |  |
| `srv` |  |
| `sys` |  |
| `tmp` | `tmp` |
| `usr` | `usr` |
| `var` | `var` |
| `dbg` |  |
| `nginx-ingress-controller` |  |
| `wait-shutdown` |  |

左边那份没有 chroot，所以 NGINX 拥有对文件系统的完整访问能力。右边那份做了 chroot，因此创建了一个只包含 NGINX 运行所需文件的新文件系统。

## 这个版本还有哪些安全改进？

我们知道新的 `chroot()` 机制只帮助解决了一部分风险，但即便如此，仍有人可以尝试注入命令去读取例如 `nginx.conf` 文件，并从中提取敏感信息。

因此，本版本还有另一项改动（这项是 **opt-out**，即默认开启、可关闭）：*deep inspector*。我们知道有些指令或正则可被用于攻击 NGINX，所以 deep inspector 会检查 Ingress 对象的所有字段（在其 reconcile 过程中，同时也通过[validating admission webhook](/docs/reference/access-authn-authz/admission-controllers/#validatingadmissionwebhook)），以确认是否有字段包含这些危险指令。

Ingress controller 已经在为注解（annotation）做这件事，我们的目标是在未来的版本中把这项已有的校验迁移到 deep inspection 内部执行。

你可以看看现有的规则：<https://github.com/kubernetes/ingress-nginx/blob/main/internal/ingress/inspector/rules.go>。

{{< figure src="/images/posts/kubernetes/428-ingress-nginx-1-2-0/03-deep-inspect.svg"
    caption="deep inspector 的两个入口：reconcile 时对已存储对象做一次扫描，admission webhook 在对象写进 etcd 之前拦住危险字段。" >}}

由于要对相关 Ingress 对象中的所有字符串做检查与匹配，这项新特性可能会多消耗一点 CPU。你可以用命令行参数 `--deep-inspect=false` 关闭它。

## 下一步是什么？

这还不是我们的最终目标。我们的最终目标是把控制面与数据面进程拆开。事实上，这样做还能帮助我们实现 [Gateway](https://gateway-api.sigs.k8s.io/) API——因为只要我们"知道"该向数据面提供什么，就可以换一个不同的 controller（这里我们需要帮助！！）

Kubernetes 里已有一些其他项目采用了这种做法（例如 [KPNG](https://github.com/kubernetes-sigs/kpng)，它是 `kube-proxy` 的拟议替代品），我们计划与它们对齐，为 Ingress-NGINX 带来同样的体验。

## 延伸阅读

如果你想看 chroot 在 Ingress NGINX 中是如何实现的，可以看看 <https://github.com/kubernetes/ingress-nginx/pull/8337>。
包含全部改动的 v1.2.0 版本见 <https://github.com/kubernetes/ingress-nginx/releases/tag/controller-v1.2.0>。

---

## 总结

- **这不是一次"修好了"的发布，而是一次"少暴露一点"的发布**：`chroot()` 让 `alias /;` 这类注入最多只能枚举一个空壳目录树，但它挡不住命令注入后读取 `nginx.conf` 本身——那部分要靠 deep inspector。
- **真正的根因是架构**：NGINX 与 controller 同容器共享文件系统和 token，只要还在一层里，任何配置生成侧的问题都会直接变成文件系统级问题。拆成两个进程（并走向 Gateway API）才是终点。
- **启用路径很具体**：换 `-chroot` 镜像 + 加 `SYS_CHROOT` capability，Helm 用户改一个布尔值。但在启用前务必确认准入策略（Pod Security 等）允许该 capability，否则 Pod 会创建失败。
- **deep inspector 默认开启，是性能与安全的显式取舍**：它要匹配 Ingress 对象里的所有字符串，对大规模、高频变更的集群会产生可观测的 CPU 开销，`--deep-inspect=false` 是逃生阀。
- **注解校验目前仍是两套逻辑**：现有的 annotation 校验与新的 deep inspection 并行存在，项目计划在后续版本把已有校验并入 deep inspection，合并之前两处的规则覆盖范围并不完全一致。
- 一句话概括：v1.2.0 用 `chroot()` 加 deep inspector 争取到了时间，但 Ingress-NGINX 的安全模型最终仍取决于控制面与数据面能否真正分离。
