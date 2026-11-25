# 迁移到 Helm v3 之后，如何解决 chart 升级失败的问题

> 原文标题：Resolve chart upgrade issues after migrating to Helm v3
> 原文链接：https://www.cncf.io/blog/2020/04/27/resolve-chart-upgrade-issues-after-migrating-to-helm-v3/
> 发布日期：2020-04-27
> 原文作者：Vikram Vaswani（原文发布于 Bitnami Docs）

---

## 核心要点

- 症状是迁移到 Helm v3 之后 `helm upgrade` 报错，根因通常是升级试图修改 *StatefulSet* 这类对象里的不可变字段——v2 时代的 release 元数据与 v3 的对象定义对不齐。
- Helm 官方提供了 `helm-2to3` 插件（`move config` + `convert`）自动完成 release 迁移，但它只搬 release 记录，不修对象本身，所以迁移后的首次升级仍可能失败。
- 方法一是搬数据：用应用自带的备份工具（这里是 PostgreSQL 的 `pg_dumpall` / `psql`）导出逻辑数据，在全新 release 里回灌，再升级新 release。
- 方法二是搬卷：用 Velero 备份 `pvc,pv`，跨 namespace 还原后用 chart 的 `persistence.existingClaim` 让新 release 直接挂上原来的 master 卷。
- 两条路都必须用与原 release 相同的凭据创建新 release，否则旧数据会因为认证失败而读不出来。

## 导读

这篇回答的是「Helm v2 迁移到 v3 之后，为什么第一次升级就报不可变字段错误，怎么在不丢数据的前提下绕过去」。作者没有试图修复那个 release，而是给出两条「另起一个干净 release，把数据或卷搬过去」的路径，并各自给出可直接粘贴的命令序列。方法一依赖应用自带的备份能力，方法二依赖 Velero 以及 chart 是否支持复用已存在的 PVC。读完你能判断自己的 chart 该走哪条路，也能照着命令一步一步做出来。

---

# 引言

