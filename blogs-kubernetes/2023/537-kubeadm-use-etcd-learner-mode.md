# kubeadm：使用 etcd learner 模式安全地加入控制平面节点

> 原文标题：kubeadm: Use etcd Learner to Join a Control Plane Node Safely
> 原文链接：https://kubernetes.io/blog/2023/09/25/kubeadm-use-etcd-learner-mode/
> 发布日期：2023-09-25
> 原文作者：Paco Xu (DaoCloud)

---

## 核心要点

- kubeadm 在 v1.27 引入特性门 `EtcdLearnerMode`（Alpha），加入新的控制平面节点时先把 etcd 成员建为 learner，等数据完全对齐后才提升为投票成员。
- learner 不参与投票、不计入 quorum，因此新成员追数据的过程不会把现有集群的多数门槛抬高，也就不会导致集群短暂不可用或触发 leader 选举。
- 用法只是在 `ClusterConfiguration` 里打开 `featureGates.EtcdLearnerMode: true`，`kubeadm join` 命令本身不变。
- 加入前必须先确认现有控制平面与所有 etcd 成员健康，并用 `etcdctl member list` 验证；建议 etcd 成员数保持奇数。
- 该特性预期在 Kubernetes v1.29 转为 Beta；etcd 侧还有 [issue #15107](https://github.com/etcd-io/etcd/issues/15107) 在推进 learner 自动提升。

## 导读

扩容控制平面听着是件平淡的事，但它有个容易被忽略的副作用：把一个还没追上数据的 etcd 成员直接算进投票人数，等于瞬间抬高了 quorum 门槛，现网读写可能在几十秒里全部超时，严重时还会触发 leader 选举。etcd 3.4 起提供的 learner 模式正是为此设计的——它是个「只收不发」的成员。kubeadm 在 v1.27 把这个能力接进了 join 流程。这篇文章说明 learner 为什么能降低风险、怎么在 `ClusterConfiguration` 里打开开关、加入前后该用哪些命令确认集群健康，以及当前的限制（Alpha、需要手动或等待提升）。读完你会知道该不该现在就在生产集群上打开这个门。

---

[`kubeadm`](https://kubernetes.io/docs/reference/setup-tools/kubeadm/) 工具现在支持 etcd learner 模式，
借助 etcd 3.4 版本引入的 [learner 模式](https://etcd.io/docs/v3.4/learning/design-learner/#appendix-learner-implementation-in-v34)
特性，你可以增强 Kubernetes 集群的韧性与稳定性。
本指南将带你走通在 kubeadm 中使用 etcd learner 模式的过程。默认情况下，kubeadm 会在每个控制平面节点上运行一个本地 etcd 实例。

在 v1.27 中，kubeadm 引入了新的特性门 `EtcdLearnerMode`。开启该特性门后，加入新的控制平面节点时，新的 etcd 成员会先以 learner 身份创建，只有在 etcd 数据完全对齐之后才会被提升为投票成员。

下图是开启该特性门之后的加入过程：

![join 命令没有变化，变的是 etcd 侧的成员状态：先以 learner 身份出现（多一条非 voting 的 member 记录），追平 leader 日志后才提升。中间任何一步失败，移除这条 learner 记录即可，不需要回滚已有集群。](/images/posts/kubernetes/537-kubeadm-use-etcd-learner-mode/01-join-two-phase.svg)

## 使用 etcd learner 模式有什么好处？

etcd learner 模式提供了若干有说服力的理由，值得在 Kubernetes 集群中采纳：

1. **更强的韧性**：etcd learner 节点是非投票成员，它在完全投入工作之前会先追平 leader 的日志。这防止了新集群成员破坏 quorum 或引发 leader 选举，使集群在成员变更期间更具韧性。
2. **减少集群不可用时间**：添加新成员的传统做法常常导致一段集群不可用期，在基础设施较慢或配置有误时尤其如此。etcd learner 模式把这类中断降到最低。
3. **简化维护**：learner 节点提供了一种更安全、可回退的方式来添加或替换集群成员。这降低了因配置错误或成员添加过程中的失误而导致集群意外中断的风险。
4. **更好的网络容忍度**：在网络分区的场景下，learner 模式允许更从容的处理。取决于新成员落在分区的哪一侧，它可以无缝地融入现有集群而不造成中断。

总结一下，etcd learner 模式提升了 Kubernetes 集群在成员添加与变更期间的可靠性和可管理性，对集群运维者来说是一个有价值的能力。

为什么会差这么多？根子在于 quorum 的算术：

![3 成员集群的多数门槛是 2。直接把第 4 个成员算进投票，门槛立刻变成 3，而新成员此时正忙于同步快照、跟不上心跳——这几十秒里集群就可能失去多数派。learner 不计入这个分母，所以同步过程对现网是透明的。](/images/posts/kubernetes/537-kubeadm-use-etcd-learner-mode/02-quorum-compare.svg)

## 节点如何加入使用新模式的集群

### 创建一个由 learner 模式 etcd 支撑的 Kubernetes 集群

关于用 kubeadm 创建高可用集群的通用说明，可以参考
[Creating Highly Available Clusters with kubeadm](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/high-availability/)。

要用 kubeadm 创建一个由 learner 模式 etcd 支撑的 Kubernetes 集群，按以下步骤操作：

```
# kubeadm init --feature-gates=EtcdLearnerMode=true ...
kubeadm init --config=kubeadm-config.yaml
```

kubeadm 配置文件如下所示：

```
apiVersion: kubeadm.k8s.io/v1beta3
kind: ClusterConfiguration
featureGates:
  EtcdLearnerMode: true
```

kubeadm 工具会部署一个单节点的 Kubernetes 集群，其中 etcd 被设置为使用 learner 模式。

### 把节点加入 Kubernetes 集群

在把一个控制平面节点加入新的 Kubernetes 集群之前，确保现有的控制平面节点和所有 etcd 成员都是健康的。

用 `etcdctl` 检查集群健康。如果 `etcdctl` 不可用，你可以在容器镜像里运行这个工具。
你应当直接用容器运行时来做这件事，使用诸如 `crictl run` 之类的工具，而不是通过 Kubernetes

下面是一个客户端命令的示例，它使用安全通信来检查 etcd 集群的集群健康状态：

```
ETCDCTL_API=3 etcdctl --endpoints 127.0.0.1:2379 \
  --cert=/etc/kubernetes/pki/etcd/server.crt \
  --key=/etc/kubernetes/pki/etcd/server.key \
  --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  member list
...
dc543c4d307fadb9, started, node1, https://10.6.177.40:2380, https://10.6.177.40:2379, false
```

要检查 Kubernetes 控制平面是否健康，运行 `kubectl get node -l node-role.kubernetes.io/control-plane=` 并确认节点处于 Ready 状态。

#### 注意：

建议 etcd 集群中的成员数为奇数。

在把工作节点加入新的 Kubernetes 集群之前，确保控制平面节点是健康的。

> 💡 **译注**：`member list` 输出最后那个 `false` 就是该成员的 `isLearner` 字段。刚 join 上来时它会显示 `true`，追平数据、被提升之后才变回 `false`。这也是排障时最快的判断依据——如果新节点 join 卡住不动，先看这个字段：`true` 说明还在同步，`false` 但它没 Ready 则说明问题在别处（证书、网络、kubelet）。另外「建议奇数个成员」不是审美偏好：etcd 用多数派投票，偶数个成员只增加了故障容忍的分子却不降低门槛，4 个成员和 3 个成员能容忍的故障数完全一样，却多了一份需要同步的数据。

## 下一步

- 特性门 `EtcdLearnerMode` 在 v1.27 中是 Alpha，我们预期它会在 Kubernetes 的下一个次版本（v1.29）晋升为 Beta。
- etcd 有一个未关闭的 issue，可能让这个过程更自动化：
  [支持自动把 learner 成员提升为投票成员](https://github.com/etcd-io/etcd/issues/15107)。
- 进一步了解 kubeadm 的[配置格式](https://kubernetes.io/docs/reference/config-api/kubeadm-config.v1beta3/)。

## 反馈

这篇指南对你有帮助吗？如果你有任何反馈或遇到任何问题，请告诉我们。
我们始终欢迎你的反馈！参加每两周一次的 [SIG Cluster Lifecycle 会议](https://docs.google.com/document/d/1Gmc7LyCIL_148a9Tft7pdhdee0NBHdOfHS1SAF0duI4/edit)
或每周的 [kubeadm office hours](https://docs.google.com/document/d/130_kiXjG7graFNSnIAgtMS1G8zPDwpkshgfRYS0nggo/edit)。
或者通过 [Slack](https://slack.k8s.io/)（频道 **#kubeadm**）或
[SIG 的邮件列表](https://groups.google.com/g/kubernetes-sig-cluster-lifecycle)联系我们。

---

## 总结

- **learner 解决的是「加入瞬间」而非「长期运行」的问题。** 一旦成员被提升为投票成员，它就与普通成员无异，后续的故障容忍度照常计算。
- **它是可回退的操作。** 提升之前移除一条 learner 记录不会影响 quorum，这比「加错了再移除一个投票成员」的风险低一个量级；这也是文章把「简化维护」列为独立好处的理由。
- **前置检查不能省。** 作者特意要求先确认现有控制平面与所有 etcd 成员健康——learner 降低的是「加节点」本身的风险，救不了本来就带病的集群。
- **当前版本要接受 Alpha 的现实。** v1.27 是 Alpha，晋升 Beta 的计划在 v1.29；而 etcd 上游关于「自动把 learner 提升为投票成员」的 [issue #15107](https://github.com/etcd-io/etcd/issues/15107) 仍未关闭，说明提升动作目前是由 kubeadm 这条链路驱动的，而不是 etcd 自己会做。升级版本或中断 join 时，记得回头用 `member list` 确认没有留下尚未提升的 learner。
- **集群规模小的场景收益更明显。** 3 成员集群加入第 4 个成员时，quorum 从 2 跳到 3 的相对影响最大；成员数越多，这个百分比冲击越小，learner 的价值也随之下降。
