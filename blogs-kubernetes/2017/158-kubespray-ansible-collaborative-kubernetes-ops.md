# Kubespray Ansible Playbooks 如何推动协作式的 Kubernetes 运维

> 原文标题：Kubespray Ansible Playbooks foster Collaborative Kubernetes Ops
> 原文链接：https://kubernetes.io/blog/2017/05/kubespray-ansible-collaborative-kubernetes-ops/
> 发布日期：2017-05-19
> 原文作者：Rob Hirschfeld（RackN）

---

## 核心要点

- Kubespray 用运维人员已经熟悉的 Ansible 来构建可升级的集群，同时覆盖云上与物理机两类目标——用熟悉的工具，社区才长得起来。
- 关键取舍是「不另写安装脚本」：直接与上游源码协作，代价是多花开发力气，回报是共享更大社区的改进。
- Kubespray 已能整合 Ceph 做 StatefulSet 持久化、用 Helm 简化应用上架，因此 RackN 得以完整接入 OpenStack Helm charts。
- 配合 Digital Rebar，一段 JSON 就能定义学生集群（v1.6.0 + Calico + Docker 1.12，1 个 etcd/master 节点 + 3 个 worker），一条 `--destroy` 就能回收。
- 并行部署让同一份定义可以同时在 CentOS、Red Hat、Ubuntu 上做「构建—测试—销毁」，用于自动化流水线与教学环境。
- 作者的核心论点：如果不能用一致的方式管理差异，运维必然走向碎片化。

## 导读

这篇是 RackN 的 Rob Hirschfeld 谈为什么会押注 Kubespray——一个用 Ansible 写成的 Kubernetes 部署项目。文章的论点不是「Kubespray 功能多」，而是一个组织层面的判断：运维工具的选型决定了社区能不能协作，所以应当尽量用运维人员熟悉的工具、尽量直接与上游源码合作，而不是每家自己维护一套安装脚本。为了证明这条路线可行，作者给出了一个具体的教学环境例子：用 Digital Rebar 的一段 JSON 定义集群，用 Multideploy.sh 把 provider、tenant、deployment 依次创建出来，每个学生只能看到自己的集群。读完你能理解「基础设施即代码」在 2017 年实际长什么样，也能看清共享上游脚本这件事的真实成本与收益。

---

**为什么选 Kubespray？**

