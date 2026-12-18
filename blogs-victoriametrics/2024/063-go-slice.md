# Go 中的 Slice：要么长大，要么回家

> 原文标题：Slices in Go: Grow Big or Go Home
> 原文链接：https://victoriametrics.com/blog/go-slice/
> 发布日期：2024-08-30

---


## 核心要点

- 这里我们有 2 个元素 [1, 2]
- 让我展示 3 种方法，通过查看 slice 的内部表示来找出它的起点
- 如果 slice 的容量大于 0，函数返回指向 slice 第一个元素的指针（本例中是 array[1]）
- 为避免这一点，Go 在 slice 达到某个大小（通常约 256）之后调整了增长率
- 例如，[1024]byte 类型的数组与 [512]byte 类型的数组是完全不同的类型

## 导读

新手开发者常常觉得 slice 挺好理解——不就是相比普通数组可以改变大小的动态数组嘛。但说实话，一旦涉及到「它怎么变大」，事情就比看上去的要微妙得多。（全文分 5 个小节展开。）

---

假设我们有一个 slice 变量 `a`，你把它赋给另一个变量 `b`。现在 `a` 与 `b` 都指向同一个底层数组。如果你修改 slice `a`，你会看到这些改动也反映在 `b` 里。

但情况并非总是如此。

`a` 与 `b` 之间的联系并没有那么牢靠，在 Go 里，你不能指望 `a` 的每一次改动都会出现在 `b` 中。

有经验的 Go 开发者把 slice 理解成指向数组的指针，但这里有个陷阱：那个指针可能在你不注意的时候改变，如果你没有完全理解 slice 的工作方式，它就会变得很难缠。本文我们会从基础讲到 slice 如何增长、如何在内存中分配。

