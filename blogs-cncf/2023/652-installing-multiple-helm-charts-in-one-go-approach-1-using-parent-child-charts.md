# 一次安装多个 Helm Chart（方案一：父/子 Chart）

> 原文标题：Installing multiple helm charts in one go [Approach 1 – using parent/child charts]
> 原文链接：https://www.cncf.io/blog/2023/12/26/installing-multiple-helm-charts-in-one-go-approach-1-using-parent-child-charts/
> 发布日期：2023-12-26
> 原文作者：Sunny Bhambhani

---

## 核心要点

- 把三个相互关联的 Chart 写进父 Chart 的 `dependencies`（`repository: "file://./charts/<name>"`），一条 `helm install app01 ./app01/` 就装出了 webapp、backend、database 三层应用的 Deployment、Service 与 Pod。
- 父 Chart 的 `values.yaml` 以子 Chart 名为 key 覆盖其默认值：改两行 `replicaCount` 再 `helm upgrade --install`，副本数从 1/1/1 变成 backend 3、webapp 2、database 1。
- 目录结构是 `charts/` 下放子 Chart（示例共 10 个目录、26 个文件），子 Chart 仍各自保有完整的 `templates/`。
- 代价清晰：一个应用多出 N+1 个 `values.yaml`，父文件里的缩进层级必须与 `Chart.yaml` 中 `.dependencies[*].name` 严格对齐，否则覆盖不生效。
- 一次 release 管全部子 Chart，换来的是粗粒度：想单独发布某个组件，就得把 release 拆开。
- 作者另给了两条路：helmfile、或用 bash/脚本自己包一层。

## 导读

当集群里要装几十上百个 Chart，逐个 `helm install` 既慢又难维护版本关系。这篇文章给出三种解法里的第一种——父/子 Chart（也叫 umbrella chart）：用一个「包装 Chart」把有依赖关系的子 Chart 收进 `dependencies`，从此只面对一个 release、一个 `values.yaml`。文中用一个名为 app01 的三层应用做了完整演示：目录结构、Chart.yaml、安装与升级、副本数变化后的实际对象列表。最后作者也坦言这种做法的边界，并预告了 helmfile 与脚本两条路线。

---

Helm 是管理 `Kubernetes` 对象时非常好用的工具，在各家组织里被广泛采用。它确实改变了 Kubernetes 对象的管理方式，称得上游戏规则改变者。

只要一条命令，我们就能把多个相互关联的 Kubernetes 实体一起安装或升级，完全不必操心这些资源是怎么被创建出来的——重活都由 Helm 承担。

```
$ helm install [RELEASE_NAME] [REPO]/[CHART]
```

但这篇文章不打算讲 Helm 的基础，也不讲怎么安装或升级一个 Chart。它讲的是把 Chart 部署出去的另外几种方式。

假设你的需求是在某个 Kubernetes 集群上装 100 个以上的 Chart，你会怎么做？

我随口就能想到几种方案：

## 前置条件

- 一个可用的 Kubernetes 集群，权限齐备；本文用的是 minikube。
- 本机装好 kubectl 和 helm，用来与集群交互。
  - 参考：<https://kubernetes.io/docs/tasks/tools/>
  - 参考：<https://helm.sh/docs/intro/install/>

## 方案一

把相互关联的 Chart 打包到一起：创建一个父 Chart（也叫包装 Chart），让它把相关联的子 Chart 作为依赖。这样一旦安装父 Chart，所有子 Chart 的 Kubernetes 资源都会被部署——前提是这些子 Chart 在 `Chart.yaml` 里被标记为 enabled。

下图是这套结构的形状：父 Chart 只负责声明依赖，真正产出 Kubernetes 对象的是三个子 Chart。

{{< figure src="/images/posts/cncf/652-installing-multiple-helm-charts-in-one-go-approach-1-using-parent-child-charts/01-parent-child.svg"
    caption="父/子 Chart 结构：app01 在 dependencies 里声明 webapp、backend、database 三个子 Chart，每个子 Chart 各自渲染出自己的 Deployment、Service、HPA 与 Ingress。" >}}

