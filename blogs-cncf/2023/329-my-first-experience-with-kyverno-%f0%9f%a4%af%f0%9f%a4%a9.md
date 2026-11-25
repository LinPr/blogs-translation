# 我的 Kyverno 初体验：🤯🤩

> 原文标题：My first experience with Kyverno: 🤯🤩
> 原文链接：https://www.cncf.io/blog/2023/03/07/my-first-experience-with-kyverno-%f0%9f%a4%af%f0%9f%a4%a9/
> 发布日期：2023-03-07
> 原文作者：Mathieu Benoit

---

## 核心要点

- Kyverno 用 Kubernetes 原生 YAML 写策略，不需要学一门新的编程语言；作者在 KubeCon NA 2022 和 Cloud Native SecurityCon 2023 上被真实用例「种草」后动手实操。
- 用 Kyverno CLI 可以完全脱离集群在本地验证策略，`kyverno apply` 能直接对一份 `Deployment` YAML 报错，非常适合接进 CI 流水线。
- Auto-Gen 规则是关键机制：策略只对 `Pod` 编写，但 `Deployment`、`ReplicaSet`、`Job`、`DaemonSet` 等 Pod Controller 会自动被同一规则覆盖。
- `background: true` 的 `ClusterPolicy` 会产出 PolicyReport，同时给出 `PASS` 与 `FAIL` 数量，方便确认策略的作用范围是否符合预期。
- `verifyImages` 可以强制所有镜像都带 Cosign 签名（实测 `no matching signatures` 会直接阻断部署），`context.apiCall` 则能查「某资源是否存在于命名空间」，例如要求每个 `Namespace` 至少有一个 `NetworkPolicy`。
- 策略可以打包成 OCI 镜像用 `kyverno oci push` / `kyverno pull` 分发，媒体类型为 `application/vnd.cncf.kyverno.policy.layer.v1+yaml`。

## 导读

这是一篇动手笔记，作者带着「到底值不值得用」的疑问，把 Kyverno 从零跑了一遍：写一条要求 `Pod` 必须带 `app.kubernetes.io/name` 标签的策略，先在本地用 CLI 验，再放进集群看 webhook 拦截，然后逐级加压到镜像签名校验、命名空间必须有 `NetworkPolicy`，最后把策略打成 OCI 镜像共享。文章最有价值的地方不是命令清单，而是它把「策略引擎在 Kubernetes 里到底插在哪一步」讲清楚了——准入阶段一旦拒绝，对象根本不会落库。如果你正在评估 OPA/Gatekeeper 之外的策略方案，这篇能给你一条可复现的对照路径。

---

