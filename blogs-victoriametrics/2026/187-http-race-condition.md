# 那个不是 bug 的数据竞争（以及那个是的）

> 原文标题：The Data Race That Wasn't a Bug (and the One That Was)
> 原文链接：https://victoriametrics.com/blog/http-race-condition/
> 发布日期：2026-10-06

---


## 核心要点

- 这场竞争不是每次都出现：本地环境下 body 几乎瞬间就发完了，而如果连接还要复用，Go 会最多等 writeLoop 50 ms 才让我们继续
- 他一路追下去，把问题缩减成一个小程序，并作为 golang/go81445 上报给上游
- 修复（11647）做的正是 vmagent 已经在做的事：绝不让两个请求共用一个 reader
- ）来自 Go 1.27 的 net/http 源码
- logs 有 1024 条，每条内容 256 字节，所以 body 大约 300 KB

## 导读

想象这个场景：你在测应用某一部分的性能。一切顺利，数字很好看，最后一个检查项你打开了 Go 的 race detector。然后，它突然打出一条你没预料到的警告：（全文分 7 个小节展开。）

---

```
WARNING: DATA RACE
```

于是你看它。再看一遍，又一遍，然后你想：*「这是什么鬼？」* 这场竞争发生在你的代码和一个你从没启动过的 goroutine 之间，后者还在 `net/http` 深处。你完全不知道这怎么可能，也不知道为什么。该挖一挖了。

