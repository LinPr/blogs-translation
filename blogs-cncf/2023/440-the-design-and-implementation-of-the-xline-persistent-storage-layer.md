# Xline 持久化存储层的设计与实现

> 原文标题：The design and implementation of the Xline persistent storage layer
> 原文链接：https://www.cncf.io/blog/2023/06/28/the-design-and-implementation-of-the-xline-persistent-storage-layer/
> 发布日期：2023-06-28

---

## 核心要点

- Xline v0.3.0 引入持久化存储层，把数据从内存落到磁盘，进程崩溃后不再需要从其他健康节点全量拉取数据，恢复时间显著缩短。
- 选型结论是 **RocksDB**：在 Sled、ForestDB、RocksDB、Bbolt、Badger 五个候选里，只有它同时满足性能、生态、维护活跃度和事务 / 批量写等功能要求。
- 这是一个**有意识的取舍**：Xline 的负载以读多写少为主，理论上 B+ Tree 更合适，但 Sled、ForestDB 缺乏生产实践且维护停滞，因此选了 LSM Tree 的 RocksDB。
- 架构上把存储拆成 `StorageEngine`（机制）和 `StorageApi`（策略）两个 trait，中间由 `CurpStore`、`DB` 做转换，将来换引擎不需要大改上层代码。
- 存储按逻辑表划分（curp / lease / kv / auth / user / role / meta，共 7 张），在 RocksDB 侧一一对应 Column Family。
- 恢复顺序有硬约束：`LeaseStore` 必须先于 `KvStore` 恢复，因为后者重建索引时要依赖 lease 信息。

## 导读

这篇来自 DatenLord 团队的客座文章，回答的是「一个用 Rust 写的分布式 KV 存储，应该怎么把数据可靠地落到磁盘上」。文章先用 B+ Tree 与 LSM Tree 的读写放大分析给出选型依据，再落到 Xline v0.3.0 的实际设计：五层架构、两个 trait 的职责切分、七张逻辑表，以及一条有先后依赖的恢复链。读完能拿到的是一套可复用的思路——如何用接口隔离把「引擎选型」这个不可逆决策变成可替换的实现细节。

---

## 引言

在 Xline 早期的原型阶段，我们用内存存储来做数据持久化。这简化了 Xline 原型设计的复杂度，也加快了项目的开发与迭代，但代价同样明显：数据放在内存里，进程崩溃后节点数据的恢复只能依赖从其他健康节点拉取全量数据，恢复时间因此很长。

正是基于这一考虑，Xline 在最新的 v0.3.0 版本中引入了持久化存储层（Persistent Storage Layer），把数据持久化到磁盘，同时向上层调用者屏蔽掉无关的底层细节。

## 存储引擎的选型

目前业界主流的存储引擎大致可以分为基于 B+ Tree 的存储引擎和基于 LSM Tree 的存储引擎两类，两者各有优劣。

### B+ Tree 的读写放大分析

从 B+ Tree 读数据时，需要先沿根节点向下查找索引，直到最终抵达最底层的叶子节点。每一次访问对应一次磁盘 IO。写数据时同理，从根节点开始向下找到合适的叶子节点完成数据插入。

为便于分析，我们做如下假设：B+ Tree 的块大小记为 B，于是每个内部节点包含 O(B) 个子节点，每个叶子节点包含 O(B) 条数据项。假设数据集大小为 N，则 B+ Tree 的高度约为 O(log_B(N/B))。

**写放大**：B+ Tree 中的每次插入操作都会把数据写入叶子节点，与实际数据大小无关。这意味着每次插入都需要写一个大小为 B 的块，因此写放大为 O(B)。

**读放大**：B+ Tree 中的一次查询需要从根节点遍历到某个特定叶子节点，产生的 I/O 次数等于树的高度，约 O(log_B(N/B))。因此读放大为 O(log_B(N/B))。

### LSM Tree 的读写放大分析

在 LSM Tree 中，数据写入时先以追加（append-only）方式写入内存中的文件，即 memtable（Level 0）。当 memtable 达到一定大小，它会被转成不可变的 memtable，并合并到下一层。检索数据时从 memtable 开始查找，若查找失败则继续向更下层查找，直到找到目标元素。LSM Tree 常借助 Bloom Filter 来优化读操作，过滤掉数据库中不存在的元素。

