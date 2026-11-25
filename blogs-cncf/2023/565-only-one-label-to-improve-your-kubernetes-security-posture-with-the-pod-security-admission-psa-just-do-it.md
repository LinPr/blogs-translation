# 只用一条 label，就能用 Pod Security Admission（PSA）提升 Kubernetes 安全水位——直接做就对了！

> 原文标题：Only one label to improve your Kubernetes security posture, with the Pod Security Admission (PSA) — just do it!
> 原文链接：https://www.cncf.io/blog/2023/10/12/only-one-label-to-improve-your-kubernetes-security-posture-with-the-pod-security-admission-psa-just-do-it/
> 发布日期：2023-10-12
> 原文作者：Mathieu Benoit

---

## 核心要点

- PSA 在 Kubernetes 1.25 转为 stable（1.23 起 beta），正式取代被废弃的 PodSecurityPolicy；启用方式只是给 Namespace 打一条 `pod-security.kubernetes.io/enforce` label，三档可选 `privileged`、`baseline`、`restricted`。
- 打上 `restricted` 后，`kubectl` 会同时给出两类反馈：对 Namespace 内**已有** Pod 的告警（不驱逐），以及对新 Deployment 的拒绝——Deployment 对象能创建成功，但 Pod 会被 ReplicaSet 创建请求挡下。
- 一个合规的 `restricted` 工作负载至少要写全四件事：`allowPrivilegeEscalation: false`、`capabilities.drop: [ALL]`、`runAsNonRoot: true`、`seccompProfile.type: RuntimeDefault`。
- 光靠人工打 label 会漏，可用 ValidatingAdmissionPolicy（1.28 仍为 beta）或 Kyverno 的 `validate` / `mutate` 兜底，把「所有 Namespace 必须带 restricted label」变成集群级约束。
- Kyverno 的 `podSecurity` 校验比原生 PSS 更细：可以整体套用 `restricted`，同时按镜像排除单个检查项（例如对 `cadvisor` 镜像跳过 Seccomp）。
- GKE Autopilot 默认施加的是 `baseline` 加若干可用性调整，而非完整的 `restricted`；需要 `NET_ADMIN`（如 Istio、ASM）时得在创建集群时加 `--workload-policies=allow-net-admin`。

## 导读

这是一篇实操型客座文章，目标极其具体：让读者在十分钟内给集群加一层几乎零成本的纵深防御。作者的论证路径是「先让你看到不设防的后果（一堆逃逸案例），再演示一条 label 的即时效果，最后解决『怎么保证每个 Namespace 都被打上这条 label』这个运维难题」。它不讨论 PSA 的架构细节，而是把 ValidatingAdmissionPolicy 与 Kyverno 两套兜底方案的可粘贴 YAML 直接给出，并点明托管服务（GKE Autopilot）默认策略与原生 PSS 的差异。适合平台工程师当作落地清单使用。

---

