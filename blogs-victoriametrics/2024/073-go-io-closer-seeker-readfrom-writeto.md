# Go I/O 的 Closer、Seeker、WriterTo 与 ReaderFrom

> 原文标题：Go I/O Closer, Seeker, WriterTo, and ReaderFrom
> 原文链接：https://victoriametrics.com/blog/go-io-closer-seeker-readfrom-writeto/
> 发布日期：2024-10-18

---


## 核心要点

- 但读到 emoji 🌍 时，事情就乱了，因为它由 4 个字节组成
- os.SeekCurrent：相对当前位置移动光标。如果你调用 Seek(-10, SeekCurrent)，就往回走 10 字节
- 毕竟 io 包带了 20 多个接口，虽然大多数只是基础接口的组合（比如 io.ReadWriter、io.ReadWriteCloser 等等），它们仍值得细看
- 1. WriterTo：如果源（reader）实现了 WriterTo 接口，说明源知道如何把数据直接写给目标
- 你可能还记得上一篇文章说过，默认 buffer 大小是 32 KB

## 导读

但读到 emoji 🌍 时，事情就乱了，因为它由 4 个字节组成；os.SeekCurrent：相对当前位置移动光标。如果你调用 Seek(-10, SeekCurrent)，就往回走 10 字节；毕竟 io 包带了 20 多个接口，虽然大多数只是基础接口的组合（比如 io.ReadWriter、io.ReadWriteCloser 等等），它们仍值得细看。全文分 7 个小节展开。

---

本文是 I/O 系列第二篇：

