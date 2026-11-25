# Kubernetes 外科医生手册：从 etcd 快照做精准恢复

> 原文标题：The Kubernetes Surgeon’s Handbook: Precision Recovery from etcd Snapshots
> 原文链接：https://www.cncf.io/blog/2025/05/08/the-kubernetes-surgeons-handbook-precision-recovery-from-etcd-snapshots/
> 发布日期：2025-05-08

---

## 核心要点

- 单个 ConfigMap / Secret / Deployment 被误删，不需要做全集群恢复：把快照 restore 到一个独立的本地 data-dir，起一个旁路 etcd，就能把那个对象单独捞出来。
- 全过程 5 步：`etcdctl snapshot restore` → 起本地 etcd → `etcdctl get` 取单个 key → `auger decode` 转成干净 YAML → `kubectl apply` 写回在线集群，熟练后 5 分钟量级。
- Kubernetes 对象在 etcd 里的路径是 `/registry/<资源类型>/<命名空间>/<名称>`，ConfigMap、Secret、Deployment、Pod、ServiceAccount、CRD 都遵循这一模式。
- 依赖只有四件：etcd v3.4+、`etcdctl`、`auger`、`kubectl`，另加一份 `etcdctl snapshot save` 出来的快照文件。
- 恢复前必须在 staging 演练；开了 KMS 加密的集群要先按 etcd 加密文档配好解密密钥，否则取出来的是密文。

## 导读

整集群回滚是处理 etcd 事故的默认动作，但它解决的是「集群状态整体损坏」，而现实里更常见的故障只涉及一个对象。这篇文章给出另一条路径：把快照当成一份离线的数据库副本去查，而不是当成一次灾难恢复的输入。作者把操作拆成五步命令行，附了反查 etcd key 的速查表、跨命名空间迁移和批量导出的写法，也点出了排错时最常见的四个卡点。读完你手上会有一套可以照着敲的流程，并且知道它为什么不会碰到生产集群。

---

## **TL;DR：从 etcd 精准恢复的 5 个步骤**

1. **恢复快照** 到一个本地的 etcd 数据目录。
2. **启动一个本地 etcd** 实例，加载恢复出来的数据。
3. 用 etcdctl **查询特定的 key**（例如某个 ConfigMap）。
4. 用 **auger** 解码，提取出干净的 YAML。
5. 用 **kubectl** 应用，把资源恢复进你的在线集群。

本指南带你从 etcd 快照里做外科手术式的资源恢复，而不会触发一次全集群恢复。无论你是在排查误删，还是在做取证式调试，这种轻量、点对点的方式都能把停机时间压到最低。

## **引言：🩺 Kubernetes 手术室里的急诊**

etcd 是 Kubernetes 集群跳动的心脏——一个分布式键值存储，忠实保存着系统内部每一个对象的状态。可是，当**仅仅一个**资源——比如某个 ConfigMap、Secret 或 Deployment——被删除或损坏时，会发生什么？

启动全量集群恢复，就像为了修一处纸割伤而做开胸手术。它有破坏性、有风险，而且通常并不必要。

这正是**外科手术式的精准**该上场的地方。

想象你的生产环境正在危机中：一个关键 ConfigMap 消失了，Pod 崩溃，用户盯着错误页面。全量回滚造成的伤害可能比问题本身更大。你需要的是外科医生的做法：只恢复坏掉的那部分，别的一概不动。

在这篇博客里，你将学到：

- 如何从 etcd 快照中隔离并提取特定的资源
- 如何只恢复所需内容，直接写进在线的 Kubernetes 集群
- 如何避免不必要的停机，保住集群稳定性

最适合那些看重「影响最小化恢复」的 DevOps、SRE 和 Kubernetes 管理员。

## **前置条件 🔧**

要跟着做，请确认你有：

