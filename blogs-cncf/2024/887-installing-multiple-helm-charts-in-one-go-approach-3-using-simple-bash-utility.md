# 一次装完多个 Helm Chart（方案 3：用一个简单的 bash 工具）

> 原文标题：Installing multiple helm charts in one go [Approach 3 – using simple bash utility]
> 原文链接：https://www.cncf.io/blog/2024/08/06/installing-multiple-helm-charts-in-one-go-approach-3-using-simple-bash-utility/
> 发布日期：2024-08-06
> 原文作者：Sunny Bhambhani

---

## 核心要点

- 方案 3 是一条 bash 脚本（叫 `helmister`），用一个 `config.yaml` 声明所有 release，执行 `./helmister install` 或 `./helmister uninstall` 就能一次装完或清空。
- 选 bash 而不是 helmfile 的理由是环境：气隙环境里搬工具、走安全审批流程都很麻烦，而 bash 工程师普遍看得懂、容易改。
- `config.yaml` 分两层：`dry_run`、`create_namespace`、`wait`、`timeout` 四个键对所有 release 生效；`charts` 数组里每个元素独立配置单个 release。
- `charts` 元素中除 `version` 和 `namespace` 外都是必填；缺省时 `version` 取 latest、`namespace` 落到 `default`。
- chart 来源同时支持 `oci://` 与 `https://` 两种 registry，实测一次装上了 Bitnami 的 nginx（OCI）与 Argo CD（HTTPS，版本 6.4.0）。
- 脚本额外做了一件 helm 不会做的事：装完后轮询 Pod 是否 Running，每 5 秒一次、最多 20 分钟，未就绪则结束进程——但只管 Pod，不管其它 K8s 对象。

## 导读

这是「一次装完多个 chart」系列第三篇。第一篇用父子 chart 把多个组件打包成一个，第二篇用 `helmfile.yaml` 在部署层编排，本篇把两者都抛开，直接写一个几十行的 bash 脚本：读一个 YAML 状态文件，循环调 `helm`，顺手做 Pod 健康检查。文章的重点不在脚本有多精巧，而在于解释什么时候「土办法」反而是正解——气隙环境、安全审批、团队技能栈这三条现实约束，往往比工具本身的优雅程度更决定性。文末给出了完整的执行日志和集群状态，可以照着复现。

---

本文讨论 `Approach 3`，也就是如何用一个简单的 bash 工具一次安装多个 helm chart。

如果你还没读过我之前讨论其它方案的文章，欢迎先去读一下。

