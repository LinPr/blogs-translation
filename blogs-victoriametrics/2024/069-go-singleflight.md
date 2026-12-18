# Go Singleflight：融化在你的代码里，而不是在你的数据库里

> 原文标题：Go Singleflight Melts in Your Code, Not in Your DB
> 原文链接：https://victoriametrics.com/blog/go-singleflight/
> 发布日期：2024-09-20

---


## 核心要点

- 虽然有 5 个 goroutine 都要这份数据，fetchData 只跑了 2 次，提升巨大
- 间隔 60ms）去取同一份数据
- 假设在 cache 重建之前有 10,000 个请求同时打进系统，数据库可能瞬间被 10,000 条完全相同的查询压垮
- 在这个峰值期间，singleflight 保证这 10,000 个请求中只有一个真正打到数据库
- 从用法上你可能已经大致猜到内部原理了，singleflight 的整个实现只有约 150 行代码

## 导读

虽然有 5 个 goroutine 都要这份数据，fetchData 只跑了 2 次，提升巨大；间隔 60ms）去取同一份数据；假设在 cache 重建之前有 10,000 个请求同时打进系统，数据库可能瞬间被 10,000 条完全相同的查询压垮。全文分 4 个小节展开。

---

本文是 Go 并发处理系列的一部分：

