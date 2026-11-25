# 从 Kyverno 策略生成 Kubernetes ValidatingAdmissionPolicy

> 原文标题：Generating Kubernetes ValidatingAdmissionPolicies from Kyverno policies
> 原文链接：https://www.cncf.io/blog/2024/03/29/generating-kubernetes-validatingadmissionpolicies-from-kyverno-policies/
> 发布日期：2024-03-29
> 原文作者：Mariam Fahmy

---

## 核心要点

- ValidatingAdmissionPolicy（VAP）从 Kubernetes 1.26 开始提供，用 CEL 在 API Server 进程内完成校验，是 validating admission webhook 的声明式替代品；1.28 / 1.29 对应 `admissionregistration.k8s.io/v1beta1`，1.26 / 1.27 是 `v1alpha1`。
- Kyverno 能把 `validate.cel` 规则直接翻译成原生 VAP 加 `ValidatingAdmissionPolicyBinding`，开关是 admission controller 的 `--generateValidatingAdmissionPolicy`（Helm 值 `features.generateValidatingAdmissionPolicy.enabled: true`），示例用 v3.1.4。
- 生成的 VAP 与原 ClusterPolicy 同名，Binding 加 `-binding` 后缀，两者都通过 `ownerReferences` 指回源策略，`labels` 标记 `app.kubernetes.io/managed-by: kyverno`。
- 策略生效后拒绝由 API Server 直接返回（`ValidatingAdmissionPolicy 'disallow-host-path' with binding ... denied request`），请求路径上不再有 Kyverno 的 webhook。
- 手工删掉 VAP 后控制器会自动重建（实测 `kubectl get` 立刻又看到对象，AGE 11s）；改 Kyverno 策略里的 `kinds`，VAP 的 `resourceRules.resources` 同步从 `deployments` 变成 `deployments + statefulsets`。
- 前提是集群版本、`ValidatingAdmissionPolicy` feature gate、`admissionregistration` API 版本三者同时到位，并给 admission controller 的 ServiceAccount 授予 `validatingadmissionpolicies` 与 `validatingadmissionpolicybindings` 的 `create/update/delete/list` 权限。

## 导读

Kubernetes 从 1.26 起引入了 ValidatingAdmissionPolicy：把校验逻辑写成 CEL 表达式，交给 API Server 自己求值，而不是调用外部 webhook。问题是现存的策略资产大多长在 Kyverno 里。这篇文章给出的路径是「一份策略、两种执行位置」——同一段 CEL 既可以让 Kyverno 引擎执行，也可以被 Kyverno 编译成原生 VAP，交由 API Server 执行。全文是一个可以照着敲的实操：用 kind 起 1.28 集群、用 Helm 装 Kyverno v3.1.4、写一条禁止 hostPath 的策略，然后观察生成的 VAP 与 Binding、被拒绝的 Deployment，以及删除后自动重建的兜底行为。

---

