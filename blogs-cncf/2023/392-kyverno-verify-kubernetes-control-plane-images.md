# Kyverno：校验 Kubernetes 控制面镜像签名

> 原文标题：Kyverno — verify Kubernetes control plane images
> 原文链接：https://www.cncf.io/blog/2023/05/01/kyverno-verify-kubernetes-control-plane-images/
> 发布日期：2023-05-01
> 原文作者：Charles-Edouard Brétéché

---

## 核心要点

- 用 kind 起一个 Kubernetes `1.26.0` 集群（1 个 control-plane + 3 个 worker），装上 Kyverno `1.10.0-alpha.1`（Helm chart `3.0.0-alpha.1`），就能验证 `kube-system` 里控制面镜像的签名。
- 第一条 `verifyImages` 策略只认 `krel-trust@k8s-releng-prod.iam.gserviceaccount.com` 这一个签名主体，结果 12 个镜像通过、`etcd` 1 个失败——因为 etcd 镜像由 `k8s-infra-gcr-promoter@k8s-artifacts-prod.iam.gserviceaccount.com` 签名。
- 把 `verifyImages` 拆成 `kube-*` / `coredns/*` 与 `etcd:*` 两条规则、各配各的 subject 之后，PolicyReport 变成 13 PASS / 0 FAIL。
- 校验用的是 Sigstore 的 keyless 模式：不管理公钥，只比对 issuer 与 subject，再用 `https://rekor.sigstore.dev` 校验透明日志。
- 策略把 `validationFailureAction` 设为 `Audit`，所以失败不会拒绝 Pod 创建，只体现在报告里——这也是先观察再收紧的常规做法。

## 导读

控制面 Pod 的镜像来自 `registry.k8s.io`，而 Kubernetes 从 1.24 起用 Sigstore 给这些镜像签名，那么"集群里正在跑的 apiserver、etcd 到底是不是官方签出的那一份"就成了一个可以用策略自动回答的问题。这篇文章是一次完整的最小实验：用 kind 造集群、用 Helm 装 Kyverno、写一条 `verifyImages` 策略，然后从 PolicyReport 里读出失败项，再针对失败项修正策略。整个过程最有价值的部分不是"能验签"，而是那个失败——它暴露出不同镜像的签名主体并不统一，也顺带说明了为什么需要按镜像前缀分组。

---

