# KubeDirector：在 Kubernetes 上跑复杂有状态应用的简便方式

> 原文标题：KubeDirector: The easy way to run complex stateful applications on Kubernetes
> 原文链接：https://kubernetes.io/blog/2018/10/03/kubedirector-the-easy-way-to-run-complex-stateful-applications-on-kubernetes/
> 发布日期：2018-10-03
> 原文作者：Thomas Phelan（BlueData）

---

## 核心要点

- KubeDirector 用 **CRD** 扩展 Kubernetes，让 Hadoop、Spark、Cassandra、TensorFlow、Caffe2 这类非云原生有状态应用**不改一行代码**跑在集群上，不需要先按微服务模式拆解。
- 它把「应用长什么样」和「这次要起几个」拆成两个资源：`KubeDirectorApp`（应用元数据，如角色、`node_services`）与 `KubeDirectorCluster`（本次集群的 roles、replicas、resources）。
- 应用元数据 + 一个配置产物包就是全部描述，数据科学家不必写 Go 代码，接入新应用的边际成本很低。
- 部署只有两步：`make deploy` 起 KubeDirector，`kubectl create -f` 提交一个 `KubeDirectorCluster`；之后 Pod 与 Service 由 KubeDirector 自动生成。
- 每个节点都会拿到自己的 NodePort Service（SSH 22、Spark UI 8080/8081、Jupyter 8888 等），所以调试和访问不需要额外折腾。
- 2018 年 10 月时 KubeDirector 处于 **pre-alpha**，Apache v2 许可，是 BlueK8s 系列开源项目中的第一个。

## 导读

有状态应用一直是 Kubernetes 上最别扭的部分：StatefulSet 能给你稳定的网络标识和存储，但它只描述「一组一样的 Pod」，而 Hadoop、Spark、Cassandra 这类集群要的是「几种不同角色、彼此有连接关系、启动顺序有讲究」。KubeDirector 的思路是不去改应用，而是把「一类应用长什么样」抽象成一份可复用的 `KubeDirectorApp` 元数据，再用 `KubeDirectorCluster` 描述「这次按这份元数据起几台、给多少资源」。文章用 Spark 2.2.1 + Jupyter 和 Cassandra 3.11 两个例子演示了从部署到访问的完整流程。读完之后你能理解 CRD 式「应用目录」的设计动机，也能判断它在什么场景下比手写 StatefulSet + Helm chart 更划算。

---

KubeDirector 是一个开源项目，目标是让「在 Kubernetes 上运行复杂的有状态横向扩展应用集群」变得简单。KubeDirector 基于自定义资源定义（CRD）框架构建，充分利用 Kubernetes 原生的 API 扩展能力和设计哲学。这使它能够透明地集成 Kubernetes 的用户/资源管理，以及现有的客户端和工具。

