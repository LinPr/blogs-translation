# Kubernetes 1.24：Volume Populator 晋级 beta

> 原文标题：Kubernetes 1.24: Volume Populators Graduate to Beta
> 原文链接：https://kubernetes.io/blog/2022/05/16/volume-populators-beta/
> 发布日期：2022-05-16
> 原文作者：Ben Swartzlander (NetApp)

---

## 核心要点

- Volume Populator 特性进入 beta：`AnyVolumeDataSource` 特性门控在 Kubernetes 1.24 中默认开启，用户可以指定任意自定义资源（CR）作为 PVC 的数据源。
- 机制是集群管理员安装 CRD 与配套的 populator 控制器，任何能创建该 CR 实例的用户，就能借助 populator 创建"已预填充"的卷。
- 同一集群可以并存多个 populator，各自服务不同用途；SIG Storage 已经看到公开的实现，更多原型会陆续出现。
- 官方**强烈建议**在安装任何 populator 之前，先装 volume-data-source-validator 控制器与 `VolumePopulator` CRD，这样用户能拿到"数据源不合法"的反馈。
- 作为脚手架的 [lib-volume-populator](https://github.com/kubernetes-csi/lib-volume-populator) 已 beta（最新 v1.0.1），新增了指标以帮助运维监控和发现问题；volume-data-source-validator 同样 beta 且支持指标。
- 自研 populator 只需写一层薄薄的控制器包装 + 一个能挂载卷并写入数据的 Pod 镜像。

## 导读

"从快照恢复"、"从另一个卷克隆"、"从对象存储导入"——这些需求过去每一种都要在 CSI 驱动里做特殊支持。Volume Populator 把它们统一成一个模式：PVC 的数据源可以是任意 CR，由对应的 populator 控制器负责把数据填进卷里。这个特性两年前以 alpha 出现、在 1.24 进入 beta 并默认开启。这篇文章除了讲机制，还给了一套十几条命令就能跑通的 hello 示例，以及写自己的 populator 时的设计建议。读完你能判断该不该给集群装 validator、以及"通用型"和"厂商特定型" populator 该怎么选。

---

Volume Populator 特性现在已经有两个版本的历史，并且进入 beta！`AnyVolumeDataSource` 特性门控在 Kubernetes v1.24 中默认开启，这意味着用户可以指定任意自定义资源作为 PVC 的数据源。

[早前的一篇博客文章](/blog/2021/08/30/volume-populators-redesigned/)详细介绍了 Volume Populator 特性的工作原理。简单说：集群管理员可以在集群中安装一个 CRD 及配套的 populator 控制器，于是任何能创建该 CR 实例的用户，都可以借助 populator 创建预填充好的卷。

不同用途的多个 populator 可以并排安装。SIG Storage 社区已经在公开渠道看到一些实现，更多原型应该很快就会出现。

集群管理员被**强烈建议**在安装任何 populator 之前，先安装 volume-data-source-validator 控制器及配套的 `VolumePopulator` CRD，这样用户就能得到关于非法 PVC 数据源的反馈。

## 新特性

populator 所依赖的 [lib-volume-populator](https://github.com/kubernetes-csi/lib-volume-populator) 库现在包含了指标，帮助运维监控并发现问题。该库目前是 beta，最新版本为 v1.0.1。

[volume data source validator](https://github.com/kubernetes-csi/volume-data-source-validator) 控制器也新增了指标支持，处于 beta。`VolumePopulator` CRD 为 beta，最新版本是 v1.0.1。

## 试一试

想看看它怎么工作，你可以安装示例的 "hello" populator 并试用。

首先安装 volume-data-source-validator 控制器。

```
kubectl apply -f https://raw.githubusercontent.com/kubernetes-csi/volume-data-source-validator/v1.0.1/client/config/crd/populator.storage.k8s.io_volumepopulators.yaml
kubectl apply -f https://raw.githubusercontent.com/kubernetes-csi/volume-data-source-validator/v1.0.1/deploy/kubernetes/rbac-data-source-validator.yaml
kubectl apply -f https://raw.githubusercontent.com/kubernetes-csi/volume-data-source-validator/v1.0.1/deploy/kubernetes/setup-data-source-validator.yaml
```

接下来安装示例 populator。

```
kubectl apply -f https://raw.githubusercontent.com/kubernetes-csi/lib-volume-populator/v1.0.1/example/hello-populator/crd.yaml
kubectl apply -f https://raw.githubusercontent.com/kubernetes-csi/lib-volume-populator/87a47467b86052819e9ad13d15036d65b9a32fbb/example/hello-populator/deploy.yaml
```

现在你的集群里多了一个新的 CustomResourceDefinition，提供了一个名为 Hello 的测试 API。创建一个 `Hello` 自定义资源实例，并带上一些文本：

```
apiVersion: hello.example.com/v1alpha1
kind: Hello
metadata:
  name: example-hello
spec:
  fileName: example.txt
  fileContents: Hello, world!
```

创建一个 PVC，把这个 CR 作为它的数据源。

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
    apiGroup: hello.example.com
    kind: Hello
    name: example-hello
  volumeMode: Filesystem
```

接着跑一个 Job，读取该 PVC 里的文件。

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

等待这个 Job 完成（包括它的所有依赖）。

```
kubectl wait --for=condition=Complete job/example-job
```

最后检查 Job 的日志。

```
kubectl logs job/example-job
```

输出应该是：

```
Hello, world!
```

注意此时卷里已经包含一个文本文件，内容就来自那个 CR 里的字符串。这仅仅是最简单的例子。真实的 populator 可以把卷设置成包含任意内容。

下图示意一条 PVC 如何借助 populator 变成已填充数据的卷：

{{< figure src="/images/posts/kubernetes/434-volume-populators-beta/01-populator-flow.svg"
    caption="Volume Populator 的预填充流程：PVC 的 dataSourceRef 指向自定义资源，populator 控制器监听并创建一个挂载目标卷的 Pod，把数据写进去后才放行绑定。" >}}

## 如何编写自己的 volume populator

有兴趣编写新 populator 的开发者，建议使用 [lib-volume-populator](https://github.com/kubernetes-csi/lib-volume-populator) 库，只提供一个围绕该库的小控制器包装，以及一个能挂载卷并把相应数据写入卷的 Pod 镜像。

单个 populator 可以做得非常通用，从而适用于每一种 PVC；也可以做一些厂商特定的事，快速把数据填满卷——比如当卷是由同一厂商的特定 CSI 驱动供给时，直接与该卷对应的存储通信。

{{< figure src="/images/posts/kubernetes/434-volume-populators-beta/02-generic-vs-vendor.svg"
    caption="两类 populator 的取舍：通用型只依赖「挂载后写入」这条最普适的路径，厂商特定型用直连存储换填充速度。" >}}

> 💡 **译注**：populator 之所以要做成"控制器 + 临时 Pod"两段式，而不是让控制器自己写数据，是因为数据必须经过节点上的挂载点才能落进卷——控制器本身通常运行在控制面、没有该卷的挂载。于是 lib-volume-populator 负责把 PVC 绑到一个 helper Pod、等它就绪、再由 populator 提供的镜像往挂载目录写数据，最后清理 helper Pod 并标记完成。这也解释了为什么 populator 的速度取决于"挂载 + 写入"路径，而厂商特定实现可以通过绕过挂载、直连存储来加速。

## 如何了解更多

增强提案 [Volume Populators](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/1495-volume-populators) 中包含关于该特性历史与技术实现的大量细节。

持久卷文档主题下的 [Volume populators and data sources](/docs/concepts/storage/persistent-volumes/#volume-populators-and-data-sources) 一节，解释了如何在你的集群中使用该特性。

欢迎加入 Kubernetes storage SIG 一起改进这个特性。已经有很多好想法，我们非常期待更多人参与！

---

## 总结

- **Volume Populator 把"卷预填充"从 CSI 驱动的私有能力变成了可插拔模式**：数据源是一个 CR，具体怎么填由对应的 populator 决定，PVC 侧只写 `dataSourceRef`。
- **1.24 的关键变化是默认开启**：`AnyVolumeDataSource` 门控不再需要手动打开，这也是它"能用"的起点。
- **validator 应该先装**：没有 volume-data-source-validator，用户写错 `dataSourceRef` 时不会有任何反馈，问题会推迟到 Pod 起不来才暴露。
- **lib-volume-populator v1.0.1 是自研的起点**：它把"创建 helper Pod、挂载卷、等待完成、清理"这套流程封装好，你只需要写填充逻辑和镜像。
- **通用与性能是一对明确取舍**：通用型 populator 适配所有 PVC 但受挂载与写入路径限制；厂商特定型直连存储更快，代价是只对同厂商 CSI 驱动供给的卷有效。
- 一句话概括：它把"给新卷灌数据"这件事，从存储驱动的实现细节提升成了集群里可安装、可并存、可自研的一层能力。
