# Kubernetes 加固可以很简单：用 kube-bench 跑 CIS Benchmark

> 原文标题：Kubernetes hardening made easy: Running CIS Benchmarks with kube-bench
> 原文链接：https://www.cncf.io/blog/2025/04/08/kubernetes-hardening-made-easy-running-cis-benchmarks-with-kube-bench/
> 发布日期：2025-04-08

---

## 核心要点

- CIS Benchmark 是 CIS（Center for Internet Security）发布的加固基线，Kubernetes 部分除了 vanilla 版本，还单独提供 EKS、AKS、GKE 等托管发行版的基准 PDF。
- CIS 自家的工具里，免费版 **CIS-CAT Lite 不支持 Kubernetes**，能扫 Kubernetes 的 CIS-CAT Pro 只对 CIS SecureSuite 会员开放。
- 开源的 **kube-bench**（Aqua Security 出品）是社区里最常用的替代品，本文用的是 **v0.10.2**，示例基准版本为 `cis-1.24`。
- kube-bench 有三种跑法：装本机 deb 包、以 Job 形式跑在集群里、或以容器方式跑；容器方式必须挂载宿主机 `/etc`、`/var`、`/usr/bin`、`/usr/lib` 并带 `--pid host`。
- 输出的每一段都以 `PASS / FAIL / WARN / INFO` 统计收尾，末尾给出 `Summary policies`、`Summary node`、`Summary total` 三张总表，示例集群的结果是 **57 PASS / 19 FAIL / 54 WARN**。
- 改造建议（Remediation）会直接给出命令，多数就是 `chmod 600`、`chown etcd:etcd` 这类操作，可以照着逐条消项。

## 导读

在安全事件和入侵与日俱增的今天，让应用与基础设施持续符合安全基线已经是一项日常工作，而 CIS Benchmark 就是这套基线的公开来源。这篇文章从 CIS 是什么、基准怎么下载、官方工具为什么不够用讲起，落到一个具体可执行的答案：用开源工具 kube-bench 跑检查。作者给了三条落地路径——本机 deb 包、集群 Job、容器——并附上了完整的命令与真实输出片段，最后展示了 remediation 段落长什么样。如果你正被「集群到底哪里不合规」这个问题卡住，这篇文章给的是一个下午就能跑出第一份报告的做法。

---

在当今世界，安全风险和入侵事件每天都在增加，让应用和基础设施持续符合安全标准至关重要——而这正是 CIS（Center for Internet Security）的 CIS Benchmark 的用武之地。有了 kube-bench，执行这些检查变得直截了当，帮你带着信心加固 Kubernetes 集群。

## CIS Benchmarks

> 以下是 CIS 官网上的使命声明。

我们的使命是让互联世界更安全：通过开发、验证并推广及时的最佳实践方案，帮助个人、企业和政府抵御无处不在的网络威胁。

> 参考：<https://www.cisecurity.org/> 了解更多细节。

它基本上帮我们把下面这几件事记下来：

- 该用哪些最佳实践 / 指南？
- 有哪些工具可以帮我们扫描应用或基础设施？
- 确保这些最佳实践被及时更新。

这些基准覆盖多个平台，包括：

- 所有公有云厂商。
- 各类软件。
- DevSecOps 工具。
- 移动设备。
- 操作系统。
- 以及更多。

完整清单可以在这里找到：<https://learn.cisecurity.org/benchmarks>

## CIS Benchmarks：下载对应平台的 PDF

下载 PDF 文件时，你只需要提供一些关于自己的常规信息。

填写完成后点击「Submit」，你会收到一封邮件，里面带有可以下载各类基准的链接。

过程大致是这样的：

点击「Access PDFs」之后，你会被带到他们那份详尽的基准清单，大致如下：

你可以任选所需，但由于我们眼下关心的是 Kubernetes，我们会往下滚动到 Kubernetes 那一节。

好消息是，它并不局限于 vanilla Kubernetes——我们甚至能下载 AWS 的 EKS、Azure 的 AKS、Google 的 GKE 等所有 Kubernetes 发行版的基准。

下载某个具体的 PDF 之后，你会看到它包含大量细节，包括建议项、问题描述、影响、修复方式等。

现在，如果你留意过，会发现这份 PDF 里包含成千上万条建议，逐条过一遍并逐条应用是件很耗时的事——再想象一下你有几百个集群。不过我还是建议你至少通读一遍，了解它包含哪些内容、我们能怎么利用它。

