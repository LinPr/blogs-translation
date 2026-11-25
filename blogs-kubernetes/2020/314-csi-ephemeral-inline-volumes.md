# CSI 临时内联卷

> 原文标题：CSI Ephemeral Inline Volumes
> 原文链接：https://kubernetes.io/blog/2020/01/21/csi-ephemeral-inline-volumes/
> 发布日期：2020-01-21
> 原文作者：Patrick Ohly（Intel）

---

## 核心要点

- CSI 驱动提供的卷不必都是持久的：`ephemeral inline` 卷的内容与生命周期都绑定在 Pod 上，随 Pod 一起创建、随 Pod 终止删除，定义直接写在 Pod spec 里。
- 这条能力从 **Kubernetes 1.15** 起可用（alpha，需开 `CSIInlineVolume` feature gate），**1.16 进入 beta**，默认开启。
- 关键差异在 CSI 调用面：kubelet 只调 `NodePublishVolume`，Pod 结束后只调 `NodeUnpublishVolume`；`CreateVolume`、`NodeStageVolume` 等一律跳过，因此 CSI 规范并未覆盖这种用法，驱动必须改代码适配。
- 卷参数从 Pod spec 原样拷进 `NodePublishVolumeRequest.volume_context`，**没有标准化参数**——连 `size` 这种常见参数的含义都由驱动自己定义。
- 1.16 起驱动通过 `CSIDriver` 的 `volumeLifecycleModes` 声明自己支持持久、临时或两者兼有；开启 "pod info on mount" 后还能在 `volume_context` 里读到 `csi.storage.k8s.io/ephemeral`。
- 已知短板：调度器在选节点时不知道节点上有多少可用存储，Pod 可能被调度到存不下卷的节点上并卡住重试；容量追踪与标准化 size 参数都还停留在 KEP 阶段。

## 导读

大多数 CSI 卷是持久的，用 PVC/PV 那套声明式机制申请；但有些数据天生就该跟着 Pod 走，比如根据 Pod 里的应用动态生成的证书或密钥。这篇文章解释 CSI 临时内联卷是怎么把这后一类需求做出来的：只用两个 gRPC 调用、把参数塞进 `volume_context`、由驱动自己决定语义。文章给了 PMEM-CSI、Image Populator、cert-manager-csi 三个真实驱动的用法，也坦白列出了 beta 阶段尚未解决的问题。读完你会知道这种卷适合什么、驱动要做哪些额外改造、以及为什么它还不能当通用方案用。

---

