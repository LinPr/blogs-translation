# Go sync.Cond：最容易被忽视的同步机制

> 原文标题：Go sync.Cond, the Most Overlooked Sync Mechanism
> 原文链接：https://victoriametrics.com/blog/go-sync-cond/
> 发布日期：2024-09-13

---


## 核心要点

- 在这期间宝可梦可能已经变了，因为消费者 goroutine 可能比 1ms 更晚才醒来（少见），或者其他 goroutine 修改了共享的 pokemon
- 虽然简单，但我们可以提炼出 5 个要点
- 5. sync.Cond 的大部分功能由 Go runtime 通过一个名为 notifyList 的内部数据结构实现，它采用这种基于票号的通知机制
- 3. Channel 不提供内置的共享数据保护机制——你得另用 mutex 管理
- 3. 调用 cond.Wait() 会解锁 mutex，所以调用 cond.Wait() 之前必须已加锁，否则会 panic

## 导读

在这期间宝可梦可能已经变了，因为消费者 goroutine 可能比 1ms 更晚才醒来（少见），或者其他 goroutine 修改了共享的 pokemon；虽然简单，但我们可以提炼出 5 个要点；5. sync.Cond 的大部分功能由 Go runtime 通过一个名为 notifyList 的内部数据结构实现，它采用这种基于票号的通知机制。全文分 5 个小节展开。

---

本文是 Go 并发处理系列的一部分：