- **etcd v3.4+** —— etcd 服务端二进制，[这里](https://github.com/etcd-io/etcd/releases/tag/v3.4.34)可下载
- **etcdctl** —— 与 etcd 交互的 CLI
- **auger** —— 把 etcd 的二进制 payload 解码成 YAML 的 CLI 工具
- **kubectl** —— 把资源应用到 Kubernetes 集群的 CLI
- **快照文件** —— 例如 `live-cluster-snapshot.db`

永远先在 staging 环境里做。从一份干净的快照开始：

```
etcdctl snapshot save live-cluster-snapshot.db
```

> 💡 **译注**：为什么敢在笔记本上起一个「生产数据的 etcd」？因为 `snapshot restore` 不是原地解压，它会重新生成 cluster ID 和 member ID，并重写每个 key 的 revision 与后端 ID。恢复出来的目录天然是一个「孤儿」集群，既不会去连原来的 peer，也不会被原集群的成员接纳。所以它只能被动读，无法对生产环境造成写入影响——这也是这套流程敢在生产快照上直接操作的前提。反过来，如果你把恢复出来的 data-dir 直接指给某个原成员启动，就会出现两个成员抢同一份历史的脑裂，那才是真正危险的操作。

## **外科恢复流程 🏥**

假设 production 命名空间里一个关键的 ConfigMap `app-config` 被误删了。下面是如何把它手术式地取回来：

### **🧬 第 1 步：准备快照**

如果快照是压缩过的，先解压：

```
gunzip live-cluster-snapshot.db.gz
```

然后恢复它：

```
etcdctl snapshot restore live-cluster-snapshot.db --data-dir=recovery-etcd
```

**🩻 第 2 步：启动一个本地 etcd 实例**

```
etcd --data-dir=recovery-etcd --listen-client-urls=http://localhost:2379
```

验证一下：

```
etcdctl --endpoints=localhost:2379 endpoint status
```

### **🔍 第 3 步：定位并提取资源**

Kubernetes 把 ConfigMap 存在类似 `/registry/configmaps/<namespace>/<name>` 的 key 下。列出 production 命名空间里的 key：

```
etcdctl --endpoints=localhost:2379 get --prefix "/registry/configmaps/production" --keys-only
```

你会看到类似这样的输出：

```
/registry/configmaps/production/app-config
```

提取并解码这个 ConfigMap：

```
etcdctl --endpoints=localhost:2379 get /registry/configmaps/production/app-config --print-value-only | auger decode > app-config.yaml
```

得到的 `app-config.yaml` 可能长这样：

```
 apiVersion: v1
  kind: ConfigMap
  metadata:
    name: app-config
    namespace: production
  data:
    api-url: "https://api.example.com"
    log-level: "debug"
```

> 💡 **译注**：这里为什么需要 auger？`--print-value-only` 打出来的并不是 YAML，而是 API server 存进 etcd 的 protobuf 编码字节流——外面还包着一层 `k8s` 前缀（`k8s\0` 之后才是 protobuf）。直接重定向到文件会得到一堆乱码，`kubectl apply` 也不认。auger 做的事就是剥掉前缀、反序列化版本化对象、再序列化回 YAML，顺带处理不同 apiVersion 的字段差异。同理，`--keys-only` 只取 key 不取值，在「我只想确认对象还在不在」的时候能省掉大量传输。

### **第 4 步：恢复进集群**

先用 dry-run 测试这次恢复：

```
kubectl apply -f app-config.yaml --dry-run=server
```

一切检查通过后再真正应用：

```
kubectl apply -f app-config.yaml
```

输出：

```
configmap/app-config created
```

**🧹 第 5 步：清理**

```
pkill etcd
rm -rf recovery-etcd app-config.yaml
```

## **etcd 路径速查表 📋**

| **资源类型** | **etcd key 模式** |
| --- | --- |
| ConfigMaps | `/registry/configmaps/<namespace>/<name>` |
| Secrets | `/registry/secrets/<namespace>/<name>` |
| Deployments | `/registry/deployments/<namespace>/<name>` |
| Pods | `/registry/pods/<namespace>/<name>` |
| ServiceAccounts | `/registry/serviceaccounts/<namespace>/<name>` |
| CRDs | `/registry/<group>/<resource>/<namespace>/<name>` |

下图是从快照到集群的完整链路：

{{< figure src="/images/posts/cncf/1208-the-kubernetes-surgeons-handbook-precision-recovery-from-etcd-snapshots/01-recovery-flow.svg"
    caption="精准恢复的五段链路：快照被恢复成独立 data-dir，由旁路 etcd 只读加载，单个 key 经 auger 解码成 YAML 后由 kubectl 写回在线集群，全程不触碰生产 etcd。" >}}

## **进阶场景 🔍**

### **💠 跨命名空间恢复**

```
cat app-config.yaml | yq eval '.metadata.namespace = "dev"' | kubectl apply -f -
```

**🔐 加密集群（KMS）**
按 [etcd 加密指南](https://etcd.io/docs/v3.4/op-guide/security/) 配置好解密密钥后，再使用 etcdctl。

**📦 批量恢复**

```
etcdctl --endpoints=localhost:2379 get --prefix "/registry/configmaps/production" --print-value-only | auger decode > all-cm.yaml
```

## **真实案例 ⏱️**

设想一下：某个开发者误执行了

```
kubectl delete configmap app-config -n production
```

或者你的 CI/CD 流水线在一次糟糕的发布里把它抹掉了。
与其回滚整个集群，或者恢复一份过期的备份，你做一次 5 分钟的精准恢复——应用在下一条 Prometheus 告警触发之前就已经重新上线。

## **排错提示 🛠️**

| **现象** | **可能的修复方式** |
| --- | --- |
| etcd 起不来 | 确认没有其他 etcd 实例在跑 |
| 连接被拒绝 | 确认 etcd 正在 `localhost:2379` 上监听 |
| YAML 应用失败 | 校验 schema 与资源引用 |
| apply 时冲突 | 试试 `kubectl replace`，或者先 delete 再 apply |

## **结语 💡**

Kubernetes 管理员常常为灾难性故障做准备，却忽略了**精准恢复**的价值。能够手术式地提取并恢复单个资源：

- 缩短停机时间
- 避免连带损伤
- 让团队对事故响应更有信心

下次灾难降临时，你不会手忙脚乱——你会开始手术。

---

## 总结

- **先判断故障范围再选工具**：集群状态整体损坏才用全量 restore；单对象丢失用「旁路 etcd + 单 key 提取」，风险与耗时都低一个量级。
- **快照是离线副本，不是灾难开关**：`snapshot restore` 会重建 cluster ID 与 member ID，恢复出来的实例只会成为孤立只读节点，因此可以在生产快照上安全操作。
- **路径模式要记牢**：`/registry/<资源>/<namespace>/<name>`，CRD 多一层 group；`--prefix` + `--keys-only` 是最快的对象存在性检查。
- **解码是必须的一步**：etcd 里的值是 protobuf 而非 YAML，跳过 auger 直接 apply 一定失败；批量导出时同样要 `--print-value-only | auger decode`。
- **两个容易踩的坑**：KMS 加密集群需先配解密密钥；恢复出来的 YAML 若沿用原 namespace 会与既有对象冲突，跨命名空间迁移用 yq 改名再 apply。