让 Kubernetes 在运维上足够强健，是一个被广泛认同的优先事项，我一直在跟踪这个项目周边的各种部署尝试。[处于孵化阶段的 Kubespray 项目](https://github.com/kubernetes-incubator/kubespray)对我而言格外有意思，因为它使用广受欢迎的 Ansible 工具集，在云上与物理目标上都能构建出强健、可升级的集群。我相信，使用运维人员熟悉的工具，能让我们的社区成长起来。

我们很兴奋地看到 Kubespray 所支持平台的广度，以及它处理各种选项的能力——比如集成 Ceph 以支持 [StatefulSet](/docs/concepts/workloads/controllers/statefulset/) 的持久化，以及用 Helm 简化应用上架。这些补充让我们得以完整接入 [OpenStack Helm charts](https://github.com/att-comdev/openstack-helm)（[演示视频](https://www.youtube.com/watch?v=wZ0vMrdx4a4&list=PLXPBeIrpXjfjabMbwYyDULOX3kZmlxEXK&index=2)）。

通过与上游源码合作、而不是另造一套安装脚本，我们获得了更大社区带来的好处。这需要额外的开发投入；但我们相信，帮助分享运维实践会让整个社区更强。这也正是 [SIG-Cluster Ops](https://github.com/kubernetes/community/tree/master/sig-cluster-ops) 背后的动机。

**Kubespray 交付了可靠安装之后，我们就能把注意力放到更宏观的运维问题上。**

举例来说，我们现在可以驱动并行部署，因此能同时把 Kubespray 启用的各种选项完整跑一遍，用于开发和测试。

这对于在自动化流水线中，在 CentOS、Red Hat 和 Ubuntu 上执行「构建—测试—销毁」式的协同 Kubernetes 安装很有帮助。我们还可以用 [Digital Rebar](https://github.com/digitalrebar/digitalrebar) 的 provider、tenant 和集群定义 JSON，用一条命令搭起一整套教室环境。

**来看看这个教室环境的例子：**

首先，我们用一个 [JSON 定义学生集群](https://github.com/digitalrebar/digitalrebar/blob/master/deploy/workloads/cluster/deploy-001.json)，就像下面这段：

```json
{
  "attribs": {
    "k8s-version": "v1.6.0",
    "k8s-kube_network_plugin": "calico",
    "k8s-docker_version": "1.12"
  },
  "name": "cluster01",
  "tenant": "cluster01",
  "public_keys": {
    "cluster01": "ssh-rsa AAAAB..... user@example.com"
  },
  "provider": {
    "name": "google-provider"
  },
  "nodes": [
    {
      "roles": ["etcd", "k8s-addons", "k8s-master"],
      "count": 1
    },
    {
      "roles": ["k8s-worker"],
      "count": 3
    }
  ]
}
```

然后我们运行 [Digital Rebar workloads 里的 Multideploy.sh](https://github.com/digitalrebar/digitalrebar/blob/master/deploy/workloads/multideploy.sh) 参考脚本，它会检查这些部署文件并提取出关键信息。基本上，它把下面这些步骤自动化了：

```
rebar provider create {"name":"google-provider", [secret stuff]}
rebar tenants create {"name":"cluster01"}
rebar deployments create [contents from cluster01 file]
```

`rebar deployments create` 命令会从 provider 那里自动申请节点。由于我们使用了 tenant 并添加了 SSH 密钥，每个学生只能访问自己的集群。全部做完之后，加上 `--destroy` 标志就会把这套流程逆向执行，回收节点和 deployment，但保留 provider 和 tenant。

下图是这段 JSON 到集群的流转路径——三个 `rebar` 命令各自负责一层对象，Kubespray 负责最后一跳：

{{< figure src="/images/posts/kubernetes/158-kubespray-ansible-collaborative-kubernetes-ops/01-deploy-flow.svg" caption="从 JSON 到集群的四段职责：Multideploy.sh 把集群定义翻译成 rebar 命令，Digital Rebar 依次创建 provider / tenant / deployment 并申请节点，SSH 就绪后交给 Kubespray 的 Ansible playbook 完成安装。" >}}

> 💡 **译注**：这里为什么强调「用运维人员熟悉的工具」而不是「造一个更好的部署器」？因为 Kubernetes 集群安装本质上是把一堆机器配置到某种期望状态，而 Ansible 的幂等 playbook 模型天生适合描述这件事，运维人员已有心智模型和排障经验。换一套新 DSL 意味着所有运维要重新学习如何定位失败步骤——这就是作者说的「一致性」成本，它不在代码里，而在人的经验里。

**我们之所以投入这类运维脚本（这个例子用的是 Kubespray 与 Digital Rebar），是因为如果我们不能用一致的方式管理差异，那我们就注定要走向运维碎片化。**

我很兴奋能看到并参与到社区朝着「云上与本地都能企业级可用」的 Kubernetes 运维迈进的过程。这意味着我看到一些合理的模式正在浮现：可分享、可复用的自动化。如果你正在部署 Kubernetes——哪怕只是实验规模——我都强烈建议你关注（更好的话，参与进）这些工作。成为社区的一部分需要更多前期投入，但随着你从共享经验与共同改进中获益，回报会以红利的形式返还。

**在大规模部署时，你如何搭建一套既能重复、又能跨平台，同时不牺牲规模与安全的系统？**

以 Kubespray 和 Digital Rebar 作为可重复的基础，扩展会变得快得多、也容易得多。更好的是，直接使用上游可以让改进迅速回流到上游。这意味着我们离「以 [SRE 思维](https://rackn.com/sre) 建设一个专注 Kubernetes 运维侧的社区」更近了一步。

如果这些内容让你感兴趣，欢迎来 [Cluster Ops SIG](https://github.com/kubernetes/community/tree/master/sig-cluster-ops)、[Kubespray](https://github.com/kubernetes-incubator/kubespray) 或 [Digital Rebar](http://rebar.digital/) 社区与我们一起交流。

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 加入面向布道者的社区门户 [K8sPort](http://k8sport.org/)
- 关注 Twitter [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目

---

## 总结

- 文章的真正主张是「协作方式决定工具选型」：用 Ansible 这种运维已经在用的工具，让更多人能读懂、能改、能贡献，比多几个高级特性更重要。
- 只与上游合作、不 fork 安装脚本，是这套思路的具体落地；代价是开发更慢，收益是改进天然回流，避免 N 份脚本各自腐烂。
- Digital Rebar 那三层对象（provider / tenant / deployment）解决的是「谁能看到哪台机器」的问题，租户隔离与 SSH key 一起保证了教学场景下学生互不干扰。
- `--destroy` 保留 provider 与 tenant 而只回收节点和 deployment，这个设计是「环境可反复创建」的关键——幂等在集群工具里通常指这一步。
- 局限要看到：这套流程把「编排集群」的职责同时分给了 Digital Rebar 与 Kubespray 两层，跨层排障时需要清楚失败发生在哪一层（申请机器失败，还是 playbook 失败），这是这类组合方案最常见的运维摩擦点。
