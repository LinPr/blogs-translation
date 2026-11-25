# 初识 COSI：用 Kubernetes API 管理对象存储

> 原文标题：Introducing COSI: Object Storage Management using Kubernetes APIs
> 原文链接：https://kubernetes.io/blog/2022/09/02/cosi-kubernetes-object-storage-management/
> 发布日期：2022-09-02
> 原文作者：Sidhartha Mani (MinIO, Inc)

---

## 核心要点

- COSI（Container Object Storage Interface）在 Kubernetes v1.25 中以 alpha 形式引入，目标是为对象存储补齐 CSI 之于文件/块存储的那层标准。
- 架构分三层：每个集群一个 COSI Controller Manager 处理 API 对象变更，COSI Sidecar 把请求翻译成标准 gRPC，COSI Driver 由厂商实现并调用自家 API。
- API 围绕 bucket 这一抽象单元：Bucket / BucketClass / BucketClaim 分别对应 PersistentVolume / StorageClass / PersistentVolumeClaim，另有 BucketAccess 与 BucketAccessClass 管理访问凭证与策略。
- 自助服务靠职责切分：管理员用 BucketClass 设定容量上限（例如 100GB）与访问策略，DevOps 在该范围内自行创建和管理 bucket。
- 可移植性分两种：跨集群（要求两个集群都能访问同一后端）、跨厂商（要求源与目标厂商使用同一套数据路径 API，例如都支持 S3 API；S3 与 GCS 之间不可移植）。
- COSI 不负责数据迁移：这超出它的范围，跨厂商迁移若需搬数据，要另想办法保证数据可用。

## 导读

文件和块存储早就有了 CSI，工作负载换个厂商、换个集群都不用改 manifest；对象存储却一直没有对应的标准，桶只能在控制台或各家 CLI 里手工创建。COSI 想解决的就是这件事：把 bucket、访问策略、凭证都变成 Kubernetes API 对象，交给控制器去调和。它带来的不只是「用 YAML 建桶」，还有管理员与 DevOps 之间的权限分层，以及跨集群、跨厂商的可移植性——后者有个硬前提，双方必须讲同一套数据路径 API。读完你会清楚三层组件各自负责什么、五个 API 对象怎么对应 PV/PVC/SC 那一套心智模型，以及哪些边界 COSI 明确不管。

---

Container Object Storage Interface（COSI）是一个在 Kubernetes 中供给与消费对象存储的标准，在 Kubernetes v1.25 中以 alpha 特性形式提供。