{{< figure src="/images/posts/cncf/1177-kubernetes-hardening-made-easy-running-cis-benchmarks-with-kube-bench/01-loop.svg"
    caption="kube-bench 的闭环：CIS 把最佳实践写成条目，kube-bench 把它们变成逐项判定，FAIL 项自带 remediation 命令，改完再跑一遍直到收敛。" >}}

为了让日子好过一点，有几个工具能帮我们自动化这个过程，帮我们定位差距所在，从而快速修掉。

## CIS Benchmarks：工具

有几个工具由 CIS 自己维护，比如 CIS-CAT Lite、CIS-CAT Pro 等。CIS-CAT Lite 是免费版本，只支持有限的选项，其中**不包括 Kubernetes**。支持 Kubernetes 的是 CIS-CAT Pro，但它只对 CIS SecureSuite 会员开放。

> 参考：<https://www.cisecurity.org/cybersecurity-tools> 了解这些工具的更多细节。

现在说说好消息：社区给了我们几个做同样事情的开源工具 😉 其中用得最多的是 kube-bench（来自 Aqua Security）。

## 上手：kube-bench

kube-bench 是一个检查 Kubernetes 是否被安全部署的工具，做法是运行 CIS Kubernetes Benchmark 中记录的那些检查项。

它一次运行会按基准的章节顺序逐段扫描，覆盖范围大致如下：

{{< figure src="/images/posts/cncf/1177-kubernetes-hardening-made-easy-running-cis-benchmarks-with-kube-bench/02-scope.svg"
    caption="kube-bench 的检查面：从控制平面静态清单的文件权限、etcd 数据目录，到 kubelet 参数与 5.x 的集群级策略，逐段给出 PASS/FAIL/WARN。" >}}

**kube-bench 有多种运行方式。**

### 通过包管理器安装

- 从 GitHub releases 页面下载适合你操作系统的安装包并安装。
- 参考：<https://github.com/aquasecurity/kube-bench/releases>
- 因为我用的是 Ubuntu，所以我会用 dpkg 来安装这个包。

```
$ wget https://github.com/aquasecurity/kube-bench/releases/download/v0.10.2/kube-bench_0.10.2_linux_amd64.deb
$ sudo dpkg -i kube-bench_0.10.2_linux_amd64.deb
Selecting previously unselected package kube-bench.
(Reading database ... 41333 files and directories currently installed.)
Preparing to unpack kube-bench_0.10.2_linux_amd64.deb ...
Unpacking kube-bench (0.10.2) ...
Setting up kube-bench (0.10.2) ...
$ kube-bench version
0.10.2
```

### 以 Job 形式在 Kubernetes 集群中运行

- 从同一个 GitHub 链接拿到 `job.yaml`，部署到你的集群上。
- 参考：<https://github.com/aquasecurity/kube-bench/blob/main/job.yaml>
- 针对不同平台有多种 `job*.yaml` 可用，比如 EKS、AKS、GKE 等。

```
$ kubectl apply -f https://raw.githubusercontent.com/aquasecurity/kube-bench/main/job.yaml
job.batch/kube-bench created
```

```
$ k get pods
NAME               READY   STATUS      RESTARTS   AGE
kube-bench-n22k9   0/1     Completed   0          96s
```

```
$ k logs kube-bench-n22k9 | head -n 20
[INFO] 1 Control Plane Security Configuration
[INFO] 1.1 Control Plane Node Configuration Files
[PASS] 1.1.1 Ensure that the API server pod specification file permissions are set to 600 or more restrictive (Automated)
[PASS] 1.1.2 Ensure that the API server pod specification file ownership is set to root:root (Automated)
[PASS] 1.1.3 Ensure that the controller manager pod specification file permissions are set to 600 or more restrictive (Automated)
[PASS] 1.1.4 Ensure that the controller manager pod specification file ownership is set to root:root (Automated)
[PASS] 1.1.5 Ensure that the scheduler pod specification file permissions are set to 600 or more restrictive (Automated)
[PASS] 1.1.6 Ensure that the scheduler pod specification file ownership is set to root:root (Automated)

OUTPUT TRIMMED
```

```
$ k logs kube-bench-n22k9 | tail -n 20
OUTPUT TRIMMED

5.7.3 Follow the Kubernetes documentation and apply SecurityContexts to your Pods. For a
suggested list of SecurityContexts, you may refer to the CIS Security Benchmark for Docker
Containers.

5.7.4 Ensure that namespaces are created to allow for appropriate segregation of Kubernetes
resources and that all new resources are created in a specific namespace.
```

