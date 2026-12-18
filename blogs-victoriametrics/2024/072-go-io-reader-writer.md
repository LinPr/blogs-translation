# Go I/O 的 Reader、Writer 与流动的数据

> 原文标题：Go I/O Readers, Writers, and Data in Motion
> 原文链接：https://victoriametrics.com/blog/go-io-reader-writer/
> 发布日期：2024-10-11

---


## 核心要点

- 关键建议是：你应当始终先处理已经读到的字节（如果 n 0），即使同时也出现了错误
- 相反，它一次预先读一大块数据存进 buffer（默认 4KB）
- 如果有足够空间（默认 buffer 为 4KB），它就把数据留在 buffer 里，直到填满，然后一次性写出
- 有时 Read 会同时返回非零字节数（即 n 0）和一个错误
- 你可以试着缩小 buffer 大小（从 1024 字节改成 16、32 字节等），看看它如何影响输出

## 导读

`io.Reader` 与 `io.Writer` 接口大概是你在处理输入输出时最常遇到的工具，但它们周围的生态相当庞大。（全文分 4 个小节展开。）

---

这两个接口有若干具体实现，各有不同用途，比如从文件、网络、buffer 读取，甚至读取压缩数据。

Go 中一些常见的 reader 与 writer

典型的做法是：先挑你当下解决问题需要的那几个，然后随着时间推移慢慢了解其余的。

今天我们开启 I/O 系列，先看一大批 reader 与 writer，并指出一些常见错误——比如用 `io.ReadAll` 时可能踩到的坑。

## 什么是 io.Reader？

`io.Reader` 是一个非常简单的接口——只有一个方法：

```
type Reader interface {
    Read(p []byte) (n int, err error)
}
```

当你调用 `Read` 时，它会尝试用数据源的数据填满切片 `p`。

这个数据源可以是任何东西——文件、网络连接，甚至只是一个普通字符串。但 `io.Reader` 不关心数据从哪来。它只知道有一些数据，而它的工作是把这些数据复制进你给的切片。

`Read` 并不承诺填满整个切片。它通过 `n` 返回实际读到的数据量。当没有更多数据可读时，它返回 `io.EOF` 错误，意思是到达了数据流末尾。

「它能同时返回 `n`（读到的字节数）和 `err`（错误）吗？」

可以，这里就是容易出错的地方。有时 `Read` 会同时返回非零字节数（即 n > 0）和一个错误。

关键建议是：你应当始终先处理已经读到的字节（如果 `n > 0`），即使同时也出现了错误。

这个错误可能还不是 `io.EOF`——它可能是读到部分数据之后发生的其他问题。所以你仍可能拿到了有效数据，不该因为直接去处理错误而丢掉它们。

「Reader 为什么不直接返回数据，而要去填充提供的字节切片？」

通过给 `Read` 方法传入预分配的切片，Go 给了你更多控制权。

你能决定切片多大、数据落在哪里。如果 `Reader` 每次都返回新切片，就会产生大量不必要的内存分配，从而拖慢速度、浪费资源。

### os.File 就是一个 Reader

当你想从文件读取，就用 `os.Open(..)`，它打开文件并返回一个实现了 `io.Reader` 接口的 `*os.File`。

```
f, err := os.Open("test.txt")
if err != nil {
    panic(err)
}
defer f.Close() // no error handling
```

拿到 `*os.File` 之后，你就可以把它当作任意其他 reader 使用。把内容读进 buffer，一直读到 `io.EOF`。

```
// Make a buffer to store the data
for {
    // Read from file into buffer
    n, err := f.Read(buf)

    // If bytes were read (n > 0), process them
    if n > 0 {
        fmt.Println("Received", n, "bytes:", string(buf[:n]))
    }

    // Check for errors, but handle EOF properly
    if err != nil {
        if err == io.EOF {
            break // End of file, stop reading
        }
        panic(err) // Handle other potential errors
    }
}
```

你可以试着缩小 buffer 大小（从 1024 字节改成 16、32 字节等），看看它如何影响输出。

### io.ReadAll 的坑与 io.Copy

我们刚才读文件的写法，跟一个流行工具 `io.ReadAll`（以前是 `ioutil.ReadAll`）的工作方式非常相似。

你可能在需要一次性拿到全部数据的场景用过它，比如读取整个 HTTP 响应体、加载完整文件，或把整个流全部拉进来。

```
func main() {
    f, err := os.Open("test.txt")
    if err != nil {
        panic(err)
    }
    defer f.Close() // no error handling

    body, err := io.ReadAll(f)
    ...
}
```

`io.ReadAll` 确实很方便——它隐藏了读取数据的所有细节，并自动为你处理字节切片的增长。

