# 在 Kubernetes 集群中巧用 ServiceAccount 管理 imagePullSecrets

> 原文标题：Smart Uses of imagePullSecrets in Kubernetes Cluster with ServiceAccounts
> 原文链接：https://www.cncf.io/blog/2025/06/20/smart-uses-of-imagepullsecrets-in-kubernetes-cluster-with-serviceaccounts/
> 发布日期：2025-06-20

---

## 核心要点

- 私有仓库拉取镜像必须提供 `imagePullSecrets`，但把它逐个写进每个 Deployment / Pod 的 YAML，一旦 Secret 改名就要重新 apply 全部对象。
- 更好的做法是把 `imagePullSecrets` 挂到 **ServiceAccount** 上：Pod 在创建时由准入控制器自动补全 `spec.imagePullSecrets`，业务 YAML 一行不用改。
- Secret 类型必须是 `kubernetes.io/dockerconfigjson` 或 `docker-registry`，取决于用 imperative 还是 declarative 方式创建。
- 排查拉取失败的固定套路是 `kubectl describe pod POD_NAME` 看 Events；常见的报错是 `pull access denied` 和 `repository does not exist`，最终状态落到 `ImagePullBackOff`。
- 这套做法与发行版无关，minikube、EKS、AKS、GKE 都适用。

## 导读

这是一篇很短的实操笔记，解决的是一个非常具体的问题：几百个 YAML 文件里都写死了同一个 Secret 名字，Secret 一改名就全废。作者的方案是把这层依赖往上移一层，交给 ServiceAccount 承担。文章先快速过一遍 `kubectl create deployment` 的完整链路，再解释 imagePullSecrets 的作用时机，最后给出可复现的命令序列和排错方法。

---

如今 Kubernetes 无处不在，容器镜像也是如此；出于安全等 N 多原因（安全是其中最重要的一个），从私有仓库拉取镜像已经是常态。

## 回顾

在深入之前先给你提个醒：假设我执行 `kubectl create deployment nginx --image nginx`，你觉得会发生什么？

1. kubectl 先用 kubeconfig 向 API server 完成身份认证。

2. 然后它用我们提供的值（Deployment 名为 nginx、镜像为 nginx，以及一些默认值）构造出 Deployment 对象，再向 API server 发送请求。

3. API server 校验请求与对象定义。

4. 对象随后被存入 etcd 数据存储。

5. 接着 controller manager 中的 Deployment controller 登场，创建一个 ReplicaSet。

6. ReplicaSet 再创建 Pod（我们的 nginx 镜像就是在这里被用到的）。

7. 然后 scheduler 根据多种条件把 Pod 分配到某个节点上运行。如果感兴趣，可以看我上一篇文章了解后台都发生了什么：<https://kubernetes.io/blog/2023/01/12/protect-mission-critical-pods-priorityclass/#resource-management-in-kubernetes>

8. 节点确定后，节点上运行的 kubelet 负责管理这个 Pod。

9. Pod 被调度到具体节点后，kubelet 检查要用的镜像是否已经存在。

- 如果本地已有，就直接使用。
- 如果没有，则从仓库拉取镜像。
- 如果仓库是公共的，一切顺利：拉取镜像、运行 Pod，完事。

## 什么时候会用到 imagePullSecrets？

– 假设仓库是私有的，这就是 imagePullSecrets 发挥作用的地方。

– Kubernetes 需要凭据来通过仓库认证，才能拉取镜像。

## 它是怎么工作的？

– 首先，我们需要创建一个 Secret，其中包含 Docker 仓库的凭据和若干信息，例如 server 名、用户名、密码、邮箱等。

– 这个 Secret 既可以用 imperative 方式创建，也可以用 declarative 方式创建。

– **提醒一下**：根据你选择的创建方式，Secret 的类型必须是 **kubernetes.io/dockerconfigjson** 或 **docker-registry**。

– Secret 创建后，必须挂到 Pod 上才能被使用。

– 只需在 Pod / Deployment / StatefulSet 的 YAML 文件里加上下面这段内容。我的 Secret 名字是 `dockersec`，你可以按需改名。

```yaml
spec:
  imagePullSecrets:
    - name: dockersec
```

– 在拉取镜像之前，kubelet 会检查镜像是否来自私有仓库。如果是，它会在 spec 里寻找 imagePullSecrets。

– 如果没有正确的 imagePullSecrets，镜像拉取会失败并报 `ImagePullBackOff`。

