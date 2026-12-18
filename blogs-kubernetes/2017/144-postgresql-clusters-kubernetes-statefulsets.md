# 使用 StatefulSet 部署 PostgreSQL 集群

> 原文标题：Deploying PostgreSQL Clusters using StatefulSets
> 原文链接：https://kubernetes.io/blog/2017/02/postgresql-clusters-kubernetes-statefulsets/
> 发布日期：2017-02-24
> 原文作者：Jeff McCormick（Crunchy Data）

---

## 核心要点

- StatefulSets 是 Kubernetes 1.5 引入的特性（此前叫 PetSets），本示例要求集群版本不低于 1.5.0，用 kubeadm 在 CentOS 7 上部署。
- 集群不选主：StatefulSet 给每个 Pod 分配唯一且稳定的 ordinal，容器启动时自检序号，ordinal 为 0 的成为 master，其余一律成为 replica。
- 主从各有一个 Service（pgset-master / pgset-replica）；master 容器启动时用 Service Account 把自己的标签改成主库选择器，让流量打到正确的 Pod。
- 三个 Pod 共享同一个 NFS PersistentVolumeClaim（pgset-pvc），容器用 Pod 主机名在共享路径下建子目录，实现「共享存储、互不干扰」。
- 部署方式由容器的 `PG_MODE` 环境变量决定，StatefulSet 场景下设为 `PG_MODE=set`；副本在 PostgreSQL 集群内是只读的。

## 导读

这篇文章用一套可复制的步骤，回答了一个当时很实际的问题：在 Kubernetes 1.5 之前要靠 Helm chart 才能拼出来的 PostgreSQL 集群，能不能只用一个原生对象描述出来？答案是 StatefulSet。作者没有引入任何外部选主组件，而是把「谁是主库」这件事压到了 StatefulSet 的 ordinal 上——序号 0 就是主库，这个约定简单到几乎不像高可用方案。文章给出了从装 NFS、拉镜像、跑脚本到 `kubectl scale` 扩容、验证持久化目录的完整路径，也顺带暴露了这套方案的边界：角色分配是静态的，主库挂了不会自动提升副本。读完你能亲手复现一个双节点 PostgreSQL 集群，并清楚它离生产可用的高可用还差什么。

---

*编者按：今天的客座文章来自 Crunchy Data 的开发者 Jeff McCormick，演示如何用 Kubernetes 新的 StatefulSet 特性搭建一个 PostgreSQL 集群。*

