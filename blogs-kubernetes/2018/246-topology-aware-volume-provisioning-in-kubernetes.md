# Kubernetes 中的拓扑感知卷供给

> 原文标题：Topology-Aware Volume Provisioning in Kubernetes
> 原文链接：https://kubernetes.io/blog/2018/10/11/topology-aware-volume-provisioning-in-kubernetes/
> 发布日期：2018-10-11

---

## 核心要点

- Kubernetes 1.12 把**拓扑感知的动态供给**推进到 beta：卷不再在 PVC 创建时立刻供给，而是等用到它的 Pod 过了调度、拿到调度器的「该放哪个可用区」输入之后再供给。
- 在此之前，动态供给与调度完全解耦，卷可能被供给到没有 CPU/内存、违反 nodeSelector / affinity、或带 taint 的可用区，结果就是 Pod 永远 Pending；一个非 StatefulSet 的 Pod 挂多个 PV 时，还可能每个卷落在不同可用区。
- 启用方式只有一个字段：`StorageClass` 里设 `volumeBindingMode: WaitForFirstConsumer`；旧的 `zone` / `zones` 参数不再需要写。
- 1.12 支持的四类驱动：AWS EBS、Azure Disk、GCE PD（含 Regional PD）、CSI（alpha，当时只有 GCE PD CSI driver 实现了拓扑支持）。
- 拓扑规格是通用的标签式描述（类似 nodeSelector / nodeAffinity），因此本地机架等自定义拓扑无需改调度器；同时拓扑信息对 Pod spec 完全隐藏，同一份 Pod 定义可跨集群复用。
- 后续计划：支持更多卷类型（含 local volume 的动态供给）、按节点动态计算可挂载卷数量与容量上限。

## 导读

这篇文章解释的是多可用区集群里一个有状态负载的老大难：卷只能在某个 zone 里创建，而 Pod 调度又要满足一堆约束，两者各自为政时，出现「卷在 zone A、Pod 只能去 zone B」就是必然。作者的解法是把顺序反过来——先调度 Pod，再按调度结果供给卷，也就是 `WaitForFirstConsumer`。文章给了完整的 StorageClass 与 StatefulSet 示例，并说明拓扑描述为什么做成标签而不是写死 zone 名字。如果你正在多 zone 上跑 StatefulSet，或者被「PV 供给成功但 Pod 一直 Pending」折磨过，这篇是那条因果链的正面解释。

---

Kubernetes 1.12 中，随着拓扑感知动态供给（topology-aware dynamic provisioning）这一 beta 特性的引入，多可用区集群里持久卷的使用体验正在改善。该特性让 Kubernetes 在动态供给卷时能够做出更聪明的决策：它从调度器那里获得「为某个 Pod 供给卷的最佳位置」这一输入。在多可用区集群中，这意味着卷会被供给到能够运行你的 Pod 的合适可用区，从而让你可以轻松地跨故障域部署并扩展有状态工作负载，以获得高可用性与容错能力。

## 过去的挑战

在这个特性之前，在多可用区集群中运行使用区域级持久磁盘（例如 AWS ElasticBlockStore、Azure Disk、GCE PersistentDisk）的有状态工作负载有许多挑战。动态供给是独立于 Pod 调度处理的，这意味着只要你创建了 PersistentVolumeClaim（PVC），就会有一个卷被供给出来。这也意味着供给器完全不知道是哪些 Pod 在使用该卷，也不知道这些 Pod 有哪些可能影响调度的约束。

这会导致 Pod 无法被调度，因为卷被供给到了这些可用区：

- 没有足够的 CPU 或内存资源来运行该 Pod
- 与 nodeSelector、Pod affinity 或 anti-affinity 策略冲突
- 由于 taint 而无法运行该 Pod

另一个常见问题是，一个非 StatefulSet 的 Pod 若使用多个持久卷，每个卷可能被供给到不同的可用区，同样导致 Pod 无法被调度。

不够理想的变通手段包括超量供给节点，或手工在正确的可用区创建卷，这使得动态部署和扩展有状态工作负载变得困难。

拓扑感知动态供给特性解决了上述所有问题。

下图对比了两种顺序：

{{< figure src="/images/posts/kubernetes/246-topology-aware-volume-provisioning-in-kubernetes/01-before-after.svg"
    caption="旧路径里 PVC 一创建就供给卷，不知道 Pod 的约束；新路径把供给推迟到调度之后，由调度器选出可用区再落盘。" >}}

## 支持的卷类型

在 1.12 中，以下驱动支持拓扑感知动态供给：

- AWS EBS
- Azure Disk
- GCE PD（包括 Regional PD）
- CSI（alpha）——当时只有 GCE PD CSI driver 实现了拓扑支持

## 设计原则

虽然最初支持的这批插件都是基于可用区的，但我们在设计这个特性时遵循了 Kubernetes 跨环境可移植的原则。拓扑规格是通用的，使用与 Pod 的 nodeSelectors、nodeAffinity 类似的标签式描述。这一机制允许你定义自己的拓扑边界，例如本地集群中的机架，而无需修改调度器去理解这些自定义拓扑。

此外，拓扑信息对 Pod 规格是抽象的，所以 Pod 不需要了解所使用存储系统的拓扑特征。这意味着你可以在多个集群、环境和存储系统之间使用同一份 Pod 定义。

> 💡 **译注**：为什么拓扑描述要用标签而不是直接写 `zone: us-central1-a`？因为「故障域」在不同环境里含义不同：公有云上是可用区，本地机房可能是机架、电源域、交换机。如果 API 里硬编码 zone 概念，本地部署就得改调度器。用 `topologyKey` 这种标签键来表达「按什么维度判断相邻」，调度器只认标签，不认云厂商。