下面是使用 declarative 方式创建 Secret 后，`kubectl get secrets -o yaml dockersec` 的输出，注意 `type` 字段：

```
apiVersion: v1
data:
  .dockerconfigjson: ENCODED_JSON_OBJECT
kind: Secret
metadata:
  name: dockersec
  namespace: default
type: kubernetes.io/dockerconfigjson
```

## 问题

– 现在假设你有几百个 YAML 文件和几百个 Kubernetes 对象，都需要用到这个 imagePullSecrets。

– 你想着只做一次，手动搞定算了；但想象一下，如果有一天这个 Kubernetes Secret 的名字变了呢？

– 也许是因为组织决定按环境（prod/preprod/staging 等）统一所有 Kubernetes 对象的命名规范。

  – 或者组织要迁移到别的仓库、别的镜像提供商。

  – 或者应用正在按不同的 namespace 或功能做重构。

  – 原因可以有很多，而把所有改动重新 apply 一遍既麻烦又累人。

一种思路是用 helm chart 来管理所有 Kubernetes 对象，只要 chart 结构正确，这类改动会非常直接：改一下 values 文件里的 Secret 名字，然后 upgrade 一下 chart，就完事了。

但如果我们没用 helm 这类包管理器，只是在用原生 YAML 文件，也有一个很漂亮的办法。

## 漂亮的办法！

我们可以把 imagePullSecrets 挂到 ServiceAccount 上；凡是使用了该 ServiceAccount 的地方，都会自动在对应对象（比如 Pod）里填充 imagePullSecrets。

– 下面是我当时的 Kubernetes 对象状态：没有 Secret，只有一个默认 ServiceAccount，Pod 里也没有更新 imagePullSecrets。

```
$ k get secrets
No resources found in default namespace.
$ k get sa
NAME      SECRETS   AGE
default   0         33m
$ k get pods
NAME                       READY   STATUS             RESTARTS   AGE
nginx-65fd88fc88-8xjc9     0/1     ImagePullBackOff   0          32m
```

{{< figure src="/images/posts/cncf/1231-smart-uses-of-imagepullsecrets-in-kubernetes-cluster-with-serviceaccounts/01-sa-injection.svg" caption="Secret 只在 ServiceAccount 上声明一次，Pod 创建时由准入控制器把 imagePullSecrets 注入进去，kubelet 再据此向私有仓库认证。" >}}

– 创建 docker-registry 类型的 Secret

```
$ k create secret docker-registry dockersec --docker-server=DOCKER_REGISTRY --docker-username=USERNAME --docker-password=PASSWORD
secret/dockersec created
$ k get secret
NAME        TYPE                             DATA   AGE
dockersec   kubernetes.io/dockerconfigjson   1      3s
```

– 给默认 ServiceAccount 打上 imagePullSecrets。按需你也可以换成任意 ServiceAccount。

```
$ kubectl patch serviceaccount default -p '{"imagePullSecrets": [{"name": "dockersec"}]}'
serviceaccount/default patched
$ k get sa
NAME      SECRETS   AGE
default   0         35m
```

– 或者你也可以手动编辑 ServiceAccount，加上下面这段内容。

```yaml
imagePullSecrets:   # ADD
  - name: dockersec # ADD
```

```
$ k get sa default -o yaml
apiVersion: v1
imagePullSecrets:   # ADD
- name: dockersec   # ADD
kind: ServiceAccount
metadata:
  name: default
  namespace: default
```

– 现在来看看实际效果，删掉那个处于失败状态的 Pod。

```
$ k delete pod nginx-65fd88fc88-8xjc9 --force
```

– 查看 Pod 的事件，这次它成功从私有仓库拉取了镜像。

```
Events:
  Type    Reason     Age                 From               Message
  ----    ------     ----                ----               -------
  Normal  Scheduled  65s                 default-scheduler  Successfully assigned default/nginx-65fd88fc88-w8mph to minikube
  Normal  Pulling    64s                 kubelet            Pulling image "sunnybhambhani/test:v1"
  Normal  Pulled     37s                 kubelet            Successfully pulled image "sunnybhambhani/test:v1" in 30.288s (30.288s including waiting). Image size: 567185619 bytes.
  Normal  Created    21s (x3 over 36s)   kubelet            Created container: test
  Normal  Started    21s (x3 over 36s)   kubelet            Started container test
```

– 有意思的地方在于，imagePullSecrets 是被自动加到对象上的。

