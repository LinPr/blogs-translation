# Lease 的机制与实现

> 原文标题：Mechanism and implementation of lease
> 原文链接：https://www.cncf.io/blog/2023/11/01/mechanism-and-implementation-of-lease/
> 发布日期：2023-11-01

---

## 核心要点

- Xline 是面向跨数据中心强一致、高性能的分布式 KV 存储，提供 etcd 兼容的 KV、Watch、Lease 等接口；本文只讲 Lease。
- Lease 的本质是「带 TTL 的 key 生命周期绑定」：到期未续约，绑定在租约上的 key 会被自动删除，这让分布式锁免于死锁、服务注册能自动下线。
- 只有 leader 节点维护 `expired_queue`（按到期时间排序的优先队列），follower 上该队列为空——过期判断因此天然是单点职责。
- 租约过期靠一个常驻后台任务 `revoke_expired_leases_task` 定期扫队首，再走与客户端主动删除完全相同的 `LeaseRevoke` 路径。
- `LeaseGrant`/`LeaseRevoke`/`LeaseLeases` 走 Curp 共识；`LeaseKeepAlive`/`LeaseTimeToLive` 依赖只存在于 leader 的过期时间，由 follower 转发给 leader。
- 数据结构三件套：`lease_map`（id → Lease）、`item_map`（key → lease id）、`expired_queue`（过期时间优先队列）。

## 导读

分布式 KV 里的 Lease 常被当成一个「顺手提供的 TTL 功能」，但它其实是分布式系统里最基础的一种活性（liveness）原语：用一份在时间上会自然失效的凭证，把「客户端还活着」这件事变成可自动判定的事实。这篇文章从 Xline 的实现出发，先讲清 Lease 能解决什么（分布式锁、服务注册、授权管理），再逐段拆解源码：租约怎么创建、key 怎么绑定、怎么主动撤销、怎么过期、怎么续约。读完你会知道为什么过期时间只在 leader 上维护，也会理解为什么续约请求可以绕开共识协议。

---

## 1. 引言

Xline 是一个开源的分布式 KV 存储引擎，用于管理少量的关键数据，目标是高性能的数据访问与跨数据中心的强一致性。Xline 提供一系列 etcd 兼容的访问接口，包括 KV、Watch、Lease 等。本文聚焦 Lease 接口。

Lease 是客户端与服务端之间的一种租约机制。类似现实生活中的租车服务：当我们需要用车时，可以向租车公司申请一份租约，租车公司会分配一辆车给我们，并保证在我们与租车公司约定的有效期内，这辆车不会被分配给其他人。如果我们想用更久，可以向租车公司续租。如果不再想用车，可以主动归还取消，也可以等租约到期自动归还。

Lease 在 Xline 中的使用与现实生活中的租车服务非常相似。客户端可以向服务端申请一份租约，服务端随后保证该租约在有效期内不会被撤销。客户端也可以通过相应接口提前结束租约，或延长租约的 TTL。与现实租车不同的是，我们可以把一些 key-value 绑定到租约上，它们会随着租约到期而被删除。

根据上面介绍的 Lease 能力，我们可以在许多场景中用它达成目的，以下是一些常见的 Lease 应用场景：

分布式锁：分布式锁通过若干机制实现，而 Lease 在其中扮演避免死锁的角色。客户端请求分布式锁时会创建一份租约并持续续约，同时写入 key-value 并把它附加到租约上。这个 key-value 代表分布式锁的占用状态；如果持有锁的客户端因故障无法主动释放锁，Lease 机制保证在租约到期后相应的 key-value 被自动删除，从而释放当前锁。

服务注册：注册新服务时创建一份租约，并写入服务相关信息的 key-value 绑定到租约。服务存活期间会持续续约。如果服务故障后无法自动续约，相应的 key-value 会被自动删除，对应服务也就从注册中心下线。

分布式系统中的授权管理：客户端申请租约以获得对资源的权限；如果客户端与服务端失去连接，或因未及时续约导致租约过期，客户端就失去了相应权限。

> 💡 **译注**：为什么这三类场景都绕不开 Lease？因为它们共享同一个难题——「进程没发消息」有两种解释：它死了，或者它只是网络不通/暂时繁忙。靠心跳消息本身无法区分，因为心跳也是消息，也会丢。Lease 把判断权从「收到消息」转成「时间流逝」：只要到期没来续约，一律按失效处理。这是一种乐观的失效检测（failure detector），代价是会产生误判——网络分区期间被误判为死亡的客户端其实还活着，只是它持有的锁已经被别人拿走了。所以基于 Lease 的锁必须配合 fencing token（单调递增的版本号）使用，否则被误判的客户端恢复后仍可能写坏数据。

## 2. 架构

