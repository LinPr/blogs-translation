# Ambient mesh：无 sidecar 的 Istio 能让应用更快吗？

> 原文标题：Ambient mesh: can sidecar-less Istio make your application faster?
> 原文链接：https://www.cncf.io/blog/2024/08/23/ambient-mesh-can-sidecar-less-istio-make-your-application-faster/
> 发布日期：2024-08-23
> 原文作者：Lin Sun

---

## 核心要点

- 在 Istio v1.22.3 的 Bookinfo 上实测：把应用接入 ambient mesh 后平均时延与 P90 的变化在 **0–5%** 以内，Bookinfo 的 `details` 服务甚至快了 **6–11%**（同时获得 mTLS 与 L4 可观测性）。
- 「mesh 反而更快」的根因不是 ztunnel 的连接池，而是 **系统调用合并**：原本两次 `write`（header + body）被合并为一次网络写，对端只读一次，fortio 侧系统调用总数减少 **60%**，峰值 CPU 降低约 **25%**。
- 反证实验：加 `Connection: close` 强制关闭连接复用后，ambient 比无 mesh 慢 8%（平均），说明连接池不是原因。
- 交叉验证：v1.23 给 `details` 打开 `TCP_NODELAY`、给 `productpage` 打开 keep-alive 后，无 mesh 的旧数据大幅改善，两者差距缩到噪声级别，但 **P99 上无 mesh 始终慢 8% 以上**。
- 新 Bookinfo 在 4000 RPS / 400 连接下无错，ambient 仅比无 mesh 慢 **3–4%**；旧 Bookinfo 在 1200 RPS 就出现少量错误，新版本响应时间提升 **5–10 倍**。

## 导读

「服务网格会加时延」几乎是共识，但这篇由 Solo.io 的 Lin Sun 做的独立复现给出了一个反直觉的结果：某些工作负载接入 ambient mesh 后反而更快。她没有停在「跑分好看」，而是用三轮假设—实验把原因逼了出来——不是连接池，不是环境噪声，而是 ztunnel 把应用层的多次写操作合并成一次网络写，省掉的系统调用超过了 mTLS 与额外跳数的开销。文章也诚实记录了假设被推翻的过程，以及新老 Bookinfo 版本之间的性能落差有多大。读完你会知道该在什么条件下期待「加 mesh 不加时延」，以及什么时候别期待。

---

