# 一次装完多个 Helm Chart（方案 2：使用 helmfile）

> 原文标题：Installing multiple helm charts in one go [Approach 2 – using helmfile]
> 原文链接：https://www.cncf.io/blog/2024/01/16/installing-multiple-helm-charts-in-one-go-approach-2-using-helmfile/
> 发布日期：2024-01-16

---

## 核心要点

- `helmfile` 用一个 `helmfile.yaml` 就能声明并安装 N 个 Helm chart，本质是「helm + 一组插件」的外壳，内部仍然调用 helm 命令。
- `helmfile apply` 等价于 `helmfile diff` + `helmfile sync`：先显示每个 release 的差异，再执行升级，避免盲改生产环境。
- 覆盖 values 有两条路：`set` 对应 helm 的 `--set`，`values` 对应 `--values`；`wait: true` 对应 helm 的 `--wait`。
- chart 来源支持本地目录、OCI registry（`oci://` 或 `repositories[].oci: true`）与 HTTPS 仓库；用 `.repositories` 统一命名后，换源只需要改一处。
- 安装成本很低：下载单个二进制丢进 `/usr/local/bin`，跑一次 `helmfile init` 装好 diff / helm-git / s3 / secrets 等插件即可。
- 注意 helm 版本要求：文中 helmfile 0.159.0 要求 helm 3.12.3，3.10 及以下会提示升级。

## 导读

这是「一次装完多个 chart」系列的第二篇。上一篇用父 chart / 子 chart 的方式把三个组件打包成一个 chart，这一篇换成另一种思路：不动 chart 本身，用一个 `helmfile.yaml` 在部署层把多个独立 chart 编排起来。文章从一个本地三件套（webapp / backend / database）开始，演示 `apply` 的实际输出长什么样，然后逐步换成 OCI 仓库与 HTTPS 仓库里的 chart。对已经有一堆独立 chart、又不想把它们耦合成一个父 chart 的团队来说，这条路径更贴近真实世界的用法。

---

本文讨论 `Approach 2`，也就是如何用 helmfile 一次安装多个 helm chart。

如果你还没读过上一篇讨论 `Approach 1` 的文章，可以先去读一下。

参考：<https://dev.to/aws-builders/installing-multiple-helm-charts-in-one-go-approach-1-5d1p>

### 前置条件

- 一个正在运行、权限正常的 Kubernetes 集群，本文使用的是 minikube。
- 本机已安装 kubectl、helm 与 helmfile，用于与集群交互。
  - 参考：<https://kubernetes.io/docs/tasks/tools/>
  - 参考：<https://helm.sh/docs/intro/install/>
  - 参考：<https://github.com/helmfile/helmfile>

helmfile 的安装相当直接，把二进制拿下来丢到 `/usr/local/bin` 就完事了（Linux 以外的操作系统参见 <https://helmfile.readthedocs.io/en/latest/#installation>）。

从这里的 assets 部分拿最新版本：<https://github.com/helmfile/helmfile/releases>。

```
sudo wget https://github.com/helmfile/helmfile/releases/download/v0.159.0/helmfile_0.159.0_linux_amd64.tar.gz
sudo tar -xxf helmfile_0.159.0_linux_amd64.tar.gz
sudo rm helmfile_0.159.0_linux_amd64.tar.gz
sudo mv helmfile /usr/local/bin/
```

安装完 helmfile 后，需要初始化它，好让它下载必要的 helm 插件。

```
helmfile init
```

如果想知道 `init` 到底装了哪些插件，可以用下面的命令列出来：

```
$ helm plugin list
NAME            VERSION DESCRIPTION
diff            3.8.1   Preview helm upgrade changes as a diff
helm-git        0.12.0  Get non-packaged Charts directly from Git.
s3              0.14.0  Provides AWS S3 protocol support for charts and repos. https://github.com/hypnoglow/helm-s3
secrets         4.1.1   This plugin provides secrets values encryption for Helm charts secure storing
```

注意：如果 helm 版本是 3.10 或更低，可能会看到升级提示。

```
helm version is too low, the current version is 3.10.1+g9f88ccb, the required version is 3.12.3  
use: 'https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3' [y/n]: y
```

### 方案 2

要说一次装多个 helm chart，helmfile 是个很有意思也很好用的工具。用一个 `helmfile.yaml` 文件就能管理任意数量的 chart。

