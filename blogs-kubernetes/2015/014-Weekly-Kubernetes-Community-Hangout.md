# Kubernetes 社区周会纪要 —— 2015 年 5 月 1 日

> 原文标题：Weekly Kubernetes Community Hangout Notes - May 1 2015
> 原文链接：https://kubernetes.io/blog/2015/05/Weekly-Kubernetes-Community-Hangout/
> 发布日期：2015-05-00

---

## 核心要点

- 滚动更新被当成「RC 与 Pod 这个组合为什么好用」的样板：新 controller 直接继承旧 controller 的名字，从外部看就是一次纯粹的更新，中途取消还能从断点续做。
- Rocket 与 Docker 的两大差异被概括为 daemonless 与 pod-centric；Rocket 原生支持 AppContainer 格式，同时也能跑 Docker 镜像，两种容器可共存于同一个 Pod。
- 新增 API 对象 `ServiceAccount`（命名空间级），controller 保证每个 namespace 至少有一个 `default` 账号。
- 新增 Secret 类型 `ServiceAccountToken`，controller 保证至少有一个默认 token；token 被挂载到容器内 `/var/run/secrets/kubernetes.io/…`。
- 这解决了「容器里拿不到访问 API server 的 token」这个长期痛点：凭据从镜像构建流程转移到 API 对象，为后来的 RBAC 与凭据轮换留出位置。
- kubelet 已可运行在容器中，并成功启动了一个挂载 secret 的 Pod。

## 导读

2015 年 5 月 1 日的这场周会有四个演示，但真正改变后续架构的是第三个：ServiceAccount 与 Secret 的引入。在此之前，容器要访问 API server 只能把 token 和证书烤进镜像，或者用更高的权限从宿主机读文件；有了 `ServiceAccount` 这个命名空间级对象与 `ServiceAccountToken` 这个 Secret 类型，凭据第一次变成了可声明、可轮换、可审计的 API 资源。同一场会里还有滚动更新的「继承名字」技巧、Rocket 的 pod-centric 设计，以及 kubelet 容器化——它们分别对应发布、运行时与自举三条线。

---

2015 年 5 月 11 日，星期一

社区每周都会通过 Google Hangouts 线上聚会。我们希望任何感兴趣的人都能了解这个论坛上讨论了什么。

- 简单的滚动更新 —— Brendan

  - 滚动更新是「为什么 RC 和 Pod 这个组合好」的一个绝佳例子。
  - ……停顿……（Brendan 需要 Kelsey 提供演示救场技巧）
  - 滚动更新具备恢复能力：取消更新再重新开始，更新会从停止的地方继续。
  - 新 controller 会继承旧 controller 的名字，所以从外部看就是一次纯粹的更新。
  - 也可以在更新过程中给版本命名（不会在最后做重命名）。
- Rocket 演示 —— CoreOS 的同事

  - Rocket 与 Docker 的两大差异：Rocket 是 daemonless（无守护进程）且 pod-centric（以 Pod 为中心）的。
  - Rocket 原生使用 AppContainer 格式，但也支持 Docker 镜像格式。
  - 可以在同一个 Pod 里同时运行 AppContainer 和 Docker 容器。
  - 相关改动接近合入。
- 演示把 service account 和 secret 加进 Pod —— Jordan

  - 问题：想拿到访问 API 的 token 很难。
  - 新 API 对象：`ServiceAccount`
  - `ServiceAccount` 是命名空间级的，controller 会确保一个 namespace 里至少存在 1 个 default service account。
  - 有类型的 secret：`ServiceAccountToken`，controller 确保至少存在 1 个 default token。
  - 演示
  - ```
    * 可以用 ServiceAccountToken 创建新的 service account。Controller 会为它创建 token。
    ```
  - 可以创建一个带 service account 的 Pod，Pod 里的 service account secret 会被挂载到 `/var/run/secrets/kubernetes.io/…`
- kubelet 跑在容器里 —— Paul

  - kubelet 成功运行了一个带挂载 secret 的 Pod。

> 💡 **译注**：为什么一定要把 token 做成 Secret 而不是环境变量？环境变量在容器创建时就被固化，进程崩溃重启、或被 `kubectl exec` 进去读到的都是同一份拷贝，既无法轮换也无法限制读取权限；而挂载成文件后，kubelet 可以在 token 更新时替换投影内容（后来演化为 projected volume 与 bound service account token），并且文件权限、挂载范围都由 kubelet 统一控制。更关键的是，「凭据是 API 对象」意味着它天然可被 RBAC 约束、可被审计——这正是 `ServiceAccount` 从「一个 token 容器」变成「工作负载身份」的起点。

下图示意从 API 对象到容器挂载点的注入路径：

![ServiceAccount 提供身份、ServiceAccountToken 提供凭据，kubelet 负责把 token 以文件形式挂进容器，应用因此无需在镜像里内置任何密钥。](/images/posts/kubernetes/014-Weekly-Kubernetes-Community-Hangout/01-serviceaccount-token.svg)

- [←上一篇](https://kubernetes.io/blog/2015/05/kubernetes-release-0160/)
- [下一篇→](https://kubernetes.io/blog/2015/05/resource-usage-monitoring-kubernetes/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

- **「继承名字」是滚动更新的关键技巧**。新 RC 沿用旧 RC 的名字，外部观察者只看到 Pod 在替换、副本数在变化，而不需要理解「两个 RC 交接」的中间态；配合「取消后从断点续做」，发布过程变成可中断、可恢复的。
- **ServiceAccount 的引入把凭据从构建期挪到了运行时**。此前 token 要么烤进镜像（泄露即永久泄露），要么靠特权读宿主机文件（权限过大）；现在它是命名空间里的一个对象，与 Pod 的绑定关系写在 `spec.serviceAccountName` 里。
- **默认账号与默认 token 的「至少一个」保证**降低上手成本，但也埋下了隐患：默认账号自动挂载意味着每个 Pod 天生带着访问 API server 的凭据，这在后来的安全基线里被要求显式关闭（`automountServiceAccountToken: false`）。
- **Rocket 的 pod-centric 设计值得对照理解**：Docker 以单容器为中心、由外部工具拼 Pod，Rocket 直接把 Pod 作为原生单位。这场演示里「两种容器格式共存于一个 Pod」的能力，说明运行时抽象层（后来的 CRI）必须允许 Pod 内混合不同运行时。
- 边界提醒：此时的 `ServiceAccount` 还没有与 RBAC 结合，也没有 token 过期与自动轮换，它解决的是「有没有凭据」，而不是「凭据该有多大权限、能用多久」。

一句话概括：这一场把「工作负载如何证明自己是谁」从镜像里的硬编码，变成了集群里的一个可管理对象。
