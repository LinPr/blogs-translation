# Kubernetes v1.37：etcd RangeStream 降低大集合读取的内存占用

> 原文标题：Kubernetes v1.37: etcd RangeStream Cuts Memory Use on Large List Reads
> 原文链接：https://kubernetes.io/blog/2026/09/01/kubernetes-v1-37-etcd-range-stream/
> 发布日期：2026-09-01
> 原文作者：Jeffrey Ying（Google）

---

## 核心要点

- etcd RangeStream 在 v1.37 进入 **beta**，配合 etcd v3.7，可降低 API server 与 etcd 读取大集合时的内存占用，并让峰值使用量变得可预测。
- 问题的根因是**按 key 数量分页**：分页大小与对象大小无关，一页大对象仍然可能极大；unary `Range` 还要在 etcd 侧把整页组装完才发送，解码期间同一份数据在两侧同时驻留内存。
- `RangeStream` 用同样的 `RangeRequest` 返回同样的结果集，但按返回值**自适应切 chunk**，边流边释放，让内存上界从「key 数量」变成「字节数」。
- 启用条件：kube-apiserver 上的 `EtcdRangeStream` 特性门控（v1.37 默认开启）+ etcd v3.7 及以上；启动时探测 etcd 能力，运行期收到 `Unimplemented` 也会自动回退到分页 `Range`。
- 验证方式是看 etcd 指标：`etcd_request_duration_seconds_count{operation="listStream"}` 非零即表示正在走 RangeStream；一直为 0 说明还在用分页路径，多半是 etcd 版本不够。

## 导读

apiserver 重启或 watch cache 重新初始化时，需要从 etcd 把整个资源集合读一遍。读大型资源（比如 Pod）时，这个动作经常是内存尖峰甚至 OOM 的来源——不是因为数据总量特别大，而是因为「一页」由 key 数量决定，一页里全是胖对象时会瞬间撑爆两边内存。etcd v3.7 新增的 `RangeStream` RPC 把这次读取改成流式，v1.37 的 apiserver 在特性门控打开时全面改用它。这篇文章解释分页为什么不够、流式怎么改、如何确认它在生效。

---

我很高兴地宣布，etcd RangeStream 在 Kubernetes v1.37 中晋级为 beta。配合 etcd v3.7，它降低了 API server 与 etcd 读取大型集合时所需的内存，并让峰值用量变得更加可预测。

## 大读取的代价

API server 会用内存中的 watch cache 来服务大部分 list 与 watch 请求。而填充这个缓存，需要在启动时以及每一次重新初始化时，从 etcd 读取某个资源的完整状态。对于对象很多、或者单个对象很大的资源（例如 Pod），这次读取的代价很高。

API server 已经对这些读取做了分页：一次向 etcd 请求固定数量的 key，而不是整个集合一次性取回。但以 key 数量为界的分页对**对象大小**毫无感知，所以一页大对象仍然可能非常大。这让内存用量难以预测，而对象大小与并发读取的糟糕组合足以触发 OOM。etcd 的 unary `Range` 会先把每一页完整组装好再发送，而 API server 在解码期间一直持有它，于是同一份 payload 同时驻留在两端的内存中。这份成本大部分落在 etcd 上，而流式带来的改善也恰好在 etcd 一侧最大。

## 用 RangeStream 做流式读取

etcd v3.7 为这种读取增加了一个流式版本：`RangeStream` RPC。它接收与 `Range` 相同的 `RangeRequest`，返回相同的结果集，但 etcd 不再预先构建整个响应，而是把它拆成多个 chunk 流式发送。chunk 大小会根据返回的值自适应调整，因此一个大对象的集合会按**字节数**而不是 key 数量来约束，并且内存随着流的推进被释放，而不是一直持有到整页组装完成。

