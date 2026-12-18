# Kubernetes v1.26：追溯生效的默认 StorageClass

> 原文标题：Kubernetes v1.26: Retroactive Default StorageClass
> 原文链接：https://kubernetes.io/blog/2023/01/05/retroactive-default-storage-class/
> 发布日期：2023-01-05
> 原文作者：Roman Bednář (Red Hat)

---

## 核心要点

- Kubernetes v1.26 把 `RetroactiveDefaultStorageClass` 提升到 **Beta**：PVC 创建时集群还没有默认 StorageClass，事后补上默认类也会被自动回填，PVC 不再永久卡在 `Pending`。
- 语义变化集中在 `null`：存在默认 StorageClass 时，`storageClassName: null` 表示「给我默认类」，而 `storageClassName: ""` 仍表示「给我一个 StorageClass 名同样为空的 PV」。
- 改动只有两处：PV controller 为 `storageClassName: null` 的未绑定 PVC 回填默认类；API server 的 PVC 准入允许把「未设置」改成真实类名。
- 新增 `retroactive_storageclass_total` 与 `retroactive_storageclass_errors_total` 两个指标，分别记录回填尝试次数与失败次数。
- 它消除两类真实故障：更换默认 StorageClass 的空窗期造出永远不绑定的 PVC；集群安装时「先建存储类还是先建依赖存储的工作负载」的排序难题。
- 该特性在 v1.25 是 Alpha（需显式开 feature gate），v1.26 转 Beta，默认开启。

## 导读

默认 StorageClass 的分配一直是「创建那一刻」的一次性动作：PVC 创建时没有默认类，它就再也不会被分配，供给与绑定都无从谈起。v1.25 引入的 Alpha 特性把这件事改成可追溯——只要 PVC 的 `storageClassName` 是 `null`，之后任何时刻出现默认 StorageClass，PV controller 都会把它补上。v1.26 把这个特性推进到 Beta，同时收紧了 `null` 与 `""` 的语义区分，让「要默认类」和「要一个没有类的 PV」不再混为一谈。对已经在用动态供给的团队，值得确认的是：升级之后，那些因为「当时没有默认类」而卡住的 PVC，会不会被悄悄救活。

---

Kubernetes v1.25 引入了一个 Alpha 特性，用来改变默认 StorageClass 分配到 PersistentVolumeClaim（PVC）的方式。开启该特性后，你不再需要「先创建默认 StorageClass、再创建 PVC」才能让 PVC 拿到类；而且，任何当时没有分配到 StorageClass 的 PVC，事后都可以被补上。这个特性在 Kubernetes v1.26 中晋级为 Beta。