就安装多个 helm chart 而言，helmfile 确实是一个有用且有意思的工具。一个 `helmfile.yaml` values 文件加上 helmfile 二进制，就是管理 N 个 chart 所需的全部。内部上，helmfile 调用 helm 命令来管理 Kubernetes 对象/chart。也可以把 helmfile 理解为 helm 的一层包装，再加上一些 helm 插件。

下图是这几层之间的关系，理解了它就能明白为什么 `helmfile diff` 的输出和 `helm diff` 一模一样：

{{< figure src="/images/posts/cncf/671-installing-multiple-helm-charts-in-one-go-approach-2-using-helmfile/01-layers.svg"
    caption="helmfile 只负责读 state file 并拼出 helm 命令，真正执行 build dependency、diff 与 upgrade 的仍是 helm 及其插件。" >}}

下面是个简单例子：我有一个三层应用，由前端（frontend）、后端（backend）与数据库（database）组成，三者各有独立的 chart。

```
$ tree
.
├── backend
│   ├── Chart.yaml
│   ├── templates
│   │   ├── _helpers.tpl
│   │   ├── deployment.yaml
│   │   ├── hpa.yaml
│   │   ├── ingress.yaml
│   │   ├── service.yaml
│   │   └── serviceaccount.yaml
│   └── values.yaml
├── database
│   ├── Chart.yaml
│   ├── templates
│   │   ├── _helpers.tpl
│   │   ├── deployment.yaml
│   │   ├── hpa.yaml
│   │   ├── ingress.yaml
│   │   ├── service.yaml
│   │   └── serviceaccount.yaml
│   └── values.yaml
└── webapp
    ├── Chart.yaml
    ├── templates
    │   ├── _helpers.tpl
    │   ├── deployment.yaml
    │   ├── hpa.yaml
    │   ├── ingress.yaml
    │   ├── service.yaml
    │   └── serviceaccount.yaml
    └── values.yaml

6 directories, 24 files
```

接下来用 helmfile 把它们装起来（而且只需要一条命令）。

在 chart 所在的同一目录下，新建一个 `helmfile.yaml`。这里引用的还是本地 chart，后面的例子会改成从 helm 仓库取。

#### 位置：本地 helm charts

```
$ cat helmfile.yaml
releases:
  - name: webapp
    namespace: default
    chart: ./webapp
    version: "0.1.0"
    wait: true
    installed: true
  - name: backend
    namespace: default
    chart: ./backend
    wait: true
  - name: database
    namespace: default
    chart: ./database
    wait: true
```

拆解一下这个文件：

- 这个 `YAML` 文件里可以有多个段，但我们主要关注 `.releases` 与 `.repositories` 两段。
- 关于 `helmfile.yaml` 里还能放什么，详见 <https://helmfile.readthedocs.io/en/latest/#configuration>。
- `.releases` 是一个数组，表示需要在 Kubernetes 集群中部署哪些 helm release。
  - 每一项里重要的键值对是 `.releases[].name`，指 release 的名字。
  - `.releases[].namespace`，指要安装 chart 的 namespace 名字。
  - `.releases[].chart`，指 chart 的位置，helm 从这里拉取。本例中它在本机当前目录下。
  - `.releases[].version`，指要安装的 chart 版本。
  - `.releases[].installed`，布尔值，表示是否要安装该 chart（默认值为 true）。
  - `.releases[].wait`，等同于 helm 的 `--wait` 标志，意思是操作会等到所有组件就绪/健康。参考：<https://helm.sh/docs/intro/using_helm/>。

现在看 helmfile 的实际效果：

- 目前什么都没装。

```
$ helm list -A
NAME    NAMESPACE       REVISION        UPDATED STATUS  CHART   APP VERSION
$
```

- 先初始化 helm，把依赖都收集齐。

```
$ helmfile init
helmfile initialization completed!
$
```

- 看看 release 文件里都定义了哪些 release？

```
$ helmfile list
NAME            NAMESPACE       ENABLED INSTALLED       LABELS  CHART           VERSION
webapp          default         true    true                    ./webapp        0.1.0
backend         default         true    true                    ./backend
database        default         true    true                    ./database
$
```

- 都没问题，用 `helmfile apply` 应用这个状态文件。