下图是 Lease 实现的一个简单架构示意（见本节末尾）。外部客户端向 Xline 集群发送请求有两种方式。一种是通过 Curp 协议把请求直接广播给集群中所有节点；Curp 模块达成共识后，把请求应用到状态机，也就是写入存储层。

另一种方式是客户端把请求直接发给集群中某个节点的 LeaseServer，这也是与 etcd 兼容的服务请求方式。请求到达 LeaseServer 后会有两条不同的处理路径：大多数请求会通过绑定在该 server 上的 Curp client 广播到集群所有节点；剩下少数请求可能只需要部分节点处理，它们会被转发到特定节点的 LeaseServer，再应用到状态机。

{{< figure src="/images/posts/cncf/581-mechanism-and-implementation-of-lease/01-architecture.svg"
    caption="两条入口：直接走 Curp 广播，或经 LeaseServer 兼容层分流；前者是常态，后者只用于少数无需全局共识的请求。" >}}

## 3. 源码分析

### 源码组织

Lease 相关源码主要存放在以下文件中，大致可分为三部分：

1. RPC 定义：

- `xlineapi/proto/rpc.proto`：Xline 内各 Server 的 rpc 接口定义，包含 LeaseServer 接口定义。
- `xlineapi/proto/lease.proto`：Lease 的 rpc 消息定义。

2. LeaseServer 实现：

- `xline/src/server/lease_server.rs`：负责提供 Lease RPC 服务的实现，主要目的是提供 etcd 兼容接口。如果客户端直接通过外部 curp 发送 propose，这个接口可以省略；而那些不经过共识协议的请求必须经由 LeaseServer 处理。

3. LeaseStore 实现：

- `xline/src/storage/lease_store/lease.rs`：定义 Lease 数据结构，用于存放租约相关信息，例如租约上绑定的所有 key、租约的到期时间、租约的剩余 TTL 等，并为它实现了一些实用方法。
- `xline/src/storage/lease_store/lease_queue.rs`：定义 LeaseQueue 及相关方法。LeaseQueue 是一个由 lease ID 与租约到期时间构成的优先队列，一个常驻后台任务会通过该结构定期捞出所有已过期的 lease ID。
- `xline/src/storage/lease_store/lease_collection.rs`：定义 LeaseCollection 及相关方法。LeaseCollection 是租约核心数据结构的集合，提供租约机制的核心能力。该结构包含三部分：`lease_map` 保存所有 lease 结构；`item_map` 缓存 key 到 lease ID 的映射；`expired_queue` 管理租约到期时间。`expired_queue` 只在 leader 节点上使用，在其他节点上为空。
- `xline/src/storage/lease_store/mod.rs`：LeaseStore 的定义与方法实现。它负责为租约提供存储层抽象，并对外提供所有租约相关操作的存储层接口。其内部包含 LeaseCollection 以及一些与 KvStore 共享的数据结构。

### 租约创建

要使用租约，必须先创建租约，此时需要调用 LeaseServer 提供的 `LeaseGrant` 接口。LeaseGrant RPC 相当直接：分配一个 lease ID，并通过 propose 接口把请求提交给共识协议；一旦达成共识，请求就在 LeaseStore 中执行。

LeaseStore 会在 LeaseCollection 中创建并插入一个新的 lease。核心代码逻辑如下：

```
...  
if is_leader {  
    let expiry = lease.refresh(Duration::ZERO);  
    let _ignore = inner.expired_queue.insert(lease_id, expiry);  
} else {  
    lease.forever();  
}  
let _ignore = inner.lease_map.insert(lease_id, lease.clone());  
...
```

注意，如果当前节点是 leader，它还需要管理租约的到期时间，因此必须通过 `refresh` 方法计算租约到期时间并插入 `expired_queue`。其他节点不需要这一步，只需把新的 lease 插入 `lease_map`。

租约创建完成后，服务端向客户端返回包含 lease ID 的响应。

### 使用租约

拿到 lease ID 后，客户端就可以通过它使用租约。Put 一对 key-value 时可以附带 lease ID。当这个 Put 请求被应用到状态机时，除了把 key-value 直接写入 KvStore 的索引与 DB，还会通过 LeaseCollection 提供的 `detach` 方法把当前 key 从旧租约上分离，再用 `attach` 把需要写入的 key 绑定到新的 lease ID。

```
pub(crate) fn attach(&self, lease_id: i64, key: Vec<u8>) -> Result<(), ExecuteError> {  
    let mut inner = self.inner.write();  
    let Some(lease) = inner.lease_map.get_mut(&lease_id) else {  
        return  Err(ExecuteError::lease_not_found(lease_id));  
    };  
    lease.insert_key(key.clone());  
    let _ignore = inner.item_map.insert(key, lease_id);  
    Ok(())  
}
```