1. [Go I/O Readers, Writers, and Data in Motion.](https://victoriametrics.com/blog/go-io-reader-writer/)
2. Go I/O Closer, Seeker, WriterTo, and ReaderFrom（就是本文）。

我们已经讲了 reader 与 writer 的基础，甚至触及了一些让生活更轻松的标准库实现，比如 `bufio.Reader/Writer` 与 `os.File`。

但我们还没真正覆盖一些其他重要接口，比如 `Closer`、`Seeker` 以及另外几个。老实说，如果你在学 Go，大概不希望把它们留在盲区。毕竟 `io` 包带了 20 多个接口，虽然大多数只是基础接口的组合（比如 `io.ReadWriter`、`io.ReadWriteCloser` 等等），它们仍值得细看。

```
type ReadWriter interface {
	Reader
	Writer
}

type ReadWriteCloser interface {
	Reader
	Writer
	Closer
}
```

本文我们会拆解其中大部分接口，只是跳过那些纯粹是其他接口组合的。

## 1. io.Closer

`Closer` 接口专门处理那些需要自我清理的对象——具体说，就是在你用完之后释放资源。

```
type Closer interface {
	Close() error
}
```

大多数时候，你不会看到 `Closer` 单独出现。

在 Go 标准库中，它通常与其他接口捆绑出现，比如 `io.ReadCloser`、`io.WriteCloser` 或 `io.ReadWriteCloser`。例如，当你用完一个文件、一条网络连接，或者一个数据库时，你调用 `Close()` 方法来收拾干净、释放资源。

那么，多次调用 `Close()` 会怎样？

以 `os.File` 为例，如果你再次关闭它，它会抛出 `os.ErrClosed` 错误。而 `net/http` 包里的 `Response.Body` 大概完全不会抱怨。

*「如果我忘了关闭文件呢？会内存泄漏吗？」*

嗯，某种意义上是…但不完全准确。

打开文件时，操作系统会分配一样东西叫**文件描述符**（file descriptor）。如果你没正确关闭该文件，文件描述符就一直挂着；如果你不断打开文件却不关闭，系统最终会耗尽可用的文件描述符。到那一步，你会遇到类似 *"too many open files"* 的错误。

但别担心，Go 有兜底。

如果你忘了关闭文件，当文件对象不再被使用时，Go 的垃圾回收器有机会介入并替你清理文件描述符。

来看看背后是怎么实现的：

```
func newFile(fd int, name string, kind newFileKind, nonBlocking bool) *File {
	f := &File{&file{
		pfd: poll.FD{
			Sysfd:         fd,
			IsStream:      true,
			ZeroReadIsEOF: true,
		},
		name:        name,
		stdoutOrErr: fd == 1 || fd == 2,
	}}
	...

	runtime.SetFinalizer(f.file, (*file).close)
	return f
}
```

看到那行 `runtime.SetFinalizer(f.file, (*file).close)` 了吗？

Go 基本上是把 `(*file).close` 函数注册为「当文件不再被引用时调用」。所以垃圾回收器运行时，它会替你关闭文件。但问题在于，垃圾回收不是立刻发生的。如果你留了很多未关闭的文件，它们可能在 GC 轮到之前就堆积起来。

不过，这更多是内部细节，别依赖它。你甚至可能想把这点知识「忘掉」（太晚了）。

## 2. io.Seeker

当你打开文件，或者任何类似 buffer、网络流这样的资源时，默认行为是从头开始顺序读写、一路向前。但有时你需要更多控制——也许想跳到文件中某个特定位置，或者回退去重读某些内容。

这正是 `io.Seeker` 接口的用途。

```
type Seeker interface {
	Seek(offset int64, whence int) (int64, error)
}
```

`Seeker` 让你把文件指针移到文件中另一个位置。

这样你就能从那个确切位置开始读写。它的函数接收两个参数：`offset` 指定光标要移动多远，`whence` 是基准点，决定从哪里开始计：

- `os.SeekStart`：相对文件开头移动光标。所以 `Seek(0, SeekStart)` 带你回到文件最开头，而 `Seek(100, SeekStart)` 把光标移到距开头 100 字节处。
- `os.SeekCurrent`：相对当前位置移动光标。如果你调用 `Seek(-10, SeekCurrent)`，就往回走 10 字节。
- `os.SeekEnd`：相对文件末尾移动光标，多数情况下你会传负的 offset。

看个例子：

```
func main() {
	reader := strings.NewReader("Hello, World!")

	reader.Seek(7, io.SeekStart)
	readBytes(reader)
  // Output: Read 6 bytes: "World!"

	reader.Seek(-5, io.SeekCurrent)
	readBytes(reader)
  // Output: Read 5 bytes: "orld!"

	reader.Seek(-2, io.SeekEnd)
	readBytes(reader)
  // Output: Read 2 bytes: "d!"
}

// Helper
func readBytes(reader io.Reader) {
  buffer := make([]byte, 1024)
  n, _ := reader.Read(buffer)
  fmt.Printf("Read %d bytes: %q\n", n, buffer[:n])
}
```

在这个例子中，从开头向前 seek 7 字节后，`readBytes` 函数读到字符串 "World!" 并把指针移到文件末尾。

有一点要记住：如果你用 `O_APPEND` 标志（追加模式）打开文件，`Seek` 的行为在某种意义上是未定义的。因为用 `O_APPEND` 打开文件时，每次写操作前文件指针都会被自动移到末尾，所以行为可能不符合你的预期。

## 3. io.WriterTo

通常处理文件或流时，你用老办法搬数据：在源上调用 `Read()`、在目标上调用 `Write()`，一块一块地传。但有时这种方式显得低效——毕竟你在分多步来回搬数据。

那 `io.WriterTo` 如何简化这一切？

```
type WriterTo interface {
  WriteTo(w Writer) (n int64, err error)
}
```

`WriteTo(w Writer)` 方法在源对象上调用，直接把自身数据写入目标 `w`。多数情况下，`WriterTo` 与 `io.Reader` 配合得很好——reader 现在可以接管控制权，一次性把它拥有的东西全写给目标。

这让整个流程变简洁了。

如果你想让数据传输更高效或稍微定制一下，可以考虑实现这些接口。它们会优先于常规的 `Read()` 与 `Write()` 调用，这意味着你能获得更多控制、也可能更好的性能。

我们来看 `io.Copy()` 的实现，把「优先」在实践中到底是什么意思拆开：

1. **WriterTo**：如果源（reader）实现了 `WriterTo` 接口，说明源知道如何把数据直接写给目标。于是 `io.Copy()` 调用 `WriteTo()` 方法，跳过任何额外 buffer 的需要。
2. **ReaderFrom**：如果目标（writer）实现了 `io.ReaderFrom`，说明它知道如何直接从源读取数据，于是 `io.Copy()` 转而调用 `ReadFrom()` 方法。
3. **32 KB buffer 兜底**：如果两者都没实现，`io.Copy()` 会回退到常规方式：从源读进内部 buffer 再写给目标。你可能还记得[上一篇文章](https://victoriametrics.com/blog/go-io-reader-writer/)说过，默认 buffer 大小是 32 KB。

再补充一点：这些接口也会被 `bufio.Reader` 与 `bufio.Writer` 优先考虑，也就是那些带缓冲的 reader 与 writer 会寻找 `WriterTo` 与 `ReaderFrom` 实现，有就使用它们。

*「等等，除了按 32 KB 块复制，还有更好的办法吗？我是说 io.Copy() 的行为已经很好了，对吧？」*

啊，这是很多人都会疑惑的点。

以 `os.File` 为例，它实现了 `WriterTo` 接口。所以如果你从文件复制数据，`os.File` 可以直接上手，把内容直接写给另一个 writer，而不走默认的 32 KB 分块路径。

```
func main() {
	f, _ := os.Open("source.txt")
	defer f.Close()

	destFile, _ := os.Create("destination.txt")
	defer destFile.Close()

	n, _ := f.WriteTo(destFile)

	fmt.Printf("Wrote %d bytes\n", n)
}
```

这里我们不手写读写循环，只调用 `WriteTo()`，它一步搞定。

可为什么这比 `io.Copy()` 的兜底路径快？

假设你从文件读数据并通过网络 socket 发送。正常情况下，数据得从磁盘读到用户空间（你应用的内存），再送回内核空间（网络 socket）——来回折腾不少。

幸运的是，在 Linux 上有个系统调用可以完全绕过用户空间，直接从一个文件描述符（比如文件）把数据传给另一个（比如网络 socket）。

这要高效得多，因为它避免了在用户空间与内核空间之间复制数据。

如果你在别的平台，或者这种直接的文件描述符传输不可行，`io.Copy()` 会按常规流程处理，以 32 KB 块读写数据。

再看一个例子：`bytes.Buffer`。既然它让你直接访问内部 buffer，你早就知道数据有多大，而且它全在内存里。在这里用 `io.Copy()` 只会多造一个 buffer、再一块块复制，纯属冗余。相反，`bytes.Buffer` 可以一步把全部内容直接写给另一个 `io.Writer`。

## 4. io.ReaderFrom

`io.ReaderFrom` 接口主要由同时也是 `io.Writer` 的类型实现，目的是更高效地把源（比如 reader）的数据读进自身对象。

```
type ReaderFrom interface {
	ReadFrom(r Reader) (n int64, err error)
}
```

`os.File` 是个好例子，它支持 `ReadFrom()` 方法，可直接把任何 reader 的数据读进文件：

```
func main() {
  f, _ := os.Create("destination.txt")
  defer f.Close()

  r := strings.NewReader("This is some data to be read")

  n, _ := f.ReadFrom(r)
  fmt.Printf("Read %d bytes\n", n)
}
```

跟 `WriterTo` 一样，如果你的操作系统支持更高效的数据搬运方式，`ReadFrom()` 就会用它。否则会回退到标准的 `io.Copy()` 方式，以 32 KB 为单位分块处理。

## 5. io.ByteReader/Writer 与 io.RuneReader/Writer

`ByteReader/Writer` 与 `RuneReader/Writer` 接口看起来很小，但当你在 Go 里需要一次处理一个字节或一个字符时，它们非常实用。

通常你在 Go 里写数据会用 `io.Writer` 接口，它期望一个字节切片（`Write([]byte)`）。

但如果你只需要一次处理一个字节，那就有点杀鸡用牛刀了，对吧？

`ByteWriter` 因此登场，专门为一次写一个字节设计。同理，`io.ByteReader` 就是一次读一个字节。

```
func main() {
	data := `{"name": "VictoriaMetrics", "age": 8}`
	reader := strings.NewReader(data)
	var b byte
	for {
		b, _ = reader.ReadByte()
		if b == '8' {
			b = '9'
		}
		fmt.Printf("%c", b)
	}
}

// Output:
// {"name": "VictoriaMetrics", "age": 9}
```

另一方面，`RuneReader` 在处理文本时特别出彩——尤其是 Unicode。

处理文本时，你关心的是字符（Go 里叫 "rune"）而不是单个字节。由于 Unicode 字符大小从 1 到 4 字节不等，用 `Read([]byte)` 会强迫你手动把字节解码成字符，很麻烦。

看个简短例子：

```
func main() {
	// Create a reader with a string that includes some emoji
	data := "Hello 🌍"

	// First loop using ReadByte
	bufReader := bufio.NewReader(strings.NewReader(data))
	for {
		part1, err := bufReader.ReadByte()
		...

		fmt.Printf("ReadByte: %q (byte value: %d)\n", part1, part1)
	}

	// Second loop using ReadRune
	bufReader = bufio.NewReader(strings.NewReader(data))
	for {
		r, size, err := bufReader.ReadRune()
		...

		fmt.Printf("ReadRune: %c (size: %d bytes)\n", r, size)
	}
}

// Output:
// ReadByte: 'H' (byte value: 72)
// ReadByte: 'e' (byte value: 101)
// ReadByte: 'l' (byte value: 108)
// ReadByte: 'l' (byte value: 108)
// ReadByte: 'o' (byte value: 111)
// ReadByte: ' ' (byte value: 32)
// ReadByte: 'ð' (byte value: 240)
// ReadByte: '\u009f' (byte value: 159)
// ReadByte: '\u008c' (byte value: 140)
// ReadByte: '\u008d' (byte value: 141)

// ReadRune: H (size: 1 bytes)
// ReadRune: e (size: 1 bytes)
// ReadRune: l (size: 1 bytes)
// ReadRune: l (size: 1 bytes)
// ReadRune: o (size: 1 bytes)
// ReadRune:   (size: 1 bytes)
// ReadRune: 🌍 (size: 4 bytes)
```

我们先用 `ReadByte()` 一次读一个字节，这对 ASCII 字符效果很好。

但读到 emoji 🌍 时，事情就乱了，因为它由 4 个字节组成。而 `ReadRune` 能正确读取字符（rune），无论它是一个字节还是多个字节。

这些接口被标准库里大多数常见类型实现，如 `bufio.Reader/Writer`、`bytes.Buffer`，通常它们需要实现内部 buffer 以避免反复调用底层资源。

```
   io.Copy 的优先级决策

                    io.Copy(dst, src)
                           │
                           ▼
              ┌────────────────────────┐
              │ src 实现 WriterTo ?    │── 是 ──▶ src.WriteTo(dst)
              └────────────────────────┘           （跳过 buffer，
                           │ 否                     可能是 sendfile）
                           ▼
              ┌────────────────────────┐
              │ dst 实现 ReaderFrom ?  │── 是 ──▶ dst.ReadFrom(src)
              └────────────────────────┘           （跳过 buffer，
                           │ 否                     可能是 splice）
                           ▼
              ┌────────────────────────┐
              │ 分配 32KB buf，循环     │
              │ read → write            │
              └────────────────────────┘
```

上图是 `io.Copy` 的三级选择：先看源能否「推」，再看目标能否「拉」，最后才走用户态 buffer 的中转。

```
   io.Seeker 的三种 whence

   文件内容  H e l l o ,   W o r l d !
   偏移      0 1 2 3 4 5 6 7 8 9 …

   SeekStart  +7   ─────▶ 从下标 0 起算，落在 'W'
   SeekCurrent -5  ─────▶ 从当前光标起算，往回退 5
   SeekEnd    -2   ─────▶ 从末尾（len=13）起算，落在 'd'
```

上图说明 `Seek` 的真正语义：`offset` 永远相对 `whence` 指定的那个原点，而 `SeekEnd` 常用负偏移。

> 💡 **译注**：`io.Copy` 走 `WriterTo`/`ReaderFrom` 时，Linux 上常见的是 `sendfile(2)`（文件 → socket）与 `splice(2)`（经管道零拷贝），二者都避免了用户态与内核态的往返拷贝。另注意 `os.File` 用 `O_APPEND` 打开时 `Seek` 语义未定义，这是 POSIX 层面的行为，不是 Go 的缺陷。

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

- 但读到 emoji 🌍 时，事情就乱了，因为它由 4 个字节组成
- os.SeekCurrent：相对当前位置移动光标。如果你调用 Seek(-10, SeekCurrent)，就往回走 10 字节
- 毕竟 io 包带了 20 多个接口，虽然大多数只是基础接口的组合（比如 io.ReadWriter、io.ReadWriteCloser 等等），它们仍值得细看

**行文脉络**

- 1. io.Closer
- 2. io.Seeker
- 3. io.WriterTo
- 4. io.ReaderFrom
- 5. io.ByteReader/Writer 与 io.RuneReader/Writer
- 保持联系
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