下面是一个小例子，其中我有一个名为 app01 的三层应用。

- 如果你留意两条命令的输出：父 Chart 的 `Chart.yaml` 里，三个 Chart 都被列为依赖；而另一条命令里，每个子 Chart 都有自己的 Kubernetes 资源。

```
$ cat Chart.yaml
apiVersion: v2
name: app01
description: A Helm chart for app01 which contains FE, BE, DB.
version: 0.1.0
appVersion: 1.0.0
dependencies:
  - name: webapp
    version: "0.1.0"
    repository: "file://./charts/webapp"
    enabled: true
  - name: backend
    version: "0.1.0"
    repository: "file://./charts/backend"
    enabled: true
  - name: database
    version: "0.1.0"
    repository: "file://./charts/database"
    enabled: true
```

```
$ tree
.
├── Chart.yaml
├── charts
│   ├── backend
│   │   ├── Chart.yaml
│   │   ├── charts
│   │   ├── templates
│   │   │   ├── _helpers.tpl
│   │   │   ├── deployment.yaml
│   │   │   ├── hpa.yaml
│   │   │   ├── ingress.yaml
│   │   │   ├── service.yaml
│   │   │   └── serviceaccount.yaml
│   │   └── values.yaml
│   ├── database
│   │   ├── Chart.yaml
│   │   ├── charts
│   │   ├── templates
│   │   │   ├── _helpers.tpl
│   │   │   ├── deployment.yaml
│   │   │   ├── hpa.yaml
│   │   │   ├── ingress.yaml
│   │   │   ├── service.yaml
│   │   │   └── serviceaccount.yaml
│   │   └── values.yaml
│   └── webapp
│       ├── Chart.yaml
│       ├── charts
│       ├── templates
│       │   ├── _helpers.tpl
│       │   ├── deployment.yaml
│       │   ├── hpa.yaml
│       │   ├── ingress.yaml
│       │   ├── service.yaml
│       │   └── serviceaccount.yaml
│       └── values.yaml
└── values.yaml

10 directories, 26 files
```

- 当我们安装父 Chart 时，所有 Kubernetes 资源都会被部署出来。

```
$ helm install app01 ./app01/
NAME: app01
LAST DEPLOYED: Sat Dec  2 00:14:50 2023
NAMESPACE: default
STATUS: deployed
REVISION: 1
```

```
$ helm list -A
NAME    NAMESPACE       REVISION        UPDATED                                 STATUS          CHART           APP VERSION
app01   default         1               2023-12-02 00:14:50.075444065 +0530 IST deployed        app01-0.1.0     1.0.0
```

```
$ k get all
NAME                                  READY   STATUS    RESTARTS   AGE
pod/app01-backend-965cb9b5b-q7gqv     1/1     Running   0          17m
pod/app01-database-56bdbcd49c-bh4s2   1/1     Running   0          17m
pod/app01-webapp-5b67db8bdf-m6psg     1/1     Running   0          17m

NAME                     TYPE        CLUSTER-IP       EXTERNAL-IP   PORT(S)   AGE
service/app01-backend    ClusterIP   10.107.53.8      <none>        8080/TCP  17m
service/app01-database   ClusterIP   10.104.173.124   <none>        3306/TCP  17m
service/app01-webapp     ClusterIP   10.111.168.18    <none>        80/TCP    17m
service/kubernetes       ClusterIP   10.96.0.1        <none>        443/TCP   8d

NAME                             READY   UP-TO-DATE   AVAILABLE   AGE
deployment.apps/app01-backend    1/1     1            1           17m
deployment.apps/app01-database   1/1     1            1           17m
deployment.apps/app01-webapp     1/1     1            1           17m

NAME                                        DESIRED   CURRENT   READY   AGE
replicaset.apps/app01-backend-965cb9b5b     1         1         1       17m
replicaset.apps/app01-database-56bdbcd49c   1         1         1       17m
replicaset.apps/app01-webapp-5b67db8bdf     1         1         1       17m
```

