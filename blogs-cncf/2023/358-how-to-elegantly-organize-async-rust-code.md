# 如何优雅地组织 async Rust 代码

> 原文标题：How to elegantly organize async Rust code
> 原文链接：https://www.cncf.io/blog/2023/04/03/how-to-elegantly-organize-async-rust-code/
> 发布日期：2023-04-03
> 原文作者：DatenLord

---

## 核心要点

- async Rust 的两个硬约束是源头：spawn 出去的任务必须是 `'static`，非 `Send` 类型（如 `MutexGuard`）不能跨越 `.await` 点。
- 绕过第二个约束时，单纯的 `drop(lock)` 并不够——编译器目前只按**作用域**推断 future 是否 `Send`，必须显式加一个 `{}` 块。
- 关键论断：这些痛点大多源于**没有把 async 代码与非 async 代码分开**，而不是语言本身的缺陷。
- async 真正必要的场景只有四类：I/O、后台任务、并发任务、等待事件/屏障。
- Curp 重构把服务拆成 async 的 **CurpNode** 与纯同步状态机 **Rawcurp**，锁不再跨越 `.await`，`tick` 从嵌套分支的 `Either` 变成一次 `match` 三个分支。

## 导读

这是一篇写给已经写过 async Rust、被 borrow checker 折磨过的开发者的经验文。作者没有停在「`'static` 很烦」的抱怨上，而是给出一个可操作的架构原则：先把 async 与非 async 代码分开，再让同步部分成为纯状态机。前半部分用三段递进的代码说明为什么「加个作用域」是必要的、以及嵌套作用域为什么会失控；后半部分先归纳 async 的四个真实使用场景，再用 Curp 服务的重构前后对比证明这个原则能落地。最值得带走的是 CurpNode / Rawcurp 这个二分法——它同时解决了锁跨 await 的问题和代码可读性问题。

---

## 摘要

任何写过 async Rust 的人，大概都曾被它要求的各种约束折磨过：spawn 出去的任务上的 `'static` 约束、`MutexGuard` 不能跨越 `.await` 点持有。要克服这些限制，就得精心设计作用域，而这往往会产生晦涩、层层嵌套的代码——开发者难写，reviewer 也难读。在这次分享中，我会先列出自己写 async Rust 代码时踩到的一些痛点；然后指出我们真正需要 async 代码的场景，并论证为什么应该把 async 与非 async 代码分开；最后展示我在最近一次 Curp 重构中是如何实践这一原则的。

## 痛点

### spawn 出去的任务**必须**是 `'static`

当我们创建一个异步任务时，编译器无从得知它会运行多久——它可能是短暂的，也可能一直跑到程序终止。正因如此，编译器要求任务所拥有的所有类型都是 `'static`。

这样的限制常常导致在 spawn 任务之前要做大量 clone。诚然，这些代码帮助程序员更清楚地理解哪些变量的所有权应该转移给新任务，但不幸的是，代码看起来会非常繁琐。

```rust
let a_arc = Arc::clone(&a);
let b_arc = Arc::clone(&b);
tokio::spawn(async move {
    // ...
});
```

### 非 `Send` 变量不能跨越 `.await` 点持有

Tokio runtime 可以在每个 `.await` 处把任务从一个线程移到另一个线程，这就是所有跨越 `.await` 持有的变量都必须是 `Send` 的原因——而这也给写 async 函数带来了很多麻烦。

例如下面这段代码无法编译，因为 `log_l` 是一个非 `Send` 的 `MutexGuard`，不能跨越 `.await` 点持有。

```rust
let mut log_l = log.lock();
log_l.append(new_entry.clone());
broadcast(new_entry).await;
```

由于 broadcast 可能耗时较长，我们其实也不希望 `MutexGuard` 跨越 `.await` 点持有。编译器在指出可能的性能改进点这件事上做得很好。

为了避免这个问题，我们很自然地加一行，在 broadcast 之前把锁 drop 掉。