```
$ helmfile apply
Building dependency release=webapp, chart=webapp
Building dependency release=backend, chart=backend
Building dependency release=database, chart=database
Comparing release=webapp, chart=webapp
********************

        Release was not present in Helm.  Diff will show entire contents as new.

********************
default, webapp, Deployment (apps) has been added:
-
+ # Source: webapp/templates/deployment.yaml
+ apiVersion: apps/v1

#.........
#.........
# OUTPUT TRIMMED

UPDATED RELEASES:
NAME       CHART        VERSION   DURATION
webapp     ./webapp     0.1.0           3s
database   ./database   0.1.0           3s
backend    ./backend    0.1.0           3s
```

- 从输出可以看到，用一条命令，它先让 helm 构建状态文件中所有 chart 的依赖，然后用 `helm diff` 列出真正的 k8s yaml 内容，最后安装所有 release。
- 现在如果执行 `helm list` 或 `kubectl get pods`，就能看到所有预期的资源。

```
$ helm list -A
NAME            NAMESPACE       REVISION        UPDATED                                 STATUS          CHART           APP VERSION
backend         default         1               2023-12-11 16:13:24.769966852 +0530 IST deployed        backend-0.1.0   1.16.0
database        default         1               2023-12-11 16:13:24.771955874 +0530 IST deployed        database-0.1.0  1.16.0
webapp          default         1               2023-12-11 16:13:24.771767015 +0530 IST deployed        webapp-0.1.0    1.16.0
$ k get pods
NAME                       READY   STATUS    RESTARTS   AGE
backend-7f458d4566-zwcz2   1/1     Running   0          3m47s
database-b4f679788-z6r84   1/1     Running   0          3m47s
webapp-7f6ffdc676-g5w7j    1/1     Running   0          3m47s
$
```

- 需要的话可以用 `helmfile status` 查看状态。

```
$ helmfile status
Getting status backend
Getting status webapp
Getting status database
NAME: backend
LAST DEPLOYED: Mon Dec 11 16:13:24 2023
NAMESPACE: default
STATUS: deployed
REVISION: 1
TEST SUITE: None

NAME: webapp
LAST DEPLOYED: Mon Dec 11 16:13:24 2023
NAMESPACE: default
STATUS: deployed
REVISION: 1
TEST SUITE: None

NAME: database
LAST DEPLOYED: Mon Dec 11 16:13:24 2023
NAMESPACE: default
STATUS: deployed
REVISION: 1
TEST SUITE: None
```

- 现在假设你只想更新 database 这个 release，而且只改 `replicaCount`：
  - 用 `values` 文件还是用 `set` 键来改？
  - helmfile 会做什么？
  - 怎么查看 helmfile 会做哪些改动？

默认情况下，和 `helm` 一样，它也会使用 helm chart 自带的 `values.yaml`。所以你可以直接改那个文件来满足需求（但这在实践中并不是好做法，现实场景里几乎不会这样干，理想的做法是覆盖目标键）。

为了满足这个需求，我们有 `values` 与 `set` 两个键可以写在状态文件里，helmfile 会采用这些值并覆盖。

沿用同一个例子，但现在我在 releases 数组里给 backend 与 database 各加了几行：

```
releases:
  - name: webapp
    namespace: default
    chart: ./webapp
    version: "0.1.0"
    wait: true
    installed: true
  - name: backend
    namespace: default
    chart: ./backend
    wait: true
    set:
      - name: replicaCount
        value: 2
  - name: database
    namespace: default
    chart: ./database
    wait: true
    values:
      - "./db-values.yaml"
```

```
$ cat db-values.yaml
replicaCount: 2
```

- 简单说：`values` 等同于 `--values`，`set` 等同于 helm 的 `--set`。
- 这里可以看到，对 backend 我用了 `set`，把 `replicaCount` 覆盖为 `2`；对 database 我用了 `values`，传入 values 文件所在路径，文件里同样把 database release 的 `replicaCount` 写成 `2`。
- 接下来是第二个问题：怎么看到 helmfile 会做哪些改动？直接执行 `helmfile diff`。

```
$ helmfile diff
Building dependency release=webapp, chart=webapp
Building dependency release=backend, chart=backend
Building dependency release=database, chart=database
Comparing release=webapp, chart=webapp
Comparing release=backend, chart=backend
default, backend, Deployment (apps) has changed:
  # Source: backend/templates/deployment.yaml
  apiVersion: apps/v1
  kind: Deployment
  metadata:
    name: backend
# ......
# OUTPUT TRIMMED

-   replicas: 1
+   replicas: 2
# ......
# OUTPUT TRIMMED

Comparing release=database, chart=database
default, database, Deployment (apps) has changed:
  # Source: database/templates/deployment.yaml
  apiVersion: apps/v1
  kind: Deployment
  metadata:
    name: database
# ......
# OUTPUT TRIMMED

-   replicas: 1
+   replicas: 2
# ......
# OUTPUT TRIMMED
```