- 还有一点值得注意：现在我们有 4 个 `values.yaml`（每个子 Chart 一个，父 Chart 一个）。
- 好处在于，只用父 Chart 的 `values.yaml` 就能把这三者一起管起来。
- 但要确保父 `values.yaml` 里子 Chart 的取值缩进正确，并且缩进在 `Chart.yaml` 中 `.dependencies[*].name` 所指定的 Chart 名之下。

```
$ cat values.yaml
webapp:
  replicaCount: 2

database:
  replicaCount: 1

backend:
  replicaCount: 3
```

- 这里我们只是改了所有子 Chart 的 `replicaCount`，然后升级这个 release。

```
$ helm upgrade --install app01 ./app01/
Release "app01" has been upgraded. Happy Helming!
NAME: app01
LAST DEPLOYED: Sat Dec  2 01:21:56 2023
NAMESPACE: default
STATUS: deployed
REVISION: 2
TEST SUITE: None
```

- 正如父 Chart 的 `values.yaml` 所指定，副本数现在分别涨到了 2 和 3。

> 💡 **译注**：父子 Chart 的 values 覆盖遵循「按子 Chart 名嵌套」的约定——父 values 里的 `webapp:` 段会被原样传给 `charts/webapp` 的 values，因此缩进层级一旦写错（比如把 `replicaCount` 提到顶层），Helm 不会报错，只会静默地把这个值传给父 Chart 本身，子 Chart 仍用默认值，排查起来很费时间。

```
$ k get deploy; k get pods
NAME             READY   UP-TO-DATE   AVAILABLE   AGE
app01-backend    3/3     3            3           105m
app01-database   1/1     1            1           105m
app01-webapp     2/2     2            2           105m
NAME                              READY   STATUS    RESTARTS   AGE
app01-backend-965cb9b5b-dg6gq     1/1     Running   0          38m
app01-backend-965cb9b5b-q7gqv     1/1     Running   0          105m
app01-backend-965cb9b5b-z92c8     1/1     Running   0          38m
app01-database-56bdbcd49c-bh4s2   1/1     Running   0          105m
app01-webapp-5b67db8bdf-c25kc     1/1     Running   0          38m
app01-webapp-5b67db8bdf-m6psg     1/1     Running   0          105m
```

- 如你所见，一条命令就部署了多个 Helm Chart，而用一个 `values.yaml` 我们就能管理它们全部。

## 方案二

使用 helmfile。

## 方案三

使用 bash 或其他脚本语言（我打算写一个小工具来完成这件事）。

另外，我正在写关于方案二和方案三的另一篇文章；除此之外还有其他多种做法可以达成同样的目标（欢迎分享你的想法和评论）。

Happy learning 🙂

---

## 总结

- **适用场景**：一组 Chart 总是同生共死、版本要一起走，且你希望用一份 values 表达整条业务线的配置差异。典型如一个微服务应用的前端、后端、数据库。
- **不适用场景**：组件各自独立发布、生命周期不同步。父 Chart 把它们的版本绑死在一个 release 上，单独回滚某一层会变得别扭。
- **落地检查点**：`repository: "file://./charts/<name>"` 指向本地目录，`helm dependency update` 不是必需但建议跑一遍；父 values 的嵌套 key 必须等于 `dependencies[*].name`；升级用 `helm upgrade --install` 幂等。
- **别忽略的运维细节**：`helm list -A` 里你只会看到一个 release，排查问题时需要 `helm get manifest` 才能看到子 Chart 各自渲染出的对象；不同子 Chart 的模板若撞了资源名（比如都叫 `fullname` 派生的 Service），会互相覆盖。
- 一句话：父/子 Chart 把「多个 release」的运维复杂度，换成了「一个 release + 一份 values 缩进」的编写复杂度。