这篇文章里，我们会先用 [kind](https://kind.sigs.k8s.io/) 部署一个**本地 [Kubernetes](https://kubernetes.io/) 集群**，然后**部署 [Kyverno](https://kyverno.io/)**，并用它来**验证 [Kubernetes](https://kubernetes.io/) 控制面镜像的签名**。

## Kyverno 是什么？

[Kyverno](https://kyverno.io/) 是一个面向 [Kubernetes](https://kubernetes.io/) 的**开源策略引擎**，让你可以定义、校验并强制执行集群策略。

它的设计目标是**易用且灵活**：策略用简单的声明式配置文件书写，可以像其他代码一样被管理和版本控制。

[Kyverno](https://kyverno.io/) 能强制执行**范围很广的策略**，覆盖安全、合规与运维最佳实践，帮助你把集群维持在一个**已知的、合规的状态**。

## 创建本地集群

首先需要一个**本地集群**，运行下面的脚本用 [kind](https://kind.sigs.k8s.io/) 创建。

注意，我们要创建的是 `1.26.0` 版本的 [Kubernetes](https://kubernetes.io/)。

```
kind create cluster --image "kindest/node:v1.26.0" --config - <<EOF  
kind: Cluster  
apiVersion: kind.x-k8s.io/v1alpha4  
nodes:  
  - role: control-plane  
  - role: worker  
  - role: worker  
  - role: worker  
EOF
```

**控制面 Pod** 位于 `kube-system` 命名空间，可以用 `kubectl get pods -n kube-system` 列出来。

```
NAME                                         READY   STATUS    RESTARTS       AGE  
coredns-787d4945fb-bdvsk                     1/1     Running   0              149m  
coredns-787d4945fb-j4qs9                     1/1     Running   0              149m  
etcd-kind-control-plane                      1/1     Running   0              149m  
kindnet-666x4                                1/1     Running   0              149m  
kindnet-bw2jb                                1/1     Running   0              149m  
kindnet-rlqkb                                1/1     Running   0              149m  
kindnet-s49tp                                1/1     Running   0              149m  
kube-apiserver-kind-control-plane            1/1     Running   0              149m  
kube-controller-manager-kind-control-plane   1/1     Running   0              149m  
kube-proxy-5snpj                             1/1     Running   0              149m  
kube-proxy-h2mfn                             1/1     Running   0              149m  
kube-proxy-tcmf5                             1/1     Running   0              149m  
kube-proxy-w9qjw                             1/1     Running   0              149m  
kube-scheduler-kind-control-plane            1/1     Running   0              149m
```

## 部署 Kyverno

现在本地集群跑起来了，可以用 [Helm](https://helm.sh/) 通过下面的脚本**部署 [Kyverno](https://kyverno.io/)**（这会安装 Kyverno `1.10.0-alpha.1`）。

```
helm upgrade --install --wait --timeout 15m --atomic \  
  --version 3.0.0-alpha.1 \  
  --namespace kyverno --create-namespace \  
  --repo https://kyverno.github.io/kyverno kyverno kyverno
```

Helm chart 安装完成后，可以用 `kubectl get pods -n kyverno` 确认 [Kyverno](https://kyverno.io/) 已经在运行。

```
NAME                                             READY   STATUS    RESTARTS   AGE  
kyverno-admission-controller-5b478d89db-gswnl    1/1     Running   0          98s  
kyverno-background-controller-7478c9c5cc-9ldgx   1/1     Running   0          98s  
kyverno-cleanup-controller-6c84b74fc8-6k9p8      1/1     Running   0          98s  
kyverno-reports-controller-7565cff47b-kfnbc      1/1     Running   0          98s
```

## Sigstore 是什么？

[Sigstore](https://www.sigstore.dev/) 是一个开源项目，目标是**改善软件供应链安全**：它提供一条透明且安全的途径来**签名、验证和分发软件制品**。

该项目由 Red Hat、Google 等业界公司发起，目前由 Linux 基金会维护。

借助 [Sigstore](https://www.sigstore.dev/)，开发者可以确保他们分发的软件是**真实的**、**没有被篡改过**的。这有助于抵御一整类安全威胁，例如供应链攻击、恶意软件分发和数据泄露。

总体而言，[Sigstore](https://www.sigstore.dev/) 想为**软件签名与验证**提供一个简单、安全、可扩展的解决方案，并推动软件供应链的透明与可信。

## 用 Kyverno 策略校验 Kubernetes 镜像

支撑 [Kubernetes](https://kubernetes.io/) **控制面 Pod 的所有镜像都来自 registry.k8s.io**。

从 `1.24` 版本开始，[Kubernetes](https://kubernetes.io/) 采用 [Sigstore](https://www.sigstore.dev/) 这项免费的软件签名服务来**签署制品**、签名镜像并验证签名。

那么我们理应可以写一条 [**Kyverno**](https://kyverno.io/)**策略，来验证控制面 Pod 所用的镜像**确实被正确签名过。

{{< figure src="/images/posts/cncf/392-kyverno-verify-kubernetes-control-plane-images/01-verify-flow.svg"
    caption="验签链路：Kyverno 从镜像仓库取出 cosign 签名与 Fulcio 证书，比对 issuer 与 subject 后把结果写进 PolicyReport，不落任何公钥。" >}}

运行下面的脚本创建这条策略：

```
kubectl apply -f - <<EOF  
apiVersion: kyverno.io/v1  
kind: Policy  
metadata:  
  name: verify-k8s-images  
  # policy lives in the same namespace as control plane pods  
  namespace: kube-system  
spec:  
  # don't reject pod creation but create a report entry  
  validationFailureAction: Audit  
  # run policy evaluation in the background  
  background: true  
  rules:  
    - name: verify-k8s-images  
      match:  
        any:  
          - resources:  
              kinds:  
                - Pod  
      verifyImages:  
      - imageReferences:  
        # applies to all containers running an image from the k8s registry  
        - registry.k8s.io/*  
        verifyDigest: false  
        required: false  
        mutateDigest: false  
        attestors:  
        - entries:  
          - keyless:  
              # verifies issuer and subject are correct  
              issuer: https://accounts.google.com  
              subject: krel-trust@k8s-releng-prod.iam.gserviceaccount.com  
              rekor:  
                url: https://rekor.sigstore.dev  
EOF
```

这条策略里有几点值得注意：

- 策略位于**与控制面 Pod 相同的命名空间**（`kube-system`），因此只对该命名空间内的 Pod 生效。
- 策略只作用于运行**从 [Kubernetes](https://kubernetes.io/) 镜像仓库拉取的镜像**（`registry.k8s.io/*`）的容器。
- 策略校验签名的 `issuer` 与 `subject`。

> 💡 **译注**：这里用的是 Sigstore 的 **keyless（无密钥）签名**。传统做法是每个发布流程持有一把长期私钥，私钥一旦泄露，所有历史签名都失去意义；keyless 则让签名者用 OIDC 身份（这里是 GCP 的 service account）临时换取一张短有效期证书，签名动作被记录进 Rekor 透明日志，验证方只需要确认"签名时的身份是不是我认可的那个"。这也解释了为什么策略里只有 `issuer` 和 `subject` 两个字段——验证的是身份，不是密钥。代价是：不同发布流水线有不同身份，策略就必须按镜像分组，下面的失败正是这么来的。

## 查看结果

策略创建好之后，[Kyverno](https://kyverno.io/) 就会开始**校验镜像并生成报告**。

可以用下面的命令**列出 `kube-system` 命名空间里的报告**：

```
kubectl get policyreports.wgpolicyk8s.io -n kube-system  
  
NAME                    PASS   FAIL   WARN   ERROR   SKIP   AGE  
pol-verify-k8s-images   12     1      0      0       0      14m
```

这表示 `verify-k8s-images` 有了一份报告，其中**12 条满足策略要求**，**1 条不满足**。

用下面的命令查看**报告详情**：

```
kubectl describe policyreports.wgpolicyk8s.io -n kube-system pol-verify-k8s-images  
  
Name:         pol-verify-k8s-images  
Namespace:    kube-system  
# ...  
Results:  
  # ...  
  Message:    failed to verify image registry.k8s.io/etcd:3.5.6-0: .attestors[0].entries[0].keyless: subject mismatch: expected krel-trust@k8s-releng-prod.iam.gserviceaccount.com, received k8s-infra-gcr-promoter@k8s-artifacts-prod.iam.gserviceaccount.com  
  Policy:     kube-system/verify-k8s-images  
  Resources:  
    API Version:  v1  
    Kind:         Pod  
    Name:         etcd-kind-control-plane  
    Namespace:    kube-system  
    UID:          4be45338-7d30-4cac-a536-34165ba84fba  
  Result:         fail  
  Rule:           verify-k8s-images  
  Scored:         true  
  Source:         kyverno  
  Timestamp:  
    Nanos:    0  
    Seconds:  1681461047  
  # ...
```

运行 **registry.k8s.io/etcd:3.5.6-0** 的这个镜像与期望的 subject 不匹配。

## 改进策略

要修正 **registry.k8s.io/etcd** 镜像的 subject 不匹配问题，需要按下面的策略修改策略配置：

- 如果镜像匹配 `registry.k8s.io/kube-*` 或 `registry.k8s.io/coredns/*`，使用与初始策略相同的 `issuer` 和 `subject`。
- 如果镜像匹配 `registry.k8s.io/etcd`，使用另一组 `issuer` 和 `subject`。

只要在 `verifyImages` 里加一个新条目，就能让 [Kyverno](https://kyverno.io/) 应用这套新策略：

```
kubectl apply -f - <<EOF  
apiVersion: kyverno.io/v1  
kind: Policy  
metadata:  
  name: verify-k8s-images  
  namespace: kube-system  
spec:  
  validationFailureAction: Audit  
  background: true  
  rules:  
    - name: verify-k8s-images  
      match:  
        any:  
          - resources:  
              kinds:  
                - Pod  
      verifyImages:  
      # verify kube-* and coredns/* images   
      - imageReferences:  
        - registry.k8s.io/kube-*  
        - registry.k8s.io/coredns/*  
        verifyDigest: false  
        required: false  
        mutateDigest: false  
        attestors:  
        - entries:  
          - keyless:  
              issuer: https://accounts.google.com  
              subject: krel-trust@k8s-releng-prod.iam.gserviceaccount.com  
              rekor:  
                url: https://rekor.sigstore.dev  
      # verify etcd:* images  
      - imageReferences:  
        - registry.k8s.io/etcd:*  
        verifyDigest: false  
        required: false  
        mutateDigest: false  
        attestors:  
        - entries:  
          - keyless:  
              issuer: https://accounts.google.com  
              subject: k8s-infra-gcr-promoter@k8s-artifacts-prod.iam.gserviceaccount.com  
              rekor:  
                url: https://rekor.sigstore.dev  
EOF
```

[Kyverno](https://kyverno.io/) 应该很快就更新报告，此时**所有镜像都应该通过签名校验** 🎉

```
kubectl get policyreports.wgpolicyk8s.io -n kube-system  
  
NAME                    PASS   FAIL   WARN   ERROR   SKIP   AGE  
pol-verify-k8s-images   13     0      0      0       0      44m
```

---

## 总结

- **验证的对象是身份，不是密钥。** keyless 模式下策略里只有 `issuer` + `subject`，所以策略的粒度天然是"哪条流水线签的"，而不是"哪个镜像"。
- **`registry.k8s.io` 并不是一个统一的签名主体。** `kube-*`、`coredns/*` 由 `krel-trust@k8s-releng-prod` 签，`etcd` 由 `k8s-infra-gcr-promoter@k8s-artifacts-prod` 签；一条 `registry.k8s.io/*` 的通配规则必然漏掉后者。
- **先 `Audit` 再收紧是安全的推进路径。** 全文策略始终是 `validationFailureAction: Audit`，失败只进报告；确认报告干净之后，再改成 `Enforce` 才有依据。
- **`background: true` 让存量资源也被评估。** 没有它，报告只覆盖策略生效之后新建的 Pod，已经跑着的控制面 Pod 不会被算进去。
- **这是一次性成本的模板。** 同样的写法可以平移到任何"镜像来自某仓库、由某条流水线签名"的场景，只需要换 `imageReferences` 与 `attestors` 两组值。

一句话：所谓"校验控制面镜像"，落到实现上就是给每个镜像前缀找对它对应的签名身份，然后用 `Audit` 模式跑一段时间，看报告是否归零。