想了解具体用法，可以读 Kubernetes 文档里的[追溯生效的默认 StorageClass 分配](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#retroactive-default-storageclass-assignment)；想了解 Kubernetes 项目为什么要做这个改动，就继续往下读。

## 为什么 StorageClass 的分配需要改进

用户可能已经熟悉一个类似特性：在 **新建** PVC 时为其分配默认 StorageClass。这件事目前由[准入控制器](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/#defaultstorageclass)负责。

但如果在 PVC 创建的那一刻，集群里根本没有定义默认 StorageClass 呢？用户最终会拿到一个永远不会被分配类的 PVC。结果是没有任何存储被供给，PVC 就此「卡住」。一般来说，有两类主要场景会导致 PVC 卡住，并在后面引发问题。我们逐个来看。

### 更换默认 StorageClass

启用这个 Alpha 特性后，管理员想更换默认 StorageClass 时有两种做法：

1. 先创建一个新的默认 StorageClass，再移除与 PVC 关联的旧默认类。这会导致短时间内存在两个默认类。此时如果用户创建了一个 `storageClassName` 设为 `null`（隐含「用默认 StorageClass」）的 PersistentVolumeClaim，最新的那个默认 StorageClass 会被选中并分配给它。
2. 先移除旧的默认类，再创建新的默认 StorageClass。这会导致短时间内没有默认类。随后如果用户创建了一个 `storageClassName` 设为 `null`（隐含「用默认 StorageClass」）的 PersistentVolumeClaim，这个 PVC 会永远停在 `Pending` 状态。用户只能删掉 PVC，等默认 StorageClass 就绪后再重建。

### 集群安装期间的资源顺序

如果某个集群安装工具需要创建依赖存储的资源，比如一个镜像仓库，那么把顺序排对就很困难。原因在于：任何需要存储的 Pod 都依赖默认 StorageClass 的存在，没有它这些 Pod 就创建失败。

## 改了什么

我们修改了 PersistentVolume（PV）controller，让它为任何 `storageClassName` 设为 `null` 且尚未绑定的 PersistentVolumeClaim 分配默认 StorageClass。同时，我们修改了 API server 内的 PersistentVolumeClaim 准入逻辑，允许把「未设置」的值改成真实的 StorageClass 名称。

### `storageClassName` 为 `null` 与 `storageClassName: ""`，有区别吗？

在这个特性引入之前，这两个值在行为上是等价的。任何 `storageClassName` 设为 `null` 或 `""` 的 PersistentVolumeClaim，都会绑定到 `storageClassName` 同样为 `null` 或 `""` 的既有 PersistentVolume 资源上。

启用这个新特性后，我们希望保留这一行为，同时又能更新 StorageClass 名称。在这些约束下，特性改变了 `null` 的语义。如果集群里存在默认 StorageClass，`null` 会被翻译成「给我一个默认类」，而 `""` 表示「给我一个 StorageClass 名称同样是 `""` 的 PersistentVolume」。在没有 StorageClass 的情况下，行为保持不变。

总结一下：我们改变了 `null` 的语义，它的行为取决于集群里是否存在默认 StorageClass 的定义。

下面的表格完整列出了这些情况，用来更清楚地说明 PVC 什么时候会绑定、什么时候它的 StorageClass 会被更新。

启用追溯默认 StorageClass 后的 PVC 绑定行为：

| 集群状态 | PV 的 storageClassName | PVC `storageClassName = ""` | PVC `storageClassName = null` |
| --- | --- | --- | --- |
| 无默认类 | PV `storageClassName = ""` | 绑定 | 绑定 |
| 无默认类 | PV 未设置 `storageClassName` | 绑定 | 绑定 |
| 有默认类 | PV `storageClassName = ""` | 绑定 | 类被更新 |
| 有默认类 | PV 未设置 `storageClassName` | 绑定 | 类被更新 |

> 💡 **译注**：为什么非要改动 `null` 的语义？因为在旧逻辑下，PV controller 看到 `null` 只能理解成「这个 PVC 想要一个同样没写类的 PV」，它没有理由、也没有能力把它改写成某个具体的类名。要支持事后回填，就必须给 `null` 一个「可被解析成默认类」的含义；而 `""` 保留为「显式地不要类」，这样依赖 `""` 精确匹配的用户行为不会被意外改写。换句话说，这次改动是在「保持向后兼容」和「让未绑定 PVC 可修复」之间，选了只动 `null` 这条最小切口。

## 如何使用

如果你想在该特性还是 Alpha 时试用，需要在 kube-controller-manager 和 kube-apiserver 中开启对应的 feature gate，使用 `--feature-gates` 命令行参数：

```
--feature-gates="...,RetroactiveDefaultStorageClass=true"
```

### 试一试

如果你想亲眼看看这个特性生效、并确认它在自己的集群里工作正常，可以这样做：

1. 定义一个基础的 PersistentVolumeClaim：

   ```
   apiVersion: v1
   kind: PersistentVolumeClaim
   metadata:
     name: pvc-1
   spec:
     accessModes:
     - ReadWriteOnce
     resources:
       requests:
         storage: 1Gi
   ```

2. 在没有默认 StorageClass 的情况下创建这个 PersistentVolumeClaim。该 PVC 不会被供给或绑定（除非集群里已经存在合适且可用的 PV），并会停留在 `Pending` 状态。

   ```
   kubectl get pvc
   ```

   输出类似这样：

   ```
   NAME      STATUS    VOLUME   CAPACITY   ACCESS MODES   STORAGECLASS   AGE
   pvc-1     Pending
   ```

3. 把某个 StorageClass 配置为默认。

   ```
   kubectl patch sc -p '{"metadata":{"annotations":{"storageclass.kubernetes.io/is-default-class":"true"}}}'
   ```

   输出类似这样：

   ```
   storageclass.storage.k8s.io/my-storageclass patched
   ```

4. 确认 PersistentVolumeClaim 现在已被正确供给，并且被追溯更新为新的默认 StorageClass。

   ```
   kubectl get pvc
   ```

   输出类似这样：

   ```
   NAME      STATUS   VOLUME                                     CAPACITY   ACCESS MODES   STORAGECLASS      AGE
   pvc-1     Bound    pvc-06a964ca-f997-4780-8627-b5c3bf5a87d8   1Gi        RWO            my-storageclass   87m
   ```

下图概括了上面这四步背后的补偿链路：

![PVC 以 storageClassName: null 创建后停在 Pending；一旦默认 StorageClass 出现，PV controller 回填类名，PV 供给与绑定随即完成。](/images/posts/kubernetes/487-retroactive-default-storage-class/01-retroactive-flow.svg)

### 新增指标

为了帮你确认特性是否按预期工作，我们还引入了一个新指标 `retroactive_storageclass_total`，用来显示 PV controller 尝试更新 PersistentVolumeClaim 的次数；以及 `retroactive_storageclass_errors_total`，用来显示其中失败了多少次。

## 参与进来

我们一直欢迎新的贡献者。如果你想参与，可以加入我们的 [Kubernetes Storage Special-Interest-Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。

如果你想分享反馈，可以在我们的[公开 Slack 频道](https://app.slack.com/client/T09NY5SBT/C09QZFCE5)里提出。

特别感谢所有提供了细致评审、分享了宝贵见解并帮助实现这个特性的贡献者（按字母顺序）：

- Deep Debroy ([ddebroy](https://github.com/ddebroy))
- Divya Mohan ([divya-mohan0209](https://github.com/divya-mohan0209))
- Jan Šafránek ([jsafrane](https://github.com/jsafrane/))
- Joe Betz ([jpbetz](https://github.com/jpbetz))
- Jordan Liggitt ([liggitt](https://github.com/liggitt))
- Michelle Au ([msau42](https://github.com/msau42))
- Seokho Son ([seokho-son](https://github.com/seokho-son))
- Shannon Kularathna ([shannonxtreme](https://github.com/shannonxtreme))
- Tim Bannister ([sftim](https://github.com/sftim))
- Tim Hockin ([thockin](https://github.com/thockin))
- Wojciech Tyczynski ([wojtek-t](https://github.com/wojtek-t))
- Xing Yang ([xing-yang](https://github.com/xing-yang))

---

## 总结

- **它解决的是时序问题，不是功能缺失**：默认 StorageClass 的分配从「创建那一刻」变成「只要还没绑定就还有机会」，把「时钟对不上」这类故障从永久性降级为可自愈。
- **`null` 与 `""` 从此不再等价**：有默认类时 `null` = 要默认类，`""` = 要一个没有类的 PV。升级前请检查清单里有没有依赖旧等价行为的写法。
- **改动点很小、可观测性补齐**：只有 PV controller 回填与 API server 准入两处逻辑，配合 `retroactive_storageclass_total` / `retroactive_storageclass_errors_total` 两个指标即可判断是否真的在工作。
- **安装工具的排序难题被消解**：镜像仓库之类依赖存储的组件不必再死等默认 StorageClass 先就位，安装流程可以先铺资源、后补默认类。
- **Beta 不等于可以无视**：特性依然后续可能微调，跨大版本升级时仍应回归验证 PVC 的绑定结果与 `STORAGECLASS` 列是否符合预期。
