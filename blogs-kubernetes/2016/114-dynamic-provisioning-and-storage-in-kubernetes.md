# Kubernetes 中的动态供给与存储类

> 原文标题：Dynamic Provisioning and Storage Classes in Kubernetes
> 原文链接：https://kubernetes.io/blog/2016/10/dynamic-provisioning-and-storage-in-kubernetes/
> 发布日期：2016-10-07
> 原文作者：Saad Ali（Google）

---

## 核心要点

- 动态供给（Dynamic Provisioning）是 Kubernetes 独有的能力：卷在用户申请时按需创建，管理员不再需要预先向云或存储厂商申请卷、再手工建 `PersistentVolume` 对象去代表它。
- 该特性在 1.2 以 Alpha 引入，**1.4 升为 Beta**；Alpha 的限制是「一个集群同时只能用唯一一个硬编码 provisioner，且只有容量可配」，Beta 通过新 API 对象 `StorageClass` 解除了这两条限制。
- `StorageClass` 把「用哪个 provisioner」与「传哪些参数」写成可声明的对象，管理员因此可以在同一集群里暴露多个存储档位（同一存储系统的不同性能层，或不同存储系统）。
- 用户侧只需在 `PersistentVolumeClaim` 上写 `volume.beta.kubernetes.io/storage-class` 注解，值必须匹配管理员定义的 StorageClass 名称；claim 删除时该卷随之销毁。
- 1.4 同时引入 `DefaultStorageClass` admission controller：当某个 StorageClass 被标注为默认、而用户的 claim 没写 class 注解时，控制器自动补上指向默认类的注解。
- 向后兼容保留 Alpha 行为：`volume.alpha.kubernetes.io/storage-class` 仍可用，但 **beta 注解优先**；Alpha 支持已被标记为废弃，将在未来版本移除。

## 导读

这篇文章解释了 Kubernetes 存储演进中一个关键的结构性变化：从「管理员预先建卷」到「用户在 claim 里声明需求、系统按需供给」。作者先讲清 Alpha 版为什么不够用——单一 provisioner、参数固定，导致所有动态卷除容量外完全一样；再说明 `StorageClass` 如何把 provisioner 与参数变成可声明、可选的对象，并给出管理员定义 `slow` / `fast` 两个档位、用户按注解选 `fast` 的完整例子。读完之后你能准确理解「storage class 注解 → 选定 provisioner → 卷被创建 → claim 删除即销毁」这条链路，也能分辨 Alpha 与 Beta 注解的优先级规则，避免在升级集群时踩到默认行为变化的坑。

---