- [Go sync.Mutex: Normal and Starvation Mode](https://victoriametrics.com/blog/go-sync-mutex/)
- [Go sync.WaitGroup and The Alignment Problem](https://victoriametrics.com/blog/go-sync-waitgroup/)
- [Go sync.Pool and the Mechanics Behind It](https://victoriametrics.com/blog/go-sync-pool/)
- [Go sync.Cond, the Most Overlooked Sync Mechanism](https://victoriametrics.com/blog/go-sync-cond/)
- [Go sync.Map: The Right Tool for the Right Job](https://victoriametrics.com/blog/go-sync-map/)
- [Understanding Go's sync.Map from API to Hash Trie](https://victoriametrics.com/blog/go-sync-map-hash-trie/)
- [Go Sync.Once is Simple… Does It Really?](https://victoriametrics.com/blog/go-sync-once/)
- Go Singleflight Melts in Your Code, Not in Your DB（就是本文）

当你同时收到多个请求，且它们要取的是**同一份数据**时，默认行为是每个请求都各自去数据库取同样的信息。也就是说，同一条查询你执行了好几次——坦白说，这很低效。

多个完全相同的请求打到数据库

这会给数据库带来不必要的负载，进而拖慢一切，不过这事有解。

思路是：只有第一个请求真正去数据库。其余请求等第一个完成。一旦初始请求的数据回来了，其他请求直接拿同样的结果——不需要额外查询。

singleflight 如何抑制重复请求

到这里你应该已经大致明白本文要讲什么了，对吧？

## Singleflight

Go 里的 [singleflight](https://pkg.go.dev/golang.org/x/sync/singleflight) 包就是专门处理刚才讲的那种情况。提醒一下，它不在标准库里，但由 Go 团队维护与开发。

singleflight 保证这些 goroutine 中只有一个真正执行操作（比如从数据库取数据）。对同一份数据（称为一个「key」），任意时刻只允许一个「in-flight」（进行中）操作。

所以，如果在这期间其他 goroutine 请求同一个数据（同一个 key），它们就等着。等第一个完成，其他所有 goroutine 都拿到同样的结果，而不必重复执行操作。

好，废话不多说，我们看一个快速演示，看看 singleflight 实际怎么用：

```
var callCount atomic.Int32
var wg sync.WaitGroup

// Simulate a function that fetches data from a database
func fetchData() (interface{}, error) {
	callCount.Add(1)
	time.Sleep(100 * time.Millisecond)
	return rand.Intn(100), nil
}

// Wrap the fetchData function with singleflight
func fetchDataWrapper(g *singleflight.Group, id int) error {
	defer wg.Done()

	time.Sleep(time.Duration(id) * 40 * time.Millisecond)
	v, err, shared := g.Do("key-fetch-data", fetchData)
	if err != nil {
		return err
	}

	fmt.Printf("Goroutine %d: result: %v, shared: %v\n", id, v, shared)
	return nil
}

func main() {
	var g singleflight.Group

	// 5 goroutines to fetch the same data
	const numGoroutines = 5
	wg.Add(numGoroutines)

	for i := 0; i < numGoroutines; i++ {
		go fetchDataWrapper(&g, i)
	}

	wg.Wait()
	fmt.Printf("Function was called %d times\n", callCount.Load())
}

// Output:
// Goroutine 0: result: 90, shared: true
// Goroutine 2: result: 90, shared: true
// Goroutine 1: result: 90, shared: true
// Goroutine 3: result: 13, shared: true
// Goroutine 4: result: 13, shared: true
// Function was called 2 times
```

这里发生了什么：

我们模拟 5 个 goroutine 几乎同时（彼此间隔 60ms）去取同一份数据。为简单起见，用随机数模拟从数据库取出的数据。

借助 `singleflight.Group`，我们确保只有第一个 goroutine 真正执行 `fetchData()`，其余的都等结果。

`v, err, shared := g.Do("key-fetch-data", fetchData)` 这一行给这批请求分配了唯一的 key（"key-fetch-data"）来追踪。所以如果另一个 goroutine 在第一个还在取数据时请求同一个 key，它会等待结果，而不会发起新调用。

singleflight 实际运行演示

一旦第一次调用结束，所有等待中的 goroutine 都拿到同样的结果，就像输出里那样。虽然有 5 个 goroutine 都要这份数据，`fetchData` 只跑了 2 次，提升巨大。

`shared` 标志确认了结果在多个 goroutine 之间被复用。

*「可是为什么第一个 goroutine 的 `shared` 也是 true？我以为只有等待的那些才会 `shared == true`。」*

是的，如果你觉得只有等待中的 goroutine 才该是 `shared == true`，这确实有点反直觉。

关键在于：`g.Do` 返回的 `shared` 告诉你的是「这个结果是否在多个调用者之间共享过」。它基本上是在说「嘿，这个结果被不止一个调用者用过」。它不是关于「谁执行了函数」，而只是一个「结果被多个 goroutine 复用」的信号。

*「我有 cache，为什么还需要 singleflight？」*

简短回答：cache 与 singleflight 解决的是不同问题，而它们其实配合得非常好。

在有外部 cache（比如 Redis 或 Memcached）的架构里，singleflight 提供了一层额外保护——不仅保护数据库，也保护 cache 本身。

singleflight 与 cache 系统配合工作

此外，singleflight 还能防止 cache miss 风暴（有时称为「cache stampede」）。

正常情况下，当请求要数据时，如果数据在 cache 里，很好——这是 cache hit。如果数据不在 cache 里，这是 cache miss。假设在 cache 重建之前有 10,000 个请求同时打进系统，数据库可能瞬间被 10,000 条完全相同的查询压垮。

在这个峰值期间，singleflight 保证这 10,000 个请求中只有一个真正打到数据库。

不过稍后在内部分实现那一节我们会看到，singleflight 用一个全局锁保护 in-flight 调用的 map，这可能成为每个 goroutine 的单点竞争。它会拖慢速度，特别是在高并发场景下。

下面这个模型对多 CPU 的机器可能更合适：

cache miss 时才使用 singleflight

在这种架构里，只在发生 cache miss 时才使用 singleflight。

### Singleflight 的操作

要用 singleflight，你先创建一个 `Group` 对象，它是追踪与特定 key 关联的进行中函数调用的核心结构。

它有两个关键方法用来防止重复调用：

- `group.Do(key, func)`：执行你的函数，同时压制重复请求。调用 Do 时你传入一个 key 和一个函数；如果该 key 上没有其他执行正在发生，函数就会运行。如果同一个 key 已有执行在进行中，你的调用会阻塞，直到第一个完成并返回同样的结果。
- `group.DoChan(key, func)`：类似 `group.Do`，但不阻塞，而是给你一个 channel（`<-chan Result`）。结果就绪时你会收到它，这适合你希望异步处理结果，或者在多个 channel 上做 select 的场景。

我们在演示里已经看过 `g.Do()` 的用法，来看看怎么用 `g.DoChan()`，改造一下包装函数：

```
// Wrap the fetchData function with singleflight using DoChan
func fetchDataWrapper(g *singleflight.Group, id int) error {
	defer wg.Done()

	ch := g.DoChan("key-fetch-data", fetchData)

	res := <-ch
	if res.Err != nil {
		return res.Err
	}

	fmt.Printf("Goroutine %d: result: %v, shared: %v\n", id, res.Val, res.Shared)
	return nil
}
```

```
package singleflight

type Result struct {
	Val    interface{}
	Err    error
	Shared bool
}
```

老实说，这里用 `DoChan()` 相比 `Do()` 没什么变化，因为我们仍然通过 channel 接收操作（`<-ch`）等待结果，本质上同样是阻塞。

`DoChan()` 真正出彩的地方在于：你想启动一个操作然后去做别的事，而不阻塞这个 goroutine。举例来说，你可以用 channel 更干净地处理超时或取消：

```
func fetchDataWrapperWithTimeout(g *singleflight.Group, id int) error {
	defer wg.Done()

	ch := g.DoChan("key-fetch-data", fetchData)
	select {
	case res := <-ch:
		if res.Err != nil {
			return res.Err
		}
		fmt.Printf("Goroutine %d: result: %v, shared: %v\n", id, res.Val, res.Shared)
	case <-time.After(50 * time.Millisecond):
		return fmt.Errorf("timeout waiting for result")
	}

  return nil
}
```

这个例子也暴露了你在真实场景中可能遇到的几个问题：

- 第一个 goroutine 可能因为网络响应慢、数据库无响应等原因，耗时远超预期。这种情况下，所有等待中的 goroutine 都会被拖得比你想的更久。超时能缓解，但任何新请求仍然会排在第一个后面等待。
- 你要取的数据可能变化很快，等第一个请求结束时，结果可能已经过期了。这意味着我们需要一种方式来让 key 失效，并触发新的执行。

是的，singleflight 提供了 `group.Forget(key)` 方法来处理这类情况，它让你丢弃一个进行中的执行。

`Forget()` 方法把 key 从追踪进行中函数调用的内部 map 中移除。它相当于「让 key 失效」，所以如果你用这个 key 再次调用 `g.Do()`，它会如同一个全新请求那样执行函数，而不是等上一次执行完成。

我们来更新示例，使用 `Forget()` 并看看函数到底被调用了多少次：

```
func fetchDataWrapperWithForget(g *singleflight.Group, id int, forget bool) error {
	defer wg.Done()

	// Forget the key before fetching
	if forget {
		g.Forget("key-fetch-data")
	}

	v, err, shared := g.Do("key-fetch-data", fetchData)
	if err != nil {
		return err
	}

	fmt.Printf("Goroutine %d: result: %v, shared: %v\n", id, v, shared)
	return nil
}

func main() {
	var g singleflight.Group
  wg.Add(3)

	// 2 goroutines fetch the data
	go fetchDataWrapperWithForget(&g, 0, false)
	go fetchDataWrapperWithForget(&g, 1, false)

	// Wait a bit and launch 1 more goroutine
    // Ensures goroutines 0, 1, and 2 overlap
	time.Sleep(10 * time.Millisecond)
	go fetchDataWrapperWithForget(&g, 2, true)

	wg.Wait()
	fmt.Printf("Function was called %d times\n", callCount.Load())
}

// Output:
// Goroutine 0: result: 55, shared: true
// Goroutine 1: result: 55, shared: true
// Goroutine 2: result: 73, shared: false
// Function was called 2 times
```

Goroutine 0 与 Goroutine 1 都用同一个 key（"key-fetch-data"）调用 `Do()`，它们的请求被合并成一次执行，结果在这两个 goroutine 之间共享。

而 Goroutine 2 在运行 `Do()` 之前调用了 `Forget()`。这清掉了与 "key-fetch-data" 关联的先前结果，因此触发了函数的新一次执行。

总结一下：singleflight 虽然有用，但仍有一些边缘情况，例如：

- 如果第一个 goroutine 被阻塞太久，所有等它的其他 goroutine 也会被卡住。这种情况下，使用带超时的 context 或带超时的 select 语句可能是更好的选择。
- 如果第一个请求返回错误或 panic，同样的错误或 panic 会传播给所有等待结果的 goroutine。

如果你已经注意到我们讨论的所有问题，那我们就进入下一节，聊 singleflight 底层到底怎么工作。

## Singleflight 是怎么工作的

从用法上你可能已经大致猜到内部原理了，singleflight 的整个实现只有约 150 行代码。

基本上，每个唯一 key 对应一个管理其执行的结构体。如果某个 goroutine 调用 `Do()` 发现这个 key 已存在，该调用就会阻塞直到第一次执行完成，结构如下：

```
type Group struct {
	mu sync.Mutex       // protects the map m
	m  map[string]*call // maps keys to calls; lazily initialized
}

type call struct {
	wg    sync.WaitGroup   // waits for the function execution
	val   interface{}      // result of the function call
	err   error            // error from the function call
	dups  int              // number of duplicate callers
	chans []chan<- Result  // channels to receive the result
}
```

这里用了两个同步原语：

- Group 的 mutex（`g.mu`）：这把锁保护整个 key 的 map，而不是每个 key 一把锁；它保证增删 key 的线程安全。
- WaitGroup（`g.call.wg`）：WaitGroup 用来等待与特定 key 关联的第一个 goroutine 完成工作。

我们重点看 `group.Do()` 方法，因为另一个方法 `group.DoChan()` 的工作方式类似。`group.Forget()` 方法也很简单，它只是把 key 从 map 里删掉。

当你调用 `group.Do()` 时，它做的第一件事是锁住整个 calls map（`g.mu`）。

*「这对性能不是不好吗？」*

是的，它在某些场景下可能不理想（先做基准测试总是对的），因为 singleflight 锁住的是整个 key 空间。如果你追求更好的性能或处在高并发规模下，一个好的做法是对 key 分片或分散。与其只用一个 singleflight group，你可以把负载分散到多个 group 上，有点像做「multiflight」。

参考这个仓库：[shardedsingleflight](https://github.com/tarndt/shardedsingleflight)。

拿到锁之后，group 查看内部 map（`g.m`），看给定 key 是否已有进行中或已完成的调用。这个 map 记录所有进行中或已完成的工作，key 映射到对应的任务。

如果找到了 key（说明另一个 goroutine 已经在跑这个任务），我们就不发起新调用，而是简单地递增计数器（`c.dups`）来记录重复请求。然后该 goroutine 释放锁，并通过在关联的 `WaitGroup` 上调用 `call.wg.Wait()` 等待原任务完成。

原任务完成后，这个 goroutine 取出结果，避免重复执行任务。

```
func (g *Group) Do(key string, fn func() (interface{}, error)) (v interface{}, err error, shared bool) {
	g.mu.Lock()
	if g.m == nil {
		g.m = make(map[string]*call)
	}

	// If the key is already exist, 
	// increase the duplicate counter and wait for the result
	if c, ok := g.m[key]; ok {
		c.dups++
		g.mu.Unlock()
		c.wg.Wait()

		if e, ok := c.err.(*panicError); ok {
			panic(e)
		} else if c.err == errGoexit {
			runtime.Goexit()
		}
		return c.val, c.err, true
	}

	// Otherwise, create a new call and add it to the map
	c := new(call)
	c.wg.Add(1)
	g.m[key] = c
	g.mu.Unlock()

	// Execute the function
	g.doCall(c, key, fn)
	return c.val, c.err, c.dups > 0
}
```

如果没有其他 goroutine 在处理这个 key，当前 goroutine 就承担执行任务的责任。

此时我们创建一个新的 `call` 对象，加入 map，并初始化它的 WaitGroup。然后解锁 mutex，通过辅助方法 `g.doCall(c, key, fn)` 自己执行任务。任务完成后，所有等待中的 goroutine 通过 `wg.Wait()` 解除阻塞。

这里没什么特别奇怪的，除了错误处理——有三种可能情形：

- 如果函数 panic，我们捕获它，包装成 `panicError`，再抛出 panic。
- 如果函数返回 `errGoexit`，我们调用 `runtime.Goexit()` 来正确退出 goroutine。
- 如果是普通 error，就把错误设置到 call 上。

辅助方法 `g.doCall()` 里的处理才开始变得巧妙。

*「等等，`runtime.Goexit()` 是什么？」*

在深入代码之前快速解释一下：`runtime.Goexit()` 用来停止一个 goroutine 的执行。

当一个 goroutine 调用 `Goexit()` 时它停止，而所有 defer 函数仍会按后进先出（LIFO）顺序执行，跟正常情况一样。它类似 panic，但有几个区别：

- 它不会触发 panic，所以你无法用 `recover()` 捕获它。
- 只有调用 `Goexit()` 的那个 goroutine 会被终止，其他 goroutine 照常运行。

这里有个有趣的怪癖（与本主题没有直接关系，但值得一提）。如果你在主 goroutine 里（比如 `main()` 内）调用 `runtime.Goexit()`，看看会怎样：

```
func main() {
	go func() {
		println("goroutine called")
	}()

  	runtime.Goexit()
	println("main goroutine called")
}

// Output:
// goroutine called
// fatal error: no goroutines (main called runtime.Goexit) - deadlock!
```

发生的事是：`Goexit()` 终止了主 goroutine，但如果还有其他 goroutine 在跑，程序会继续，因为只要至少有一个 goroutine 活跃，Go runtime 就活着。然而一旦没有 goroutine 剩下，它就会以「no goroutines」错误崩溃，算是个好玩的小角落。

回到代码。如果 `runtime.Goexit()` 只终止当前 goroutine 且不能被 `recover()` 捕获，我们怎么检测它是否被调用过？

关键在于：当 `runtime.Goexit()` 被调用时，它之后的任何代码都不会执行。

```
func main() {
	normalReturn := false

	defer func() {
		if !normalReturn {
			println("runtime.Goexit() called")
			return
		}

		println("normal return")
	}()

	runtime.Goexit()
	normalReturn = true
}

// Output:
// runtime.Goexit() called
// fatal error: no goroutines (main called runtime.Goexit) - deadlock!
```

在上面的情况里，调用 `runtime.Goexit()` 之后 `normalReturn = true` 从未执行。所以在 defer 内部，我们可以检查 `normalReturn` 是否仍为 false，从而检测出这个特殊方法被调用过。

下一步是判断任务是否在 panic。为此我们用 `recover()` 作为正常返回的标志，尽管 singleflight 里的实际代码稍微更微妙一些：

```
// doCall handles the single call for a key.
func (g *Group) doCall(c *call, key string, fn func() (interface{}, error)) {
	normalReturn := false
	recovered := false

	defer func() {
		// The case of calling runtime.Goexit() in the task
		if !normalReturn && !recovered {
			c.err = errGoexit
		}
		... // handle each cases
	}()

	func() {
		defer func() {
			if !normalReturn {
				if r := recover(); r != nil {
					c.err = newPanicError(r)
				}
			}
		}()

		c.val, c.err = fn()
		normalReturn = true
	}()

	if !normalReturn {
		recovered = true
	}
}
```

这段代码没有直接在 recover 块里设置 `recovered = true`，而是稍微绕了一下：在 `recover()` 块之后、作为最后一行来设置。

为什么这样能行？

当 `runtime.Goexit()` 被调用时，它终止整个 goroutine，就像 `panic()` 那样。然而如果 `panic()` 被 recover，只有从 `panic()` 到 `recover()` 之间的函数调用链被终止，而不是整个 goroutine。

singleflight 中 panic 与 runtime.Goexit() 的处理

这就是为什么 `recovered = true` 写在包含 `recover()` 的那个 defer 之外——它只会在两种情况下执行：函数正常完成，或 panic 被 recover；而在调用 `runtime.Goexit()` 时不会执行。

接下来我们讨论每种情况如何处理。

```
func (g *Group) doCall(c *call, key string, fn func() (interface{}, error)) {
	...

	defer func() {
		...

		// Lock and remove the call from the map
		g.mu.Lock()
		defer g.mu.Unlock()
		c.wg.Done()
		if g.m[key] == c {
			delete(g.m, key)
		}

		if e, ok := c.err.(*panicError); ok {
			if len(c.chans) > 0 {
				go panic(e)
				select {} // Keep this goroutine around so that it will appear in the crash dump.
			} else {
				panic(e)
			}
		} else if c.err == errGoexit {
			// Already in the process of goexit, no need to call again
		} else {
			// Normal return
			for _, ch := range c.chans {
				ch <- Result{c.val, c.err, c.dups > 0}
			}
		}
	}()
	...
}
```

如果任务在执行期间 panic，panic 会被捕获并以 `panicError` 形式存入 `c.err`，其中同时包含 panic 值与堆栈。singleflight 捕获 panic 是为了优雅清理，但它不会吞掉它——处理完状态之后会重新抛出。

这意味着 panic 会发生在执行任务的那个 goroutine 中（也就是最先启动操作的那个），而所有等待结果的其他 goroutine 也会 panic。

由于这个 panic 发生在开发者代码里，我们得自己妥善处理。

还有一个特殊情形需要考虑：当其他 goroutine 用的是 `group.DoChan()` 并通过 channel 等待结果。这种情况下 singleflight 无法在这些 goroutine 里 panic。取而代之，它会做一个所谓的**不可恢复 panic**（`go panic(e)`），让整个应用崩溃。

最后，如果任务调用了 `runtime.Goexit()`，不需要再做任何事，因为该 goroutine 已经在关闭过程中，我们让它自然发生，不介入。

基本上就这些，除了我们讨论的特殊情况之外并不复杂。

```
   一次 g.Do(key) 的分流

   goroutine A ──▶ g.mu.Lock()
                        │
              ┌─────────┴──────────┐
              │ key 不存在          │ key 已存在
              ▼                    ▼
       new(call) 放入 map      c.dups++
       c.wg.Add(1)             g.mu.Unlock()
       g.mu.Unlock()           c.wg.Wait()  ◀── 阻塞直到 A 完成
              │                    │
       g.doCall(A) ──执行 fn──      │ panic?  → panic(e) / Goexit
              │                    │ Goexit? → runtime.Goexit()
              ▼                    ▼
     c.wg.Done() + delete(map)   拿到 c.val / c.err，shared=true
              │
              ▼
     返回 c.val, c.err, c.dups>0
```

上图是关键路径：同一 key 上只有一个 goroutine 真正执行 `fn`，其余都在 `c.wg.Wait()` 上排队，这正是「融在代码里而不是数据库里」的字面含义。

```
   单个 Group 的竞争点与分片思路

   所有 key ──▶ ┌──────────────────────┐
                │  g.mu（一把全局锁）    │  ◀── 高并发下的单点
                │  map[string]*call     │
                └──────────────────────┘

   分片后：     ┌────────┐ ┌────────┐ ┌────────┐
   key hash % N │ Group0 │ │ Group1 │ │ Group2 │ ...
                └────────┘ └────────┘ └────────┘
                各自独立锁，竞争被摊薄 N 倍
```

上图对比「单 Group」与「sharded singleflight」的锁竞争模型：前者所有 key 争一把锁，后者按 key hash 分散到多个 Group。

> 💡 **译注**：`shared` 的语义容易被误读。它表示「本次返回的结果被多个调用者共享过」（判断依据是 `c.dups > 0`），而不是「我是不是那个等别人的人」。所以发起执行的那个 goroutine 只要有人加入等待，它拿到的 `shared` 同样是 `true`。另外要注意，一旦用 `Forget(key)` 或超时放弃等待，本次调用就不再计入该 key 的共享关系，可能产生额外的数据库查询——这是「防止雪崩」与「保证新鲜度」之间必须做的取舍。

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
- [Vendoring, or go mod vendor: What is it?](https://victoriametrics.com/blog/vendoring-go-mod-vendor/)

## 我们是谁

如果你想监控你的服务、追踪指标、了解一切运行状况，可以看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它是一种快速、**开源**且节省成本的观察基础设施的方式。

而我们是 Gophers，一群热爱研究、实验并分享 Go 及其生态知识的爱好者。

- [go](https://victoriametrics.com/blog/tags/go/)
- [golang](https://victoriametrics.com/blog/tags/golang/)
- [sync](https://victoriametrics.com/blog/tags/sync/)
- [singleflight](https://victoriametrics.com/blog/tags/singleflight/)

---

## 总结

**关键结论**

- 虽然有 5 个 goroutine 都要这份数据，fetchData 只跑了 2 次，提升巨大
- 间隔 60ms）去取同一份数据
- 假设在 cache 重建之前有 10,000 个请求同时打进系统，数据库可能瞬间被 10,000 条完全相同的查询压垮

**行文脉络**

- Singleflight
- Singleflight 是怎么工作的
- 保持联系
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
