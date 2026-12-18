# Kubernetes 1.22：Volume Populator 的全新设计

> 原文标题：Kubernetes 1.22: A New Design for Volume Populators
> 原文链接：https://kubernetes.io/blog/2021/08/30/volume-populators-redesigned/
> 发布日期：2021-08-30

---

## 核心要点

- Kubernetes v1.22 引入了新的 `dataSourceRef` 字段，用来替代 v1.18 中被直接扩展的 `dataSource` 字段，从而修掉了破坏向后兼容性的问题。
- 两者差异集中在创建时刻：`dataSource` 只认 PVC 与 VolumeSnapshot，其余值被静默忽略；`dataSourceRef` 允许大多数对象类型，对不允许的核心对象（非 PVC）则直接返回校验错误。
- 两个字段在 API server 中始终保持内容一致，且都不可变；等这次 API 改动毕业为 stable 后，`dataSource` 会被弃用。
- populator 的机制是「CSI 先造空卷、populator 再灌数据」：控制器创建一个与原 PVC 同 size / volumeMode / storageClass / topology 的临时 PVC，起 worker Pod 写数据，最后把 PV 改绑到原 PVC。
- 由于 PVC 在数据灌满之前不会绑定 PV，整个应用 manifest（Pod + PVC）可以一次性提交，Pod 会一直等到卷就绪才启动，体验与克隆 PVC / VolumeSnapshot 一致。

## 导读

`dataSource` 字段让 PVC 可以从另一个 PVC 或 VolumeSnapshot 复制数据，但 Kubernetes 1.18 为了让第三方的 volume populator 也能用上它，直接把这个字段扩展成接受任意对象，结果是一批原本应该被拒绝的 manifest 被静默接受了——这是个典型的 API 兼容性事故。1.22 的解法是新增 `dataSourceRef` 字段，两者并存且内容同步，把「宽松」的语义挪到新字段上。这篇文章解释了这层设计取舍、populator 控制器如何借助临时 PVC 与 worker Pod 完成数据填充，并给出一个可以直接跑的 hello populator 示例。读者读完能理解这个 API 为什么长成这样，以及怎么写自己的 populator。

---

本月初发布的 Kubernetes v1.22 为 volume populators 引入了一套重新设计的方法。该特性最初在 v1.18 中实现，但当时的 API 受困于向后兼容性问题。Kubernetes v1.22 包含一个名为 `dataSourceRef` 的新 API 字段，修好了这些问题。

## 数据源

