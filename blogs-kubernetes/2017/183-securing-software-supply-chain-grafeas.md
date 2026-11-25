# 用 Grafeas 保护软件供应链

> 原文标题：Securing Software Supply Chain with Grafeas
> 原文链接：https://kubernetes.io/blog/2017/11/securing-software-supply-chain-grafeas/
> 发布日期：2017-11-03
> 原文作者：Kelsey Hightower（Google）、Sandra Guo（Google）

---

## 核心要点

- Grafeas 是 Google 与合作伙伴在 2017 年 10 月 12 日发布的**开源元数据 API**，让 build、审计、合规工具通过同一个接口交换容器镜像的元数据。
- 数据模型分两层：**note** 描述「需要什么样的证明」（签名权威、规则），**occurrence** 记录「某个镜像实际满足了吗」，occurrence 的 `resourceUrl` 绑定镜像 digest。
- 部署侧靠 **Kritis** 实现准入控制：没有匹配签名就直接拒绝创建 Pod，报错为 `No matched signatures for container image`。
- 文中演示了完整的五步闭环：生成 GPG 密钥 → 无证明部署被拒 → 对 digest 签名 → 把 `pgpSignedAttestation` 写入 Grafeas → 同一份清单部署成功。
- 这个 demo 不是完整的 Kritis 实现：真正的 Kritis 还提供工作流强制、多签名权威（multi-authority signing）、breakglass 部署等能力。
- Kritis 的托管 alpha 版本叫 **Binary Authorization**，当时已在 Google Container Engine 上提供，后续会面向更广泛的用户开放。

## 导读

软件供应链的老问题是：镜像跑起来了，但没人能证明它是「按流程产出的那个镜像」。Grafeas 的解法是把 CI/CD 各环节产生的元数据收进一个中心化的 API，让「谁在什么时候、用什么密钥、为哪个 digest 做了担保」变成可查询的事实，而不是散落在各个流水线工具里。Kubernetes 侧则由 Kritis 在准入阶段读取这些事实并做决策，形成「元数据集中 + 部署时强制」的闭环。文章用 PaymentProcessor 这个两容器的支付应用走了一遍完整 demo，重点在演示「无证明 → 被拒 → 补证明 → 放行」这个因果链。读完你会理解为什么供应链安全的第一步不是加密，而是先把元数据集中起来。

---

Kubernetes 已经演进到能支撑越来越复杂的应用类型，并由此推动了两个行业趋势：混合云与微服务。随着生产环境复杂度上升，客户——尤其是企业客户——要求有更好的方式来管理软件供应链，希望能对生产部署有更集中的可见性与控制力。