通常，Kubernetes 中由外部存储驱动提供的卷是**持久**的，其生命周期完全独立于 Pod，或者（作为特例）与第一个使用该卷的 Pod 松散耦合（[延迟绑定模式](https://kubernetes.io/docs/concepts/storage/storage-classes/#volume-binding-mode)）。在 Kubernetes 中申请和定义这类卷的机制是 [Persistent Volume Claim（PVC）与 Persistent Volume（PV）](https://kubernetes.io/docs/concepts/storage/persistent-volumes/)对象。最初，由 Container Storage Interface（CSI）驱动支撑的卷只能通过这种 PVC/PV 机制使用。

但也存在这样的数据卷使用场景：其内容与生命周期都与某个 Pod 绑定。比如，驱动可能往卷里填入专为 Pod 中运行的应用动态生成的密钥。这类卷需要与 Pod 一起创建，并且可以作为 Pod 终止过程的一部分被删除（**ephemeral**，临时）。它们被定义在 Pod spec 的一部分里（**inline**，内联）。

自 Kubernetes 1.15 起，CSI 驱动也能用于这类**临时内联**卷。在 1.15 中必须把 [CSIInlineVolume feature gate](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/) 打开才能启用，因为支持还处于 alpha 状态。到 1.16，这个特性进入 beta，通常意味着它在集群中默认开启。

CSI 驱动必须做适配才能支持它：虽然用到的还是两个已有的 CSI gRPC 调用（`NodePublishVolume` 和 `NodeUnpublishVolume`），但用法不同，且不在 CSI 规范覆盖范围内——对临时卷来说，`kubelet` 向 CSI 驱动请求卷时只调用 `NodePublishVolume`，其他所有调用（比如 `CreateVolume`、`NodeStageVolume` 等）都被跳过。卷参数在 Pod spec 中提供，并从那里拷贝进 `NodePublishVolumeRequest.volume_context` 字段。目前没有标准化参数；即使是 `size` 这样的常见参数，也必须按 CSI 驱动自己定义的格式提供。同样，Pod 终止、卷需要被移除之后，只会调用 `NodeUnpublishVolume`。

下图是这条路径上唯一发生的 CSI 交互：

{{< figure src="/images/posts/kubernetes/314-csi-ephemeral-inline-volumes/01-publish-only.svg"
    caption="临时内联卷的调用路径：Pod spec 里的 volumes[].csi 参数经 kubelet 直接带入 NodePublishVolume，驱动自己在目标节点上准备并挂载数据，没有 PV/PVC 参与。" >}}

> 💡 **译注**：为什么这里非要以 `volume_context` 作为传参通道？因为 CSI 规范里 `NodePublishVolumeRequest` 本来只有一个 `volume_id`，用来指向一个已经由 `CreateVolume` 建好的卷。临时卷没有 `CreateVolume` 这一步，自然也没有 `volume_id` 可指，于是规范里那个「附加键值对」的 `volume_context` 字段成了唯一能塞进自定义参数的槽位。代价是参数语义完全没有规范约束——同一个 `size: "2Gi"`，在不同驱动里可能表示容量、可能表示配额、也可能被忽略。

最初的假设是，CSI 驱动会专门写成只提供持久卷或只提供临时卷。但也有些驱动提供的存储在这两种模式下都有用：比如 [PMEM-CSI](https://github.com/intel/pmem-csi) 管理的是持久内存（PMEM），一种由 [Intel® Optane™ DC Persistent Memory](https://www.intel.com/content/www/us/en/architecture-and-technology/optane-dc-persistent-memory.html) 提供的新型本地存储。这种内存既可用作持久数据存储（比普通 SSD 更快），也可用作临时暂存空间（容量比 DRAM 更大）。

因此，Kubernetes 1.16 中的支持被扩展了：

- Kubernetes 与用户可以通过 [`CSIDriver` 对象](https://kubernetes-csi.github.io/docs/csi-driver-object.html#what-fields-does-the-csidriver-object-have)的 `volumeLifecycleModes` 字段判断某个驱动支持哪种卷。
- 驱动可以开启["pod info on mount"](https://kubernetes-csi.github.io/docs/pod-info.html) 特性以获得卷模式的信息，开启后会在 `NodePublishRequest.volume_context` 中新增 `csi.storage.k8s.io/ephemeral` 条目。

关于如何在 CSI 驱动中实现临时内联卷的支持，参见 [Kubernetes-CSI 文档](https://kubernetes-csi.github.io/docs/ephemeral-local-volumes.html)与[原始设计文档](https://github.com/kubernetes/enhancements/blob/master/keps/sig-storage/20190122-csi-inline-volumes.md)。

把两类卷的调用面与生命周期并排放在一起看：

{{< figure src="/images/posts/kubernetes/314-csi-ephemeral-inline-volumes/02-persistent-vs-ephemeral.svg"
    caption="持久卷（左）走完整的 CSI 生命周期，卷先被创建、暂存再挂载，与 Pod 解耦；临时内联卷（右）只借用 NodePublishVolume / NodeUnpublishVolume，生命周期绑定在单个 Pod 上，参数由 Pod spec 直接给出。" >}}

这篇博客接下来给出基于真实驱动的用法示例，最后做一个小结。

## 示例

### [PMEM-CSI](https://github.com/intel/pmem-csi)

对临时内联卷的支持在 [v0.6.0 版本](https://github.com/intel/pmem-csi/releases/tag/v0.6.0)中加入。该驱动可以用在装有真实 Intel® Optane™ DC Persistent Memory 的主机上、[GCE 的特殊机型](https://github.com/intel/pmem-csi/blob/v0.6.0/examples/gce.md)上，或用 QEMU 模拟的硬件上。最后一种已[完整集成进 makefile](https://github.com/intel/pmem-csi/tree/v0.6.0#qemu-and-kubernetes)，只需要 Go、Docker 和 KVM，所以本示例采用了这种方式：

```
git clone --branch release-0.6 https://github.com/intel/pmem-csi
cd pmem-csi
TEST_DISTRO=clear TEST_DISTRO_VERSION=32080 TEST_PMEM_REGISTRY=intel make start
```

拉起这个四节点集群需要等一会儿，但最终应该会结束于：

```
The test cluster is ready. Log in with /work/pmem-csi/_work/pmem-govm/ssh-pmem-govm, run kubectl once logged in.
Alternatively, KUBECONFIG=/work/pmem-csi/_work/pmem-govm/kube.config can also be used directly.

To try out the pmem-csi driver persistent volumes:
...

To try out the pmem-csi driver ephemeral volumes:
   cat deploy/kubernetes-1.17/pmem-app-ephemeral.yaml | /work/pmem-csi/_work/pmem-govm/ssh-pmem-govm kubectl create -f -
```

`deploy/kubernetes-1.17/pmem-app-ephemeral.yaml` 定义了一个卷：

```
kind: Pod
apiVersion: v1
metadata:
  name: my-csi-app-inline-volume
spec:
  containers:
    - name: my-frontend
      image: busybox
      command: [ "sleep", "100000" ]
      volumeMounts:
      - mountPath: "/data"
        name: my-csi-volume
  volumes:
  - name: my-csi-volume
    csi:
      driver: pmem-csi.intel.com
      fsType: "xfs"
      volumeAttributes:
        size: "2Gi"
        nsmode: "fsdax"
```

创建好这个 Pod 之后，我们可以检查结果：

```
kubectl describe pods/my-csi-app-inline-volume
```

```
Name:         my-csi-app-inline-volume
...
Volumes:
  my-csi-volume:
    Type:              CSI (a Container Storage Interface (CSI) volume source)
    Driver:            pmem-csi.intel.com
    FSType:            xfs
    ReadOnly:          false
    VolumeAttributes:      nsmode=fsdax
                           size=2Gi
```

```
kubectl exec my-csi-app-inline-volume -- df -h /data
```

```
Filesystem                Size      Used Available Use% Mounted on
/dev/ndbus0region0fsdax/d7eb073f2ab1937b88531fce28e19aa385e93696
                          1.9G     34.2M      1.8G   2% /data
```

### [Image Populator](https://github.com/kubernetes-csi/csi-driver-image-populator)

Image Populator 自动解包一个容器镜像，并把它的内容作为临时卷提供出来。它仍在开发中，但已经有 canary 镜像可用，可以通过下面的命令安装：

```
kubectl create -f https://github.com/kubernetes-csi/csi-driver-image-populator/raw/master/deploy/kubernetes-1.16/csi-image-csidriverinfo.yaml
kubectl create -f https://github.com/kubernetes-csi/csi-driver-image-populator/raw/master/deploy/kubernetes-1.16/csi-image-daemonset.yaml
```

下面这个示例 Pod 会运行 nginx，并让它把来自 `kfox1111/misc:test` 镜像的数据服务出去：

```
kubectl create -f - <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: nginx
spec:
  containers:
  - name: nginx
    image: nginx:1.16-alpine
    ports:
    - containerPort: 80
    volumeMounts:
    - name: data
      mountPath: /usr/share/nginx/html
  volumes:
  - name: data
    csi:
      driver: image.csi.k8s.io
      volumeAttributes:
          image: kfox1111/misc:test
EOF
```

```
kubectl exec nginx -- cat /usr/share/nginx/html/test
```

那个 `test` 文件里只包含一个单词：

```
testing
```

这类数据容器可以用下面的 Dockerfile 构建：

```
FROM scratch
COPY index.html /index.html
```

### [cert-manager-csi](https://github.com/jetstack/cert-manager-csi)

cert-manager-csi 与 [cert-manager](https://github.com/jetstack/cert-manager) 配合工作。这个驱动的目标是让「申请证书密钥对并挂载到 Pod」这件事变得无感。它适合用于促成 mTLS，或者以其他方式保证 Pod 之间的连接始终带有可用的证书，同时保留 cert-manager 提供的全部能力。这个项目是实验性的。

## 下一步

临时内联卷的问题之一是：Pod 被 Kubernetes 调度到某个节点时，调度器对该节点当前可用的存储一无所知。Pod 一旦被调度，CSI 驱动就必须在那个节点上把卷备好；如果当下做不到，Pod 就无法启动。这会一直重试，直到卷最终就绪。[存储容量追踪 KEP](https://github.com/kubernetes/enhancements/pull/1353) 就是试图解决这个问题的一次尝试。

一个相关的 KEP 引入了[标准化的 size 参数](https://github.com/kubernetes/enhancements/pull/1409)。

目前，CSI 临时内联卷仍停留在 beta，等待这类问题被讨论出结论。需要你的反馈来决定这个特性怎么往下走。关于这两个 KEP，上面链接的两个 PR 是合适的评论位置。SIG Storage 也[定期开会](https://github.com/kubernetes/community/tree/master/sig-storage#meetings)，可以通过 [Slack 和邮件列表](https://github.com/kubernetes/community/tree/master/sig-storage#contact)联系到。

---

## 总结

- **判断标准是生命周期，不是存储介质**：卷的内容只有这一个 Pod 会用到、Pod 一走就该消失，才适合用临时内联卷；一旦需要跨 Pod 复用或独立于 Pod 管理，就必须回到 PVC/PV。
- **驱动的改造量集中在「只有两个调用」这个前提上**：没有 `CreateVolume` 就没有卷 ID，驱动得在 `NodePublishVolume` 里现做现挂，并在 `NodeUnpublishVolume` 里负责清理——写惯持久卷驱动的开发者容易在这里漏掉释放逻辑。
- **参数全靠约定**：`volumeAttributes` 里的键没有任何规范约束，`size: "2Gi"` 的含义由驱动解释；换驱动就得重读它的文档，不能指望可移植。
- **支持哪种卷要显式声明**：1.16 起通过 `CSIDriver` 的 `volumeLifecycleModes` 声明持久 / 临时模式，Kubernetes 与用户据此判断驱动能不能用于这种卷；驱动若要区分当前是哪种模式，还需开启 pod info on mount。
- **调度盲区是它还在 beta 的关键悬案**：调度器不感知节点剩余存储，Pod 可能落到存不下卷的节点上并卡在重试里；原文明确说这类问题谈清楚之前特性会留在 beta，容量追踪 KEP 尚未落地。
- **适合的用例有限但有价值**：动态密钥、证书、从镜像解包出来的静态数据都属于这一类；PMEM 这种「既能当持久盘又能当临时盘」的介质则说明了为什么需要按驱动声明模式，而不是按驱动写死用途。