我一直想（也觉得自己需要）试一试 [Kyverno](https://kyverno.io/)，多了解它一点。于是有了这篇。

参加 KubeCon NA 2022 时，我注意到了 [Kyverno 的成熟度与重要性](https://nirmata.com/2022/11/07/policy-governance-and-automation-crossed-the-chasm-at-kubecon-north-america-2022/)。客户、合作伙伴和社区分享的具体用例与进阶场景勾起了我的好奇心。最近的 [Cloud Native SecurityCon 2023](https://nirmata.com/2023/02/07/notes-from-cloud-native-securitycon-2023/) 也是同样的观感、同样的感受。

这篇博客里，我会分享自己的动手学习过程，演示如何：

- 创建一条策略，强制任何 `Pod` 都必须带有某个必需的标签
- 用 Kyverno CLI 在本地评估这条策略
- 在 Kubernetes 集群里评估这条策略
- 创建一条策略，强制任何容器镜像都必须用 Cosign 签名
- 创建一条策略，强制任何 `Namespace` 都必须有 `NetworkPolicy`
- 把策略打包成 OCI 镜像并分享

## 创建一条策略，强制任何 `Pod` 都必须带有必需标签

这一节，我们来创建一条策略，强制任何 `Pod` 都必须带有必需标签：`app.kubernetes.io/name`。

先为相关文件建一个专用目录：

```
mkdir -p policies
```

用 `enforce` 模式定义我们的第一条策略，要求任何 `Pods` 都必须有 `app.kubernetes.io/name` 标签：

```
cat <<EOF > policies/pod-require-name-label.yaml  
apiVersion: kyverno.io/v1  
kind: ClusterPolicy  
metadata:  
  name: pod-require-name-label  
spec:  
  validationFailureAction: Enforce  
  background: true  
  rules:  
  - name: check-for-name-label  
    match:  
      any:  
      - resources:  
          kinds:  
          - Pod  
    exclude:  
      any:  
      - resources:  
          namespaces:  
          - kube-system  
          - kyverno  
    validate:  
      message: "label 'app.kubernetes.io/name' is required"  
      pattern:  
        metadata:  
          labels:  
            app.kubernetes.io/name: "?*"  
EOF
```

*注意：这个例子里我们也演示了不希望这条策略在*`kube-system`*和*`kyverno`*命名空间里生效。*

Kyverno 有一个[策略库](https://kyverno.io/policies/)。这个库非常有用：既可以直接部署开箱即用的策略，也可以借鉴它们来写自己的自定义策略。

## 用 Kyverno CLI 在本地评估策略

这一节，我们用 Kyverno CLI 在本地评估这条策略。

先在本地定义一个缺少必需标签的 `Deployment`：

```
kubectl create deployment nginx \  
    --image=nginx \  
    --dry-run=client \  
    -o yaml > deploy-without-name-label.yaml
```

用 [Kyverno CLI](https://kyverno.io/docs/kyverno-cli) 在本地针对这个 `Deployment` 测试策略：

```
kyverno apply policies/ \  
    -r deploy-without-name-label.yaml
```

输出大致如下：

```
Applying 1 policy rule to 1 resource...  
  
policy pod-require-name-label -> resource default/Deployment/nginx failed:  
1. autogen-check-for-name-label: validation error: label 'app.kubernetes.io/name' is required. rule autogen-check-for-name-label failed at path /spec/template/metadata/labels/app.kubernetes.io/name/  
  
pass: 0, fail: 1, warn: 0, error: 0, skip: 2
```

哇，等一下！刚才发生了什么？！

我们只是用 [Kyverno CLI](https://kyverno.io/docs/kyverno-cli) 针对本地那个 `Deployment` 文件评估了策略。这个客户端让「不碰任何 Kubernetes 集群就能测试策略」变得非常方便 — 例如我们可以把这项测试接进持续集成（CI）流水线。

刚才还演示了另一个非常重要的概念：[Pod Controller 的 Auto-Gen 规则](https://kyverno.io/docs/writing-policies/autogen/)。在我们的例子里，策略是针对 `Pod` 定义的，但测试时我们拿一个 `Deployment` 定义去评估它。这个不合规的 `Deployment` 资源会被直接拦下。

下图展示了 Kyverno 在请求路径上的位置 — 策略是在对象落库前、由 admission webhook 求值的：

{{< figure src="/images/posts/cncf/329-my-first-experience-with-kyverno/01-admission-flow.svg"
    caption="Kyverno 的准入拦截链路：API Server 在 admission 阶段回调 Kyverno webhook，规则不通过则整个请求被拒，同时由 background 扫描生成 PolicyReport。" >}}

> 💡 **译注**：为什么「拦住请求」比「事后告警」更有价值？因为进入 etcd 的对象会立刻被控制器消费——`Deployment` 一旦落库，ReplicaSet 和 Pod 就开始创建，此时再补救意味着要清理已经跑起来的负载。准入阶段拦截相当于把校验点前移到「写操作提交之前」，代价是 webhook 必须高可用：Kyverno 不可用会直接阻塞集群的写路径，所以它默认以 `failurePolicy` 和独立命名空间的形式部署。

## 在 Kubernetes 集群里评估策略

这一节，我们在 Kubernetes 集群里评估这条策略。

在任意 Kubernetes 集群里[安装 Kyverno](https://kyverno.io/docs/installation/)。

部署一个缺少必需标签的 `Deployment`，后面还会用到：

```
kubectl create deployment nginx \  
    --image=nginx
```

部署刚才创建的策略：

```
kubectl apply \  
    -f policies/pod-require-name-label.yaml
```

再尝试部署一个缺少必需标签的 `Deployment`：

```
kubectl create deployment nginx2 \  
    --image=nginx
```

输出大致如下：

```
error: failed to create deployment: admission webhook "validate.kyverno.svc-fail" denied the request:   
  
policy Deployment/default/nginx2 for resource violation:   
pod-require-name-label:  
  autogen-check-for-name-label: 'validation error: label ''app.kubernetes.io/name''  
    is required. rule autogen-check-for-name-label failed at path /spec/template/metadata/labels/app.kubernetes.io/name/'
```

很好，任何 `Pod`（以及关联资源，如 `Deployment`、`ReplicaSet`、`Job`、`Daemonset` 等）都必须带这个必需标签，否则无法部署。

检查一下那个已有的、缺少必需标签的 `Deployment` 是否也会被报告出来：

```
kubectl get policyreport -A
```

输出大致如下：

```
NAMESPACE   NAME                          PASS   FAIL   WARN   ERROR   SKIP   AGE  
default     cpol-pod-require-name-label   0      2      0      0       0      5m40s
```

这个 [policy report](https://kyverno.io/docs/policy-reports/) 针对的是 `background: true` 的策略 —— 这也是任何策略的默认值。这里很有意思的一点是：我们不仅看到了 `FAIL` 的数量，还看到了 `PASS` 的数量。后者能帮我们确认策略的作用范围是否与配置一致。

想看更详细的错误信息，可以运行：

```
kubectl get policyreport cpol-pod-require-name-label \  
    -n default \  
    -o yaml
```

## 创建一条策略，强制任何容器镜像都必须用 Cosign 签名

这一节，我们来演示一个进阶场景：确保[部署到集群里的任何容器镜像都已用我们自己的签名通过 Cosign 签名](https://kyverno.io/docs/writing-policies/verify-images/)。

先从私有镜像仓库取一份 `nginx` 容器镜像来演示。我们使用 [ORAS CLI](https://oras.land/)：

```
PRIVATE_REGISTRY=FIXME  
oras cp docker.io/library/nginx:latest $PRIVATE_REGISTRY/nginx:latest
```

拿到这个镜像对应的 digest：

```
SHA=$(oras manifest fetch $PRIVATE_REGISTRY/nginx:latest \  
    --descriptor \  
    | jq -r .digest)
```

用 [Cosign](https://docs.sigstore.dev/cosign/overview/) 生成一对公私钥：

```
cosign generate-key-pair
```

用 Cosign 给容器镜像签名：

```
cosign sign \  
    --key cosign.key $PRIVATE_REGISTRY/nginx@$SHA
```

用 `enforce` 模式定义策略，要求任何 `Pods` 的容器镜像都具备相应的 Cosign 签名：

```
cat <<EOF > policies/container-images-need-to-be-signed.yaml  
apiVersion: kyverno.io/v1  
kind: ClusterPolicy  
metadata:  
  name: container-images-need-to-be-signed  
spec:  
  validationFailureAction: Enforce  
  background: true  
  rules:  
  - name: container-images-need-to-be-signed  
    match:  
      any:  
      - resources:  
          kinds:  
          - Pod  
    exclude:  
      any:  
      - resources:  
          namespaces:  
          - kube-system  
          - kyverno  
    verifyImages:  
      - imageReferences:  
        - "*"  
        attestors:  
        - count: 1  
          entries:  
          - keys:  
              secret:  
                name: cosign-public-key  
                namespace: default  
EOF
```

用我们 Cosign 签名对应的公钥创建配套的 `Secret`：

```
kubectl create secret generic cosign-public-key \  
    --from-file=cosign.pub
```

部署这条策略：

```
kubectl apply \  
    -f policies/container-images-need-to-be-signed.yaml
```

尝试部署一个容器镜像未按要求签名的 `Deployment`：

```
kubectl create deployment nginx2 \  
    --image=nginx
```

输出大致如下：

```
error: failed to create deployment: admission webhook "mutate.kyverno.svc-fail" denied the request:   
  
policy Deployment/default/nginx2 for resource violation:   
container-images-need-to-be-signed:  
  autogen-container-images-need-to-be-signed: |  
    failed to verify image docker.io/nginx:latest: .attestors[0].entries[0].keys: no matching signatures:
```

很好，任何 `Pod`（以及关联资源，如 `Deployment`、`ReplicaSet`、`Job`、`Daemonset` 等）的容器镜像都必须用 Cosign 签名，否则无法部署。

部署一个使用前面已签名镜像、并带上必需标签的 `Pod`：

```
kubectl run nginx3 \  
    --image $PRIVATE_REGISTRY/nginx@$SHA \  
    --labels app.kubernetes.io/name=nginx
```

成功了！恭喜！我们刚刚强制实施了「集群里部署的任何容器镜像都必须已签名」。

## 创建一条策略，强制任何 `Namespace` 都必须有 `NetworkPolicy`

Kubernetes 策略的另一个用例是检查某个资源是否存在于 `Namespace` 中。例如，我们想保证任何 `Namespace` 都至少有一个 `NetworkPolicy`。为此我们会[从 Kubernetes API Server 调用中获取变量](https://kyverno.io/docs/writing-policies/external-data-sources/#variables-from-kubernetes-api-server-calls)。

用 `audit` 模式定义策略，要求任何 `Namespace` 都至少有一个 `NetworkPolicy`：

```
cat <<EOF > policies/namespace-needs-networkpolicy.yaml  
apiVersion: kyverno.io/v1  
kind: ClusterPolicy  
metadata:  
  name: namespace-needs-networkpolicy  
spec:  
  validationFailureAction: Audit  
  background: true  
  rules:  
  - name: namespace-needs-networkpolicy  
    match:  
      any:  
      - resources:  
          kinds:  
          - Namespace  
    exclude:  
      any:  
      - resources:  
          namespaces:  
          - kube-system  
          - kube-node-lease  
          - kube-public  
          - kyverno  
    context:  
    - name: allnetworkpolicies  
      apiCall:  
        urlPath: "/apis/networking.k8s.io/v1/networkpolicies"  
        jmesPath: "items[].metadata.namespace"  
    validate:  
      message: "All Namespaces must have a NetworkPolicy."  
      deny:  
        conditions:  
          all:  
          - key: "{{request.object.metadata.name}}"  
            operator: AnyNotIn  
            value: "{{allnetworkpolicies}}"  
EOF
```

*小技巧：可以用这条命令测试那个 API 调用：*`kubectl get --raw /apis/networking.k8s.io/v1/networkpolicies | jq .items`。

检查已有的、缺少必需 `NetworkPolicy` 的 `default` `Namespace` 是否被报告出来：

```
kubectl get clusterpolicyreport -A
```

输出大致如下：

```
NAME                                 PASS   FAIL   WARN   ERROR   SKIP   AGE  
cpol-namespace-needs-networkpolicy   0      1      0      0       0      62s
```

想看更详细的错误信息，可以运行：

```
kubectl get clusterpolicyreport cpol-namespace-needs-networkpolicy \  
    -o yaml
```

## 把策略打包成 OCI 镜像并分享

我们再用一个 [Kyverno CLI](https://kyverno.io/docs/kyverno-cli) 的功能。

存储和分享策略的一种方式是放在 Git 仓库里。但另一个选择是存进 OCI 镜像仓库。Kyverno CLI 支持用我们的 OCI 仓库 `push` [和](https://kyverno.io/docs/kyverno-cli/#oci)`pull` [策略作为 OCI 镜像](https://kyverno.io/docs/kyverno-cli/#oci)。

把策略打包并推送到我们的 OCI 仓库：

```
kyverno oci push \  
    -i $PRIVATE_REGISTRY/policies:1 \  
    --policy policies/
```

查看 OCI 镜像 manifest：

```
oras manifest fetch $PRIVATE_REGISTRY/policies:1 --pretty
```

输出大致如下：

```
{  
  "schemaVersion": 2,  
  "mediaType": "application/vnd.oci.image.manifest.v1+json",  
  "config": {  
    "mediaType": "application/vnd.cncf.kyverno.config.v1+json",  
    "size": 233,  
    "digest": "sha256:40d87721b725bf77c87e102d4e4564a2a8efe94140a81eeef0c8d690ab83acec"  
  },  
  "layers": [  
    {  
      "mediaType": "application/vnd.cncf.kyverno.policy.layer.v1+yaml",  
      "size": 740,  
      "digest": "sha256:83ba733ea934fce32f88be938e12e9ae14f6c3a1c743cde238df02462d1bb2ee",  
      "annotations": {  
        "io.kyverno.image.apiVersion": "kyverno.io/v1",  
        "io.kyverno.image.kind": "ClusterPolicy",  
        "io.kyverno.image.name": "pod-require-name-label"  
      }  
    }  
  ]  
}
```

到这里，我们就可以用 `kyverno pull` 下载这些策略了。

## 结论

Kyverno 的能力让我印象非常深刻。文档非常清晰、组织良好，还提供了大量代码示例来简化学习过程。`ClusterPolicies` 写起来真的很直观，不需要任何编程语言知识。

和任何策略引擎一样，我们可以用策略为 Kubernetes 集群增加更多安全与治理能力。但 Kyverno 能做的远不止这些，而且方式很简单。举个例子，本文用到的两个非常有吸引力的特性是：[校验镜像签名](https://kyverno.io/docs/writing-policies/verify-images/)和[为 `Pod` 控制器自动生成规则](https://kyverno.io/docs/writing-policies/autogen/)。

Kyverno 还有更多本文没有覆盖的强大功能，比如[修改资源](https://kyverno.io/docs/writing-policies/mutate/)、[生成资源](https://kyverno.io/docs/writing-policies/generate/)、[测试策略](https://kyverno.io/docs/testing-policies/)等等。我发现 [Chip Zoller 最近那场深入讲解](https://youtu.be/YmUxU1xbBEo)对于理解这些进阶能力以及 Kyverno 1.9 版本的新特性非常有启发。

策略愉快，航行愉快，干杯！

---

## 总结

- **上手成本低是最大卖点**：策略就是 Kubernetes YAML，`match` / `exclude` / `validate` / `verifyImages` 四个字段基本覆盖了准入场景，不需要写 Rego。
- **CLI 是必用环节**：`kyverno apply -r` 让你在 merge 之前就能发现策略写错，把「策略即代码」真正接进 CI，而不是等集群里报错。
- **Auto-Gen 规则容易被忽略**：对 `Pod` 写的规则会自动扩展到 `Deployment` 等控制器，因此输出里的 `autogen-*` 前缀不是 bug；反过来说，测试时必须用控制器资源验证。
- **`background: true` 才有 PolicyReport**：只有后台扫描打开时才会出现 `PASS` / `FAIL` 统计；`PASS` 数量是判断「策略作用域是否过宽」的关键信号。
- **`audit` 与 `enforce` 的次序**：像 NetworkPolicy 这类历史欠账较多的规则，先用 `Audit` 摸清存量再切 `Enforce`，否则会在集群里制造大面积部署失败。
- **分发放大**：策略作为 OCI artifact 分发，使「策略版本」和「镜像版本」共用同一套仓库与签名体系，这是 Git 仓库方案不具备的。