假设数据集大小为 N，放大因子为 k，每一层的最小文件大小为 B，各层文件大小同为 B，但文件数量不同。

**写放大**：假设我们写入一条记录，它在当前层被写入 k 次后会被 compact 到下一层。因此每一层的平均写放大为 ∑(i=1..k) i / k = (k+1)/2。总共有 log_k(N/B) 层，因此写放大为 O(k·log_k(N/B))。

**读放大**：最坏情况下，数据被 compact 到最后一层，需要在每一层都做一次二分查找，直到在最后一层找到数据。

对于最高层 level_i，数据规模为 O(N)，一次二分查找需要 O(log(N/B)) 次磁盘读操作。对于下一层 level_{i-1}，数据规模为 O(N/k)，一次二分查找需要 O(log(N/(kB))) 次磁盘读操作。对于 level_{i-2}，数据规模为 O(N/k²)，一次二分查找需要 O(log(N/(k²B))) 次磁盘读操作。

……

依此类推，最终的读放大可以计算为 R = ∑(i=0..n) log(N/(kⁱ·B)) = O(log²(N/B) / log k)。

> 💡 **译注**：这里的两个结论值得记住——LSM Tree 把随机写变成顺序写，代价是写放大随层数线性增长（O(k·log_k(N/B))）；而读放大则来自「每一层都要查一次」，所以层数越多读越慢，Bloom Filter 只是把「不存在」的情况挡掉，不能减少层数。B+ Tree 正好相反：写放大固定在 O(B)（原地更新，还要考虑页分裂），读放大约等于树高。这就是「读多写少选 B+ Tree、写多读少选 LSM Tree」的由来。

### 小结

从读写放大的分析可以得出结论：基于 B+ Tree 的存储引擎更适合读多写少的场景，基于 LSM Tree 的存储引擎更适合写多读少的场景。

作为一款用 Rust 编写的开源分布式 KV 存储软件，Xline 在选择持久化存储引擎时需要考虑以下几个因素：

1. **性能方面**：存储引擎往往会成为系统的性能瓶颈之一，因此需要选择高性能的存储引擎。高性能存储引擎通常由高性能语言实现，最好还是异步实现。Rust 语言是首选，其次是 C/C++。
2. **开发角度**：优先选择 Rust 语言实现，以减少当前阶段额外的开发工作。
3. **维护角度**：
   - 考察引擎背后的支持方，优先选择大型商业公司和开源社区支持的项目。
   - 应当在业界被广泛使用，便于借鉴调试与调优过程中的经验。
   - 应当有较高的知名度和人气（GitHub stars），以吸引优秀的贡献者。
4. **功能角度**：存储引擎应提供事务语义，支持基本的 KV 操作和批处理操作。

需求的优先级顺序是：功能 > 维护 > = 性能 > 开发。

我们调研了几款开源嵌入式数据库，包括 Sled、ForestDB、RocksDB、Bbolt 和 Badger。其中只有 RocksDB 同时满足了上述四项要求。RocksDB 由 Facebook 实现并开源，已在业界被广泛采用，有良好的生产实践；它同时保持着稳定的发布周期，完美覆盖了我们的功能需求。

Xline 主要服务于跨云数据中心的强一致元数据管理，这类负载以读密集型、写入较少为特征。有些读者可能会问：既然 LSM Tree 的存储引擎更适合写多读少的场景，我们为什么还选 RocksDB？

确实，理论上最合适的存储引擎应该是基于 B+ Tree 的。但考虑到 Sled、ForestDB 这类基于 B+ Tree 的嵌入式数据库缺乏大规模生产实践，且版本维护已经停滞，我们做了取舍，选择 RocksDB 作为 Xline 的存储后端。同时，考虑到将来可能出现更合适的存储引擎，我们在设计持久化存储层时做了良好的接口切分与封装，把将来更换存储引擎的成本降到最低。

## 持久化存储层的设计与实现

在讨论持久化存储层的设计与实现之前，有必要先明确我们对持久化存储的期望与要求：