2017 年 10 月 12 日，Google 与合作伙伴[宣布](https://cloudplatform.googleblog.com/2017/10/introducing-grafeas-open-source-api-.html)了 Grafeas：一项开源倡议，目标是定义现代软件供应链审计与治理的最佳实践。有了 Grafeas（希腊语意为「书记员」），开发者可以把 CI/CD 流水线的各个组件接入一个中心化的可信来源，用于追踪与执行策略。Google 同时也在开发 [Kritis](https://github.com/Grafeas/Grafeas/blob/master/case-studies/binary-authorization.md)（希腊语意为「法官」），让 DevOps 团队可以基于存储在 Grafeas 中的元数据与证明（attestation）来执行部署时的镜像策略。

Grafeas 让构建、审计与合规工具能够通过一个中心化 API 交换关于容器镜像的完整元数据，从而执行那些对软件供应过程提供集中控制的策略。

![原文配图](https://2.bp.blogspot.com/-TDD4slMA7gg/WfzDeKVLr2I/AAAAAAAAAGw/dhfWOrCMdmogSNhGr5RrA2ovr02K5nn8ACK4BGAYYCw/s1600/Screen%2BShot%2B2017-11-03%2Bat%2B12.28.13%2BPM.png)

把这些环节连起来看，写入侧与校验侧的组件关系如下图：

{{< figure src="/images/posts/kubernetes/183-securing-software-supply-chain-grafeas/01-grafeas-flow.svg" caption="Grafeas 扮演单一事实源：CI/CD 侧写入 note 与 occurrence，部署侧的 admission webhook（Kritis）在准入时按 image digest 回查签名，再决定创建 Pod 还是拒绝。" >}}

## 示例应用：PaymentProcessor

我们来看一个简单的应用 *PaymentProcessor*：它读取、处理并更新数据库中存储的支付信息。这个应用由两个容器组成——一个标准的 ruby 容器，加上自定义逻辑。

由于支付数据本身的敏感性，开发团队和 DevOps 团队非常希望确保代码满足特定的安全与合规要求，并且对代码的来源（provenance）有详细的记录。CI/CD 中确实有若干阶段在验证 PaymentProcessor 发布版本的质量，但没有任何便捷的方式能集中查看、管理这些信息：

![原文配图](https://1.bp.blogspot.com/-WeI6zpGd42A/WfzDkkIonFI/AAAAAAAAAG4/wKUaNaXYvaQ-an9p4_9T9J3EQB_zHkRXwCK4BGAYYCw/s1600/Screen%2BShot%2B2017-11-03%2Bat%2B12.28.23%2BPM.png)

## 对 PaymentProcessor 代码的可见性与治理

Grafeas 提供 API，让客户能集中管理由各 CI/CD 组件产生的元数据，并通过 Kritis 的实现来执行部署时的策略。

![原文配图](https://4.bp.blogspot.com/-SRMfm5z606M/WfzDpHqlz-I/AAAAAAAAAHA/y2suaInhr9E0hU0u78PacBT_kZj2D7DKgCK4BGAYYCw/s1600/Screen%2BShot%2B2017-11-03%2Bat%2B12.28.34%2BPM.png)

我们来看一个基础示例：用一条演示用的验证流水线，展示 Grafeas 如何为 PaymentProcessor 应用提供部署时的控制。

假设某个 PaymentProcessor 镜像已经构建完成并推送到 Google Container Registry。这个示例用 `gcr.io/exampleApp/PaymentProcessor` 容器做测试。作为 QA 工程师，你希望创建一份证明，为这个镜像在生产环境的使用背书。我们不去信任 `0.0.1` 这样的镜像 tag——它之后可能被复用并指向另一个镜像——而是信任镜像 digest，这样证明就能锚定到完整的镜像内容上。

**1. 准备环境**

生成签名密钥：

```
gpg --quick-generate-key --yes qa_bob@example.com
```

导出镜像签名者的公钥：

```
gpg --armor --export image.signer@example.com > ${GPG_KEY_ID}.pub
```

通过 Grafeas API 创建 `qa` 这个 AttestationAuthority note：

```
curl -X POST \
  "http://127.0.0.1:8080/v1alpha1/projects/image-signing/notes?noteId=qa" \
  -d @note.json
```

为准入控制创建 Kubernetes ConfigMap，并存入 QA 签名者的公钥：

```
kubectl create configmap image-signature-webhook \
  --from-file ${GPG_KEY_ID}.pub

kubectl get configmap image-signature-webhook -o yaml
```

再配置一个准入控制 webhook，要求部署时必须带 QA 签名：

```
kubectl apply -f kubernetes/image-signature-webhook.yaml
```

**2. 试一次没有 QA 证明的部署**

在镜像还没被 QA 认证之前，尝试在 `paymentProcessor.ymal` 里运行它：

```
kubectl apply -f pods/nginx.yaml
```

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: payment
spec:
  containers:
    - name: payment
      image: "gcr.io/hightowerlabs/payment@sha256:aba48d60ba4410ec921f9d2e8169236c57660d121f9430dc9758d754eec8f887"
```

创建 paymentProcessor pod：

```
kubectl apply -f pods/paymentProcessor.yaml
```

可以看到 paymentProcessor pod 并没有被创建，返回的是下面这个错误：

```
The  "" is invalid: : No matched signatures for container image: gcr.io/hightowerlabs/payment@sha256:aba48d60ba4410ec921f9d2e8169236c57660d121f9430dc9758d754eec8f887
```

**3. 创建镜像签名**

假设镜像 digest 保存在 `Image-digest.txt` 里，对 digest 签名：

```
gpg -u qa_bob@example.com \
  --armor \
  --clearsign \
  --output=signature.gpg \
  Image-digest.txt
```

**4. 把签名上传到 Grafeas API**

用签名生成一条 `pgpSignedAttestation` occurrence：

```
cat > occurrence.json <<EOF
{
  "resourceUrl": "$(cat image-digest.txt)",
  "noteName": "projects/image-signing/notes/qa",
  "attestation": {
    "pgpSignedAttestation": {
       "signature": "$(cat signature.gpg)",
       "contentType": "application/vnd.gcr.image.url.v1",
       "pgpKeyId": "${GPG_KEY_ID}"
    }
  }
}
EOF
```

通过 Grafeas API 上传这条证明：

```
curl -X POST \
  'http://127.0.0.1:8080/v1alpha1/projects/image-signing/occurrences' \
  -d @occurrence.json
```

**5. 在生产部署时验证 QA 证明**

现在 Grafeas API 里已经有正确的证明，再次尝试运行 `paymentProcessor.ymal` 里的镜像：

```
kubectl apply -f pods/paymentProcessor.yaml

pod "PaymentProcessor" created
```

有了证明之后，执行条件满足，pod 就被创建出来了。

更多细节见这份 [Grafeas 教程](https://github.com/kelseyhightower/grafeas-tutorial)。

> 💡 **译注**：为什么非要绕一层 note / occurrence，而不是直接往镜像上打标签？因为「策略」和「事实」的变更节奏不同。note（AttestationAuthority）是运维侧的规矩——「这个项目要求由 `qa` 这个权威来签名」，写一次基本不动；occurrence 是被构建过程不断追加的事实——「镜像 X 在此时被 `qa` 用密钥 K 签过」。把两者拆开，才能在不改历史记录的前提下调整策略，也才能让多个流水线并发写事实而不互相打断。同理，`resourceUrl` 必须指向 digest 而不是 tag：tag 是可变的指针，签一个会漂移的目标等于没签。

## 小结

上面的 demo 展示了如何把软件供应链接入 Grafeas，从而获得对生产部署的可见性与控制。不过，这个演示用的验证流水线本身并不是完整的 Kritis 实现。除了基础的准入控制，Kritis 还额外支持工作流强制（workflow enforcement）、多签名权威签名（multi-authority signing）、breakglass 部署等。更多细节可以读 [Kritis 白皮书](https://github.com/Grafeas/Grafeas/blob/master/case-studies/binary-authorization.md)。团队正在积极开发完整的开源实现，也非常期待你的反馈。

此外，Kritis 的托管 alpha 实现——Binary Authorization——已经在 Google Container Engine 上提供，不久会面向更广泛的用户开放。

Google、JFrog 以及其他合作伙伴联合起来创建了 Grafeas，依据是我们在为内部与企业客户构建安全、大规模、复杂微服务部署时积累的共同经验。Grafeas 是一次全行业范围的社区协作。

想进一步了解 Grafeas 并为项目做贡献：

- 注册 JFrog 与 Google 的 webinar [[点这里](https://leap.jfrog.com/WN2017-ImplementingaSingleSourceofTruthinaHybridCloudWorld_RegistrationPage.html)]
- 现在就试用 Grafeas 并加入 GitHub 项目：<https://github.com/grafeas>
- 试试 Grafeas demo 与教程：<https://github.com/kelseyhightower/grafeas-tutorial>
- 参加 Shopify 在[十二月 KubeCon](https://kccncna17.sched.com/event/CU83/securing-shopifys-paas-on-gke-i-jonathan-pulsifer-shopify) 上的演讲
- 如果你想了解我们即将发布的版本，或想和我们聊聊集成的可能性，请填写[[这份表单](https://docs.google.com/forms/d/e/1FAIpQLSdr8kDTkAkml5f9TW_kzz06C0s0QuV_sWYzHC7NM90F5CZ2bQ/viewform)]
- 文档与示例见 [grafeas.io](https://grafeas.io/)
  希望你能加入我们！
  —— Grafeas 团队

---

## 总结

- **供应链安全的起点是把元数据集中。** 在 Grafeas 之前，签名、扫描结果、构建来源分散在 Jenkins、镜像仓库、审计系统里，彼此不可查询；集中到一个带统一 schema 的 API 之后，「这个 digest 有没有被签过」才变成一个可以用一行查询回答的问题。
- **note / occurrence 的分层是关键设计。** note 是策略（谁有权签、签什么），occurrence 是不可变的事实记录；两者分离才能让策略演进与历史审计同时成立。
- **签 digest，不要签 tag。** 这是全文最实操的一条：tag 可被重新指向，digest 由内容算出，只有后者能让证明真正锚定镜像内容。
- **强制点在准入控制，而不是流水线。** 流水线可以绕过（直接 `kubectl apply`），准入 webhook 不能；把校验放在 API server 的准入阶段，才对所有部署路径生效。
- **demo 与产品的边界要说清。** 文中那条验证流水线只演示了基础准入控制，多权威签名、breakglass 部署、工作流强制都在完整 Kritis 里——评估能否用于生产时，别把 demo 的能力当成上限。