文件存储和块存储通过 [Container Storage Interface](https://kubernetes.io/blog/2019/01/15/container-storage-interface-ga/)（CSI）在 Kubernetes 生态里被当作一等公民对待。使用 CSI 卷的工作负载可以在不同厂商、不同 Kubernetes 集群之间迁移，而无需改动应用 manifest。对象存储却没有等价的标准。

近几年，作为文件系统与块设备之外的一种存储形态，对象存储越来越受欢迎。对象存储范式推动的是计算与存储的分离：数据通过网络访问，而不是放在本地。分离式架构让计算工作负载可以无状态，因而更易管理、扩展和自动化。

## COSI

COSI 旨在把对象存储的消费方式标准化，带来以下收益：

- **Kubernetes 原生（Kubernetes Native）**——用 Kubernetes API 来供给、配置和管理 bucket
- **自助服务（Self Service）**——清晰划分管理与运维（DevOps）的职责，让 DevOps 人员具备自助能力
- **可移植性（Portability）**——通过跨 Kubernetes 集群、跨对象存储厂商的迁移实现厂商中立

*跨厂商可移植只有在双方支持共同的 datapath-API 时才成立。例如从 AWS S3 迁到 Ceph、或从 AWS S3 迁到 MinIO 再迁回都是可行的，因为大家都用 S3 API。相反，从 AWS S3 迁到 Google Cloud 的 GCS 或反向迁移则不可行。*

## 架构

COSI 由三个组件构成：

- COSI Controller Manager
- COSI Sidecar
- COSI Driver

COSI Controller Manager 是主控制器，负责处理 COSI API 对象的变化。它承接 bucket 创建、更新、删除以及访问管理相关的请求。每个 Kubernetes 集群需要一个 Controller Manager 实例；即使集群里用了多个对象存储厂商，也只需要一个。

COSI Sidecar 是 COSI API 请求与厂商特定 COSI Driver 之间的翻译层。它使用一套标准化的 gRPC 协议，厂商驱动需要满足该协议。

COSI Driver 是厂商特定的组件，它从 sidecar 接收请求，调用相应的厂商 API 来完成 bucket 创建、生命周期管理与访问管理。

下图是这三个组件串起来之后的调用链：

{{< figure src="/images/posts/kubernetes/452-cosi-kubernetes-object-storage-management/01-cosi-architecture.svg"
    caption="COSI 的三层结构：Controller Manager 是唯一的 API 入口，Sidecar 把请求翻译成标准 gRPC，Driver 才真正调用厂商 API；管理员与 DevOps 的权限边界由 BucketClass 一类的集群级对象划定。" >}}

## API

COSI API 以 bucket 为中心，因为 bucket 是对象存储的单元抽象。COSI 定义了三个用于管理 bucket 的 Kubernetes API：

- Bucket
- BucketClass
- BucketClaim

此外还定义了两个用于管理 bucket 访问权限的 API：

- BucketAccess
- BucketAccessClass

简而言之，Bucket 与 BucketClaim 可以分别类比 PersistentVolume 与 PersistentVolumeClaim；BucketClass 在文件/块设备世界里的对应物则是 StorageClass。

由于对象存储始终需要认证，且通过网络访问，访问 bucket 需要凭证。BucketAccess 与 BucketAccessClass 这两个 API 用于表达访问凭证与认证策略。关于这些 API 的更多信息，可参见 COSI 官方提案——<https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/1979-object-storage-support>

> 💡 **译注**：为什么要单独拆出 BucketAccess 这一组对象，而不是把凭证塞进 BucketClaim？因为「谁有权访问」和「桶本身」的生命周期并不同步：一个桶可能被多个团队、多个命名空间、以不同权限访问，凭证还需要能独立轮换和吊销。把它做成独立对象后，凭证可以随时间更新，而不必重建桶；也更符合 Kubernetes 里「权限是引用关系而非属性」的一贯做法。

## 自助服务

除了提供由 Kubernetes API 驱动的 bucket 管理，COSI 还希望让 DevOps 人员无需管理员介入即可自行供给和管理 bucket。这进一步帮助研发团队缩短周转时间、加快上市速度。

COSI 的做法是把 bucket 供给的步骤划分给两类角色：管理员（admin）和集群运维（cluster operator）。管理员负责制定关于 bucket 如何供给、访问如何获得的大范围策略与限制；集群运维则可以在管理员设定的限制内自由创建和使用 bucket。

例如，集群运维可以使用一条管理员策略，把可供给的最大容量限制为 100GB，开发者就能在这个上限内创建 bucket 并存储数据。访问凭证同理：管理员可以限制谁可以访问哪些 bucket，开发者则可以访问所有分配给他们的 bucket。

## 可移植性

COSI 的第三个目标是在 bucket 管理上实现厂商中立。COSI 支持两类可移植性：

- 跨集群（Cross Cluster）
- 跨厂商（Cross Provider）

跨集群可移植是指在一个集群中供给的 bucket 可以在另一个集群中使用。只有当对象存储后端本身从两个集群都可访问时，这一条才成立。

跨厂商可移植是指让组织或团队能够无缝地从一个对象存储厂商迁移到另一个，且无需改动应用定义（PodTemplate、StatefulSet、Deployment 等）。只有在源与目标厂商使用同一份数据时，这才能做到。

*COSI 不处理数据迁移，因为这超出了它的范围。如果在厂商之间迁移的同时还需要搬迁数据，就必须采取其他措施来保证数据可用性。*

## 下一步

出色的 sig-storage-cosi 社区为把 COSI 标准推进到 alpha 状态付出了很多努力。我们期待看到大量厂商接入、编写 COSI driver 并成为 COSI 兼容产品。

我们想为 COSI bucket 增加更多认证机制，正在设计更高级的 bucket 共享原语、多集群 bucket 管理等等。前方还有大量好点子和机会！

请关注后续进展，如果有任何问题、意见或建议：

- 在 Kubernetes [Slack 的 #sig-storage-cosi](https://kubernetes.slack.com/archives/C017EGC1C6N) 频道和我们交流
- 参加我们的 [Zoom 会议](https://zoom.us/j/614261834?pwd=Sk1USmtjR2t0MUdjTGVZeVVEV1BPQT09)，每周四太平洋时间 10:00
- 参与 [bucket API 提案 PR](https://github.com/kubernetes/enhancements/pull/2813)，贡献你的想法与建议

---

## 总结

- **它补的是「对象存储没有 CSI」这个缺口**：Bucket / BucketClaim / BucketClass 就是对象存储版的 PV / PVC / SC，迁移应用时改的是引用，不是数据路径。
- **组件职责是单向的**：Controller Manager 只处理 API 对象，Sidecar 只做协议翻译，Driver 才接触厂商 API。因此集群里装一个 Controller Manager 就够，接入 N 个厂商只是多装 N 个 driver。
- **自助服务靠 BucketClass 兜底**：管理员把容量上限、访问策略写进集群级对象，DevOps 在命名空间内自助申请；权限靠 RBAC，配额靠策略，二者不混在一起。
- **「可移植」有两层含义，且都有前提**：跨集群要求后端可达，跨厂商要求数据路径 API 一致（都讲 S3 API 才行）。
- **它不是数据搬运工**：COSI 只管桶的生命周期和访问凭证，数据迁移仍需外部工具，别指望换厂商时它能帮你搬对象。
- **v1.25 是 alpha**：API 还有可能变化，生产环境要等它继续演进。

一句话概括：COSI 把「建桶、授权、发凭证」从控制台操作变成了可声明的 Kubernetes 资源，但并没有改变对象存储本身的数据通路。