```rust
let mut log_l = log.lock();
log_l.append(new_entry.clone());
drop(log_l);
broadcast(new_entry).await;
```

遗憾的是，它仍然编译不过。这里的解释来自 tokio 官网：

> *编译器目前只根据**作用域**信息来计算一个 future 是否为 `Send`。希望未来编译器能更新为支持显式 drop，但就目前而言，你必须显式使用一个作用域。*

要绕过去，我们必须把代码包进一个多余的作用域里。代码就不再优雅了 🙁

```rust
{
    let mut log_w = log.write();
    log_w.append(new_entry.clone());
}
broadcast(new_entry).await;
```

如果一个 async 函数需要获取多把锁，就会产生更多嵌套作用域。到了那一步，代码变得既不可读也不可维护。

> *旁注：你可能会问，为什么不用 tokio 提供的异步锁（`tokio::sync::Mutex`）？它可以跨越 `.await` 点持有，能省掉很多麻烦。原因是它在实践中适用场景相对有限。通常我们不希望临界区太长——比如在广播新条目时，我们并不想持有锁。所以要小心异步 mutex，别在无意中用上它。*
>
> 💡 **译注**：这里的取舍值得展开一句。`tokio::sync::Mutex` 的代价不只是「临界区可能变长」，而是它会把「等锁」变成一个真正的 `.await`——任务在等锁期间被挂起、让出线程，随之带来额外的调度开销与潜在的公平性问题。标准库 `Mutex` 在临界区短、竞争低时几乎总是更快。所以判断标准不是「async 代码就该用 async 锁」，而是「临界区里是否真的需要 `.await`」。绝大多数情况下不需要，于是应该用 std 的锁，并把跨 await 的部分挪出临界区——这正是后半篇文章在讲的事。

## async 的真正用武之地

前面这些问题，在我看来根源在于 async 与非 async 代码的分界不够清晰。换句话说，我们在设计应用架构时，可能没有把 async 部分与非 async 部分分开。所以我先梳理一下，究竟哪些场景才真正需要用到 async Rust。

### I/O

你不希望 I/O 阻塞当前线程，因为 I/O 可能耗时很久。异步 I/O 帮助我们在等待 I/O 资源时把控制流让给其他任务。

```rust
// .await will enable other scheduled tasks to progress
let mut file = File::create("foo.txt").await?;

file.write(b"some bytes").await?;
```

### 后台任务

你想 spawn 一个后台任务，在后台处理事情（通常与异步 channel 的接收端配对使用）。

```rust
tokio::spawn(async move {
    while let Some(job) = rx.recv().await {
        // ...
    }
});
```

### 并发任务

你想 spawn 多个任务以利用多核。

```rust
let chunks = data.chunks(data.len() / N_TASKS);
for chunk in chunks {
    tokio::spawn(work_on(chunk));
}
```

### 等待其他事件

你想暂停当前流程，等待其他事件发生。

```rust
// wait for some event
event.listen().await;

// barrier
barrier.wait().await;
```

可以看到，async 代码通常只存在于有限的位置：I/O、并发与后台任务。因此在设计代码时，我们可以有意识地把 async 函数识别出来，并尽可能减少它们的数量。把这两部分分开，不仅能缓解文章开头提到的那些痛点，还能帮助我们理清代码结构。

```rust
// before
{
    let mut log_w = log.write();
    log_w.append(new_entry.clone());
    // ...
}
broadcast(new_entry).await;

// after: move the logic to another function instead

fn update_log(log: &mut Log, new_entry: Entry) {
    log.append(new_entry);
    // ...
}

update_log(&mut log.write(), new_entry.clone());
broadcast(new_entry).await;
```

## 关于最近一次 Curp 大重构

重构之前，由于经过多轮迭代，代码的可读性与结构越来越差。具体来说，我们当时有几套锁结构需要在 Curp server 的各个部分之间共享，而 Curp server 的大多数函数都是 async 的。async 代码与加锁代码混在一起，开发中频繁触发前面提到的那些痛点。