- 观察输出：它先比较 webapp（没发现差异），然后比较 backend（发现 `replicaCount` 改成了 `2`），再比较 database（同样发现 `replicaCount` 改成了 `2`）。
- 接下来用 `helmfile apply` 应用这些改动。

注意：`helmfile apply` 基本上会调用两个操作，`helmfile diff` 与 `helmfile sync`。

- 它同样会先展示会带来哪些改动，然后再应用。

```
$ helmfile apply
Building dependency release=webapp, chart=webapp
Building dependency release=backend, chart=backend
Building dependency release=database, chart=database
Comparing release=webapp, chart=webapp
default, backend, Deployment (apps) has changed:
# ..........
# OUTPUT TRIMMED

-   replicas: 1
+   replicas: 2

default, database, Deployment (apps) has changed:
# ..........
# OUTPUT TRIMMED

-   replicas: 1
+   replicas: 2

Upgrading release=database, chart=database
Upgrading release=backend, chart=backend
Release "backend" has been upgraded. Happy Helming!
NAME: backend
LAST DEPLOYED: Mon Dec 11 16:37:27 2023
NAMESPACE: default
STATUS: deployed
REVISION: 2
TEST SUITE: None

Listing releases matching ^backend$
Release "database" has been upgraded. Happy Helming!
NAME: database
LAST DEPLOYED: Mon Dec 11 16:37:27 2023
NAMESPACE: default
STATUS: deployed
REVISION: 2
TEST SUITE: None

UPDATED RELEASES:
NAME       CHART        VERSION   DURATION
backend    ./backend    0.1.0           3s
database   ./database   0.1.0           3s
```

```
$ helm list
NAME            NAMESPACE       REVISION        UPDATED                                 STATUS          CHART           APP VERSION
backend         default         2               2023-12-11 16:37:27.366097438 +0530 IST deployed        backend-0.1.0   1.16.0
database        default         2               2023-12-11 16:37:27.366586959 +0530 IST deployed        database-0.1.0  1.16.0
webapp          default         1               2023-12-11 16:13:24.771767015 +0530 IST deployed        webapp-0.1.0    1.16.0
```

- Revision 增加了 `1`，现在多了 `2` 个 pod：backend 一个、database 一个。

```
$ k get pods
NAME                       READY   STATUS    RESTARTS   AGE
backend-7f458d4566-6jgxk   1/1     Running   0          12s
backend-7f458d4566-zwcz2   1/1     Running   0          24m
database-b4f679788-9kxhl   1/1     Running   0          12s
database-b4f679788-z6r84   1/1     Running   0          24m
webapp-7f6ffdc676-g5w7j    1/1     Running   0          24m
```

上面的例子里我们引用的都是本地的 helm chart，现在看看怎么用 OCI 或 HTTPS 仓库里的 chart。

#### 位置：来自 OCI 仓库的 helm chart

- 现在从开源 OCI 仓库安装一个 helm chart（参考：<https://artifacthub.io/>）；这里以 nginx chart 为例。
- 同样是一个新的 `helmfile.yaml`，唯一的区别在 `chart` 键。

```
releases:
  - name: nginx
    namespace: default
    chart: oci://registry-1.docker.io/bitnamicharts/nginx
    version: "15.4.4"
    wait: true
    set:
      - name: service.type
        value: ClusterIP
```

- 可以看到，helmfile 先拉取 chart，然后列出差异，也就是它会创建哪些东西，最后把 k8s 资源创建出来。

```
$ helmfile apply
Pulling registry-1.docker.io/bitnamicharts/nginx:15.4.4
Comparing release=nginx, chart=/tmp/helmfile976774944/default/nginx/nginx/15.4.4/nginx
********************

        Release was not present in Helm.  Diff will show entire contents as new.

********************
default, nginx, Deployment (apps) has been added:
# ......
# ......
# OUTPUT TRIMMED
```

#### 位置：来自 HTTPS 仓库的 helm chart