`attach` 的实现是：按 lease ID 找到对应租约，把 key 绑定到租约上，并把 key 到 lease ID 的映射加入 `item_map`。`detach` 是 `attach` 的逆操作，它移除 attach 时插入的内容。

经过上述流程，我们成功把 key 与 lease ID 关联起来。如果租约被主动撤销或超时，该租约及与之关联的所有 key 都会被删除。

### 主动删除租约

删除租约需要使用 `LeaseRevoke` 接口，它在 LeaseServer 中与 `LeaseGrant` 基本一致：两者都把请求交给共识协议处理，唯一区别是 LeaseRevoke 不需要分配 lease ID。

```
let del_keys = match self.lease_collection.look_up(req.id) {  
    Some(l) => l.keys(),  
    None => return Err(ExecuteError::lease_not_found(req.id)),  
};  
if del_keys.is_empty() {  
    let _ignore = self.lease_collection.revoke(req.id);  
    return Ok(Vec::new());  
}  
  
// delete keys ...  
  
let _ignore = self.lease_collection.revoke(req.id);
```

执行 LeaseRevoke 时，它首先尝试查出租约上是否有关联的 key；如果没有，就可以直接通过 LeaseCollection 的 `revoke` 方法移除租约。如果有关联的 key，则需要先从 KV Store 中移除所有关联 key，并在 LeaseCollection 中清理这些 key 与 lease ID 的关系，之后才能从 LeaseCollection 撤销该租约。

### 租约过期

租约过期的流程如下图所示，其中省略了共识部分。

{{< figure src="/images/posts/cncf/581-mechanism-and-implementation-of-lease/02-expire.svg"
    caption="过期与续约共用 expired_queue：续约只是 update 到期时间的位置，过期扫描只从队首 pop，因此每次检查的代价与本次过期数量成正比。" >}}

初始化 LeaseServer 时会创建一个常驻后台的 `revoke_expired_leases_task`，该任务的主要代码如下：

```
loop {  
    // only leader will check expired lease  
    if lease_server.lease_storage.is_primary() {  
        for id in lease_server.lease_storage.find_expired_leases() {  
            let _handle = tokio::spawn({  
                let s = Arc::clone(&lease_server);  
                async move {  
                    let  request = tonic::Request::new(LeaseRevokeRequest { id });  
                    if let Err(e) = s.lease_revoke(request).await {  
                        warn!("Failed to revoke expired leases: {}", e);  
                    }  
                }  
            });  
        }  
    }  
    time::sleep(DEFAULT_LEASE_REQUEST_TIME).await;  
}
```

在负责管理租约到期时间的节点上，这个任务会定期通过 `find_expired_leases` 捞出所有已过期的 lease ID，并调用 lease server 上的 `lease_revoke` 接口删除过期租约——用的正是客户端主动删除租约的同一个接口。

`find_expired_leases` 是 LeaseCollection 中的核心方法，其实现如下：

```
pub(crate) fn find_expired_leases(&self) -> Vec<i64> {  
    let mut expired_leases = vec![];  
    let mut inner = self.inner.write();  
    while let Some(expiry) = inner.expired_queue.peek() {  
        if *expiry <= Instant::now() {  
            #[allow(clippy::unwrap_used)] // queue.peek() returns Some  
            let id = inner.expired_queue.pop().unwrap();  
            if inner.lease_map.contains_key(&id) {  
                expired_leases.push(id);  
            }  
        } else {  
            break;  
        }  
    }  
    expired_leases  
}
```

租约创建时，其到期时间就已经计算好并插入 `expired_queue`。调用 `find_expired_queue` 时，该流程会不断尝试从优先队列头部取出已过期的租约，直到遇到第一个尚未过期的为止，然后返回这一过程中获得的所有 lease ID。

### 租约续约

如果希望创建好的租约持续更久，就需要在客户端与服务端之间维护一条流（stream），客户端定期向服务端发送 `LeaseKeepAlive` 请求。与前面的请求不同，LeaseKeepAlive 不需要经过共识协议，因为它依赖的是只存在于 leader 节点上的租约到期时间，所以只有 leader 节点能处理 LeaseKeepAlive 请求，follower 节点会把请求转发给 leader 处理。转发逻辑可以在 `lease_server.rs` 的源码中找到。

leader 与客户端之间建立流之后，每当 leader 从流中收到一个 lease ID，它就会为租约续约。最终的续约逻辑由 LeaseCollection 提供的 `renew` 方法实现，该方法定义如下：

