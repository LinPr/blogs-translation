# 用 Kubescape 与 kube-bench 加固 Kubernetes 集群

> 原文标题：Securing Kubernetes cluster using Kubescape and kube-bench
> 原文链接：https://www.cncf.io/blog/2022/09/09/securing-kubernetes-cluster-using-kubescape-and-kube-bench/
> 发布日期：2022-09-09

---

## 核心要点

- kube-bench（Aqua Security）按 CIS Benchmark 扫描节点，检查 master、worker、etcd 节点的配置文件权限、属主与控制面启动参数，并直接给出修复命令。
- kube-bench 的短板在集群内对象：输出接近「指导意见」，不会告诉你哪个 ClusterRoleBinding 或哪个字段违反了哪条控制。
- Kubescape（ARMO）按 NSA、MITRE 以及自研的 ArmoBest、DevOpsBest 框架扫描集群内对象，能把失败点定位到配置文件的某一行。
- 两者互补而不重叠：kube-bench 负责集群搭建与新增节点时的一次性基线，Kubescape 负责日常巡检与 CI/CD 准入。
- Kubescape 的详细分析依赖 ARMO 托管门户；不上传集群信息时可用 CLI 模式与 air-gap 部署，但要自己用 cron 之类的工具调度扫描。

## 导读

业务上云之后，Kubernetes 的加固成了很多团队的空白区：NSA、MITRE、CIS 发布的基准文档极其详尽，手动逐条核对不现实。这篇文章对比了两款主流开源工具——kube-bench 与 Kubescape——并给出了明确的分工建议。文章的价值在于它不满足于罗列功能，而是用真实输出说明了「节点视角」与「对象视角」的差别：前者精确到文件和命令行参数，后者精确到 YAML 的某一行。读完你能判断在自己的场景里该用哪个、什么时候用、以及它们的局限在哪里。

---

