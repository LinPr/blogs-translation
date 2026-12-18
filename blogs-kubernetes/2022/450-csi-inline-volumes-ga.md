# Kubernetes 1.25：CSI 内联卷转为 GA

> 原文标题：Kubernetes 1.25: CSI Inline Volumes have graduated to GA
> 原文链接：https://kubernetes.io/blog/2022/08/29/csi-inline-volumes-ga/
> 发布日期：2022-08-29
> 原文作者：Jonathan Dobson (Red Hat)

---

## 核心要点

- CSI 内联卷（CSI Inline Volumes）在 Kubernetes 1.15 作为 alpha 引入、1.16 进入 beta，1.25 正式 GA。
- 它与 `configMap`、`downwardAPI`、`secret` 这类临时卷同构，区别在于存储由第三方 CSI 驱动提供；卷定义在 Pod spec 内，随 Pod 创建而创建、随 Pod 销毁而销毁。
- 1.25 只修了两个 bug（`fsGroup` 支持、临时卷的卷重建），没有 API 变更，`CSIInlineVolume` 特性门控被锁定为 `True`。
- 使用前提是 `CSIDriver` 的 `spec.volumeLifecycleModes` 显式列出 `Ephemeral`。
- 安全影响在于：内联卷的 `volumeAttributes` 由 Pod 作者填写，而这类参数原本只应由 `StorageClass`（即管理员）控制；因此是否开放 `Ephemeral` 是一个授权决策，不是默认福利。
- 典型使用者是 Secrets Store CSI Driver（把外部密钥库的密钥挂进 Pod）与 Cert-Manager CSI Driver（自动挂载并轮换证书）。

## 导读

"临时卷"在 Kubernetes 里已经有一组标准答案：`configMap`、`downwardAPI`、`secret`，它们都由 kubelet 直接实现。CSI 内联卷补的是缺的那一格——让第三方 CSI 驱动也能提供跟着 Pod 生灭的临时存储。这篇文章是它的 GA 公告，篇幅不长，但把三件关键事说清了：它和既有临时卷的区别、什么时候**不该**用它（要持久化、要快照/克隆/扩容的场合都不行），以及一个容易被忽略的安全边界——`volumeAttributes` 的控制权从 `StorageClass` 转移到了 Pod 作者手里。

---

CSI 内联卷在 Kubernetes 1.15 作为 alpha 特性引入，自 1.16 起进入 beta。我们很高兴地宣布，该特性已在 Kubernetes 1.25 转为正式可用（GA）状态。

CSI 内联卷与 `configMap`、`downwardAPI`、`secret` 等其他临时卷类型相似。重要的区别在于，存储由 CSI 驱动提供，这使得使用第三方厂商提供的临时存储成为可能。卷作为 Pod spec 的一部分定义，并遵循 Pod 的生命周期：也就是说，卷在 Pod 被调度时创建，在 Pod 被销毁时销毁。

下图是从 Pod spec 到最终挂载点的链路：

![内联卷没有独立的 PV 对象：kubelet 依据 Pod spec 里的 csi 声明直接调用驱动的 NodePublishVolume，把卷挂进容器。](/images/posts/kubernetes/450-csi-inline-volumes-ga/01-mount-path.svg)

## 1.25 有什么新变化？

1.25 中与该特性相关的是一些 bug 修复，同时随着转为 GA，[`CSIInlineVolume` 特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)已被锁定为 `True`。没有新的 API 变更，因此在 beta 期间使用该特性的用户除了这些 bug 修复之外，不会察觉到明显变化。