- [Go sync.Mutex: Normal and Starvation Mode](https://victoriametrics.com/blog/go-sync-mutex/)
- [Go sync.WaitGroup and The Alignment Problem](https://victoriametrics.com/blog/go-sync-waitgroup/)
- [Go sync.Pool and the Mechanics Behind It](https://victoriametrics.com/blog/go-sync-pool/)
- Go sync.Cond, the Most Overlooked Sync Mechanism（就是本文）
- [Go sync.Map: The Right Tool for the Right Job](https://victoriametrics.com/blog/go-sync-map/)
- [Understanding Go's sync.Map from API to Hash Trie](https://victoriametrics.com/blog/go-sync-map-hash-trie/)
- [Go Sync.Once is Simple… Does It Really?](https://victoriametrics.com/blog/go-sync-once/)
- [Go Singleflight Melts in Your Code, Not in Your DB](https://victoriametrics.com/blog/go-singleflight/)

在 Go 里，`sync.Cond` 是一种同步原语，不过它不像它的兄弟 `sync.Mutex` 或 `sync.WaitGroup` 那样常用。你在大多数项目里，甚至在标准库里，都很少见到它——那些地方通常由其他同步机制顶替。

话虽如此，作为一名 Go 工程师，你肯定不希望自己读着用了 `sync.Cond` 的代码却完全不知道发生了什么，毕竟它就在标准库里。

所以本文就是帮你补上这个缺口，更进一步，让你清楚地理解它在实践中到底怎么工作。

## 什么是 sync.Cond？

我们来拆解一下 `sync.Cond` 到底是什么。

当一个 goroutine 需要等待某件特定的事发生（比如某块共享数据发生变化），它可以「阻塞」——也就是暂停自己的工作，直到收到可以继续的信号。最基础的做法是循环，也许再加个 `time.Sleep` 以免 CPU 被忙等待烧穿。

大概长这样：

```
// wait until condition is true
for !condition {
}

// or
for !condition {
    time.Sleep(100 * time.Millisecond)
}
```

这种方式效率并不高，因为那个循环仍在后台运行，即使什么都没变也在烧 CPU 周期。

这就是 `sync.Cond` 登场的地方——一种让 goroutine 更好地协调工作的方式。从更学术的背景看，它叫「条件变量」（condition variable）。

- 当一个 goroutine 在等待某件事发生（等待某个条件变为真），它可以调用 `Wait()`。
- 另一个 goroutine 在知道条件可能已经满足之后，可以调用 `Signal()` 或 `Broadcast()` 唤醒等待中的 goroutine，告诉它们可以继续了。

下面是 `sync.Cond` 提供的基本接口：

```
// Suspends the calling goroutine until the condition is met
func (c *Cond) Wait() {}

// Wakes up one waiting goroutine, if there is one
func (c *Cond) Signal() {}

// Wakes up all waiting goroutines
func (c *Cond) Broadcast() {}
```

sync.Cond 概览

好，我们看一个简短的伪示例。这次用宝可梦主题：想象我们在等某只特定的宝可梦，并希望在它出现时通知其他 goroutine。

```
var pokemonList = []string{"Pikachu", "Charmander", "Squirtle", "Bulbasaur", "Jigglypuff"}
var cond = sync.NewCond(&sync.Mutex{})
var pokemon = ""

func main() {
	// Consumer
	go func() {
		cond.L.Lock()
		defer cond.L.Unlock()

		// waits until Pikachu appears
		for pokemon != "Pikachu" {
			cond.Wait()
		}
		println("Caught" + pokemon)
		pokemon = ""
	}()

    // Producer
	go func() {
		// Every 1ms, a random Pokémon appears
		for i := 0; i < 100; i++ {
			time.Sleep(time.Millisecond)

			cond.L.Lock()
			pokemon = pokemonList[rand.Intn(len(pokemonList))]
			cond.L.Unlock()

			cond.Signal()
		}
	}()

	time.Sleep(100 * time.Millisecond) // lazy wait
}

// Output:
// Caught Pikachu
```

这个例子中，一个 goroutine 在等皮卡丘出现，另一个（生产者）从列表里随机挑选宝可梦，并在新的一只出现时给消费者发信号。

生产者发出信号后，消费者醒来检查是否是想要的那只宝可梦。如果是，我们就抓到它；如果不是，消费者回去睡觉，等下一次。

问题在于，从生产者发出信号到消费者真正醒来之间存在间隙。在这期间宝可梦可能已经变了，因为消费者 goroutine 可能比 1ms 更晚才醒来（少见），或者其他 goroutine 修改了共享的 `pokemon`。所以 `sync.Cond` 基本上是在说：*「嘿，有东西变了！醒来检查一下，但如果你来晚了，它可能又变了。」*

如果消费者醒得太晚，宝可梦可能已经跑了，goroutine 又回去睡觉。

***「呃，我可以用 channel 把宝可梦名字或者信号发给另一个 goroutine 啊」***

完全正确。事实上在 Go 里 channel 通常比 `sync.Cond` 更受欢迎，因为它们更简单、更符合 Go 风格，也为大多数开发者所熟悉。

在上面的情形里，你完全可以用 channel 传递宝可梦名字，或者只用一个空 `struct{}` 发信号而不传数据。但我们的问题不只是「通过 channel 传消息」，而是处理共享状态。

我们的例子很简单，但如果多个 goroutine 都要访问共享的 `pokemon` 变量，看看用 channel 会发生什么：

- 如果用 channel 发送宝可梦名字，你仍然需要一个 mutex 来保护共享的 `pokemon` 变量。
- 如果只用 channel 发信号，仍然需要 mutex 来管理对共享状态的访问。
- 如果在生产者里检查皮卡丘然后通过 channel 发出去，同样需要 mutex。除此之外，你还违反了关注点分离原则——生产者承担了本该属于消费者的逻辑。

话虽如此，当多个 goroutine 修改共享数据时，mutex 仍是必需的。这种情况下你常会看到 channel 与 mutex 配合使用，以保证正确的同步与数据安全。

***「好吧，那广播信号呢？」***

好问题！你确实可以借助 channel 模拟向所有等待 goroutine 广播——简单 `close(ch)` 就行。关闭 channel 时，所有从该 channel 接收的 goroutine 都会收到通知。但要记住，关闭的 channel 不能复用，一旦关闭就永远关闭。

顺便说一句，其实 Go 2 曾经讨论过移除 `sync.Cond`：[proposal: sync: remove the Cond type](https://github.com/golang/go/issues/21165)。

***「那 sync.Cond 到底好在哪儿？」***

在某些场景下 `sync.Cond` 比 channel 更合适。

1. 用 channel，你要么通过发送值唤醒一个 goroutine，要么通过关闭 channel 通知所有 goroutine，但不能两者兼得。`sync.Cond` 给你更细粒度的控制：可以调 `Signal()` 唤醒单个 goroutine，或 `Broadcast()` 唤醒全部。
2. 而且你可以按需调用任意多次 `Broadcast()`，channel 一旦关闭就做不到（关闭已关闭的 channel 会 panic）。
3. Channel 不提供内置的共享数据保护机制——你得另用 mutex 管理。而 `sync.Cond` 把加锁与发信号整合在一个包里，提供更一体化的方案（而且性能更好）。

***「为什么 Lock 要嵌在 sync.Cond 里？」***

理论上，锁不必作为字段存在条件变量内部。另一套 API 也可以把锁作为参数传给 `Wait()`。

但 `Wait()` 仍需要协调两件事：把 goroutine 注册为等待通知，以及释放锁。如果这两个操作的顺序错了，goroutine 就可能错过通知并永远等下去。

为什么顺序重要？

典型情况下，goroutine 先获取 `L`，然后在循环里检查共享状态：

```
cond.L.Lock()
for !checkSomeSharedState() {
	cond.Wait()
}
cond.L.Unlock()
```

假设 goroutine 检查了共享状态，发现还需要等待，然后**先解锁**再去注册通知。此时另一个 goroutine 可能改变了共享状态并调用 `Signal()` 或 `Broadcast()`。第一个 goroutine 还没注册，因此会错过这次通知；如果没有其他通知到来，它就会永远等待：

```
waiting goroutine              worker goroutine

Lock
check condition: false
Unlock

                               Lock
                               change condition
                               Unlock
                               Signal or Broadcast

register for notification
wait forever
```

`sync.Cond.Wait()` 通过「先注册通知、再释放 `L`」来避免这一点。如果通知在解锁之后、goroutine 真正入睡之前到达，`Wait()` 能检测到通知已经发生，从而不让 goroutine 进入睡眠。

这种协调正是[文档](https://pkg.go.dev/sync#Cond.Wait)所说的「`Wait()` 原子性地解锁 `L` 并挂起执行」的含义。它不是指两个动作在一条 CPU 指令里完成，而是指「注册通知」与「释放 `L`」之间没有让通知丢失的缝隙。把 `L` 放在 `sync.Cond` 内部，让 `Wait()` 能拿到所需的锁来提供这一保证，同时也让 API 更难被误用。

## 怎么用？

仔细看前面的例子，你会发现消费者里有一个固定的模式：等待（`.Wait()`）之前总是先加锁，条件满足之后再解锁。

另外，我们把等待条件包在循环里，再复习一遍：

```
// Consumer
go func() {
	cond.L.Lock()
	defer cond.L.Unlock()

	// waits until Pikachu appears
	for pokemon != "Pikachu" {
		cond.Wait()
	}
	println("Caught" + pokemon)
}()
```

### Cond.Wait()

当我们在 `sync.Cond` 上调用 `Wait()` 时，当前 goroutine 会等待，直到 `Signal()` 或 `Broadcast()` 通知它共享状态可能已经改变。

背后的流程是这样的：

1. `Wait()` 先为这个 goroutine 注册通知，给它取一个「票号」（ticket）。
2. 它通过调用 `Unlock()` 释放锁，让其他 goroutine 可以获取锁并修改共享状态。
3. 它检查这张票是否已经被通知过。如果已通知，就不睡眠；否则把该 goroutine 加入等待列表并让它睡眠，直到 `Signal()` 或 `Broadcast()` 通知它。
4. 在 `Wait()` 返回之前，它再次调用 `Lock()` 重新获取锁。

先注册、再解锁、必要时睡眠、返回前再加锁。

下面是 `Wait()` 内部的工作方式：

```
func (c *Cond) Wait() {
	// Check if Cond has been copied
	c.checker.check()

	// Register this waiter and get its ticket number
	t := runtime_notifyListAdd(&c.notify)

	// Unlock the mutex
	c.L.Unlock()

	// Wait unless this ticket has already been notified
	runtime_notifyListWait(&c.notify, t)

	// Re-lock the mutex
	c.L.Lock()
}
```

虽然简单，但我们可以提炼出 5 个要点：

1. 有一个 checker 用来检测 `Cond` 在首次使用之后是否被复制。使用这种副本会 panic。
2. `runtime_notifyListAdd()` 在解锁之前给 goroutine 分配票号完成注册。这个顺序避免了在解锁与实际等待之间丢失通知。
3. 调用 `cond.Wait()` 会解锁 mutex，所以调用 `cond.Wait()` 之前必须已加锁，否则会 panic。
4. 返回之前 `cond.Wait()` 会重新加锁，意味着你用完全部共享数据之后需要解锁。
5. `sync.Cond` 的大部分功能由 Go runtime 通过一个名为 `notifyList` 的内部数据结构实现，它采用这种基于票号的通知机制。

因为这个加锁/解锁行为，使用 `sync.Cond.Wait()` 时有一个固定套路可以避免常见错误：

```
c.L.Lock()
for !condition() {
	c.Wait()
}
// ... make use of condition ...
c.L.Unlock()
```

使用 sync.Cond.Wait() 的典型模式

***「为什么不直接用 `c.Wait()` 而不套循环？」***

`Wait()` 返回时，我们不能假定所等条件立刻为真。在我们的 goroutine 醒来期间，其他 goroutine 可能已经动了共享状态，条件可能不再成立。所以要正确处理，始终要把 `Wait()` 放在循环里。

我们在宝可梦例子里也提到过这个延迟问题。

循环通过持续检测条件来把事情管住，只有当条件为真时你的 goroutine 才继续往前走。

### Cond.Signal() 与 Cond.Broadcast()

`Signal()` 方法用于唤醒一个正在条件变量上等待的 goroutine。

- 如果没有 goroutine 注册了通知，`Signal()` 什么也不做，是个 no-op。
- 如果有 goroutine 在等待，`Signal()` 通知其中**一个**。API 不保证通知之后哪个 goroutine 先运行。

我们过个简单例子：

```
func main() {
	cond := sync.NewCond(&sync.Mutex{})
	for i := range 10 {
		go func(i int) {
			cond.L.Lock()
			defer cond.L.Unlock()
			cond.Wait()

			fmt.Println(i)
		}(i)

		time.Sleep(time.Millisecond)
	}

	time.Sleep(100 * time.Millisecond) // wait for goroutines to be ready
	cond.Signal()
	time.Sleep(100 * time.Millisecond) // wait for goroutines to be woken up
}

// Possible output:
// 0
```

这次运行恰好打印了 `0`，但换成另一个等待中的 goroutine 打印它的编号也完全可能。`Signal()` 唤醒一个 waiter，但不保证等待中的 goroutine 恢复执行的顺序。

这里的要点是：`Signal()` 用来唤醒一个 goroutine，并告诉它条件**可能**已经满足。`Signal()` 的实现长这样：

```
func (c *Cond) Signal() {
	c.checker.check()
	runtime_notifyListNotifyOne(&c.notify)
}
```

调用 `Signal()` 时不必持有 `c.L`。但共享条件的读取与修改仍必须在持有 `c.L` 的情况下进行。一个 goroutine 可以在锁内改变条件，释放锁，然后再调用 `Signal()`。

那 `cond.Broadcast()` 呢？

```
func (c *Cond) Broadcast() {
	c.checker.check()
	runtime_notifyListNotifyAll(&c.notify)
}
```

调用 `Broadcast()` 时，它会通知当前所有等待中的 goroutine。每个 goroutine 在 `Wait()` 返回之前仍需重新获取 `c.L`。内部逻辑藏在 `runtime_notifyListNotifyAll()` 里。

```
func main() {
	cond := sync.NewCond(&sync.Mutex{})
	for i := range 10 {
		go func(i int) {
			cond.L.Lock()
			defer cond.L.Unlock()

			cond.Wait()
			fmt.Println(i)
		}(i)
	}

	time.Sleep(100 * time.Millisecond) // wait for goroutines to be ready
	cond.Broadcast()
	time.Sleep(100 * time.Millisecond) // wait for goroutines to be woken up
}

// Output:
// 8
// 6
// 3
// 2
// 4
// 5
// 1
// 0
// 9
// 7
```

这次所有 goroutine 都在 100 毫秒内被唤醒，但它们被唤醒的顺序没有固定规律。

调用 `Broadcast()` 时，它把所有等待中的 goroutine 标记为可运行，但它们不会立即运行——具体被挑中执行取决于 Go 调度器的底层算法，多少有些不可预测。

## 内部是怎么工作的

在我们所有的 Go 博客里，都喜欢加一节讲底层原理。理解设计选择背后的理由以及它们想解决什么问题，总是有帮助的。

### 复制检查器

sync 包里的复制检查器（`copyChecker`）用来捕获 `Cond` 对象在首次使用之后被复制的情况。「首次」可以是 `Wait()`、`Signal()`、`Broadcast()` 中任意一个公开方法。

如果 `Cond` 在首次使用之后被复制，程序会 panic，错误信息是：*「sync.Cond is copied」*。

你可能在 `sync.WaitGroup` 或 `sync.Pool` 里见过类似的东西，它们用 `noCopy` 字段防止复制；但那些情况只是避免问题，不会 panic。

[Go sync.WaitGroup and The Alignment Problem](https://victoriametrics.com/blog/go-sync-waitgroup/)

[Go sync.Pool and the Mechanics Behind It](https://victoriametrics.com/blog/go-sync-pool/)

这个 `copyChecker` 本质就是一个 `uintptr`，也就是存着内存地址的整数。它的工作方式是这样：

- 首次使用 `sync.Cond` 之后，`copyChecker` 会存下**自己的地址**，也就是指向 `cond.copyChecker`。
- 如果对象被复制，复制出来的 copy checker 的地址（`&cond.copyChecker`）就变了（因为副本在内存中的位置不同），但 copy checker 里保存的那个 `uintptr` 值并不会跟着变。

检查很简单：比较内存地址。不同就——砰，panic。

虽然逻辑简单，但如果你不熟悉 Go 的原子操作与 unsafe 包，它的实现看起来可能会有点绕。

```
// copyChecker holds back pointer to itself to detect object copying.
type copyChecker uintptr

func (c *copyChecker) check() {
	if uintptr(*c) != uintptr(unsafe.Pointer(c)) &&
		!atomic.CompareAndSwapUintptr((*uintptr)(c), 0, uintptr(unsafe.Pointer(c))) &&
		uintptr(*c) != uintptr(unsafe.Pointer(c)) {
		panic("sync.Cond is copied")
	}
}
```

我们把它拆成两个主要检查，因为第一个与最后一个检查做的其实是同一件事。

第一个检查 `uintptr(*c) != uintptr(unsafe.Pointer(c))` 看内存地址是否变了。如果变了，说明对象被复制过。但有个问题：如果是第一次使用 `copyChecker`，它的值还是 0，因为尚未初始化。

第二个检查 `!atomic.CompareAndSwapUintptr((*uintptr)(c), 0, uintptr(unsafe.Pointer(c)))` 用 CAS（Compare-And-Swap）同时处理初始化与检查：

- 如果 CAS 成功，说明 `copyChecker` 刚刚被初始化，对象还没被复制，可以继续。
- 如果 CAS 失败，说明 `copyChecker` 之前已初始化，那我们需要做最后的检查（`uintptr(*c) != uintptr(unsafe.Pointer(c))`）来确认对象确实没被复制。

最后的检查 `uintptr(*c) != uintptr(unsafe.Pointer(c))`（与第一个检查相同）确保经过这些步骤后对象确实没被复制。

***「为什么末尾还要多一次检查？两次检查不够触发 panic 吗？」***

第三次检查的原因是前两次检查不是原子的。

初始化期间的竞态

如果这是 `copyChecker` 第一次被使用，它尚未初始化，值为 0。这种情况下检查会错误地通过——对象并没有被复制，只是还没初始化。

### notifyList —— 基于票号的通知列表

除了加锁与复制检测机制之外，`sync.Cond` 另一个重要部分是 `notifyList`。

```
type Cond struct {
	noCopy noCopy
	L Locker

	notify  notifyList

	checker copyChecker
}

type notifyList struct {
	wait   uint32
	notify uint32
	lock   uintptr
	head   unsafe.Pointer
	tail   unsafe.Pointer
}
```

sync 包里的 `notifyList` 与 runtime 包里的那个并不相同，但名字与内存布局是有意保持一致（in purpose）的。要真正理解它怎么工作，我们得看 runtime 包里的版本：

```
type notifyList struct {
	wait atomic.Uint32
	notify uint32

	lock mutex

	head *sudog
	tail *sudog
}
```

看到 head 与 tail，你大概猜这是个链表，猜对了。它是 sudog（“pseudo-goroutine” 的缩写）的链表，sudog 代表一个正在等待同步事件的 goroutine，比如等待在 channel 上收发数据，或等待某个条件变量。

notifyList 数据结构

`head` 与 `tail` 分别指向链表中第一个与最后一个 goroutine。同时 `wait` 与 `notify` 字段充当不断递增的「票号」，每个代表等待队列中的一个位置。

- `wait`：表示**下一个**将要发给等待中 goroutine 的票号。
- `notify`：追踪下一个应该被通知（唤醒）的票号。

这就是 `notifyList` 的核心思路，我们把它们串起来看怎么工作。

#### notifyListAdd()

当一个 goroutine 准备等待通知时，它先调用 `notifyListAdd()` 拿到自己的「票」。拿到票就算注册了未来的通知，尽管此时 goroutine 还没进入链表、也没入睡。

```
func (c *Cond) Wait() {
	c.checker.check()
	// Register this waiter and get its ticket number
	t := runtime_notifyListAdd(&c.notify)
	c.L.Unlock()
	// Wait unless this ticket has already been notified
	runtime_notifyListWait(&c.notify, t)
	c.L.Lock()
}

func notifyListAdd(l *notifyList) uint32 {
	return l.wait.Add(1) - 1
}
```

票号分配由一个原子计数器处理。所以当 goroutine 调用 `notifyListAdd()` 时，计数器自增，该 goroutine 拿到下一个可用票号。

每个 goroutine 拿到自己唯一的票号，而这个过程不会去获取 `notifyList` 的锁。这意味着多个 goroutine 可以同时取票，不必等那个内部锁。

举例来说，如果当前票号计数器是 5，下一个调用 `notifyListAdd()` 的 goroutine 会拿到票号 5，然后 wait 计数器涨到 6，为下一位做好准备。`wait` 字段始终指向下一个将要发放的票号。

但这里就开始有点绕了。

由于许多 goroutine 可以同时取票，从它们调用 `notifyListAdd()` 到真正进入 `notifyListWait()` 之间有一小段间隙。票号是按序发放的，但 goroutine 进入链表的顺序未必相同。链表里可能是 `3, 2, 1` 或 `2, 1, 3`，取决于每个 goroutine 到达 `notifyListWait()` 的先后。

goroutine 加入链表的顺序是不保证的。

拿到票之后，goroutine 下一步就是「等」轮到它被通知。这发生在它调用 `notifyListWait(t)` 时，`t` 就是刚拿到的票号。

```
func notifyListWait(l *notifyList, t uint32) {
	lockWithRank(&l.lock, lockRankNotifyList)

	// Return right away if this ticket has already been notified.
	if less(t, l.notify) {
		unlock(&l.lock)
		return
	}

	// Enqueue itself.
	s := acquireSudog()
	...

	if l.tail == nil {
		l.head = s
	} else {
		l.tail.next = s
	}
	l.tail = s
	goparkunlock(&l.lock, waitReasonSyncCondWait, traceBlockCondWait, 3)
	...

	releaseSudog(s)
}
```

锁住 `notifyList` 之后，goroutine 首先检查自己的票是否已被通知。

它把自己的票（`t`）与当前 notify 号相比较。如果 notify 号已经越过了自己的票，说明通知已到达，`notifyListWait()` 直接返回，不进入睡眠。`Cond.Wait()` 随后会重新锁住 `c.L` 再返回给调用者。

当我们看 `Signal()` 和 `Broadcast()` 如何工作时，这个快速检查很重要。如果 goroutine 的票尚未被通知，它就把自己加入等待列表，然后入睡（park），直到被通知。

#### notifyListNotifyOne()

当需要通知一个等待中的 goroutine 时，系统从下一个尚未被通知的票号开始，这个票号由 `l.notify` 追踪。

```
func notifyListNotifyOne(l *notifyList) {
	// Fast path: If there are no new waiters, do nothing.
	if l.wait.Load() == atomic.Load(&l.notify) {
		return
	}

	lockWithRank(&l.lock, lockRankNotifyList)

	// Re-check under the lock to make sure there's something to do.
	t := l.notify
	if t == l.wait.Load() {
		unlock(&l.lock)
		return
	}

	// Move to the next ticket to notify.
	atomic.Store(&l.notify, t+1)

	// Find the goroutine with the matching ticket in the list.
	for p, s := (*sudog)(nil), l.head; s != nil; p, s = s, s.next {
		if s.ticket == t {
			// Found the goroutine with the ticket.
			n := s.next
			if p != nil {
				p.next = n
			} else {
				l.head = n
			}
			if n == nil {
				l.tail = p
			}
			unlock(&l.lock)
			s.next = nil
			readyWithTime(s, 4) // Mark the goroutine as ready.
			return
		}
	}
	unlock(&l.lock)
}
```

还记得我们说 goroutine 进入链表的顺序与票号顺序可能不一致吗？

链表里可能是票号 `2, 1, 3` 这样的顺序，而 `l.notify` 仍然一次只前进一张票。`notifyListNotifyOne()` 会扫描链表，找到票号与当前 `l.notify` 值匹配的 goroutine。找到后，把它从链表中摘除并标记为可运行。

这个票号顺序属于当前 runtime 实现，并不是 `sync.Cond` API 提供的顺序保证。被标记为可运行的 goroutine 还必须竞争获取 `c.L`，它的 `Wait()` 调用才能返回。

也可能出现另一种顺序：某个 goroutine 已经拿到了票，但在 `notifyListNotifyOne()` 运行时还没进入等待列表。

那会发生什么？例如顺序可能是：`notifyListAdd()` -> `notifyListNotifyOne()` -> `notifyListWait()`。

这种情况下，函数会扫描链表但找不到匹配票号的 goroutine。当该 goroutine 最终调用 `notifyListWait()` 时，它会看到自己的票已被通知，于是不进入睡眠。

持票号 3 的 goroutine 还不在链表里

还记得我前面强调的那个重要检查吗？就是 `notifyListWait()` 函数里的：`if less(t, l.notify) { ... }`？

这个检查让票号小于当前 `l.notify` 的 goroutine 能意识到自己的通知已到达。这种情况下，该 goroutine 跳过睡眠，直接从 `notifyListWait()` 返回。不过它仍需在 `Cond.Wait()` 返回之前重新锁住 `c.L`。

所以即使 goroutine 还没进入链表，它的票仍然可以被通知。这就是票号系统提供的重要保证：在 `notifyListAdd()` 之后、`notifyListWait()` 之前到达的通知不会丢失。

#### notifyListNotifyAll()

最后一块是 `Broadcast()`，也就是 `notifyListNotifyAll()`。相比 `notifyListNotifyOne()` 它简单得多：

```
func notifyListNotifyAll(l *notifyList) {
	// Fast path: If there are no new waiters, do nothing.
	if l.wait.Load() == atomic.Load(&l.notify) {
		return
	}

	lockWithRank(&l.lock, lockRankNotifyList)
	s := l.head
	l.head = nil
	l.tail = nil

	atomic.Store(&l.notify, l.wait.Load())
	unlock(&l.lock)

	// Ready all waiters in the list.
	for s != nil {
		next := s.next
		s.next = nil
		readyWithTime(s, 4)
		s = next
	}
}
```

`Broadcast()` 把 `l.notify` 直接推到当前的 `l.wait` 值，这样所有已发放的票都算作已通知。它同时把已在等待列表中的所有 goroutine 摘出并标记为可运行。至于那些已持票但尚未进入链表的 goroutine，它们到达 `notifyListWait()` 时会看到更新后的 `l.notify` 值，因此不会入睡。

用最后一个警告来收尾：这件事很难写对，`sync.Cond` 非常容易误用，并引入棘手难查的问题。讲完技术层面之后，从工程角度我建议你下一步读读 [proposal: sync: remove the Cond type](https://github.com/golang/go/issues/21165)。

```
   Cond.Wait() 的时序（票号是关键）

   goroutine A                     goroutine B（通知方）
   ─────────────                   ─────────────────────
   Lock(c.L)
   检查条件 → false
   notifyListAdd() → t=5          （原子取票，无需内部锁）
        │                          Lock(c.L) / 改共享状态 / Unlock
        │                          Signal() → notify: 5 → 6
        │                              │
        │                              ▼
        │                          notifyListNotifyOne 扫链表
        │                          找 ticket==5，未找到（A 还没入链）
   Unlock(c.L)                    readyWithTime 未发生
   notifyListWait(5)
     less(5, notify=6) == true
     → 立即返回，不睡眠          ← 票号救回了这次「抢跑」的通知
   Lock(c.L)
   检查条件 → true，继续
```

上图是整篇文章的关键：`notifyListAdd()` 早于 `Unlock(c.L)`，`notifyListWait()` 又有 `less(t, l.notify)` 的兜底判断，这两点合起来保证了「通知永不丢失」。

```
   notifyList 结构与两类唤醒

   notifyList
   ┌──────────────────────────────────────────────┐
   │  wait   = 7      (下一张待发票号)              │
   │  notify = 5      (下一张待通知票号)            │
   │  lock   ──────────────────────────────┐       │
   │  head ──▶ [ticket 2] ─▶ [ticket 1] ─▶ [ticket 3] ◀── tail │
   └──────────────────────────────────────────────┘
                        │
        Signal() ───────┴─────────────────────── Broadcast()
        notify 5→6                             notify = wait (7)
        只摘一个匹配 ticket 的 sudog             全部摘出并 ready
        其余继续睡                               各自争抢 c.L 才能返回
```

上图对比 `Signal()` 与 `Broadcast()` 对同一张链表的处理差异：前者按票号精确摘一个，后者一次性清空。

> 💡 **译注**：文中多次出现「atomic」的说法，需要区分层次——`sync.Cond` 保证的是「注册通知与释放锁之间无缝隙」，而不是把两个动作合并成一条原子指令。这个区别在实践中非常关键：如果你自己用 mutex + channel 手写条件等待，几乎必然会在「解锁」与「开始接收」之间留出窗口，从而丢掉通知。这也是 Go 团队在 [issue #21165](https://github.com/golang/go/issues/21165) 里讨论移除 `Cond` 时仍承认其不可替代性的原因。

## 保持联系

嗨，我是 Phuong Le，VictoriaMetrics 的一名软件工程师。上面的写作风格侧重于清晰与简洁，以易于理解的方式解释概念，即使它并不总是与学术上的严谨完全对齐。

如果你发现任何过时内容，或有任何问题，欢迎随时联系我。你可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

相关文章：

- [Golang Series at VictoriaMetrics](https://victoriametrics.com/categories/go-@-victoriametrics)
- [Go I/O Readers, Writers, and Data in Motion.](https://victoriametrics.com/blog/go-io-reader-writer/)
- [How Go Arrays Work and Get Tricky with For-Range](https://victoriametrics.com/blog/go-array/)
- [Slices in Go: Grow Big or Go Home](https://victoriametrics.com/blog/go-slice/)
- [Go Maps Explained: How Key-Value Pairs Are Actually Stored](https://victoriametrics.com/blog/go-map/)
- [Golang Defer: From Basic To Traps](https://victoriametrics.com/blog/defer-in-go/)
- [Inside Go's Unique Package: String Interning Simplified](https://victoriametrics.com/blog/go-unique-package-intern-string/)
- [Go Sync.Once is Simple… Does It Really?](https://victoriametrics.com/blog/go-sync-once/)
- [Vendoring, or go mod vendor: What is it?](https://victoriametrics.com/blog/vendoring-go-mod-vendor/)

## 我们是谁

如果你想监控你的服务、追踪指标、了解一切运行状况，可以看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它是一种快速、**开源**且节省成本的观察基础设施的方式。

而我们是 Gophers，一群热爱研究、实验并分享 Go 及其生态知识的爱好者。

- [go](https://victoriametrics.com/blog/tags/go/)
- [golang](https://victoriametrics.com/blog/tags/golang/)
- [sync](https://victoriametrics.com/blog/tags/sync/)
- [cond](https://victoriametrics.com/blog/tags/cond/)

---

## 总结

**关键结论**

- 在这期间宝可梦可能已经变了，因为消费者 goroutine 可能比 1ms 更晚才醒来（少见），或者其他 goroutine 修改了共享的 pokemon
- 虽然简单，但我们可以提炼出 5 个要点
- 5. sync.Cond 的大部分功能由 Go runtime 通过一个名为 notifyList 的内部数据结构实现，它采用这种基于票号的通知机制

**行文脉络**

- 什么是 sync.Cond？
- 怎么用？
- 内部是怎么工作的
- 保持联系
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
