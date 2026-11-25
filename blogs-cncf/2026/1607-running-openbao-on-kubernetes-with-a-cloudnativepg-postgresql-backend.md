# 在 Kubernetes 上用 CloudNativePG 作为 PostgreSQL 后端运行 OpenBao

> 原文标题：Running OpenBao on Kubernetes with a CloudNativePG PostgreSQL backend
> 原文链接：https://www.cncf.io/blog/2026/09/16/running-openbao-on-kubernetes-with-a-cloudnativepg-postgresql-backend/
> 发布日期：2026-09-16
> 原文作者：Gabriele Bartolini（EnterpriseDB，CNCF Ambassador）、Rob Kenefeck（ControlPlane）

---

## 核心要点

- 用 **CNPG 3 实例集群 + OpenBao 的 `postgresql` 存储后端**，可以搭出一条完全不依赖云数据库、也不锁厂商的密钥管理栈。
- 全栈**零密码**：`role-openbao`（schema owner）与 `role-openbao-rw`（运行时角色）都靠 `DatabaseRole` 签发的 TLS 客户端证书认证，由显式 `pg_hba` 规则强制。
- 同步复制配置 `method: any, number: 1`，`dataDurability` 默认 `required`，换来 **RPO=0**，代价是没有可用 standby 时写入会暂停。
- Secret 卷必须设 `defaultMode: 0640`——Kubernetes 默认挂载为 `0644`，而 `libpq` 拒绝组/其他可读的私钥文件，这是最容易踩的一个坑。
- CNPG 客户端证书**有效期 90 天、到期前约一周自动续期**，但 OpenBao 启动时只建一次连接池，**续期后必须滚动重启 OpenBao 才生效**。

## 导读

这是一篇完整的实操配方，从一个空的 Kind 集群开始，一路做到能用 `bao kv put` 写入、并能直接查表看到密文的程度。作者的着眼点不是「Vault 怎么用」，而是「怎样让一条密码都不存在于这个栈里」：密码从 `pg_hba` 和 `DatabaseRole` 的客户端证书中被彻底移除，而不是靠「反正没人配密码」这种默契。文中四个 Step 都能直接复制粘贴执行，同时点出了三个容易踩空的地方——`skip_create_table`、`server.volumes` 与 `server.extraVolumes` 的区别、以及证书续期后的重启窗口。

---