1. 如前所述，经过权衡我们选择了 RocksDB 作为 Xline 的后端存储引擎。但我们不能排除将来更换这一引擎的可能。因此 `StorageEngine` 的设计应遵循开闭原则（Open-Closed Principle，OCP），支持可配置、易于替换。
2. 需要为上层用户提供基础的键值（KV）接口。
3. 需要实现一套完整的恢复机制。

### 整体架构与写入流程

先看 Xline 当前的整体架构：

{{< figure src="/images/posts/cncf/440-the-design-and-implementation-of-the-xline-persistent-storage-layer/01-architecture.svg" caption="Xline 的五层架构：访问层、共识模块、业务逻辑模块、存储 API 层、存储引擎层。存储 API 层同时为共识模块与业务模块提供各自的 StorageApi。" >}}

自上而下，Xline 的整体架构可以分为访问层、共识模块、业务逻辑模块、存储 API 层和存储引擎层。存储 API 层负责向业务模块和共识模块提供与业务相关的 StorageApi，同时抽象掉底层存储引擎的实现细节。存储引擎层负责真正的数据持久化操作。

下面以一次 PUT 请求为例理解数据写入过程。当客户端向 Xline Server 发起 PUT 请求时，会发生以下事件：

{{< figure src="/images/posts/cncf/440-the-design-and-implementation-of-the-xline-persistent-storage-layer/02-put-flow.svg" caption="PUT 请求的写入路径：KvServer 校验后经 CurpClient 发出 Propose，快路径冲突检测通过即由 cmd_worker 执行，日志提交后 apply 到存储引擎。" >}}

1. `KvServer` 收到客户端的 `PutRequest` 并做合法性校验。请求通过校验后，它用自己的 `CurpClient` 向 `Curp Server` 发送 `propose` RPC 请求。
2. `Curp Server` 收到 `Propose` 请求后，首先进入快路径（fast path）流程。它把请求中的命令存入推测执行池（Speculative Executed Pool，即 `spec_pool`），以判断该命令是否与池中已有命令冲突。若存在冲突，返回 `ProposeError::KeyConflict` 并等待慢路径完成；否则继续走当前快路径。
3. 在快路径中，若某条命令既冲突也不重复，则通过特定 channel 通知后台的 `cmd_worker` 执行。`cmd_worker` 开始执行命令时，会把对应命令存入 `CommandBoard` 以跟踪执行进度。
4. 当集群多节点间达成共识后，状态机日志被提交并持久化到 `CurpStore`。最后日志被 apply，触发业务模块中对应的 `CommandExecutor`。在 apply 过程中，每个 server 自己的 store 模块通过 `DB` 接口负责把实际数据持久化到后端数据库。

### 接口设计

下图展示了 `StorageApi` 与 `StorageEngine` 两个 trait 之间的关系，以及它们对应的数据结构。

{{< figure src="/images/posts/cncf/440-the-design-and-implementation-of-the-xline-persistent-storage-layer/03-interface.svg" caption="两个 trait 的分层关系：StorageApi 由上层模块各自定义，StorageEngine 只提供机制，CurpStore 与 DB 负责两者之间的翻译。" >}}

### 存储引擎层

存储引擎层主要定义 `StorageEngine` trait 及相关错误。`StorageEngine` trait 的定义（`engine/src/engine_api.rs`）：