早先的 Kubernetes 版本已经在 [PersistentVolumeClaim](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#persistentvolumeclaims) API 中加入了 `dataSource` 字段，用于克隆卷以及从快照创建卷。你可以在新建 PVC 时使用 `dataSource` 字段，引用同一命名空间中已存在的 PVC 或 VolumeSnapshot。这同时也改变了正常的供给（provisioning）流程：新 PVC 不再得到一个空卷，而是包含与被克隆的 PVC 或被克隆的 VolumeSnapshot 相同的数据。

Volume populators 拥抱同样的设计思路，但把它扩展到任意类型的对象上——只要存在一个[自定义资源](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/)来定义数据源，以及一个 populator 控制器来实现相应逻辑。最初的做法是：如果集群上启用了 `AnyVolumeDataSource` feature gate，就直接扩展 `dataSource` 字段以允许任意对象。遗憾的是，这个改动导致了向后兼容性问题，于是新的 `dataSourceRef` 字段应运而生。

在 v1.22 中，如果启用了 `AnyVolumeDataSource` feature gate，就会新增 `dataSourceRef` 字段。它的行为与 `dataSource` 类似，区别在于允许指定任意对象。API server 会确保这两个字段的内容始终一致，并且两者都不可变。差异在于创建时刻：`dataSource` 只允许 PVC 或 VolumeSnapshot，并忽略所有其它值；而 `dataSourceRef` 允许大多数类型的对象，在少数不允许的情况下（PVC 之外的核心对象）会产生一个校验错误。

当这项 API 改动毕业为 stable 时，我们会弃用 `dataSource`，并建议所有用例都改用 `dataSourceRef` 字段。在 v1.22 版本中，`dataSourceRef`（作为 alpha 特性）专门提供给需要使用自定义 volume populator 的场景。

## 使用 populator

每个 volume populator 都必须有一个或多个它所支持的 CRD。管理员可以安装该 CRD 和 populator 控制器，此后带 `dataSourceRef`、且指定了该 populator 所支持类型 CR 的 PVC，就会由 populator 控制器处理，而不是直接交给 CSI driver。

在底层，CSI driver 仍会被调用来创建一个空卷，然后由 populator 控制器把相应的数据填进去。PVC 在完全填充之前不会绑定到 PV，因此可以安全地一次性定义整个应用 manifest（包括 Pod 与 PVC 的 spec），Pod 会等到一切就绪后才开始运行——就像 PVC 是从另一个 PVC 或 VolumeSnapshot 克隆来的一样。

## 它是怎么工作的

带数据源的 PVC 仍然会被对应 storage class 的 external-provisioner sidecar 注意到（假设使用的是 CSI provisioner），但由于该 sidecar 不认识数据源的 kind，它不会做任何事。populator 控制器同样在监听带数据源的 PVC，当它看到自己能识别的 kind 时，会创建一个临时 PVC——其大小、卷模式、storage class 乃至拓扑（如果使用拓扑的话）都与原 PVC 相同。接着 populator 控制器创建一个 worker Pod，由它挂载该卷、把必要的数据写进去，然后从卷上 detach；最后 populator 控制器把 PV 从临时 PVC 重新绑定到原始 PVC。

下图把这条链路串起来：

![带 dataSourceRef 的 PVC 由 populator 控制器接管：先造临时 PVC 与 worker Pod 灌数据，再把 PV 改绑回原 PVC，此前的 PVC 一直处于未绑定状态。](/images/posts/kubernetes/397-volume-populators-redesigned/01-populator-flow.svg)

> 💡 **译注**：为什么不干脆让 CSI driver 直接支持任意数据源？因为 CSI 规范里 driver 只懂「创建卷、attach、mount」这些存储语义，它无法理解 `Hello` 这类业务 CR 的内容。populator 的做法是把「怎么取数据」这件事从存储层挪到控制器层：CSI 保持通用（永远只造空卷），数据填充成为一个可插拔的控制器 + Pod 镜像。代价是多了一次临时 PVC 和一次 PV 改绑，也正因为如此，这个特性必须依赖 `AnyVolumeDataSource`——只有 PVC 能引用任意对象，这套接管才有入口。

## 试一试

使用 volume populators 需要以下条件：

- 启用 `AnyVolumeDataSource` feature gate
- 为特定数据源 / populator 安装 CRD
- 安装 populator 控制器本身

populator 控制器可以使用 [lib-volume-populator](https://github.com/kubernetes-csi/lib-volume-populator) 库来完成大部分 Kubernetes API 层面的工作。单个 populator 只需提供「根据特定 CR 实例把数据真正写入卷」的逻辑。该库附带了一个示例 populator 实现。

这些可选组件可以改善用户体验：

- 安装 VolumePopulator CRD
- 为每个特定数据源创建一个 VolumePopulator 自定义资源
- 安装 [volume data source validator](https://github.com/kubernetes-csi/volume-data-source-validator) 控制器（alpha）

这些组件的用途是：对那些数据源没有对应 populator 的 PVC 产生告警事件。

## 把它们串起来

要看它实际怎么跑，你可以安装示例的 "hello" populator 试一试。

首先安装 volume-data-source-validator 控制器。

```
kubectl apply -f https://raw.githubusercontent.com/kubernetes-csi/volume-data-source-validator/master/client/config/crd/populator.storage.k8s.io_volumepopulators.yaml
kubectl apply -f https://raw.githubusercontent.com/kubernetes-csi/volume-data-source-validator/master/deploy/kubernetes/rbac-data-source-validator.yaml
kubectl apply -f https://raw.githubusercontent.com/kubernetes-csi/volume-data-source-validator/master/deploy/kubernetes/setup-data-source-validator.yaml
```

接着安装示例 populator。

```
kubectl apply -f https://raw.githubusercontent.com/kubernetes-csi/lib-volume-populator/master/example/hello-populator/crd.yaml
kubectl apply -f https://raw.githubusercontent.com/kubernetes-csi/lib-volume-populator/master/example/hello-populator/deploy.yaml
```

创建一个 `Hello` CR 实例，并带上一段文本。

```
apiVersion: hello.k8s.io/v1alpha1
kind: Hello
metadata:
  name: example-hello
spec:
  fileName: example.txt
  fileContents: Hello, world!
```

创建一个把该 CR 作为数据源引用的 PVC。

```
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: example-pvc
spec:
  accessModes:
  - ReadWriteOnce
  resources:
    requests:
      storage: 10Mi
  dataSourceRef:
    apiGroup: hello.k8s.io
    kind: Hello
    name: example-hello
  volumeMode: Filesystem
```

接下来运行一个读取该 PVC 中文件的 Job。

```
apiVersion: batch/v1
kind: Job
metadata:
  name: example-job
spec:
  template:
    spec:
      containers:
        - name: example-container
          image: busybox:latest
          command:
            - cat
            - /mnt/example.txt
          volumeMounts:
            - name: vol
              mountPath: /mnt
      restartPolicy: Never
      volumes:
        - name: vol
          persistentVolumeClaim:
            claimName: example-pvc
```

等待 Job 完成（包括它的所有依赖）。

```
kubectl wait --for=condition=Complete job/example-job
```

最后检查 Job 的日志。

```
kubectl logs job/example-job
Hello, world!
```

注意，这个卷里已经包含了一个文本文件，内容正是该 CR 中的字符串。这只是一个最简单的示例。真实的 populator 可以让卷里装入任意内容。

## 如何编写你自己的 volume populator

有兴趣编写新 populator 的开发者，建议使用 [lib-volume-populator](https://github.com/kubernetes-csi/lib-volume-populator) 库，只提供一个围绕该库的薄控制器封装，以及一个能够挂载卷并把相应数据写入卷的 Pod 镜像。

单个 populator 可以做得极其通用，从而适用于所有类型的 PVC；也可以做一些厂商特定的优化，比如当卷是由同一厂商的特定 CSI driver 供给时，直接与该卷对应的存储通信，从而快速把数据填满。

## 未来

由于这个特性仍处于 alpha 阶段，我们预计会为这些树外（out of tree）控制器补充更多测试与文档。社区计划最终把 populator 库重新实现为 sidecar，以简化运维。

我们希望看到一些针对广泛共享用例的、由社区官方支持的 populator。此外，我们预计备份厂商会把 volume populators 用作把备份「恢复」到卷上的手段，届时可能会出现一个标准化的 API 来做这件事。

## 我如何了解更多？

增强提案 [Volume Populators](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/1495-volume-populators) 包含了该特性的历史与技术实现的丰富细节。

持久卷文档主题中的 [Volume populators and data sources](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#volume-populators-and-data-sources) 一节，说明了如何在你的集群里使用该特性。

欢迎加入 Kubernetes storage SIG 一起完善这个特性。我们已经有很多不错的想法，也非常欢迎更多人来参与！

---

## 总结

- **这是一次 API 兼容性修复**：v1.18 直接放宽 `dataSource` 导致旧的 manifest 语义漂移，v1.22 的做法是把宽松语义挪到新字段 `dataSourceRef`，旧字段保持严格并将在毕业时弃用。
- **两个字段必须同时理解**：API server 让它们内容一致且不可变，但创建时刻的校验口径不同——这正是排查「为什么我的 PVC 被拒 / 被静默忽略」的关键。
- **数据填充不在 CSI 层**：CSI driver 永远只造空卷，populator 通过临时 PVC + worker Pod 完成写入，再把 PV 改绑。整个过程中原 PVC 一直不 Bound，所以 Pod 不会提前启动。
- **写 populator 的成本很低**：`lib-volume-populator` 承担了 API 层的胶水逻辑，开发者只需实现「把 CR 转成卷内数据」这一段，外加一个能写卷的镜像。
- **适用边界的判断标准**：如果你要「从某种自定义来源（对象存储快照、备份、另一个集群的卷）初始化新卷」，populator 是合适的抽象；如果只是 PVC 之间克隆或从 VolumeSnapshot 恢复，直接用 `dataSource` 就好，不必引入额外组件。