在 Kubernetes 上管理基础设施密钥，需要一个能自愈、且不锁定厂商的后端，而这正是 [OpenBao](https://openbao.org/)（Linux Foundation 旗下 HashiCorp Vault 的开源分支）和 [CloudNativePG](https://cloudnative-pg.io/) 提供的东西：一个完全开源的栈，建立在两个 CNCF 项目之上——早已毕业的 [Kubernetes](https://kubernetes.io/)，以及目前正[被评估进入 Incubation](https://github.com/cncf/toc/issues/1961) 的 CNCF Sandbox 项目 CloudNativePG。OpenBao 的 postgresql 存储后端把任意 PostgreSQL 集群变成它的加密键值存储，而 CloudNativePG 把这个集群变成一个自愈、同步复制、证书认证的 Postgres 实例，底下不依赖任何云数据库。

这份配方部署一个三实例的 CNPG 集群作为 OpenBao 的存储后端，并把连接里的每一条密码都移除：拥有 schema 的角色，以及 OpenBao 自身使用的应用角色，都用 `DatabaseRole` 签发的 TLS 客户端证书认证，由显式的 `pg_hba` 规则强制——而不是靠「没有密码」这件事本身。`pg_hba.conf` 是 PostgreSQL 的客户端认证文件，它才是真正按每个连接决定某个角色需要证书、密码，还是什么都不需要的东西。

## 用 `cnpg-playground` 搭本地测试环境

这份配方没有任何地方绑定特定的 Kubernetes 发行版：任何符合规范、worker 容量足够的集群都可以。不过要在本地跟着做，官方 [cnpg-playground](https://github.com/cloudnative-pg/cnpg-playground) 仓库是最快的路径，因为它已经预配置好 CloudNativePG operator。它主要围绕 CNPG 自己的 demo 设计，所以值得先搞清楚它实际给了你什么：一个 Kind 集群，六个节点——一个控制面节点，一个标记为基础设施负载的节点，一个标记为应用负载的节点，还有三个带 `node-role.kubernetes.io/postgres` taint 的节点。这个 taint 正是我们 Step 1 里 `Cluster` 的 tolerations 所针对的，也正是它让 OpenBao 自身只能调度到那两个通用节点上——等到 Step 3 引入 pod 反亲和时，这一点就变得重要。`setup.sh` 按它收到的每个参数创建一个 Kind 集群，通常用于模拟不同区域；给它传一个任意的单一标签，你就得到一个本地集群，并完全跳过双区域灾难恢复的 demo。

前置依赖：[Docker](https://www.docker.com/)、[Kind](https://kind.sigs.k8s.io/)、[Helm](https://helm.sh/) 和 `kubectl`。

```
# Clone the CNPG Playground repository
git clone https://github.com/cloudnative-pg/cnpg-playground.git
cd cnpg-playground
# 1. Provision a single local cluster labelled "openbao"
./scripts/setup.sh openbao
# 2. Deploy CloudNativePG, cert-manager, the Barman Cloud plugin and a
#    ClusterImageCatalog only, skipping the demo databases
REQUIREMENTS_ONLY=true ./demo/setup.sh
```

## 架构蓝图

- **存储引擎**：OpenBao 原生的 `postgresql` 存储后端，为它的 HA 锁表设置 `ha_enabled = "true"`。
- **数据库集群**：三实例 CNPG 集群，使用[基于 quorum 的同步复制](https://cloudnative-pg.io/docs/current/replication#quorum-based-synchronous-replication)（`method: any, number: 1`，默认的 `dataDurability: required`），实现零数据丢失的故障切换。
- **负载隔离**：node selector、toleration 与 required 级别的跨区 pod 反亲和，把 PostgreSQL 约束在跨故障域的专用节点上，遵循 CNPG 的[调度指引](https://cloudnative-pg.io/docs/current/scheduling)。
- **认证**：通过 `DatabaseRole` CRD 的 [clientCertificate](https://cloudnative-pg.io/docs/current/declarative_role_management) 块实现无密码 mTLS，schema owner 与应用角色都适用，并由显式 `pg_hba` 规则强制。

{{< figure src="/images/posts/cncf/1607-running-openbao-on-kubernetes-with-a-cloudnativepg-postgresql-backend/01-connection-topology.svg"
    caption="连接拓扑：OpenBao 副本通过 CNPG 的读写 Service 落到 Primary，唯一凭据是 role-openbao-rw 的客户端证书；两个 Standby 以 quorum 方式参与同步复制。" >}}

## Step 1：部署 CNPG 集群、角色和数据库

下面的 `Cluster` 通过 `imageCatalogRef` 指向 `REQUIREMENTS_ONLY=true ./demo/setup.sh` 在上一步已经部署的 `postgresql-minimal-trixie` ClusterImageCatalog，而不是直接固定一个镜像 tag：CNPG 会把它解析为该 catalog 中最新的 minimal PostgreSQL 18 镜像，所以对同一份 manifest 再次 `kubectl apply` 就会拿到新的补丁版本，无需修改 `Cluster`。它还声明了同步复制、负载隔离，以及两条强制 OpenBao 所用两个角色都使用证书认证的 `pg_hba` 规则。后面跟着两个 `DatabaseRole` 对象：`role-openbao` 是 schema owner，只用一次来执行 DDL；`role-openbao-rw` 是 OpenBao 运行时连接的受限角色。两者都拿到 `clientCertificate`，因为一次性的 DDL Job 并不比应用更有资格让一条密码躺在某处。

```
apiVersion: postgresql.cnpg.io/v1
kind: Cluster
metadata:
  name: openbao-db
  namespace: openbao
spec:
  instances: 3

  # Tracks the latest minimal PostgreSQL 18 image via the ClusterImageCatalog
  # the playground's REQUIREMENTS_ONLY step already deploys.
  # See https://cloudnative-pg.io/docs/current/image_catalog
  imageCatalogRef:
    apiGroup: postgresql.cnpg.io
    kind: ClusterImageCatalog
    name: postgresql-minimal-trixie
    major: 18

  # See https://cloudnative-pg.io/docs/current/scheduling
  affinity:
    nodeSelector:
      node-role.kubernetes.io/postgres: ""
    tolerations:
      - key: node-role.kubernetes.io/postgres
        operator: Exists
        effect: NoSchedule
    enablePodAntiAffinity: true
    topologyKey: topology.kubernetes.io/zone
    podAntiAffinityType: required

  postgresql:
    # Synchronous replication: dataDurability defaults to "required", giving
    # RPO=0 at the cost of pausing writes if no standby is available.
    # See https://cloudnative-pg.io/docs/current/replication
    synchronous:
      method: any
      number: 1

    # The operator does not add cert rules for DatabaseRole client
    # certificates automatically: without these, "openbao" and "openbao-rw"
    # would fall through to the default scram-sha-256 rule, and since
    # neither role has a passwordSecret, every connection would simply fail.
    pg_hba:
      - hostssl openbao openbao all cert
      - hostssl openbao openbao-rw all cert
      - hostnossl openbao openbao all reject
      - hostnossl openbao openbao-rw all reject

    # See https://cloudnative-pg.io/docs/current/postgresql_conf
    parameters:
      max_connections: '100'
      log_checkpoints: 'on'
      log_lock_waits: 'on'
      hot_standby_feedback: 'on'
      shared_memory_type: 'sysv'
      dynamic_shared_memory_type: 'sysv'

  storage:
    size: 10Gi
---
apiVersion: postgresql.cnpg.io/v1
kind: DatabaseRole
metadata:
  name: role-openbao
  namespace: openbao
spec:
  cluster:
    name: openbao-db
  name: openbao
  login: true
  clientCertificate:
    enabled: true
  databaseRoleReclaimPolicy: retain
---
apiVersion: postgresql.cnpg.io/v1
kind: DatabaseRole
metadata:
  name: role-openbao-rw
  namespace: openbao
spec:
  cluster:
    name: openbao-db
  name: openbao-rw
  login: true
  clientCertificate:
    enabled: true
  databaseRoleReclaimPolicy: retain
---
apiVersion: postgresql.cnpg.io/v1
kind: Database
metadata:
  name: openbao-db
  namespace: openbao
spec:
  name: openbao
  owner: openbao
  cluster:
    name: openbao-db
```

应用这些资源：

```
kubectl create namespace openbao
kubectl apply -f cnpg-stack.yaml
```

观察三个实例 pod 全部起来，在全新集群上大约需要几分钟：

```
kubectl get pods -w -n openbao
```

等到三个都是 `Running` 且 `Ready` 后，确认集群本身已达到健康状态：

```
kubectl cnpg -n openbao status openbao-db
```

```
Cluster Summary
Name                     openbao/openbao-db
System ID:               7674399793927340061
PostgreSQL Image:        ghcr.io/cloudnative-pg/postgresql:18.6-202608131513-minimal-trixie@sha256:e488b1434919f455f2ee4e18a181ce9b33f34cdd8dfb821126855486bce6ad34
Primary instance:        openbao-db-1
Primary promotion time:  2026-08-15 23:10:49 +0000 UTC (3m15s)
Status:                  Cluster in healthy state
Instances:               3
Ready instances:         3
Size:                    135M
Current Write LSN:       0/6000060 (Timeline: 1 - WAL File: 000000010000000000000006)
Continuous Backup not configured
Streaming Replication status
Replication Slots Enabled
Name          Sent LSN   Write LSN  Flush LSN  Replay LSN  Write Lag  Flush Lag  Replay Lag  State      Sync State  Sync Priority  Replication Slot
----          --------   ---------  ---------  ----------  ---------  ---------  ----------  -----      ----------  -------------  ----------------
openbao-db-2  0/6000060  0/6000060  0/6000060  0/6000060   00:00:00   00:00:00   00:00:00    streaming  quorum      1              active
openbao-db-3  0/6000060  0/6000060  0/6000060  0/6000060   00:00:00   00:00:00   00:00:00    streaming  quorum      1              active
Instances status
Name          Current LSN  Replication role  Status  QoS         Manager Version  Node
----          -----------  ----------------  ------  ---         ---------------  ----
openbao-db-1  0/6000060    Primary           OK      BestEffort  1.30.0           k8s-openbao-worker3
openbao-db-2  0/6000060    Standby (sync)    OK      BestEffort  1.30.0           k8s-openbao-worker4
openbao-db-3  0/6000060    Standby (sync)    OK      BestEffort  1.30.0           k8s-openbao-worker5
```

注意 `PostgreSQL Image` 那一行：一个 SHA 固定、带日期的 minimal 构建，直接从 `postgresql-minimal-trixie` catalog 解析得出，而不是我们手写的浮动 tag。

两个 standby 同时显示为 `Standby (sync)`、`Sync State` 都是 `quorum`，这正是 `method: any` 想提供的动态行为：在 `number: 1` 下，任一 standby 都能满足持久性要求，CNPG 不会钉死「那个」同步 standby。

协调完成后，operator 按照它的 `<databaserole-name>-client-cert` 命名约定创建了两个客户端证书 secret：`role-openbao-client-cert` 和 `role-openbao-rw-client-cert`。`openbao` 作为数据库属主，默认已经拥有 `public` schema 的 `CREATE` 权限（尽管 PostgreSQL v15 把该权限从 `PUBLIC` 收回，但仍授予属主），所以 DDL 步骤之前不需要额外的 schema 授权。

每一份挂载这些 secret 的 manifest 都在卷上设置了 `defaultMode: 0640`。Kubernetes 默认以 `0644` 挂载 `Secret` 卷，而 `libpq` 直接拒绝这种权限：它会拒绝任何组可读或其他可读的私钥文件，无论文件属主是 root（则要求 `0640` 或更严）还是连接用户（则要求 `0600` 或更严）。由于挂载出来的文件始终属于 root，只有所属组匹配 pod 的 fsGroup，因此在这里 `0640` 才是满足 `libpq` 的设置，而且它适用于这份配方中每一个读取客户端证书的 pod——schema 初始化的 `Job` 和 OpenBao 的 pod 都一样。

> 💡 **译注**：为什么 `libpq` 对文件权限这么苛刻？因为客户端证书的私钥文件一旦权限过宽，同机上的任何进程（包括同节点其他 pod，如果卷是共享的话）都能读走它，从而以该角色的身份连上数据库。`libpq` 不做「先警告后继续」，而是直接报错退出——这是有意的 fail-closed 设计：宁可连接失败，也不能让一个权限可疑的私钥被使用。这也解释了为什么 `0640` 而不是 `0600`：Kubernetes 挂载 Secret 时文件属主是 root，容器内的非 root 进程只能靠组权限读，所以必须留组读位。

## Step 2：初始化 schema 并授予表权限

`DatabaseRole` 目前还不管理表级授权：那个能让 `Database` 对象以声明式方式表达 `GRANT/REVOKE` 的 `permissions` 段，仍是一个未落地的提案（[#10826](https://github.com/cloudnative-pg/cloudnative-pg/issues/10826)），我在 `DatabaseRole` 随 `Recipe 25` 首次发布时就写过这一点。在它落地之前，用一个一次性 Job 以 schema owner 身份运行 DDL，才是创建 OpenBao 表、并给 `openbao-rw` 角色授予它实际所需的 DML 权限的正确方式。

OpenBao 的 `postgresql` 存储后端在 `ha_enabled = "true"` 时期望两张表：`openbao_kv_store`，包含 `parent_path, path, key` 和 `value` 列，主键在 `(path, key)` 上；以及 `openbao_ha_locks`，存放 HA 锁记录。在这里把 `key` 列或主键弄错是很容易犯的错误，因为否则 OpenBao 会在首次连接时用自己的 DDL 悄悄创建表，而那条路径只有在连接角色已具备 `CREATE` 权限时才成立——`openbao-rw` 刻意没有这个权限。以 owner 角色预先创建两张表，并在 OpenBao 侧设置 `skip_create_table`（Step 3），就能把这段 DDL 完全挡在受限的运行时角色之外。

同一个 Job 还补上了 PostgreSQL 默认留下的一个缺口：每个数据库都会把 `CONNECT` 授予 `PUBLIC`，`public` schema 也会把 `USAGE` 授予 `PUBLIC`，所以任何能登录集群的角色都能连到 `openbao` 并看到其 public schema 里的内容，除非另有指示。把 `REVOKE CONNECT` … `FROM PUBLIC` 变成 CloudNativePG 管理的每个数据库的默认姿态已经列在 roadmap 上（[#10831](https://github.com/cloudnative-pg/cloudnative-pg/issues/10831)），但目前还没有，所以这里的 schema 初始化 Job 显式撤销它，并只把 `openbao-rw` 真正需要的权限授回去：

```
apiVersion: batch/v1
kind: Job
metadata:
  name: openbao-schema-init
  namespace: openbao
spec:
  ttlSecondsAfterFinished: 300 # Clean up job 5 minutes post-completion
  template:
    metadata:
      name: openbao-schema-init
    spec:
      restartPolicy: OnFailure
      securityContext:
        runAsNonRoot: true
        runAsUser: 26
        fsGroup: 26
        seccompProfile:
          type: RuntimeDefault
      containers:
        - name: psql-init
          image: ghcr.io/cloudnative-pg/postgresql:18-minimal-trixie
          securityContext:
            allowPrivilegeEscalation: false
            capabilities:
              drop:
                - ALL
          resources:
            requests:
              cpu: "100m"
              memory: "64Mi"
            limits:
              cpu: "500m"
              memory: "128Mi"
          command:
            - psql
            - "postgres://openbao@openbao-db-rw:5432/openbao?sslmode=verify-full&sslcert=/etc/certs/tls.crt&sslkey=/etc/certs/tls.key&sslrootcert=/etc/ca/ca.crt"
            - -c
            - |
              CREATE TABLE IF NOT EXISTS openbao_kv_store (
                parent_path TEXT NOT NULL,
                path        TEXT NOT NULL,
                key         TEXT NOT NULL,
                value       BYTEA,
                CONSTRAINT openbao_kv_store_pkey PRIMARY KEY (path, key)
              );
              CREATE INDEX IF NOT EXISTS openbao_kv_store_idx
                ON openbao_kv_store (parent_path);

              CREATE TABLE IF NOT EXISTS openbao_ha_locks (
                ha_key       TEXT NOT NULL,
                ha_identity  TEXT NOT NULL,
                ha_value     TEXT,
                valid_until  TIMESTAMP WITH TIME ZONE NOT NULL,
                CONSTRAINT openbao_ha_locks_pkey PRIMARY KEY (ha_key)
              );

              GRANT SELECT, INSERT, UPDATE, DELETE
                ON TABLE openbao_kv_store, openbao_ha_locks
                TO "openbao-rw";

              REVOKE CONNECT ON DATABASE openbao FROM PUBLIC;
              GRANT CONNECT ON DATABASE openbao TO "openbao-rw";

              REVOKE ALL ON SCHEMA public FROM PUBLIC;
              GRANT USAGE ON SCHEMA public TO "openbao-rw";
          volumeMounts:
            - name: certs
              mountPath: /etc/certs
              readOnly: true
            - name: ca
              mountPath: /etc/ca
              readOnly: true
      volumes:
        - name: certs
          secret:
            secretName: role-openbao-client-cert
            defaultMode: 0640
        - name: ca
          secret:
            secretName: openbao-db-ca
            defaultMode: 0640
```

应用这个 Job：

```
kubectl apply -f schema-init-job.yaml
```

等它的 pod 走完 `ContainerCreating` 并完成后，再读日志，否则 `kubectl logs` 会直接失败而不是等待：

```
kubectl wait --for=condition=complete -n openbao job/openbao-schema-init --timeout=60s
kubectl logs -n openbao job/openbao-schema-init
```

```
CREATE TABLE
CREATE INDEX
CREATE TABLE
GRANT
REVOKE
GRANT
REVOKE
GRANT
```

八条语句进，八条确认出：两张表、DML 授权，以及三对把数据库和 `public` schema 收紧到只剩 `openbao-rw` 的 `REVOKE/GRANT`。

## Step 3：通过 Helm 配置并部署 OpenBao

配置官方 [OpenBao Helm chart](https://github.com/openbao/openbao-helm)。把 `role-openbao-rw-client-cert` secret 挂载进 OpenBao，并让 `postgresql` 存储段以 `sslmode=verify-full` 指向它。从 OpenBao 这边看，有几个容易漏掉的细节：`skip_create_table` 必须显式设置，因为 `openbao-rw` 没有 `CREATE` 权限，否则 OpenBao 首次连接时尝试自己建表就会失败；`server.dataStorage` 需要关闭，因为它默认给每个 pod 一个 10Gi 的 PVC，不关就会白白空在那里——这个栈的重点正是 OpenBao 完全不带本地状态。挂载证书与 CA secret 还需要用对 chart 字段：`server.extraVolumes` 看起来是显然的选择，但它用的是自己简化的 `type/name/path` schema 而不是原生 Kubernetes volume，而且 server 的 `StatefulSet` 根本没有对应的 `extraVolumeMounts` 字段。`server.volumes` 和 `server.volumeMounts` 才是直接透传到 Pod spec 的字段，也是下面这份 manifest 实际使用的。

```
global:
  enabled: true

server:
  # No local persistence: all state lives in CNPG.
  dataStorage:
    enabled: false

  ha:
    enabled: true
    replicas: 3

    config: |
      ui = true

      listener "tcp" {
        tls_disable = 1
        address     = "[::]:8200"
        cluster_address = "[::]:8201"
      }

      storage "postgresql" {
        connection_url    = "postgres://openbao-rw@openbao-db-rw:5432/openbao?sslmode=verify-full&sslcert=/etc/openbao/certs/tls.crt&sslkey=/etc/openbao/certs/tls.key&sslrootcert=/etc/openbao/ca/ca.crt"
        table             = "openbao_kv_store"
        ha_table          = "openbao_ha_locks"
        ha_enabled        = "true"
        skip_create_table = "true"
      }

  # cnpg-playground only: with the Postgres nodes tainted and off limits,
  # only two general-purpose nodes are left, one short of what three
  # required-anti-affinity replicas need. Tolerating the control-plane
  # taint gives OpenBao a third node to land on. Drop this in a cluster
  # with three or more untainted worker nodes, and never carry it into
  # production: workloads should not run on the control plane there.
  tolerations:
    - key: node-role.kubernetes.io/control-plane
      operator: Exists
      effect: NoSchedule

  # Mount the openbao-rw DatabaseRole's client certificate and the
  # cluster's client CA. "volumes"/"volumeMounts" are passed through to the
  # Pod spec as-is; the chart's own "extraVolumes" field uses a different,
  # simplified schema (type/name/path) that does not accept a raw Secret
  # volume, and there is no "extraVolumeMounts" field for the server
  # StatefulSet at all.
  volumes:
    - name: cnpg-client-cert
      secret:
        secretName: role-openbao-rw-client-cert
        defaultMode: 0640
    - name: cnpg-client-ca
      secret:
        secretName: openbao-db-ca
        defaultMode: 0640

  volumeMounts:
    - name: cnpg-client-cert
      mountPath: /etc/openbao/certs
      readOnly: true
    - name: cnpg-client-ca
      mountPath: /etc/openbao/ca
      readOnly: true
```

按 OpenBao 官方 Kubernetes 文档安装 OpenBao：

```
helm repo add openbao https://openbao.github.io/openbao-helm
helm repo update
helm install openbao openbao/openbao \
  --namespace openbao \
  -f openbao-values.yaml
```

OpenBao 副本的 pod 反亲和不是这份配方需要配置的东西：chart 的 `server.affinity` 默认已经渲染出一条以 `kubernetes.io/hostname` 为键的 `requiredDuringSchedulingIgnoredDuringExecution` 规则，所以三个 server pod 拒绝落在同一节点上。具体到 `cnpg-playground`，这一点值得核实而不是想当然：由于 Postgres 节点带 taint 且不可用，通用负载只剩 infra 和 app 两个标记节点，比三个 required 反亲和的副本所需少一个。上面的 manifest 为 `node-role.kubernetes.io/control-plane` taint 加了一条 `server.tolerations`，让 OpenBao 能用那个节点当第三个落点——这在单开发者 Kind 集群上是合理做法，但不要带进真实集群，那里的控制面应当远离普通负载。在有三个或更多无 taint worker 节点的集群上，这条 toleration 没必要，chart 默认的反亲和本身就能工作。

## Step 4：验证与初始化

观察 OpenBao pod 起来：

```
kubectl get pods -w -n openbao
```

```
NAME                                      READY   STATUS      RESTARTS   AGE
openbao-0                                 1/1     Running     0          3m11s
openbao-1                                 0/1     Running     0          51s
openbao-agent-injector-84c76c686f-7qnq6   1/1     Running     0          3m11s
openbao-db-1                              1/1     Running     0          8m43s
openbao-db-2                              1/1     Running     0          6m29s
openbao-db-3                              1/1     Running     0          5m48s
openbao-schema-init-x9clq                 0/1     Completed   0          4m7s
```

目前只存在 `openbao-0` 和 `openbao-1`，而 `openbao-1` 显示 `0/1`：`StatefulSet` 默认的 `OrderedReady` 策略在 `openbao-1` 报告 `Ready` 之前根本不会创建 `openbao-2`，而这里的就绪判定是解封状态，不只是进程活着。这正是为什么下面的初始化与解封必须逐个 pod、按顺序进行：先 `openbao-0`，再 `openbao-1`，再 `openbao-2`，每个都要等前一个解封之后才会被创建。

### 初始化并解封 OpenBao

在 `openbao-0` 上初始化集群，并解封全部三个 pod：

```
kubectl exec -it -n openbao openbao-0 -- bao operator init
```

妥善保存生成的 unseal key 和 root token。

每个 pod 的 Shamir 状态是独立且驻留内存的：解封 `openbao-0` 对 `openbao-1` 或 `openbao-2` 没有任何作用，所以同样的三个 key 必须按 pod 名再提交一遍，一次一个 pod：

```
kubectl exec -it -n openbao openbao-0 -- bao operator unseal <UNSEAL_KEY_1>
kubectl exec -it -n openbao openbao-0 -- bao operator unseal <UNSEAL_KEY_2>
kubectl exec -it -n openbao openbao-0 -- bao operator unseal <UNSEAL_KEY_3>
kubectl exec -it -n openbao openbao-1 -- bao operator unseal <UNSEAL_KEY_1>
kubectl exec -it -n openbao openbao-1 -- bao operator unseal <UNSEAL_KEY_2>
kubectl exec -it -n openbao openbao-1 -- bao operator unseal <UNSEAL_KEY_3>
kubectl exec -it -n openbao openbao-2 -- bao operator unseal <UNSEAL_KEY_1>
kubectl exec -it -n openbao openbao-2 -- bao operator unseal <UNSEAL_KEY_2>
kubectl exec -it -n openbao openbao-2 -- bao operator unseal <UNSEAL_KEY_3>
```

在一个 pod 的三个 key 提交完之前，对它执行 `kubectl describe pod` 会显示 `Unseal Progress: 0/3` 以及一连串 `Warning Unhealthy` 就绪探针事件。两者都不是问题：那是探针在正确报告该 pod 仍处于密封状态，一旦该 pod 拿到 key 就会消失。

第三个 key 把 `Sealed` 翻转为 `false`：

```
Key             Value
---             -----
Seal Type       shamir
Initialized     true
Sealed          false
Total Shares    5
Threshold       3
Version         2.6.1
Commit Date     2026-07-22T14:22:33Z
Storage Type    postgresql
Cluster Name    vault-cluster-97b6aa67
Cluster ID      634fcfcf-09f2-b719-f9bf-1f684cfbe88a
HA Enabled      true
HA Cluster      n/a
HA Mode         standby
```

这里的 `Storage Type: postgresql` 正是这份配方的全部意义所在，而且它不仅是在把配置回读一遍：OpenBao 在你创建第一个应用密钥之前，就已经写入了自己的引导状态——keyring、root key 材料、seal 配置。直接查集群，它们已经在那里了：

```
kubectl cnpg psql -n openbao openbao-db -- openbao

openbao=# SELECT key FROM openbao_kv_store;

                                 key
---------------------------------------------------------------------
 keyring
 root-key
 shamir-kek
 seal-config
 barrier-unseal-keys
 info
 jwtkey

 ...

(31 rows)
```

这些行每一条都活在 schema 初始化 `Job` 创建的 `openbao_kv_store` 表里，由 `openbao-rw` 角色写入——凭的只是一张客户端证书。

### 读写测试

确认 OpenBao 能通过受限的 `openbao-rw` 角色把加密载荷写进 CNPG：

```
# Login
kubectl exec -it -n openbao openbao-0 -- bao login <ROOT_TOKEN>
# Enable KV v2 and write a secret
kubectl exec -it -n openbao openbao-0 -- bao secrets enable -path=secret kv-v2
kubectl exec -it -n openbao openbao-0 -- bao kv put secret/test-app username="admin" password="supersecretpassword"
# Read it back
kubectl exec -it -n openbao openbao-0 -- bao kv get secret/test-app
```

再跑一次同样的 `SELECT key FROM openbao_kv_store`：`secret/test-app` 的新行会出现在引导密钥旁边，它的 `value` 列以加密的 `BYTEA` 二进制形式保存载荷，永远不是明文——即便对能直接访问该表的 [PostgreSQL](https://www.postgresql.org/) 用户也是如此。

现在三个 pod 都已解封，对整个命名空间加 `-o wide` 可以看到全貌：三个 CNPG 实例在各自的专用、带 taint 的 Postgres 节点上，三个 OpenBao 副本分散在控制面节点和两个通用节点上，required 反亲和得到满足，没有任何两个 pod 同处一节点：

```
kubectl get pods -n openbao -o wide

NAME                                      READY   STATUS    RESTARTS   AGE   IP           NODE                        NOMINATED NODE   READINESS GATES
openbao-0                                 1/1     Running   0          29m   10.244.3.4   k8s-openbao-worker2         <none>           <none>
openbao-1                                 1/1     Running   0          26m   10.244.2.7   k8s-openbao-worker          <none>           <none>
openbao-2                                 1/1     Running   0          74s   10.244.0.6   k8s-openbao-control-plane   <none>           <none>
openbao-agent-injector-84c76c686f-7qnq6   1/1     Running   0          29m   10.244.2.6   k8s-openbao-worker          <none>           <none>
openbao-db-1                              1/1     Running   0          34m   10.244.5.4   k8s-openbao-worker3         <none>           <none>
openbao-db-2                              1/1     Running   0          32m   10.244.1.4   k8s-openbao-worker4         <none>           <none>
openbao-db-3                              1/1     Running   0          31m   10.244.6.4
```

七个工作负载在 playground 的六个可用节点上分布得很好，控制面也算在内，完全符合预期。

## 运维注记：证书续期

CNPG 的客户端证书有效期为 90 天，并在到期前约一周自动续期，与 operator 已对 `streaming_replica` 证书采用的节奏相同（见 [Certificates](https://cloudnative-pg.io/docs/current/certificates)）。续期会原地替换 `role-openbao-rw-client-cert` secret 的内容，无需修改 manifest。这两个数字目前都无条件继承自 operator 自身的全局设置；一项允许 `clientCertificate` 按 `DatabaseRole` 覆盖 `duration` 与 `renewBefore`（仿照 cert-manager 的约定）的提案正在 [issue #11312](https://github.com/cloudnative-pg/cloudnative-pg/issues/11312) 中讨论——如果像 `role-openbao-rw` 这样的角色将来需要与集群默认不同的续期节奏，这会很有用。

OpenBao 自己不会感知这次续期。与它之前的 Vault 一样，OpenBao 的 `postgresql` 存储后端在进程启动时一次性建立连接池，之后再也不重读证书文件，所以续期后的证书只有在 OpenBao pod 滚动重启之后才生效。这是存储插件自身连接生命周期的性质，不是 CNPG 的证书协调能控制的：CNPG 的职责止于让 secret 保持最新，CNPG 侧没有任何东西要求重启。在 OpenBao 的存储后端获得「收到信号后重载连接池 TLS 材料」的能力之前，请为 83 天的续期窗口内安排一次滚动重启留出预算，而且要远早于旧证书真正过期。

---

## 超出这套配置：备份与灾难恢复

这是一套单集群部署。Kubernetes 集群内的高可用由三个 OpenBao 副本、CNPG 的同步复制和 required 跨区反亲和覆盖，但生产负载需要的更多：

- **自动化的 PostgreSQL 备份**：内联的 `.spec.backup.barmanObjectStore` 段自 CNPG 1.26 起被弃用，改用 [Barman Cloud Plugin](https://cloudnative-pg.io/plugin-barman-cloud/)：定义一个指向 AWS S3、Google Cloud Storage 或 Azure Blob Storage 的 `ObjectStore`，从 `Cluster` 的 `.spec.plugins` 引用它，并用 `method: plugin` 的 `Backup/ScheduledBackup` 资源支撑，实现连续 WAL 归档与定时基础备份，从而启用 Point-In-Time Recovery。
- **灾难恢复**：要满足真实的 RTO/RPO 目标，把部署跨到不止一个 Kubernetes 集群。CNPG 的[分布式拓扑](https://cloudnative-pg.io/docs/current/replica_cluster#distributed-topology)允许第二个区域或集群里的异步副本集群在第一个完全丢失时提升为 primary——这也是我在讨论[云中立可移植性](https://www.gabrielebartolini.it/articles/2026/04/owning-the-pipe-physical-replication-cloud-neutrality-and-the-escape-from-dbaas-lock-in/)时讲过的同一能力。

---

## 结论

把 OpenBao 与 CloudNativePG 结合，你得到的是一个完全开源、企业级的密钥引擎，运行在原生 [Kubernetes](https://kubernetes.io/) CRD 之上，而 `DatabaseRole` CRD 覆盖了栈里的每一个角色，不只是面向应用的那一个。同步复制带来零数据丢失的故障切换，显式 `pg_hba` 规则把「没有密码」从一种假设变成真正被强制的策略，而专用调度规则让数据库的故障域与集群中其他一切保持隔离。

如果你有想法、问题，或者踩到了这份配方没覆盖的东西，可以直接在 LinkedIn 上联系 Rob 和 Gabriele，或者到 CloudNativePG 社区的 [CNCF Slack](https://github.com/cloudnative-pg/cloudnative-pg#getting-in-touch) 找我们。

---

## 总结

- **这份配方的核心不是 Vault，而是「消除密码」这件事的工程化**：`pg_hba` 里的 `cert` 规则把「无密码」从约定变成强制策略，`hostnossl ... reject` 则确保连降级到非 TLS 的尝试都被堵住。没有这两条，`DatabaseRole` 签发的证书只是摆设。
- **`skip_create_table` 与预建表是一对强绑定**：运行时角色 `openbao-rw` 刻意不具备 `CREATE`，因此表必须由 owner 角色预建，且 OpenBao 必须被明确告知不要建表。漏掉任何一半，首次连接就会失败——而失败信息未必指向真正原因。
- **文件权限是这套方案最常见的运行期故障点**：`Secret` 默认 `0644` 会被 `libpq` 拒绝，必须 `0640`；同时因为挂载文件属主是 root，容器内非 root 进程只能靠组权限读取，所以不能图省事写 `0600`。
- **两个默认值需要主动覆盖**：`server.dataStorage` 默认会给每个 pod 一个 10Gi PVC（本方案完全不需要本地状态），`server.extraVolumes` 看起来能用却不接受原生 Secret volume 且没有配套的 `extraVolumeMounts`——正确字段是 `server.volumes` / `server.volumeMounts`。
- **证书续期存在一个必须人工兜底的窗口**：CNPG 会原地更新 secret，但 OpenBao 不会重读证书文件，所以要在 90 天有效期、约 83 天的续期窗口内安排滚动重启。这是插件连接生命周期的限制，不是配置错误。
- **这份配方只覆盖单集群高可用**：跨区域 RTO/RPO 需要 CNPG 的分布式拓扑加 Barman Cloud Plugin 的连续 WAL 归档；把 `OrderedReady` 导致的逐个解封顺序也算进运维手册，否则首次启动很容易误判为故障。

一句话概括：把密码从连接串里删掉只是第一步，真正让它成立的是一组显式的 `pg_hba` 规则、一次性的 schema 初始化 Job，以及围绕证书生命周期的重启纪律。