```
/// Write operation
#[non_exhaustive]
#[derive(Debug)]
pub enum WriteOperation<'a> {
    /// `Put` operation
    Put { table: &'a str, key: Vec<u8>, value: Vec<u8> },
    /// `Delete` operation
    Delete { table: &'a str, key: &'a [u8] },
    /// Delete range operation, it will remove the database entries in the range [from, to)
    DeleteRange { table: &'a str, from: &'a [u8], to: &'a [u8] },
}

/// The `StorageEngine` trait
pub trait StorageEngine: Send + Sync + 'static + std::fmt::Debug {
    /// Get the value associated with a key value and the given table
    ///
    /// # Errors
    /// Return `EngineError::TableNotFound` if the given table does not exist
    /// Return `EngineError` if met some errors
    fn get(&self, table: &str, key: impl AsRef<[u8]>) -> Result<Option<Vec<u8>>, EngineError>;

    /// Get the values associated with the given keys
    ///
    /// # Errors
    /// Return `EngineError::TableNotFound` if the given table does not exist
    /// Return `EngineError` if met some errors
    fn get_multi(
        &self,
        table: &str,
        keys: &[impl AsRef<[u8]>],
    ) -> Result<Vec<Option<Vec<u8>>>, EngineError>;

    /// Get all the values of the given table
    /// # Errors
    /// Return `EngineError::TableNotFound` if the given table does not exist
    /// Return `EngineError` if met some errors
    #[allow(clippy::type_complexity)] // it's clear that (Vec<u8>, Vec<u8>) is a key-value pair
    fn get_all(&self, table: &str) -> Result<Vec<(Vec<u8>, Vec<u8>)>, EngineError>;

    /// Commit a batch of write operations
    /// If sync is true, the write will be flushed from the operating system
    /// buffer cache before the write is considered complete. If this
    /// flag is true, writes will be slower.
    ///
    /// # Errors
    /// Return `EngineError::TableNotFound` if the given table does not exist
    /// Return `EngineError` if met some errors
    fn write_batch(&self, wr_ops: Vec<WriteOperation<'_>>, sync: bool) -> Result<(), EngineError>;
}
```

### 相关错误定义

```
#[non_exhaustive]
#[derive(Error, Debug)]
pub enum EngineError {
    /// Met I/O Error during persisting data
    #[error("I/O Error: {0}")]
    IoError(#[from] std::io::Error),
    /// Table Not Found
    #[error("Table {0} Not Found")]
    TableNotFound(String),
    /// DB File Corrupted
    #[error("DB File {0} Corrupted")]
    Corruption(String),
    /// Invalid Argument Error
    #[error("Invalid Argument: {0}")]
    InvalidArgument(String),
    /// The Underlying Database Error
    #[error("The Underlying Database Error: {0}")]
    UnderlyingError(String),
}
```

`MemoryEngine`（`engine/src/memory_engine.rs`）和 `RocksEngine`（`engine/src/rocksdb_engine.rs`）实现了 `StorageEngine` trait。`MemoryEngine` 主要用于测试，`RocksEngine` 的定义如下：

```
/// `RocksDB` Storage Engine
#[derive(Debug, Clone)]
pub struct RocksEngine {
    /// The inner storage engine of `RocksDB`
    inner: Arc<rocksdb::DB>,
}

/// Translate a `RocksError` into an `EngineError`
impl From<RocksError> for EngineError {
    #[inline]
    fn from(err: RocksError) -> Self {
        let err = err.into_string();
        if let Some((err_kind, err_msg)) = err.split_once(':') {
            match err_kind {
                "Corruption" => EngineError::Corruption(err_msg.to_owned()),
                "Invalid argument" => {
                    if let Some(table_name) = err_msg.strip_prefix(" Column family not found: ") {
                        EngineError::TableNotFound(table_name.to_owned())
                    } else {
                        EngineError::InvalidArgument(err_msg.to_owned())
                    }
                }
                "IO error" => EngineError::IoError(IoError::new(Other, err_msg)),
                _ => EngineError::UnderlyingError(err_msg.to_owned()),
            }
        } else {
            EngineError::UnderlyingError(err)
        }
    }
}

impl StorageEngine for RocksEngine {
    /// omit some code
}
```

### 存储 API 层

#### 业务模块

业务模块中 `StorageApi` 的定义：

```
/// The Stable Storage Api
pub trait StorageApi: Send + Sync + 'static + std::fmt::Debug {
    /// Get values by keys from storage
    fn get_values<K>(&self, table: &'static str, keys: &[K]) -> Result<Vec<Option<Vec<u8>>>, ExecuteError>
    where
        K: AsRef<[u8]> + std::fmt::Debug;

    /// Get values by keys from storage
    fn get_value<K>(&self, table: &'static str, key: K) -> Result<Option<Vec<u8>>, ExecuteError>
    where
        K: AsRef<[u8]> + std::fmt::Debug;

    /// Get all values of the given table from the storage
    fn get_all(&self, table: &'static str) -> Result<Vec<(Vec<u8>, Vec<u8>)>, ExecuteError>;

    /// Reset the storage
    fn reset(&self) -> Result<(), ExecuteError>;

    /// Flush the operations to storage
    fn flush_ops(&self, ops: Vec<WriteOp>) -> Result<(), ExecuteError>;
}
```