在[早前的一篇文章](https://kubernetes.io/blog/2016/09/creating-postgresql-cluster-using-helm)里，我描述了如何用 Kubernetes 包管理器 [Helm](https://github.com/kubernetes/helm) 部署 PostgreSQL 集群。下面这个示例给出的是用 Kubernetes 新的 [StatefulSets](https://kubernetes.io/docs/concepts/abstractions/controllers/statefulsets/) 特性搭建 PostgreSQL 集群的步骤。

**StatefulSets 示例**

**步骤 1** - 准备 Kubernetes 环境

StatefulSets 是在 [Kubernetes 1.5](https://kubernetes.io/blog/2016/12/kubernetes-1-5-supporting-production-workloads/) 中实现的新特性（更早的版本里它叫 PetSets）。因此，跑这个示例需要一套 1.5.0 或更高版本的 Kubernetes 环境。

本文的示例在 CentOS 7 上使用 [kubeadm](https://kubernetes.io/docs/admin/kubeadm/) 部署。关于 kubeadm 提供了什么、如何部署 Kubernetes 集群，可以参考[这里](http://linoxide.com/containers/setup-kubernetes-kubeadm-centos)。

**步骤 2** - 安装 NFS

本文示例用 NFS 提供 Persistent Volume，但任何共享文件系统都可以（例如 ceph、gluster）。

示例脚本假设你的 NFS 服务器运行在本机，且主机名能解析到一个已知 IP 地址。

概括来说，在 CentOS 7 主机上让 NFS 工作起来的步骤如下：

```
sudo setsebool -P virt\_use\_nfs 1

sudo yum -y install nfs-utils libnfsidmap

sudo systemctl enable rpcbind nfs-server

sudo systemctl start rpcbind nfs-server rpc-statd nfs-idmapd

sudo mkdir /nfsfileshare

sudo chmod 777 /nfsfileshare/

sudo vi /etc/exports

sudo exportfs -r
```

`/etc/exports` 文件里应该有一行类似下面这样的内容，只需把 IP 换成你实际使用的地址：

```
/nfsfileshare 192.168.122.9(rw,sync)
```

做完这些步骤，NFS 就应该在测试环境中运行起来了。

**步骤 3** - 克隆 Crunchy PostgreSQL 容器套件

本文使用的示例位于 Crunchy Containers 的 GitHub 仓库，见[这里](https://github.com/CrunchyData/crunchy-containers.git)。把 Crunchy Containers 仓库克隆到你的测试 Kubernetes 主机上，然后进入示例目录：

```
cd $HOME

git clone https://github.com/CrunchyData/crunchy-containers.git

cd crunchy-containers/examples/kube/statefulset
```

接着拉取 Crunchy PostgreSQL 容器镜像：

```
docker pull crunchydata/crunchy-postgres:centos7-9.5-1.2.6
```

**步骤 4** - 运行示例

开始之前，需要先设置示例用到的几个环境变量：

```
export BUILDBASE=$HOME/crunchy-containers

export CCP\_IMAGE\_TAG=centos7-9.5-1.2.6
```

`BUILDBASE` 是你克隆仓库的位置，`CCP\_IMAGE\_TAG` 是我们要使用的容器镜像版本。

然后运行示例：

```
./run.sh
```

这个脚本会创建若干 Kubernetes 对象，包括：

- Persistent Volumes（pv1、pv2、pv3）
- Persistent Volume Claim（pgset-pvc）
- Service Account（pgset-sa）
- Services（pgset、pgset-master、pgset-replica）
- StatefulSet（pgset）
- Pods（pgset-0、pgset-1）

此时 Kubernetes 环境中会有两个 Pod 在运行：

```
$ kubectl get pod

NAME      READY     STATUS    RESTARTS   AGE

pgset-0   1/1       Running   0          2m

pgset-1   1/1       Running   1          2m
```

Pod 创建完成后的部署形态如下图所示：

**步骤 5** - 刚才发生了什么？

这个示例会部署一个 StatefulSet，再由它创建两个 Pod。

这两个 Pod 里的容器运行 PostgreSQL 数据库。对 PostgreSQL 集群而言，我们需要其中一个容器承担 master 角色，其余容器承担 replica 角色。

那么，容器是如何判断谁当 master、谁当 replica 的？

这正是新的 StatefulSet 机制发挥作用的地方：它给集合中的每个 Pod 分配一个唯一的 ordinal 值。

StatefulSet 提供的唯一 ordinal 值总是从 0 开始。容器初始化时，每个容器都会检查分配给自己的 ordinal 值。ordinal 为 0 的容器会在 PostgreSQL 集群中承担 master 角色；对于其他所有 ordinal 值，容器承担 replica 角色。这是一种非常简单的服务发现形式，而它之所以能成立，全靠 StatefulSet 的机制。

> 💡 **译注**：ordinal 之所以能当「身份」用，是因为 StatefulSet 保证了它背后的三件事：Pod 名字固定为 `<statefulset>-<ordinal>`、主机名与名字一致、重建时仍用同一个序号和同一份存储。相比 Deployment 里 Pod 名字随机、彼此可互换，StatefulSet 的成员是「不可互换」的，所以容器才能放心地把序号读成角色。

下图是这个机制的效果——序号是静态分配的，角色也就跟着静态确定：

![StatefulSet 保证每个成员拿到稳定的序号与主机名，容器启动时只需判断 ordinal 是否为 0 就能决定当主库还是副本；扩容出来的新成员天然是副本，不需要额外的选主组件参与。](/images/posts/kubernetes/144-postgresql-clusters-kubernetes-statefulsets/01-ordinal-roles.svg)

PostgreSQL 副本被配置为通过一个专用于 master 数据库的 Service 连接主库。为了支撑这种复制关系，示例为 master 角色和 replica 角色分别创建了一个 Service。副本一旦连上，就开始从 master 复制状态。

在容器初始化过程中，master 容器会使用一个 [Service Account](https://kubernetes.io/docs/user-guide/service-accounts/)（pgset-sa）把自己的容器标签改成与 master Service 的选择器匹配。修改标签这件事很重要，它让发往 master 数据库的流量能够到达 StatefulSet 中正确的那个容器。集合中其他所有 Pod 默认采用 replica Service 的标签。

**步骤 6** - 部署图

示例最终得到的部署形态如下图所示：

在这个部署里，master 有一个 Service，replica 另有一个 Service。副本已连接到 master，状态复制已经开始。

Crunchy PostgreSQL 容器还支持其他形式的集群部署，部署形态由容器的 `PG\_MODE` 环境变量决定。在 StatefulSet 部署的场景下，该值设为：`PG\_MODE=set`

这个环境变量相当于给容器的初始化逻辑一个提示，告诉它我们打算采用哪种部署形态。

**步骤 7** - 测试示例

下面的测试假设 `psql` 客户端已经安装在测试系统上。如果没有，可以这样安装：

```
sudo yum -y install postgresql
```

此外，下面的测试假设被测环境的 DNS 能解析到 Kube DNS，且 DNS 搜索路径已按对应的 Kube namespace 与 domain 配置好。master 服务名为 `pgset-master`，replica 服务名为 `pgset-replica`。

测试 master 的方法如下（密码是 `password`）：

```
psql -h pgset-master -U postgres postgres -c 'table pg\_stat\_replication'
```

如果一切正常，上面的命令会返回输出，表明有一个副本正在连接 master。

接着测试 replica：

```
psql -h pgset-replica -U postgres postgres  -c 'create table foo (id int)'
```

上面的命令应该失败，因为副本在 PostgreSQL 集群中是**只读**的。

然后扩容这个集合：

```
kubectl scale statefulset pgset --replicas=3
```

上面的命令应该成功创建一个名为 **pgset-2** 的新副本 Pod，如下图所示：

**步骤 8** - 持久化是怎么回事

看一下 NFS 挂载路径上持久化下来的 PostgreSQL 数据文件：

```
$ ls -l /nfsfileshare/

total 12

drwx------ 20   26   26 4096 Jan 17 16:35 pgset-0

drwx------ 20   26   26 4096 Jan 17 16:35 pgset-1

drwx------ 20   26   26 4096 Jan 17 16:48 pgset-2
```

StatefulSet 中的每个容器都绑定到示例脚本创建的那一个 NFS PersistentVolumeClaim（pgset-pvc）。

由于 NFS 与 PVC 可以被共享，每个 Pod 都能往这个 NFS 路径写入。

容器被设计成在该路径下按 Pod 主机名创建子目录，以此保证唯一性。

![持久化链路：NFS 导出目录被静态供给成三个 PV，三个 Pod 共享同一个 PVC，最终靠 Pod 主机名在共享路径下分出 pgset-0 / pgset-1 / pgset-2 三个互不覆盖的子目录。](/images/posts/kubernetes/144-postgresql-clusters-kubernetes-statefulsets/02-persistence.svg)

**结论**

StatefulSets 是 Kubernetes 为需要实现集群化的容器构建者新增的一个令人兴奋的特性。分配给集合成员的 ordinal 值提供了一种非常简单的机制，让部署 PostgreSQL 集群时可以据此做出集群决策。

---

## 总结

- 这套方案的全部巧思在于把「我是谁」这件事交给平台：StatefulSet 保证序号稳定、主机名稳定，容器只要读一次 ordinal 就知道该当主库还是副本，不需要 etcd、不需要租约、不需要选主协议。
- 角色与标签是配套的。ordinal 决定角色，Service Account 则让 master 容器把自己的标签切到主库选择器上——没有这一步，发往 `pgset-master` 的流量会落到错误的 Pod 上。
- 边界要认清：这是**静态**角色分配。0 号 Pod 挂掉后不会自动把某个副本提升为主库，重建出来的 0 号仍会以 master 身份启动，但它需要能从持久化数据里恢复。原文没有涉及故障切换，把它当生产高可用方案会出问题。
- 共享 PVC 加按主机名分目录，是用 NFS 这种共享文件系统做持久化的常用折中：读性能和多 Pod 并发写的语义都要靠 NFS 自身保证，换成本地盘就不成立。
- 与更早的 Helm 方案相比，这里少的不是功能而是描述能力：一个 StatefulSet 对象就表达了「有身份、有序、稳定存储」的成员集合，这正是 PetSets 改名为 StatefulSets 想强调的语义。