- 现在从开源 HTTPS 仓库安装一个 helm chart，例子取自 helmfile 官方文档（参考：<https://helmfile.readthedocs.io/en/latest/#getting-started>）。
- 这是新的 `helmfile.yaml`，区别在于 `.repositories` 与 `.releases[].chart`。

```
repositories:
 - name: prometheus-community
   url: https://prometheus-community.github.io/helm-charts

releases:
- name: prom-norbac-ubuntu
  namespace: prometheus
  chart: prometheus-community/prometheus
  set:
  - name: rbac.create
    value: false
```

- 可以看到，这个 helmfile 里有一个新的段 `.repositories`，同样是一个数组，可以包含多个仓库，每个仓库有一个人类可读的名字，可在 `.releases` 段中引用。例如这里的仓库是 `https://prometheus-community.github.io/helm-charts`，在 releases 段中就可以用 `prometheus-community` 引用它。
- 相应地，`.releases[].chart` 现在是 `prometheus-community/prometheus`，其中 `prometheus` 是 chart 名。当从同一个源安装许多 chart 时，这就消除了重复；如果只需要更换仓库，改动也只需一处。
- 另一点值得注意的是，添加 `.repositories` 相当于执行 `helm repo add prometheus-communit https://prometheus-community.github.io/helm-charts` 这条命令。

```
$ helmfile apply
Adding repo prometheus-community https://prometheus-community.github.io/helm-charts
"prometheus-community" has been added to your repositories

Comparing release=prom-norbac-ubuntu, chart=prometheus-community/prometheus
********************

        Release was not present in Helm.  Diff will show entire contents as new.

********************
prometheus, prom-norbac-ubuntu-alertmanager, ConfigMap (v1) has been added:
# ......
# ......
# OUTPUT TRIMMED
```

#### 仓库

- 前面已经提过这个话题，但为了完整性，和上面的例子类似，我们也可以在 `.repositories` 段下定义 `OCI` 仓库。
- 示例如下：

```
repositories:
  - name: ocirepo
    url: registry-1.docker.io/bitnamicharts
    oci: true
releases:
  - name: nginx
    namespace: default
    chart: ocirepo/nginx
    version: 15.4.4
    wait: true
    set:
      - name: service.type
        value: ClusterIP
```

- 如果引用的是 `oci` 仓库，务必把 `repositories[].oci` 设为 true。

```
$ helmfile apply
Pulling registry-1.docker.io/bitnamicharts/nginx:15.4.4
Comparing release=nginx, chart=/tmp/helmfile4237214626/default/nginx/nginx/15.4.4/nginx
********************

        Release was not present in Helm.  Diff will show entire contents as new.

********************
default, nginx, Deployment (apps) has been added:
# ......
# ......
# OUTPUT TRIMMED
```

欢迎阅读并分享你的想法和评论。

学习愉快！

参考资料：

- <https://helmfile.readthedocs.io/en/latest/>

> 💡 **译注**：为什么不直接写一堆 `helm upgrade --install` 脚本，而要用 helmfile？关键在于「声明式状态」与「差异预览」这两件事。脚本是命令式的，执行顺序、失败重试、跳过已完成项都得自己写；helmfile 把 N 个 release 收敛成一个 state file，`diff` 能一次展示所有 release 的待变更内容，`apply` 再按依赖顺序同步。代价是多一个二进制、多一层抽象，以及插件初始化这一步——这也是为什么必须先跑 `helmfile init`。

## 总结

- 选型判断：chart 之间如果共享模板、需要一起版本化，用父 chart / 子 chart（方案 1）；chart 彼此独立、只是要一起部署，用 helmfile（方案 2）更自然。
- `helmfile diff` 是这套工具的核心价值：部署前先看到每个 release 的真实差异，再决定要不要 `apply`，比盲跑 `helm upgrade` 安全得多。
- values 覆盖的两条路径要分清：`set` 用于少量键（对应 `--set`），`values` 用于成组的配置文件（对应 `--values`）；两者可以同时出现在一个 release 上。
- `.repositories` 不只是省字：它把「仓库地址」这个易变信息集中到一处，换源或加认证时不需要改每个 release 的 `chart` 字段。
- 三类 chart 来源的写法要记牢：本地用 `./chart`，OCI 用 `oci://...` 或 `repositories[].oci: true` 加 `repo/chart`，HTTPS 仓库先声明 `repositories` 再用 `repo/chart`。