在业务模块中，`DB`（`xline/src/storage/db.rs`）负责把 `StorageEngine` 转换成供上层调用的 `StorageApi`。其定义如下：

```
/// Database to store revision to kv mapping
#[derive(Debug)]
pub struct DB<S: StorageEngine> {
    /// internal storage of `DB`
    engine: Arc<S>,
}

impl<S> StorageApi for DB<S>
where
    S: StorageEngine
{
    /// omit some code
}
```

在业务模块中，不同 server 有各自的 Store 后端，核心数据结构就是存储 API 层的 `DB`。

#### 共识模块

Curp 模块的 `StorageApi` 定义位于 `curp/src/server/storage/mod.rs`。

```
/// Curp storage api
#[async_trait]
pub(super) trait StorageApi: Send + Sync {
    /// Command
    type Command: Command;

    /// Put `voted_for` in storage, must be flushed on disk before returning
    async fn flush_voted_for(&self, term: u64, voted_for: ServerId) -> Result<(), StorageError>;

    /// Put log entries in the storage
    async fn put_log_entry(&self, entry: LogEntry<Self::Command>) -> Result<(), StorageError>;

    /// Recover from persisted storage
    /// Return `voted_for` and all log entries
    async fn recover(
        &self,
    ) -> Result<(Option<(u64, ServerId)>, Vec<LogEntry<Self::Command>>), StorageError>;
}
```

`RocksDBStorage`（`curp/src/server/storage/rocksdb.rs`）就是前面架构图中的 `CurpStore`，它负责把 `StorageApi` 转换成底层的 `RocksEngine` 操作。

```
/// `RocksDB` storage implementation
pub(in crate::server) struct RocksDBStorage<C> {
    /// DB handle
    db: RocksEngine,
    /// Phantom
    phantom: PhantomData<C>,
}

#[async_trait]
impl<C: 'static + Command> StorageApi for RocksDBStorage<C> {
    /// Command
    type Command = C;
    /// omit some code
}
```

### 实现细节

#### 数据视图

引入持久化存储层后，Xline 用逻辑表来隔离不同的命名空间。目前这些表在底层 RocksDB 中对应 Column Family。

当前共有以下几张表：

1. `curp`：存储与 curp 相关的持久化信息，包括日志条目、`voted_for` 及对应的 term 信息。
2. `lease`：存储已授予的 lease 信息。
3. `kv`：存储键值信息。
4. `auth`：存储 Xline 中 auth 的启用状态及对应的 enable revision。
5. `user`：存储 Xline 中添加的用户信息。
6. `role`：存储 Xline 中添加的角色信息。
7. `meta`：存储当前已 apply 的日志索引。

#### 可扩展性

Xline 把与存储相关的操作拆成 `StorageEngine` 和 `StorageApi` 两个不同的 trait，并分布到两个不同的层次，以隔离变化。`StorageEngine` trait 提供机制，而 `StorageApi` 由上层模块定义，允许不同模块拥有自己的定义并实现特定的存储策略。存储 API 层的 `CurpStore` 和 `DB` 负责实现这两个 trait 之间的转换。由于上层调用者并不直接依赖底层存储引擎，将来更换存储引擎时，上层模块的代码不需要大规模改动。

#### 恢复过程

对恢复过程而言，有两个重要方面需要考虑：恢复什么数据，以及在什么时候执行恢复。先看不同模块之间涉及恢复的数据。

#### 共识模块

在共识模块中，由于 `RocksDBStorage` 是 `Curp Server` 独占的，恢复过程可以直接加到各自的 `StorageApi` trait 中。具体实现如下：