当该特性启用时，API server 在所有「从 etcd 读取整个集合」的地方都会改用 `RangeStream`。这包括 watch cache 初始化，以及 list 请求无法从缓存服务、只能直接读 etcd 的回退路径。两种情况下，API server 都是收到一个 chunk 就解码一个，并在拉取下一个之前释放掉，因此任何一侧都不会持有整个集合。

下图对比了两种读取方式在峰值内存上的差别：

{{< figure src="/images/posts/kubernetes/758-kubernetes-v1-37-etcd-range-stream/01-paged-vs-stream.svg" caption="分页 Range 与 RangeStream 的对比：前者按 key 数量切页、整页组装后才发送，两侧同时驻留同一份数据；后者按字节切 chunk、边生成边发送、收到即解码并释放，峰值内存有上界。" >}}

> 💡 **译注**：注意这里改的是「上界由什么决定」，不是「数据总量」。RangeStream 并不会让读一个 10 GB 的集合只占 10 MB 内存——集合最终还是要进 watch cache。它改变的是**瞬时**峰值：分页路径下峰值约等于「一页的字节数 × 两侧」，而一页的字节数可能因为对象大小失控；流式路径下峰值收敛到「一个 chunk 的字节数 + 解码缓冲」，这个量级由 chunk 的自适应大小控制。所以它解决的是 OOM 风险与可预测性，而不是缓存本身的容量问题。

## 前置条件

- Kubernetes v1.37 或更高版本
- etcd v3.7 或更高版本

当 kube-apiserver 上的 `EtcdRangeStream` 特性门控开启（该门控为 beta，在 v1.37 中默认开启）且 etcd 为 v3.7 及以上时，就会使用 RangeStream。API server 会在启动时解析 etcd 是否支持，并且如果调用返回 `Unimplemented` 也会在运行期回退，因此一个搭配旧版 etcd 的 API server 会自动继续使用分页 `Range` 路径。要关掉它，禁用该门控即可：

```
--feature-gates=EtcdRangeStream=false
```

## 确认 RangeStream 正在生效

API server 会在其 etcd 指标中把流式读取记在独立的操作标签下。这里计数非零就说明 `RangeStream` 正在被使用：

```
etcd_request_duration_seconds_count{operation="listStream"}
```

如果它一直是 0，说明 API server 仍在走分页 `Range` 路径，最可能的原因是 etcd 版本低于 v3.7。

## 延伸阅读

- [KEP-5966: etcd RangeStream](https://github.com/kubernetes/enhancements/issues/5966)
- [etcd API 指南中的 RangeStream](https://etcd.io/docs/v3.7/learning/api/)
- [Announcing etcd v3.7](https://etcd.io/blog/2026/announcing-etcd-3.7/)
- [SIG etcd](https://github.com/kubernetes/community/tree/master/sig-etcd)

如果有问题或反馈，欢迎加入 [Kubernetes Slack](https://slack.k8s.io/) 的 `#sig-etcd` 频道。

---

## 总结

- **问题的本质是分页维度错了**：按 key 数量分页，对「一页里全是胖对象」这种情况没有防御。对象越大、并发越高，OOM 越容易发生，而且难以事先估算。
- **流式把上界从「key 数」换成「字节数」**：chunk 大小随返回值自适应，边生成边发送，解码完立即释放，于是峰值内存有明确上界——这是「可预测」的真正含义。
- **回退是自动的**：启动时探测 etcd 能力，运行期遇到 `Unimplemented` 也会退回分页路径。所以升级 apiserver 不会因为 etcd 还是 3.6 就出问题，只是享受不到收益。
- **验证只需一条指标**：`etcd_request_duration_seconds_count{operation="listStream"}` 非零。为 0 时先查 etcd 版本，别急着怀疑门控——门控在 v1.37 是默认开启的。
- **收益主要在 etcd 侧**：原文明说这份成本大部分落在 etcd 上，流式的改善也在这里最明显。如果你的瓶颈是 etcd 的内存而不是 apiserver，这次升级值得单独排期。
- **一句话**：v1.37 之后，重启 apiserver 不再是一次赌博式的内存尖峰。