在[上一篇博客](https://kyverno.io/blog/2023/11/13/using-cel-expressions-in-kyverno-policies/)里，我们讨论了如何在 Kyverno 策略中编写 [Common Expression Language（CEL）](https://github.com/google/cel-spec)表达式来做资源校验。CEL 最早进入 Kubernetes 是为了 CustomResourceDefinition 的 Validation 规则，随后在 1.26 中被 Kubernetes ValidatingAdmissionPolicy 采用。

ValidatingAdmissionPolicy 提供了一种声明式的、进程内的方案，用来替代 validating admission webhook。

ValidatingAdmissionPolicy 使用 Common Expression Language（CEL）来声明策略的校验规则。这类校验策略的可配置性很强，策略作者可以按集群管理员的需要，定义出可参数化、可限定作用范围的策略。

这篇文章会演示如何从 Kyverno 策略生成 Kubernetes ValidatingAdmissionPolicy 及其 binding。

这本质上只涉及一件事：同一段 CEL 表达式，有两个可选的求值位置。

{{< figure src="/images/posts/cncf/784-generating-kubernetes-validatingadmissionpolicies-from-kyverno-policies/01-two-paths.svg"
    caption="一份 CEL、两条路径：上半段是生成路径，Kyverno 控制器把策略编译成与源策略同名的 ValidatingAdmissionPolicy 和带 -binding 后缀的绑定对象；下半段是执行路径，同一个 CEL 既可以由 Kyverno webhook 求值，也可以在 API Server 的 Admission 阶段进程内求值。" >}}

> 💡 **译注**：为什么要把校验从 webhook 搬进 API Server？validating webhook 本质是一次网络 RPC，webhook 服务挂掉时 `failurePolicy` 只有两种选择：`Ignore` 意味着所有策略静默失效，`Fail` 意味着整个集群的写操作一起失败。CEL 在 API Server 进程内求值，没有网络跳数、不依赖额外进程，可用性天然与 API Server 对齐——这才是 VAP 出现的核心动因，而不只是「少部署一个组件」。

## 前置条件

生成 Kubernetes ValidatingAdmissionPolicy 需要满足以下条件：

1. 一个 Kubernetes 1.26 或更高版本的集群。
2. 启用 `ValidatingAdmissionPolicy` [feature gate](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)。
3. 对 1.28 和 1.29 启用 `admissionregistration.k8s.io/v1beta1` API；对 1.26 和 1.27 则启用 `admissionregistration.k8s.io/v1alpha1` API。
4. 在 Kyverno admission controller 上设置 `--generateValidatingAdmissionPolicy` 标志。
5. 给 admission controller 的 ServiceAccount 授予生成 ValidatingAdmissionPolicy 及其 binding 所需的权限。

本文使用 Kubernetes 1.29 的 beta 版本。

## 安装与配置

1. 创建一个本地集群

```
kind create cluster --image "kindest/node:v1.28.0" --config - <<EOF
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
featureGates:
  ValidatingAdmissionPolicy: true
runtimeConfig:
  admissionregistration.k8s.io/v1beta1: true
  admissionregistration.k8s.io/v1alpha1: true
nodes:
  - role: control-plane
  - role: worker
EOF
```

2. 添加 Kyverno 的 Helm 仓库。

```
helm repo add kyverno https://kyverno.github.io/kyverno/
helm repo update
```

3. 新建一个文件，覆盖 chart 中的 values。

```
cat << EOF > new-values.yaml
features:
  generateValidatingAdmissionPolicy:
    enabled: true

admissionController:
  rbac:
    clusterRole:
      extraResources:
      - apiGroups:
          - admissionregistration.k8s.io
        resources:
          - validatingadmissionpolicies
          - validatingadmissionpolicybindings
        verbs:
          - create
          - update
          - delete
          - list
EOF
```

4. 部署 Kyverno

```
helm install kyverno kyverno/kyverno -n kyverno --create-namespace --version v3.1.4 --values new-values.yaml
```

到这里，就可以从 Kyverno 策略生成 Kubernetes ValidatingAdmissionPolicy 了。

## 生成 Kubernetes ValidatingAdmissionPolicy

这一节先创建一条 Kyverno 策略，确保 Deployment 不使用 hostPath 卷；然后查看生成的 ValidatingAdmissionPolicy 及其 binding；最后创建一个违反该策略的 Deployment。

先创建 Kyverno 策略。

```
kubectl apply -f - <<EOF
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: disallow-host-path
spec:
  validationFailureAction: Enforce
  background: false
  rules:
    - name: host-path
      match:
        any:
        - resources:
            kinds:
              - Deployment
      validate:
        cel:
          expressions:
            - expression: "!has(object.spec.template.spec.volumes) || object.spec.template.spec.volumes.all(volume, !has(volume.hostPath))"
              message: "HostPath volumes are forbidden. The field spec.template.spec.volumes[*].hostPath must be unset."
EOF
```

可以从 Kyverno 策略的 status 中确认 ValidatingAdmissionPolicy 是否已生成。

```
$ kubectl get cpol disallow-host-path -o jsonpath='{.status}'

{
   "autogen":{
      
   },
   "conditions":[
      {
         "lastTransitionTime":"2023-09-12T11:42:13Z",
         "message":"Ready",
         "reason":"Succeeded",
         "status":"True",
         "type":"Ready"
      }
   ],
   "ready":true,
   "rulecount":{
      "generate":0,
      "mutate":0,
      "validate":1,
      "verifyimages":0
   },
   "validatingadmissionpolicy":{
      "generated":true,
      "message":""
   }
}
```

接着取一下 ValidatingAdmissionPolicy 和它的 binding。

```
$ kubectl get validatingadmissionpolicy
NAME                                 VALIDATIONS   PARAMKIND   AGE
disallow-host-path   1                        <unset>        8m12s

$ kubectl get validatingadmissionpolicybindings
NAME                                                   POLICYNAME                    PARAMREF   AGE
disallow-host-path-binding   disallow-host-path   <unset>      8m30s
```

你会发现，ValidatingAdmissionPolicy 和 ValidatingAdmissionPolicyBinding 与它们来源的 Kyverno 策略同名，只是 binding 多了一个 `-binding` 后缀。

下面详细看看这个 ValidatingAdmissionPolicy 和它的 binding。

```
$ kubectl get validatingadmissionpolicy disallow-host-path -o yaml
apiVersion: admissionregistration.k8s.io/v1beta1
kind: ValidatingAdmissionPolicy
metadata:
  creationTimestamp: "2023-09-12T11:42:13Z"
  generation: 1
  labels:
    app.kubernetes.io/managed-by: kyverno
  name: disallow-host-path
  ownerReferences:
  - apiVersion: kyverno.io/v1
    kind: ClusterPolicy
    name: disallow-host-path
    uid: e540d96b-c683-4380-a84f-13411384241a
  resourceVersion: "11294"
  uid: 9f3e0161-d010-4a6f-bd28-bf9c87151795
spec:
  failurePolicy: Fail
  matchConstraints:
    matchPolicy: Equivalent
    namespaceSelector: {}
    objectSelector: {}
    resourceRules:
    - apiGroups:
      - apps
      apiVersions:
      - v1
      operations:
      - CREATE
      - UPDATE
      resources:
      - deployments
      scope: '*'
  validations:
  - expression: '!has(object.spec.template.spec.volumes) || object.spec.template.spec.volumes.all(volume,
      !has(volume.hostPath))'
    message: HostPath volumes are forbidden. The field spec.template.spec.volumes[*].hostPath
      must be unset.
  variables: null
status:
  observedGeneration: 1
  typeChecking: {}
```

```
$ kubectl get validatingadmissionpolicybindings disallow-host-path-binding -o yaml
apiVersion: admissionregistration.k8s.io/v1beta1
kind: ValidatingAdmissionPolicyBinding
metadata:
  creationTimestamp: "2023-09-12T11:42:13Z"
  generation: 1
  labels:
    app.kubernetes.io/managed-by: kyverno
  name: disallow-host-path-binding
  ownerReferences:
  - apiVersion: kyverno.io/v1
    kind: ClusterPolicy
    name: disallow-host-path
    uid: e540d96b-c683-4380-a84f-13411384241a
  resourceVersion: "11292"
  uid: 2fec35c3-8a8c-42a7-8a02-a75e8882a01e
spec:
  policyName: disallow-host-path
  validationActions:
  - Deny
```

现在试着部署一个使用 hostPath 的应用：

```
kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: nginx
spec:
  replicas: 2
  selector:
    matchLabels:
      app: nginx
  template:
    metadata:
      labels:
        app: nginx
    spec:
      containers:
      - name: nginx-server
        image: nginx
        volumeMounts:
          - name: udev
            mountPath: /data
      volumes:
      - name: udev
        hostPath:
          path: /etc/udev
EOF
```

正如预期，这次 Deployment 创建被 API Server 拒绝，而不是被 Kyverno admission controller 拒绝。

```
The deployments "nginx" is invalid:  ValidatingAdmissionPolicy 'disallow-host-path' with binding 'disallow-host-path-binding' denied request: HostPath volumes are forbidden. The field spec.template.spec.volumes[*].hostPath must be unset.
```

如果 ValidatingAdmissionPolicy 或它的 binding 因为某种原因被删除或修改，控制器负责把它们恢复回去。

试着删掉这个 ValidatingAdmissionPolicy。

```
$ kubectl delete validatingadmissionpolicy disallow-host-path 
validatingadmissionpolicy.admissionregistration.k8s.io "disallow-host-path" deleted

$ kubectl get validatingadmissionpolicy 
NAME                                  VALIDATIONS   PARAMKIND   AGE
disallow-host-path    1                        <unset>        11s
```

此外，你也可以更新 Kyverno 策略，控制器会相应重新生成 ValidatingAdmissionPolicy。例如把 Kyverno 策略改成同时匹配 StatefulSet。

patch.yaml：

```
spec:
  rules:
    - name: host-path
      match:
        any:
        - resources:
            kinds:
              - Deployment
              - StatefulSet
      validate:
        cel:
          expressions:
            - expression: "!has(object.spec.template.spec.volumes) || object.spec.template.spec.volumes.all(volume, !has(volume.hostPath))"
              message: "HostPath volumes are forbidden. The field spec.template.spec.volumes[*].hostPath must be unset."
```

```
kubectl patch cpol disallow-host-path --type merge --patch-file patch.yaml
```

ValidatingAdmissionPolicy 会被更新成同时匹配 StatefulSet。

```
apiVersion: admissionregistration.k8s.io/v1beta1
kind: ValidatingAdmissionPolicy
metadata:
  creationTimestamp: "2023-09-12T12:54:48Z"
  generation: 2
  labels:
    app.kubernetes.io/managed-by: kyverno
  name: disallow-host-path
  ownerReferences:
  - apiVersion: kyverno.io/v1
    kind: ClusterPolicy
    name: disallow-host-path
    uid: e540d96b-c683-4380-a84f-13411384241a
  resourceVersion: "29208"
  uid: 9325e2b7-9131-4ff4-9e56-244129cb625e
spec:
  failurePolicy: Fail
  matchConstraints:
    matchPolicy: Equivalent
    namespaceSelector: {}
    objectSelector: {}
    resourceRules:
    - apiGroups:
      - apps
      apiVersions:
      - v1
      operations:
      - CREATE
      - UPDATE
      resources:
      - deployments
      - statefulsets
      scope: '*'
  validations:
  - expression: '!has(object.spec.template.spec.volumes) || object.spec.template.spec.volumes.all(volume,
      !has(volume.hostPath))'
    message: HostPath volumes are forbidden. The field spec.template.spec.volumes[*].hostPath
      must be unset.
  variables: null
status:
  observedGeneration: 2
  typeChecking: {}
```

## 结论

这篇博客讨论了如何从 Kyverno 策略生成 Kubernetes ValidatingAdmissionPolicy。借助 Kyverno 策略中的 CEL 表达式，你既可以通过 Kyverno 引擎校验资源，也可以交给 API Server 校验。下一篇博客会讨论如何为 ValidatingAdmissionPolicy 生成 BackgroundScan 报告。

---

## 总结

- **一份 CEL，两个执行位置**：`validate.cel` 写在 Kyverno 策略里，同样的表达式可以跑在 Kyverno 引擎中（带 autogen、背景扫描、报告等能力），也可以被翻译成原生 VAP 交给 API Server——后者把策略执行从「旁路组件」变成「准入链路上的一环」。
- **对象是完全对齐的镜像**：VAP 与 ClusterPolicy 同名、Binding 带 `-binding` 后缀、`ownerReferences` 指回源对象，`resourceRules` 由 `match` 推导，`validationActions: Deny` 对应 `validationFailureAction: Enforce`。理解了这套映射，迁移和回滚都是可预期的。
- **控制器负责最终一致**：删掉 VAP 会被重建，改策略会触发重新生成。这意味着手工编辑生成的 VAP 是徒劳的——它始终被源策略覆盖。
- **容易踩的坑**：原文说使用「Kubernetes 1.29 的 beta 版本」，但 kind 命令里拉的是 `kindest/node:v1.28.0`，且同时打开了 v1beta1 与 v1alpha1 两个 API 版本。实操时只需保证集群版本与 `admissionregistration` API 版本匹配即可，多开不必要。
- **上线前先确认 RBAC**：示例里显式给 admission controller 加了 `create/update/delete/list` 两个资源的权限，这一步在官方文档的安装流程里容易被跳过；缺少对应权限时，生成动作本身就会失败。