在深入细节之前，我建议先看看[数组是怎么工作的](https://victoriametrics.com/blog/go-array/)。

## Slice 的结构

一旦你用特定长度声明了一个数组，这个长度就「锁死」在它的类型里。例如，`[1024]byte` 类型的数组与 `[512]byte` 类型的数组是完全不同的类型。

而 slice 比数组灵活得多，它基本上是在数组之上加了一层封装。它可以动态调整大小，你可以用 `append()` 添加更多元素。

创建 slice 的方式有不少：

```
// a is a nil slice
var a []byte

// slice literal
b := []byte{1, 2, 3}

// slice from an array
c := b[1:3]

// slice with make
d := make([]byte, 1, 3)

// slice with new
e := *new([]byte)
```

最后一种不太常见，但它是合法语法。

不像数组的 `len` 与 `cap` 是常量且永远相等，slice 的情况不同。对数组来说，Go 编译器提前知道长度与容量，甚至把它们烘焙进 Go 汇编代码里。

Go 汇编代码中数组的长度与容量

但对 slice，`len` 与 `cap` 是动态的，意味着它们可以在运行时改变。

slice 本质上只是在描述底层数组的「一段」。

举例来说，如果你有一个像 `[1:3]` 的 slice，它从索引 1 开始，到索引 3 之前结束，所以长度是 3 - 1 = 2。

```
func main() {
	array := [6]int{0, 1, 2, 3, 4, 5}

	slice := array[1:3]
	fmt.Println(slice, len(slice), cap(slice))
}

// Output:
// [1 2] 2 5
```

上面的情形可以用下图表示。

Slice 的长度与容量

slice 的 `len` 就是其中有多少元素。这里我们有 2 个元素 `[1, 2]`。`cap` 大致就是从 slice 起点到底层数组末尾的元素个数。

*上面关于容量的定义并不完全准确，我们会在增长那一节讨论。*

由于 slice 指向底层数组，你对 slice 做的任何修改也会改变底层数组。

*「我知道可以通过 `len` 与 `cap` 函数拿到 slice 的长度与容量，但怎么知道 slice 到底从哪里开始？」*

让我展示 3 种方法，通过查看 slice 的内部表示来找出它的起点。

除了 `fmt.Println`，你可以用 `println` 拿到 slice 的原始值：

```
func main() {
	array := [6]byte{0, 1, 2, 3, 4, 5}
	slice := array[1:3]

    println("array:", &array)
	println("slice:", slice, len(slice), cap(slice))
}

// Output:
// array: 0x1400004e6f2
// slice: [2/5]0x1400004e6f3 2 5
```

从输出可以看到，slice 底层数组的地址与原始数组的地址不同，是不是有点奇怪？

我们用下图把它可视化。

Slice 及其底层数组

如果你看过之前关于[数组](https://victoriametrics.com/blog/go-array/)的文章，你会明白元素在数组中如何存储。真正发生的事情是：slice 直接指向 `array[1]`。

第二种证明方式是用 `unsafe.SliceData` 获取 slice 底层数组的指针：

```
func main() {
	array := [6]byte{0, 1, 2, 3, 4, 5}
	slice := array[1:3]

	arrPtr := unsafe.SliceData(slice)
    println("array[1]:", &array[1])
	println("slice.array:", arrPtr)
}

// Output:
// array[1]: 0x1400004e6f3
// slice.array: 0x1400004e6f3
```

当你把 slice 传给 `unsafe.SliceData` 时，它会做一些检查来决定返回什么：

- 如果 slice 的容量大于 0，函数返回指向 slice 第一个元素的指针（本例中是 `array[1]`）。
- 如果 slice 是 nil，函数直接返回 nil。
- 如果 slice 不是 nil 但容量为零（空 slice），函数给你一个指针，但它指向「未指定的内存地址」。

这些都能在 [Go 文档](https://pkg.go.dev/unsafe#SliceData)里找到。

*「你说『这个指针指向未指定的内存地址』是什么意思？」*

这有点偏题，但我们满足一下好奇心吧 :)

在 Go 里，你可以有零大小的类型，比如 `struct{}` 或 `[0]int`。当 Go 运行时为这些类型分配内存时，它不会给每个都分配唯一的内存地址，而是返回一个叫 `zerobase` 的特殊变量的地址。

你大概已经想到怎么回事了，对吧？

我们前面说的「未指定」内存，就是这个 `zerobase` 地址。

```
func main() {
	var a struct{}
	fmt.Printf("struct{}: %p\n", &a)

	var b [0]int
	fmt.Printf("[0]int: %p\n", &b)

	fmt.Println("unsafe.SliceData([]int{}):", unsafe.SliceData([]int{}))
}

// Output:
// struct{}: 0x104f24900
// [0]int: 0x104f24900
// unsafe.SliceData([]int{}): 0x104f24900
```

挺酷的吧？就像我们刚揭开了一个 Go 藏起来的小秘密。

接着讲第三种方式。

在底层，slice 只是一个包含三个字段的 struct：`array`——指向底层数组的指针，`len`——slice 的长度，`cap`——slice 的容量。

```
type slice struct {
	array unsafe.Pointer
	len   int
	cap   int
}
```

这也正是我们第三种确定 slice 起点的方式所依据的结构。顺便我们也会证明，上面的 struct 确实就是 slice 在内部的运作方式。

```
type sliceHeader struct {
	array unsafe.Pointer
	len   int
	cap   int
}

func main() {
	array := [6]byte{0, 1, 2, 3, 4, 5}

	slice := array[1:3]
	println("slice", slice)

	header := (*sliceHeader)(unsafe.Pointer(&slice))
	println("sliceHeader:", header.array, header.len, header.cap)
}

// Output:
// slice [2/5]0x1400004e6f3
// sliceHeader: 0x1400004e6f3 2 5
```

输出和预期完全一致，我们通常把这个内部结构称为 slice header（`sliceHeader`）。`reflect` 包里也有 `reflect.SliceHeader`，但那个已被废弃。

现在我们已经掌握了 slice 的结构，该深入它实际的行为了。

## Slice 如何增长

前面我提到，「cap 大致就是从 slice 第一个元素到底层数组末尾的长度」。这并不完全准确，它只在那一个特定例子里成立。

举例来说，当你用切片操作创建新 slice 时，可以额外指定 slice 的容量：

```
func main() {
	array := [6]int{0, 1, 2, 3, 4, 5}
	slice := array[1:3:4]

	println(slice)
}

// Output:
// [2/3]0x1400004e718
```

默认情况下，如果你在切片操作中不指定第三个参数，容量就取自被切片的 slice 或数组的长度。

在这个例子里，slice 的容量被设为延伸到原数组索引 4（不含，与长度的规则一致）为止。

Slice 的容量

所以，让我们重新定义 slice 的容量到底意味着什么。

*「slice 的容量是它在需要增长之前能容纳的最大元素数量。」*

如果你不断往 slice 加元素并超出当前容量，Go 会自动创建一个更大的数组，把元素复制过去，并用这个新数组作为 slice 的底层数组。

我们来看实践中是怎么发生的。

```
func main() {
	array := [6]int{0, 1, 2, 3, 4, 5}

	slice := array[1:3:4]
	fmt.Println("slice:", slice)

	slice = append(slice, 6)
	fmt.Println("slice after appending 6:", slice, unsafe.SliceData(slice))
	fmt.Println("array now:", array)

	slice = append(slice, 7)
	fmt.Println("slice after appending 7:", slice, unsafe.SliceData(slice))
	fmt.Println("array now:", array)
}

// Output:
// slice: [1 2]
// slice after appending 6: [1 2 6] 0x14000128038
// array now: [0 1 2 6 4 5]
// slice after append 7: [1 2 6 7] 0x14000128090
// array now: [0 1 2 6 4 5]
```

这里发生了什么？

当我们把 6 追加到 slice `[1 2]` 时，slice 仍指向底层数组 `[0 1 2 3 4 5]`。这种情况下 `append()` 的行为类似于 `array[2] = 6`，直接把底层数组索引 2 处的元素设为 6。

append() 修改 slice 的底层数组

所以现在数组变成 `[0 1 2 6 4 5]`，而我们的 slice 是 `[1 2 6]`。

但当我们把 7 追加到 slice 时，slice 超出了自己的容量（不是数组的容量），于是 Go 创建一个新的底层数组，把元素复制过去，然后把 7 追加到这个新 slice。

append() 创建新的底层数组

新数组的地址是 `0x14000128090`，与旧地址 `0x14000128038` 不同。

这也正是新手常犯的错误：两个原本共享数据的 slice，在一次 `append()` 之后不再共享了。最典型的场景是 slice 作为函数参数传递：

```
func changeSlice(slice []int) {
	slice[0] = 100
	slice = append(slice, 400, 500)
}

func main() {
	slice := []int{1, 2, 3}
	changeSlice(slice)

	fmt.Println(slice)
}

// Output: [100 2 3]
```

在这个例子里，原 slice 确实被修改了，但只变成 `[100 2 3]`，而不是 `[100 2 3 400 500]`。

*「那新 slice 的容量是多少？」*

当 Go 创建新数组以适配增长的 slice 时，通常会把容量翻倍，但一旦 slice 达到某个大小，这个规则就会改变。

下面是容量从 0 开始增长的一个快速概览：

| Capacity | []int8 | []int32 | []int64 |
| --- | --- | --- | --- |
| 0 | 0 | 0 | 0 |
| 1 |  |  | 1 |
| 2 |  | 2 | 2 |
| 4 |  | 4 | 4 |
| 8 | 8 | 8 | 8 |
| 16 | 16 | 16 | 16 |
| 32 | 32 | 32 | 32 |
| 64 | 64 | 64 | 64 |
| 128 | 128 | 128 | 128 |
| 256 | 256 | 256 | 256 |
| 512 | 512 | 512 | 512 |
| 848 |  |  | 848 |
| 864 |  | 864 |  |
| 896 | 896 |  |  |
| 1280 |  |  | 1280 |
| 1344 |  | 1344 |  |
| 1408 | 1408 |  |  |
| 1792 |  |  | 1792 |
| 2048 | 2048 | 2048 |  |
| 2560 |  |  | 2560 |
| 3072 | 3072 | 3072 | 3072 |
| 3408 |  |  | 3408 |
| 4096 | 4096 | 4096 | 4096 |
| 5120 |  |  | 5120 |
| 5376 | 5376 |  |  |
| 5440 |  | 5440 |  |
| 6912 | 6912 |  |  |
| 7168 |  | 7168 | 7168 |
| 9216 |  |  | 9216 |
| 9472 | 9472 |  |  |
| 10240 |  | 10240 | 10240 |
| 12288 | 12288 |  | 12288 |

当 slice 较小时，容量翻倍带来快速成长。

但无限翻倍会在 slice 变大时导致巨大的内存分配。为避免这一点，Go 在 slice 达到某个大小（通常约 256）之后调整了增长率。

从那时起，增长变慢，遵循这个公式：

```
oldCap + (oldCap + 3*256) / 4
```

做点简单数学就能看出，它等价于 `1.25 * oldCap + 192`。这让 slice 高效增长，又不会浪费太多内存。

但要记住，这个值只是一个提示，一个近似值。

上面的表格对不同类型的 slice 呈现出不同的结果，这是因为 Go 还要考虑对齐、页大小、size class 等其他因素，它们都与使用预定义尺寸进行内存分配有关。

哦，继续之前还有一个小技巧。

如果你需要增加 Go 中已有 slice 的长度，并不总是非得用 `append()` 或创建新 slice。你完全可以通过切片操作，指定一个大于当前长度的长度来扩展它。

```
func main() {
	array := [6]int{0, 1, 2, 3, 4, 5}
	slice := array[1:3] // [1 2]
	slice = slice[:len(slice)+1] // [1 2 3]
}
```

只要新长度不超过 slice 的容量，这个方法就有效。

## Slice 如何分配

通常，函数中任何动态的或大小未知的东西最终都会落到堆上。

所以你可能会想，slice 也总是分配在堆上，对吧？

实际上不是。认为 slice 总是分配在堆上是个误解。我们需要分开考虑两件事：slice 本身（也就是 slice header）和底层数组。

***1. 第一种情况：slice 与它的底层数组都分配在栈上。***

```
func doSomething() {
	a := byte(1)
	println("a's address:", &a)

	s := make([]byte, 1)
	println("slice's address:", &s)
	println("underlying array's address:", s)
}

// Output:
// a's address: 0x1400004e71e
// slice's address: 0x1400004e720
// underlying array's address: [1/1]0x1400004e71f
```

逃逸分析告诉我们：*「make([]int, 1) does not escape」*。

从输出也能看出，局部变量 `a`、slice `s` 以及底层数组 `s.array` 都分配在栈上，它们的地址彼此很接近。

slice 本身很好理解，对吧？

它就是一个 3 字段的简单 struct，所以通常分配在栈上，除非你做了让 slice 本身活过函数生命周期的事。

而底层数组更可能落到堆上，因为它是动态创建的——要么是你分配带一定元素数量的 slice 时，要么是 slice 增长需要更多空间时。

*「但上面例子里底层数组为什么分配在栈上？」*

底层数组的大小在编译期就是已知的，所以 Go 可以优化分配，把它放在栈上。

不过我们再看另一个例子。

***2. 第二种情况：底层数组起初在栈上，之后增长到堆上。***

```
func main() {
	slice := make([]int, 0, 3)
	println("slice:", slice, "- slice addr:", &slice)

	slice = append(slice, 1, 2, 3)
	println("slice full cap:", slice)

	slice = append(slice, 4)
	println("slice after exceed cap:", slice)
}

// Output:
// slice: [0/3]0x1400004e720 - slice addr: 0x1400004e738
// slice full cap: [3/3]0x1400004e720
// slice after exceed cap: [4/6]0x14000016210
```

注意当 slice 超出容量时，底层数组的地址发生了剧烈变化，从 `0x1400004e720` 变成 `0x14000016210`。

此时它已经不在我们的 goroutine 栈上了。

这就是为什么预设容量是个好主意，可以避免不必要的堆分配。即使在编译期不知道确切大小，给 slice 一个估算容量也比留成零要好。

人们常常以为 slice 增长很快、不是什么大事。

但如果它处在热路径上，那确实会增加开销（分配新内存、搬移数据等），不仅对运行时，对 GC 也是如此。

***3. 第三种情况：底层数组分配在堆上。***

即使你预定义了编译期已知的容量，仍有一些情形会让底层数组落到堆上。

其中一种发生在使用 `make()` 函数、且容量超过 64 KB 时：

```
func main() {
	sliceA := make([]byte, 64 * 1024)
	println("sliceA address:", &sliceA)
	println("sliceA:", sliceA)

	sliceB := make([]byte, 64 * 1024 + 1)
	println("sliceB address:", &sliceB)
	println("sliceB:", sliceB)
}

// Output:
// sliceA address: 0x1400019ff30
// sliceA: [65536/65536]0x1400018ff18
// sliceB address: 0x1400019ff18
// sliceB: [65537/65537]0x14000102000
```

这里，`sliceA` 的底层数组分配在栈上，与 `sliceA` 的地址正好相距 64 KB。而 `sliceB` 的底层数组则分配在堆上。

我们看看这种情况下的逃逸分析说什么：

```
make([]byte, 65536) does not escape
make([]byte, 65537) escapes to heap
```

这说明 `sliceB` 的**底层数组**分配在堆上，但 slice header 本身不是。我们怎么知道的？如果 slice header 变量 `sliceB` 搬到了堆上，逃逸分析会给出类似 *「moved to heap: sliceB」* 的信息。

而强制底层数组分配在堆上也相当容易，任何在编译期动态的大小都会落到那里。

```
func arrayOnHeap(n int) {
	slice := make([]int, n)
	println("slice:", slice, "- slice addr:", &slice)
}
```

因为栈大小是在编译期确定的，而 slice 底层数组的大小是 `n`（运行时才确定），它必定在堆上。

那么，这些情况下我们该怎么做才能避免堆分配？

大多数情况下，很难在编译期估算 slice 的大小，所以你无法完全避免第一次堆分配。

不过，你可以在运行时用已知容量的 `make()` 来降低后续额外堆分配的概率。

使用 `sync.Pool` 是个好选择，因为我们可以为相同用途复用 slice 的底层数组，并期望任务大小相同。在把 slice 放回池之前，把它的长度设为 0（`slice = slice[:0]`），这样下次你就可以自然地使用 `append()`。

有一篇文章：[Go sync.Pool and the Mechanics Behind It](https://victoriametrics.com/blog/go-sync-pool/)，你可能会感兴趣。

```
     slice header（栈上）
     ┌──────────┬─────┬─────┐
     │  array   │ len │ cap │
     └────┬─────┴─────┴─────┘
          │
          ▼
     底层数组（栈或堆）
     ┌────┬────┬────┬────┬────┬────┐
     │ 0  │ 1  │ 2  │ 6  │ 4  │ 5  │
     └────┴────┴────┴────┴────┴────┘
          ▲
          └── slice = array[1:3:4]，len=2、cap=3
              append 未超 cap：原地写入 array[2]
              append 超 cap：另建数组再复制（地址变化）
```

上图把「header 在栈、数据在堆」的分层关系与 append 的两种路径放在一起对照。

> 💡 **译注**：`make([]T, len, cap)` 的三参数切片语法常被误认为只是「写法啰嗦」。它真正的价值在于**限制 cap 从而阻止 append 覆写原数组**：`array[1:3]` 的 cap 会一直延伸到数组末尾，因此在它上面 append 会直接改写 `array[3]` 等位置，造成不易发现的副作用；写成 `array[1:3:3]`（或 `array[1:3:4]` 这种受控值）就能让第一次 append 触发复制、与原数组脱钩。这个技巧在把子切片交给下游代码时尤其重要。

## 保持联系

嗨，我是 Phuong Le，VictoriaMetrics 的一名软件工程师。上面的写作风格侧重于清晰与简洁，以易于理解的方式解释概念，即使它并不总是与学术上的严谨完全对齐。

如果你发现任何过时内容，或有任何问题，欢迎随时联系我。你可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

相关文章：

- [Golang Series at VictoriaMetrics](https://victoriametrics.com/categories/go-@-victoriametrics)
- [Go I/O Readers, Writers, and Data in Motion.](https://victoriametrics.com/blog/go-io-reader-writer/)
- [Go Defer: From Basic To Traps](https://victoriametrics.com/blog/defer-in-go/)
- [Go Maps Explained: How Key-Value Pairs Are Actually Stored](https://victoriametrics.com/blog/go-map/)
- [Go Sync Mutex: Normal and Starvation Mode](https://victoriametrics.com/blog/go-sync-mutex/)
- [How Go Arrays Work and Get Tricky with For-Range](https://victoriametrics.com/blog/go-array/)
- [Inside Go's Unique Package: String Interning Simplified](https://victoriametrics.com/blog/go-unique-package-intern-string/)
- [Vendoring, or go mod vendor: What Is It?](https://victoriametrics.com/blog/vendoring-go-mod-vendor/)

## 我们是谁

如果你想监控你的服务、追踪指标、了解一切运行状况，可以看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它是一种快速、**开源**且节省成本的观察基础设施的方式。

而我们是 Gophers，一群热爱研究、实验并分享 Go 及其生态知识的爱好者。

- [go](https://victoriametrics.com/blog/tags/go/)
- [golang](https://victoriametrics.com/blog/tags/golang/)
- [slice](https://victoriametrics.com/blog/tags/slice/)

---

## 总结

**关键结论**

- 这里我们有 2 个元素 [1, 2]
- 让我展示 3 种方法，通过查看 slice 的内部表示来找出它的起点
- 如果 slice 的容量大于 0，函数返回指向 slice 第一个元素的指针（本例中是 array[1]）

**行文脉络**

- Slice 的结构
- Slice 如何增长
- Slice 如何分配
- 保持联系
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