在 Kubernetes 1.25 中，[Pod Security admission（PSA）控制器已作为 *stable* 特性](https://kubernetes.io/blog/2022/08/23/kubernetes-v1-25-release/#pod-security-changes)（自 1.23 起为 *beta*）取代 PodSecurityPolicy（PSP），让「执行预定义的 [Pod Security Standards（PSS）](https://kubernetes.io/docs/concepts/security/pod-security-standards/)」变成一件只需给 Namespace 加一条 label 的事。

> Pod Security admission 按照 [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards) 定义的三个级别——`privileged`、`baseline` 和 `restricted`——对 Pod 的 [Security Context](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/) 及其他相关字段提出要求。

> 💡 **译注**：为什么 PSP 会被废弃、换成「一条 label」的 PSA？因为 PSP 是一套需要 RBAC 绑定的集群级对象：几百个 Namespace 就要写几百条 Role 引用，升级时还要逐个迁移，实践中大量集群干脆关掉了它。PSA 把策略内建进 apiserver（无需额外控制器），把「选哪一档」这种决策降级为 Namespace 上的 label 元数据——配置面小了，才可能被大规模真实启用。代价是失去了 PSP 的任意定制能力，粒度不足的部分要靠 Kyverno 之类的策略引擎补。

三个级别的关系是累加的，不是互斥的：

{{< figure src="/images/posts/cncf/565-only-one-label-to-improve-your-kubernetes-security-posture-with-the-pod-security-admission-psa-just-do-it/01-pss-levels.svg"
    caption="Pod Security Standards 三档：restricted 在 baseline 之上再加非 root、drop 全部 capabilities、Seccomp 等要求，越往下可用能力越少。" >}}

## 为什么你需要它？

如果你不限制运行在 Kubernetes 上的容器默认拥有的特权能力，下面是我收集的一些示例，展示攻击者可以如何攻破你的容器、你的集群，并最终攻破你的云服务：

- [ATT&CK 容器威胁矩阵](https://attack.mitre.org/matrices/enterprise/containers/)
- [Kubernetes Goat 场景](https://madhuakula.com/kubernetes-goat/docs/scenarios)
- [特权容器逃逸的乐趣](https://raesene.github.io/blog/2023/08/06/fun-with-privileged-container-breakout/)（`privileged` 示例）
- [攻击容器 Capabilities](https://madhuakula.com/content/attacking-and-auditing-docker-containers-using-opensource/attacking-docker-containers/capability.html)
- [OWASP K01：不安全的工作负载配置概览](https://owasp.org/www-project-kubernetes-top-ten/2022/en/src/K01-insecure-workload-configurations)（`privileged` 与 `root` 示例）
- [人迹罕至之路：在 BlackHat 2020 滥用 Kubernetes 默认配置](https://youtu.be/HmoVSmTIOxM)（`privileged`、`hostPath`、`root`、`hostPid` 示例）
- [攻击与防御 Kubernetes 集群：KubeCon NA 2019 导览指南](https://securekubernetes.com/)（[视频](https://youtu.be/UdMFTdeAL1s)）
- [以实例讲解入侵与加固 Kubernetes 集群，KubeCon 2017](https://youtu.be/vTgQLzeBfRU)

## 看看你能多轻松地保护容器与集群！

本文中，我们来看这个开箱即用的 PSA/PSS 特性如何实际使用，以提升你的 Kubernetes 安全水位。我们还会讲到如何通过 Validating Admission Policies 或 Kyverno 这类 Admission Controller，保证**所有** Namespace 都强制了 PSS。最后，我们看一个托管服务的例子——GKE Autopilot，它施加 `baseline` 策略并做了一些可用性上的修改。

先从一个部署在专用 Namespace 里的不安全容器开始：

```
kubectl create ns psa-tests
kubectl create deploy nginx \
    --image nginx:latest \
    -n psa-tests
```

## 在 Namespace 上强制 PSS

为这个 Namespace 强制 `restricted` Pod Security Standard：

```
kubectl label ns psa-tests pod-security.kubernetes.io/enforce=restricted
```

你会看到这些告警：

```
Warning: existing pods in namespace "psa-tests" violate the new PodSecurity enforce level "restricted:latest"
Warning: nginx-7bf8c77b5b-wpd5g: allowPrivilegeEscalation != false, unrestricted capabilities, runAsNonRoot != true, seccompProfile
namespace/psa-tests labeled
```

如果你尝试部署一个新的不安全容器，会得到这个告警：

```
Warning: would violate PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "nginx" must set securityContext.allowPrivilegeEscalation=false), unrestricted capabilities (container "nginx" must set securityContext.capabilities.drop=["ALL"]), runAsNonRoot != true (pod or container "nginx" must set securityContext.runAsNonRoot=true), seccompProfile (pod or container "nginx" must set securityContext.seccompProfile.type to "RuntimeDefault" or "Localhost")
deployment.apps/nginx created
```

可以看到 `Deployment` 被创建了，但 `Pod` 不会被创建，并抛出这个错误：

```
'pods "nginx-7b9554bccd-zgjqb" is forbidden: violates PodSecurity "restricted:latest":
      allowPrivilegeEscalation != false (container "nginx" must set securityContext.allowPrivilegeEscalation=false),
      unrestricted capabilities (container "nginx" must set securityContext.capabilities.drop=["ALL"]),
      runAsNonRoot != true (pod or container "nginx" must set securityContext.runAsNonRoot=true),
      seccompProfile (pod or container "nginx" must set securityContext.seccompProfile.type
      to "RuntimeDefault" or "Localhost")'
```

这个「Deployment 成功、Pod 失联」的现象容易误判，链路如下：

{{< figure src="/images/posts/cncf/565-only-one-label-to-improve-your-kubernetes-security-posture-with-the-pod-security-admission-psa-just-do-it/02-enforce-path.svg"
    caption="PSA 校验发生在 Pod 的创建请求上：kubectl apply 的 Deployment 通过后，ReplicaSet 再创建 Pod 时才被 restricted 级别拦下。" >}}

只有高度安全的容器才能被部署，下面是一个安全 `Deployment` 的示例：

```
cat << EOF | kubectl apply -n nginx -f -
apiVersion: apps/v1
kind: Deployment
metadata:
  name: nginx
  labels:
    app: nginx
spec:
  selector:
    matchLabels:
      app: nginx
  template:
    metadata:
      labels:
        app: nginx
    spec:
      automountServiceAccountToken: false
      securityContext:
        fsGroup: 65532
        runAsGroup: 65532
        runAsNonRoot: true
        runAsUser: 65532
        seccompProfile:
          type: RuntimeDefault
      containers:
        - name: nginx
          securityContext:
            allowPrivilegeEscalation: false
            capabilities:
              drop:
                - ALL
            privileged: false
            readOnlyRootFilesystem: true
          image: nginxinc/nginx-unprivileged:alpine-slim
          ports:
            - containerPort: 8080
          volumeMounts:
          - mountPath: /tmp
            name: tmp
      volumes:
      - emptyDir: {}
        name: tmp
EOF
```

这是一个安全 `nginx` 容器的写法。你还可以在那里找到一个 .NET 应用的示例：[Sail Sharp：优化并加固你的 .NET 容器以用于 Kubernetes 的 9 个技巧](https://medium.com/google-cloud/sail-sharp-8-tips-to-optimize-and-secure-your-net-containers-for-kubernetes-c68ba253844a)。而对任何容器、你的所有容器，都应该是同样的做法。

## 就这么简单！

只需在 Namespace 上加一条 label，你就用 Kubernetes 的开箱特性提升了安全水位！

很棒，不是吗？！🤩

那么，如何确保**所有** Namespace 都有这条 label？这就是接下来两节要讨论的 Validating Admission Policies 与 Kyverno。

## 用 Validating Admission Policies 强制 PSS

[Validating Admission Policies](https://medium.com/google-cloud/validating-admission-policies-with-gke-1-26-ed1321bcf739)（在 Kubernetes 1.28 中仍为 beta）是确保所有 Namespace 都带这条 label 的简单方式。

下面是检查 Namespace 上是否有该 label 的策略：

```
cat << EOF | kubectl apply -f -
apiVersion: admissionregistration.k8s.io/v1beta1
kind: ValidatingAdmissionPolicy
metadata:
  name: pss-label-enforcement
spec:
  failurePolicy: Fail
  matchConstraints:
    resourceRules:
    - apiGroups:   [""]
      apiVersions: ["v1"]
      operations:  ["CREATE", "UPDATE"]
      resources:   ["namespaces"]
  validations:
  - expression: "'pod-security.kubernetes.io/enforce' in object.metadata.labels"
    message: "pod-security.kubernetes.io/enforce label not existing"
  - expression: "object.metadata.labels['pod-security.kubernetes.io/enforce'] in ['restricted']"
    message: "pod-security.kubernetes.io/enforce label not one of the required values: restricted"
EOF
cat << EOF | kubectl apply -f -
apiVersion: admissionregistration.k8s.io/v1beta1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: pss-label-enforcement
spec:
  policyName: pss-label-enforcement
  validationActions:
    - Deny
  matchResources:
    namespaceSelector:
      matchExpressions:
      - key: kubernetes.io/metadata.name
        operator: NotIn
        values:
        - kube-node-lease
        - kube-public
        - kube-system
EOF
```

## 用 Kyverno 强制 PSS

[像 Kyverno 这样的 Admission Controller](https://medium.com/@mabenoit/kyverno-kubernetes-native-policy-management-7ca01fa372a3) 可以让你强制要求所有 Namespace 都带 PSS label。你可以用 `validate` 方式，也可以用 `mutate` 方式。

下面是用 `validate` 方式检查 Namespace 上是否有该 label 的策略：

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: check-namespaces-with-pss-restricted
spec:
  validationFailureAction: Enforce
  background: true
  rules:
  - name: check-namespace-labels
    match:
      any:
      - resources:
          kinds:
            - Namespace
    exclude:
      any:
      - resources:
          namespaces:
          - kube-node-lease
          - kube-public
          - kube-system
    validate:
      message: This Namespace is missing a PSS restricted label.
      pattern:
        metadata:
          labels:
            pod-security.kubernetes.io/enforce: restricted
```

下面是用 `mutate` 方式自动给 Namespace 加上该 label 的策略：

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: add-restricted-existing-namespaces
spec:
  mutateExistingOnPolicyUpdate: true
  rules:
  - name: label-restricted-namespaces
    match:
      any:
      - resources:
          kinds:
          - Namespace
    mutate:
      targets:
        - apiVersion: v1
          kind: Namespace
      patchStrategicMerge:
        metadata:
          <(name): "!kube-*"
          labels:
            pod-security.kubernetes.io/enforce: restricted
```

*注：同样的做法也可以用 OPA Gatekeeper 实现。*

Kyverno 在这件事上还更进一步。设想你想套用 `restricted` 策略，但不想对某个特定容器上某一项它必须「绕开」的安全检查生效？用默认的 PSS label 是做不到这种粒度的。Kyverno 通过专门的 [`podSecurity` 校验](https://kyverno.io/policies/?policytypes=Pod%2520Security%2520Admission)让这件事成为可能。下面是一个策略示例：它强制 `restricted` 配置档，但排除 Seccomp 检查，且只针对使用 `cadvisor` 镜像的容器。

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: psa
spec:
  background: true
  validationFailureAction: Enforce
  rules:
  - name: restricted
    match:
      any:
      - resources:
          kinds:
          - Pod
    validate:
      podSecurity:
        level: restricted
        exclude:
        - controlName: Seccomp
          images:
          - cadvisor*
```

## GKE Autopilot 默认施加的 `Baseline` 策略

> Autopilot 施加 Baseline 策略，并出于可用性做了一些修改。Autopilot 也施加了 Restricted 策略中的许多约束，但会避开那些会阻止你大多数工作负载运行的约束。Autopilot 在集群级别通过一个由 Google 控制的 admission controller 施加这些约束。如果你需要施加额外约束以符合完整的 Restricted 策略，可以选择在特定 Namespace 中使用 [PodSecurity admission controller](https://cloud.google.com/kubernetes-engine/docs/how-to/podsecurityadmission)。

关于 GKE Autopilot 如何使用这些策略与约束，你可以在这找到更多细节：[GKE Autopilot 安全能力 | Google Kubernetes Engine (GKE) | Google Cloud](https://cloud.google.com/kubernetes-engine/docs/concepts/autopilot-security)。

举例来说，你能了解到：如果你需要 `NET_ADMIN`，可以在创建集群的命令里指定 `--workload-policies=allow-net-admin`。例如你使用 Istio 或 Anthos Service Mesh（ASM）这类服务网格时，就会需要它。

## 收个尾！

我们看到了仅在 Namespace 上加一条 label，如何能显著提升你的容器与集群的安全水位。直接做就对了！

Kubernetes 推荐两组策略——`restricted` 或 `baseline`——取决于你的需求与要求。

我们还看到了 Validating Admission Policies 或 Kyverno 如何帮助你确保所有 Namespace 都具备所需的 label 与取值。

## 参考资源

- [PodSecurityPolicy 废弃：过去、现在与未来 | Kubernetes](https://kubernetes.io/blog/2021/04/06/podsecuritypolicy-deprecation-past-present-and-future/)
- [将 Kyverno 与 Pod Security Admission 一起使用](https://www.cncf.io/blog/2023/07/18/using-kyverno-with-pod-security-admission/)
- [云原生安全白皮书](https://www.cncf.io/blog/2023/04/10/securing-cloud-native-environments-cncf-cloud-native-security-whitepaper-version-2-audio-is-now-available/)

希望你喜欢这篇。注意安全，航行愉快！

---

## 总结

- **PSA 的启用成本是一条 label，收益是三道门槛**：`privileged` 几乎不设限、`baseline` 挡住已知的危险字段（如 `privileged: true`、`hostPath`）、`restricted` 才强制非 root、丢弃全部 capabilities、Seccomp `RuntimeDefault` 这套现代最佳实践。先从 `baseline` 开场、观察告警、再切 `restricted`，比一步到位务实。
- **注意 PSA 的告警与拒绝是两套动作**：加了 label 之后 Namespace 里**已存在**的 Pod 只会收到 Warning 而继续运行（PSA 不驱逐），新 Pod 才被拒绝。也就是说「打了 label」不等于「工作负载已合规」，存量仍需自己滚动重启。
- **`restricted` 的四件套要一起写**：`allowPrivilegeEscalation: false`、`capabilities.drop: [ALL]`、`runAsNonRoot: true`、`seccompProfile.type: RuntimeDefault`。少任何一项都会被拒，且错误信息里会逐条列出缺哪项——把报错当成检查清单即可。
- **兜底不能靠自觉**：ValidatingAdmissionPolicy 是内置方案（1.28 仍 beta），Kyverno 的 `mutate` 可以直接补 label、`podSecurity` 校验可按镜像排除单个控制项。生产上优先用 `mutate` 补齐存量，再用 `validate` 防止回退。
- **托管服务的默认值不等于 `restricted`**：GKE Autopilot 施加的是改造过的 `baseline`，并额外施加部分 Restricted 约束；需要 `NET_ADMIN`（Istio / ASM）时必须在建集群时显式开启。把「云厂商默认安全」当作合规结论是常见误判。
- **一句话**：给每个业务 Namespace 打一条 `pod-security.kubernetes.io/enforce`，再用策略引擎保证它不会被删掉或改错——这是投入产出比最高的一次安全加固。
