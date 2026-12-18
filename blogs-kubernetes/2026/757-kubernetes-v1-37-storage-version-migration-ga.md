# Kubernetes v1.37：Storage Version Migration 默认启用

> 原文标题：Kubernetes v1.37: Storage Version Migration Enabled by Default
> 原文链接：https://kubernetes.io/blog/2026/08/31/kubernetes-v1-37-storage-version-migration-ga/
> 发布日期：2026-08-31
> 原文作者：Michael Aspinwall（Google）

---

## 核心要点

- *storage version migration*（SVM）在 v1.37 达 GA，内置的 `StorageVersionMigration` API（`storagemigration.k8s.io/v1`）与控制面控制器完全稳定，**在所有 v1.37 集群上默认启用**。
- 迁移的触发方式就是创建一个声明式对象，指向要迁移的 `group/resource`，不再需要 `kubectl get` + `kubectl replace` 脚本或 out-of-tree 的 `kube-storage-version-migrator`。
- 迁移状态由 `Succeeded` 条件表达；成功后 CRD 的 `.status.storedVersions` 应只剩首选版本，若没更新说明迁移期间 CRD 被改过，**必须重跑**才能安全废弃旧版本。
- 除 CRD 版本废弃外，另一个典型场景是**静态加密与密钥轮换**：存量对象在未被重写前一直是明文（或用旧密钥加密）。
- 因为 SVM 就是普通声明式 API，可以和 CRD 更新放在同一个 manifest 里一起 apply，把「升级 + 迁移」做成一次原子操作。

## 导读

升级 CRD、废弃 `v1alpha1`、轮换加密密钥——这三件事都卡在同一个前提上：存量的对象得先被重写成新格式，否则删掉旧版本就等于把数据锁死。过去这要靠手写脚本或额外部署一个 out-of-tree 组件来逐条重写，既慢又难监控。v1.37 把这件事收进控制面：写一个 `StorageVersionMigration` 对象，内置控制器负责把所有存量对象迁到该 API 的默认 storage version。这篇文章讲清 SVM 解决什么问题、怎么用，以及迁移「成功」之后还要检查什么。

---

我很高兴地宣布，*storage version migration*（SVM）在 Kubernetes v1.37 中已正式可用（GA）！

经过多个版本的开发与测试，内置的 `StorageVersionMigration` API（`storagemigration.k8s.io/v1`）与控制面控制器现在已完全稳定，并在所有 v1.37 Kubernetes 集群上默认启用。

## 陈旧 storage version 带来的问题

在 Kubernetes 中，存储在 etcd 里的 API 资源是用某个特定的 *storage version*（schema 表示）写下去的。Kubernetes 与对象存储交互的方式，从根本上要求对资源做一次 **mutation（重写）**，才能确保所有资源最终都使用最新的 storage version。这就使得「想改变某个资源的 storage version」变成一个麻烦事。

一个典型场景是：你升级某个 CRD，打算弃用较老的 API 版本（例如 `v1alpha1`），只保留较新的版本（剩下 `v1beta1` 和 `v1`）。如果在存储里仍有对象以旧的 alpha 版本序列化着，那么此时移除老版本就会出问题。

为了避免这类问题，你会把 `v1` 指定为新的 storage version；但光这样还不够。虽然新的写入会以 `v1` 存储，但任何已存在的资源可能仍然以 `v1alpha1` 或 `v1beta1` 的形式留在存储里。在存储中的每一个资源都被重写、不再以 alpha 版本序列化和存储之前，你不能安全地把 `v1alpha1` 从 CRD 的 `.status.storedVersions` 里删掉，也不能撤掉它的 serving 支持。

另一个相关场景是*静态加密*（encryption at rest）以及与之配套的*密钥轮换*。当你配置静态加密或轮换加密密钥时，存储中的存量资源在被通过 Kubernetes API server 主动重写之前，会一直保持**未加密**（或用旧密钥加密）的状态。

历史上，集群管理员和 CRD 作者只能依赖手写的 `kubectl get` / `kubectl replace` 脚本，或者部署 out-of-tree 的 `kube-storage-version-migrator` 组件来强制重写。这些做法往往繁琐、易错，而且难以监控。

> 💡 **译注**：为什么「重写一次」就能解决问题？因为 storage version 是**写入路径**决定的，不是读取路径。kube-apiserver 读到一个以 `v1alpha1` 存储的对象时，会先把它解码成内部类型，再按客户端请求的版本序列化返回——所以读出来看着一切正常，但 etcd 里的字节始终是旧的。只有把这个对象重新 PUT 一遍，写入路径才会用当前 storage version 重新编码落盘。SVM 做的正是这件事：遍历、读出、写回。同理，静态加密的生效点也在写入路径，所以老对象不重写就永远是明文。