- [#89290 - CSI 内联卷应支持 fsGroup](https://github.com/kubernetes/kubernetes/issues/89290)
- [#79980 - CSI 卷重建对临时卷不生效](https://github.com/kubernetes/kubernetes/issues/79980)

## 什么时候使用这个特性

CSI 内联卷面向的是那些应当跟随 Pod 生命周期的简单本地卷。它们可以用于由 CSI 驱动向 Pod 提供密钥、配置数据或其他特殊用途的存储。

在以下情况下，CSI 驱动不适合以这种方式内联使用：

- 卷需要比 Pod 的生命周期存在得更久
- 需要卷快照、克隆或卷扩容
- CSI 驱动要求 `volumeAttributes` 应当只由管理员控制

> 💡 **译注**：最后一条是最容易出事的边界。常规做法里，`volumeAttributes` 写在 `StorageClass` 里，而 `StorageClass` 是集群级资源、通常只有管理员能创建；内联卷则把这份参数搬进了 Pod spec，等于把"传什么参数给驱动"的决定权交给了能创建 Pod 的人。一个驱动如果原本只暴露给管理员，它的 `volumeAttributes` 里可能包含后端地址、桶名、访问路径之类的信息，一旦允许内联使用，普通用户就能自己填。所以开放 `Ephemeral` 生命周期模式本身就是一个授权决定，而不是纯粹的启用便利。

![判据收敛为一条：卷的生死是否应当跟着 Pod 走。需要快照、克隆、扩容或长期保留的场景都不属于内联卷。](/images/posts/kubernetes/450-csi-inline-volumes-ga/02-when-to-use.svg)

## 如何使用这个特性

要使用该特性，`CSIDriver` 的 spec 必须显式把 `Ephemeral` 列为支持的 `volumeLifecycleModes` 之一。下面是来自 [Secrets Store CSI Driver](https://github.com/kubernetes-sigs/secrets-store-csi-driver) 的一个简单示例。

```
apiVersion: storage.k8s.io/v1
kind: CSIDriver
metadata:
  name: secrets-store.csi.k8s.io
spec:
  podInfoOnMount: true
  attachRequired: false
  volumeLifecycleModes:
  - Ephemeral
```

此后任何 Pod spec 都可以引用该 CSI 驱动来创建内联卷，如下例所示。

```
kind: Pod
apiVersion: v1
metadata:
  name: my-csi-app-inline
spec:
  containers:
    - name: my-frontend
      image: busybox
      volumeMounts:
      - name: secrets-store-inline
        mountPath: "/mnt/secrets-store"
        readOnly: true
      command: [ "sleep", "1000000" ]
  volumes:
    - name: secrets-store-inline
      csi:
        driver: secrets-store.csi.k8s.io
        readOnly: true
        volumeAttributes:
          secretProviderClass: "my-provider"
```

如果驱动支持某些卷参数，你也可以在 Pod 的 `spec` 中一并提供：

```
      csi:
        driver: block.csi.vendor.example
        volumeAttributes:
          foo: bar
```

## 使用案例

目前已有两个支持 `Ephemeral` 卷生命周期模式的 CSI 驱动：Secrets Store CSI Driver 与 Cert-Manager CSI Driver。

[Secrets Store CSI Driver](https://github.com/kubernetes-sigs/secrets-store-csi-driver) 允许用户把外部密钥库中的密钥以内联卷的形式挂载到 Pod 中。当密钥存放在外部托管服务或 Vault 实例中时，这很有用。

[Cert-Manager CSI Driver](https://github.com/cert-manager/csi-driver) 与 [cert-manager](https://cert-manager.io/) 配合工作，无缝地申请证书密钥对并挂载到 Pod 中。这让证书可以在应用 Pod 内自动续期与更新。

## 安全考量

对于哪些 CSI 驱动可以用于内联卷，需要特别斟酌。`volumeAttributes` 通常通过 `StorageClass` 控制，其中可能包含应当只由集群管理员掌控的参数。允许某个 CSI 驱动用于内联临时卷，意味着任何有权限创建 Pod 的用户，都可以通过 Pod spec 向该驱动提供 `volumeAttributes`。

集群管理员可以选择在 CSIDriver spec 中省略（或移除）`Ephemeral`，以阻止该驱动被用作内联临时卷；也可以使用[准入 webhook](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/) 来限制该驱动的使用方式。

## 参考资料

关于该特性的更多信息，参见：

- [Kubernetes 文档](https://kubernetes.io/docs/concepts/storage/ephemeral-volumes/#csi-ephemeral-volumes)
- [CSI 文档](https://kubernetes-csi.github.io/docs/ephemeral-local-volumes.html)
- [KEP-596](https://github.com/kubernetes/enhancements/blob/master/keps/sig-storage/596-csi-inline-volumes/README.md)
- [CSI 内联卷的 Beta 公告博客](https://kubernetes.io/blog/2020/01/21/csi-ephemeral-inline-volumes/)

---

## 总结

- **它是"临时卷"家族里由第三方驱动提供的那一格**：用法与 `secret` 卷几乎一样，但数据来源和实现都交给了 CSI 驱动，因此可以接 Vault、外部密钥库、证书签发器等外部系统。
- **没有 PV、没有 PVC**：内联卷直接在 Pod spec 内声明，省掉了"先建卷再绑定"的两步，也正因如此它无法持久化——Pod 没了卷就没了。
- **GA 的实际含义是门控锁定**：`CSIInlineVolume` 被锁为 `True`，没有新 API，1.25 的实体改动只有 `fsGroup` 支持与临时卷重建这两个 bug 修复。
- **启用是双向判断**：驱动作者要在 `CSIDriver.spec.volumeLifecycleModes` 里列出 `Ephemeral`，集群管理员则要判断这个驱动是否适合让普通用户自带参数调用；不适合就删掉 `Ephemeral`，或用准入 webhook 限制定。
- **能力边界要提前想清**：需要快照、克隆、扩容或跨 Pod 生命周期的场景，请继续用 PVC；内联卷不是"轻量版 PVC"，而是另一类生命周期语义。
- 一句话：内联卷解决的是"把外部系统的东西临时塞进 Pod"，代价是把一部分存储参数的控制权从管理员交给了 Pod 作者。