*客座文章，原文发表于 [InfraCloud 博客](https://www.infracloud.io/blogs/securing-kubernetes-cluster-kubescape-kubebench/)，作者 Amar Chand。*

随着企业采用云原生技术，Kubernetes 已成为容器编排的首选工具。部署与管理应用从未如此简单。然而，在有容器的情况下加固集群却像是一片未知水域。攻击者不断寻找新的入侵方式，而社区则昼夜不停地加固防线。

要提升集群的安全性，首先得理解它是什么、如何工作。为此需要对集群做细致分析，包括存放 Kubernetes 组件配置文件的文件系统、对制品的逐行分析等。NSA、MITRE、CIS 等机构会发布基准并持续更新，以维护 Kubernetes 集群的安全。但这些基准涵盖的细节太多，手工核对会是一个非常漫长的过程。

在探索如何为 Kubernetes 集群建立漏洞评估扫描时，我们遇到了两个工具：kube-bench 与 Kubescape。

本文会讨论这两个工具的开源版本：它们的能力、工作方式、使用的框架、什么时候用、为什么用，以及它们如何互补。

## 什么是 kube-bench？

kube-bench 是 [Aqua Security](https://www.aquasec.com/) 出品的工具，其开源版本按[互联网安全中心（CIS）的基准](https://www.cisecurity.org/cis-benchmarks/)分析集群。

### kube-bench 如何工作？

kube-bench 不是常驻集群运行的，而是用简单命令在所有节点上运行一次。检测被划分为若干 section，例如：

- Master Node Security Configuration
- etcd Node Configuration
- Control Plane Configuration
- Worker Node Security Configuration
- Kubernetes Policies

每个 section 会输出自己的检测项、针对失败或告警项给出的修复建议，以及该 section 的摘要（PASS/FAIL/WARN/INFO 计数）。最后会输出一个总体摘要。以下是在 minikube 集群上运行 kube-bench 的部分输出：

#### 检测项示例

```
[INFO] 1 Master Node Security Configuration
[INFO] 1.1 Master Node Configuration Files
[FAIL] 1.1.1 Ensure that the API server pod specification file permissions are set to 644 or more restrictive (Automated)
[FAIL] 1.1.2 Ensure that the API server pod specification file ownership is set to root:root (Automated)
[FAIL] 1.1.3 Ensure that the controller manager pod specification file permissions are set to 644 or more restrictive (Automated)
[FAIL] 1.1.4 Ensure that the controller manager pod specification file ownership is set to root:root (Automated)
[FAIL] 1.1.5 Ensure that the scheduler pod specification file permissions are set to 644 or more restrictive (Automated)
```

```
[INFO] 1.2 API Server
[WARN] 1.2.1 Ensure that the --anonymous-auth argument is set to false (Manual)
[PASS] 1.2.2 Ensure that the --token-auth-file parameter is not set (Automated)
[PASS] 1.2.3 Ensure that the --kubelet-https argument is set to true (Automated)
[PASS] 1.2.4 Ensure that the --kubelet-client-certificate and --kubelet-client-key arguments are set as appropriate (Automated)
[FAIL] 1.2.5 Ensure that the --kubelet-certificate-authority argument is set as appropriate (Automated)
```

#### 修复建议示例

```
1.1.1 Run the below command (based on the file location on your system) on the
master node.
For example, chmod 644 /etc/kubernetes/manifests/kube-apiserver.yaml

1.1.2 Run the below command (based on the file location on your system) on the master node.
For example,
chown root:root /etc/kubernetes/manifests/kube-apiserver.yaml

1.1.3 Run the below command (based on the file location on your system) on the master node.
For example,
chmod 644 /etc/kubernetes/manifests/kube-controller-manager.yaml

1.1.4 Run the below command (based on the file location on your system) on the master node.
For example,
chown root:root /etc/kubernetes/manifests/kube-controller-manager.yaml

1.1.5 Run the below command (based on the file location on your system) on the master node.
For example,
chmod 644 /etc/kubernetes/manifests/kube-scheduler.yaml
```

```
1.2.1 Edit the API server pod specification file /etc/kubernetes/manifests/kube-apiserver.yaml
on the master node and set the below parameter.
--anonymous-auth=false

1.2.5 Follow the Kubernetes documentation and setup the TLS connection between
the apiserver and kubelets. Then, edit the API server pod specification file
/etc/kubernetes/manifests/kube-apiserver.yaml on the master node and set the
--kubelet-certificate-authority parameter to the path to the cert file for the certificate authority.
--kubelet-certificate-authority=<ca-string>
```

#### 摘要示例

```
24 checks PASS
27 checks FAIL
13 checks WARN
0 checks INFO
```

### 部署方式

kube-bench 可以在宿主机上作为普通命令运行，也可以作为宿主上的容器用 Docker 命令运行，还可以作为 Kubernetes 集群内的 Job 运行。如果在容器/Pod 内运行，它需要访问宿主系统的 PID namespace。在 AKS、EKS、GKE、本地集群、OpenShift 以及 ACK（Alibaba Cloud Container Service for Kubernetes）上运行 kube-bench 的方法各有不同，但都有[完整文档](https://github.com/aquasecurity/kube-bench/blob/main/docs/running.md)。

### 什么时候用 kube-bench？

kube-bench 的分析在扫描节点（master 节点、worker 节点、etcd 节点）时表现很好。它会就配置文件的属主与权限、以及配置错误的 flag 与参数给出非常精确的指引，在适用处还会直接给出命令。不过我们的体验是：当它扫描集群内的制品时，输出更像是指导意见，不会指出究竟是哪个制品配置有误。下面列出 Kubernetes Policies section 下的部分检测项与修复建议：

#### 检测项

```
[INFO] 5 Kubernetes Policies
[INFO] 5.1 RBAC and Service Accounts
[WARN] 5.1.1 Ensure that the cluster-admin role is only used where required (Manual)
[WARN] 5.1.2 Minimize access to secrets (Manual)
[WARN] 5.1.3 Minimize wildcard use in Roles and ClusterRoles (Manual)
```

```
[INFO] 5.2 Pod Security Policies
[WARN] 5.2.1 Minimize the admission of privileged containers (Automated)
[WARN] 5.2.2 Minimize the admission of containers wishing to share the host process ID namespace (Automated)
[WARN] 5.2.3 Minimize the admission of containers wishing to share the host IPC namespace (Automated)
[WARN] 5.2.4 Minimize the admission of containers wishing to share the host network namespace (Automated)
[WARN] 5.2.5 Minimize the admission of containers with allowPrivilegeEscalation (Automated)
```

#### 修复建议

```
5.1.1 Identify all clusterrolebindings to the cluster-admin role. Check if they are used and if they need this role or if they could use a role with fewer privileges.
Where possible, first bind users to a lower privileged role and then remove the clusterrolebinding to the cluster-admin role :
kubectl delete clusterrolebinding [name]

5.1.2 Where possible, remove get, list and watch access to secret objects in the cluster.

5.1.3 Where possible replace any use of wildcards in clusterroles and roles with specific objects or actions.
```

```
5.2.1 Create a PSP as described in the Kubernetes documentation, ensuring that the .spec.privileged field is omitted or set to false.

5.2.2 Create a PSP as described in the Kubernetes documentation, ensuring that the .spec.hostPID field is omitted or set to false.

5.2.3 Create a PSP as described in the Kubernetes documentation, ensuring that the .spec.hostIPC field is omitted or set to false.

5.2.4 Create a PSP as described in the Kubernetes documentation, ensuring that the .spec.hostNetwork field is omitted or set to false.

5.2.5 Create a PSP as described in the Kubernetes documentation, ensuring that the .spec.allowPrivilegeEscalation field is omitted or set to false.
```

这类输出无法给出集群的清晰画面。例如上面的输出没有提供任何关于「究竟哪些字段/哪些 ClusterRoleBinding 违反了安全控制」的信息。如果你的集群规模较大，这类信息帮助不大。

### 与其他工具的集成

在撰写本文时，kube-bench 没有提供与其他工具的原生集成。不过 AWS Security Hub 已将其作为开源工具集成纳入。关于 kube-bench 与其他工具的集成，[详见此处](https://aws.amazon.com/about-aws/whats-new/2020/12/aws-security-hub-adds-open-source-tool-integration-with-kube-bench-and-cloud-custodian/)。除此之外，kube-bench 也支持以 JSON 格式输出扫描结果，因此如果你希望基于集群扫描结果生成报告或创建告警，可以围绕它写脚本。

以上就是 kube-bench 的全部内容。如我们所见，当我们想从节点侧加固集群时它非常出色；但在检查 Kubernetes 制品配置中的漏洞时，它无法给出精确的信息。这部分正好可以用接下来要讨论的、最近流行起来的另一个工具来覆盖，它叫 Kubescape。

## 什么是 Kubescape？

Kubescape 是 [ARMO Security](https://www.armosec.io/) 出品的工具，其开源版本按 NSA 与 [MITRE](https://www.mitre.org/capabilities/cybersecurity/overview/cybersecurity-resources/standards) 的指南分析集群。除这两个之外，ARMO 自己还为 Kubernetes 开发了两个安全框架，名为 ArmoBest 与 DevOpsBest，都可与 Kubescape 配合使用。

### Kubescape 如何工作？

Kubescape 既能在集群内运行，也能在 CI/CD 流水线中运行。这种灵活性让你可以持续检查集群以及 CI/CD 流水线。

与 kube-bench 不同，Kubescape 的检测不按 section 划分，而是使用 control（控制项）。在 Kubescape 的生态里，NSA/MITRE/ArmoBest/DevOpsBest 指南被拆成一组组小的策略（即 control）。每个 control 有自己的规则集，集群或流水线据此被扫描。通过 Web 界面，你还可以把门户上提供的 control 组合成自己的框架给 Kubescape 使用。扫描完成后，它会把细节发送到 [ARMO 的门户](https://www.armosec.io/)。你也可以直接在 Web 界面查看集群/流水线的安全态势。kube-bench 与 Kubescape 的一个主要区别在于：检查 Kubernetes 制品时，Kubescape 会深入到具体细节——在门户上，它会直接把你导航到某个制品配置中导致 control 失败的那一行。

如果你不想用 ARMO 的门户，也可以只扫描集群/流水线。问题在于这样你就无法从 Kubescape 原生地调度扫描，不过可以用 cron 之类的工具来做。以下是 CLI 输出的示例：

#### control 检查示例

```
[control: Naked PODs - https://hub.armo.cloud/docs/c-0073] failed 😥
Description: It is not recommended to create PODs without parental Deployment, ReplicaSet, StatefulSet etc.Manual creation if PODs may lead to a configuration drift and other untracked changes in the system. Such PODs won't be automatically rescheduled by Kubernetes in case of a crash or infrastructure failure. This control identifies every POD that does not have a corresponding parental object.
Failed:
 Namespace default
   Pod - bus
 Namespace kube-system
   Pod - storage-provisioner
Summary - Passed:22   Excluded:0   Failed:2   Total:24
Remediation: Create necessary Deployment object for every POD making any POD a first class citizen in your IaC architecture.
```

```
[control: Enforce Kubelet client TLS authentication - https://hub.armo.cloud/docs/c-0070] passed 👍
Description: Kubelets are the node level orchestrator in Kubernetes control plane. They are publishing service port 10250 where they accept commands from API server. Operator must make sure that only API server is allowed to submit commands to Kubelet. This is done through client certificate verification, must configure Kubelet with client CA file to use for this purpose.
Summary - Passed:2   Excluded:0   Failed:0   Total:2
```

#### 摘要示例

```
FRAMEWORKS: DevOpsBest (risk: 43.94), MITRE (risk: 15.93), ArmoBest (risk: 27.62), NSA (risk: 30.72)
+-----------------------------------------------------------------------+------------------+--------------------+---------------+--------------+
|                             CONTROL NAME                              | FAILED RESOURCES | EXCLUDED RESOURCES | ALL RESOURCES | % RISK-SCORE |
+-----------------------------------------------------------------------+------------------+--------------------+---------------+--------------+
| Access Kubernetes dashboard                                           |        0         |         0          |      98       |      0%      |
| Access container service account                                      |        41        |         0          |      45       |     91%      |
| Access tiller endpoint                                                |        0         |         0          |       0       |   skipped    |
| Allow privilege escalation                                            |        24        |         0          |      25       |     96%      |
| Allowed hostPath                                                      |        4        |         0          |      25       |     16%      |
.
.
.
.
.
+-----------------------------------------------------------------------+------------------+--------------------+---------------+--------------+
|                           RESOURCE SUMMARY                            |       131        |         0          |      185      |    28.35%    |
+-----------------------------------------------------------------------+------------------+--------------------+---------------+--------------+
```

### 部署方式

Kubescape 可以部署在任何 Kubernetes 集群上做例行检查，也可以部署在 CI/CD 流水线中，确保没有错误配置能进入生产环境。只要机器上有访问集群所需的 kubeconfig 文件，就可以在上面运行。

你可以用 [ARMO 门户](https://portal.armo.cloud/)上提供的一组简单命令安装或运行它。在 ARMO 门户注册后会得到一个 account ID；你还会拿到一组包含该 account ID 的命令，使所有集群或 CI/CD 扫描都能汇总到同一个页面上。

如果你想在 air-gap 的 Kubernetes 集群里运行 Kubescape，可以从 [Kubescape 的 GitHub 仓库](https://github.com/armosec/kubescape#install)安装，并按照仓库中 [Offline/Air-gaped Environment Support](https://github.com/armosec/kubescape#offlineair-gaped-environment-support) 一节的说明操作。

### 最适合用在哪里？

Kubescape 在常规集群和临时集群（为 CI/CD 检查而创建的集群）上都能高效工作。它的亮点在于检查集群内制品（也就是 Kubernetes 对象）的配置，原因是 ARMO 门户对每个失败的检查都提供了详细分析——在门户上，问题会被下钻到配置中导致 control 失败的那一行。

### 集成

Kubescape 原生提供与 Prometheus、Slack、Jenkins、CircleCI、GitHub、GitLab、Azure-DevOps、GCP-GKE、AWS-EKS 等的集成。集成步骤在 [ARMO 官方文档](https://hub.armosec.io/docs)与 [ARMO 门户的 Integrations 页面](https://portal.armo.cloud/settings/integrations)都有完整说明。

## 结论

Kubescape 与 kube-bench 在支持的框架、部署方式、执行扫描与给出结果的方式上都不同。更准确的说法是，两者各有强项。kube-bench 在扫描宿主机、文件权限与属主、以及各 Kubernetes 控制面组件的 flag 时证明了自己的价值；Kubescape 则在扫描集群内对象（如 Pod、Namespace、ServiceAccount 等）时体现价值。

下图概括了两者的覆盖范围差异：

{{< figure src="/images/posts/cncf/250-securing-kubernetes-cluster-using-kubescape-and-kube-bench/01-compare.svg"
    caption="kube-bench 的视野在节点与文件系统层，输出是精确到文件与 flag 的基线检查；Kubescape 的视野在集群对象层，输出是可下钻到具体字段的策略违规。" >}}

需要记住的是，ARMO 门户是托管方案，使用它就意味着要通过 Kubescape 把集群内资源的信息共享出去。不过如前面所说，你也可以只用 CLI 模式运行 Kubescape（见 Kubescape GitHub 仓库中 Offline/Air-gaped Environment Support 一节）。

总结一下，我认为 kube-bench 与 Kubescape 是互补的。搭建集群或向集群新增主机时应该用 kube-bench，因为文件权限、属主这类事情属于一次性任务，而保护集群配置免遭未授权访问非常重要。等集群/新主机跑起来之后，可以用 Kubescape 对集群内制品做例行扫描，因为它能把问题下钻到配置的某一行。

希望这篇文章对你有帮助。想读更多类似内容，可以订阅他们的周报；也欢迎在 [LinkedIn](https://www.linkedin.com/in/amardargad/) 上与我交流 🙂

在寻找云原生安全方面的帮助？可以看看我们作为 [DevSecOps 咨询服务的提供方](https://www.infracloud.io/cloud-native-security-services/)是如何帮助初创企业与大型企业的。

> 💡 **译注**：为什么这两个工具很难被一个工具替代？因为它们观测的平面不同。kube-bench 读的是宿主机文件系统与控制面进程的启动参数——这些信息在 apiserver 的 API 里根本看不到，必须落到节点上才能采集；Kubescape 读的是 apiserver 里的对象定义，属于「集群声明层」。前者回答「这台机器配得对不对」，后者回答「这个 YAML 写得对不对」。也正因如此，kube-bench 必须是特权的一次数运行，而 Kubescape 可以放进 CI 做准入拦截。

---

## 总结

- **先明确要回答的问题再选工具**：问「节点基线是否合规」用 kube-bench，问「集群对象是否违反策略」用 Kubescape。把两者混用去回答同一个问题，只会得到互相矛盾的数字。
- **kube-bench 的最佳时机是集群生命周期的早期**：装完 master/worker 节点、还没跑业务之前跑一次，把 `chmod 644`、`chown root:root`、`--anonymous-auth=false` 这类问题一次修掉。
- **Kubescape 的价值在于「可下钻」**：它把「Allow privilege escalation 24/25 失败」进一步定位到具体的 Deployment 与字段，这是集群规模变大后唯一还能操作的信息粒度。
- **门户是便利也是代价**：ARMO 托管门户提供 diff 级别的细节与历史趋势，代价是集群资源信息要外发；敏感环境应使用 CLI 模式并自建调度。
- **两者都替代不了人**：kube-bench 的多数条目是 Manual 级别，需要人工判断是否适用；Kubescape 给出的 risk score 也只是相对排序，不是合规结论。
- 一句话概括：kube-bench 守住节点，Kubescape 守住对象，二者拼起来才是完整的 CIS/NSA 视图。