## 上手

要启用这个特性，你只需要创建一个 `volumeBindingMode` 设为 `WaitForFirstConsumer` 的 StorageClass：

```
kind: StorageClass
apiVersion: storage.k8s.io/v1
metadata:
  name: topology-aware-standard
provisioner: kubernetes.io/gce-pd
volumeBindingMode: WaitForFirstConsumer
parameters:
  type: pd-standard
```

这个新设置指示卷供给器不要立刻创建卷，而是等待使用关联 PVC 的 Pod 走完调度。注意以前 StorageClass 的 `zone` 与 `zones` 参数不再需要指定了，因为现在由 Pod 的策略来驱动「在哪个可用区供给卷」这一决策。

接下来，用这个 StorageClass 创建一个 Pod 与 PVC。这个顺序与以前相同，只是 PVC 里指定的 StorageClass 不同。下面是一个假设性的示例，通过指定许多 Pod 约束与调度策略来演示新特性的能力：

- 一个 Pod 中使用多个 PVC
- 跨可用区子集的 nodeAffinity
- 针对可用区的 Pod anti-affinity

```
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: web
spec:   
  serviceName: "nginx"
  replicas: 2
  selector:
    matchLabels:
      app: nginx
  template:
    metadata:
      labels:
        app: nginx
    spec:
      affinity:
        nodeAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
            nodeSelectorTerms:
            - matchExpressions:
              - key: failure-domain.beta.kubernetes.io/zone
                operator: In
                values:
                - us-central1-a
                - us-central1-f
        podAntiAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
          - labelSelector:
              matchExpressions:
              - key: app
                operator: In
                values:
                - nginx
            topologyKey: failure-domain.beta.kubernetes.io/zone
      containers:
      - name: nginx
        image: gcr.io/google_containers/nginx-slim:0.8
        ports:
        - containerPort: 80
          name: web
        volumeMounts:
        - name: www
          mountPath: /usr/share/nginx/html
        - name: logs
          mountPath: /logs
 volumeClaimTemplates:
  - metadata:
      name: www
    spec:
      accessModes: [ "ReadWriteOnce" ]
      storageClassName: topology-aware-standard
      resources:
        requests:
          storage: 10Gi
  - metadata:
      name: logs
    spec:
      accessModes: [ "ReadWriteOnce" ]
      storageClassName: topology-aware-standard
      resources:
        requests:
          storage: 1Gi
```

之后你可以看到，卷是按 Pod 设置的策略供给到相应可用区的：

```
$ kubectl get pv -o=jsonpath='{range .items[*]}{.spec.claimRef.name}{"\t"}{.metadata.labels.failure\-domain\.beta\.kubernetes\.io/zone}{"\n"}{end}'
www-web-0       us-central1-f
logs-web-0      us-central1-f
www-web-1       us-central1-a
logs-web-1      us-central1-a
```

输出正体现了「同一个 Pod 的多个卷落在同一个可用区」这一保证：`www-web-0` 与 `logs-web-0` 都在 `us-central1-f`，而 `web-1` 的两个卷都在 `us-central1-a`——如果换成旧行为，这四个卷落在哪个可用区就是随机的。

## 我该如何进一步了解？

关于拓扑感知动态供给特性的官方文档见[这里](/docs/concepts/storage/storage-classes/#volume-binding-mode)

CSI 驱动的文档见 <https://kubernetes-csi.github.io/docs/>

## 下一步是什么？

我们正在积极改进这个特性，以支持：

- 更多卷类型，包括本地卷（local volume）的动态供给
- 按节点的动态可挂载卷数量与容量上限

## 我该如何参与？

如果你对这个特性有反馈，或有意参与设计与开发，请加入 [Kubernetes Storage Special-Interest-Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们正在快速成长，始终欢迎新的贡献者。

特别感谢所有帮助把这个特性推进到 beta 的贡献者，包括 Cheng Xing（[verult](https://github.com/verult)）、Chuqiang Li（[lichuqiang](https://github.com/lichuqiang)）、David Zhu（[davidz627](https://github.com/davidz627)）、Deep Debroy（[ddebroy](https://github.com/ddebroy)）、Jan Šafránek（[jsafrane](https://github.com/jsafrane)）、Jordan Liggitt（[liggitt](https://github.com/liggitt)）、Michelle Au（[msau42](https://github.com/msau42)）、Pengfei Ni（[feiskyer](https://github.com/feiskyer)）、Saad Ali（[saad-ali](https://github.com/saad-ali)）、Tim Hockin（[thockin](https://github.com/thockin)）与 Yecheng Fu（[cofyc](https://github.com/cofyc)）。

## 总结

- **顺序反转是全部要点**：`Immediate` 是「先有卷再找节点」，`WaitForFirstConsumer` 是「先定节点再供给卷」。前者必然出现「卷的位置」与「Pod 的约束」互相矛盾，后者把矛盾消灭在供给之前。
- **供给器不再需要知道 zone**：`zone` / `zones` 参数退役，位置由 Pod 的 nodeAffinity、taint、资源余量共同决定，卷跟着 Pod 走。这也意味着同一份 StorageClass 可以跨可用区复用。
- **多卷相关性被顺带修好**：一个 Pod 的多个 PVC 都按同一个调度结果供给，`www` 与 `logs` 必定同区，消除了「每个卷各落一区」导致的 Pending。
- **默认行为没变**：不写 `volumeBindingMode` 仍然是 `Immediate`，想让卷等待就显式声明。存量 StatefulSet 需要改 StorageClass 才能受益。
- **边界很清楚**：1.12 只覆盖 zonal 块存储与 GCE PD（含 Regional PD），CSI 侧当时只有 GCE PD 驱动实现了拓扑；local volume 的动态供给还在路上。
