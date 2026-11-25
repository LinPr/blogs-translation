# 用 Helm 创建 PostgreSQL 集群

> 原文标题：Creating a PostgreSQL Cluster using Helm
> 原文链接：https://kubernetes.io/blog/2016/09/creating-postgresql-cluster-using-helm/
> 发布日期：2016-09-09
> 原文作者：Jeff McCormick（Crunchy Data）

---

## 核心要点

- 用 Helm（当时的 Kubernetes 包管理器）一条 `helm install ./crunchy-postgres` 就能在集群里拉起一套 PostgreSQL 9.5 流复制集群：一个可读写的 master，一个只读的异步 replica。
- 一套 Chart 只有 5 个文件：`values.yaml` 集中放密码等参数，两个 Service 模板（master/replica）做代理，一个 master Pod 模板，一个 replica 的 ReplicationController 模板。
- 选 ReplicationController 而不是单 Pod 来跑 replica，是为了让副本数可以随时用 `kubectl scale rc crunchy-replica --replicas=2` 动态扩。
- 验证复制是否生效的方法很直接：在 master 上查 `pg_stat_replication`、建表插数据，再去 replica 上 `table foo` 看数据是否同步过来。
- replica 首次启动并开始从 master 复制大约需要 60 秒，这段时间内的行为是理解「异步复制」边界的关键。
- 结论：Chart 的价值在于把「复杂的分布式应用」打成可复用的包，PostgreSQL 集群这类原本繁琐的部署被压成一条命令。

## 导读

这篇是 Helm 还很早期时的实战示例：它回答的是「怎么把一个有状态的多实例数据库塞进 Kubernetes，并且不靠手写一堆 YAML」。作者用 Crunchy Data 的 `crunchy-postgres` Chart 演示了从 `helm init` 到 `kubectl scale` 的完整闭环，包括如何验证主从复制真的在工作。读完你能拿到一份可复现的验证脚本，也能看清当时的分工：master 用一个裸 Pod、replica 用 ReplicationController，二者靠两个 Service 分别暴露读写与只读入口。需要注意文中命令对应的是 Helm 的 legacy 版本（`helm init`），与今天的 Helm 3 完全不同，理解版本差异比照抄命令更重要。

---

