# Kubernetes v1.28：默认 StorageClass 追溯分配能力正式 GA

> 原文标题：Kubernetes v1.28: Retroactive Default StorageClass move to GA
> 原文链接：https://kubernetes.io/blog/2023/08/18/retroactive-default-storage-class-ga/
> 发布日期：2023-08-18
> 原文作者：Roman Bednář (Red Hat)

---

## 核心要点

- 「追溯性默认 StorageClass 分配」在 v1.25 以 Alpha 引入、v1.26 进入 Beta，v1.28 正式 GA，无需再开启特性门控。
- GA 后创建 PVC 不必先建好默认 StorageClass：未设置 `storageClassName` 的 PVC 会在事后被自动补上默认类，不再卡在未绑定状态。
- 机制分两半：PV controller 负责给未绑定的 PVC 回填默认类，API server 的 PVC 准入校验放行「从未设置变为具体类名」这种修改。
- 该特性只对**未显式指定** `storageClassName` 的 PVC 生效；显式写了非默认类的 PVC 不受影响。
- v1.28 起只要集群版本达标即可用，没有额外开关，也没有从 Beta 到 GA 的配置变更。

## 导读

存储类最常见的踩坑方式，是「先有 PVC 还是先有默认 StorageClass」这个顺序问题：在 v1.25 之前，如果默认类还没建就先提交了不含 `storageClassName` 的 PVC，这个 PVC 会永远停留在未绑定状态，只能删掉重建。追溯分配把这件事的责任从用户挪到了控制面——PV controller 会回头检查未绑定的 PVC，给它补上当前存在的默认类。这篇文章篇幅很短，讲清了三件事：改了什么、准入校验为什么要一起改、以及 GA 之后使用者需要做什么（答案是：什么都不用做，升级到 v1.28 即可）。

---

Kubernetes SIG Storage 团队宣布，作为 Kubernetes v1.25 中以 Alpha 引入的「追溯性默认 StorageClass 分配」（Retroactive Default StorageClass Assignment）特性，现已晋级为 GA，正式成为 Kubernetes v1.28 版本的一部分。这项增强显著改进了默认 [StorageClass](https://kubernetes.io/docs/concepts/storage/storage-classes/) 分配给 PersistentVolumeClaim（PVC）的方式。

启用该特性后，你不再需要先创建默认 StorageClass、再创建 PVC 才能完成类分配。相反，任何没有指定 StorageClass 的 PVC，现在都会被追溯性地更新，从而带上默认 StorageClass。这一增强确保 PVC 不再陷入未绑定状态，即便在创建 PVC 时还没有定义默认 StorageClass，存储供给也能顺畅完成。

![GA 之后，默认类可以由控制面事后补写：PVC 先创建、默认 StorageClass 后出现，也能正常走到绑定，不再需要删掉 PVC 重建。](/images/posts/kubernetes/527-retroactive-default-storage-class-ga/01-before-after.svg)

## 改变了什么？

PersistentVolume（PV）控制器已被修改，会自动为任何 `storageClassName` 未设置、且处于未绑定状态的 PersistentVolumeClaim 分配默认 StorageClass。此外，API server 内部的 PersistentVolumeClaim 准入校验机制也做了调整，允许把该字段的值从「未设置」改为一个实际的 StorageClass 名称。

> 💡 **译注**：这两处改动必须成对出现才有意义。PV controller 回填的是一个已存在的对象字段，而 PVC 的 `storageClassName` 在早期设计里被当作近似不可变的字段——准入校验会拒绝把值从空改成非空。如果只改控制器而不放开校验，回填的更新请求会在 API server 这一层直接被拒，特性等于没开。

## 如何使用？

由于该特性已晋级为 GA，不再需要启用任何特性门控。只需确认你运行的 Kubernetes 版本是 v1.28 或更高，该特性即可直接使用。

更多细节，请阅读 Kubernetes 文档中的[默认 StorageClass 分配](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#retroactive-default-storageclass-assignment)一节。你也可以阅读此前宣布 Beta 晋级的[博客文章](https://kubernetes.io/blog/2023/01/05/retroactive-default-storage-class/)。

如需提供反馈，欢迎加入 [Kubernetes 存储特别兴趣小组](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG），或在我们的[公开 Slack 频道](https://app.slack.com/client/T09NY5SBT/C09QZFCE5)参与讨论。

---

## 总结

- **一句话**：v1.28 之后，「默认 StorageClass 存在得太晚」不再是 PVC 卡在未绑定的理由。
- **触发条件**：只有 `storageClassName` 留空（未设置）的 PVC 会被回填；显式写了某个类名的 PVC 不会被改写。
- **两处改动缺一不可**：PV controller 负责回填，API server 的准入校验负责放行这次字段变更。
- **升级动作**：零。特性门控在 GA 后移除，v1.28 及以上版本默认生效。
- **仍然存在的边界**：如果没有创建任何被标记为默认的 StorageClass，回填就无从发生，PVC 依旧会等待绑定的 PV。
