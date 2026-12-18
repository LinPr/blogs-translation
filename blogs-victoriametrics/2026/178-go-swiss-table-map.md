# Go 内置 map 如何用 Swiss Table 工作

> 原文标题：How Go's Built-in Map Works with Swiss Tables
> 原文链接：https://victoriametrics.com/blog/go-swiss-table-map/
> 发布日期：2026-09-03

---


## 核心要点

- 查找必须先加载溢出指针，才能找到并检查下 8 个槽位
- 8 个存放键值条目的槽位
- 8 个控制字节（control byte），每个槽位一个。Go 把这 8 个字节一起存在一个 uint64 里
- 一旦 table 长到 1024 个槽位，它也不会等到每个槽位都存了条目，才拆分成 2 个 table
- 1. 一个从 group 3 开始的新 key 必须穿过这 3 个 group，才能用上 group 6

## 导读

我们之前已经写过 Go map 以及它旧的运行时实现：[Go Map 详解：键值对到底是怎么存的](https://victoriametrics.com/blog/go-map/)。Go 1.24 用基于 Swiss Table 的设计替换了那套实现，所以是时候更新一下了。（全文分 5 个小节展开。）

---

你不需要回头去读那篇旧文。我们会一步一步讲清新的运行时内部细节，并在需要时引入每个概念。

*Go 官方博客也有一篇很好的文章 [Faster Go maps with Swiss Tables](https://go.dev/blog/swisstable)，它讲得更深、也默认读者有更多背景知识。我们走另一条路线：同样讲这套实现，但更循序渐进、更偏可视化，让你的大脑可以稍微放松一点，同时仍然看懂 Go 在做什么。*

## 运行时里，map 到底是什么？

我们先从「map 是什么」开始。

```
m := make(map[string]int)
```

`make` 初始化这个 map。`map[string]int` 是语言层面的类型，它告诉我们这张 map 用 string 作 key、用整数作 value。在这个类型之下，`m` 的运行时表示其实是一个指向 `internal/runtime/maps.Map` 的指针。

```
type Map struct {
	used uint64
	seed uintptr

	dirPtr unsafe.Pointer
	dirLen int
	...
}
```

用 `println` 就能很轻松地观察这个指针：

```
m := make(map[string]int)
m2 := m

println(m)  // 0x14000122000
println(m2) // 0x14000122000
```

把 `m` 复制给另一个 map 变量，复制的是这个指针，所以两个变量指向同一个运行时 `Map`、同一批条目。

复制 map 变量让 m 与 m2 指向同一个运行时 Map。

最上面这两个字段描述的是 map 本身，而不是存放条目的存储。

```
type Map struct {
	used uint64
	seed uintptr
	...
}
```

`used` 记录当前存了多少条目。因为 Go 确切知道去哪里找条目数量，所以当你写 `len(m)` 时，Go 把这次调用替换成对 `Map` 第一个字段的访问，并转成 `int`。这就是 `len(m)` 是 O(1)、而不是扫描整张 map 的原因。

`seed` 是个有趣的字段，它让不同的 map 把相同的 key 分布到不同位置。Go 为每张 map 用随机数初始化这个字段。

当两张 map 用不同 seed 时，相同条目会被排到不同位置。

*上图只是为了讲解而做的简化表示，真实数据结构更复杂。*

当 Go 对 key 做哈希以确定它存在哪里时，会同时使用 key 与该 map 的 `seed` 来计算哈希。每张 map 拿到自己的 seed，所以同一个 key 在两张 map 里可以算出不同的哈希值，最终落在不同的存储位置。

### 存储布局

Go **并不是**对每张 map 都用同一套存储布局。布局会随 map 存储的键值对数量而变化。

在深入细节之前，先剧透一下三种主要形态下 map 长什么样：

随着条目增多，map 会增加 table 与 directory。

这里已经能看到数据结构的三大组成部分：一个 **directory**、一个或多个 **table**，以及每个 table 内部的 **group**。group 是最小存储单元，Go 把键值对存在这里。

### Group

我们先从一张只需要 1 个 group 就能存下所有键值对的小 map 开始。一个 group 最多存 8 对，所以这张 map 还不需要 directory 或 table。此时 `dirPtr` 直接指向这个 group。

group 是 Go 的 Swiss Table 实现一次检查的最小存储块。每个 group 包含：

- 8 个存放键值条目的槽位。
- 8 个控制字节（control byte），每个槽位一个。Go 把这 8 个字节一起存在一个 `uint64` 里。

group 把每个控制字节与其下方的键值槽位配对。

group 的具体类型取决于 map 的 key 与 value 类型，所以编译器会为每种 map 类型生成一个内部匿名结构体。概念上，`map[string]int` 的布局是这样的：

```
type group struct {
	ctrl uint64

	slots [8]struct {
		key  Key
		elem Elem
	}
}
```

Go 还在测试一种新的 group 布局，把 key 与 value 数组分开存放，以提升 key 查找的局部性并消除重复的对齐填充，详见[分组布局拆分](#the-split-group-layout)一节。

#### 控制字节与控制字

先看 group 的最上面一行：这 8 个控制字节。它们合起来构成一个 8 字节的**控制字（control word）**。

每个控制字节描述它正下方的槽位，所以控制字节 0 属于槽位 0，控制字节 1 属于槽位 1，一直对应到槽位 7。

但这些字节是从哪来的？

Go 用 `Map` 里的 `seed` 对 key 做哈希，然后把哈希分成两部分。在多数 64 位目标平台上，高 57 位叫 **H1**，低 7 位叫 **H2**。假设还有另一个 key `"cow"`，在我们的示意图里它产生的 H2 是 `42`：

一个 64 位哈希包含 H1 与 7 位的 H2。

在 32 位目标（以及 Wasm）上，Go 使用 32 位哈希布局。本文余下部分按 64 位布局讲。

H1 是 Go 用来决定「从 map 存储的何处开始搜索」的那部分哈希。小 map 只有 1 个 group，没得选。我们先把它放在一边，等 map 长大再说。

H2 是存在某个存活槽位上方的控制字节里的那部分。

但控制字节有 8 位，而 H2 只用 7 位，还剩 1 位。Go 用这最高位来区分「槽位里是存活条目」与「特殊状态」。如果这一位是 `0`，低 7 位就是 H2；如果这一位是 `1`，整个控制字节就表示 `empty` 或 `deleted`：

控制字节表示存活、空或已删除的槽位。

当槽位里是键值条目时，最高位为 `0`，低 7 位是 H2。H2 `42` 的二进制是 `0101010`，所以 `"cow"` 的完整控制字节是 `00101010`。

当最高位为 `1` 时，控制字节存的是特殊值而不是 H2。空槽位用 `10000000`；已删除槽位用 `11111110`，也叫**墓碑（tombstone）**。两种状态都没有存活键值条目，但查找可以在 `empty` 处停下，遇到 `deleted` 则必须继续。这个区别我们在[删除](#deletion)一节再展开。

有了这套布局，控制字节让 Go 在读取槽位中的完整 key 之前就能回答两个问题：

- 这个槽位是存活条目，还是 `empty` / `deleted`？
- 如果槽位是存活条目，它的 key 有可能是我们要找的那个吗？

现在回到上面的原始 group：

group 把每个控制字节与其下方的键值槽位配对。

接下来，给产生 H2 `42` 的 `"cow"` 赋一个值：

```
m["cow"] = 4
```

在存 `"cow"` 之前，Go 必须知道这次赋值是更新已有 key 还是新增一个。它用 H2 找出可能已经存着这个 key 的槽位，然后用完整 key 的相等性检查逐个确认。

- `"cow"` 的 H2 是 `42`，而 `"dog"` 的控制字节里正好也存着这个值。
- Go 随后用相等性检查（`==`）比较完整 key，但 `"dog"` 不等于 `"cow"`。
- 没有其他控制字节包含 H2 `42`，所以 Go 知道这次赋值是在新增 key。

map 选中 group 里第一个空槽位——也就是槽位 2——把 `"cow"` 与 `4` 写进去，然后把 H2 `42` 写进它正上方的控制字节 2：

Cow 用第一个空槽位，并在它上方存 H2 42。

现在 group 里有两个控制字节都带 H2 `42`：一个在 `"dog"` 上方，一个在 `"cow"` 上方。假设之后我们给 `"cow"` 再赋一个值：

```
m["cow"] = 5
```

在更新值之前，Go 必须先找到已有的 key。它从哈希里取出 H2 `42`，并与 group 里 8 个控制字节**一次性**比较：

H2 42 把 dog 与 cow 选为候选 key。

Go 不会逐个访问 8 个槽位、分别把 H2 与每个控制字节比较。在 AMD64 上，Go 用 SIMD 指令同时把 H2 `42` 与那 8 个控制字节比较。

SIMD 让 CPU 对多个字节值并行施加同一次比较。在 AMD64 上，结果是一个打包的位图，每个槽位对应一位：

一次控制字比较产生候选位图。

在我们的 group 里，槽位 0 与 2 的位被置上，因为这两个控制字节都含 `42`。其余位为 0，从而在不读取完整 key 的情况下把另外 6 个槽位屏蔽掉。

其他架构用 64 位控制字上的算术与位运算得到同样的候选掩码，只是每个槽位用一个字节表示结果，而不是打包进 8 位。

随后 Go 从槽位 0 与 2 读出完整 key，与 `"cow"` 比较。`"dog"` 通不过相等性检查（`==`），而 `"cow"` 匹配，于是这次赋值更新了 `"cow"` 存的值。

### Table

一个 group 只有 8 个槽位，所以如果我们继续添加超过容量的键值对，Go 就需要另一种存储结构。

Go 把 group 数量从 1 翻倍到 2，并引入一种叫 **table** 的新结构来管理它们。它把已有的 8 个条目从那个小 group 搬进 table，在 2 个 group 之间重新分配，然后存下新条目。

第 9 个条目把「一个 group」变成了「含两个 group 的 table」。

table 是一张完整的 Swiss Table，它拥有一个或多个 group：

```
type table struct {
	used       uint16
	capacity   uint16
	growthLeft uint16
	...

	groups groupsReference
}
```

我们的第一个 table 有 `capacity = 16`、`used = 9`，以及 2 个 group：

- `groups` 指向包含这些 group 的连续内存分配。
- `capacity` 统计这些 group 的全部槽位。
- `used` 统计这个 table 里的存活条目。

那么，为什么第一个 group 里已有的键值对需要重新分配？Go 又怎么知道每一对应该去 2 个 group 中的哪一个？

让我介绍 H1——它正是为此而生。Go 用 H1 计算每个 key 的起始 group：

```
starting group = H1 % number of groups
```

由于这个 table 有 2 个 group，`% 2` 只需要 H1 的最低位。当我们把 H1 的最高位写在左边时，最低位就是最右边那一位，紧挨着原始哈希里的 H2。

例如，假设 `"cow"` 的 H1 末位是 `0`，而 `"dog"` 的 H1 末位是 `1`：

H1 的最低位把条目分配到两个 group。

因为 group 数量变了，Go 对每个已有 key 重新跑这个计算。有些键值对被插进新的 group 0，另一些被插进新的 group 1。

这个计算只给我们**起始** group。让我们换一张 16 槽位、10 个存活条目的 map，看看为什么这一点重要。它的 key 分布不均，导致 group 0 满了而 group 1 还有空槽位：

一个 group 可能已满，另一个却还有空槽位。

这时，另一个 key 可能也把上面那个已经满的 group 0 选为起始 group。Go 不能把它存在那里，于是接着检查 group 1。Go 检查的 group 列表、以及检查它们的顺序，叫作**三角探测序列（triangular probe sequence）**。

三角探测序列是什么？

假设 table 有 8 个 group，H1 为某个 key 选中 group 3 作为起始 group。如果 group 3 没有空槽位，Go 就要检查其他 group。

Go 在 group 之间使用二次探测：从 group 3 出发，依次偏移 `+1`、`+2`、`+3`，并环绕整张 table。得到的序列是 `3, 4, 6, 1, 5, 2, 0, 7`。

八个 group 的三角探测序列。

累计偏移是 `0, 1, 3, 6, 10, ...`，也就是三角数，这正是名字的来源。因为 group 数量是 2 的幂，Go 在序列重复之前会**恰好访问每个 group 一次**。

那为什么不干脆每次都检查下一个 group：`3, 4, 5, 6, 7, 0, 1, 2`？

设想 group 3、4、5 已经满了：

1. 一个从 group 3 开始的新 key 必须穿过这 3 个 group，才能用上 group 6。
2. 从 group 4 或 5 开始的新 key 也会到达 group 6，因为它们前面的 group 都满了。
3. 当 group 6 也满时，这些新插入会继续涌向 group 7。

随着时间推移，这块「满区」会朝一个方向不断扩张，Go 插入一个从这块区域内部起始的新 key 时，要检查的 group 越来越多。这就是**聚集（clustering）**。

三角序列避免了总是把这些 key 推进相邻的下一个 group。它的跳跃越来越大：检查完 group 3 与 4 后跳到 group 6，再跳到 group 1，再跳到 group 5。这把冲突分散到整张 table 上，而不是延长同一块满区。在 group 内部，Go 仍然一次性检查全部 8 个槽位。

当小 map 变成「table 支撑的 map」时，`Map` 里的存储指针也会变化。`dirPtr` 不再直接指向一个 group，而是指向一个单元素数组，该元素再指向 table。

运行时就叫这个指针数组为 **directory**。下面是这张 10 条目的 map 如何通过它连接到自己的 table：

dirPtr 经 directory 的 0 号条目抵达 table。

上面的 table 从 2 个 group 开始。因为每个 group 有 8 个槽位，这张 table 当前有 16 个槽位。

如果我们继续加 key，Go 可以把它替换成含 4 个 group、然后 8 个、然后 16 个 group 的更大 table，并在需要更多存储时继续翻倍 group 数量。一个 table 最多可长到 128 个 group，也就是最大容量 1024 个槽位：

```
128 groups * 8 slots = 1024 slots
```

如果下一次插入还需要更多存储，Go 就把这个 table **拆分（split）**成 2 个 table。稍后我们会跟着看这个过程。

但在含 1 个 group 的小 map 变成含 2 个 group 的 table 之后，Go 使用的是另一套增长阈值：

- map 不会等到 table 里**所有** group 都填满，才把 group 数从 2 翻倍到 4、从 4 到 8，以此类推。
- 一旦 table 长到 1024 个槽位，它也不会等到每个槽位都存了条目，才拆分成 2 个 table。

普通 table 会在所有槽位用尽**之前**达到插入上限，而这个上限由**负载因子（load factor）**控制。它告诉 Go 这张 table 有多满。Go 在计算中同时计入存活条目与已删除槽位：

```
load = (live entries + deleted slots) / table slots
```

我们的 table 没有已删除槽位，所以 16 个槽位、10 个存活条目时，负载因子是 `10 / 16`，即 `62.5%`。

Go 不允许普通 table 达到 `100%`。它的最大负载因子是 `7 / 8`，即 `87.5%`，意思是平均每 8 个槽位里，存活条目与已删除槽位合计最多占 7 个。这个限制适用于整张 table。

我们会在[为什么是负载因子？](#why-load-factor)一节解释 Go 为什么用 `7 / 8`。

table 的 `growthLeft` 字段跟踪「新 key 在 table 达到该上限之前还能消耗多少个空槽位」。

```
type table struct {
	used       uint16
	capacity   uint16
	growthLeft uint16
	...

	groups groupsReference
}
```

一张 16 槽位、只含存活条目与空槽位的 table，插入上限是 14 个条目，因为 `16 * 7 / 8 = 14`。存下上面那 10 个条目之后，`growthLeft` 为 `4`。

当 table 存到 14 个存活条目时，`growthLeft` 归零。如果还需要一个空槽位来放新 key，那么只要这张 table 的槽位数不足 1024，Go 就把它的 group 数量翻倍。

table 会一直翻倍，直到 1024 个槽位。

每次 table 翻倍 group 数量，Go 都要把这张 table 里所有存活 key 重新哈希一遍，并把全部条目重新分配到新的 group。

含 1024 个槽位的 table 已经拥有 128 个 group 的上限。此时 Go 改为把选中的 table **拆分**成 2 个新 table，各含 128 个 group、1024 个槽位。

为什么不干脆一直往同一张 table 里加 group？

因为每次 table 增长，Go 都需要重新哈希它的已有 key、把条目搬进新 group。如果只有一张大 table，那么一次触发增长的插入就要等所有那些条目搬完。

Go 用多张较小的 table 来避免这个问题。当某张 table 需要更多空间时，Go 只重建那一张 table，其他 table 里的条目原地不动。每张 table 最多 1024 个槽位，这限制了每次重建需要搬多少条目。

这里的**拆分**并不是说 table 总数翻倍。table 数量是逐步增加的，因为只有需要更多空间的那张 table 会拆成 2 张新 table，其他 table 不变。

这次拆分用的是 H1 的**另一端**，而不是选 group 时用的那位。当 group 数量翻倍时，Go 从 H1 的右侧（低位）多用一位，来计算同一张 table 内部的起始 group。

所以当 table 拆分时，Go 从 H1 的左侧（高位）取下一个未使用的位，来在 2 张新 table 之间做选择。

假设 `"dog"` 的 H1 以 `0` 开头，而 `"cat"` 的 H1 以 `1` 开头。`0` 把 `"dog"` 送到 table 0，`1` 把 `"cat"` 送到 table 1：

H1 的最左位把前两张 table 分开。

因此，map 用 seed 重新对 key 做哈希，读取同一个最左 H1 位，把键值对插入选中的新 table。等所有存活条目搬完之后，Go 重试那次触发拆分的插入——和翻倍 group 数量时的做法一样。

### Directory

在深入 directory 之前，先搞清楚它解决什么问题。

#### 重新分配

如果每当一张 table 需要更多存储，Go 就把整张 map 的所有键值对重新分配一遍，那么随着 map 变大，每次增长操作都会越来越贵。所以 Go 只重建需要更多存储的那张 table。

**当一张 table 的 group 数翻倍时，Go 只把那**张** table 里的存活键值对重新分配到新的 group。**

H1 的最左位选 table，最右位选该 table 内的起始 group。

当 group 数量变化时，Go 只改变这张 table 用多少个最右 H1 位来选择 group。

H1 的左右两端分别选 table 与 group。

它不改变「选中这张 table 的最左 H1 前缀」。存在别的 table 里的 key 有不同最左 H1 前缀，因此它仍然选中那张 table，不参与这次重新分配。

**当一张 table 拆成 2 张时，Go 只把原 table 的存活键值对分配到 2 张新 table 之间。**

当 map 有 2 张 table 时，directory 用最左 1 个 H1 位在它们之间选择：`0` 指向 table 0，`1` 指向 table 1。如果 table 1 要拆分，directory 把读取的最左 H1 位从 1 位增加到 2 位：

拆分 table 1 不会影响 table 0。

H1 前缀 `00` 与 `01` 分别选中 directory 条目 `0` 与 `1`，而这两个条目都指向 table 0，因为 table 0 没有拆分。前缀 `10` 选中条目 `2`，指向新的 table 1；前缀 `11` 选中条目 `3`，指向新的 table 2。

你看得出来，map 现在有 3 张 table，但 2 个最左 H1 位能产生 4 种组合，对吧？

这正是 directory 的价值所在。它有 4 个条目，每种位组合一个，但这些条目**不必**指向 4 张不同的 table。

4 个 directory 条目可以指向 3 张 table。

查找时，Go 用 2 个最左 H1 位选中一个 directory 条目，该条目告诉 Go 该搜哪张 table。这让一张 table 可以单独拆分，而不需要 map 里其他所有 table 陪它一起拆。

换句话说，最左 H1 位选中的是 **directory 条目**，而不是直接选 table；由那个条目告诉 Go 哪张 table 可能包含这个 key。

### 全局深度与局部深度

假设 table 0 达到插入上限、需要拆分。但我们不能像拆 table 1 那样简单地拆它，因为有 2 个 directory 条目指向 table 0。

因此 table 0 需要知道：

- 有多少个 directory 条目指向它？
- directory 是否已经有足够的条目容纳 2 张新子 table？

这正是**全局深度（global depth）**与**局部深度（local depth）**要告诉我们的。

```
type Map struct {
	dirPtr unsafe.Pointer
	dirLen int

	globalDepth uint8
	...
}

type table struct {
	localDepth uint8
	...
}
```

全局深度属于整个 directory：它是「选中一个 directory 条目」所用的高位哈希位数。在我们这个情形里，有 4 个 directory 条目，由 H1 的最左 2 位选中（`00`、`01`、`10`、`11`），所以 `globalDepth = 2`。

局部深度属于每张 table：它是「标识这张 table」所需的高位哈希位数。在这个情形里：

- 所有 H1 前缀为 `0` 的 key 都选 table 0。table 0 由最左 1 位（`0`）就能标识，所以 `localDepth = 1`。
- 所有 H1 前缀为 `10` 的 key 选 table 1，前缀为 `11` 的选 table 2。table 1 与 2 需要最左 2 位，所以各自 `localDepth = 2`。

4 个 directory 条目指向 3 张 table。

table 0 知道自己的局部深度（`1`）小于全局深度（`2`），意味着 directory 已经有足够的条目来支持拆分。Go 可以让条目 `0` 指向一个子 table、条目 `1` 指向另一个，而不必扩展 directory。

table 0 拆成 table 0 与 table 1，directory 不扩容。

那如果这次是 table 1 达到插入上限、需要拆分呢？此时它的 `localDepth`（`2`）等于 map 的 `globalDepth`（`2`）。map 先把 directory 从 4 个条目翻倍到 8 个、把 `globalDepth` 增到 `3`，然后把 table 1 拆成 table 1 与 table 2：

拆分 table 1 会先让 directory 翻倍，再创建 table 1 与 table 2。

到目前为止一切顺利。让我们只用 key 的哈希回顾一下：

H1 的最高位选中 directory 条目，因而选中 table。H1 的较低位选中该 table 内的起始 group。H2 过滤 group 内的 8 个槽位。在「选 directory」与「选 group」之间的任意 H1 位，对当前 map 形态来说可能都用不上：

哈希为 directory 条目、group 与 H2 提供各自的位。

下图总结从 key 到槽位的完整定位链路：

```
   key ──▶ hash(key, seed) ──▶ 64 位哈希
                                   │
        ┌──────────────────────────┼──────────────────────────┐
        │                          │                          │
        ▼                          ▼                          ▼
  ┌───────────────┐        ┌───────────────┐        ┌───────────────┐
  │ H1 最左若干位 │        │ H1 中间若干位 │        │  H2 低 7 位   │
  │ globalDepth 位│        │ 选 group 的位 │        │  + 状态位     │
  └───────┬───────┘        └───────┬───────┘        └───────┬───────┘
          │                        │                        │
          ▼                        ▼                        ▼
  ┌───────────────┐        ┌───────────────┐        ┌───────────────┐
  │ directory 条目│───────▶│  table 内起始 │───────▶│ control word  │
  │ → table       │        │  group        │        │ 8 字节比较    │
  └───────────────┘        └───────────────┘        └───────┬───────┘
          │                        │                        │
          │                        │ 满则三角探测           │ 候选位图
          │                        │ 3 → 4 → 6 → 1 → …      ▼
          │                        │                ┌───────────────┐
          │                        │                │ 候选槽位 == 比较│
          │                        │                │ 命中 → 读 value│
          └────────────────────────┴───────────────▶└───────────────┘

  小 map（≤8 条）：dirPtr 直接指向唯一 group，跳过 directory 与 table
```

## Go 1.24 改了什么？

跟着新实现从 group 一路走到 directory 之后，我们来和 Go 1.24 之前的实现对比一下。

旧实现在一个 bucket 里最多存 8 个键值对。如果这个 bucket 放不下新条目，运行时可以挂一个**溢出 bucket（overflow bucket）**，再提供 8 个槽位。

如果溢出 bucket 也满了，还可以再挂一个溢出 bucket：

一个 bucket 指向一串溢出 bucket。

溢出 bucket 让一个满 bucket 获得更多空间，而不必重新分配其他 bucket。但溢出链也带来若干成本：

- 查找必须先加载溢出指针，才能找到并检查下 8 个槽位。
- 链更长时，每多一个溢出 bucket 就要重复一次指针加载与 bucket 扫描。
- 延长链可能还需要额外一次分配。

Go 在从当前 bucket 加载出指针之前读不到溢出 bucket。每多一个溢出 bucket，就多一次**依赖式**指针加载：

```
bucket
  -> load pointer
overflow 1
  -> load pointer
overflow 2
```

新实现把一张 table 的 group 一次性连续分配在一起。它已经确切知道每个 group 在哪，并在起始 group 没有空槽位时用三角探测序列在同一张 table 内找另一个 group：

旧 map 用溢出 bucket，新 map 在 table 内探测 group。

增长是第二个重大变化。

旧实现为整张 map 维护一个主 bucket 数组。当 bucket 数组翻倍时，Go 创建一个桶数为两倍的新数组，然后把每个旧 bucket 的键值对分配到新数组的 2 个 bucket 中。

旧 bucket 0 的条目被搬到新 bucket 0 与 4。

随着我们赋值或删除条目，Go 逐步对每个旧 bucket 重复这个过程，所以两个数组都会存活，直到每个键值对都搬完。

相比之下，Go 的 Swiss Table 增长**不是**一次搬一个 group 的，前面已经讨论过。新实现把大 map 拆成最多 1024 个槽位的 table。

一次赋值可能重建一整张 table，但好处是它不会重建其他 table 的条目存储。

Swiss Table 增长只重建被选中的 table。

在 Go 团队的微基准里，map 操作最多比 Go 1.23 快 60%，不过有些边缘情况变慢了。完整的应用基准显示 CPU 时间的几何平均改进约为 1.5%。

数据结构部分就聊到这里。来总结一下这套设计，以及每一部分解决什么问题：

| 组成部分 | 它帮助解决什么 |
| --- | --- |
| 控制字节 + 8 槽位的 group | 一次把 H2 与 8 个控制字节比较，只对候选槽位比较完整 key。 |
| 开放寻址 | 在同一张 table 数组内找空间，不必新增溢出 bucket、也不必跟着解引用它们的指针。 |
| 三角探测 | 减少线性探测容易堆积出的「长满区」。 |
| `7 / 8` 的负载因子 | 保留一些空槽位，让未命中的查找能提前停下，而不必检查每个 group。下面[为什么是负载因子？](#why-load-factor)会解释。 |
| Directory + table | 让一张 table 增长或拆分时不必搬动其他每张 table 的条目。 |
| 每张 table 最多 1024 槽位 | 限制每次 table 重建所搬动的条目数，帮助避免触发重建的那次插入长时间卡顿。 |

## 加餐

### 删除

回到我们前面介绍的三种控制状态，这次聚焦 `deleted`：

`deleted` 控制状态是本节的焦点。

`empty` 槽位与 `deleted` 槽位都没有存活键值条目，但在查找语义上含义不同。

查找过程中：

1. Go 先检查当前 group 中的候选槽位是否含请求的 key。
2. 如果那些候选槽位里没有这个 key，且该 group 含有 `empty` 控制字节，Go 就可以**提前停止**。
3. `deleted` 控制字节不能提供同样的保证，因为在这个槽位被删除**之前**，可能已有别的 key 被插入到更靠后的 group，所以 Go 必须沿探测序列继续检查其他 group。

`empty` 状态并**不**意味着空槽位之后、或更靠后的 group 里没有 key。别的 key 可能仍然存在那里。它只意味着：沿同一探测序列，请求的 key **不可能**落在更靠后的 group 里。

不过删除一个 key 并不总产生 `deleted` 槽位。在只有 1 个 group 的小 map 里，被移除的槽位总是变成 `empty`，因为查找没有更靠后的 group 可继续。

在更大的、由 table 支撑的 map 里，如果被移除槽位所在 group 里已经有至少 1 个其他 `empty` 槽位，该槽位也变成 `empty`。如果这个 group 里没有任何 `empty` 槽位，Go 就把被移除的槽位标记为 `deleted`，好让查找能继续到更靠后的 group。

### 为什么是负载因子？

前面说过，Go 允许存活条目与已删除槽位合计占一张 table 的 `7 / 8`，之后下一个新 key 就需要 table 维护。这个比例就是 table 的**负载因子（load factor）**：

```
load factor = (live entries + deleted slots) / table slots
```

我们当前这张 table 有 16 个槽位且没有已删除槽位。`7 / 8` 的负载因子让它能放 14 个存活条目：

```
14 / 16 = 7 / 8 = 87.5%
```

为什么 Go 停在这里，而不是把 16 个槽位全填满？

三角探测序列决定 group 下标，而 Go 是一个一个扫描被选中的 group 的。这项工作是跨探测 group 的**线性扫描**，所以检查 4 个 group 就要 4 次独立的 group 检查。

现在把同样的负载因子套到一个 32 槽位的 table 上。它能存 28 个存活条目，同时保留 4 个空槽位。这 4 个空槽位可能全在一个 group 里，而另外 3 个 group 全满：

一个空槽位能在两个后续 group 之前终止查找。

假设一次未命中的查找从 group 0 开始。有 4 个 group 时，三角探测序列是 `0 -> 1 -> 3 -> 2`。Go 检查 group 0，再检查 group 1。group 1 里的空控制字节终止了这次查找，所以 Go 从不会去检查 group 3 与 2——尽管它们都含条目。

随着 table 变满，空槽位越来越难找。未命中的查找可能要扫描更多 group 才能碰到一个空控制字节。如果每个槽位都满了，就没有空控制字节能终止扫描，Go 就必须检查每个 group 才能报告 key 不存在。

`7 / 8` 的上限就是在「扫描成本变得过高」之前，为 table 保留一些空槽位。

Go 可以选别的上限吗？可以。

- 更低的上限会用更多内存，但通常缩短探测序列。
- 更高的上限会少浪费内存，但通常拉长探测序列。

Go 目前使用与 [Abseil 的 Swiss Table](https://abseil.io/about/design/swisstables) 相同的 `7 / 8` 上限。

### 分组布局拆分

还有一处 map 改动值得讨论。Go 1.27 包含一个实验性的 group 布局，名为 `mapsplitgroup`，可以通过 `GOEXPERIMENT=mapsplitgroup` 打开。

尽管名字如此，这个实验并不改变 map 算法、哈希切分或探测序列。它只改变一个 group 在内存中如何排列它的 8 个 key 与 value。

默认情况下（Go 1.27 之前），Go 把每个 key 与它的 value 相邻存放：

```
control:  42     17     -      -
slots:    dog:1  cat:2  empty  empty
```

内部布局大致是：

```
slots [8]struct {
	key   string
	value int
}
```

实验性布局把 key 与 value 分开：

```
control:  42     17     -      -
keys:     dog    cat    empty  empty
values:   1      2
```

其内部布局大致是：

```
keys   [8]string
values [8]int
```

这两个数组仍然描述同一批条目。在下标 1 处，`keys[1]` 存的是 `"cat"`，`values[1]` 存的是 `2`。

我们来查 `"cat"`。它的控制字节把下标 1 标为候选，于是 Go 读 `keys[1]` 与 `"cat"` 比较。但此时我们需要 `values[1]` 吗？不需要：

![查找先读 keys[1]，之后才可能读 values[1]。](/blog/go-swiss-table-map/split-group-lookup.webp)

查找先读 keys[1]，命中后才读 values[1]。

Go 只有在 key 匹配之后才读 `values[1]`。这就是新布局把 key 聚在一起的原因：搜索过程中 Go 读的是候选 key，而 value 只有在某个 key 命中之后才有用。value 不再夹在那些 key 读取之间。

拆分布局还可能更省内存。考虑 `map[int64]struct{}`——一种常被当作 set 用的 map。每个 key 需要 8 字节，空 value 不存任何数据。但旧布局仍然为每个 `{key, value}` 槽位用 16 字节，因为末尾的空 value 会带来 8 字节填充。

控制字没变，所以我们只需要比较它下方的存储：

旧布局在控制字下方用 128 字节。

旧槽位布局跨 8 个槽位用 128 字节。8 个 key 用 64 字节，但每个槽位还带 8 字节填充，又加了 64 字节。

拆分布局则把 8 个 key 放在一起：

拆分布局在控制字下方用 72 字节。

8 个 key 仍占 64 字节。空 value 数组不贡献任何元素数据，但 Go 会在它之后加一块 8 字节的尾部填充。因此控制字下方的存储总共用 72 字节，一个 group 就省下 56 字节。

Go 在 [CL 711560](https://go-review.googlesource.com/c/go/+/711560) 中把这个布局以 `GOEXPERIMENT=mapsplitgroup` 的形式引入，随后在 [CL 820500](https://go-review.googlesource.com/c/go/+/820500) 中在开发分支上默认开启。

> 💡 **译注**：文中「Swiss Table」并不是 Go 独创——它源自 Google 的 Abseil 库，核心思路是「控制字节数组（control bytes）+ 开放寻址 + SIMD 批量比较」。与它常被比较的是**链地址法（chaining，旧 Go map 的 bucket + overflow 链）**。Swiss Table 的优势在于：把常用的元信息压进极小的控制字节，使得一次 SIMD 比较能筛掉 16/8 个槽位，减少缓存未命中；代价是删除必须留下 tombstone 标记，否则探测序列会被错误截断。这也是本节专门解释 `empty` 与 `deleted` 语义差异的原因。

## 参考资料

- [Go 语言规范：Map types](https://go.dev/ref/spec#Map_types)
- [Go 1.24 发布说明：Runtime](https://go.dev/doc/go1.24#runtime)
- [Faster Go maps with Swiss Tables](https://go.dev/blog/swisstable)
- Go 1.27 运行时源码：[`map.go`](https://go.googlesource.com/go/+/refs/tags/go1.27.0/src/internal/runtime/maps/map.go)、[`table.go`](https://go.googlesource.com/go/+/refs/tags/go1.27.0/src/internal/runtime/maps/table.go)、[`group.go`](https://go.googlesource.com/go/+/refs/tags/go1.27.0/src/internal/runtime/maps/group.go) 与 [`runtime.go`](https://go.googlesource.com/go/+/refs/tags/go1.27.0/src/internal/runtime/maps/runtime.go)
- [Go 1.27 map ABI 与 group 布局](https://go.googlesource.com/go/+/refs/tags/go1.27.0/src/internal/abi/map.go)
- [Go 1.23.12 的 map 实现](https://go.googlesource.com/go/+/refs/tags/go1.23.12/src/runtime/map.go)
- [Abseil Swiss Tables 设计说明](https://abseil.io/about/design/swisstables)
- 拆分 group 布局：[CL 711560](https://go-review.googlesource.com/c/go/+/711560) 与 [CL 820500](https://go-review.googlesource.com/c/go/+/820500)
- [Go Map 详解：键值对到底是怎么存的](https://victoriametrics.com/blog/go-map/)

## 我们是谁

我们是 VictoriaMetrics，一个提供开源、高可扩展且高性价比的监控、日志与追踪方案的团队，全球用户信赖我们以降低他们的可观测性成本。想了解更多，请查看 [VictoriaMetrics](https://docs.victoriametrics.com/)、[VictoriaLogs](https://docs.victoriametrics.com/victorialogs/) 与 [VictoriaTraces](https://docs.victoriametrics.com/victoriatraces/)。

- [go](https://victoriametrics.com/blog/tags/go/)
- [golang](https://victoriametrics.com/blog/tags/golang/)
- [map](https://victoriametrics.com/blog/tags/map/)
- [runtime](https://victoriametrics.com/blog/tags/runtime/)

---

## 总结

**关键结论**

- 查找必须先加载溢出指针，才能找到并检查下 8 个槽位
- 8 个存放键值条目的槽位
- 8 个控制字节（control byte），每个槽位一个。Go 把这 8 个字节一起存在一个 uint64 里

**行文脉络**

- 运行时里，map 到底是什么？
- Go 1.24 改了什么？
- 加餐
- 参考资料
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