```
== Summary policies ==
0 checks PASS
6 checks FAIL
29 checks WARN
0 checks INFO

== Summary total ==
57 checks PASS
19 checks FAIL
54 checks WARN
0 checks INFO
```

- 直接看 Pod 的日志就能拿到全部建议。这些日志包含针对不同 Kubernetes 组件的多个分段，比如 Controlplane、ETCD、Worker 节点等。
- 每个分段的末尾可以看到该段的检查统计，日志最末尾则会给出总体摘要（如上所示）。

```
== Summary node ==
14 checks PASS
2 checks FAIL
8 checks WARN
0 checks INFO
```

### 以 Docker 容器方式运行

```
docker run --rm --net host --pid host --user 0 \
  -v /etc:/etc:ro \
  -v /var:/var:ro \
  -v /usr/bin:/usr/bin:ro \
  -v /usr/lib:/usr/lib:ro \
  aquasec/kube-bench:latest --benchmark cis-1.24
```

- 你可以按需更换版本，1.24 是当前最新的一个。
- 关于版本的更多细节可以在这里找到：<https://github.com/aquasecurity/kube-bench/tree/main/cfg>
- 这种方式同样只需看容器的日志，你会得到与上一节相同的输出。

> 💡 **译注**：为什么跑 kube-bench 要求 `--pid host` 和把宿主机 `/etc`、`/var` 只读挂进去？因为大量 CIS 检查项看的不是「集群 API」，而是节点上的文件与进程：API Server 静态 Pod 清单的权限、etcd 数据目录的属主、kubelet 的启动参数、以及进程暴露在 `/proc` 里的命令行。容器有独立的 PID 与文件系统命名空间，不加上这些挂载，kube-bench 看到的只会是一个空白的容器根目录，于是所有检查项都会变成 WARN 或直接无法判定。这也解释了另一件事：kube-bench 必须在**每个节点**上跑一遍，只在控制平面跑一次是不够的。

修复步骤大致长这样：

```
== Remediations master ==
1.1.9 Run the below command (based on the file location on your system) on the control plane node.
For example, chmod 600 <path/to/cni/files>

1.1.11 On the etcd server node, get the etcd data directory, passed as an argument --data-dir,
from the command 'ps -ef | grep etcd'.
Run the below command (based on the etcd data directory found above). For example,
chmod 700 /var/lib/etcd

1.1.12 On the etcd server node, get the etcd data directory, passed as an argument --data-dir,
from the command 'ps -ef | grep etcd'.
Run the below command (based on the etcd data directory found above).
For example, chown etcd:etcd /var/lib/etcd

1.1.19 Run the below command (based on the file location on your system) on the control plane node.
For example,
chown -R root:root /etc/kubernetes/pki/
```

## 参考

– <https://www.cisecurity.org/>

– <https://github.com/aquasecurity/kube-bench>

欢迎分享你的想法和经验，学习愉快！🙂

---

## 总结

- **先分清「谁在查、查什么」**：CIS-CAT Lite 免费但不覆盖 Kubernetes，CIS-CAT Pro 覆盖却要会员；kube-bench 是这条链路上唯一零成本的选项，代价是它只做「检查」不做「持续监控」。
- **三种跑法对应三种场景**：本机 deb 包适合手工排查单节点；集群 Job 适合把报告落成一次性的 Kubernetes 资源；容器方式适合在 CI 或节点初始化脚本里调用。生产上真正可持续的做法是把它接进定时任务或流水线，而不是靠人想起来才跑。
- **输出要按段落读，不要只看总数**：`Summary total` 里的 19 个 FAIL 可能全部集中在 5.x 策略项，也可能是 1.x 文件权限分散在各处，两者的修复成本完全不同。
- **WARN 不是「没问题」**：大量 WARN 表示该检查项无法自动判定（需要人工确认，或版本/发行版不匹配），示例里 WARN 有 54 条，比 FAIL 还多，这部分才是真正需要人工过一遍的。
- **托管集群的基线不一样**：EKS、AKS、GKE 的控制平面由云厂商管理，你改不了 API Server 的清单文件权限，所以必须换用对应发行版的基准，否则会得到一堆无法整改的 FAIL。
- **合规是持续动作**：kube-bench 只是把「当前状态」拍成快照，集群升级、配置漂移、新工作负载上线都会让结果变化，要把复跑纳入例行流程。

一句话概括：kube-bench 把几千页的 CIS PDF 变成了一份可以逐条消项的检查清单，价值不在「扫出了多少 FAIL」，而在每条 FAIL 后面都跟着一条能直接执行的修复命令。
