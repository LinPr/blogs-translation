# 在 CRI 运行时内部校验容器镜像签名

> 原文标题：Verifying Container Image Signatures Within CRI Runtimes
> 原文链接：https://kubernetes.io/blog/2023/06/29/container-image-signature-verification/
> 发布日期：2023-06-29
> 原文作者：Sascha Grunert

---

## 核心要点

- Kubernetes 社区自 v1.24 起签名镜像产物，v1.26 时对应增强从 Alpha 升到 Beta，把签名范围扩展到二进制产物；第三方项目也纷纷跟进。
- 基于准入控制器的方案（如 sigstore policy-controller）简单但存在**信任分离问题**：做准入的节点未必是拉镜像的节点，控制器被攻破则全集群策略失效。
- CRI-O **v1.28** 将在容器运行时内部原生支持镜像签名校验，策略来自 `policy.json`，镜像落地前就被拒绝。
- 校验失败会以新的 `SignatureValidationFailed` 错误码暴露到 kubectl 的 Pod 状态里（Kubernetes v1.28 起），无需第三方组件即可定位。
- 两个边界情况：kubelet 只在镜像**本地不存在**时才触发拉取（跨 namespace 策略会被绕过）；容器创建时 CRI 传入的是已解析的 image ID 而非用户写的引用，因此需要 CRI 侧改动配合。

## 导读

镜像签名「有签名」和「校验签名」是两件事，而校验放在哪儿决定了安全边界画在哪儿。放在准入控制器里实现最省事，但校验者与拉取者不是同一个实例，一旦这个中心失守，全集群的策略就一起失效。这篇文章把校验点下沉到 CRI 运行时（以 CRI-O v1.28 为例），解释了它的实现机制：读 `policy.json`、比对身份字段、用 fulcio/rekor 的公钥验签，失败则直接拒绝拉取。文中还诚实地列出了两个尚未解决的角落：kubelet 的「镜像已存在就不拉」与 CRI 在创建容器时不传原始镜像引用。读完你会清楚这套机制的能力边界，以及为什么「下沉到运行时」之后，策略分发反而成了新问题。

---