## Storage version migration 如何工作

发起一次 storage version migration 非常简单，只需创建一个声明式的 `StorageVersionMigration` 对象。Kubernetes 控制面中内置的 `StorageVersionMigrator` 控制器会 watch 这类对象，并自动把存量资源迁移到该 API 的默认 storage version。

下图是整条执行链：从声明式对象到 etcd 中的最终编码。

![Storage Version Migration 的执行链：Migrator 控制器 watch StorageVersionMigration 对象，通过 API server 把存量对象按目标版本读出再写回，最终在 etcd 中以新的 storage version 落盘。](/images/posts/kubernetes/757-kubernetes-v1-37-storage-version-migration-ga/01-svm-flow.svg)

### 示例：迁移一个自定义资源 API

假设你已经把某个 CustomResourceDefinition（`crontabs.example.com`）更新为使用 `v1` 作为 storage version。要把所有已存储的资源从旧版本迁移走，请创建一个 `StorageVersionMigration`：

```
apiVersion: storagemigration.k8s.io/v1
kind: StorageVersionMigration
metadata:
  name: crontabs-migration
spec:
  resource:
    group: example.com
    resource: crontabs
```

用 `kubectl` 应用这份 manifest：

```
kubectl apply -f crontabs-migration.yaml
```

## 监控与验证迁移

`StorageVersionMigrator` 控制器会在迁移过程中更新 `StorageVersionMigration` 对象的 `status`。你可以用 `kubectl` 查看迁移状态：

```
kubectl get storageversionmigration.storagemigration.k8s.io/crontabs-migration -o yaml
```

一次成功的迁移会报告值为 True 的 `Succeeded` 条件：

```
status:
  conditions:
    - type: Running
      status: "False"
      lastUpdateTime: "2026-08-02T10:05:00Z"
      reason: StorageVersionMigrationInProgress
    - type: Succeeded
      status: "True"
      lastUpdateTime: "2026-08-02T10:05:00Z"
      reason: StorageVersionMigrationSucceeded
```

迁移成功之后，你就可以确信存储中该资源的所有实例都以当前 storage version 存储了。对 CRD 来说，还应把 CRD 的 `.status.storedVersions` 更新为只包含首选版本。如果迁移成功之后 `.status.storedVersions` 没有相应更新，那就意味着这个 CRD 在迁移期间被改过。这种情况下应当重试迁移，才能安全地废弃旧的 storage version。

## 把迁移写进 CRD manifest

由于 `StorageVersionMigration` 是标准的声明式 Kubernetes API，CRD 作者可以把迁移与 CRD 升级打包在一起，或者直接在升级时触发。例如，你可以把迁移和更新后的 CustomResourceDefinition 放在同一份 manifest 里：

```
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: crontabs.example.com
spec:
  group: example.com
  # Updated versions list where v1 has storage: true
  ...
---
apiVersion: storagemigration.k8s.io/v1
kind: StorageVersionMigration
metadata:
  name: crontabs-migration
spec:
  resource:
    group: example.com
    resource: crontabs
```

## 接下来

- 进一步了解 [Storage Versions](https://kubernetes.io/docs/concepts/overview/working-with-objects/storage-version/) 背后的概念。
- 阅读分步操作指南：[Migrate Kubernetes Objects Using Storage Version Migration](https://kubernetes.io/docs/tasks/manage-kubernetes-objects/storage-version-migration/)。

SIG API Machinery 非常希望在你在集群中采用内置 Storage Version Migration 的过程中听到反馈。欢迎在 Slack 的 [#sig-api-machinery](https://kubernetes.slack.com/messages/sig-api-machinery) 频道联系我们，或参与社区讨论！

---

## 总结

- **它替代的是脚本，不是流程**：以前要写 `kubectl get` + `kubectl replace` 循环或者部署 `kube-storage-version-migrator`，现在是一个声明式对象加一个内置控制器，进度可以在 `status.conditions` 里看到。
- **「Succeeded=True」不等于「可以删旧版本了」**：还要确认 CRD 的 `.status.storedVersions` 已经只含首选版本。如果迁移期间 CRD 被改过，这次迁移就没有覆盖到新增对象，必须重跑——这是最容易踩的坑。
- **加密场景常被忽略**：静态加密和密钥轮换的生效点在写入路径，老对象不重写就一直是明文或旧密钥加密。轮换密钥之后应该对相关资源跑一次 SVM，而不是假设「配了就生效」。
- **成本要预估**：迁移本质是全量读出再写回，大集合会带来持续的 etcd 写入压力和 API server 负载。对几万级对象的资源，安排在低峰期，并观察 etcd 的写入延迟与 DB 大小变化。
- **一句话**：v1.37 之后，「改 storage version」从一次运维工程变成了一个 YAML 文件。