```
#[async_trait]
impl<C: 'static + Command> StorageApi for RocksDBStorage<C> {
    /// Command
    type Command = C;
    /// omit some code
    async fn recover(
        &self,
    ) -> Result<(Option<(u64, ServerId)>, Vec<LogEntry<Self::Command>>), StorageError> {
        let voted_for = self
            .db
            .get(CF, VOTE_FOR)?
            .map(|bytes| bincode::deserialize::<(u64, ServerId)>(&bytes))
            .transpose()?;

        let mut entries = vec![];
        let mut prev_index = 0;
        for (k, v) in self.db.get_all(CF)? {
            // we can identify whether a kv is a state or entry by the key length
            if k.len() == VOTE_FOR.len() {
                continue;
            }
            let entry: LogEntry<C> = bincode::deserialize(&v)?;
            #[allow(clippy::integer_arithmetic)] // won't overflow
            if entry.index != prev_index + 1 {
                // break when logs are no longer consistent
                break;
            }
            prev_index = entry.index;
            entries.push(entry);
        }

        Ok((voted_for, entries))
    }
}
```

对共识模块而言，恢复过程中首先从底层数据库加载 `voted_for` 值及对应的 term。这是共识算法的安全保障，用于防止在同一 term 内重复投票。随后加载对应的日志条目。

> 💡 **译注**：为什么 `voted_for` 必须先落盘、而且注释里强调 `must be flushed on disk before returning`？因为一个节点如果在 term 内投了票却没持久化，崩溃重启后会「忘记」自己投过谁，可能在同一 term 内再次投票给不同候选人，两个 leader 就可能同时产生——这是 Raft 类算法里最典型的正确性漏洞。日志条目反而可以懒一点，因为它丢了还能从 leader 重新同步。

#### 业务模块

对业务模块而言，不同 server 有不同的 store，并依赖底层 `DB` 提供的机制。因此恢复过程没有定义在 `StorageApi` trait 中，而是作为独立的方法分别存在于 `LeaseStore`（`xline/src/storage/lease_store/mod.rs`）、`AuthStore`（`xline/src/storage/auth_store/store.rs`）和 `KvStore`（`xline/src/storage/kv_store.rs`）中。

```
/// Lease store
#[derive(Debug)]
pub(crate) struct LeaseStore<DB>
where
    DB: StorageApi,
{
    /// Lease store Backend
    inner: Arc<LeaseStoreBackend<DB>>,
}

impl<DB> LeaseStoreBackend<DB>
where
    DB: StorageApi,
{
    /// omit some code
    /// Recover data form persistent storage
    fn recover_from_current_db(&self) -> Result<(), ExecuteError> {
        let leases = self.get_all()?;
        for lease in leases {
            let _ignore = self
                .lease_collection
                .write()
                .grant(lease.id, lease.ttl, false);
        }
        Ok(())
    }
}

impl<S> AuthStore<S>
where
    S: StorageApi,
{
    /// Recover data from persistent storage
    pub(crate) fn recover(&self) -> Result<(), ExecuteError> {
        let enabled = self.backend.get_enable()?;
        if enabled {
            self.enabled.store(true, AtomicOrdering::Relaxed);
        }
        let revision = self.backend.get_revision()?;
        self.revision.set(revision);
        self.create_permission_cache()?;
        Ok(())
    }
}
```

其中 `LeaseStore` 和 `AuthStore` 的恢复逻辑相对简单，这里不再深入。重点看 `KvStore` 的恢复过程，其恢复流程如下图：

{{< figure src="/images/posts/cncf/440-the-design-and-implementation-of-the-xline-persistent-storage-layer/04-kvstore-recovery.svg" caption="KvStore 的恢复流程：先把 kv 表全量载入并设置 current revision，再逐条按 kv.lease 更新 lease 信息、重建索引，最后为各 key 回填 lease_id。" >}}

#### 恢复时机

Xline 中的恢复时机主要发生在系统初次启动时。业务模块的恢复优先，然后是共识模块的恢复。由于 `KvStore` 的恢复依赖 `LeaseStore` 的恢复，`LeaseStore` 的恢复必须先于 `KvStore` 完成。`xline/src/server/xline_server.rs` 中对应的代码如下：