因此我们重组了 Curp server 的结构，把它拆成一个 async 部分 **CurpNode** 和一个非 async 部分 **Rawcurp**：

- CurpNode 只包含 async 代码
  - I/O 任务：接收、发送网络请求，持久化日志条目
  - 后台任务：定期检查 leader 活跃性、在各节点间复制并对齐数据
- Rawcurp 可以被看作一个状态机，它接收来自 CurpNode 的调用并更新状态。它只包含非 async 代码。如果 Rawcurp 需要执行某些异步操作（比如广播心跳），它可以通过返回值与 channel 让 CurpNode 代它发起请求。

下图是这个二分法的数据流，注意最终的执行仍然回到 async 层：

{{< figure src="/images/posts/cncf/358-how-to-elegantly-organize-async-rust-code/01-split-async.svg"
    caption="Curp 重构后的分层：async 的 CurpNode 调用同步状态机 Rawcurp，Rawcurp 只返回「该做什么」的意图，真正的 I/O 与持锁仍在 CurpNode 的 async 上下文中完成。" >}}

以我们的 `tick` 函数为例。重构之前，受限于 `LockGuard` 不能跨越 await 点、以及存在多条逻辑分支这两点，我们不得不这样组织代码：

```rust
loop {
        let _now = ticker.tick().await;
        let task = {
            let state_c = Arc::clone(&state);
            let state_r = state.upgradable_read();
            if state_r.is_leader() {
                if state_r.needs_hb
                {
                    let resps = bcast_heartbeats(connects.clone(), state_r, rpc_timeout);
                    Either::Left(handle_heartbeat_responses(
                        resps,
                        state_c,
                        Arc::clone(&timeout),
                    ))
                } else {
                    continue;
                }
            } else {
                let mut state_w = RwLockUgradableReadGuard::upgrade(state_r);
                // ...
                let resps = bcast_votes(connects.clone(), state_r, rpc_timeout);
                Either::Right(handle_vote_responses(resps, state_c))
            }
        };
        task.await;
    }
```

重构之后，代码的可理解性显著提升，因为所有非 async 的功能都被转移到了 Rawcurp 中。

```rust
loop {
    let _now = ticker.tick().await;
    let action = raw_curp.tick();
    match action {
        TickAction::Heartbeat(hbs) => {
            Self::bcast_heartbeats(Arc::clone(&raw_curp), &connects, hbs).await;
        }
        TickAction::Votes(votes) => {
            Self::bcast_votes(Arc::clone(&raw_curp), &connects, votes).await;
        }
        TickAction::Nothing => {}
    }
}
```

---

## 总结

- **把 async 当默认值，是这类代码失控的根因。** async 函数应该是有理由才存在的东西，而不是一个函数「顺手」就写成 async。
- 两个约束（`'static`、非 `Send` 不可跨 `.await`）不是可以「优化掉」的麻烦，它们直接来自「任务可能在线程间迁移」这一运行时事实，顺着它们设计比对抗它们便宜。
- `drop(lock)` 不生效、必须显式 `{}` 作用域，是编译器当前按作用域推断 `Send` 的实现限制；它恰好也说明「锁的持有范围」应当由代码结构显式表达，而不是靠一句 drop 隐藏。
- 别急着换成 `tokio::sync::Mutex`：它把等锁变成真正的 `.await`，只有在临界区内部确实需要 await 时才是正确选择。
- **CurpNode / Rawcurp 的二分法可以迁移**：任何同时有网络 I/O、后台定时任务和复杂共享状态的 Rust 服务，都可以照这个形状切——async 层负责 I/O 与持锁，同步层负责纯状态迁移。
- `tick` 函数的前后对比最能说明收益：状态机的所有分支被压进一次 `match`，锁的作用域由类型系统自然界定，不再需要手工设计嵌套块。