存储是运行容器的关键一环，Kubernetes 为此提供了一些强大的原语。动态卷供给（Dynamic volume provisioning）是一项 Kubernetes 独有的特性，它允许按需创建存储卷。若没有动态供给，集群管理员必须手工向云或存储厂商发起调用以创建新存储卷，然后再创建 `PersistentVolume` 对象在 Kubernetes 中代表它。动态供给特性免去了管理员预先供给存储的必要：当用户提出请求时，它才自动供给。该特性在 Kubernetes 1.2 中作为 Alpha 引入，并在[最新的 1.4 版本](https://kubernetes.io/blog/2016/09/kubernetes-1-4-making-it-easy-to-run-on-kuberentes-anywhere/)中得到改进并晋升为 Beta。这次发布让动态供给灵活、有用了得多。

**有什么新东西？**

Alpha 版的动态供给只允许集群中同时使用唯一一个硬编码的 provisioner。这意味着当 Kubernetes 判定某块存储需要动态供给时，它总是用同一个卷插件去执行，即使集群上存在多种存储系统也是如此。使用哪个 provisioner 是根据云环境推断出来的——AWS 上用 EBS，Google Cloud 上用 Persistent Disk，OpenStack 上用 Cinder，vSphere 上用 vSphere Volumes。此外，用于供给新存储卷的参数是固定的：只有存储容量可以配置。这意味着所有动态供给出来的卷除了容量之外完全相同，即便存储系统在供给时还暴露了别的可配置参数（例如磁盘类型）。

尽管该特性的 Alpha 版实用性有限，它让我们在这个想法上「跑了一些里程」，也帮助我们确定了想走的方向。

动态供给的 Beta 版（Kubernetes 1.4 新增）引入了[新的 API 对象](https://kubernetes.io/docs/user-guide/persistent-volumes/#storageclasses)：`StorageClass`。可以定义多个 `StorageClass` 对象，每个都指定一个用于供给卷的卷插件（又称 provisioner），以及一组在供给时传给该 provisioner 的参数。这一设计让集群管理员能够在集群内定义并暴露多种存储「档位」（可来自同一或不同存储系统），每种都带自己的一组参数。这一设计同时也保证最终用户不必操心存储供给的复杂性与细节，但仍然能在多个存储选项之间选择。

下图是从一条 claim 到一块真实磁盘的完整链路：

![用户只声明容量与访问模式；若未指定 class，DefaultStorageClass admission controller 补上默认值；随后由 StorageClass 选定的 provisioner 与参数触发真实卷的创建，最终以 Bound 状态与 claim 绑定，claim 删除时卷随之销毁。](/images/posts/kubernetes/114-dynamic-provisioning-and-storage-in-kubernetes/01-flow.svg)

**怎么用？**

下面是一个例子：集群管理员如何暴露两个存储档位，用户又如何选择并使用其中之一。更多细节见[参考文档](https://kubernetes.io/docs/user-guide/persistent-volumes/#storageclasses)与[示例](https://github.com/kubernetes/kubernetes/tree/release-1.4/examples/experimental/persistent-volume-provisioning)。

**管理员配置**

集群管理员定义并向 Kubernetes 集群部署两个 `StorageClass` 对象：

```yaml
kind: StorageClass
apiVersion: storage.k8s.io/v1beta1
metadata:
  name: slow
provisioner: kubernetes.io/gce-pd
parameters:
  type: pd-standard
```

这会创建一个名为 `slow` 的存储类，它将供给标准磁盘类型的 Persistent Disk。

```yaml
kind: StorageClass
apiVersion: storage.k8s.io/v1beta1
metadata:
  name: fast
provisioner: kubernetes.io/gce-pd
parameters:
  type: pd-ssd
```

这会创建一个名为 `fast` 的存储类，它将供给 SSD 类型的 Persistent Disk。

**用户请求**

用户通过在自己的 `PersistentVolumeClaim` 中包含存储类来请求动态供给的存储。对于该特性的 Beta 版，这是通过 `volume.beta.kubernetes.io/storage-class` 注解完成的。该注解的值必须与管理员配置的某个 `StorageClass` 名称相匹配。

例如，要选择 `fast` 存储类，用户会创建如下 `PersistentVolumeClaim`：

```json
{
  "kind": "PersistentVolumeClaim",
  "apiVersion": "v1",
  "metadata": {
    "name": "claim1",
    "annotations": {
      "volume.beta.kubernetes.io/storage-class": "fast"
    }
  },
  "spec": {
    "accessModes": [
      "ReadWriteOnce"
    ],
    "resources": {
      "requests": {
        "storage": "30Gi"
      }
    }
  }
}
```

这条 claim 会触发一块 SSD 类型的 Persistent Disk 被自动供给。当 claim 被删除时，该卷会被销毁。

**默认行为**

可以为集群启用动态供给，使得所有没有 storage class 注解的 claim 都被动态供给。集群管理员通过把某一个 `StorageClass` 对象标记为「默认」来启用这一行为。给某个 `StorageClass` 加上 `storageclass.beta.kubernetes.io/is-default-class` 注解，即可将其标记为默认。

当默认 `StorageClass` 存在、而用户创建的 `PersistentVolumeClaim` 没有 storage-class 注解时，新的 [DefaultStorageClass](https://github.com/kubernetes/kubernetes/pull/30900) admission controller（同样在 v1.4 引入）会自动补上指向默认存储类的 class 注解。

**我还能用 Alpha 版吗？**

Kubernetes 1.4 保持了对动态供给特性 Alpha 版的向后兼容，以便更平滑地过渡到 Beta 版。Alpha 行为由 Alpha 版动态供给注解（`volume.alpha.kubernetes.io/storage-class`）的存在触发。请记住：如果 Beta 注解（`volume.beta.kubernetes.io/storage-class`）存在，它会优先，并触发 Beta 行为。

对[Alpha 版](https://github.com/kubernetes/kubernetes/blob/master/docs/devel/api_changes.md#alpha-beta-and-stable-versions)的支持已被废弃，并将在未来版本中移除。

> 💡 **译注**：为什么「注解优先级」这件事在升级时值得格外小心？因为在 1.4 之前创建的 claim 上带的是 `volume.alpha.kubernetes.io/storage-class`，而新版本会优先看 beta 注解。如果一个 claim 同时被新旧两套工具打过注解（比如旧脚本补 alpha、新版 admission 补 beta），实际生效的是 beta 指向的那个 StorageClass，而这未必是当初创建者选定的档位——容量与性能层都可能变。更根本的原因在于：那时候存储类还没有进入 `PersistentVolumeClaim` 的 `spec` 字段，只能靠注解这种带 `alpha`/`beta` 前缀的临时手段承载；后来 `storageClassName` 成为正式字段，这类前缀注解的歧义才彻底消失。

**下一步是什么？**

动态供给与存储类将在未来版本中继续演进和打磨。以下是正在考虑进一步发展的几个方向。

**标准云 provisioner**

对于把 Kubernetes 部署到云厂商的场景，我们正在[考虑](https://github.com/kubernetes/kubernetes/pull/31617/files)为云的本地存储系统自动创建一个 provisioner。这意味着在 AWS 上的标准部署会得到一个供给 EBS 卷的 `StorageClass`，在 Google Cloud 上的标准部署会得到一个供给 GCE PD 的 `StorageClass`。同时也在讨论这些 provisioner 是否应被标记为默认——那样动态供给就会成为默认行为（无需任何注解）。

**Out-of-Tree provisioner**

关于 Kubernetes 存储插件应该「in-tree」还是「out-of-tree」，一直有持续讨论。虽然如何实现 out-of-tree 插件的细节仍悬而未决，但已有[一份提案](https://github.com/kubernetes/kubernetes/pull/30285)引入了实现 out-of-tree 动态 provisioner 的标准化方式。

**我怎么参与？**

如果你有兴趣参与 Kubernetes 存储的设计与开发，欢迎加入 [Kubernetes Storage Special-Interest-Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们在快速成长，始终欢迎新的贡献者。

- [下载](http://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- 动态供给真正解耦的是「谁提出需求」与「谁执行采购」：用户用 claim 表达容量与访问模式，管理员用 StorageClass 表达可用的存储档位与参数，中间不需要任何人工调 API 的环节。
- `StorageClass` 是存储资源的「类型系统」。1.4 之前只有唯一的硬编码 provisioner，所以所有卷同质；有了它，同一集群里 `pd-standard` 与 `pd-ssd` 可以并存，用户按名字选择，这为后来的 CSI 驱动模型铺好了位置。
- 默认类（default class）是便利也是隐式行为。开了 `DefaultStorageClass` admission controller 之后，一条没有任何 class 注解的 claim 也会被供给——好处是用户不用关心，代价是「忘了指定」与「明确要默认」在 YAML 上无法区分，审计时需要靠命名约定或策略来约束。
- Alpha 与 Beta 注解的优先级规则必须记住：**beta 存在则 beta 生效**。混用两套注解的环境里，实际使用的存储档位可能与预期不同，迁移期尤其要检查存量 claim。
- 该 Beta 版用的是 `storage.k8s.io/v1beta1` 与注解式选类，今天已经是 `storageClassName` 字段加稳定版 API；照抄本文的 YAML 到现代集群上不会生效，但「声明档位 → 用户选档 → 自动供给 → 删除即回收」这套语义一直没变。
- 文中提到的两个方向（云厂商默认 provisioner、out-of-tree 插件）后来都成了现实：前者是各托管服务默认开启动态供给，后者是 CSI。这说明当时对「存储插件不该长在核心代码树里」的判断是对的。