Helm v3 [几个月前发布了](https://helm.sh/blog/helm-3-released/)，带来了一系列架构变更与新特性——其中最值得注意的是移除了 Tiller、以及改进后的升级流程。为了让用户更容易把 Helm v2 的 release 迁移到 Helm v3，Helm 维护者还发布了一个[插件](https://github.com/helm/helm-2to3)，自动处理迁移任务。

把 release 迁移到 Helm v3 之后，你可能会遇到后续升级失败的情况——例如升级试图修改 *StatefulSet* 里的一个不可变字段。在这些情况下，你可以尝试用下面两种方法之一来解决：

- 从迁移后的 release 备份数据，并用应用自带的备份/恢复工具把它恢复到新的 release 里。
- 从迁移后的 release 备份持久卷，并用 Kubernetes 备份/恢复工具 [Velero](https://velero.io/)在新 release 里重新部署它们。

本指南会带你走完这两种方法。

下图对比这两条路径的取舍：

{{< figure src="/images/posts/cncf/063-resolve-chart-upgrade-issues-after-migrating-to-helm-v3/01-compare.svg" caption="方法一搬的是逻辑数据（导出 SQL 再回灌），与存储实现无关；方法二搬的是持久卷本身，因此能保留原有卷上的文件布局，但要求 chart 支持复用已存在的 PVC。" >}}

> 💡 **译注**：为什么这里不能直接 `helm upgrade` 把 StatefulSet 改对？因为 StatefulSet 的 `spec.volumeClaimTemplates`、`spec.serviceName` 等字段在对象创建后就是不可变的，API Server 会直接拒绝这类 patch；而 v2 → v3 迁移过程中，`helm-2to3` 重建的是 release 记录（Secret 里的元数据），并不重写已经存在的 StatefulSet。于是新旧两份定义在升级时一对比，差异就落在不可变字段上，报错不可避免。绕过它的唯一现实做法就是「不要改那个对象」——另建一个干净的 release，把数据或卷搬过去，让新对象从一开始就按 v3 的定义创建。这也解释了为什么两条方法都要新建 release：修复的对象不是报错本身，而是产生报错的那个对象。

# 假设与前置条件

本指南基于以下假设：

- 你有一个已安装 *kubectl* 和 Helm v3 的 Kubernetes 集群。本指南使用 Google Kubernetes Engine（GKE）集群，但你也可以用任何其他 Kubernetes 提供方。了解如何[在不同云平台上部署 Kubernetes 集群](https://docs.bitnami.com/kubernetes/)，以及[如何安装 *kubectl* 与 Helm](https://docs.bitnami.com/kubernetes/get-started-kubernetes#step-3-install-kubectl-command-line)。
- 你此前已经用 Helm v2 部署过一个 Bitnami Helm chart，往里写过数据，然后用 Helm 迁移插件把它迁到了 Helm v3。下面给出完成这些任务的示例命令序列，其中 PASSWORD 和 REPL-PASSWORD 占位符分别指数据库用户密码与复制用户密码。

```
helm2 repo add bitnami https://charts.bitnami.com/bitnami 
helm2 install --name postgres bitnami/postgresql \
  --set postgresqlPassword=PASSWORD \
  --set replication.password=REPL-PASSWORD \ 
  --set replication.slaveReplicas=1 \
  --set replication.enabled=true \
  --namespace default
helm3 plugin install https://github.com/helm/helm-2to3
helm3 2to3 move config
helm3 2to3 convert postgres
```

***提示** 为了便于说明，本指南用 [Bitnami PostgreSQL Helm chart](https://github.com/bitnami/charts/tree/master/bitnami/postgresql)来演示如何解决迁移后的升级问题。不过，同样的做法也可以用在其他 Bitnami Helm chart 上，只是要遵守后面几节说明的若干注意事项。*

*本指南中，helm2 指 Helm v2 CLI，helm3 指 Helm v3 CLI。*

# 方法一：用应用自带工具备份并恢复数据

这个方法用应用自带的备份/恢复功能，把现有 release 里的数据备份出来，再恢复到新的 Helm v3 release 里。它只适用于自带备份/恢复功能的应用。

## 第 1 步：用 PostgreSQL 自带工具备份数据

第一步是备份正在运行的 PostgreSQL release 里的数据。按以下步骤操作：

- 取得 PostgreSQL 密码：
  `export POSTGRES_PASSWORD=$(kubectl get secret --namespace default postgres-postgresql -o jsonpath="{.data.postgresql-password}" | base64 --decode)`
- 转发 PostgreSQL 服务端口：
  `kubectl port-forward --namespace default svc/postgres-postgresql 5432:5432 &`
- 用 PostgreSQL 的 *pg_dumpall* 工具把所有数据库的内容备份到一个文件。如果你的系统上没有这个工具，可以用 Bitnami 的 PostgreSQL 容器镜像（它包含这个以及其他 PostgreSQL 客户端工具）来完成备份，如下所示：
  `docker run --rm --name postgresql -e "PGPASSWORD=$POSTGRES_PASSWORD" --net="host" bitnami/postgresql:latest pg_dumpall -h 127.0.0.1 -U postgres > all.sql`
  这里 *--net* 参数让 Docker 容器使用宿主机的网络栈，从而能访问被转发的端口。*pg_dumpall* 命令连接 PostgreSQL 服务，生成一个 SQL 输出文件，包含该 PostgreSQL 集群里所有数据库结构与记录。最后，*--rm* 参数会在 *pg_dumpall* 命令执行完成后删除容器。
- 停止服务端口转发。

这一步结束时，你应该得到一个备份文件，其中包含正在运行的 PostgreSQL release 的数据。

## 第 2 步：把数据恢复到新的 PostgreSQL release

下一步是创建一个空的 PostgreSQL 集群，并把数据恢复进去：

- 用 Helm v3 在一个单独的 namespace 里创建新的 PostgreSQL release。把 PASSWORD 和 REPL-PASSWORD 占位符分别替换为数据库用户密码与复制用户密码。
  `kubectl create namespace postgres-new`
  `helm3 repo add bitnami https://charts.bitnami.com/bitnami`
  `helm3 install postgres bitnami/postgresql \ --namespace postgres-new \ --set postgresqlPassword=PASSWORD \ --set replication.password=REPL-PASSWORD \ --set replication.slaveReplicas=1 \ --set replication.enabled=true`
  提示：用与原 release 相同的凭据创建新 release 很重要，否则会出现认证问题。
- 为新的 release 创建一个保存密码的环境变量：
  `export POSTGRES_PASSWORD=$(kubectl get secret --namespace postgres-new postgres-postgresql -o jsonpath="{.data.postgresql-password}" | base64 --decode)`
- 为新 release 转发 PostgreSQL 服务端口：
  `kubectl port-forward --namespace postgres-new svc/postgres-postgresql 5432:5432 &`
- 用 *psql* 工具把备份文件的内容恢复到新 release。如果系统上没有这个工具，可以把备份文件所在目录挂载为 Bitnami PostgreSQL Docker 容器里的一个卷，再用容器镜像里的 *psql* 客户端工具把备份内容导入新集群，如下所示：
  `docker run --rm --name postgresql -e "PGPASSWORD=$POSTGRES_PASSWORD" --net="host" -v "$PWD":/app bitnami/postgresql:latest psql -h 127.0.0.1 -U postgres -f /app/all.sql`
  这里 *-v* 参数把当前目录（包含备份文件）挂载到容器的 */app* 路径。然后用 *psql* 客户端连接 PostgreSQL 服务，执行备份文件里的 SQL 命令，从而恢复原部署的数据。与之前一样，*--rm* 参数在命令执行完成后销毁容器。
- 停止服务端口转发。
- 连接新部署并确认数据已成功恢复：
  `kubectl run postgres-postgresql-client --rm --tty -i --restart='Never' --namespace postgres-new --image docker.io/bitnami/postgresql:11.7.0-debian-10-r9 --env="PGPASSWORD=$POSTGRES_PASSWORD" --command -- psql --host postgres-postgresql -U postgres -d postgres -p 5432`

## 第 3 步：测试升级流程（可选）

现在你应该可以升级到新版本了。可以用下面的命令测试，把 VERSION 占位符替换成你想升级到的 chart 版本：

```
helm3 upgrade --version VERSION postgres bitnami/postgresql \
  --namespace postgres-new \
  --set postgresqlPassword=PASSWORD \
  --set replication.password=REPL-PASSWORD \
  --set replication.slaveReplicas=1 \
  --set replication.enabled=true
```

提示：升级 release 时，请使用与安装时相同的参数。

确认一切正常之后，你可以选择删掉原来的 release。

# 方法二：备份并恢复持久化数据卷

这个方法复制应用的持久化数据卷，并在新 release 里复用它们。它只适用于允许在安装时使用已存在的 persistent volume claim 的 chart，以及 [Velero 支持的平台](https://velero.io/docs/v1.4/supported-providers/#velero-supported-providers)。许多 Bitnami Helm chart 支持这个特性；具体请查看你所使用 chart 的可用参数。

## 第 1 步：安装 Velero

[Velero](https://velero.io/)是一个开源工具，让 Kubernetes 资源的备份与恢复变得简单。它既可以备份整个集群，也可以像下面演示的那样做精细调整，只备份持久卷这类特定资源。

- 按[你所使用云厂商的 Velero 插件安装说明](https://velero.io/docs/v1.4/supported-providers/#velero-supported-providers)操作。例如，如果你像本指南一样使用 Google Cloud Platform，就按 [GCP 插件安装说明](https://github.com/vmware-tanzu/velero-plugin-for-gcp#setup)去创建服务账号、存储桶，并取得凭据文件。
- 然后执行下面的命令安装 Velero，记得把 BUCKET-NAME 占位符替换成你的存储桶名称、把 SECRET-FILENAME 占位符替换成凭据文件路径：
  `velero install --provider gcp --plugins velero/velero-plugin-for-gcp:v1.0.0 --bucket BUCKET-NAME --secret-file SECRET-FILENAME`
  Velero 安装过程中，你应该看到与下面截图类似的输出：

- 用下面的命令检查是否有正在运行的 Pod，以确认 Velero 部署成功：
  `kubectl get pods -n velero`

## 第 2 步：备份持久化数据卷

接下来用 Velero 备份持久卷。

- 为正在运行的 PostgreSQL 部署创建卷备份。这个备份会同时包含 master 与 slave 的卷。
  `velero backup create pgb --include-resources pvc,pv --selector release=postgres`
- 执行下面的命令查看备份内容，确认它包含所有需要的资源：
  `velero backup describe pgb --details`
- 为避免备份数据被覆盖，把存储桶切换为只读访问：
  `kubectl patch backupstoragelocation default -n velero --type merge --patch '{"spec":{"accessMode":"ReadOnly"}}'`

## 第 3 步：把持久卷复制到新的 PostgreSQL release

现在你可以恢复持久卷，并把它们与新的 Helm v3 release 集成起来。

- 用 Velero 在一个单独的 namespace 里恢复持久卷。*--namespace-mappings* 参数让你把资源从原 namespace 映射到新 namespace。
  `kubectl create namespace postgres-new`
  `velero restore create --from-backup pgb --namespace-mappings default:postgres-new`
- 确认持久卷已在目标 namespace 中恢复，并记下 master 数据库节点对应的卷名：
  `kubectl get pvc --namespace postgres-new`
- 删除 slave 节点对应的持久卷，只保留 master 节点对应的卷。如果存在多个 slave 卷（取决于你最初如何部署 chart），请删掉所有 slave 卷。
  `kubectl delete pvc --namespace postgres-new SLAVE-PVC-NAME`
- 用 Helm v3 在目标 namespace 里创建新的 PostgreSQL release。用 chart 的 *persistence.existingClaim* 参数创建一个复用已有卷（而不是新建卷）的 release。把 PASSWORD 和 REPL-PASSWORD 占位符替换成与原 release 相同的数据库用户密码与复制用户密码，把 MASTER-PVC-NAME 占位符替换成已恢复的 master 节点卷名。
  `helm3 repo add bitnami https://charts.bitnami.com/bitnami`
  `helm3 install postgres bitnami/postgresql \ --set postgresqlPassword=PASSWORD \ --set replication.password=REPL-PASSWORD \ --set replication.slaveReplicas=1 \ --set replication.enabled=true \ --namespace postgres-new \ --set persistence.existingClaim=MASTER-PVC-NAME`
  *提示* 用与原 release 相同的凭据创建新 release 很重要，否则会出现认证问题。这会创建一个使用原 master 卷（因而使用原数据）的新 release。注意，如果像上例那样启用了复制，安装 chart 时会自动为每个 slave 节点创建新的 slave 卷。
- 连接新部署，确认原有数据完好无损：
  `kubectl run postgres-postgresql-client --rm --tty -i --restart='Never' --namespace postgres-new --image docker.io/bitnami/postgresql:11.7.0-debian-10-r9 --env="PGPASSWORD=$POSTGRES_PASSWORD" --command -- psql --host postgres-postgresql -U postgres -d postgres -p 5432`

## 第 4 步：测试升级流程（可选）

现在你应该可以升级到新版本了。可以用下面的命令测试，把 VERSION 占位符替换成你想升级到的 chart 版本：

```
helm3 upgrade --version VERSION postgres bitnami/postgresql --set postgresqlPassword=hell0 --set replication.password=repl --set replication.slaveReplicas=1 --set replication.enabled=true --namespace postgres-new --set persistence.existingClaim=data-postgres-postgresql-master-0
```

提示：升级 release 时，请使用与安装时相同的参数。

确认一切正常之后，你可以选择删掉原来的 release。

## 总结

- 报错的对象是 release 里的 *StatefulSet*，但真正的原因是 v2 迁到 v3 后对象定义与 release 记录对不齐；`helm-2to3` 只搬记录不修对象，所以迁移成功不等于能继续升级。
- 两条路线的选择标准很直接：应用自带备份/恢复（如 PostgreSQL）走方法一，只搬逻辑数据、与存储实现无关；应用没有这种能力、且 chart 支持 `persistence.existingClaim` 才走方法二。
- 方法二的关键细节是先删掉所有 slave 卷再装：chart 会为每个 slave 自动新建卷，如果保留旧 slave 卷，新 Pod 会挂上旧数据或产生冲突。
- 两条路都必须用原凭据创建新 release，否则认证失败会让你误以为数据没恢复成功——这个坑在 MySQL/PostgreSQL 这类把密码写进用户表或初始化的应用上尤其常见。
- 这两条路都是「另起干净 release」，所以旧的 release 在确认无误后可以删掉；删之前务必先用客户端连一次、查一条真实数据，不要只看 `kubectl get pods` 是否 Running。