这基本就是 [Vadim Alekseev](https://x.com/vadimaleksv) 在 race detector 下跑 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 时遇到的事。他一路追下去，把问题缩减成一个小程序，并作为 [golang/go#81445](https://github.com/golang/go/issues/81445) 上报给上游。同样的行为也出现在 [vmauth](https://docs.victoriametrics.com/victoriametrics/vmauth/) 里。最后，我们故意留着了其中一个竞争，修掉了另一个。要理解为什么，得先搞清楚这场竞争到底是什么。

本文涉及的 Go 内部细节（函数名、缓冲区大小、超时）来自 Go 1.27 的 `net/http` 源码。同样的机制在很多个版本里都没变过。

## 代码与竞争

这里是[上游 issue](https://github.com/golang/go/issues/81445)里那个程序的客户端部分（完整可运行版本也在那里）。它把一批日志发给服务端，服务端返回错误就重试。为了避免每次尝试都分配新 buffer，它复用一个全局的 `bytes.Buffer`：

```
type LogEntry struct {
 Timestamp int64
 Content   string
}

var buf = bytes.NewBuffer(nil)

func insertLogs(client *http.Client, logs []LogEntry) error {
 buf.Reset()
 if err := json.MarshalWrite(buf, logs); err != nil {
  panic(err)
 }

 body := bytes.NewReader(buf.Bytes())
 resp, err := client.Post("http://example.com/insert/logs", "application/json", body)
 if err != nil {
  return err
 }
 defer resp.Body.Close()

 _, _ = io.Copy(io.Discard, resp.Body)
 if resp.StatusCode/100 != 2 {
  return fmt.Errorf("unexpected status code %d", resp.StatusCode)
 }

 return nil
}

// ...and in main, retry until it works:
for range 100 {
 err := insertLogs(client, logs)
 if err != nil {
  fmt.Println("error inserting logs:", err)
  continue
 }
 break
}
```

`logs` 有 1024 条，每条内容 256 字节，所以 body 大约 300 KB。另一边是一个小测试服务端，它总是返回 `502 Bad Gateway`，连请求 body 都不看。程序发送、拿到 `502`、再试一次。没什么异常。用 `-race` 跑，几次尝试之后：

```
error inserting logs: unexpected status code 502
error inserting logs: unexpected status code 502
...
==================
WARNING: DATA RACE
Write at 0x00c000390f60 by main goroutine:
  runtime.slicecopy()
  encoding/json/v2.makeStructArshaler.func2()
  ...
  encoding/json/v2.MarshalWrite()
  main.insertLogs()
  main.main()

Previous read at 0x00c000390f60 by goroutine 49:
  runtime.slicecopy()
  bytes.(*Reader).Read()
      bytes/reader.go:44
  io.(*LimitedReader).Read()
  ...
  io.Copy()
  net.genericReadFrom()
  net.(*TCPConn).ReadFrom()
  ...
  net/http.persistConnWriter.ReadFrom()
  bufio.(*Writer).ReadFrom()
  ...
  net/http.(*transferWriter).doBodyCopy()
  net/http.(*transferWriter).writeBody()
  net/http.(*Request).write()
  net/http.(*persistConn).writeLoop()
==================
exit status 66
```

报告描述了同一个内存地址 `0x00c000390f60` 上的两次访问：

- **写**发生在 `main` goroutine 里，在 `insertLogs` 内。是 `json.MarshalWrite` 把新一次尝试的 JSON 写进 `buf`。
- **读**发生在另一个 goroutine 里，一个我们从没启动过的 goroutine。是一个 `bytes.Reader` 在读 `buf`，调用栈来自 `net/http` 里一个叫 `writeLoop` 的函数。

所以 `net/http` 里的某个东西，在我们的代码往 buffer 里写下一次尝试的内容时，正在读这个 buffer。这很意外：我们写的时候，上一次尝试的 `client.Post` 早已返回，而且我们已经读完并关闭了它的响应。

要理解这怎么可能，得先退一步，看看 Go 的 HTTP 客户端究竟怎么发送请求。

## HTTP 客户端如何发送请求：三个 goroutine

当你调用 `client.Post` 时，感觉像是一个原子操作：发请求、拿响应。而底层至少涉及**三个 goroutine**。

对于它打开的每条 HTTP/1.1 连接，`http.Transport` 会创建一个 `persistConn`，它自带两个 goroutine：

- **`writeLoop`** 在连接上发送请求：请求行、header，然后是 body。
- **`readLoop`** 从连接上读响应并交付出去。

第三个 goroutine 是**你的**，也就是调用 `client.Post` 的那个。

所以 `writeLoop` 与 `readLoop` 早就跑起来了，每条连接一对，等着活儿。当你的 goroutine 调用 `client.Post`，它一路往下穿过 client 和 transport，最终到达 `persistConn.roundTrip`——把你的请求和那两个 goroutine 连起来的函数。它做两件事。

第一，把请求交给**两个** goroutine，各发一条 channel 消息：

```
// net/http/transport.go (simplified)

// Write the request concurrently with waiting for a response,
// in case the server decides to reply before reading our full
// request body.
pc.writech <- writeRequest{req, writeErrCh, continueCh} // writeLoop: "send this"
pc.reqch <- requestAndChan{treq: req, ch: resc, ...}    // readLoop: "wait for its answer"
```

从这里开始，`writeLoop` 在发请求、`readLoop` 在等响应，两者是同时进行的。

第二，你的 goroutine 等着看会发生什么：要么 `writeLoop` 报告请求写完了，要么 `readLoop` 送来一个响应：

```
for {
 select {
 case err := <-writeErrCh: // writeLoop finished writing the request
  ...
 case re := <-resc: // readLoop got a response
  return handleResponse(re)
 ...
 }
}
```

视觉上看是这样：

```
┌──────────────────────┐          ┌──────────────────────┐
│   你的 goroutine     │          │  net/http.Transport  │
│                      │          │                      │
│  client.Post(...) ───┼─reqch──▶ │  readLoop  ──────────┼──▶ 等响应
│                      │          │                      │
│                      │          │  writeLoop ──────────┼──▶ 发请求 + body
│  select { ... }      │          │      ▲               │
│    ▲                 │          │      │               │
│    └─── resc ◀───────┼──────────┼──────┘ 响应先回来     │
└──────────────────────┘          └──────────────────────┘
```

左边是你的 goroutine，做我们刚看到的两次 channel 发送：`writech` 告诉 `writeLoop` 发请求，`reqch` 告诉 `readLoop` 等答案。然后它停（park）在 `select` 里，等哪个箭头先回来。

右边有两条独立的路径。从 `writeLoop` 到服务端的那条 **request + body** 箭头，是请求发出去的过程：先是请求行与 header，然后是 body，一块接一块。从服务端回到 `readLoop` 的箭头，是响应进来。一条 TCP 连接同时承载两个方向的数据，而每个方向是独立的。响应不必等请求发完才能往回走。

典型情况下，`writeLoop` 发完请求行与 header，然后开始发 body。服务端收到请求行与 header，据此调用正确的 handler。handler 读取并处理 body，然后回一个响应，`readLoop` 把它捡起来，沿着 **response** 箭头交给你。

但并不总是这样。有时光靠 header 服务端就能做判断了。请求可能未授权，或者它的 `Content-Length` 声称的 body 比服务端愿意接受的大，或者服务端是个连不上后端的代理。这些情况下，服务端可以立刻回复，不必等 body。回复沿连接的另一个方向回来，`readLoop` 交给你，你的 `select` 走 `resc` 分支，`roundTrip` 返回。于是**客户端还在发 body，而服务端已经发出了回复。** 这就是本文关心的情形。

由此得到一个重要推论。响应一到，你的 `select` 就返回了，它不等 `writeLoop` 写完。所以 `client.Post` 可以返回，你的代码可以拿着响应继续往前走，**而 `writeLoop` 还在后台跑，继续发送你 body 剩下的部分**。

Go 确实在文档里写了这一点。[`http.RoundTripper`](https://pkg.go.dev/net/http#RoundTripper) 接口说：

RoundTrip must always close the body, including on errors, but depending on the implementation may do so in a separate goroutine even after RoundTrip returns. This means that callers wanting to reuse the body for subsequent requests must arrange to wait for the Close call before doing so.

而 [`Client.Do`](https://pkg.go.dev/net/http#Client.Do) 警告说「the Body may be closed asynchronously after Do returns」。

回到我们的 `DATA RACE` 报告，做读的那个 goroutine 跑的是 `writeLoop`。于是我们知道了*谁*：就是发送我们请求的那个 goroutine，而它可以在 `client.Post` 返回之后继续运行。我们还不知道的是它究竟从我们的 buffer 里读了*什么*、以及*什么时候*读。要搞清楚，得跟着字节走。

## 跟着字节走：你的 buffer、reader 与临时缓冲区

让我们跟着 JSON 从写入的那一刻，一直到离开这台机器：

```
┌─── 你的代码 ────────────────────────────────────────────┐
│                                                         │
│  var buf = bytes.NewBuffer(nil)   ← 全局，长期存活      │
│  ┌──────────────────────────────────────────────┐       │
│  │  buf 的底层数组（buf.Reset() 不清零，只是置空）│       │
│  └──────────────────────────────────────────────┘       │
│           ▲ write (json.MarshalWrite)                   │
│           │ read  (bytes.Reader)                        │
└───────────┼─────────────────────────────────────────────┘
            │
            ▼
┌─── writeLoop ───────────────────────────────────────────┐
│  io.Copy(conn, reader)                                  │
│    ├─ 从数组拷 32 KiB → scratch buffer                  │
│    ├─ scratch buffer → socket                           │
│    └─ 重复直到 EOF 或 socket 被关闭                     │
└─────────────────────────────────────────────────────────┘
            │
            ▼
        服务端（本例中只看 header 就回 502）
```

一切从 **你的代码** 那个框开始，以及 **buf 的数组**。记住 `buf` 是个全局变量：它的生命期是整个程序，所以每次调用 `insertLogs` 都用同一个 buffer、以及里面同一个数组，那个数组在两次调用之间一直留在内存里。`buf.Reset()` 不扔掉那个数组，只是把它标记为空，所以我们每重试一次 `insertLogs`，新的 JSON 就写进同一块内存。这正是复用 `buf` 的意义：重试时不再分配。我们交给 `client.Post` 的 `bytes.Reader` 也不拷贝任何东西：它直接从同一个数组读。

要发送 body，`writeLoop` 走图中第一条箭头：它从我们的 buffer 里拷 32 KiB 一块到自己的缓冲区里，再通过网络发给服务端。

然后底部那条箭头把我们带回 buf 的数组，取下一块，整个**过程重复直到 EOF 或 socket 被关闭**。

现在零件齐了，把它们拼起来。

## 拼起来：竞争是如何发生的

把全部零件放在一条时间轴上：

```
                时间轴 →

你的 goroutine │ buf.Reset() ─ encode ─ Do() ──────select 等待────► Do 返回 502
               │                                        ▲
readLoop       │ ── 等响应 ────────────── 收到 502 ◀────┘（带 Connection: close）
               │                                        │
writeLoop      │ ── 发 header ── 读数组──读数组──读数组─┼──读数组── 失败退出
               │                                        │
               │                    ┌───────────────────┴──────────────┐
buf 的数组     │ [旧 JSON ......... ]│ [新 JSON 覆盖写入 .............   ]
               │                    └──── 重叠窗口 = DATA RACE ────────┘
```

每一行是一个 goroutine，底下一行是它们共享的内存：**buf 的底层数组**。从左往右看。

首先在**你的代码**里，我们调用 `buf.Reset()` 并编码日志，把 JSON 写进数组。然后调用 `client.Do`，我们的 goroutine 开始等待。

这个调用让另外两个 goroutine 并行动起来。`writeLoop` 开始把请求发给服务端：它从数组里一次拷 32 KiB 的 body，把每块写进 socket。同时 `readLoop` 开始等服务端回答。

回答在 body 发完之前就回来了。服务端只需要我们的 header 就能判断，所以它没读 body 就回了 `502`。而且因为还有大量 body 没读，它还会加上 **Connection: close**。`readLoop` 把这个响应交给我们，**Do 返回 502**。对我们来说这次请求结束了。

但 `writeLoop` 不知道服务端已经答复过了。它**还在从我们的数组里读！**，还在发送剩下的 body。

就在此时，我们的代码重试：`buf.Reset()` 再编码一次，于是**再一次写**进入 `writeLoop` 仍在读的那个数组。这就是**重叠窗口**：一个 goroutine 往数组里写新数据，另一个还在从里面读旧数据。这就是我们的数据竞争。

最后，由于服务端要求关闭连接，`readLoop` **关掉 socket**。`writeLoop` 的下一次写失败，它关闭我们的 body，然后退出。

这场竞争不是每次都出现：本地环境下 body 几乎瞬间就发完了，而如果连接还要复用，Go 会最多等 `writeLoop` 50 ms 才让我们继续。但竞争真的发生时，实际问题是什么？

### 实际可能出什么问题

先说好消息：我们的代码写数组、`writeLoop` 只读它，所以 buffer 本身永远不会被写坏。而且在这个例子里，每次重试编码的都是同样的日志，所以 `writeLoop` 读到的字节无论如何都一样。

但做个小思维实验。假设我们把同一个 buffer 复用给**不同的**请求，比如每次都发一批新的日志。那个落单的 `writeLoop` 会把上一个请求发成什么样？

假设上一个请求是：

```
[{"Timestamp":1790000000111111111,"Content":"disk full"}]
```

而下一个请求——在 `writeLoop` 还在拷贝时被写进同一个数组——是：

```
[{"Timestamp":1790000000999999999,"Content":"disk ok!!"}]
```

如果 `writeLoop` 已经拷完了前半部分，新数据才落地，那它发出去的是旧的前半加新的后半：

```
[{"Timestamp":1790000000111119999,"Content":"disk ok!!"}]
```

这是合法 JSON，但带了一个两个请求都从未有过的 timestamp。两个 payload 形状相同，碎片拼得完美无缺。

现在想象下一个请求比上一个更短。`writeLoop` 仍以为 body 是旧的长度，所以它拷完新数据之后，继续读旧数据剩下的部分——因为 `buf.Reset()` 什么都不清：

```
previous : [{"Timestamp":1,"Content":"first"},{"Timestamp":2,"Content":"second"}]
next     : [{"Timestamp":9,"Content":"new"}]
sent     : [{"Timestamp":9,"Content":"new"}]},{"Timestamp":2,"Content":"second"}]
```

这次连合法 JSON 都不是了。

听起来吓人。但它是否要紧，取决于一个问题：**到底有谁——如果有的话——会读到这份混合拷贝？**

## vmagent：我们决定保留的那个真实竞争

vmagent 的 remote write 客户端（[#11507](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/11507)）是同一个模式，只是规模更大。一个 worker 从队列里把一块压缩后的 sample 拉进一个 byte slice，这个 slice 在每次循环中**复用**，然后用一个新的 reader 把它发出去：

```
// app/vmagent/remotewrite/client.go (simplified)
func (c *client) runWorker(readBlock func(dst []byte) ([]byte, bool)) {
 var block []byte
 for {
  block, ok = readBlock(block[:0]) // <- overwrites the previous block's bytes
  ...
  c.sendBlock(block)
 }
}

func (c *client) newRequest(url string, body []byte) (*http.Request, error) {
 reqBody := bytes.NewBuffer(body) // <- a fresh reader for every request
 req, err := http.NewRequest(http.MethodPost, url, reqBody)
 ...
}
```

把 vmagent 指向一个不读 body 就返回 `200` 的远端存储（Vadim 用的是 `httpbin.org/status/200`），推一个大的导入过去，race detector 就会报告队列正往 `block` 里写下一块，而 `writeLoop` 还在读上一块。这正是我们刚刚解剖过的竞争。我们甚至合入过一个修复。三天后我们[把它回滚了](https://github.com/VictoriaMetrics/VictoriaMetrics/commit/8e9af3911f045ed69ed150393806cbebd37b4cd3)，后来又把这个 issue 以「不修复」关闭。原因如下。

### 为什么我们放着不管

理解这件事的关键在于我们如何构造请求 body：在例子里用 `bytes.NewReader`，在 vmagent 里用 `bytes.NewBuffer`。两者都用自己的一份长度与读位置包住我们的数组，所以这部分不在请求之间共享。唯一共享的是底下那个数组。而 [Go 内存模型](https://go.dev/ref/mem#restrictions)保证：在一个字节被覆盖的同时读它，你读到的要么是旧值、要么是新值，绝不会是某种损坏的中间状态。所以我们的读者是安全的：它们发出去的数据可能是混合的，但程序本身不会坏。没有崩溃，也没有别的内存被写坏。

所以最坏情况是发了一些混合数据，而在 vmagent 里没人用它。它进入的是一个服务端**已经应答**、并且没读 body 的请求，也就是说服务端本来就不要它。通常连接还正在关闭，所以对端从来不会读到它们。

既然没有什么需要保护，硬去修它只会产生成本。每个请求一个新 buffer 会抵消复用带来的节省。而等 transport 用完 body——我们试过，然后[回滚了](https://github.com/VictoriaMetrics/VictoriaMetrics/commit/8e9af3911f045ed69ed150393806cbebd37b4cd3)——可能会卡住 worker、在少见情况下死锁，而且还覆盖不全。

为了保护没人读的字节而付出性能与复杂度的代价，不是一笔好交易，所以我们保留了这个竞争。

「无害」不等于「零成本」。这是一个已知的、被接受的 race detector 报告，而不是一个被忽略的报告。如果 Go 将来提供官方方式，等待 transport 用完请求 body，我们会重新审视。[在上游 issue](https://github.com/golang/go/issues/81445) 里，Damien Neil 建议为此新增一个 `Request.Close` 方法。

> 💡 **译注**：这里的「数据竞争（data race）」指的是至少两个 goroutine 并发访问同一内存位置、且其中至少一次是写，并且没有同步——这是 Go 内存模型定义层面的「未定义行为」触发条件，因此 race detector 报出来是必然的。但要区分两件事：**存在数据竞争** 与 **产生可观察的错误**。前者是语言层面的，后者取决于共享的是什么、以及结果被谁消费。vmagent 共享的是纯字节且无人读取结果，所以可以接受；vmauth 共享的是一个**有状态的读游标**，它决定了健康后端收到什么，所以必须修。这条区分比「有竞争就必须修」更准确，也是本文的核心结论。

## vmauth：当竞争真的是一个 bug

vmauth 遇到了同样的行为（[#11508](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/11508)），但在这里它是真问题。vmauth 是一个代理，它可以**重试**：如果某个后端失败、或返回 `503` 之类的错误，vmauth 会把同一个请求发给下一个后端。

要发两次同一个 body，vmauth 把它保存在内存里，类型叫 `bufferedBody`。修复之前，`bufferedBody` 同时**也是** reader：它持有字节，以及自己的读位置。重试时，vmauth 把那个位置倒回零，并把**同一个 `bufferedBody`** 交给下一个请求。

这就是与 vmagent 的关键区别。在 vmagent 里，每个请求有自己的 reader，只有字节是共享的。在 vmauth 里，两个请求共享**reader 本身**，包括它的读位置。于是失败请求遗留的 `writeLoop` 可能继续移动那个位置，而它结束时甚至把位置重置为零，正好落在重试上传的中途。

结果就是：下一个后端可能收到缺块或重复块的 body。有时长度算错、请求失败。但有时长度恰恰好，于是后端默默接受了一个损坏的请求。这次混合数据并非无人问津：它进了一个会真正处理它的健康后端。

### 修复：正确性优先

修复（[#11647](https://github.com/VictoriaMetrics/VictoriaMetrics/pull/11647)）做的正是 vmagent 已经在做的事：**绝不让两个请求共用一个 reader。** vmauth 仍然把字节放在 `bufferedBody` 里，但每次尝试现在都在其之上获得一个自己的新 `bytes.Buffer`。遗留的 `writeLoop` 可以想读多久就读多久，但它碰不到重试那次的 reader。而在 vmauth 的情形里，共享的字节只会被读、从不被写，所以根本不存在竞争。

这里正确性轻松取胜：一个可能悄悄把损坏数据发给后端的代理，无论多快都不可接受。而代价很小：每次尝试几个小的分配、不拷贝数据，何况在这条路径上，到后端的网络往返本来就贵得多。

所以同一条 race detector 警告，导向了两个相反的决定：在 vmagent 保留，在 vmauth 修掉。下面用「差别在哪里」来收尾。

## 可以带走的东西

两条警告都来自同一个 `net/http` 行为：transport 在自己的 goroutine 里写请求 body，并且它可能在读完你的 body 之前就把响应返回给你。race detector 两次都是对的。它没法告诉你的是这场竞争是否要紧，而这归结为两个问题：

1. **究竟共享了什么？** 是被拷来拷去的纯字节，还是*决定行为的状态*，比如偏移量、长度或指针？对字节的竞争给你过期字节；对游标的竞争给你错误行为。
2. **结果被谁消费？** 在 vmagent 里，混合拷贝进入的是一个服务端已经应答、连接正在关闭的请求。在 vmauth 里，竞争的游标决定了*一个健康后端*收到并写入什么。

所以在 vmagent 我们接受了这个竞争并写明了原因，因为修它要付出性能与复杂度的代价，只为保护没人读的字节。在 vmauth 我们修了它，方式是**去掉共享而不是加同步**，因为正确性优先。

如果你用 Go 的 HTTP 客户端，规则很短：

- 假设 transport 在 `Do` 返回之后仍可能在读你的请求 body。
- 避免把同一个有状态的 `io.Reader` 交给两个请求。
- 对你已经发出的 body 背后那块内存做复用、池化或修改时要小心，直到 transport 对它调过 `Close()`。

另外盯着 [golang/go#81445](https://github.com/golang/go/issues/81445)：如果 Go 有了官方方式等待 transport 用完一个请求，这其中的大部分问题都会消失。

- [go](https://victoriametrics.com/blog/tags/go/)
- [golang](https://victoriametrics.com/blog/tags/golang/)
- [net/http](https://victoriametrics.com/blog/tags/net/http/)
- [data race](https://victoriametrics.com/blog/tags/data-race/)
- [vmagent](https://victoriametrics.com/blog/tags/vmagent/)
- [vmauth](https://victoriametrics.com/blog/tags/vmauth/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)

---

## 总结

**关键结论**

- 这场竞争不是每次都出现：本地环境下 body 几乎瞬间就发完了，而如果连接还要复用，Go 会最多等 writeLoop 50 ms 才让我们继续
- 他一路追下去，把问题缩减成一个小程序，并作为 golang/go81445 上报给上游
- 修复（11647）做的正是 vmagent 已经在做的事：绝不让两个请求共用一个 reader

**行文脉络**

- 代码与竞争
- HTTP 客户端如何发送请求：三个 goroutine
- 跟着字节走：你的 buffer、reader 与临时缓冲区
- 拼起来：竞争是如何发生的
- vmagent：我们决定保留的那个真实竞争
- vmauth：当竞争真的是一个 bug
- 可以带走的东西

*（本段由正文结构与核心要点自动整理。）*