- 参考：[一次装完多个 helm chart（方案 1：使用父/子 chart）](https://dev.to/aws-builders/installing-multiple-helm-charts-in-one-go-approach-1-5d1p)
- 参考：[一次装完多个 helm chart（方案 2：使用 helmfile）](https://dev.to/aws-builders/installing-multiple-helm-charts-in-one-go-approach-2-using-helmfile-4e4h)

**动机**

我为什么会想到写一个简单的 bash 工具？

- 在一些气隙（air-gapped）环境里，使用现成的工具/程序有时会比较困难，因为把东西搬进气隙环境本身就是个挑战。
- 有些环境的安全性要求很高，使用一个工具/程序可能需要走完整的安全许可与审批流程，这整个过程简直是噩梦。
- 我选择 bash，原因是它在工程师中相当普遍，而且容易看懂。
- 源代码可以在这里找到：<https://github.com/sunnybhambhani/helmister>
- 你可以复制它，并按自己的需求调整。

附注：我给这个工具起了个名字 `helmister`（也叫 `helm-minister`），不过你完全可以随自己喜欢命名 🙂

**前置条件**

- 一个正在运行、权限正常的 Kubernetes 集群，本文使用的是 minikube。
- 本机已安装 `kubectl` 和 `helm`，用于与 Kubernetes 集群交互。
  - 参考：<https://kubernetes.io/docs/tasks/tools/>
  - 参考：<https://helm.sh/docs/intro/install/>
- 一份 helmister 仓库的克隆。
- 本机已安装 `yq`（必需）与 `cowsay`（可选）。

继续阅读

- 校验 [Helm Chart 的完整性](https://www.cncf.io/blog/2022/11/24/verify-the-integrity-of-the-helm-charts-stored-in-oci-compliant-registries-as-oci-artifacts/)
- 用 Helm Chart 在 [MicroK8s 上快速部署应用](https://www.cncf.io/blog/2021/03/23/quick-application-deployments-on-microk8s-using-helm-charts/)
- 获取 [Kubernetes 认证](https://www.cncf.io/training/certification/software-conformance/)
- 现在就注册 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

**Helmister**

- 这是一个很小的 bash 工具，可以一次安装和卸载多个 helm chart。这个想法受 `helmfile` 启发。
- 用法很简单，运行该工具后面跟上选项（install 或 uninstall）即可：`./helmister [install/uninstall]`。
- 在底层它会调用 `helm` 二进制，因此可以理解为对 `helm` 的一层包装。
- 它读取一个 `config.yaml` 文件，里面包含所有 release 的必要信息以及公共参数。
- 它同时支持 `oci://` 和 `https://` 两种 helm registry。
- 附注：未来我计划给它添加更多选项/功能。

下图是脚本的执行路径：

{{< figure src="/images/posts/cncf/887-installing-multiple-helm-charts-in-one-go-approach-3-using-simple-bash-utility/01-flow.svg"
    caption="helmister 读取 config.yaml 后循环调用 helm 逐个安装 release，再轮询 Pod 状态，全过程写入 logs 目录。" >}}

> 💡 **译注**：这个脚本相对 `helmfile` 的真正差异在「依赖顺序」上。helmfile 有 `needs` 字段可以显式声明 release 之间的依赖，而 helmister 只按 `charts` 数组的顺序依次执行，顺序即依赖——所以数组里 Argo CD 一类的 CRD 提供者必须写在使用方之前。反过来，这种「顺序即依赖」也让脚本没有额外的状态要维护，在气隙环境里少一份依赖就少一份风险。

**目录结构**

```
.
├── config.yaml
├── helmister
├── logs
│   ├── archive
│   │   └── helmister_20240227_170201.tar.gz
│   └── helmister.log
├── README.md
└── values
    ├── argo-cd.yaml
    └── nginx-values.yaml
```

- *helmister*，这是用 bash 写的脚本，直接 `cat` 就能看到里面所有的内容。
- *config.yaml*，这是主配置文件，你也可以叫它状态文件。它包含你想在集群里安装的所有 release 列表，另外还有一些在所有 release 之间通用、常见的键值对。这个配置文件我最初用了 csv 格式，后来决定改成 yaml，因为可读性更好。
- *logs*，这个目录存放该工具的日志，包含最近一次执行的信息，以及归档的历史日志（需要参考时查看）。
- *README.md*，包含一点关于该工具的文档，以及它有哪些选项。
- *values*，这是放置所有 values 文件的目录（它可以在你系统里的任何位置，为了简单起见我把它们放在了同一目录下）。
- 接下来说说 `config.yaml`，这是核心配料。

**config.yaml**

```
dry_run: false
create_namespace: true
wait: false
timeout: false # If true, defaults to 20 mins
charts:
  - release_name: nginx
    chart_name: nginx
    chart_repo: oci://registry-1.docker.io/bitnamicharts
    values_file: values/nginx-values.yaml
  - release_name: argocd
    chart_name: argo-cd
    chart_repo: https://argoproj.github.io/argo-helm
    values_file: values/argo-cd.yaml
    version: 6.4.0
    namespace: argo-cd
```

- 最开始的那些键值对对所有 release 通用。
- *charts*，是一个数组，包含需要在 Kubernetes 集群里安装的所有 release 列表。
- *dry_run*，布尔值 [true 或 false]，如果为 true，则不会创建任何 Kubernetes 资源，只做一次试运行。
- *create_namespace*，布尔值 [true 或 false]，如果为 true，它会为 charts 数组中指定的 release 自动创建 namespace。
- *wait*，布尔值 [true 或 false]，如果为 true，其行为类似 `helm --wait`，即 shell 会一直被占用，直到所有 Kubernetes 资源创建完成。
- *timeout*，布尔值 [true 或 false]，如果为 true，其行为类似 `helm --timeout=20m`，即如果所有资源没有在 20 分钟内创建完成，执行就会失败。默认情况下我把超时设为 20 分钟，这已经绰绰有余。
- *charts*，是一个数组，包含各个 release 的详细信息。除 version 和 namespace 外，所有键值对都是必填的。
  - *release_name*，这是 release 的名称。
  - *chart_name*，这是需要安装的 chart 名称。
  - *chart_repo*，这是 chart 所在的 helm registry，可以是任何 `oci://` 或 `https://` registry。
  - *values_file*，包含各个 release 的 values 文件路径。
  - *version*，这是需要安装的 chart 版本。此项可选，如果不提供，则视为 `latest` 版本。
  - *namespace*，这是 chart 将被安装到的位置。此项同样可选，如果不提供将安装到 `default` namespace。

下图是这两层配置的关系：

{{< figure src="/images/posts/cncf/887-installing-multiple-helm-charts-in-one-go-approach-3-using-simple-bash-utility/02-config-compare.svg"
    caption="config.yaml 的两层结构：通用参数对所有 release 生效，charts 数组里每个元素独立描述一个 release 的 chart 来源、values 与可选的版本和命名空间。" >}}

**来看实际效果**

- 我会使用同一份 `config.yaml`，它会从 `oci://` registry 安装一个 helm release 到 `default` namespace（因为我没有为该 release 指定 namespace），再从 `https://` registry 安装另一个到 `argo-cd` namespace。同时注意 nginx 的版本：这里我也没有指定版本，它会自动选可用的最新版本。
- 这是我集群当前的状态。

```
$ k get ns
NAME              STATUS   AGE
default           Active   28s
kube-node-lease   Active   28s
kube-public       Active   29s
kube-system       Active   29s
```

```
$ helm list -A
NAME    NAMESPACE       REVISION        UPDATED STATUS  CHART   APP VERSION
```

```
$ ./helmister install
[2024-07-23 15:02:47] [INFO] Using file: config.yaml
 ____________________________
< Helmister, Install charts! >
 ----------------------------
   \
    \
        .--.
       |o_o |
       |:_/ |
      //   \ \
     (|     | )
    /'\_   _/`\
    \___)=(___/

[2024-07-23 15:02:47] [INFO] Generic/common values based on config.yaml file
[2024-07-23 15:02:48] [INFO] Dry Run: false
[2024-07-23 15:02:48] [INFO] Create Namespace: true
[2024-07-23 15:02:48] [INFO] Wait: false
[2024-07-23 15:02:48] [INFO] Timeout: false
[2024-07-23 15:02:48] [INFO] ****************************
[2024-07-23 15:02:48] [INFO] Chart specific values based on config.yaml file
[2024-07-23 15:02:48] [INFO] Release Name: nginx
[2024-07-23 15:02:48] [INFO] Chart Name: nginx
[2024-07-23 15:02:48] [INFO] Chart Repo: oci://registry-1.docker.io/bitnamicharts
[2024-07-23 15:02:48] [INFO] Values File: values/nginx-values.yaml
[2024-07-23 15:02:48] [INFO] Version: null
[2024-07-23 15:02:48] [INFO] Namespace: null
[2024-07-23 15:02:48] [INFO] ****************************
[2024-07-23 15:02:48] [INFO] Installing nginx with release name nginx from oci://registry-1.docker.io/bitnamicharts with version null using values file: values/nginx-values.yaml in default namespace
...
...
OUTPUT TRIMMED
```

- 实际的 stdout 输出可以[在这里找到](https://github.com/sunnybhambhani/helmister/blob/main/artifacts/sample_logs/during_installation_on_stdout.log)。
- 你会看到它提供了关于到底在做什么的所有细枝末节。
- 例如：通用值
  - 这里我把 create_namespace 标记为 true，因为我还没有 argo-cd namespace，而我想把 argocd release 装进去。

```
[2024-07-23 15:02:47] [INFO] Generic/common values based on config.yaml file
[2024-07-23 15:02:48] [INFO] Dry Run: false
[2024-07-23 15:02:48] [INFO] Create Namespace: true
[2024-07-23 15:02:48] [INFO] Wait: false
[2024-07-23 15:02:48] [INFO] Timeout: false
```

- 接下来你会看到 charts 数组中各项的 chart/release 专属值，一个一个来：

```
[2024-07-23 15:03:31] [INFO] Chart specific values based on config.yaml file
[2024-07-23 15:03:31] [INFO] Release Name: argocd
[2024-07-23 15:03:31] [INFO] Chart Name: argo-cd
[2024-07-23 15:03:31] [INFO] Chart Repo: https://argoproj.github.io/argo-helm
[2024-07-23 15:03:31] [INFO] Values File: values/argo-cd.yaml
[2024-07-23 15:03:31] [INFO] Version: 6.4.0
[2024-07-23 15:03:31] [INFO] Namespace: argo-cd
```

- 这里我显式加了一个额外的检查，用来检查 Pod 是否已启动且健康（这是 Pod 专属的，不会考虑其它 k8s 对象）。
- 它会在接下来的 20 分钟里持续检查，每 5 秒一次。如果 Pod 仍处于非运行状态，它会终止进程。

```
[2024-07-23 15:03:47] [WARN] Pods for release argocd are not yet in Running state, checking again in 5 seconds
```

- 一旦所有 Pod 都进入运行状态、且它已部署完所有 release，就会打印一条成功消息。

```
[2024-07-23 15:05:20] [INFO] All actions completed successfully
```

- 做完之后，如果需要，你也可以从 logs 目录里看日志。样例可以[在这里找到](https://github.com/sunnybhambhani/helmister/blob/main/artifacts/sample_logs/actual_log_file.log)。
- 下面是我集群现在的状态：

```
$ helm list -A
NAME    NAMESPACE       REVISION        UPDATED                                 STATUS          CHART           APP VERSION
argocd  argo-cd         1               2024-07-23 15:03:34.46715742 +0530 IST  deployed        argo-cd-6.4.0   v2.10.1
nginx   default         1               2024-07-23 15:02:53.590367521 +0530 IST deployed        nginx-18.1.5    1.27.0
```

```
$ k get ns
NAME              STATUS   AGE
argo-cd           Active   58m
default           Active   62m
kube-node-lease   Active   62m
kube-public       Active   62m
kube-system       Active   62m
```

```
$ k get pods -n argo-cd
NAME                                                READY   STATUS    RESTARTS   AGE
argocd-application-controller-0                     1/1     Running   0          58m
argocd-applicationset-controller-68cd75bc89-d4q8x   1/1     Running   0          58m
argocd-dex-server-84b5bbdcbf-c4qv2                  1/1     Running   0          58m
argocd-notifications-controller-7bc55c495d-xz6gt    1/1     Running   0          58m
argocd-redis-5d5cdcfd54-2rx26                       1/1     Running   0          58m
argocd-repo-server-756ff4cd7d-rpvh7                 1/1     Running   0          58m
argocd-server-7587d49b7b-9h47l                      1/1     Running   0          58m
```

```
$ k get pods -n default
NAME                     READY   STATUS    RESTARTS   AGE
nginx-569b6bc698-48qqt   1/1     Running   0          59m
nginx-569b6bc698-9qzpv   1/1     Running   0          59m
nginx-569b6bc698-wflrj   1/1     Running   0          59m
```

- 如果你想卸载，只需执行：

```
$ ./helmister uninstall
```

- 它会把 `config.yaml` 中指定的所有 release 全部清理干净。
- 样例日志可以[在这里找到](https://github.com/sunnybhambhani/helmister/blob/main/artifacts/sample_logs/during_uninstallation_on_stdout.log)。

欢迎使用它，并按你的需求做调整。

我很快会给它添加更多功能。

学习愉快！

参考资料：

- Google/Stackoverflow/Linux man pages 等

## 总结

- **选择工具要看环境约束，而不是看优雅程度**：气隙环境搬二进制困难、审批流程长，这两点足以让几十行 bash 胜过成熟工具；反之在有正常网络与包管理的团队里，helmfile 的 `needs`、`diff`、模板能力明显更值钱。
- **状态文件是这套方案的支点**：把「装什么」从命令行参数挪进 `config.yaml` 之后，安装与卸载共用同一份声明，重复执行的行为可预期。
- **全局参数与单 release 参数要分清**：`wait`、`timeout`、`dry_run` 是全局开关，`version`、`namespace` 是单选；混用会出现「想只等某一个 release 却全局都等」的尴尬。
- **Pod 健康检查是加分项但覆盖面有限**：脚本只检查 Pod，不检查 Deployment 可用副本数、Job 完成状态、CRD 是否 Established，因此不能替代 `helm --wait`。
- **顺序即依赖是隐性契约**：数组顺序决定了安装顺序，加新 release 时要留意插在什么位置；这一点在脚本的 README 里值得显式写清楚。
