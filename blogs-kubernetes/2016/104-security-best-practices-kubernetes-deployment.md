# Kubernetes 部署的安全最佳实践

> 原文标题：Security Best Practices for Kubernetes Deployment
> 原文链接：https://kubernetes.io/blog/2016/08/security-best-practices-kubernetes-deployment/
> 发布日期：2016-08-31
> 原文作者：Michael Cherny（Aqua Security）

---

## 核心要点

- 最佳实践按容器生命周期的三个阶段组织：build（构建）、ship（分发）、run（运行），每个阶段都有对应的控制点。
- 镜像必须持续扫描 CVE 并且只允许可信镜像进入流水线：扫描放在 CI 里，未通过则流水线失败，镜像不进私有仓库。
- 不要在运行中的容器里直接 `apt-update`，这会破坏「镜像—容器」的一致性；正确做法是更新源镜像并用滚动更新重新部署。
- 用 Namespace 加授权插件划出管理边界，用 ResourceQuota 限定 CPU/内存，否则「吵闹邻居」会退化成 DoS。
- 限制 SSH 到节点，改用 `kubectl exec`；生产环境应配合 `DenyEscalatingExec` 准入控制阻止 `--privileged` Pod 的 exec/attach。
- 网络分段是难点：容器 IP 动态且同节点/跨节点都可能通信，当时要靠 Network Policy API（`net.alpha.kubernetes.io/v1alpha1`）声明允许关系。

## 导读

这是一篇按「构建—分发—运行」时间轴组织的 Kubernetes 安全清单，来自 Aqua Security 在自建 SaaS 平台上的实践。它回答的问题是：一个已经在用 Kubernetes 的团队，应该按什么顺序补上哪些安全控制。读完之后你能拿到六组可直接落地的措施——镜像漏洞扫描、镜像来源管控、节点访问收敛、授权边界、资源配额、网络分段——以及每一组背后的失败模式。需要注意的是，文中不少 API 仍是 2016 年的 alpha 形态，字段名与今天的 `policy/v1` 完全不同，把它当作「控制点清单」而不是「配置模板」来读。