Ambient 模式是 Istio 在 2022 年引入的无 sidecar 数据面。今年 5 月 ambient 模式达到 [Beta](https://istio.io/latest/blog/2024/ambient-reaches-beta/) 状态后，我开始看到大量用户在试水、跑负载测试，想搞清楚把应用接入网格之后性能会受什么影响。

受 [Quentin Joly 的博客](https://a-cup-of.coffee/blog/istio/#with-istio-ambient)启发——他记录了 Istio ambient 模式惊人的性能——加上社区里其他用户类似的反馈（有时应用在 ambient 模式下还稍微快一点），我决定自己验证这些结果。

## 测试环境

我用的是一个 3 worker 节点的 Kubernetes 集群，每个节点 256GB 内存、32 核 CPU。

Istio 提供了几个工具让基准测试容易复现。首先，我们用一个叫 [fortio](https://github.com/fortio/fortio) 的负载测试工具，它以指定的每秒请求数（RPS）施压，记录执行时间的直方图并计算百分位——比如 P99，表示 99% 的请求响应时间都小于该数值。

我们还提供了一个示例应用 [Bookinfo](https://istio.io/latest/docs/examples/bookinfo/)，其中包含用 Python、Java、Node.js 和 Ruby 编写的微服务。

Bookinfo 的每个 deployment 有 2 个副本，均匀分布到 3 个 worker 节点上。借助[Pod 反亲和规则](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/#affinity-and-anti-affinity)，我确保 fortio 与 [details](https://github.com/istio/istio/tree/master/samples/bookinfo/src/details) 服务落在不同节点上。

## 初始测试结果

我用 Istio v1.22.3 发行版安装了 Bookinfo 应用。用 fortio 分别向单个 Bookinfo 服务（例如 details）或整个 Bookinfo 应用施压，我注意到把一切接入 ambient mesh 之后**时延几乎没有受到影响**。大多数情况下，平均值或 P90 的增幅都在 0–5% 区间内。我还一致地观察到，ambient 模式下的 details 服务略微更快，和 Quentin 在他博客里报告的一样。

### 对 details 服务做负载测试

我做了和 Quentin 一样的测试：通过 10 个连接向 details 服务发送 100 RPS，收集无 mesh 与 ambient 两种场景的结果。

无 mesh：100 RPS 打到 details 服务

*（原文此处为 fortio 结果截图：无 mesh。）*

Ambient：100 RPS 打到 details 服务

*（原文此处为 fortio 结果截图：ambient 模式。）*

和 Quentin 一样，我必须跑多次测试才能确认 ambient 模式比无 mesh 略微更快——这太难以置信了！就 Bookinfo 的 details 服务而言，加上 ambient 模式让时延平均改善了 6–11%——同时还附带了 mTLS 和 L4 可观测性！

| **Fortio → details** | **Average** | **P50** | **P75** | **P90** | **P99** | **差异** |
| --- | --- | --- | --- | --- | --- | --- |
| **无 mesh，第 1 轮** | 0.89ms | 0.64ms | 0.74ms | 0.85ms | 2.67ms | **平均慢 11%，P90 慢 5%** |
| **Ambient，第 1 轮** | 0.80ms | 0.6ms | 0.71ms | 0.81ms | 1.4ms |  |
| **无 mesh，第 2 轮** | 0.86ms | 0.65ms | 0.75ms | 0.86ms | 1.71ms | **平均慢 6%，P90 慢 4%** |
| **Ambient，第 2 轮** | 0.81ms | 0.61ms | 0.72ms | 0.83ms | 1.56ms |  |
| **无 mesh，第 3 轮** | 0.90ms | 0.65ms | 0.76ms | 0.88ms | 1.92ms | **平均慢 10%，P90 慢 5%** |
| **Ambient，第 3 轮** | 0.82ms | 0.63ms | 0.72ms | 0.84ms | 1.5ms |  |

表 1：Fortio → details 服务，100 RPS，10 个连接

## 为什么应用在 ambient mesh 里有时会更快？

我们一直被教导说服务网格会增加时延。Quentin 的结果——我在这里复现了——展示了一种工作负载在穿过服务网格时反而*更快*的情形。到底发生了什么？

### 第一个理论

当你的应用处于 ambient mesh 中时，负载请求先经过一个轻量的本地节点代理，叫做 [ztunnel](https://istio.io/latest/docs/ambient/overview/#ztunnel)，然后到目的端的 ztunnel，再往后到服务本身。

{{< figure src="/images/posts/cncf/902-ambient-mesh-can-sidecar-less-istio-make-your-application-faster/01-ambient-path.svg"
    caption="ambient 模式的请求路径：客户端与服务端节点各有一个 ztunnel，两者之间用 HTTP CONNECT 建隧道，应用本身仍是明文 HTTP。" >}}

details 服务用的是 HTTP/1.1 和 Ruby 的 WEBrick 库，而我们在较老或配置不佳的 HTTP 库里见过糟糕的连接管理与 keep-alive 行为。我的第一个假设是：当客户端和服务端在不同节点上时，如果应用没有使用高效的 HTTP/2 连接，经过客户端与服务端两侧的 ztunnel 代理反而可能更快。ztunnel 使用连接池和 [HTTP Connect](https://en.wikipedia.org/wiki/HTTP_tunnel) 在节点之间建立安全隧道，从而在负载下利用并行和 HTTP/2 的流多路复用。

不过这个理论有一些站不住的地方。为什么我只在 details 服务上一致地观察到这个现象，而其他 Bookinfo 服务都没有？

进一步研究后我发现，我们的 fortio 负载工具[默认启用了连接 keep-alive](https://github.com/fortio/fortio/blob/8a7d9112667e637139c788b68cb063f456d20cb4/bincommon/commonflags.go#L55)。从 fortio 到 details 服务的 10 个连接，加上 details 服务（用 WEBrick Ruby 库）遵循连接 keep-alive 设置，意味着不加 ambient 时连接本来就能被有效复用。

### 用 connection close 做负载测试

接下来，我尝试在同样的负载测试中设置 `Connection: close` 头。这会强制禁用任何 HTTP 连接池，是验证该假设的好方法。

```
curl -v -d '{"metadata": {"url":"http://details:9080/details/0", "c":"10", "qps": "100", "n": "2000", "async":"on", "save":"on"}}' "localhost:8081/fortio/rest/run?jsonPath=.metadata" -H "Connection: close"
```

无 mesh：Fortio → details 服务，100 RPS，10 个连接，带 connection close

*（原文此处为 fortio 结果截图：无 mesh。）*

Ambient：Fortio → details 服务，100 RPS，10 个连接，带 connection close

*（原文此处为 fortio 结果截图：ambient 模式。）*

| **Fortio → details** | **Average** | **P50** | **P75** | **P90** | **P99** | **差异** |
| --- | --- | --- | --- | --- | --- | --- |
| **无 mesh** | 1.90ms | 1.72ms | 2.28ms | 2.77ms | 3.98ms |  |
| **Ambient** | 2.06ms | 2.15ms | 2.65ms | 2.94ms | 4ms | **平均慢 8%，P90 慢 6%** |

表 2：Fortio → details 服务，100 RPS，10 个连接，带 connection close

与表 1 的结果相比，表 2 的响应时间高得多，这在预期之内——每次响应之后连接立即关闭。考虑到 ambient 那一轮在 connection close 下 P50、P75、P90 和 P99 全都更慢，可以安全地排除第一个理论里「ztunnel 的连接池让请求更快」这一解释。

### 第二个理论

我注意到在新发布的 Istio v1.23 中，John Howard 为 Bookinfo 应用的 details 与 productpage 服务提交了一个[与性能相关的 PR](https://github.com/istio/istio/pull/51428/files)。对 details 服务，该 PR 为 details 的 WEBrick 服务器启用了 [TCP\_NODELAY](https://brooker.co.za/blog/2024/05/09/nagle.html) 标志，从而减少 details 服务响应时间里不必要的延迟（最多可达 [40ms](https://vorner.github.io/2020/11/06/40-ms-bug.html)）。对 productpage 服务，该 PR 在入站请求上启用了 keep-alive，复用已有的入站连接，从而提高性能。

用包含该修复的、刚更新的 details deployment，我重复了同样的测试：通过 10 个连接向 details 服务发送 100 RPS。无 mesh 与 ambient 的结果非常接近，所以我把每种场景都跑了三遍以确保结果一致。下面是每种场景第一轮的截图：

无 mesh：Fortio → 新的 details 服务，100 RPS，10 个连接

*（原文此处为 fortio 结果截图：无 mesh。）*

我为每种场景的三轮结果做了一张表：

| 轮次 | **Fortio → details** | **Average** | **P50** | **P75** | **P90** | **P99** | **差异** |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **1** | **无 mesh** | 0.76ms | 0.58ms | 0.69ms | 0.81ms | 1.56ms | **平均与 P90 慢 5%，P99 慢 25%** |
|  | **Ambient** | 0.72ms | 0.57ms | 0.66ms | 0.76ms | 1.24ms |  |
| **2** | **无 mesh** | 0.72ms | 0.59ms | 0.7ms | 0.82ms | 1.6ms | **P90 慢 3%，P99 慢 18%** |
|  | **Ambient** | 0.76ms | 0.59ms | 0.69ms | 0.8ms | 1.37ms | **平均慢 5%** |
| **3** | **无 mesh** | 0.77ms | 0.58ms | 0.7ms | 0.8ms | 1.49ms | **平均慢 1%，P99 慢 8%** |
|  | **Ambient** | 0.76ms | 0.59ms | 0.69ms | 0.81ms | 1.38ms | **P90 慢 1%** |

表 3：Fortio → 新的 details 服务，100 RPS，10 个连接

与表 1 早先的结果相比，表 3 中无 mesh 的数字改善了不少（相对幅度比 ambient 那组更大），现在已经接近 ambient 的数字。ztunnel [默认启用了 TCP\_NODELAY](https://github.com/istio/ztunnel/pulls?q=is%3Apr+is%3Aclosed+TCP_NODELAY)，这正是表 1 里那种负载下「ambient 比无 mesh 更快」的部分来源——因为老的 details 服务没有启用 TCP\_NODELAY。当新的 details 服务也启用了 TCP\_NODELAY，ambient 的响应时间同样略有改善。

表 3 还显示，对启用了 TCP\_NODELAY 的新 details 服务做这类负载测试时，无 mesh 与 ambient 在平均值、P50、P75、P90 上差别不大。这些轮次之间的差异很可能是噪声，例外是 P99：无 mesh 一致地慢 8% 或更多。

### 第三个理论

继续看表 3 的结果：既然多出了到 ztunnel pod 的跳数，而 ambient 又提供了 mTLS 与 fortio 到 details 之间的 L4 可观测性这类显著收益，为什么无 mesh 与 ambient 的时延会相近？就 P99 而言，为什么 ambient 模式下的 details 服务会一致地更快？

ztunnel 提供了很好的读写缓冲管理以及 HTTP/2 多路复用，这可能有效削弱、有时甚至完全抵消掉经客户端与服务端 ztunnel pod 额外跳数带来的开销。我决定用 [strace](https://strace.io/) 在这两个服务上测量系统调用：登上它们的 Kubernetes worker 节点，用 strace attach 到对应 pid，并过滤掉无关的 trace：

```
strace -fp {pid} -e trace=write,writev,read,recvfrom,sendto,readv
```

details 服务的 strace 输出在无 mesh 与 ambient 两种情况下是相似的：

```
…
read(9, "GET /details/0 HTTP/1.1\r\nHost: d"..., 8192) = 118
write(9, "HTTP/1.1 200 OK\r\nContent-Type: a"..., 180) = 180
write(9, "{\"id\":0,\"author\":\"William Shakes"..., 178) = 178
write(2, "192.168.239.19 - - [13/Aug/2024:"..., 80) = 80
…
```

输出 1：无 mesh 或 ambient —— 把 strace attach 到 details 服务的 PID

fortio 服务在无 mesh 与 ambient 下的 strace 输出则不同。在无 mesh 的情况下，我们看到 fortio 执行了两次 read，一次读 HTTP 头，一次读 body。

```
…
read(13, "HTTP/1.1 200 OK\r\nContent-Type: a"..., 4096) = 180
read(13, "{\"id\":0,\"author\":\"William Shakes"..., 4096) = 178
…
write(19, "GET /details/0 HTTP/1.1\r\nHost: d"..., 118) = 118
…
```

输出 2：无 mesh —— 把 strace attach 到 fortio 的 PID

在 ambient 的情况下，我们一致地只看到一次 read，头和 body 一起读到。

```
…
read(19, "HTTP/1.1 200 OK\r\nContent-Type: a"..., 4096) = 358
…
write(19, "GET /details/0 HTTP/1.1\r\nHost: d"..., 118) = 118
…
```

输出 3：Ambient mesh —— 把 strace attach 到 fortio 的 PID

为什么会这样？write 调用没有变化是合理的，因为它们完全取决于应用行为，而这里应用行为没有改变。ambient 把应用层的多次写合并起来，转换成一次网络写，于是对端也就只有一次 read。

下图示意这个合并过程：

{{< figure src="/images/posts/cncf/902-ambient-mesh-can-sidecar-less-istio-make-your-application-faster/02-syscall-coalesce.svg"
    caption="同样两次应用层 write，无 mesh 时对端要两次 read；经 ztunnel 合并成一次网络写后，对端只需一次 read，fortio 侧系统调用总数减少约 60%。" >}}

在上面的测试场景中，我观察到启用 ambient 后 fortio 服务的总系统调用数减少了 60%。这***非常***可观，也解释了大部分的时延改善，以及 ambient 下 fortio pod 峰值时刻约 25% 的 CPU 下降。系统调用的减少足以超过 mTLS 与 ztunnel 其他特性带来的成本。我预计这种模式在企业里相当常见——有些 HTTP 库和应用在缓冲与 flush 上做得很好，有些则不是。这往往与应用的年龄以及它所依赖的 SDK 有关。

> 💡 **译注**：为什么「少几次系统调用」能抵掉一整套 mTLS 的开销？关键在于系统调用是内核/用户态切换，单次成本固定（微秒级），而 mTLS 的加解密在现代 CPU 上有 AES-NI 之类的硬件加速，单条小报文的开销相对可控。这个 details 服务的响应体只有 178 字节，一次请求的时延里「上下文切换 + 调度」占的比例远大于「加密」；所以当 ztunnel 把两次小 write 合成一次，省下的切换开销就超过了新增一跳代理的成本。反过来推：响应体越大、或者应用本身已经做了良好的批量缓冲，这个收益就越小——这也正是后文整个 Bookinfo 应用只有 0–3% 差异的原因。

无 mesh 与 ambient 对比：Fortio → details 服务，100 QPS，10 个连接

*（原文此处为 fortio 结果截图。）*

## 那整个 Bookinfo 应用呢？

用刚更新的 details 与 productpage deployment，我从通过 100 个连接向 Bookinfo 应用发送 1000 RPS 开始，无 mesh 与 ambient 都取得了很好的结果。

无 mesh：Fortio → 新的 Bookinfo 应用，1000 RPS，100 个连接。

*（原文此处为 fortio 结果截图：无 mesh。）*

Ambient：Fortio → 新的 Bookinfo 应用，1000 RPS，100 个连接

*（原文此处为 fortio 结果截图：ambient 模式。）*

| **Fortio → Bookinfo** | **Average** | **P50** | **P75** | **P90** | **P99** | **平均值差异** |
| --- | --- | --- | --- | --- | --- | --- |
| **无 mesh** | 1.39ms | 1.32ms | 1.42ms | 1.67ms | 2.19ms |  |
| **Ambient** | 1.40ms | 1.34ms | 1.48ms | 1.68ms | 2.94ms | **平均与 P90 慢不到 1%** |

*表 4：Fortio → 新的 Bookinfo 应用，1000 RPS，100 个连接。*

作为对照，我也对 v1.22.3 里附带的旧 Bookinfo 示例跑了同样的测试。可以看到新 Bookinfo 在响应时间上带来了 **5–10 倍**的提升——无论无 mesh 还是 ambient！

| **Fortio → Bookinfo** | **Average** | **P50** | **P75** | **P90** | **P99** | **平均值差异** |
| --- | --- | --- | --- | --- | --- | --- |
| **无 mesh** | 6.35ms | 4.68ms | 7.44ms | 11.4ms | 36.63ms |  |
| **Ambient** | 6.74ms | 4.9ms | 7.79ms | 12.12ms | 41.14ms | **慢 6%** |

表 5：Fortio → 旧的 Bookinfo 应用，1000 RPS，100 个连接

再用新的 Bookinfo deployment 把负载加到 4000 RPS、400 个连接：

无 mesh：Fortio → 新的 Bookinfo 应用，4000 RPS，400 个连接

*（原文此处为 fortio 结果截图：无 mesh。）*

Ambient：Fortio → 新的 Bookinfo 应用，4000 RPS，400 个连接

*（原文此处为 fortio 结果截图：ambient 模式。）*

响应时间依然很好，远优于旧 Bookinfo 应用在仅 1000 RPS、100 连接下的表现（表 5）：

| **Fortio → Bookinfo** | **Average** | **P50** | **P75** | **P90** | **P99** | **平均值差异** |
| --- | --- | --- | --- | --- | --- | --- |
| **无 mesh** | 1.54ms | 1.33ms | 1.54ms | 2.25ms | 3.98ms |  |
| **Ambient** | 1.58ms | 1.37ms | 1.57ms | 2.33ms | 4.9ms | **平均慢 3%，P90 慢 4%** |

表 6：Fortio → 新的 Bookinfo 应用，4000 RPS，400 个连接

看到 Bookinfo 在 4000 RPS 下无任何错误、而 ambient 模式在拥有 mTLS 传输加密与 L4 可观测性全部收益的情况下只比无 mesh 慢 3–4%，这真的很不错。我记得旧版 Bookinfo 最高只能跑到 1200 RPS，而且已经产生了小比例的错误。现在我可以把负载加到 4000 RPS 甚至更高而不出错。

## 收尾

L4 上的 ambient 模式对用户应用时延只带来非常微小的影响——偶尔甚至是一种自动的*改善*！再加上「给命名空间打标签就能把应用纳入 ambient、无需重启任何工作负载」这种简洁的用户体验，它给用户带来的愉悦体验，正是我们最初把它命名为 ambient 时所设想的。

我要感谢所有 Istio maintainer，他们构建了这样一个令人愉快的项目；也要感谢 CNCF 为 Istio 项目提供了[基础设施实验室](https://www.cncf.io/community-infrastructure-lab/)的访问权限，让我得以完成这些测试。我还要感谢 Quentin Joly 以及许多给我「ambient 有时比无 mesh 略快」反馈的用户——正是这些反馈促使我跑了上面的基准测试，亲自体验负载下的改善或微小时延影响。

---

## 总结

- **结论**：ambient 模式在 L4 上的时延代价极小（0–5%），某些小报文、短连接特征明显的工作负载甚至更快；这不是异常，而是系统调用合并的红利。
- **机制**：ztunnel 把应用层多次 `write` 合并成一次网络写，对端只需一次 `read`，fortio 侧系统调用总数降 60%、峰值 CPU 降约 25%，这部分收益超过 mTLS 与额外跳数的成本。
- **排除的干扰项**：连接池（`Connection: close` 实验推翻）、`TCP_NODELAY`（新 details 打开后差距缩到噪声）、环境噪声（每场景跑三轮）。
- **仍有稳定的差异**：P99 上无 mesh 一致地慢 8% 以上，说明长尾受这些机制影响最大；平均值层面基本可以认为等价。
- **容易被忽视的变量**：Bookinfo 版本本身带来 5–10 倍响应时间差异，讨论「网格开销」之前先确认应用示例与 HTTP 库是否已经过时。
- **适用边界**：结论基于 3 节点集群、Bookinfo 这一组服务与 fortio 压测；替换应用、库版本或报文大小，收益比例会变。

一句话概括：ambient mesh 不是「免费」，但对报文小、HTTP 库老的系统，它省下的系统调用经常比它加上的加密与跳数更值钱。