Kubernetes 社区从 v1.24 起就在为基于容器镜像的产物做签名。当[对应的增强提案](https://github.com/kubernetes/enhancements/issues/3031)在 v1.26 从 `alpha` 晋级到 `beta`、为二进制产物引入签名之后，其他项目也跟随这一做法，为自己的发行版提供镜像签名。这意味着它们要么在自己的 CI/CD 流水线里生成签名（例如使用 GitHub actions），要么依赖 Kubernetes 的[镜像晋级（image promotion）](https://github.com/kubernetes-sigs/promo-tools/blob/e2b96dd/docs/image-promotion.md)流程——通过向 [k/k8s.io](https://github.com/kubernetes/k8s.io/tree/4b95cc2/k8s.gcr.io) 仓库提 PR 来自动为镜像签名。使用该流程的前提是项目属于 `kubernetes` 或 `kubernetes-sigs` GitHub 组织，这样才可以使用社区基础设施把镜像推入 staging bucket。

假设某个项目现在会产出带签名的容器镜像产物，那么该如何真正校验这些签名？可以像 [Kubernetes 官方文档](https://kubernetes.io/docs/tasks/administer-cluster/verify-signed-artifacts/#verifying-image-signatures)所述那样手工校验。这个做法的问题在于完全没有自动化，只适合测试用途。在生产环境中，[sigstore policy-controller](https://docs.sigstore.dev/policy-controller/overview) 这类工具可以帮助实现自动化。这些工具通过 [Custom Resource Definitions (CRD)](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/) 以及内建的[准入控制器与 webhook](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/) 提供了更高层的 API 来校验签名。

基于准入控制器的校验，其一般使用流程是：

![两种校验位置的本质差异在「谁校验」：准入控制器由集群内的中心实例校验，运行时由真正拉取镜像的那个实例校验；后者把信任边界收敛到了节点本地。](/images/posts/kubernetes/520-container-image-signature-verification/01-two-approaches.svg)

这种架构的一大优点是简单：集群内的单个实例在任何镜像拉取发生之前就完成了签名校验，而镜像拉取是由 kubelet 在节点上的容器运行时里发起的。但这个优点也带来了隔离性问题：应当拉取该容器镜像的节点，未必就是执行准入的节点。这意味着如果该控制器被攻破，集群范围的策略执行将不再可能。

解决这个问题的一种办法，是把策略评估直接放进[容器运行时接口（CRI）](https://kubernetes.io/docs/concepts/architecture/cri)兼容的容器运行时里。运行时直接连接节点上的 [kubelet](https://kubernetes.io/docs/reference/command-line-tools-reference/kubelet/)，并完成所有诸如拉取镜像这类任务。[CRI-O](https://github.com/cri-o/cri-o) 就是这类可用运行时之一，它将在 v1.28 中提供对容器镜像签名校验的完整支持。

它是怎么工作的？CRI-O 会读取一个名为 [`policy.json`](https://github.com/containers/image/blob/b3e0ba2/docs/containers-policy.json.5.md#sigstoresigned) 的文件，其中包含为容器镜像定义的全部规则。例如，你可以定义一条策略，只允许对 `quay.io/crio/signed` 的任意 tag 或 digest 使用已签名镜像：

```
{
  "default": [{ "type": "reject" }],
  "transports": {
    "docker": {
      "quay.io/crio/signed": [
        {
          "type": "sigstoreSigned",
          "signedIdentity": { "type": "matchRepository" },
          "fulcio": {
            "oidcIssuer": "https://github.com/login/oauth",
            "subjectEmail": "sgrunert@redhat.com",
            "caData": "LS0tLS1CRUdJTiBDRVJUSUZJQ0FURS0tLS0tCk1JSUI5ekNDQVh5Z0F3SUJBZ0lVQUxaTkFQRmR4SFB3amVEbG9Ed3lZQ2hBTy80d0NnWUlLb1pJemowRUF3TXcKS2pFVk1CTUdBMVVFQ2hNTWMybG5jM1J2Y21VdVpHVjJNUkV3RHdZRFZRUURFd2h6YVdkemRHOXlaVEFlRncweQpNVEV3TURjeE16VTJOVGxhRncwek1URXdNRFV4TXpVMk5UaGFNQ294RlRBVEJnTlZCQW9UREhOcFozTjBiM0psCkxtUmxkakVSTUE4R0ExVUVBeE1JYzJsbmMzUnZjbVV3ZGpBUUJnY3Foa2pPUFFJQkJnVXJnUVFBSWdOaUFBVDcKWGVGVDRyYjNQUUd3UzRJYWp0TGszL09sbnBnYW5nYUJjbFlwc1lCcjVpKzR5bkIwN2NlYjNMUDBPSU9aZHhleApYNjljNWlWdXlKUlErLHowNXlpK1VGM3VCV0FsSHBpUzVzaDArSDJHSEU3U1hyazFFQzVtMVRyMTlMOWdnOTJqCll6QmhNQTRHQTFVZER3RUIvd1FFQXdJQkJqQVBCZ05WSFJNQkFmOEVCVEFEQVFIL01CMEdBMVVkRGdRV0JCUlkKd0I1ZmtVV2xacWw2ekpDaGt5TFFLc1hGK2pBZkJnTlZIU01FR0RBV2dCUll3QjVma1VXbFpxbDZ6SkNoa3lMUQpLc1hGK2pBS0JnZ3Foa2pPUFFRREF3TnBBREJtQWpFQWoxbkhlWFpwKzEzTldCTmErRURzRFA4RzFXV2cxdENNCldQL1dIUHFwYVZvMGpoc3dlTkZaZ1NzMGVFN3dZSTRxQWpFQTJXQjlvdDk4c0lrb0YzdlpZZGQzL1Z0V0I1YjkKVE5NZWE3SXgvc3RKNVRmY0xMZUFCTEU0Qk5KT3NRNHZuQkhKCi0tLS0tRU5EIENFUlRJRklDQVRFLS0tLS0="
          },
          "rekorPublicKeyData": "LS0tLS1CRUdJTiBQVUJMSUMgS0VZLS0tLS0KTUZrd0V3WUhLb1pJemowQ0FRWUlLb1pJemowREFRY0RRZ0FFMkcyWSsydGFiZFRWNUJjR2lCSXgwYTlmQUZ3cgprQmJtTFNHdGtzNEwzcVg2eVlZMHp1ZkJuaEM4VXIvaXk1NUdoV1AvOUEvYlkyTGhDMzBNOStSWXR3PT0KLS0tLS1FTkQgUFVCTElDIEtFWS0tLS0tCg=="
        }
      ]
    }
  }
}
```

要让 CRI-O 以该策略作为全局唯一事实来源启动：

```
> sudo crio --log-level debug --signature-policy ./policy.json
```

现在 CRI-O 就能在拉取镜像的同时校验其签名。可以借助 [`crictl` (cri-tools)](https://github.com/kubernetes-sigs/cri-tools) 来完成，例如：

```
> sudo crictl -D pull quay.io/crio/signed
DEBU[…] get image connection
DEBU[…] PullImageRequest: &PullImageRequest{Image:&ImageSpec{Image:quay.io/crio/signed,Annotations:map[string]string{},},Auth:nil,SandboxConfig:nil,}
DEBU[…] PullImageResponse: &PullImageResponse{ImageRef:quay.io/crio/signed@sha256:18b42e8ea347780f35d979a829affa178593a8e31d90644466396e1187a07f3a,}
Image is up to date for quay.io/crio/signed@sha256:18b42e8ea347780f35d979a829affa178593a8e31d90644466396e1187a07f3a
```

CRI-O 的调试日志也会表明签名已成功验证：

```
DEBU[…] IsRunningImageAllowed for image docker:quay.io/crio/signed:latest
DEBU[…]  Using transport "docker" specific policy section quay.io/crio/signed
DEBU[…] Reading /var/lib/containers/sigstore/crio/signed@sha256=18b42e8ea347780f35d979a829affa178593a8e31d90644466396e1187a07f3a/signature-1
DEBU[…] Looking for sigstore attachments in quay.io/crio/signed:sha256-18b42e8ea347780f35d979a829affa178593a8e31d90644466396e1187a07f3a.sig
DEBU[…] GET https://quay.io/v2/crio/signed/manifests/sha256-18b42e8ea347780f35d979a829affa178593a8e31d90644466396e1187a07f3a.sig
DEBU[…] Content-Type from manifest GET is "application/vnd.oci.image.manifest.v1+json"
DEBU[…] Found a sigstore attachment manifest with 1 layers
DEBU[…] Fetching sigstore attachment 1/1: sha256:8276724a208087e73ae5d9d6e8f872f67808c08b0acdfdc73019278807197c45
DEBU[…] Downloading /v2/crio/signed/blobs/sha256:8276724a208087e73ae5d9d6e8f872f67808c08b0acdfdc73019278807197c45
DEBU[…] GET https://quay.io/v2/crio/signed/blobs/sha256:8276724a208087e73ae5d9d6e8f872f67808c08b0acdfdc73019278807197c45
DEBU[…]  Requirement 0: allowed
DEBU[…] Overall: allowed
```

下图是这条链路各角色的位置：

![CRI-O 在 PullImage 路径上拦截：先读本地策略，再从 registry 取镜像与其 sigstore 附件，最后用策略里内嵌的 fulcio 证书与 rekor 公钥在本地完成验签——信任锚随策略一起下发，不依赖集群内第三方服务。](/images/posts/kubernetes/520-container-image-signature-verification/02-verify-chain.svg)

策略里定义的所有字段，如 `oidcIssuer` 与 `subjectEmail`，都必须匹配，而 `fulcio.caData` 与 `rekorPublicKeyData` 是来自上游 [fulcio (OIDC PKI)](https://github.com/sigstore/fulcio) 与 [rekor（透明日志）](https://github.com/sigstore/rekor) 实例的公钥。

这意味着，如果你现在把策略里的 `subjectEmail` 改成无效值，例如 `wrong@mail.com`：

```
> jq '.transports.docker."quay.io/crio/signed"[0].fulcio.subjectEmail = "wrong@mail.com"' policy.json > new-policy.json
> mv new-policy.json policy.json
```

然后删除本地已存在的镜像：

```
> sudo crictl rmi quay.io/crio/signed
```

现在再拉取镜像，CRI-O 就会报错说要求的邮箱不对：

```
> sudo crictl pull quay.io/crio/signed
FATA[…] pulling image: rpc error: code = Unknown desc = Source image rejected: Required email wrong@mail.com not found (got []string{"sgrunert@redhat.com"})
```

也可以用一个未签名的镜像来测试该策略。为此需要把键 `quay.io/crio/signed` 改成类似 `quay.io/crio/unsigned`：

```
> sed -i 's;quay.io/crio/signed;quay.io/crio/unsigned;' policy.json
```

如果此时拉取该容器镜像，CRI-O 会报错说不存在对应的签名：

```
> sudo crictl pull quay.io/crio/unsigned
FATA[…] pulling image: rpc error: code = Unknown desc = SignatureValidationFailed: Source image rejected: A signature was required, but no signature exists
```

需要强调的是，CRI-O 会把签名中的 `.critical.identity.docker-reference` 字段与镜像仓库做匹配。例如，如果你校验镜像 `registry.k8s.io/kube-apiserver-amd64:v1.28.0-alpha.3`，那么对应的 `docker-reference` 应当是 `registry.k8s.io/kube-apiserver-amd64`：

```
> cosign verify registry.k8s.io/kube-apiserver-amd64:v1.28.0-alpha.3 \
    --certificate-identity krel-trust@k8s-releng-prod.iam.gserviceaccount.com \
    --certificate-oidc-issuer https://accounts.google.com \
    | jq -r '.[0].critical.identity."docker-reference"'
…

registry.k8s.io/kubernetes/kube-apiserver-amd64
```

Kubernetes 社区引入了 `registry.k8s.io` 作为多个 registry 的代理镜像。在 [kpromo v4.0.2](https://github.com/kubernetes-sigs/promo-tools/releases/tag/v4.0.2) 发布之前，镜像签名记录的是实际的镜像源，而不是 `registry.k8s.io`：

```
> cosign verify registry.k8s.io/kube-apiserver-amd64:v1.28.0-alpha.2 \
    --certificate-identity krel-trust@k8s-releng-prod.iam.gserviceaccount.com \
    --certificate-oidc-issuer https://accounts.google.com \
    | jq -r '.[0].critical.identity."docker-reference"'
…

asia-northeast2-docker.pkg.dev/k8s-artifacts-prod/images/kubernetes/kube-apiserver-amd64
```

把 `docker-reference` 改成 `registry.k8s.io` 让终端用户更容易校验签名，因为他们无从了解底层使用的基础设施。为镜像签名设置 identity 的功能也已经通过 `sign --sign-container-identity` 参数加到 [cosign](https://github.com/sigstore/cosign/pull/2984) 中，并将随其下一个版本发布。

Kubernetes 的镜像拉取错误码 `SignatureValidationFailed` [最近被加入 Kubernetes](https://github.com/kubernetes/kubernetes/pull/117717)，将从 v1.28 起可用。该错误码让终端用户可以直接从 kubectl CLI 理解镜像拉取失败的原因。例如，如果你让 CRI-O 与 Kubernetes 一起运行，并使用要求 `quay.io/crio/unsigned` 必须签名的策略，那么这样的 Pod 定义：

```
apiVersion: v1
kind: Pod
metadata:
  name: pod
spec:
  containers:
    - name: container
      image: quay.io/crio/unsigned
```

在应用该 Pod manifest 时会触发 `SignatureValidationFailed` 错误：

```
> kubectl apply -f pod.yaml
pod/pod created
```

```
> kubectl get pods
NAME   READY   STATUS                      RESTARTS   AGE
pod    0/1     SignatureValidationFailed   0          4s
```

```
> kubectl describe pod pod | tail -n8
  Type     Reason     Age                From               Message
  ----     ------     ----               ----               -------
  Normal   Scheduled  58s                default-scheduler  Successfully assigned default/pod to 127.0.0.1
  Normal   BackOff    22s (x2 over 55s)  kubelet            Back-off pulling image "quay.io/crio/unsigned"
  Warning  Failed     22s (x2 over 55s)  kubelet            Error: ImagePullBackOff
  Normal   Pulling    9s (x3 over 58s)   kubelet            Pulling image "quay.io/crio/unsigned"
  Warning  Failed     6s (x3 over 55s)   kubelet            Failed to pull image "quay.io/crio/unsigned": SignatureValidationFailed: Source image rejected: A signature was required, but no signature exists
  Warning  Failed     6s (x3 over 55s)   kubelet            Error: SignatureValidationFailed
```

整体行为提供了更贴近 Kubernetes 原生的体验，不再依赖集群内安装第三方软件。

还有几个边界情况需要考虑：比如，你想像 policy-controller 那样按 namespace 允许不同策略怎么办？好消息是，CRI-O 在 v1.28 中有一个新特性！CRI-O 将支持 `--signature-policy-dir` / `signature_policy_dir` 选项，用于定义按 Pod namespace 分隔的签名策略的根路径。这意味着 CRI-O 会查找该路径并拼装出形如 `<SIGNATURE_POLICY_DIR>/<NAMESPACE>.json` 的策略文件，若存在则在拉取镜像时使用。如果在拉取镜像时没有提供 Pod namespace（[通过 sandbox 配置](https://github.com/kubernetes/cri-api/blob/e5515a5/pkg/apis/runtime/v1/api.proto#L1448)），或拼装出的路径不存在，则回退使用 CRI-O 的全局策略。

另一个边界情况对容器运行时内正确的签名校验至关重要：kubelet 只在镜像本地磁盘上**尚不存在**时才发起镜像拉取。这意味着 Kubernetes namespace A 中一条宽松的策略可以允许某镜像被拉取，而 namespace B 却无法执行自己的策略——因为该镜像已经存在于节点上了。最后，CRI-O 不仅要在拉取镜像时校验策略，还要在创建容器时校验。这让事情变得更复杂一些，因为 CRI 在创建容器时并不会真正传递用户指定的镜像引用，而是一个已解析的 image ID 或 digest。对 [CRI 的一处小改动](https://github.com/kubernetes/kubernetes/pull/118652)可以帮助解决这个问题。

> 💡 **译注**：为什么「镜像已存在就不拉取」会成为安全漏洞？因为签名校验的触发点是**拉取**，而 kubelet 的判断依据是「本地有没有这个镜像」。于是在多租户节点上，namespace A 用宽松策略把镜像拉进节点之后，namespace B 再引用同一个镜像时根本不会触发拉取，也就永远不会走到校验逻辑——策略在此刻形同虚设。这就是文中为什么坚持「创建容器时也要校验」，以及为什么需要 CRI 把原始镜像引用传下来：只有拿到用户写的那个引用，才能重新按 namespace B 的策略评估一次。这也说明，把校验下沉到运行时并不自动更安全，触发点的覆盖度才是关键。

现在既然一切都发生在容器运行时内部，就需要有人维护和定义这些策略，才能围绕该特性提供良好的用户体验。policy-controller 的 CRD 很好用，但我们也可以设想集群内的一个 daemon 按 namespace 为 CRI-O 写入策略。那样任何额外的 hook 都变得多余，并且把校验镜像签名的职责移交给真正拉取镜像的那个实例。我曾[评估过](https://groups.google.com/g/kubernetes-sig-node/c/kgpxqcsJ7Vc/m/7X7t_ElsAgAJ)其他在原生 Kubernetes 中更好地校验容器镜像签名的可能路径，但没有找到适合原生 API 的方案。这意味着我认为 CRD 是正确的方向，但用户仍然需要一个真正提供该 CRD 的实例。

感谢阅读这篇博文！如果你有兴趣了解更多、提供反馈或寻求帮助，欢迎通过 [Slack (#crio)](https://kubernetes.slack.com/messages/crio) 或 [SIG Node 邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)直接联系我。

---

## 总结

- **校验位置决定信任边界**：准入控制器把校验集中在一处，简单但存在「校验者 ≠ 拉取者」的分离风险；CRI 运行时把校验放在唯一真正拉取镜像的实例上。
- **策略即信任锚**：`policy.json` 里内嵌了 fulcio 的 CA 证书与 rekor 公钥，校验不需要访问外部服务，也不需要集群内装第三方组件——这正是「原生体验」的来源。
- **`docker-reference` 必须与仓库匹配**：镜像经代理镜像（如 `registry.k8s.io`）分发时，签名里记录的 identity 若还是真实镜像源，校验就会失配；kpromo v4.0.2 之后才统一为 `registry.k8s.io`。
- **错误必须可定位**：`SignatureValidationFailed` 让失败原因直接出现在 `kubectl get pods` 的 STATUS 与 `describe` 事件里，而不是埋在节点日志中。
- **两个未决问题**：per-namespace 策略（`--signature-policy-dir`）解决了策略分发的第一半，但「镜像已存在则跳过拉取」与「CRI 创建容器时不传原始引用」仍需 CRI 侧改动，才能在创建容器时补做校验。
- 一句话：把校验下沉到运行时容易，难的是保证**每一次**使用镜像的路径都被校验覆盖到。
