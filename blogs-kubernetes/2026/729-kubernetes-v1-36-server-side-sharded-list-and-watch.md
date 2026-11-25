# Kubernetes v1.36：服务端分片的 List 与 Watch

> 原文标题：Kubernetes v1.36: Server-Side Sharded List and Watch
> 原文链接：https://kubernetes.io/blog/2026/05/06/kubernetes-v1-36-server-side-sharded-list-and-watch/
> 发布日期：2026-05-06
> 原文作者：Jeffrey Ying（Google）

---

## 核心要点

- v1.36 以 Alpha 引入 **server-side sharded list and watch**（KEP-5866，特性门控 `ShardedListAndWatch`），把分片过滤从客户端上移到 API server。
- 解决的是客户端分片的乘数效应：N 个副本各自接收并反序列化**全量**事件流，再丢掉不属于自己的部分——横向扩容不降低单副本成本，而是把它乘以 N。
- 实现方式是在 `ListOptions` 上新增 `shardSelector` 字段，用 `shardRange()` 表达式指定哈希区间，API server 只返回落在 `[start, end)` 内的对象。
- 哈希是 64 位 [FNV-1a](https://en.wikipedia.org/wiki/Fowler%E2%80%93Noll%E2%80%93Vo_hash_function)，结果在所有 API server 实例间一致，因此在多副本 API server 上也可安全使用；`list` 与 `watch` 都生效。
- 当前仅支持两个字段路径：`object.metadata.uid` 与 `object.metadata.namespace`；`||` 可拼接多个不连续区间。
- 客户端必须检查响应 `metadata.shardInfo`：有该字段才说明服务端真的执行了过滤；缺失意味着拿到的是全量结果，需自行做客户端侧过滤兜底。

## 导读

控制器横向扩容到一定规模后会撞墙：副本越多，每个副本从 API server 收全量事件流的代价就越高，而这份代价大部分花在反序列化马上要被丢掉的对象上。v1.36 的做法是把过滤提前到 API server：副本声明自己负责的哈希区间，服务端只推匹配的事件。文章给出了 `shardRange()` 语法、informer 的接入方式、多副本与不连续区间的切分示例，以及最容易被忽略的一点——如何通过 `shardInfo` 判断服务端到底有没有真正采纳你的选择器。

---

随着 Kubernetes 集群增长到数万个节点，watch 高基数资源（例如 Pod）的控制器会撞上一面扩展性高墙。水平扩容的控制器，其每一个副本都会从 API server 收到完整的事件流，为此付出反序列化全部内容的 CPU、内存和网络成本，最后却只是把不归自己管的对象丢掉。把控制器扩出去并不降低单副本成本；它是在**乘以**这个成本。

Kubernetes v1.36 以 Alpha 形式引入 **server-side sharded list and watch**（[KEP-5866](https://github.com/kubernetes/enhancements/issues/5866)）。开启该特性后，API server 在源头就做过滤，使每个控制器副本只收到它自己负责的那一部分资源集合。

## 客户端分片的问题

有些控制器，比如 [kube-state-metrics](https://github.com/kubernetes/kube-state-metrics)，已经支持水平分片。每个副本被分配一段 keyspace，并丢弃不属于自己的对象。这在功能上可行，但它并没有减少从 API server 流出的数据量：

- **N 个副本 × 全量事件流**：每个副本都要反序列化并处理每一个事件，然后扔掉自己不需要的。
- **网络带宽随副本数增长**，而不是随分片大小增长。
- **花在反序列化上的 CPU** 对那部分被丢弃的数据而言纯属浪费。

服务端分片的 list 与 watch 通过把过滤上移到 API server 来解决这个问题。每个副本告诉 API server 自己负责哪个哈希区间，API server 只发送匹配的事件。

{{< figure src="/images/posts/kubernetes/729-kubernetes-v1-36-server-side-sharded-list-and-watch/01-compare.svg" caption="客户端分片与服务端过滤：左侧每个副本都收全量流再丢弃，右侧 API server 按 shardSelector 在源头过滤，每个副本只拿到自己那份。" >}}

## 它是怎么工作的

该特性在 `ListOptions` 上新增了 `shardSelector` 字段。客户端用 `shardRange()` 函数指定哈希区间：

```
shardRange(object.metadata.uid, '0x0000000000000000', '0x8000000000000000')
```

API server 对指定字段计算确定性的 64 位 [FNV-1a](https://en.wikipedia.org/wiki/Fowler%E2%80%93Noll%E2%80%93Vo_hash_function) 哈希，只返回哈希落在 `[start, end)` 区间内的对象。这对 list 响应和 watch 事件流都生效。该哈希函数在所有 API server 实例上产出相同结果，所以这个特性在 API server 有多个副本时也可以安全使用。

目前支持的字段路径是 `object.metadata.uid` 和 `object.metadata.namespace`。

> 💡 **译注**：为什么必须是「确定性、与实例无关」的哈希？因为 watch 连接会被负载均衡到任意一个 API server 副本，而副本之间并不共享谁负责哪个区间的状态。只有当同一个 UID 在任何一台 API server 上都被映射到同一个区间的同一侧，客户端才会稳定地只看到自己那份数据；否则同一次 watch 换一条连接就可能收到重复或漏掉的对象。

## 在控制器里使用分片 watch

控制器通常用 informer 来 list 和 watch 资源。要分片工作负载，每个副本通过 `WithTweakListOptions` 把 `shardSelector` 注入 informer 使用的 `ListOptions`：

```go
import (
    metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
    "k8s.io/client-go/informers"
)

shardSelector := "shardRange(object.metadata.uid, '0x0000000000000000', '0x8000000000000000')"

factory := informers.NewSharedInformerFactoryWithOptions(client, resyncPeriod,
    informers.WithTweakListOptions(func(opts *metav1.ListOptions) {
        opts.ShardSelector = shardSelector
    }),
)
```

对于一个 2 副本的部署，两个选择器把哈希空间对半分：

```go
// Replica 0: lower half of the hash space
"shardRange(object.metadata.uid, '0x0000000000000000', '0x8000000000000000')"

// Replica 1: upper half of the hash space
"shardRange(object.metadata.uid, '0x8000000000000000', '0x10000000000000000')"
```

单个副本也可以用 `||` 覆盖不连续的多个区间：

```go
"shardRange(object.metadata.uid, '0x0000000000000000', '0x4000000000000000') || " +
    "shardRange(object.metadata.uid, '0x8000000000000000', '0xc000000000000000')"
```

{{< figure src="/images/posts/kubernetes/729-kubernetes-v1-36-server-side-sharded-list-and-watch/02-ranges.svg" caption="2 副本把 64 位哈希空间对半切；单副本也可用 || 组合多个不连续区间，覆盖不均匀的分片布局。" >}}

## 验证服务端是否支持

当 API server 采纳了分片选择器时，list 响应的 metadata 里会包含一个 `shardInfo` 字段，回显所应用的选择器：

```json
{
  "kind": "PodList",
  "apiVersion": "v1",
  "metadata": {
    "resourceVersion": "10245",
    "shardInfo": {
      "selector": "shardRange(object.metadata.uid, '0x0000000000000000', '0x8000000000000000')"
    }
  },
  "items": [...]
}
```

如果 `shardInfo` 缺失，说明服务端没有采纳分片选择器，客户端收到的是完整、未过滤的集合。这种情况下，客户端应当准备好处理完整结果集，例如施加客户端侧过滤来丢弃自己负责的区间之外的对象。

## 参与进来

该特性处于 Alpha，需要在 API server 上启用 `ShardedListAndWatch` 特性门控。我们正在收集控制器作者与运维大规模集群的用户的反馈。

- [KEP-5866: Server-Side Sharded List and Watch](https://github.com/kubernetes/enhancements/issues/5866)
- [API Concepts: Sharded list and watch](/docs/reference/using-api/api-concepts/#sharded-list-and-watch)
- [SIG API Machinery](https://github.com/kubernetes/community/tree/master/sig-api-machinery)

如果有问题或反馈，请加入 [Kubernetes Slack](https://slack.k8s.io/) 的 `#sig-api-machinery` 频道。

---

## 总结

- **省下的是乘数，不是常数**：客户端分片下每个副本都付全量流的代价，扩容等于把成本翻倍；服务端过滤后每副本只付自己那一份。
- **一致性靠哈希保证**：FNV-1a 与实例无关，所以 watch 连接被负载均衡到任意 API server 副本都不会看到重复或缺失的对象。
- **接入选型很轻**：informers 用户只需在 `WithTweakListOptions` 里塞一个 `ShardSelector`，不需要自建分片协调逻辑。
- **必须检查 `shardInfo`**：这是判断服务端是否真的过滤了的唯一信号；缺失时要退回客户端侧过滤，否则副本会重复处理别人的对象。
- **Alpha 阶段的边界**：只有 `object.metadata.uid` 与 `object.metadata.namespace` 两个字段路径可用，特性门控需要显式打开。
- 分片只是削掉了传输与反序列化的浪费，控制器自身的状态与写回压力仍需单独设计。