我们最近[介绍了 KubeDirector 项目](https://medium.com/@thomas_phelan/operation-stateful-introducing-bluek8s-and-kubernetes-director-aa204952f619/)，它是我们称之为 BlueK8s 的更广泛开源 Kubernetes 计划的一部分。我很高兴地宣布，[KubeDirector](https://github.com/bluek8s/kubedirector/) 的 pre-alpha 代码现在可用了。在这篇博客里，我会展示它是怎么工作的。

KubeDirector 提供以下能力：

- 能够在不修改代码的情况下，在 Kubernetes 上运行非云原生的有状态应用。换句话说，不必为了贴合微服务设计模式而拆解这些已有应用。
- 原生支持保留应用专属的配置与状态。
- 与应用无关的部署模式，把新有状态应用接入 Kubernetes 的时间降到最低。

KubeDirector 让熟悉 Hadoop、Spark、Cassandra、TensorFlow、Caffe2 等数据密集型分布式应用的数据科学家，能够在 Kubernetes 上运行这些应用——学习曲线极浅，也不需要写 GO 代码。由 KubeDirector 控制的应用由一些基础元数据和一组关联的配置产物来定义。这些应用元数据被称为 `KubeDirectorApp` 资源。

下图是两个 CRD 的分工：`KubeDirectorApp` 描述「长什么样」，`KubeDirectorCluster` 描述「这次起多少」，KubeDirector 负责把两者合成实际的 Pod 与 Service：

{{< figure src="/images/posts/kubernetes/241-kubedirector-the-easy-way-to-run-complex-stateful-applications-on-kubernetes/01-crd-model.svg"
    caption="应用定义与集群实例解耦：同一份 KubeDirectorApp 可以被任意多个 KubeDirectorCluster 复用，roles 里的 replicas 才决定实际副本数。" >}}

要理解 KubeDirector 的组件，可以用类似下面的命令克隆 [GitHub](https://github.com/bluek8s/kubedirector/) 上的仓库：

```
git clone http://<userid>@github.com/bluek8s/kubedirector.
```

Spark 2.2.1 应用的 `KubeDirectorApp` 定义位于文件 `kubedirector/deploy/example_catalog/cr-app-spark221e2.json` 中。

```
~> cat kubedirector/deploy/example_catalog/cr-app-spark221e2.json
{
   "apiVersion": "kubedirector.bluedata.io/v1alpha1",
   "kind": "KubeDirectorApp",
   "metadata": {
       "name" : "spark221e2"
   },
   "spec" : {
       "systemctlMounts": true,
       "config": {
           "node_services": [
               {
                   "service_ids": [
                       "ssh",
                       "spark",
                       "spark_master",
                       "spark_worker"
                   ],
…
```

一个应用集群的配置被称为 `KubeDirectorCluster` 资源。一个示例 Spark 2.2.1 集群的 `KubeDirectorCluster` 定义位于文件 `kubedirector/deploy/example_clusters/cr-cluster-spark221.e1.yaml` 中。

```
~> cat kubedirector/deploy/example_clusters/cr-cluster-spark221.e1.yaml
apiVersion: "kubedirector.bluedata.io/v1alpha1"
kind: "KubeDirectorCluster"
metadata:
  name: "spark221e2"
spec:
  app: spark221e2
  roles:
  - name: controller
    replicas: 1
    resources:
      requests:
        memory: "4Gi"
        cpu: "2"
      limits:
        memory: "4Gi"
        cpu: "2"
  - name: worker
    replicas: 2
    resources:
      requests:
        memory: "4Gi"
        cpu: "2"
      limits:
        memory: "4Gi"
        cpu: "2"
  - name: jupyter
…
```

> 💡 **译注**：这里的关键设计是 `spec.app: spark221e2` 这一行——集群实例并不内联任何应用细节，只是按名字引用一份 `KubeDirectorApp`。这样一来「支持一个新应用」和「起一个集群」就变成两个独立动作：平台团队维护应用目录（角色、服务、systemd 单元、依赖），数据科学家只写 roles/replicas/resources。这也是它相对「每个应用手写一套 StatefulSet + Helm chart」的主要优势：应用差异被收敛进元数据，而不是散落在模板里。代价是元数据的表达能力就是平台的能力上限，遇到元数据没覆盖的定制需求仍然要改 KubeDirector 本身。

## 用 KubeDirector 在 Kubernetes 上运行 Spark

有了 KubeDirector，在 Kubernetes 上跑 Spark 集群就很轻松了。

首先，用 `kubectl version` 验证 Kubernetes（1.9 或更高版本）正在运行。

```
~> kubectl version
Client Version: version.Info{Major:"1", Minor:"11", GitVersion:"v1.11.3", GitCommit:"a4529464e4629c21224b3d52edfe0ea91b072862", GitTreeState:"clean", BuildDate:"2018-09-09T18:02:47Z", GoVersion:"go1.10.3", Compiler:"gc", Platform:"linux/amd64"}
Server Version: version.Info{Major:"1", Minor:"11", GitVersion:"v1.11.3", GitCommit:"a4529464e4629c21224b3d52edfe0ea91b072862", GitTreeState:"clean", BuildDate:"2018-09-09T17:53:03Z", GoVersion:"go1.10.3", Compiler:"gc", Platform:"linux/amd64"}
```

用下面的命令部署 KubeDirector 服务以及示例 `KubeDirectorApp` 资源定义：

```
cd kubedirector
make deploy
```

这些命令会启动 KubeDirector 的 Pod：

```
~> kubectl get pods
NAME                           READY     STATUS     RESTARTS     AGE
kubedirector-58cf59869-qd9hb   1/1       Running    0            1m
```

用 `kubectl get KubeDirectorApp` 列出已安装的 KubeDirector 应用：

```
~> kubectl get KubeDirectorApp
NAME           AGE
cassandra311   30m
spark211up     30m
spark221e2     30m
```

现在你可以用示例 `KubeDirectorCluster` 文件启动一个 Spark 2.2.1 集群，命令是 `kubectl create -f deploy/example_clusters/cr-cluster-spark211up.yaml`。然后验证 Spark 集群已经起来：

```
~> kubectl get pods
NAME                             READY     STATUS    RESTARTS   AGE
kubedirector-58cf59869-djdwl     1/1       Running   0          19m
spark221e2-controller-zbg4d-0    1/1       Running   0          23m
spark221e2-jupyter-2km7q-0       1/1       Running   0          23m
spark221e2-worker-4gzbz-0        1/1       Running   0          23m
spark221e2-worker-4gzbz-1        1/1       Running   0          23m
```

现在运行中的服务里包含了 Spark 的相关服务：

```
~> kubectl get service
NAME                                TYPE         CLUSTER-IP        EXTERNAL-IP    PORT(S)                                                    AGE
kubedirector                        ClusterIP    10.98.234.194     <none>         60000/TCP                                                  1d
kubernetes                          ClusterIP    10.96.0.1         <none>         443/TCP                                                    1d
svc-spark221e2-5tg48                ClusterIP    None              <none>         8888/TCP                                                   21s
svc-spark221e2-controller-tq8d6-0   NodePort     10.104.181.123    <none>         22:30534/TCP,8080:31533/TCP,7077:32506/TCP,8081:32099/TCP  20s
svc-spark221e2-jupyter-6989v-0      NodePort     10.105.227.249    <none>         22:30632/TCP,8888:30355/TCP                                20s
svc-spark221e2-worker-d9892-0       NodePort     10.107.131.165    <none>         22:30358/TCP,8081:32144/TCP                                20s
svc-spark221e2-worker-d9892-1       NodePort     10.110.88.221     <none>         22:30294/TCP,8081:31436/TCP                                20s
```

把浏览器指向 31533 端口，就能连上 Spark Master UI：

就这么简单！事实上，上面的例子里我们还在启动 Spark 集群的同时部署了一个 Jupyter notebook。

要启动另一个应用（比如 Cassandra），只需指定另一个 `KubeDirectorApp` 文件：

```
kubectl create -f deploy/example_clusters/cr-cluster-cassandra311.yaml
```

查看运行中的 Cassandra 集群：

```
~> kubectl get pods
NAME                              READY     STATUS    RESTARTS   AGE
cassandra311-seed-v24r6-0         1/1       Running   0          1m
cassandra311-seed-v24r6-1         1/1       Running   0          1m
cassandra311-worker-rqrhl-0       1/1       Running   0          1m
cassandra311-worker-rqrhl-1       1/1       Running   0          1m
kubedirector-58cf59869-djdwl      1/1       Running   0          1d
spark221e2-controller-tq8d6-0     1/1       Running   0          22m
spark221e2-jupyter-6989v-0        1/1       Running   0          22m
spark221e2-worker-d9892-0         1/1       Running   0          22m
spark221e2-worker-d9892-1         1/1       Running   0          22m
```

现在你在 Kubernetes 上同时有一个 Spark 集群（带 Jupyter notebook）和一个 Cassandra 集群在跑。用 `kubectl get service` 可以看到全部服务。

```
~> kubectl get service
NAME                                TYPE         CLUSTER-IP       EXTERNAL-IP   PORT(S)                                                   AGE
kubedirector                        ClusterIP    10.98.234.194    <none>        60000/TCP                                                 1d
kubernetes                          ClusterIP    10.96.0.1        <none>        443/TCP                                                   1d
svc-cassandra311-seed-v24r6-0       NodePort     10.96.94.204     <none>        22:31131/TCP,9042:30739/TCP                               3m
svc-cassandra311-seed-v24r6-1       NodePort     10.106.144.52    <none>        22:30373/TCP,9042:32662/TCP                               3m
svc-cassandra311-vhh29              ClusterIP    None             <none>        8888/TCP                                                  3m
svc-cassandra311-worker-rqrhl-0     NodePort     10.109.61.194    <none>        22:31832/TCP,9042:31962/TCP                               3m
svc-cassandra311-worker-rqrhl-1     NodePort     10.97.147.131    <none>        22:31454/TCP,9042:31170/TCP                               3m
svc-spark221e2-5tg48                ClusterIP    None             <none>        8888/TCP                                                  24m
svc-spark221e2-controller-tq8d6-0   NodePort     10.104.181.123   <none>        22:30534/TCP,8080:31533/TCP,7077:32506/TCP,8081:32099/TCP 24m
svc-spark221e2-jupyter-6989v-0      NodePort     10.105.227.249   <none>        22:30632/TCP,8888:30355/TCP                               24m
svc-spark221e2-worker-d9892-0       NodePort     10.107.131.165   <none>        22:30358/TCP,8081:32144/TCP                               24m
svc-spark221e2-worker-d9892-1       NodePort     10.110.88.221    <none>        22:30294/TCP,8081:31436/TCP                               24m
```

## 参与进来

KubeDirector 是一个完全开源、Apache v2 许可的项目——是我们称之为 BlueK8s 的更广泛计划中的第一个开源项目。KubeDirector 的 pre-alpha 代码刚刚发布，我们非常希望你能加入这个不断壮大的开发者、贡献者和采用者社区。

在 Twitter 上关注 [@BlueK8s](https://twitter.com/BlueK8s/)，并通过这些渠道参与进来：

- KubeDirector [Slack 聊天室](https://join.slack.com/t/bluek8s/shared_invite/enQtNDUwMzkwODY5OTM4LTRhYmRmZmE4YzY3OGUzMjA1NDg0MDVhNDQ2MGNkYjRhM2RlMDNjMTI1NDQyMjAzZGVlMDFkNThkNGFjZGZjMGY/)
- KubeDirector [GitHub 仓库](https://github.com/bluek8s/kubedirector/)

---

## 总结

- **问题定位准确**：Kubernetes 原语擅长「一组同构副本」，而数据密集型框架要的是「多角色 + 角色间协作 + 有状态」。KubeDirector 不去改造应用，而是在 CRD 层补上这层「应用形态」的表达能力。
- **两段式抽象是核心**：`KubeDirectorApp` 是应用目录（角色、`node_services`、配置产物），`KubeDirectorCluster` 是实例（roles / replicas / resources）。前者由平台维护、可复用，后者由使用者编写、只关心规模与配额。
- **对使用者的门槛确实低**：不需要写 Go、不需要理解 controller 内部实现，两条 `kubectl create -f` 就能起 Spark + Jupyter 或 Cassandra；每个节点自带 NodePort Service，SSH 和 Web UI 直接可达。
- **它的边界**：应用必须能被「元数据 + 配置产物」描述清楚。如果你的定制逻辑需要改启动流程或注入非常规 sidecar，仍然得回到改 KubeDirector 或者自己写 operator。
- **历史状态**：发文时是 pre-alpha、`v1alpha1` API、项目在 BlueK8s 旗下。它代表的是 2018 年前后的一类尝试——用「应用目录」而不是「通用 operator SDK」来降低有状态应用上云的门槛。

一句话概括：KubeDirector 把「应用长什么样」变成一份可复用的 CRD，于是接入新有状态应用不再是写代码，而是填元数据。
