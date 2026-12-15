# 追查 ClickHouse 里那 32 ms 的尾部延迟

> 原文标题：Chasing that 32 ms tail latency in ClickHouse
> 原文链接：https://clickhouse.com/blog/chasing-32ms-tail-latency-clickhouse
> 发布日期：2026-10-16

---

## 核心要点

- 现象：客户环境往返时延约 32 ms，连接空闲 2 秒后的下一个简单 `SELECT` 却要 **~64 ms**（2× RTT），多出来的正是等待 `EndOfStream` 的那一趟往返。
- 根因是三个因素叠加：`TCP_NODELAY` 让每个小 `write()` 各自成段、空闲后 Linux 把 `cwnd` 重置回 `initcwnd`（客户环境为 8 MSS）、结果包与元数据包加起来超过这个窗口，于是内核必须停下等 ACK。
- 修复在应用层完成（[PR #111034](https://github.com/ClickHouse/ClickHouse/pull/111034)）：把查询末尾的 `ProfileEvents`/`Logs` 等元数据包合并成一次 socket write，服务端发出的 TCP 包数量**从 50 个降到 25 个**。
- 效果：同样环境下 `tail` 从 **~32 ms 降到 ~1 ms**，`eos` 从 65 ms 降到 35 ms，不再需要额外往返。
- `Progress` 这类对时延敏感的包不能盲目合并，否则客户端看到的进度会滞后；这决定了批处理的边界。
- 排查方法论本身可复用：用 `netns` + `tc netem` 复现 WAN 时延、把 `initcwnd` 设成 8，再用 `tshark` 只统计 `PSH` 包，就能把「可疑的时延」变成可测量的包序列。

## 导读

这是一篇难得的「往下挖一层」的故障分析：症状只是简单查询慢了一倍，最后却落在 Linux TCP 栈的拥塞窗口重置和 ClickHouse Native 协议的收尾包序列上。作者先把 Native 协议的 SELECT 生命周期和 TCP 慢启动讲清楚，再用 network namespace 与 `tc` 把客户的 32 ms 网络条件在单机上复现，让「多一趟往返」变成可重复观察的现象，最后用一个只有几行的服务端补丁把尾部延迟抹平。读完你会知道：为什么 `TCP_NODELAY` 不是无脑开、为什么空闲连接的第一次查询特别容易踩坑，以及遇到类似问题时该抓什么包、把什么指标单独拆出来看。

---

**TL;DR**：在 ClickHouse Native 协议里，客户端必须等到一个 `EndOfStream` 包才算一次查询结束。在结果 `Data` 包与 `EndOfStream` 之间，ClickHouse 还会发送若干元数据包（`Logs`、`Progress`、`ProfileEvents`）。当这些未批处理的包遇上 `TCP_NODELAY` 以及空闲后被重置的 TCP 拥塞窗口（`cwnd`）时，它们会超出窗口容量，迫使多出一次往返。我们用 Linux network namespace 确定性地复现了这个问题，并在应用层把这些元数据包合并成批，从而降低了尾部延迟。

## 问题 {#the_problem}

我们的一位客户观察到，客户端与服务器之间的简单 `SELECT` 查询多出了大约 32 ms 的延迟。

在这位客户的环境里，客户端与服务器相距约 32 ms（出方向）。当一条连接空闲 2 秒及以上时，紧接着的那次查询端到端要花约 64 ms：是往返时延（RTT）的 2 倍，而不是预期的约 32 ms（1× RTT）。

我们得弄清楚到底是什么造成了这次额外往返。

这次排查带来了一些关于 Linux TCP 栈和 ClickHouse Native 协议的有趣经验。

## ClickHouse Native 协议入门 {#clickhouse_native_protocol_101}

ClickHouse 服务器支持多种协议。HTTP 与 Native TCP 是与 ClickHouse 服务器通信的两种主要方式。客户的问题涉及 Native TCP 协议，所以这是我们的重点。要理解客户的问题，有必要先了解一点 ClickHouse Native 协议的运作方式。

ClickHouse Native 协议是构建在 TCP 传输协议之上的有状态协议。客户端与服务器在不同阶段（Handshake、INSERT 或 SELECT）交换不同的协议消息。[TCP native 协议的官方规范](https://clickhouse.com/docs/reference/interfaces/specs/NativeProtocol)详细描述了它的工作方式。

下面是 SELECT 查询在协议层如何工作的简化版本。

1. 客户端发送 `Query`（包含 SQL、设置、标志等）。
2. 服务器流式发送包含实际结果行的 `Data` 包。
3. 服务器还会发送中间元数据包（`ProfileEvents`、`Progress`、`Logs`）。
4. 服务器发送 `EndOfStream`（EOS），标记该次查询完成。

（原文此处嵌有一段演示视频：[点击观看](https://clickhouse.com/uploads/taillatency_oct2026_video1_native_query_phase_static_flow_3d7dc1687c.mp4)）

对客户端来说，这意味着它必须一直从连接读取，直到收到该次查询对应的 `EndOfStream` 包，这次查询才算结束。

## TCP 拥塞窗口入门 {#tcp_congestion_window_101}

TCP 是[众所周知的传输层协议](https://datatracker.ietf.org/doc/html/rfc9293)，它的工作原理不在本文范围内。这里我们只聚焦 TCP 协议的两个特性，理解客户问题恰好需要它们。

1. 拥塞窗口
2. `TCP_NODELAY`（Nagle 算法）

### 拥塞窗口

拥塞窗口（不同于接收窗口）既不在客户端配置，也不在服务器端配置。它是一个通常从小值开始（基于 Linux 里的初始拥塞窗口值 `initcwnd`）的数值，只要客户端与服务器之间的网络不出现拥塞问题，它就会持续增大（例如，服务器可以在等待客户端 ACK 之前发出那么多 TCP 包）。这通常被称为 [TCP 慢启动](https://en.wikipedia.org/wiki/TCP_congestion_control#Slow_start)。

基本上，TCP 用这个拥塞窗口（`cwnd`）限制在途未确认数据的总量。

`initcwnd` 的值通常是 10 MSS（最大报文段长度），但有时不同。在客户的环境里它是 8 MSS。

关于拥塞窗口，一个关键之处在于它会持续增长；而如果连接空闲一段时间（例如客户环境里的 2 秒），Linux TCP 栈会把当前拥塞窗口大小重置回 `initcwnd` 值。这段空闲时间称为重传超时（RTO），它基于网络 RTT 动态计算，在 Linux TCP 栈里有下界（200 毫秒）与上界（120 秒）。

（原文此处嵌有一段演示视频：[点击观看](https://clickhouse.com/uploads/taillatency_oct2026_video2_tcp_congestion_window_50039583bc.mp4)）

### TCP_NODELAY（Nagle 算法）

考虑到它的年代，TCP 的默认行为之一是先攒着 socket 写入再一起刷到网络，以减少网络开销。这通常称为 [Nagle 算法](https://en.wikipedia.org/wiki/Nagle%27s_algorithm)，它发生在 Linux 的 TCP 栈内部，应用几乎无法控制。

现代低延迟系统（例如 ClickHouse）通过设置 `TCP_NODELAY=1` 禁用它，指示内核立即发送 socket 写入。

（原文此处嵌有一段演示视频：[点击观看](https://clickhouse.com/uploads/taillatency_oct2026_video3_tcp_nodelay_comparison_4565317d79.mp4)）

这里的问题在于：一旦开启 `TCP_NODELAY`，而应用又为那些元数据包（`ProfileEvents`、`Log`、`Progress`）发起了多次 socket 写入，那么每一次写入都会在网络上变成一个独立的 TCP 报文段。

如果服务器发起的小写入数量超过了缩小后的 `cwnd` 能容纳的量，内核就必须停下来等客户端 ACK，才能继续发送剩余的包，从而多付一次往返的代价。

（原文此处嵌有一段演示视频：[点击观看](https://clickhouse.com/uploads/taillatency_oct2026_video4_tcp_nodelay_window_example_cc37733e24.mp4)）

## 精确复现客户的问题 {#reproducing_the_exact_customer_problem}

复现客户问题需要在客户端与服务器之间模拟同样的网络 RTT（约 32 ms），才能让问题显现出来。为简单起见，我们在客户端与服务器之间的一条 TCP 连接上，通过 Native 协议运行全部查询（每次查询前空闲 2 秒）。

这里涉及两部分：

1. 一个 [Go 程序](https://gist.github.com/kavirajk/62dfcc661ba004cb09f5f59ea5d52750)，用于运行真实查询，以观察客户遇到的问题（多出约 32 ms 尾部延迟）
2. 一个运行在 network namespace 内、并施加了客户网络条件的 ClickHouse 服务器（模拟约 32 ms 网络出方向延迟）

### 网络设置

我们本可以用 Docker 或 Podman 创建 network namespace。但我们刻意用 `netns` 手工搭建，以便让网络模拟更容易理解。

然后我们用 `tc`（traffic control）在客户端与服务器之间模拟 32 ms 的 WAN 时延。同时把初始 TCP 拥塞窗口配置为 8 MSS（`initcwnd 8`）。

1. 准备一个 ClickHouse 二进制（< 26.9，我们用这个版本来复现问题）

```bash
mkdir -p ~/chbin && cd ~/chbin
wget https://builds.clickhouse.com/26.8/amd64/clickhouse && chmod +x ./clickhouse
```

2. 创建一个网络来模拟客户的基础设施（客户端与服务器相距约 32 ms）。

```bash
# Create a dedicated network namespace for ClickHouse
sudo ip netns add chsrv

# Create a virtual ethernet pair
sudo ip link add veth-host type veth peer name veth-ch
sudo ip link set veth-ch netns chsrv

# Assign IP addresses
sudo ip addr add 10.99.0.1/24 dev veth-host
sudo ip link set veth-host up
sudo ip netns exec chsrv ip addr add 10.99.0.2/24 dev veth-ch
sudo ip netns exec chsrv ip link set veth-ch up
sudo ip netns exec chsrv ip link set lo up

# Add a 32ms egress delay and set initial cwnd to 8
sudo ip netns exec chsrv tc qdisc add dev veth-ch root netem delay 32ms
sudo ip netns exec chsrv ip route change 10.99.0.0/24 dev veth-ch \
    proto kernel scope link src 10.99.0.2 initcwnd 8
```

3. 验证模拟网络（你应该看到约 32 ms）

```bash
ping -c 5 10.99.0.2
```

```shell
PING 10.99.0.2 (10.99.0.2) 56(84) bytes of data.
64 bytes from 10.99.0.2: icmp_seq=1 ttl=64 time=32.0 ms
64 bytes from 10.99.0.2: icmp_seq=2 ttl=64 time=32.1 ms
64 bytes from 10.99.0.2: icmp_seq=3 ttl=64 time=32.0 ms
64 bytes from 10.99.0.2: icmp_seq=4 ttl=64 time=32.0 ms
64 bytes from 10.99.0.2: icmp_seq=5 ttl=64 time=32.1 ms
```

### 客户端程序

这个 [Go 程序](https://gist.github.com/kavirajk/62dfcc661ba004cb09f5f59ea5d52750)在一条已建立的连接上运行简单查询，每次查询之间空闲 2 秒。我们还会把整体查询延迟与尾部延迟（最后一个 `Data` 包到 `EndOfStream` 包之间的时间）分开统计，以便更清楚地观察尾部延迟（补丁前后都看）。

这个 Go 程序在一条复用的连接上运行 N 次相同的 `SELECT max(id)` 查询，并把每次查询的延迟拆成：

1. `first_row`（查询结果本身）与
2. `tail`（首行 → 流结束）。

**`tail` 是这里的关键：健康时约 0 ms；卡住时恰好是 1× RTT。**

（感谢我们 DataPlane 团队的 Adam Peavey 提供了 harness 脚本，他最先把这个停顿定位到查询结束时的包序列以及被调小的 `initcwnd`。）

### 运行测试

1. 在模拟网络中运行服务器

```bash
mkdir -p /tmp/chdata
cd ~/chbin
sudo ip netns exec chsrv sudo -u "$USER" \
    ./clickhouse server -- --listen_host=0.0.0.0 --path=/tmp/chdata/
```

2. 为实验创建表和行

```bash
cd ~/chbin
./clickhouse client --host 10.99.0.2 -q \
  "CREATE TABLE IF NOT EXISTS benchmark_test (id UInt64) ENGINE=MergeTree ORDER BY id"
./clickhouse client --host 10.99.0.2 -q \
  "INSERT INTO benchmark_test SELECT number FROM numbers(939)"
```

3. 运行 [Go 程序](https://gist.github.com/kavirajk/62dfcc661ba004cb09f5f59ea5d52750)，观察问题

```bash
go run issue.go
```

你应该看到类似下面的结果：

```shell
addr=10.99.0.2:9000  sleep=2s  profile_events=true
query: SELECT max(id) FROM benchmark_test

query  1: first_row=  33.17ms  eos=  65.31ms  tail=  32.13ms  (rows=1)
query  2: first_row=  33.65ms  eos=  65.19ms  tail=  31.54ms  (rows=1)
query  3: first_row=  33.44ms  eos=  65.02ms  tail=  31.57ms  (rows=1)
query  4: first_row=  33.30ms  eos=  65.10ms  tail=  31.80ms  (rows=1)
query  5: first_row=  33.19ms  eos=  65.11ms  tail=  31.92ms  (rows=1)
```

**观察**：第一行约 33 ms 到达（1× RTT），但连接又停住了 **约 32 ms（尾部延迟）**，等待 `EndOfStream` 那一串包。

## 根因 {#root_cause}

多出来的这一趟 RTT（约 32 ms）来自这样一个事实：空闲 2 秒后拥塞窗口被重置（从较大的值回落到 `initcwnd`，在客户环境里是 8），服务器无法在一趟往返里发完剩下的所有包（`Data` 加上那些元数据包）。

服务器发出 8 个 TCP 报文段后用尽了 `cwnd` 空间，只能暂停，等客户端确认第一批，于是多付了 32 ms 的完整往返。

## 补丁与结果 {#patch_and_the_results}

有一些变通方法可以降低这个问题发生的概率：

1. 在[服务器端](https://clickhouse.com/docs/reference/settings/session-settings/send#send_profile_events)禁用 `ProfileEvents`（`ProfileEvents` 包是网络上产生大量 TCP 包的原因之一）
2. 在服务器节点上，禁用「空闲后把连接拥塞窗口（`cwnd`）重置为初始值（`initcwnd`）」这一行为（`tcp_slow_start_after_idle=0`）（客户环境是 GKE；这也是 [Google Cloud 推荐的高性能 TCP 设置](https://docs.cloud.google.com/compute/docs/networking/tcp-optimization-for-network-performance-in-gcp-and-hybrid#disable-slow-start)）
3. 在服务器节点上增大 `initcwnd`（默认是 10，客户环境是 8）
4. 改进 ClickHouse Native 协议，用应用层批处理产生更少的 TCP 包
5. 用 `TCP_CORK` 替代 `TCP_NODELAY`

遗憾的是，这个客户对变通方法 (1)、(2)、(3) 几乎没有控制权，所以唯一可行的选项是 (4) 和 (5)。选项 5（`TCP_CORK`）[听起来挺有意思](https://catonmat.net/tcp-cork)，但它有几个缺点：

- 内核 TCP 栈仍然完全控制着如何填充这些 TCP 报文段
- 它只适用于 Linux 内核

选项 (4) 无论如何听起来都是服务端的一个不错的改进。于是我们决定让 ClickHouse Native 协议在查询结束时用应用层批处理产生更少的 TCP 包。

[补丁很简单](https://github.com/ClickHouse/ClickHouse/pull/111034)：我们在应用层把这些元数据包聚合成一次 socket write（因此潜在产生更少的 TCP 包），这样即便拥塞窗口被重置，也能用最少的往返次数把它们送出去。

有一个限制：我们不能盲目合并所有元数据包，因为像 `Progress` 这样的包对时间敏感，必须立即送达客户端（想象一下客户端想看到查询的真实进度，而服务端批处理把它延后了，等于传达了错误的进度状态）。

（原文此处嵌有一段演示视频：[点击观看](https://clickhouse.com/uploads/taillatency_oct2026_video5_native_metadata_batching_b3c73969fb.mp4)）

我们可以通过查看抓到的 TCP 包来验证批处理是否生效：同一查询下服务器产生的 TCP 包总数几乎减半。这消除了我们最初观察到的约 32 ms 额外尾延迟。

{{< figure src="/images/posts/clickhouse/blog-0160-chasing-32ms-tail-latency-clickhouse/01-flow.svg" caption="修复前后的收尾包序列：开启 TCP_NODELAY 且 cwnd 被重置到 8 MSS 时，元数据包各自成段、超窗口后必须等 ACK，于是多出一趟 RTT；应用层合并成一次 write 后同样内容只占更少的报文段，EndOfStream 无需额外往返。" >}}

### 验证

假设 ClickHouse 服务器跑在 9000 端口。

#### 补丁之前

如果你在运行同一个 Go 脚本的同时用 `tshark` 抓 TCP PUSH 包（`PSH`，即真正承载应用数据的那些包）：

```bash
tshark -i veth-host -f 'tcp port 9000 and greater 60 and tcp[tcpflags] & tcp-push != 0' -w capture.pcap
```

```shell
Capturing on 'veth-host'
50
```

甚至在打开抓包文件之前就能看到，它一共抓到了 50 个从服务器到客户端的此类 TCP 包。

同时注意其中大量微小的 TCP 报文段：

```bash
tshark -r capture.pcap -Y 'tcp.flags.push == 1 && tcp.len > 0' -T fields -e tcp.len |
 sort -n | uniq -c | awk 'BEGIN {print "COUNT\tTCP_PACKET_SIZE_BYTES"} {print $1 "\t" $2}'
```

```shell
COUNT	TCP_PACKET_SIZE_BYTES
7	1
5	8
6	9
4	10
5	12
5	28
6	36
1	62
5	164
1	475
1	2261
2	2328
1	2357
1	2896
```

#### 补丁之后

同一个 Go 脚本，在打了补丁、带批处理的服务端上抓包：

```bash
tshark -i veth-host -f 'tcp port 9000 and greater 60 and tcp[tcpflags] & tcp-push != 0' -w patched-capture.pcap
```

```shell
Capturing on 'veth-host'
25
```

可以清楚地看到传输的 TCP 包数量是之前的一半。

查看抓到的包会发现，`PSH` 包比之前那些大量的小包「填充」得满多了。

```bash
tshark -r patched-capture.pcap -Y 'tcp.flags.push == 1 && tcp.len > 0' -T fields -e tcp.len | sort -n | uniq -c | awk 'BEGIN {print "COUNT\tTCP_PACKET_SIZE_BYTES"} {print $1 "\t" $2}'
```

```shell
COUNT	TCP_PACKET_SIZE_BYTES
3	1
1	36
1	62
5	164
2	2363
2	2417
1	2516
```

### 在同样的客户环境里验证尾延迟消失

用与[精确复现客户的问题](#reproducing_the_exact_customer_problem)完全相同的环境运行同一个脚本，可以看到约 32 ms 的尾部延迟消失了：

```shell
query  1: first_row=  34.53ms  eos=  35.65ms  tail=   1.12ms  (rows=1)
query  2: first_row=  34.79ms  eos=  35.58ms  tail=   0.79ms  (rows=1)
query  3: first_row=  35.23ms  eos=  36.12ms  tail=   0.90ms  (rows=1)
query  4: first_row=  34.72ms  eos=  35.95ms  tail=   1.23ms  (rows=1)
query  5: first_row=  34.98ms  eos=  36.26ms  tail=   1.27ms  (rows=1)
```

注意服务器把 `EndOfStream`（eos）发给客户端不再需要额外一趟往返。

> 💡 **译注**：为什么修复必须在应用层做、而不能只调内核参数？因为这三个因素是耦合的：`TCP_NODELAY` 关闭了内核攒包的能力（否则 Nagle 会替你合并），`cwnd` 重置又限制了在途字节数，而「发多少次 socket write」完全由应用决定。把 `initcwnd` 调大或关掉 `tcp_slow_start_after_idle` 只是把阈值往上推，一旦元数据包更多或 RTT 更大，问题会换个形态复现；应用层合并则是从源头减少报文段数量，与窗口大小解耦。代价是这批包必须等到查询结束才能一起发，所以对时间敏感的 `Progress` 必须排除在批处理之外——这也是为什么批处理只能用于「查询收尾」这一段。

## 总结 {#summary}

高尾部延迟不一定由慢数据库引擎或长查询造成；有时罪魁祸首藏在应用层 flush 与内核 TCP 行为的交互里。

- **空闲的 TCP 连接会被重置**：经过一段 RTO 空闲期后，Linux TCP 栈会把 `cwnd` 缩回 `initcwnd`，限制了单个往返里能装下多少未确认包。
- **`TCP_NODELAY` 有代价**：禁用 Nagle 算法让单次写入很快，但发起多次小的 `write()` 调用会产生数量出乎意料的 TCP 报文段，很快就能把很小的拥塞窗口耗尽。
- **在应用层做批处理**：把元数据包（`ProfileEvents`、`Logs`、`Progress`）在 flush 之前聚合成一次缓冲区写入，能大幅减少 TCP 报文段数量，让尾部延迟即使在空闲、高 RTT 的连接上也保持可预期。

**致谢：**

感谢我们 DataPlane 团队的 Adam Peavey 完成了 TCP 诊断、搭建复现 harness，并提出把查询结束时的消息合并成一次写入；也感谢客户内部团队协助排查、帮助缩小问题范围。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-2721-get-started-today-sign-up&utm_blogctaid=2721)