它从一个 512 字节的初始 buffer 开始，如果数据更多，就用 `append()` 增长 buffer。如果你好奇 `append()` 怎么工作、buffer 大小怎么增长，可以看 [Slices in Go: Grow Big or Go Home](https://victoriametrics.com/blog/go-slice/)，但大多数时候你不需要操心。

尽管方便，一个主要问题是它对读取多少数据没有任何限制。

io.ReadAll 可能导致内存问题

如果你对一个极大的数据流调用 `io.ReadAll`，比如一个超大文件，或一个远超预期的 HTTP 响应，该函数会一直读下去、一直分配内存，直到读完或者系统内存耗尽。

设想一个场景：你想统计某个文件里字母 'a' 出现了多少次。如果你先用 `io.ReadAll` 把整个文件读进来再统计，那就有点杀鸡用牛刀了。

这种情况下 `io.ReadAll` 不是最佳选择。边读边流式处理要高效得多。

「那我该怎么办？手动读？」

正是。

你可以在读取时处理每一块数据、统计字母 'a'，然后继续，而不必把整个文件放进内存。这个方案在从文件或网络流读取时都很好用，还允许你同时做别的事。

当你处在这类场景中：在系统之间传递数据、转发 HTTP 请求体、读文件并通过网络发送、下载东西再保存——你有个绝佳工具：`io.Copy`，真正的救星。

```
func Copy(dst Writer, src Reader) (written int64, err error) { ... }
```

`io.Copy` 的美妙之处在于它用固定的 32KB buffer 处理传输。

io.Copy 使用固定的 32KB buffer

它不把整个文件载入内存，而是按 32KB 块读取数据并直接写入目标，buffer 从不增长。这样无论数据多大，你的内存占用都很小。

### io.Reader 的其他实现

`io.Reader` 有很多不同实现，我们聚焦几个常见的。比如 `strings.NewReader` 让你把一个字符串当作数据流处理，就像文件或网络响应那样：

```
r := strings.NewReader("Hello, World!")
```

当你需要模拟从流中读取——比如测试或构造 mock 输入——而源是静态的（比如字符串）时，这非常完美。特别是当你要把它接入期望 `io.Reader` 的 API 或函数时，它格外有用。

另一个重要的是 `http.Response.Body`，它是一个 `io.ReadCloser`。

它持有 HTTP 响应的 body，关键在于它不只是 `io.Reader`，还是 `Closer`。这意味着读完时你必须显式关闭它，以便释放与响应体绑定的资源。

```
resp, err := http.Get("https://example.com")
if err != nil {
    panic(err)
}
defer resp.Body.Close()

r := resp.Body
// Usually, you'd use io.ReadAll to read the full body
// body, err := io.ReadAll(r)
```

Go 的 `http.Client` 使用持久连接（"keep-alive"），也就是它会尝试复用同一条 TCP 连接向同一服务器发多个请求。但如果你没有完整读完并关闭响应体，这条连接就无法复用。所以要确保用完后 body 被完整读取并关闭。

另一个常用 reader，在 VictoriaMetrics 代码库里出现很多，是 `bufio.Reader`。它被设计为包裹已有的 `io.Reader`，通过缓冲输入来提升效率。

```
r := bufio.NewReader(f)
```

用 `bufio.Reader` 时，它不会在每次调用 `reader.Read` 时都访问底层数据源。

bufio.Reader 先读一大块数据存进 buffer

相反，它一次预先读一大块数据存进 buffer（默认 4KB）。之后你每次要数据，它都从 buffer 里给。这减少了 reader 与实际数据源交互的频率。

一旦 buffer 中的数据用尽，它就从源再取一块。而如果你要的数据量超过 buffer 容量，`bufio.Reader` 可能直接跳过 buffer，从源读取。

当然，你也可以调整 buffer 大小，它不是锁死在 4KB：

```
r := bufio.NewReaderSize(f, 32 * 1024)
```

`bufio.Reader` 的全部意义就在于通过在内存中缓存数据，降低访问数据源的频率。

讲完上面这些 reader，我相信你对 `io.Reader` 怎么工作已经有相当扎实的把握了。那我们快速过一遍其他一些有用的 reader：

- `compress/gzip.Reader`：读取并解压 gzip 数据，同时通过 checksum 与长度校验验证数据完整性。
- `encoding/base64.NewDecoder`：base64 解码器也是一个 reader。它接收编码输入并逐块解码，把每 4 字节 base64 转成 3 字节原始数据，放进你提供的字节切片。
- `io.SectionReader`：可以把它理解为专注于更大数据集中某一特定片段（section）的 reader。你设定区段，它只从该部分读取。
- `io.LimitedReader`：限制能从底层 reader 读取的数据总量。它不只限制单次读取，而是限制多次读取加起来的总量。
- `io.MultiReader`：把多个 `io.Reader` 实例合成一个，按顺序读取，就像它们被拼接起来一样。
- `io.TeeReader`：类似 `io.Copy()`，但不是一次性复制全部数据，而是让你决定何时读、读多少，同时把数据实时复制到别处。
- `io.PipeReader`：它创建一种管道机制，`PipeReader` 读取由 `PipeWriter` 写入的数据。读操作会阻塞直到有数据可读，这使它成为在 reader 与 writer 之间做同步的简单方式。

这些 reader 大多数都包裹着另一个 `io.Reader`——不论是基础的 `io.Reader`，还是像 `bufio.Reader`（它自身也包裹着一个 `io.Reader`）这样的东西。如果你还记得，`io.ReadAll(r Reader)` 这类工具也一样。

现在，如果你想自己写一个 reader，基本上也是同样的套路。举例来说，这是 VictoriaMetrics 里用过的一个限制并发的 reader：

```
type Reader struct {
	r                    io.Reader
	increasedConcurrency bool
}

// Read implements io.Reader.
//
// It increases concurrency after the first call or after the next call after DecConcurrency() call.
func (r *Reader) Read(p []byte) (int, error) {
	n, err := r.r.Read(p)
	if !r.increasedConcurrency {
		if !incConcurrency() {
			err = &httpserver.ErrorWithStatusCode{
				Err: fmt.Errorf("cannot process insert request for %.3f seconds because %d concurrent insert requests are executed. "+
					"Possible solutions: to reduce workload; to increase compute resources at the server; "+
					"to increase -insert.maxQueueDuration; to increase -maxConcurrentInserts",
					maxQueueDuration.Seconds(), *maxConcurrentInserts),
				StatusCode: http.StatusServiceUnavailable,
			}
			return 0, err
		}
		r.increasedConcurrency = true
	}
	return n, err
}
```

这个自定义 reader 包裹任意 `io.Reader`，主要职责是限制同时允许多少个并发读操作。如果达到上限，它会把后续读操作排队，直到资源可用或超时。

## 什么是 io.Writer？

`io.Writer` 的 `Write` 方法签名看起来很像 `io.Reader` 的 `Read` 方法：

```
type Writer interface {
    Write(p []byte) (n int, err error)
}
```

`Write` 方法尝试把字节切片 `p` 的内容写入某个预定目标，比如文件或网络连接。

返回值 `n` 告诉你实际写入了多少字节。理想情况下 `n` 应等于 `len(p)`——即整个切片都写完了——但这并不总是保证。如果 `n` 小于 `len(p)`，说明只写了一部分数据，而 `err` 会告诉你出了什么问题。

既然我们已经讲过 `io.Reader`，writer 这一侧就很好理解了。

比如，`os.File` 也是一个 writer：

```
func main() {
    f, err := os.Open("test.txt")
    if err != nil {
        panic(err)
    }
    defer f.Close() // no error handling

    _, err = f.Write([]byte("Hello, World!"))
    if err != nil {
        panic(err)
    }
}

// panic: write test.txt: bad file descriptor
```

这里出现 `bad file descriptor` 错误，是因为 `os.Open` 以只读模式打开文件，所以你不能写它。要修复这个问题，需要以允许写入的模式打开文件。

你可以用 `os.OpenFile`，它让你对文件打开方式有更多控制：

```
f, err := os.OpenFile("test.txt", os.O_RDWR|os.O_CREATE, 0o644)
```

现在就可以了。Go 会写到文件开头并覆盖已有内容；如果你想追加，可以在选项里加上 `os.O_APPEND`。

另一个有用的 writer 当然是 `bufio.Writer`，它的工作方式跟 `bufio.Reader` 一样，只是用于写，能通过减少写次数提升性能。

它包裹一个 `io.Writer` 并缓冲数据：

```
type Writer struct {
	err error
	buf []byte
	n   int
	wr  io.Writer
}
```

`bufio.Writer` 不会立刻把数据写到下层 writer。相反，它把数据复制到内部 buffer。如果有足够空间（默认 buffer 为 4KB），它就把数据留在 buffer 里，直到填满，然后一次性写出。

```
func main() {
	f, err := os.OpenFile("test.txt", os.O_RDWR|os.O_CREATE, 0o644)
	if err != nil {
		panic(err)
	}
	defer f.Close() // no error handling

	w := bufio.NewWriter(f)
	_, err = w.Write([]byte("Hello, World!"))
	if err != nil {
		panic(err)
	}
}
```

有个要小心的地方：`bufio.Writer` 在 buffer 填满或你手动 flush 之前，不会向文件写入任何东西。如果你跑上面的代码却忘了调用 `Flush()`，数据可能不会被写出，即使程序结束也一样。这会导致数据丢失。

所以写入后务必调用 `Flush()`，强制把缓冲数据刷出。

```
func main() {
    ...

    if err = w.Flush(); err != nil {
        panic(err)
    }
}
```

你可能还熟悉一个用于格式化输出的便利工具：`fmt.Fprintf` 与 `fmt.Fprintln`。

```
fmt.Fprintln(os.Stdout, "Hello VictoriaMetrics")
```

它把格式化数据写入任意 `io.Writer`。这里 `os.Stdout` 就是终端或控制台，当你需要把格式化字符串直接写入文件或任何其他 writer 时，它很好用。

I/O 系列第一部分就到这里！没什么太复杂的，但也不算太基础。

```
   io.Reader / io.Writer 的契约

   数据源                        你的代码
   ┌─────────┐                 ┌──────────────┐
   │  file   │                 │  buf := make(│
   │  net.Conn│   Read(p)      │    []byte, N)│
   │  string │◀────────────────│  n, err :=   │
   └─────────┘                 │    r.Read(buf)│
                               └──────────────┘
                                      │
        n 可能 < len(p) ──────────────┤
        err 可能同时非 nil ────────────┤
                                      ▼
                              先处理 buf[:n]，再看 err

   buf 由调用方分配 ──▶ 无额外分配、无隐藏拷贝
```

上图把 `Read` 的两条「不保证」写清楚：既不保证填满 `p`，也不保证 `err` 为 nil 时 `n` 一定为 0。

```
   三种读取策略的内存曲线

   io.ReadAll(src)              io.Copy(dst, src)         手动循环 buf[:n]
   ┌────────────────┐           ┌────────────────┐        ┌────────────────┐
   │ buffer 持续增长 │           │ 固定 32KB       │        │ 固定 len(buf)   │
   │ 512B→…→整个流   │           │ 逐块读、逐块写   │        │ 逐块读、逐块处理 │
   └────────────────┘           └────────────────┘        └────────────────┘
   内存 ∝ 数据大小               内存 = O(1)               内存 = O(1)
   适合：小响应/完整文件          适合：搬运/转发            适合：统计、过滤
```

上图对比三种策略：`io.ReadAll` 内存随数据线性增长，`io.Copy` 与手动循环都是常量内存。

> 💡 **译注**：`io.Copy` 并不总是「固定 32KB」——当源实现了 `WriterTo`、或目标实现了 `ReaderFrom`（如 `*os.File`、`net.TCPConn`）时，它会走那条捷径，绕过用户态 buffer 甚至用 `sendfile`/`splice`。`bufio.Writer` 的 `Flush` 同理：忘记 flush 导致「数据没写出去」是最典型的误用，尤其在 `defer f.Close()` 而非 `defer w.Flush()` 的时候。

## 保持联系

嗨，我是 Phuong Le，VictoriaMetrics 的一名软件工程师。上面的写作风格侧重于清晰与简洁，以易于理解的方式解释概念，即使它并不总是与学术上的严谨完全对齐。

如果你发现任何过时内容，或有任何问题，欢迎随时联系我。你可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

相关文章：

- [Golang Series at VictoriaMetrics](https://victoriametrics.com/categories/go-@-victoriametrics)
- [How Go Arrays Work and Get Tricky with For-Range](https://victoriametrics.com/blog/go-array/)
- [Slices in Go: Grow Big or Go Home](https://victoriametrics.com/blog/go-slice/)
- [Go Maps Explained: How Key-Value Pairs Are Actually Stored](https://victoriametrics.com/blog/go-map/)
- [Golang Defer: From Basic To Traps](https://victoriametrics.com/blog/defer-in-go/)
- [Vendoring, or go mod vendor: What is it?](https://victoriametrics.com/blog/vendoring-go-mod-vendor/)

## 我们是谁

如果你想监控你的服务、追踪指标、了解一切运行状况，可以看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它是一种快速、**开源**且节省成本的观察基础设施的方式。

而我们是 Gophers，一群热爱研究、实验并分享 Go 及其生态知识的爱好者。

- [go](https://victoriametrics.com/blog/tags/go/)
- [golang](https://victoriametrics.com/blog/tags/golang/)
- [io](https://victoriametrics.com/blog/tags/io/)

---

## 总结

**关键结论**

- 关键建议是：你应当始终先处理已经读到的字节（如果 n 0），即使同时也出现了错误
- 相反，它一次预先读一大块数据存进 buffer（默认 4KB）
- 如果有足够空间（默认 buffer 为 4KB），它就把数据留在 buffer 里，直到填满，然后一次性写出

**行文脉络**

- 什么是 io.Reader？
- 什么是 io.Writer？
- 保持联系
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