[Crunchy Data](http://www.crunchydata.com/) 提供了一套开源的 PostgreSQL 及 PostgreSQL 相关容器。Crunchy PostgreSQL Container Suite 包含了用于部署、监控和管理开源 PostgreSQL 数据库的容器，更多细节见这个 GitHub [仓库](https://github.com/crunchydata/crunchy-containers)。

本文中我们将展示如何用 [Helm](https://github.com/kubernetes/helm)（一个 Kubernetes 包管理器）部署 PostgreSQL 集群。供参考，文中使用的 Crunchy Helm Chart 示例位于[这里](https://github.com/CrunchyData/crunchy-containers/tree/master/examples/kubehelm/crunchy-postgres)，预构建好的容器可以在 DockerHub 的[这个位置](https://hub.docker.com/u/crunchydata/dashboard/)找到。

这个示例会在你的 Kubernetes 集群里创建以下内容：

- postgres master service
- postgres replica service
- postgres 9.5 master 数据库（Pod）
- postgres 9.5 replica 数据库（ReplicationController）

这个示例创建的是一个简单的 Postgres 流复制部署：一个 master（读写），以及一个异步 replica（只读）。你可以动态扩增 replica 的数量。

下图示意这套 Chart 落地后的连接路径与复制关系：

{{< figure src="/images/posts/kubernetes/108-creating-postgresql-cluster-using-helm/01-flow.svg" caption="Chart 建立两个 Service 作为入口：crunchy-master 指向可读写的 master Pod，crunchy-replica 指向只读副本；副本的复制不是由 Kubernetes 完成的，而是 PostgreSQL 自身的流复制，Kubernetes 只负责把它们调度起来并按期望副本数维持运行。" >}}

**内容**

这个示例由以下若干 Chart 文件组成：

|  |  |
| --- | --- |
| values.yaml | 这个文件包含一些取值，你可以在数据库模板中引用它们，从而在一个地方集中指定数据库密码之类的值 |
| templates/master-pod.yaml | postgres master 数据库 Pod 的定义。这个文件会导致创建一个 postgres master Pod。 |
| templates/master-service.yaml | postgres master 数据库会创建一个 Service 作为代理。这个文件会导致创建一个 Service，用于代理对 master 数据库的调用。 |
| templates/replica-rc.yaml | postgres replica 数据库由这个文件定义。这个文件会导致创建一个 ReplicationController，从而可以按需扩增 postgres replica 容器。 |
| templates/replica-service.yaml | 这个文件会导致为 replica 数据库容器创建 Service 代理。 |

**安装**

按照 Helm 的 GitHub 文档[安装 Helm](https://github.com/kubernetes/helm#install)，然后按如下方式安装示例：

```
helm init

cd crunchy-containers/examples/kubehelm

helm install ./crunchy-postgres
```

> 💡 **译注**：`helm init` 是 Helm 2 时代才有的命令，它在集群里安装 Tiller（Helm 的服务端组件）并初始化本地仓库；Helm 3 已彻底移除 Tiller 与 `helm init`，安装 Chart 直接用 `helm install <release> ./crunchy-postgres`，也不再需要给服务端授权。读这段时请把它当作历史语境，不要原样照抄到新集群上。

**测试**

安装完 Helm Chart 之后，你会看到以下 Service：

```
kubectl get services  
NAME              CLUSTER-IP   EXTERNAL-IP   PORT(S)    AGE  
crunchy-master    10.0.0.171   \<none\>        5432/TCP   1h  
crunchy-replica   10.0.0.31    \<none\>        5432/TCP   1h  
kubernetes        10.0.0.1     \<none\>        443/TCP    1h
```

replica 开始与 master 进行复制大约需要一分钟。要测试复制是否生效，可以用下面这条命令查看复制是否已经在进行，提示输入密码时输入密码：

```
psql -h crunchy-master -U postgres postgres -c 'table pg\_stat\_replication'
```

如果你看到查询返回了一行结果，说明 master 正在向 slave 复制。试着在 master 上创建一些数据：

```
psql -h crunchy-master -U postgres postgres -c 'create table foo (id int)'

psql -h crunchy-master -U postgres postgres -c 'insert into foo values (1)'
```

然后验证数据是否已复制到 slave：

```
psql -h crunchy-replica -U postgres postgres -c 'table foo'
```

你可以通过运行下面这条 Kubernetes 命令来扩增只读 replica 的数量：

```
kubectl scale rc crunchy-replica --replicas=2
```

replica 启动并开始从 master 复制需要 60 秒。

Kubernetes 的 Helm 与 Charts 项目提供了一条精简的路径，把复杂应用打包并部署到 Kubernetes 集群上。部署 PostgreSQL 集群有时确实颇具挑战，但用 Helm 和 Chart 之后这个任务被大大简化了。

- [下载](http://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 通过 [Slack](http://slack.k8s.io/) 与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- Chart 的本质是把「一份 values + 一组参数化模板」打包：密码这类跨组件共享的值只写一次，多个模板引用同一处，避免同一配置散落在几十个 YAML 里。
- master 用裸 Pod、replica 用 ReplicationController 是刻意的非对称设计：master 是有状态的单实例，扩它没有意义；replica 是无状态只读副本，才适合横向扩展。
- 两个 Service 把「读写入口」与「只读入口」在集群内部分开，应用可以通过连不同的 Service 名来选择走主库还是从库，不需要在客户端硬编码 IP。
- 异步复制的边界要靠时间与实测来确认：文中 60 秒的启动复制延迟意味着刚写入的数据在 replica 上可能读不到，依赖「写完立刻读从库」的业务会踩坑。
- 这是 Helm 2 时代的文档，`helm init`/Tiller 已不存在；把示例迁移到 Helm 3 时，命令与权限模型都要重写。