```
$ k get pods nginx-65fd88fc88-w8mph -o yaml | grep -i serviceaccountname
serviceAccountName: default
$ k get pods nginx-65fd88fc88-w8mph -o yaml | grep -i imagepullse -A 1
  imagePullSecrets:
  - name: dockersec
```

{{< figure src="/images/posts/cncf/1231-smart-uses-of-imagepullsecrets-in-kubernetes-cluster-with-serviceaccounts/02-compare.svg" caption="两种做法的差别只在于「Secret 名字写几遍」：写 N 遍就要改 N 处，写 1 遍就只改 ServiceAccount。" >}}

> 💡 **译注**：为什么 Pod 里会"自动出现"这个字段？因为 Pod 创建时要经过 `ServiceAccount` 准入控制器（admission controller），它会把 ServiceAccount 上的 `imagePullSecrets` 合并进 Pod 的 `spec.imagePullSecrets`——是**真的写进了 Pod 对象**，不是运行时借用。所以这条规则只对**新建**的 Pod 生效，已经在跑的旧 Pod 不会因为你 patch 了 ServiceAccount 就拿到凭据，必须重建。这也是作者要先 `delete pod` 再观察的原因。

## 额外提示

– 如果 Pod 没在运行状态，原因可能有很多。

– 直接 describe 这个 Pod，看看后台到底发生了什么。

– `kubectl describe pod POD_NAME | awk '/^Events:/ {found=1; next} found'` 的作用是：找到以 Events 开头的那一行，一旦找到就打印它后面的所有行。

– 日志清楚地说明：请求访问该资源被拒绝，Pod 状态随即变成 ImagePullBackOff。

```
$ kubectl describe pod nginx-65fd88fc88-8xjc9 | awk '/^Events:/ {found=1; next} found'
  Type     Reason     Age                 From               Message
  ----     ------     ----                ----               -------
  Normal   Scheduled  7m21s               default-scheduler  Successfully assigned default/nginx-65fd88fc88-8xjc9 to minikube
  Normal   Pulling    4m17s (x5 over 7m20s)   kubelet        Pulling image "REGISTRY/test:v1"
  Warning  Failed     4m14s (x5 over 7m17s)   kubelet        Failed to pull image "REGISTRY/test:v1": Error response from daemon: pull access denied for REGISTRY/test, repository does not exist or may require 'docker login': denied: requested access to the resource is denied
  Warning  Failed     4m14s (x5 over 7m17s)   kubelet        Error: ErrImagePull
  Warning  Failed     2m41s (x19 over 7m16s)  kubelet        Error: ImagePullBackOff
  Normal   BackOff    2m20s (x21 over 7m16s)  kubelet        Back-off pulling image "REGISTRY/test:v1"
```

## 参考

– Google。

– Kubernetes 文档（<https://kubernetes.io/docs/home/>）。

– `kubectl explain`。

– Linux man pages。

PS：这套做法适用于任何 Kubernetes 发行版：minikube、Elastic Kubernetes Service（EKS）、Azure Kubernetes Service（AKS）、Google Kubernetes Engine（GKE）等。

希望这些内容对你有帮助！欢迎补充你的想法和经验。Happy Learning 😄

URL: [A smarter way to use imagePullSecrets in Kubernetes Cluster using ServiceAccounts – DEV Community](https://dev.to/aws-builders/simplify-imagepullsecrets-with-serviceaccounts-in-kubernetes-2oc8)

---

## 总结

- **问题的本质是"重复引用"**：Secret 名字散落在 N 个 YAML 里，任何改名都变成 N 次 apply；挂到 ServiceAccount 上把 N 收敛成 1。
- **机制是准入期注入，不是运行时解析**：`imagePullSecrets` 会被真正写进 Pod spec，因此只影响新建 Pod；改完 ServiceAccount 记得滚动重启工作负载。
- **Secret 类型容易踩错**：`kubectl create secret docker-registry` 生成的是 `kubernetes.io/dockerconfigjson`；手写 YAML 时若指定 `docker-registry` 类型，字段名是 `.dockercfg` 而不是 `.dockerconfigjson`。
- **排错先看 Events**：`ImagePullBackOff` 本身只是结果，`pull access denied` / `repository does not exist` 才是原因；`describe pod` 加管道过滤 Events 是最快的入口。
- **边界**：ServiceAccount 是 namespace 级的，跨 namespace 的工作负载要各自配置；同时 ServiceAccount 上的凭据对所有使用它的 Pod 生效，安全上等于把这个仓库的拉取权限授予了这些 Pod，需要配合 RBAC 控制谁能修改 ServiceAccount。