```
pub(crate) fn renew(&self, lease_id: i64) -> Result<i64, ExecuteError> {  
    let mut inner = self.inner.write();  
    let (expiry, ttl) = {  
        let Some(lease) = inner.lease_map.get_mut(&lease_id) else {  
            return Err(ExecuteError::lease_not_found(lease_id));  
        };  
        if lease.expired() {  
            return Err(ExecuteError::lease_expired(lease_id));  
        }  
        let expiry = lease.refresh(Duration::default());  
        let ttl = lease.ttl().as_secs().cast();  
        (expiry, ttl)  
    };  
    let _ignore = inner.expired_queue.update(lease_id, expiry);  
    Ok(ttl)  
}
```

`renew` 会先检查对应租约是否已过期；若未过期，就重新计算到期时间，然后更新它在 `expired_queue` 中的顺序。

只要客户端与服务端之间的连接未中断，客户端就会持续通过流向服务端发送 LeaseKeepAlive 请求，防止租约超时。上一节提到的租约主要应用场景，几乎都靠这个特性来判断客户端是否正常运行。

### 租约信息读取

Lease 有两个读取接口。一个是 `LeaseTimeToLive`，它会读取租约的详细信息，包括其到期时间。与 LeaseKeepAlive 一样，由于到期时间只存在于 leader 节点，请求需要转发给 leader 处理。

另一个读取接口是 `LeaseLeases`，它列出系统中的所有 lease ID。该接口不需要租约到期时间信息，因此可以直接交给共识协议处理，于是 LeaseServer 中的处理方式与 LeaseGrant、LeaseRevoke 类似。这里不再展开。

`LeaseTimeToLive` 与 `LeaseLeases` 的读取能力最终都由 LeaseCollection 实现，源码如下：

```
pub(crate) fn look_up(&self, lease_id: i64) -> Option<Lease> {  
    self.inner.read().lease_map.get(&lease_id).cloned()  
}  
     
pub(crate) fn leases(&self) -> Vec<Lease> {  
    let mut leases = self  
        .inner  
        .read()  
        .lease_map  
        .values()  
        .cloned()  
        .collect::<Vec<_>>();  
    leases.sort_by_key(Lease::remaining);  
    leases  
}
```

> 💡 **译注**：为什么 `LeaseKeepAlive` 可以不走共识协议？因为租约到期时间从未被复制到 follower——它只存在于 leader 的 `expired_queue` 里，是一份「本地状态」而不是「复制状态」。既然副本根本没有这份数据，让多数节点投票既无意义也无必要，请求只需路由到唯一的权威副本即可。这也解释了 `expired_queue` 在 follower 上被刻意留空的设计：任何在 follower 上重建该队列的尝试都得先把时间基准对齐，而跨节点的单调时钟不可靠，宁可让它空着，等 leader 选举完成后再由新 leader 重建。

## 4. 总结

本文介绍了 Xline 的重要接口 Lease：用户可以通过它实现一组 key 的按时过期，并通过 KeepAlive 接口续约。这一特性还让服务端能够监控客户端状态。依托 Lease 机制的这些特性，衍生出许多典型应用场景，例如本文所述的分布式锁、服务注册、授权管理等。

文章还说明了用户如何使用 Lease 接口，并概述了这一过程中关键功能的实现。如果你想了解更多代码细节，也可以参考我们的开源仓库：<https://github.com/xline-kv/Xline>。

Xline 是用于元数据管理的地理分布式 KV 存储。Xline 项目用 Rust 编写，欢迎参与我们的开源项目！

GitHub 链接：

<https://github.com/xline-kv/Xline>

Xline 官网：[www.xline.cloud](http://www.xline.cloud/)

Xline Discord：

<https://discord.gg/XyFXGpSfvb>

---

## 总结

- Lease 把「客户端是否存活」这个不可直接观测的问题，转换成「租约是否到期」这个可判定问题；它是分布式锁、服务注册、授权管理三类场景的共同底座。
- 实现上的关键取舍是「过期时间只放 leader」。这让 `find_expired_leases` 成为单点操作、让 KeepAlive 绕开共识，代价是 leader 切换时新 leader 需要重建 `expired_queue`。
- 三个数据结构各司其职：`lease_map` 是租约本体，`item_map` 是反向索引（key → lease），`expired_queue` 是时间维度的索引。`attach`/`detach` 维护的是前两者之间的一致性。
- 过期删除复用客户端删除的 `LeaseRevoke` 路径，是一个很务实的设计：过期与主动撤销在语义上确实是同一件事，共用一条代码路径就自动继承了共识、复制与审计行为。
- 注意扫描粒度：`DEFAULT_LEASE_REQUEST_TIME` 决定了过期检测的精度，实际释放时间会晚于名义 TTL。对时序敏感的锁不能假设「TTL 一到锁就立刻可获取」。
- 一句话概括：Lease 用时间替代心跳来做失效判定，用单点权威替代多副本共识来做过期判断——两处简化换来了性能，也各自带来了需要 fencing token 兜底的边界。