*说明：本文中的部分建议已经不是最新状态。当前的集群加固选项见这份[文档](https://kubernetes.io/docs/tasks/administer-cluster/securing-a-cluster/)。*

*编者注：今天的文章由 Aqua Security 的 Amir Jerbi 和 Michael Cherny 撰写，基于他们从本地部署与云端部署中收集到的各种用例，描述 Kubernetes 部署的安全最佳实践。*

Kubernetes 提供了许多可以大幅提升应用安全性的控制手段。配置它们需要对 Kubernetes 以及部署的安全需求有深入了解。我们在此强调的最佳实践与容器生命周期对齐——构建（build）、分发（ship）、运行（run）——并且专门针对 Kubernetes 部署做了裁剪。我们已经在[自己的 SaaS 部署](http://blog.aquasec.com/running-a-security-service-in-google-cloud-real-world-example)中采用了这些实践，那套部署在 Google Cloud Platform 上运行 Kubernetes。

以下是我们对一个安全的 Kubernetes 应用部署的建议：

**确保镜像不含漏洞**

让运行中的容器带着漏洞，等于让环境随时可能被轻易攻破。只要确保没有已知漏洞的软件组件，许多攻击就可以被直接化解。

- **实施持续的安全漏洞扫描** —— 容器可能包含带有已知漏洞（CVE）的过期软件包。这不能是「一次性」流程，因为每天都有新漏洞公布。一个持续运转、不断评估镜像的流程，对维持所需的安全姿态至关重要。
- **定期为环境应用安全更新** —— 一旦在运行中的容器里发现漏洞，你应当始终更新源镜像并重新部署容器。尽量避免对运行中的容器做直接更新（例如 `apt-update`），因为这会破坏镜像与容器之间的关系。借助 Kubernetes 的滚动更新特性，升级容器极其容易——它通过把镜像升级到最新版本，来逐步更新一个运行中的应用。

**确保环境中只使用已授权的镜像**

如果没有一个流程来保证只有符合组织策略的镜像才能运行，组织就面临运行有漏洞甚至恶意容器的风险。从未知来源下载并运行镜像是危险的，这等同于在生产服务器上运行来自未知厂商的软件。不要这么做。

用私有镜像仓库存放已批准的镜像——确保你只把已批准的镜像推送到这些仓库。仅这一条就已经缩小了范围，把可能进入流水线的镜像数量从公开可用的数十万个削减到很小一部分。构建一条集成了安全评估（例如漏洞扫描）的 CI 流水线，让它成为构建过程的一部分。

CI 流水线应当确保只有经过审查的代码（被批准用于生产）才被用于构建镜像。镜像构建完成后应扫描安全漏洞，只有在未发现问题时才把镜像推送到私有仓库，再由该仓库完成到生产的部署。安全评估失败应当导致流水线失败，从而阻止安全质量不达标的镜像被推送到镜像仓库。

Kubernetes 中正在开发镜像授权插件（预计在 Kubernetes 1.4 中提供），它将能阻止未授权镜像的分发。更多信息见这个 [pull request](https://github.com/kubernetes/kubernetes/pull/27129)。

**限制对 Kubernetes 节点的直接访问**

你应当限制对 Kubernetes 节点的 SSH 访问，降低未授权访问宿主机资源的风险。相反，你应当要求用户使用 `kubectl exec`，它提供对容器环境的直接访问，而不具备访问宿主机的能力。

你可以使用 Kubernetes 的[授权插件](https://kubernetes.io/docs/reference/access-authn-authz/authorization/)进一步控制用户对资源的访问。它允许针对特定 namespace、容器和操作定义细粒度的访问控制规则。

**在资源之间创建管理边界**

限制用户权限的作用范围，可以降低误操作或恶意行为的影响。Kubernetes 的 namespace 让你可以把创建的资源划分到逻辑命名的组里，一个 namespace 里创建的资源可以对其他 namespace 隐藏。默认情况下，用户在 Kubernetes 集群中创建的每个资源都运行在一个名为 default 的默认 namespace 中。你可以创建额外的 namespace，并把资源与用户挂到上面。你可以用 Kubernetes 的授权插件制定策略，把对 namespace 资源的访问在不同用户之间隔离开。

例如：下面的策略将允许 alice 读取 fronto 这个 namespace 中的 pod。

```json
{
  "apiVersion": "abac.authorization.kubernetes.io/v1beta1",
  "kind": "Policy",
  "spec": {
    "user": "alice",
    "namespace": "fronto",
    "resource": "pods",
    "readonly": true
  }
}
```

**定义资源配额**

放任容器无边界地使用资源，会让系统面临 DoS 或「吵闹邻居」场景的风险。为了预防并最小化这些风险，你应当定义资源配额。默认情况下，Kubernetes 集群中的所有资源在创建时都不限制 CPU 和内存的 requests/limits。你可以创建附加到 namespace 的资源配额策略，来限制一个 pod 允许消耗的 CPU 与内存。

下面是一个 namespace 资源配额定义的示例，它把这个 namespace 中的 pod 数量限制为 4 个，把它们的 CPU 请求限制在 1 到 2 之间，内存请求限制在 1GB 到 2GB 之间。

compute-resources.yaml：

```yaml
apiVersion: v1
kind: ResourceQuota
metadata:
  name: compute-resources
spec:
  hard:
    pods: "4"
    requests.cpu: "1"
    requests.memory: 1Gi
    limits.cpu: "2"
    limits.memory: 2Gi
```

把资源配额指派给 namespace：

```bash
kubectl create -f ./compute-resources.yaml --namespace=myspace
```

**实施网络分段**

在同一个 Kubernetes 集群上运行不同应用，会带来一个应用被攻破后攻击邻近应用的风险。网络分段对于确保容器只能与它应该通信的对象通信很重要。

Kubernetes 部署中的挑战之一，是在 pod、service 和容器之间创建网络分段。这一挑战源于容器网络身份（IP）的「动态」特性，也源于容器既能在同一节点内通信、也能跨节点通信这一事实。

Google Cloud Platform 的用户可以受益于自动化的防火墙规则，阻止跨集群通信。类似的实现在本地部署中可以用网络防火墙或 SDN 方案完成。Kubernetes 的 [Network SIG](https://github.com/kubernetes/community/wiki/SIG-Network) 正在这一领域工作，它将大幅改进 pod 到 pod 的通信策略。新的网络策略 API 应当满足围绕 pod 创建防火墙规则的需求，限制容器化应用可以拥有的网络访问。

下面是一个网络策略示例，它控制「backend」pod 的网络，只允许来自「frontend」pod 的入向访问：

```json
POST /apis/net.alpha.kubernetes.io/v1alpha1/namespaces/tenant-a/networkpolicys
{
  "kind": "NetworkPolicy",
  "metadata": {
    "name": "pol1"
  },
  "spec": {
    "allowIncoming": {
      "from": [{
        "pods": { "segment": "frontend" }
      }],
      "toPorts": [{
        "port": 80,
        "protocol": "TCP"
      }]
    },
    "podSelector": {
      "segment": "backend"
    }
  }
}
```

在[这里](https://kubernetes.io/blog/2016/04/Kubernetes-Network-Policy-APIs)可以读到更多关于网络策略的内容。

下图把文中六组控制按容器生命周期的三个阶段归位，可以看出「构建期」的拦截成本最低、效果最好，而「运行期」的控制最容易被人为绕过，因此需要多层叠加：

![同一条流水线上的三道闸门：build 阶段靠扫描把带漏洞的依赖挡在镜像之外，ship 阶段靠私有 registry 收窄镜像来源，run 阶段才用 Namespace、Quota、NetworkPolicy 与 securityContext 兜住运行时边界；任何一道缺失，后面的控制都要替它承担风险。](/images/posts/kubernetes/104-security-best-practices-kubernetes-deployment/01-lifecycle.svg)

**为 Pod 和容器应用 Security Context**

在设计容器和 pod 时，务必为你的 pod、容器和卷配置 security context。security context 是部署 yaml 中定义的一个属性，它控制将指派给 pod/容器/卷的安全参数。其中一些重要参数是：

| Security Context 设置 | 说明 |
| --- | --- |
| SecurityContext->runAsNonRoot | 表示容器应以非 root 用户运行 |
| SecurityContext->Capabilities | 控制指派给容器的 Linux capabilities |
| SecurityContext->readOnlyRootFilesystem | 控制容器是否可以写入根文件系统 |
| PodSecurityContext->runAsNonRoot | 阻止 pod 中以 root 用户运行容器 |

下面是一个带 security context 参数的 pod 定义示例：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: hello-world
spec:
  containers:
  # specification of the pod’s containers
  # ...
  securityContext:
    readOnlyRootFilesystem: true
    runAsNonRoot: true
```

参考[这里](https://kubernetes.io/docs/api-reference/v1/definitions/#_v1_podsecuritycontext)。

如果你正在运行带提权（`--privileged`）的容器，应当考虑使用 `DenyEscalatingExec` 准入控制。这个控制会拒绝针对那些以提权方式运行、从而能够访问宿主机的 pod 执行 exec 和 attach 命令，包括以 privileged 运行、能访问宿主机 IPC namespace、能访问宿主机 PID namespace 的 pod。关于准入控制的更多细节，见 Kubernetes [文档](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/)。

> 💡 **译注**：为什么 `DenyEscalatingExec` 值得单独拎出来说？`--privileged` 的容器共享宿主机的内核能力与设备，`kubectl exec` 进去就等价于拿到一个近乎 root 的宿主机 shell。也就是说，前面辛苦收敛的「禁止 SSH 到节点」被一条 exec 就绕过了。所以这个准入控制的意义不是限制权限，而是**保证权限收敛的边界不被自己人开的例外绕过**——它针对的恰恰是运维人员为了排障而临时提权的习惯。

**记录一切日志**

Kubernetes 提供基于集群的日志能力，可以把容器活动记录到集中的日志枢纽。集群创建后，每个容器的标准输出与标准错误输出可以由运行在每个节点上的 Fluentd agent 采集，送入 Google Stackdriver Logging 或 Elasticsearch，再用 Kibana 查看。

**小结**

Kubernetes 提供了许多选项来构建一个安全的部署。不存在放之四海皆准的解决方案，因此需要对这些选项有一定程度的熟悉，也需要理解它们如何增强应用的安全性。

我们建议实施本文强调的这些最佳实践，并利用 Kubernetes 灵活的配置能力把安全流程纳入持续集成流水线，让整个流程自动化、把安全「无缝烘焙」进去。

- [下载](http://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- 这篇文章的价值在于「控制点清单」而不是配置：六组措施分别对应镜像内容、镜像来源、节点入口、授权边界、资源边界、网络边界，缺任何一项，其它项的效果都会被打折。
- 最容易踩的坑是把安全扫描做成一次性动作。作者反复强调「不能是一次性流程」，因为新 CVE 每天都在公布；扫描必须挂在 CI 上并能让流水线失败，否则它只是报表。
- 「不要在运行中的容器里打补丁」这条建议的代价常被低估：直接 `apt-update` 虽然当下修复了漏洞，但容器与镜像的对应关系断掉后，重建出来的容器会把漏洞带回来，形成「修了又出现」的循环。
- 配额与网络策略解决的是不同的失败模式：配额防的是自己人写错（吵闹邻居、无界资源），网络策略防的是别人打进来之后的横向移动；两者不能互相替代。
- 命名空间不等于安全边界。原文明确说 namespace 内的资源「可以对其他 namespace 隐藏」，但隐藏不等于不可达——所以它同时要求配合授权插件与网络分段。
- 文中 `net.alpha.kubernetes.io/v1alpha1`、`abac.authorization.kubernetes.io/v1beta1`、`DenyEscalatingExec` 都是已经退场的 API；照抄配置到今天的集群上不会生效，应改用 `networking.k8s.io/v1`、RBAC 与 PodSecurity。