```
impl<S> XlineServer<S>
where
    S: StorageApi,
{
    /// Start `XlineServer`
    #[inline]
    pub async fn start(&self, addr: SocketAddr) -> Result<()> {
        // lease storage must recover before kv storage
        self.lease_storage.recover()?;
        self.kv_storage.recover().await?;
        self.auth_storage.recover()?;
        let (kv_server, lock_server, lease_server, auth_server, watch_server, curp_server) =
            self.init_servers().await;
        Ok(Server::builder()
            .add_service(RpcLockServer::new(lock_server))
            .add_service(RpcKvServer::new(kv_server))
            .add_service(RpcLeaseServer::from_arc(lease_server))
            .add_service(RpcAuthServer::new(auth_server))
            .add_service(RpcWatchServer::new(watch_server))
            .add_service(ProtocolServer::new(curp_server))
            .serve(addr)
            .await?)
    }
```

共识模块的恢复过程（`curp/src/server/curp_node.rs`）如下，函数调用链为：`XlineServer::start` -> `XlineServer::init_servers` -> `CurpServer::new` -> `CurpNode::new`。

```
// utils
impl<C: 'static + Command> CurpNode<C> {
    /// Create a new server instance
    #[inline]
    pub(super) async fn new<CE: CommandExecutor<C> + 'static>(
        id: ServerId,
        is_leader: bool,
        others: HashMap<ServerId, String>,
        cmd_executor: CE,
        curp_cfg: Arc<CurpConfig>,
        tx_filter: Option<Box<dyn TxFilter>>,
    ) -> Result<Self, CurpError> {
        // omit some code
        // create curp state machine
        let (voted_for, entries) = storage.recover().await?;
        let curp = if voted_for.is_none() && entries.is_empty() {
            Arc::new(RawCurp::new(
                id,
                others.keys().cloned().collect(),
                is_leader,
                Arc::clone(&cmd_board),
                Arc::clone(&spec_pool),
                uncommitted_pool,
                curp_cfg,
                Box::new(exe_tx),
                sync_tx,
                calibrate_tx,
                log_tx,
            ))
        } else {
            info!(
                "{} recovered voted_for({voted_for:?}), entries from {:?} to {:?}",
                id,
                entries.first(),
                entries.last()
            );
            Arc::new(RawCurp::recover_from(
                id,
                others.keys().cloned().collect(),
                is_leader,
                Arc::clone(&cmd_board),
                Arc::clone(&spec_pool),
                uncommitted_pool,
                curp_cfg,
                Box::new(exe_tx),
                sync_tx,
                calibrate_tx,
                log_tx,
                voted_for,
                entries,
                last_applied.numeric_cast(),
            ))
        };
        // omit some code
        Ok(Self {
            curp,
            spec_pool,
            cmd_board,
            shutdown_trigger,
            storage,
        })
    }
```

### 性能评估

在 v0.3.0 中，除了引入持久化存储层，我们还对 CURP 的部分实现做了较大重构。重构完成并加入新特性之后，我们近期通过了验证测试与集成测试。性能测试信息已在 Xline v0.4.0 中发布。

**Xline GitHub**：https://github.com/datenlord/Xline

**Xline 官网**：www.xline.cloud

---

## 总结

- **引擎选型是取舍，不是找最优**：按读写放大分析，读多写少的元数据负载应当选 B+ Tree；但生产可用性、维护活跃度、Rust 生态这些「非理论指标」把天平压向了 RocksDB。文章把这个取舍过程完整写出来，比只报结果更有参考价值。
- **两个 trait 隔离了不可逆决策**：`StorageEngine` 提供机制（`get` / `get_multi` / `get_all` / `write_batch`），`StorageApi` 由各上层模块自定义策略，中间由 `CurpStore` 和 `DB` 适配。换引擎时改的是适配层，不是业务代码。
- **逻辑表即 Column Family**：curp、lease、kv、auth、user、role、meta 七张表一一映射到 RocksDB 的 Column Family，命名空间隔离靠引擎原生能力实现，不需要额外加前缀。
- **恢复顺序是有向依赖图**：`LeaseStore` → `KvStore`，因为重建索引要读 lease；`voted_for` 则必须在返回前 fsync，否则会破坏共识算法的安全性保证。
- **注意版本边界**：文章面向 v0.3.0，性能数据在 v0.4.0 才发布；引用代码路径（如 `engine/src/engine_api.rs`）时请以对应 tag 为准，上游结构可能已经调整。
