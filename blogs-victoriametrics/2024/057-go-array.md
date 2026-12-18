# Go 数组是如何工作的，以及 for-range 的坑

> 原文标题：How Go Arrays Work and Get Tricky with For-Range
> 原文链接：https://victoriametrics.com/blog/go-array/
> 发布日期：2024-08-02

---


## 核心要点

- 每个元素的地址彼此相差 1 个字节，因为我们的元素类型是 byte
- 有意思的是：当我们创建的数组元素少于 4 个时，Go 会生成逐个把值放进数组的指令
- 截至 Go 1.23，如果变量（不只是数组）的大小超过常量 MaxStackVarSize（目前是 10 MB），它就会被认为太大、不适合栈分配，从而逃逸到堆上
- 内存中的 Array [5]byte{0, 1, 2, 3, 4}
- 这张图恰好展示了 array 在栈中长什么样，从 arr[4] 到 arr[0]

## 导读

经典的 Golang array 与 slice 看起来相当直白。array 是固定大小的，slice 是动态的。但我得告诉你，Go 表面上看似简单，底层却有很多东西在运转。（全文分 6 个小节展开。）

---

一如既往，我们从头开始，然后稍微深入一点。别担心，从不同角度看，array 会变得相当有意思。

我们会在下一部分讲 slice，~~等它写好我就放到这里~~，它已经发布了：[Slices in Go: Grow Big or Go Home](https://victoriametrics.com/blog/go-slice/)。

## 什么是数组？

Go 中的 array 与其他编程语言中的很像。它们有固定大小，并在连续的内存位置存储相同类型的元素。

这意味着 Go 可以快速访问每个元素，因为元素的地址是根据数组起始地址与元素索引计算出来的。

```
func main() {
	arr := [5]byte{0, 1, 2, 3, 4}
	println("arr", &arr)

	for i := range arr {
		println(i, &arr[i])
	}
}

// arr 0x1400005072b
// 0 0x1400005072b
// 1 0x1400005072c
// 2 0x1400005072d
// 3 0x1400005072e
// 4 0x1400005072f
```

这里有几点值得注意：

- 数组 `arr` 的地址与第一个元素的地址相同。
- 每个元素的地址彼此相差 1 个字节，因为我们的元素类型是 `byte`。

![Array [5]byte{0, 1, 2, 3, 4} in memory](/blog/go-array/array-5-bytes.webp)

内存中的 Array [5]byte{0, 1, 2, 3, 4}

仔细看这张图。

我们的栈是从高地址向低地址向下生长的，对吧？这张图恰好展示了 array 在栈中长什么样，从 `arr[4]` 到 `arr[0]`。

那么，这是否意味着只要知道第一个元素（或整个数组）的地址与元素大小，我们就能访问数组的任意元素？我们用 `int` 数组和 `unsafe` 包试试：

```
func main() {
	a := [3]int{99, 100, 101}

	p := unsafe.Pointer(&a[0])

	a1 := unsafe.Pointer(uintptr(p) + 8)
	a2 := unsafe.Pointer(uintptr(p) + 16)

	fmt.Println(*(*int)(p))
	fmt.Println(*(*int)(a1))
	fmt.Println(*(*int)(a2))
}

// Output:
// 99
// 100
// 101
```

我们取得第一个元素的指针，然后通过加上 int 大小（在 64 位架构上是 8 字节）的倍数，算出后续元素的指针，再用这些指针访问并把它们转回 int 值。

![Array [3]int{99, 100, 101} in memory](/blog/go-array/array-3-ints.webp)

内存中的 Array [3]int{99, 100, 101}

这个例子只是出于教学目的，拿 `unsafe` 包直接访问内存玩玩。不理解后果的情况下，不要在生产环境这么做。

另外，类型 T 的数组本身并不构成一个类型；只有**指定了长度与元素类型 T** 的数组才算一个类型。我的意思是：

```
func main() {
    a := [5]byte{}
    b := [4]byte{}

    fmt.Printf("%T\n", a) // [5]uint8
    fmt.Printf("%T\n", b) // [4]uint8

    // cannot use b (variable of type [4]byte) as [5]byte value in assignment
    a = b 
}
```

尽管 `a` 和 `b` 都是 byte 数组，Go 编译器仍把它们看作完全不同的类型，`%T` 的输出把这一点说得很清楚。

下面是 Go 编译器内部如何看待它（src/cmd/compile/internal/types2/array.go）：

```
// An Array represents an array type.
type Array struct {
	len  int64
	elem Type
}

// NewArray returns a new array type for the given element type and length.
// A negative length indicates an unknown length.
func NewArray(elem Type, len int64) *Array { return &Array{len: len, elem: elem} }
```

数组的长度被「编码」在类型自身里，所以编译器能从类型得知数组长度。试图把一种大小的数组赋值给另一种，或比较它们，都会产生类型不匹配错误。

## 数组字面量

在 Go 中有很多种初始化数组的方式，其中一些在真实项目里可能很少用到：

```
var arr1 [10]int // [0 0 0 0 0 0 0 0 0 0]

// With value, infer-length
arr2 := [...]int{1, 2, 3, 4, 5} // [1 2 3 4 5]

// With index, infer-length
arr3 := [...]int{11: 3} // [0 0 0 0 0 0 0 0 0 0 0 3]

// Combined index and value
arr4 := [5]int{1, 4: 5} // [1 0 0 0 5]
arr5 := [5]int{2: 3, 4, 4: 5} // [0 0 3 4 5]
```

上面所做的（除了第一个）既是定义、也是初始化它们的值，这被称为「composite literal」（复合字面量）。这个术语也用于 slice、map 与 struct。

有意思的是：当我们创建的数组元素少于 4 个时，Go 会生成逐个把值放进数组的指令。

所以当我们写 `arr := [4]int{1, 2, 3, 4}` 时，实际发生的是：

```
arr := [4]int{}
arr[0] = 1
arr[1] = 2
arr[2] = 3
arr[3] = 4
```

这种策略叫 [local-code initialization](https://github.com/golang/go/blob/45d3d10071830052b45a3299c26a1849a0c0c856/src/cmd/compile/internal/walk/complit.go#L178)。这意味着初始化代码是在特定函数的范围内生成并执行的，而不是作为全局或静态初始化代码的一部分。

等你读了下面另一种初始化策略，就会更清楚——那种方式不会像这样把值逐个放进数组。

*「那超过 4 个元素的数组呢？」*

编译器会在二进制中为该数组创建一份静态表示，这被称为「static initialization」策略。

这意味着数组元素的值被存放在二进制的只读段中。这份静态数据在编译期生成，值被直接嵌入二进制。如果你好奇 `[5]int{1,2,3,4,5}` 在 Go 汇编中长什么样：

```
main..stmp_1 SRODATA static size=40
	0x0000 01 00 00 00 00 00 00 00 02 00 00 00 00 00 00 00  ................
	0x0010 03 00 00 00 00 00 00 00 04 00 00 00 00 00 00 00  ................
	0x0020 05 00 00 00 00 00 00 00                          ........
```

虽然不容易直接看出数组的值，但我们仍能从中获得一些关键信息。

我们的数据存放在 `stmp_1` 中，它是只读静态数据，大小为 40 字节（每个元素 8 字节），而这份数据的地址被硬编码在二进制里。

编译器生成引用这份静态数据的代码。应用运行时可以直接使用这份预初始化的数据，无需额外代码来设置数组。

```
const readonly = [5]int{1, 2, 3, 4, 5}

arr := readonly
```

*「那一个 5 元素、但只初始化 3 个的数组呢？」*

问得好，`[5]int{1,2,3}` 这个字面量属于第一类，Go 会逐个把值放进数组。

在讨论数组的定义与初始化时，还应该提到：并非每个数组都分配在栈上。如果它太大，就会被移到堆上。

但你可能会问，多大算「太大」？

截至 Go 1.23，如果变量（不只是数组）的大小超过常量 `MaxStackVarSize`（目前是 10 MB），它就会被认为太大、不适合栈分配，从而逃逸到堆上。

```
func main() {
	a := [10 * 1024 * 1024]byte{}
	println(&a)

	b := [10*1024*1024 + 1]byte{}
	println(&b)
}
```

在这个场景中，`b` 会移到堆上，而 `a` 不会。

## 数组操作

数组的长度编码在类型自身里。虽然数组没有 `cap` 属性，我们仍然可以取到它：

```
func main() {
    a := [5]int{1, 2, 3}
    println(len(a)) // 5
    println(cap(a)) // 5
}
```

容量等于长度，毫无疑问，但最重要的是我们在编译期就知道这一点，对吧？

所以 `len(a)` 对编译器来说没意义，因为它不是运行时属性，Go 编译器在编译期就知道这个值。Go 抓住这个关键点，在后台把它变成一个常量。Go 编译器看到的是：

```
func main() {
    a := [5]int{1, 2, 3}
    println(5) 
    println(5)
}
```

切片（slicing）是从数组取得 slice 的方式，其完整形式由语法 `[start:end:capacity]` 表示。通常你会看到它的变体：`[start:end]`、`[:end]`、`[start:]`、`[:]`。

`start` 是要包含进新 slice 的第一个元素的索引（含），`end` 是要从新 slice 中排除的最后一个元素的索引（不含），`capacity` 是一个可选参数，用于指定新 slice 的容量。

我们先忽略 `capacity`，它会在 slice 那篇里完整解释。

```
func main() {
    a := [5]int{0, 1, 2, 3, 4}

    // new slice from a[1] to a[3-1]
    b := a[1:3]  // [1 2]

    // new slice from a[0] to a[3-1]
    c := a[:3] // [0 1 2]

    // new slice from a[1] to a[5-1]
    d := a[1:] // [1 2 3 4]
}
```

编译器会求值切片索引（start、end 与 capacity），以确定新 slice 的边界。

Array slicing example

如果任一索引缺失，其默认值为：

- `start` 默认 0。
- `end` 默认为原 slice 或数组的长度。
- `capacity` 默认为原 slice 的容量，或原数组的长度。

*「那新 slice 的长度与容量呢？」*

新长度由 end 索引减去 start 索引得到；新容量由 capacity 参数（如果提供）或原容量减去 start 索引得到。

当我们写 `b := a[1:3]` 时，实际发生的是：

```
b.array = &a[1]
b.len = 3-1
b.cap = 5-1
```

至于指定 end 索引越界时的 panic：因为 end 是不包含的，我们可以把它指定为等于原数组的长度：

```
func main() {
    a := [5]int{1, 2, 3, 4, 5}
    b := a[4:5] // [4] 
}
```

但是，我们能像 `a[5:]` 这样把 `start` 指定为 5 吗？读下去之前先猜一猜。

```
func main() {
    a := [5]int{1, 2, 3, 4, 5}
    b := a[5:] // []
}
```

这可能令人意外，答案是可以。

我们创建的是一个空 slice，既没有长度也没有容量。所以，切片边界检查的一般规则是：`0 <= start <= end <= cap <= real capacity`。

*「但 b 底层的数组指向的是 a[5]，那不是越界了吗？」*

不是，Go 对此有特殊规则处理。底层数组仍指向 `a[0]`，只是这个 slice `b` 没有用。

## 数组是值，是原始的值

在其他一些语言里，数组变量基本上是指向数组第一个元素的指针。当你把数组传给函数时，实际传的是指针而不是整个数组。因此在函数内修改数组元素会影响原数组。

相反，Go 把数组当作值类型。这意味着 Go 中的数组变量代表整个数组，而不只是对第一个元素的引用——尽管打印 `&a` 得到的地址与 `&a[0]` 相同。

在 Go 中把数组传给函数时，整个数组会被复制：

```
func doSomething(a [5]byte) {
    a[0] = 1
}

func main() {
    a := [5]byte{}
    doSomething(a)
    fmt.Println(a)
}

// [0 0 0 0 0]
```

输出符合预期，因为我们改的是被复制的数组，而不是原数组。

*「这不低效吗？总是复制。」*

只有当你把一个很大的数组传给函数、并且 benchmark 或 profiler 表明它确实是瓶颈时，才叫低效。否则我们照常传数组就好。

当你在数组上循环时，有个棘手的地方，尤其是用 for-range 循环。先看一个简短例子：

```
func main() {
	a := [3]int{1, 2, 3}
	b := [3]int{4, 5, 6}

	for i, v := range a {
		if i == 1 {
			a = b
		}
		fmt.Println(v)
	}
}
```

这段代码里，`a` 和 `b` 都是 `[3]int`，所以可以互相赋值，但我们在循环中直接执行了 `a = b`。

那么你猜输出是什么？我给了三个选项：1 2 3、1 5 6，或 1 2 6。

当我们迭代到索引 1 时立即改变了数组，所以输出应该是 1 2 6，因为 `v` 在我们赋值之前已经求值为 2。出乎意料的是，输出是 1 2 3，就像什么都没发生一样。那么，到底是变了，还是我们的赋值没有效果？

*「哦，循环内部用的 arr 是原 arr 的副本，对吧？」*

思路不错，但这只是真相的一半。让我解释剩下的部分。

Go 确实做了复制，但这份复制对我们隐藏，只有 `v` 能看到那个被复制的数组。我们在循环里使用的数组 `a` 仍是原来的 `a`，如果你在循环后打印它，会得到 `[4 5 6]`，我们可以设想另一种情形，如下图所示：

Array with for-range

Go 看到的是这样：

```
func main() {
	a := [3]int{1, 2, 3}
	b := [3]int{4, 5, 6}

    a1 := a
	for i, v := range a1 {
		if i == 1 {
			a = b
		}
		fmt.Println(v)
	}
}
```

明白了吗？只有 `v` 看到 `a1`，而这对我们用户视角是隐藏的。即使你在循环里不对 `a` 做任何赋值或修改，这也会发生。

这意味着它运作起来就像按值传递。如果我们的数组远不止几个元素，这样复制会很没效率，Go 团队已经为此做了优化——允许 for-range 一个指向数组的指针。

```
func main() {
	a := [3]int{1, 2, 3}
	b := [3]int{4, 5, 6}

	for i, v := range &a {
		if i == 1 {
			a = b
		}
		fmt.Println(v)
	}
}
```

现在输出是 1 2 6，正如我们最初预期的那样。

但这里的关键收获不是鼓励你在循环里修改数组——我不建议这么做。而是要说明 Go 支持 for-range 一个指向数组的指针，却不支持指向 slice 的指针。现在你知道为什么了。

下图示意 for-range 数组时的复制语义：

```
   arr := [3]int{1, 2, 3}

   ┌───────────────────────────────┐
   │  arr（栈上/原始值）             │  [1, 2, 3]
   └───────────────┬───────────────┘
                   │  for-range 时整体复制（编译期隐藏）
                   ▼
   ┌───────────────────────────────┐
   │  a1（range 迭代用的副本）       │  [1, 2, 3]
   └───────────────┬───────────────┘
                   │ 逐个取值赋给 v
                   ▼
        i=0  v=1       循环体里 a = b（改的是原 arr）
        i=1  v=2       ── 但 a1 不受影响
        i=2  v=3
                        ⇒ 输出 1 2 3，而不是 1 2 6

   写成 for i, v := range &arr 时不再复制
                        ⇒ 输出 1 2 6
```

> 💡 **译注**：文中 `a[5:]` 不 panic 而 `a[6:]` 会 panic，原因在于切片边界检查用的是 `cap`（对数组而言就是长度）而不是「最后一个有效索引 + 1」之外的更大值。`start <= cap` 是允许的，因为结果只是一个 `len=0` 的空 slice，其 `array` 字段仍指向原数组起始地址（`&a[0]`），不会真正解引用越界地址——这也是为什么它安全。

## 保持联系

嗨，我是 Phuong Le，VictoriaMetrics 的一名软件工程师。上面的写作风格侧重于清晰与简洁，以易于理解的方式解释概念，即使它并不总是与学术上的严谨完全对齐。

如果你发现任何过时内容，或有任何问题，欢迎随时联系我。你可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

相关文章：

- [Golang Series at VictoriaMetrics](https://victoriametrics.com/categories/go-@-victoriametrics)
- [Go I/O Readers, Writers, and Data in Motion.](https://victoriametrics.com/blog/go-io-reader-writer/)
- [Slices in Go: Grow Big or Go Home](https://victoriametrics.com/blog/go-slice/)
- [Go Defer: From Basic To Traps](https://victoriametrics.com/blog/defer-in-go/)
- [Go Sync Mutex: Normal and Starvation Mode](https://victoriametrics.com/blog/go-sync-mutex/)
- [Go Maps Explained: How Key-Value Pairs Are Actually Stored](https://victoriametrics.com/blog/go-map/)
- [Inside Go's Unique Package: String Interning Simplified](https://victoriametrics.com/blog/go-unique-package-intern-string/)
- [Vendoring, or go mod vendor: What is it?](https://victoriametrics.com/blog/vendoring-go-mod-vendor/)

## 我们是谁

如果你想监控你的服务、追踪指标、了解一切运行状况，可以看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它是一种快速、**开源**且节省成本的观察基础设施的方式。

而我们是 Gophers，一群热爱研究、实验并分享 Go 及其生态知识的爱好者。

- [go](https://victoriametrics.com/blog/tags/go/)
- [golang](https://victoriametrics.com/blog/tags/golang/)
- [array](https://victoriametrics.com/blog/tags/array/)
- [slice](https://victoriametrics.com/blog/tags/slice/)
- [for-range](https://victoriametrics.com/blog/tags/for-range/)

---

## 总结

**关键结论**

- 每个元素的地址彼此相差 1 个字节，因为我们的元素类型是 byte
- 有意思的是：当我们创建的数组元素少于 4 个时，Go 会生成逐个把值放进数组的指令
- 截至 Go 1.23，如果变量（不只是数组）的大小超过常量 MaxStackVarSize（目前是 10 MB），它就会被认为太大、不适合栈分配，从而逃逸到堆上

**行文脉络**

- 什么是数组？
- 数组字面量
- 数组操作
- 数组是值，是原始的值
- 保持联系
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
