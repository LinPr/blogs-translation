# 《Designing Data-Intensive Applications》第 2 版 · 第 8 章 读透笔记

> 第 8 章 *Transactions*（原书 p277–344，对应本 PDF p301–368，共 673 页；本章 68 页，是全书最长的一章）
> Martin Kleppmann / Chris Riccomini，O'Reilly
>
> **本文性质**：阅读笔记，不是原书译文。观点经过我重新组织与重述；
> 凡属我补充的解释，均标为 `💡 补充`，未标注的都是原书已有的论述。

---

## 这一章想解决什么

原书开头列了一串「在数据系统的残酷现实里一定会发生的事」：数据库软硬件随时会坏（包括写到一半）、应用随时会崩（包括一串操作做了一半）、网络随时把应用和数据库剪断、多个客户端同时写互相覆盖、客户端读到只更新一半的数据、客户端之间的竞态导致莫名其妙的 bug。要可靠就得处理全部这些，而**实现容错机制本身是巨大的工作量**——你得想清所有出错路径，还得写严格测试证明方案真的有效。

transaction（事务） 就是几十年来对付这件事的默认武器：它把一组读写打包成一个逻辑单元，要么整体提交，要么整体中止（abort/rollback），于是**partial failure（部分失败）**（partial failure）从应用代码里被抹掉了。

但作者立刻泼冷水，本章立场全在这两句话里：**transaction 不是自然规律**，它是为「简化编程模型」被人造出来的，所以有成本；**不是所有应用都需要 transaction**，弱化甚至放弃任务有时确实换来更好的性能或可用性。反过来，缺了 transaction 的代价也很真实：原书点名英国邮政 Horizon 丑闻（第 2 章 p48 谈可靠性时提过）背后的技术成因，很可能就是**底层会计系统缺少 ACID transaction**。

所以本章的任务，是把「你可能需要 transaction」这个模糊判断，变成「**哪个 isolation level（隔离级别） 能防住哪种异常、代价是什么**」的可操作判断。

> 💡 **补充**：本章标题叫 Transactions，但 68 页里真正讲「分布式 atomic commit（原子提交）」（2PC）的只有最后 20 页，前面 45 页全在讲**并发控制**。这反映了一个常被误解的事实：transaction 里最难的、最容易出生产事故的部分是隔离（I），而不是原子（A）。很多人以为「上了 transaction 就安全了」，实际拿到的可能是一个连 write skew（写偏斜） 都防不住的弱 isolation level。

---

## 1. transaction 到底是什么

几乎所有关系数据库和部分非关系数据库支持 transaction，绝大多数沿袭 1975 年 IBM System R（第一个 SQL 数据库）确立的风格。作者说，实现细节变了不少，但**总体思想 50 年几乎没变**：MySQL、PostgreSQL、Oracle、SQL Server 的 transaction 支持与 System R 惊人地相似。

2000 年代后期 NoSQL 兴起，靠新数据模型加上默认内建的 replication（复制） 与 sharding（分片） 来改进关系数据库的现状，**transaction 成了这场运动的主要牺牲品**：那一代数据库要么彻底放弃 transaction，要么把它重新定义成远弱于原有理解的保证。流行信念变成「transaction 本质上不可扩展，任何大规模系统为了性能和可用性都必须放弃 transaction」。

作者明确说这个信念后来**被证明是错的**：CockroachDB、TiDB、Spanner、FoundationDB、YugabyteDB 这些 NewSQL 表明，把**sharding 与 consensus（共识） 协议**结合起来，transaction 系统能扩展到很大的数据量和很高的吞吐，并在规模上提供强 ACID 保证。但结论也不是「所有系统都必须有 transaction」——transaction 有优势也有局限。

> 💡 **补充**：这段历史在工程决策里经常被用反。「transaction 不可扩展」是 2010 年前后被广泛引用的教条，很多团队因此放弃了唯一能保证正确性的工具，转而在应用层手写补偿逻辑——那才是真正不可扩展的东西。准确的说法是「**分布式 transaction 的协调开销不可忽视**」，而不是「transaction 本身不可扩展」。

---

## 2. ACID 的真实含义

ACID 是 1983 年 Härder 和 Reuter 造的词。作者的态度很直接：今天当某个系统宣称「ACID 兼容」时，你其实不清楚能期待什么保证，**ACID 不幸已经主要成了一个营销术语**。（顺带一句：BASE 比 ACID 更含糊，「唯一说得通的 BASE 定义就是『不是 ACID』」。）**这四个字母的含金量差别极大，这是本章第一个要破除的直觉。**

### Atomicity：跟并发无关

日常编程里「原子操作」指别的线程看不到中间结果，那是并发语义。但 **ACID 原子性与并发无关**——并发归 I 管。它描述的是：客户端想做多个写，**做完一部分之后出了故障**（进程崩、网络断、磁盘满、违反完整性约束）该怎么办。答案是：无法完成的写全部丢弃或撤销。作者说了一句很到位的话：**「可中止性（abortability）本来是个比原子性更好的名字」**。没有原子性时，多步修改中途出错，你根本不知道哪些改动生效了；重试又有把某些改动做两遍的风险。有了原子性，中止的 transaction 保证什么都没改，可以安全重试。

### Consistency：这个词被用滥了

| 语境 | 含义 |
|---|---|
| 第 6 章 replication | 副本一致性、异步 replication 下的 eventual consistency（最终一致性） |
| 备份 | **一致快照**：某一时刻的整体状态，且符合 happens-before 关系 |
| 第 7 章 sharding | consistent hashing（一致性哈希） |
| CAP 定理 | 实际指线性一致（linearizability） |
| **ACID 里** | 应用自定义的「数据库处于良好状态」 |

ACID 的一致性指的是你对数据有一些**不变量**（invariants）必须永远为真，比如会计系统里借贷必须平衡。transaction 开始前满足不变量、transaction 中的写又保持有效性，那么不变量永远成立（**执行期间可暂时违反，但提交时必须重新满足**）。想让数据库替你强制，就得把它声明成模式里的约束：外键、唯一性、check 约束；更复杂的有时能用触发器或 materialized view（物化视图）。但**复杂不变量往往无法用数据库提供的约束建模**，那时正确性就是应用的责任。所以作者下了这个判断：**C 取决于应用怎么用数据库，它不是数据库单独的属性。**

> 💡 **补充**：这条判断的实际含义是——「我们用 ACID 数据库」不构成正确性证明。你是否真的把不变量表达成了约束（或用了足够强的隔离级别去保护它），才决定数据会不会坏。第 4.4 节的 write skew 就是「不变量没被数据库保护」的典型死法。

### Isolation：本章真正的主角

多个客户端同时访问数据库，读写不同部分没问题，但访问**相同的记录**就会撞上竞态。最经典的例子：两个客户端同时给计数器加一，各自读、加一、写回，计数器该从 42 变成 44，实际只有 43。教科书把隔离形式化为**serializable（可串行化）**（serializability）：每个 transaction 都可以假装自己是整个数据库上唯一在跑的 transaction，提交后的结果与它们**串行**执行的结果相同。但串行化有性能代价，所以很多数据库用**弱于串行化的隔离**。作者点名一个重要事实：**Oracle 有一个叫 "serializable" 的 isolation level，但实际实现的是 snapshot isolation（快照隔离）**，比 serializable 弱。

### Durability：没有绝对保证

单机上，持久性通常意味着数据写到了非易失存储。普通文件写入会先在内存缓冲，断电就可能丢，所以很多数据库用 `fsync` 确保真的落盘；数据库通常还有预写日志（WAL）做崩溃恢复；MySQL、MongoDB、PostgreSQL 还会给数据存校验和，用于发现损坏或不完整的日志项。在 replication 数据库里，持久性可能意味着数据已 replication 到一定数量的节点，数据库必须等这些 replication 完成才报告提交成功。但**完美的持久性不存在**：所有硬盘和所有备份同时被毁，数据库无能为力。原书用一个边栏把「replication vs 落盘」讲透了，结论是**没有一种技术能提供绝对保证**：

| 做法 | 失效场景 |
|---|---|
| 写磁盘 | 机器坏了数据还在但**取不到**，修好或把盘搬走前不可用 |
| 只靠 replication | **相关故障**（停电、某个输入让所有节点都崩）能一次干掉所有副本，内存数据全丢 |
| 异步 replication | leader 不可用时最近的写会丢 |
| `fsync` | SSD 断电时被证实有时会违反自己承诺的保证；磁盘固件也有 bug（有型号在运行正好 32768 小时后挂掉）；PostgreSQL 曾错误使用 `fsync` 超过 20 年 |
| 存储引擎 × 文件系统 | 两者微妙交互会产生难以定位的 bug，崩溃后文件损坏；一个副本的文件系统错误有时会传染 |
| 长期存放 | 数据会**悄悄腐坏**而无人察觉；坏久了副本和近期备份可能一起坏 |
| SSD | 30%–80% 的盘在头四年至少产生一个坏块，只有部分能被固件纠正；写穿了的盘断电后可能在几周到几月内开始丢数据 |

作者的立场是：只有各种**降低风险**的技术（写盘、复制到远端、备份），且**应该组合使用**；对任何理论上的「保证」都该保留一份怀疑。

> 💡 **补充**：这段把「持久性」从一个布尔值变成了一组风险。正确的提问不是「这个库持久吗」，而是「在我的故障模型下，数据有几份、分布在几个故障域、最近一次可恢复的备份是什么时候」。备份最重要的属性不是「有」，而是「**验证过能恢复**」——原书说的「数据腐坏久了备份也坏」，只有定期做恢复演练才能发现。

---

## 3. 单对象与多对象操作

ACID 里的 A 和 I 都在描述「同一个 transaction 里做多个写」时数据库该怎么办：**原子性**是一串写中途出错就整体丢弃；**隔离性**是并发 transaction 该看到全部写或一个都看不到，而不是子集。这些定义都假设你要**同时修改多个对象**。

原书的例子是邮件应用：为了显示未读数，你可以 `SELECT COUNT(*)`，但邮件多了会很慢，于是把未读数存在另一个字段（反规范化）。于是每来一封新邮件要给未读计数加一，每标记已读要减一。这里就出现两个经典异常：**破坏隔离**（图 8-2）——用户看到邮箱里有未读邮件，计数器却是 0，因为计数增加还没发生，这是**dirty read（脏读）**（dirty read）（作者提醒：如果「邮件计数不准」听起来无所谓，把未读计数换成**账户余额**、把邮件换成**支付交易**再想一遍）；**破坏原子性**（图 8-3）——transaction 中途出错，邮箱内容和计数不同步，原子 transaction 里计数更新失败会连邮件插入一起回滚。

多对象 transaction 需要某种方式确定哪些读写属于同一 transaction。关系数据库通常**基于客户端到服务器的 TCP 连接**：一个连接上 `BEGIN TRANSACTION` 与 `COMMIT` 之间的一切属于同一 transaction，TCP 断了 transaction 必须中止。而**很多非关系数据库没有这种分组方式**：即使有多对象 API（比如 KV 存储的多键 `multi-put`），也不代表有 transaction 语义——命令可能对某些键成功、对某些失败，留下部分更新的状态。

**单对象写。** 原子性和隔离在只改**一个对象**时同样适用。写一个 20 kB 的 JSON 文档时：网络在发完 10 kB 时断了，数据库会存下这不可解析的片段吗？电源在覆盖旧值中途断了，会得到新旧值拼接的结果吗？另一个客户端在写的过程中读，会看到部分更新的值吗？这些结果都极其令人困惑，所以**存储引擎几乎普遍追求在单节点、单对象（如一个键值对）级别提供原子性和隔离**：原子性用日志做崩溃恢复，隔离用每个对象一把锁。有些数据库还提供更复杂的原子操作，比如**自增**（省掉读-改-写循环）和**条件写**（只在值没被别人并发修改时才写，类似 CAS）。原书有个精确的吐槽：严格说 "atomic increment" 里的 atomic 是多线程编程语义，在 ACID 语境下它该叫 **isolated 或 serializable increment**，但大家不这么叫。这些单对象操作很有用（能防住并发写同一对象时的丢失更新），但**不是通常意义上的 transaction**：Aerospike 的 "strong consistency" 模式、Cassandra 与 ScyllaDB 的 "lightweight transactions" 都只在单个对象上提供线性一致的读和条件写，**没有跨多个对象的任何保证**。

**真的需要多对象 transaction 吗。** 某些场景下单对象操作够用，但很多场景需要协调：

| 场景 | 为什么需要 |
|---|---|
| 关系模型外键 | 插入几条互相引用的记录时外键必须正确且最新，否则数据无意义 |
| 图模型 | 顶点有指向其他顶点的边，同理 |
| **文档模型的 denormalization（反规范化）** | 更新单个文档不需要多对象 transaction，但缺 join 的文档库鼓励 denormalization；denormalization 信息要更新时必须一次改多个文档 |
| **secondary index（二级索引）** | 每次改值都要更新索引，而索引在 transaction 看来是**不同的数据库对象**；没有隔离，记录可能出现在一个索引里却不在另一个里 |

不用 transaction 也能实现，但**没有原子性错误处理会复杂得多**，没有隔离会遇到并发问题。

**错误处理与中止。** ACID 数据库的哲学是：一旦有违反原子性、隔离性或持久性的危险，**它宁愿整个放弃 transaction，也不允许半完成的状态存在**。但不是所有系统都这样——**leaderless replication（无主复制） 的数据存储更像「尽力而为」**，能做多少做多少，遇到错误不撤销已经做过的事，**恢复是应用的责任**。作者随后批评了一个很现实的现象：错误不可避免，但很多开发者只想 happy path。流行的 ORM（Rails ActiveRecord、Django）**不重试被中止的 transaction**，错误变成异常冒泡，用户输入被丢弃。「这很可惜，因为回滚 transaction 的全部意义就是为了支持安全重试。」不过重试有五个坑：① transaction 其实成功了但 ack 丢了，重试会执行两次（除非有去重机制）；② 错误来自过载或高争用时，重试让问题更糟（要限次、指数退避、区别对待过载错误）；③ 只有瞬时错误值得重试，永久错误（约束违反）重试无意义；④ transaction 有数据库外副作用时（比如发邮件）副作用可能已经发生；⑤ 客户端在重试过程中崩溃，数据就丢了。

> 💡 **补充**：第 ① 条和去重的关系值得展开，它决定你的重试安不安全。判断标准是**操作是否 idempotent（幂等）**：「余额设为 100」重试一百次结果一样，是 idempotent 的；「余额加 100」重试两次就多了一百块。所以实践中的常见做法不是给 transaction 加重试，而是给每个请求一个唯一 ID、在库里记一张去重表——这正是本章最后一节的思路。

---

## 4. 弱 isolation level（全章最容易混的部分）

![MVCC 的版本链](/images/posts/ddia/ch8/05-mvcc-versions.svg)

先建立这个心智模型：**更新不是原地改，而是「标删旧版本 + 插入新版本」**。
后面的快照隔离、可见性规则、vacuum 全都从这一点推出来。


![防丢失更新的五种手段](/images/posts/ddia/ch8/03-lost-update.svg)

先看这张适用面表：**单机能用的手段，在复制环境下多数会失效**。


前提：如果两个 transaction 不访问相同数据、或都是只读的，可以安全并行。**竞态只在「一个 transaction 读到另一个 transaction 并发修改的数据」或「两个 transaction 想改同一份数据」时才出现。** 并发 bug 极难靠测试发现，因为只有**时机不巧**时才触发，往往罕见且难复现；并发也很难推理，因为大型应用里你并不清楚还有哪段代码在访问数据库。所以数据库长期试图用隔离把并发问题藏起来：理论上 serializable 让你可以假装没有并发，实践中它有性能代价，很多数据库不愿付，于是**普遍使用更弱的 isolation level**——防住一部分问题，但防不住全部，而这些级别**更难理解、会导致微妙的 bug**。

作者在这里给了一个很有力的反驳：

> 面对这类问题的常见评论是「处理金融数据就用 ACID 数据库啊！」——**但这没抓住要点**。即使是很多流行的关系数据库（通常被认为是 ACID 的）也使用弱隔离，所以它们未必能防住这些 bug。

现实后果包括让一家比特币交易所破产、引来金融审计师调查、客户数据被破坏。还有一个安全视角：即使并发问题在正常运行时罕见，也要考虑**攻击者可能故意向你的 API 发一阵高并发请求**来利用这些 bug。

### 4.1 Read Committed（读已提交）

最基础的 isolation level，两个保证：读时**只看到已提交的数据**（无脏读）；写时**只覆盖已提交的数据**（无脏写）。

**无 dirty read。** transaction 写了但还没提交或中止，别人能看到就是 dirty read。read committed 必须阻止它：写要等该 transaction 提交后才对别人可见，而且**提交时它的所有写一次性全部可见**。防它有两条理由：① transaction 更新多行时，dirty read 让另一个 transaction 看到部分更新（图 8-2 里用户看到新邮件但没看到更新后的计数器），可能做出错误决策；② transaction 中止时它的写要回滚，若允许 dirty read，别的 transaction 可能读到**后来被回滚、从未真正提交**的数据，读过未提交数据的 transaction 也得跟着中止，这就是**cascading aborts（级联中止）**（cascading aborts）。

**无 dirty write（脏写）。** 两个 transaction 并发更新同一行，通常假设后写的覆盖先写的；如果**先写的那个属于尚未提交的 transaction**，后写覆盖了未提交的值，就是 dirty write。read committed 通常靠**推迟第二个写**来阻止，直到第一个 transaction 提交或中止。原书的例子很好：二手车网站上 Aaliyah 和 Bryce 同时要买同一辆车，买车需要两次写——更新 listings 的买家、给买家开 invoice。图 8-5 的结果是车卖给了 Bryce（他赢了 listings），账单却开给 Aaliyah（她赢了 invoices）。read committed 阻止这种混搭。**但它挡不住图 8-1 的计数器自增竞态**：那里的第二次写发生在第一个 transaction 提交**之后**，所以不是 dirty write。它仍然错，但原因不同——那属于 lost update（丢失更新）（4.3 节）。

**怎么实现。** read committed 非常流行，是 Oracle、PostgreSQL、SQL Server 等很多数据库的**默认设置**。防 dirty write 一般用**行级锁**：改某行前必须先拿到该行的锁并持有到 transaction 结束，别人要写同一行必须等。防 dirty read 也可以用同一把锁，但**实践中效果不好**：一个长写 transaction 会迫使很多只是来读的 transaction 排队，损害只读 transaction 的响应时间，而且是运维噩梦——应用某处的变慢会通过锁等待连锁影响到完全不相干的地方。更常见的做法（图 8-4）是：对每个被写的行，数据库**同时记住旧的已提交值和新值**；transaction 进行期间别的读 transaction**直接给旧值**，只有新值提交后才切换。这就是 MVCC 的雏形。还有些数据库支持更弱的 **read uncommitted**：防 dirty write 但不防 dirty read，直接返回最新写入值（哪怕未提交），好处是性能更好（不用存两个版本），也能**降低（但不能阻止）**lost update 的概率。

> 💡 **补充**：read committed 是绝大多数人实际在用的级别，而它的两个保证常被高估。它只承诺「你读到的每个值都是提交过的」，**并不承诺这些值来自同一时刻**——这就是下一节 read skew（读偏斜） 的入口。我见过不少团队把「我们用的是 Postgres 默认配置，很安全」当成结论，其实他们在转账、库存、配额这类场景里跑的正是这个级别。

### 4.2 Snapshot Isolation 与 Repeatable Read

只看表面，你会以为 read committed 已经做完了 transaction 该做的所有事。但用这个级别仍然有很多种并发 bug。原书的例子（图 8-6）：Aaliyah 有 $1000，分在两个账户各 $500，一个 transaction 从其中一个账户转 $100 到另一个。她不幸恰好在处理过程中看账户列表，可能看到一个账户**入账前**的余额（$500）、另一个账户**转出后**的余额（$400）。在她看来自己只有 $900——$100 凭空消失了。这个异常叫 **read skew**（读偏斜），属于**nonrepeatable read（不可重复读）**（nonrepeatable read）：如果她在 transaction 结束时再读一次账户 1，会看到不同的值（$600）。read committed 下 read skew 是**可以接受的**：她看到的那些余额在她读时确实都已提交。（顺带澄清：**skew 这个词被用滥了**，之前指负载不均的热点，这里指时序异常。）

对 Aaliyah 来说这不是持久问题，刷新网页大概就正常了。但这种暂时的不一致在两处不可接受：**备份**——备份要 replication 整个数据库，大库耗时几小时，期间写还在继续，于是备份里有些部分是旧版本、有些是新版本；**如果你需要从这个备份恢复，那些不一致（比如消失的钱）就变成永久的了**。**分析查询与完整性检查**——扫描大范围数据的查询如果观察到不同时间点的部分，很可能返回无意义的结果。

**snapshot isolation**（snapshot isolation）是这个问题最常见的解法：每个 transaction 从一个**一致的快照**读数据，即它看到的是该 transaction**开始时**已提交的全部数据。即使数据随后被改了，每个 transaction 只看到那个时间点的旧数据。它对长跑的只读查询（备份、分析）是福音：查询执行期间数据还在变的话，你很难推理查询结果的含义。它也很流行：PostgreSQL、MySQL 的 InnoDB、Oracle、SQL Server 都支持各种变体（细节各不相同）。有些数据库（Oracle、TiDB、Aurora DSQL）甚至把它当**最高**isolation level；BigQuery 这类云数仓也常用它。

**MVCC 怎么实现。** 和 read committed 一样，snapshot isolation 通常用**写锁防 dirty write**，所以写同一行的 transaction 仍会互相阻塞，但**读不需要任何锁**。从性能角度，一条关键原则是：**读不阻塞写，写不阻塞读。** 这使数据库能一边正常处理写、一边对一致快照跑长读查询，两者无锁争用。实现上，数据库把「防 dirty read 时存两个版本」推广为**可能保留一行的多个已提交版本**，因为不同进行中的 transaction 可能需要看到不同时间点的状态。这个技术就是**MVCC（多版本并发控制）**（MVCC）。原书以 PostgreSQL 为例（图 8-7）：transaction 启动时拿到唯一且**单调递增**的 transaction ID（txid），写入的数据都打上写者的 txid（32 位整数，约 40 亿个事务后回绕，`vacuum` 负责清理以保证回绕不影响数据）。每行有 `inserted_by`（插入者 txid）和 `deleted_by`（初始为空）；删除某行**并不真删**，只把 `deleted_by` 设为请求删除的 transaction ID，等确定没有 transaction 还能访问这些数据时再由 GC 移除并释放空间。**更新在内部被翻译成一次删除加一次插入**：transaction 13 从账户 2 扣 $100，于是 accounts 表里账户 2 有两行——余额 $500 被 transaction 13 标记删除，余额 $400 由 transaction 13 插入。一行的所有版本存在同一个数据库堆里，同一行的版本构成链表，可从新到旧或从旧到新遍历。

**可见性规则。** 读时靠 transaction ID 决定哪些行版本可见：① 每个 transaction 开始时记下当时**所有进行中**的其他 transaction，它们做过的写**一律忽略**（即使后来提交了）；② 由**更晚的 transaction ID** 做的写一律忽略，不管是否已提交；③ 由**已中止**transaction 做的写一律忽略，不管中止发生在何时——好处是 transaction 中止时**不需要立刻删掉它写的行**，可见性规则会把它们过滤掉；④ 其余所有写都可见。换成更简洁的表述，一行可见需同时满足：读 transaction 开始时**插入该行的 transaction 已经提交**，且该行没被标记删除，**或者**请求删除的 transaction 在读 transaction 开始时**尚未提交**。长 transaction 可以长时间使用同一个快照，继续读那些（在别人看来）早已被覆盖或删除的值。通过**永不原地更新、每次改值都插入新版本**，数据库能以很小的开销提供一致快照。

**索引怎么办。** 最常见的做法是：每个索引项指向匹配该索引项的行版本之一（最旧或最新），每个行版本可能含指向下一个版本的引用；用索引的查询必须遍历这些行，找到既可见、值又匹配的那个；GC 移除旧版本时相应索引项也可以删掉。PostgreSQL 有优化：如果同一行的不同版本能放在同一个页上，就避免更新索引。有些数据库不存被修改行的完整副本，只存版本间的差异以省空间。CouchDB、Datomic、LMDB 走另一条路：也用 B-tree，但用**不可变（写时复制）**变体——更新时不覆盖树上的页，而是为每个被修改的页创建新副本，并从父页一直到根更新指向。于是**每个写 transaction 创建一个新的 B-tree 根，某个特定的根就是数据库在该时刻的一致快照**；因为后续写不能修改已有 B-tree、只能创建新根，**不需要靠 transaction ID 过滤行**。

**命名混乱（务必记牢）。** MVCC 是实现技术，常用来实现 snapshot isolation，但不同数据库对同一件事实在用了不同名字，同一名字含义也不同：

| 术语 | PostgreSQL | Oracle | MySQL | IBM Db2 |
|---|---|---|---|---|
| **snapshot isolation** | 叫 **"repeatable read"** | 叫 **"serializable"** | — | — |
| **"repeatable read"** | = snapshot isolation | — | MVCC 实现，但**弱于**snapshot isolation | 指**serializable**（serializable） |

根源是 SQL 标准里**没有 snapshot isolation**这个概念——标准基于 System R 1975 年的 isolation level 定义，那时 snapshot isolation 还没发明；标准定义的是 repeatable read，表面上和 snapshot isolation 相似。PostgreSQL 把它的 snapshot isolation 叫 repeatable read，是因为它满足标准要求，这样可以声称符合标准。作者对标准的评价很重：**SQL 标准的 isolation level 定义有缺陷——它含糊、不精确，不像一个标准该有的实现无关性。** 即使多个数据库都实现 repeatable read，它们提供的保证差异巨大；这个级别在研究文献里有形式化定义，但**大多数实现并不满足那个定义。结果就是：没人真正知道 repeatable read 到底是什么意思。**

> 💡 **补充**：这一节直接影响你写配置。「在 Postgres 里设 repeatable read」拿到的是 snapshot isolation（防读偏斜，但不防写偏斜）；「在 Oracle 里设 serializable」拿到的**也是**snapshot isolation；而在 Db2 里设 repeatable read 拿到的却是 serializable。同一个词在三家厂商那里横跨了两个语义层级。**唯一可靠的做法是查你所用的那个具体版本的行为**，而不是相信「我设了 serializable」这句话。

### 4.3 防 lost update

前面讲 read committed 和 snapshot isolation 时，重点都在**只读 transaction 能看到什么**，基本忽略了两个写并发的问题。并发写 transaction 之间还有几种冲突，最著名的是**lost update**（lost update），也就是图 8-1 的两个计数器自增。它发生在应用**读一个值、修改、写回**（读-改-写循环）时：两个 transaction 并发这么做，其中一个修改会丢，因为第二个写没包含第一个修改（可以说后写**覆盖**（clobber）了先写）。这种模式出现在：给计数器自增、更新账户余额；对复杂值做局部修改（往 JSON 文档的列表加元素，要解析、修改、写回整个文档）；两个用户同时编辑 wiki 页面，各自把整页内容发给服务器覆盖。解法有五类，**适用范围差别很大**：

| 解法 | 做法 | 局限 |
|---|---|---|
| **原子写操作** | `UPDATE counters SET value = value + 1 WHERE key='foo'`，读-改-写交给数据库 | 只适用于能用这种操作表达的逻辑；wiki 那种任意文本编辑不行 |
| **显式加锁** | `SELECT ... FOR UPDATE` 锁住要改的行，再做读-改-写 | 容易漏加锁；多对象加锁有死锁风险 |
| **自动检测** | 允许并行执行，transaction 管理器发现 lost update 就中止该 transaction、要求重试 | 不是所有实现都做（**MySQL/InnoDB 的 repeatable read 不检测**） |
| **条件写（CAS）** | `UPDATE ... WHERE id=1234 AND content='old content'`，值没变才写 | 要检查是否生效并重试；replication 的库里不适用 |
| **冲突解决与 replication** | 允许并发写产生多个冲突版本（siblings），事后合并 | 只对**可交换**的更新有效；LWW 容易丢更新 |

几点值得单独展开。**原子操作**通常靠读时对对象加排他锁实现，或强制所有原子操作在单线程执行；遗憾的是 **ORM 框架很容易让你不小心写出不安全的读-改-写**，而不是用数据库的原子操作，这类 bug 很难靠测试发现。**显式加锁**的例子是多人在线游戏里几个玩家同时移动同一个棋子：原子操作不够用，因为应用还要校验这步棋符合规则，那段逻辑没法合理写成数据库查询，于是锁住棋子；可行，但**很容易忘记在代码某处加必要的锁**，锁多个对象还有**死锁**风险，数据库会自动检测并中止其中一个。**自动检测**的好处是**不要求应用代码使用任何特殊的数据库特性**：你可能忘了用锁或原子操作从而引入 bug，但 lost update 检测是自动发生的，因此更不容易出错；它能与 snapshot isolation 高效结合——PostgreSQL 的 repeatable read、Oracle 的 serializable、SQL Server 的 snapshot isolation 都会自动检测并中止冒犯的 transaction，但 **MySQL/InnoDB 的 repeatable read 不检测**（有些作者认为「必须防住丢失更新」才算快照隔离，按这个定义 MySQL 提供的就不是快照隔离）。**条件写（CAS）**是数据库版的原子 CAS，也叫**乐观锁**：比起比较整个内容，更常见的是用一列版本号，每次更新加一，只在版本号未变时才更新；这里有个陷阱——另一个 transaction 并发修改的内容**在 MVCC 可见性规则下可能不可见**，所以很多 MVCC 实现对这种场景开了例外：**其他 transaction 写的值对 UPDATE/DELETE 的 WHERE 子句求值是可见的**，即使它们在快照里并不可见。**replication 场景**下 lost update 多了一个维度：锁和条件写都假设**存在唯一最新副本**，但多主或 leaderless replication 通常允许多个写并发并异步 replication，因此**无法保证单一最新副本**，这些方法不适用；常见做法是允许并发写产生多个冲突版本（siblings），事后用应用代码或特殊数据结构合并——**合并能防 lost update 的前提是更新可交换**（不同副本上以不同顺序应用结果相同），比如计数器自增、往集合加元素，而条件写这类操作**无法变成可交换的**，且很多 replication 数据库默认的 LWW 本身就容易丢更新。

### 4.4 write skew 与 phantom read（幻读）

![write skew 的成因](/images/posts/ddia/ch8/02-write-skew.svg)

这张图是理解 write skew 的关键：**读的那批行和写的那批行不是同一批**，所以哪怕每一步都检查过，两个 transaction 仍能各自把对方的前提抹掉。


前面看的 dirty write 和 lost update，都是不同 transaction 并发**写同一批对象**时的竞态。但那不是全部。

场景：给医生排值班的应用。医院希望任何时刻有多个医生值班，但**绝对必须至少有一个**。医生可以放弃自己的班，条件是**那个班上至少还有一位同事**。Aaliyah 和 Bryce 是同一个班的两位值班医生，两人都不舒服，都决定请假，而且不幸在大致同一时刻点了「下线」（图 8-8）。每个 transaction 里，应用先检查当前是否**有两个或以上**医生值班；是的话就认为其中一位下线是安全的。因为用的是 snapshot isolation，**两个检查都返回 2**，两个 transaction 都继续，各自更新自己的记录下线，两个 transaction 都提交。现在**没有医生值班**了，「至少一位」的要求被违反。

**怎么刻画 write skew。** 这个异常叫**write skew**（write skew）。它**既不是 dirty write 也不是 lost update**，因为两个 transaction 更新的是**两个不同的对象**。冲突不那么明显，但它确实是竞态：如果两个 transaction 一前一后执行，第二个医生会被阻止下线。可以把 write skew 看作**lost update 的推广**：两个 transaction**读同一批对象**、然后各更新其中**一部分**（不同事务可能更新不同对象），就可能发生；特例是两个 transaction 更新**同一个**对象，那就退化成 dirty write 或 lost update。防 lost update 的手段在这里大多失效：**单对象原子操作没用**（涉及多个对象）；**snapshot isolation 里的 lost update 自动检测也没用**——PostgreSQL 的 repeatable read、MySQL/InnoDB 的 repeatable read、Oracle 的 serializable、SQL Server 的 snapshot isolation **都不会自动检测 write skew**，要自动防住它需要**真正的 serializable 隔离**；**约束**也难，因为要表达「至少一位医生值班」需要一个**涉及多个对象**的约束，多数数据库没有内建支持（可以用触发器或物化视图勉强实现）；**显式加锁**是次优选择：`SELECT * FROM doctors WHERE on_call = true AND shift_id = 1234 FOR UPDATE`。

**更多例子。** 原书说，write skew 乍看像冷僻问题，但你一旦意识到它，就会发现到处都是：

| 场景 | 检查什么 | 问题 |
|---|---|---|
| **会议室预订** | 同房间同时段是否已有预订，没有才插入 | snapshot isolation 挡不住别人并发插入冲突的会议 |
| **多人在线游戏** | 加锁能防两人同时移动**同一个**棋子 | **挡不住**把两个不同棋子移到棋盘同一格 |
| **抢注用户名** | transaction 里检查名字是否被占 | snapshot isolation 下不安全；**幸好唯一性约束是简单解法** |
| **防超额消费** | 插入待定支出项，列出账户所有项，检查和为正 | 两个并发插入可能合起来把余额压成负数，而彼此都没发现 |

**phantom read 导致 write skew。** 上面这些例子模式一样，原书归纳成三步：① 一个 `SELECT` **搜索匹配某条件的行**，检查某个要求是否满足（至少两位医生值班、该时段该房间没被订、棋盘那格没别的棋子、用户名没被占、账户里还有钱）；② 根据结果，应用决定怎么办（继续操作，或报错中止）；③ 如果决定继续，就做一次写并提交。**这次写改变了第 ② 步决策的前提**——也就是说，如果你在提交后**重跑第 ① 步的 SELECT，会得到不同的结果**，因为这次写改变了匹配搜索条件的行集合（少了一位值班医生、房间被订了、那格被占了、用户名被占了、钱少了）。步骤顺序可以不同：也可以先写、再 SELECT、最后根据结果决定提交还是中止。关键区别在这里：医生例子里，第 ③ 步修改的行**就是**第 ① 步返回的行之一，所以可以靠第 ① 步加锁让 transaction 安全。**但另外四个例子不同：它们检查的是「不存在」匹配条件的行，而写操作恰好添加了一行匹配同样条件的行。如果第 ① 步的查询没返回任何行，`SELECT FOR UPDATE` 就无处附着锁。** 这种「一个 transaction 的写改变了另一个 transaction 搜索查询的结果」的效应，就叫**phantom read**（phantom read）。snapshot isolation 能在**只读查询**里避免 phantom read，但在这些**读写 transaction**里，phantom read 会导致特别棘手的 write skew。**ORM 生成的 SQL 也容易产出 write skew。**

**materializing conflicts（物化冲突）。** 如果 phantom read 的问题在于「没有对象可以挂锁」，那能不能人为往数据库里引入一个锁对象？会议室例子里，可以设想建一张「时间段 × 房间」的表，每行对应某个房间的某个时间段（比如 15 分钟），提前为所有组合（比如未来六个月）创建好行。想创建预订的 transaction 就可以对目标行加锁（`SELECT FOR UPDATE`），拿到锁之后再检查重叠预订并插入。注意**这张额外的表并不存放预订信息——它纯粹是一堆锁**。这招叫**materializing conflicts（物化冲突）**（materializing conflicts），它把 phantom read 变成了对一组**实际存在**的行的锁冲突。但作者态度很保守：**很难、很容易出错**地想出怎么 materializing conflicts（物化冲突），而且**让并发控制机制渗进应用数据模型很难看**，所以它应当被视为**最后手段**，多数情况下 serializable 隔离更可取。

> 💡 **补充**：write skew 是这一章最值钱的收获，因为它解释了为什么「我每一步都检查过了」仍然会出错。一个很好用的自检句：**我的 transaction 是否先读了一批数据、据此做决定，然后写的行集合与读的行集合不重叠？** 如果答案是「是」，那你就在 snapshot isolation 的射程之外。典型受害者是配额、余额、库存、唯一性、「至少/至多 N 个」这类**基数约束**——它们全都是「检查一批行，然后写另一批行」。

---

## 5. serializable

![isolation level 的强度阶梯](/images/posts/ddia/ch8/01-levels.svg)


到这儿作者做了一次坦率的总结，说这是个令人沮丧的局面：isolation level 难以理解且实现不一致；**光看应用代码很难判断它在某个 isolation level 下是否安全**（尤其大应用里你不知道还有什么在并发发生）；**没有好工具帮我们检测竞态**——静态分析理论上可能有帮助，但研究技术还没进入实用，而测试并发问题很难，因为它们通常不确定，只有时机不巧时才出问题。这不是新问题，从 1970 年代引入弱 isolation level 起就这样。研究界一直给的答案很简单：**用 serializable 隔离！**

serializable 是最强的 isolation level：即使 transaction 并行执行，**最终结果与串行执行相同**。于是数据库保证：如果 transaction 单独跑是正确的，并发跑也继续正确——**数据库阻止了所有可能的竞态**。那为什么不是所有人都在用？因为要看实现方式和性能。今天提供 serializable 的数据库大多用三种技术之一：**字面意义上按串行顺序执行**、**two-phase locking（两阶段锁定）（two-phase locking, 2PL） 2PL**（几十年来是唯一可行选择）、**乐观并发控制如 Serializable Snapshot Isolation（可串行化快照隔离）（Serializable Snapshot Isolation, SSI） SSI**。

### 5.1 真正的串行执行

避免并发问题最简单的办法就是**彻底消除并发**：在单线程上按串行顺序一次只执行一个 transaction。这样完全绕开检测和防止冲突的问题，得到的隔离**按定义就是 serializable**。这想法看起来显而易见，但直到 2000 年代数据库设计者才认为单线程执行是可行的。什么变了？两个发展：**内存变便宜了**，很多场景下可以把整个活跃数据集放进内存，transaction 执行远快于等磁盘加载；数据库设计者意识到 **OLTP transaction 通常很短**，只做少量读写，而长时间的分析查询通常是只读的，可以在串行执行循环**之外**用 snapshot isolation 跑在一致快照上。代表系统是 VoltDB/H-Store、Redis、Datomic。为单线程执行设计的系统有时比支持并发的系统性能更好，因为**避免了锁的协调开销**，但**吞吐受限于单核**。

**把 transaction 封装进存储过程。** 早期数据库设想过「一个 transaction 囊括整个用户活动流程」（订机票：搜航线、比价、选座、填乘客、付款）。可惜**人类做决定和反应非常慢**：如果 transaction 要等用户输入，数据库就得支持极其大量的并发 transaction，其中大多数空闲。多数数据库做不到，所以几乎所有 OLTP 应用都靠**避免在 transaction 里交互式等待用户**来保持 transaction 短小。在 Web 上这意味着**transaction 在同一个 HTTP 请求内提交**，不跨请求。即使把人从关键路径拿掉了，transaction 仍以交互式客户端/服务器风格一句一句执行：应用发查询、读结果、可能据此再发查询……**这种风格把大量时间花在网络上**。所以如果禁止并发、一次只处理一个 transaction，吞吐会惨不忍睹——数据库大部分时间在等应用发下一条查询。因此单线程串行 transaction 处理的系统**不允许交互式的多语句 transaction**：应用要么把 transaction 限制成单条语句，要么**把整个 transaction 代码提前提交给数据库**，即**存储过程**。只要 transaction 需要的数据都在内存里，存储过程就能执行得非常快，不用等任何网络或磁盘 IO。

存储过程名声不太好：**各家有自己的语言**（PL/SQL、T-SQL、PL/pgSQL），没跟上通用语言的发展，看起来古老且缺少库生态；**数据库里的代码难以管理**——更难调试、更难纳入版本控制和部署、更难测试、难接入监控；**数据库比应用服务器对性能敏感得多**（一个实例常被很多应用服务器共享），一个写得糟的存储过程造成的麻烦远大于应用服务器里同样糟的代码；**多租户系统允许租户写存储过程时**，在内核同一进程执行不受信代码是安全风险。不过这些可以克服：现代实现已放弃 PL/SQL，改用通用语言——VoltDB 用 Java 或 Groovy，Datomic 用 Java 或 Clojure，Redis 用 Lua，MongoDB 用 JavaScript。存储过程还有一个用处：**当应用逻辑不容易放在别处时**，比如用 GraphQL 的应用通过代理直接暴露数据库，代理不支持复杂校验逻辑时可以把逻辑嵌进数据库。有了存储过程和内存数据，全部 transaction 单线程执行就可行了。**VoltDB 还用存储过程做 replication**：不是把写从一个节点拷到另一个节点，而是**在每个副本上执行同一个存储过程**，因此要求存储过程**确定性**（比如要用当前时间必须通过特殊的确定性 API）。这叫**state machine replication（状态机复制）**（state machine replication），第 10 章会再讲。

**sharding 与小结。** 串行执行把吞吐限制在**单机单核**。要扩展就 sharding：如果能找到一种 sharding 方式，使每个 transaction 只需读写**单个 sharding**内的数据，那么每个 sharding 就可以有自己的 transaction 处理线程，彼此独立；这时可以给每核一个 sharding，吞吐**随核数线性扩展**。但跨 sharding transaction 需要数据库在它触及的所有 sharding 间协调，存储过程要在所有 sharding 上**同步推进**（in lockstep）。跨 sharding 比单 sharding**慢得多**：VoltDB 报告的跨 sharding 写吞吐约每秒 1,000 次，比单 sharding 低几个数量级，而且**加机器也无法提升**。能不能做到单 sharding，很大程度取决于数据结构：简单键值数据容易 sharding，有多个 secondary index 的数据很可能需要大量跨 sharding 协调。串行执行的四个约束条件（全章最实用的清单之一）：**每个 transaction 必须小而快**，因为**只要一个慢 transaction 就能卡住全部处理**；最适合**活跃数据集能放进内存**的场景；**写吞吐必须低到单核能处理**，否则需要 sharding 且不能跨 sharding；跨 sharding transaction 可行但**吞吐难以扩展**。

### 5.2 two-phase locking（2PL）

大约 30 年里，数据库实现 serializable 只广泛使用一种算法：**two-phase locking**（two-phase locking, 2PL）（2PL），有时叫 strong strict 2PL（SS2PL）以区别于其他变体。作者特意用边栏警告：**2PL 不是 2PC**。2PL 提供 serializable 隔离，2PC 提供分布式数据库中的 atomic commit；为避免混淆，最好把它们当作完全独立的概念，忽略名字上不幸的相似性。

前面说过锁常用于防 dirty write。**2PL 类似，但锁的要求强得多**：允许多个 transaction 并发读同一对象（只要没人在写），但**一旦有人要写（修改或删除）某对象，就要求独占访问**：如果 transaction A 读过某对象、B 想写它，**B 必须等 A 提交或中止**才能继续；如果 transaction A 写过某对象、B 想读它，**B 必须等 A 提交或中止**才能继续（**2PL 下不接受读旧版本**）。所以在 2PL 里，**写者不只阻塞写者，还阻塞读者，反之亦然**。snapshot isolation 那句「读不阻塞写、写不阻塞读」的口头禅，正好抓住了它与 2PL 的关键差别。另一方面，因为 2PL 提供 serializable，它防住了前面所有竞态，**包括 lost update 和 write skew**。

**实现。** 2PL 被 MySQL/InnoDB 和 SQL Server 的 serializable、以及 Db2 的 repeatable-read 使用。锁有两种模式（共享/排他，即多读单写锁）：想**读**先拿**共享**锁（多个事务可同时持有，但已有排他锁就得等）；想**写**先拿**排他**锁（不允许任何其他事务持锁）；先读后写可以把共享锁**升级**为排他锁；**拿到锁后必须持有到 transaction 结束**。这就是「两阶段」的由来：第一阶段（**增长阶段**）获取锁，第二阶段（**收缩阶段**）释放所有锁，两个阶段不能重叠——**一旦释放了某把锁，就不能再获取新锁**。因为锁太多很容易死锁（A 等 B、B 等 A），数据库自动检测并中止其中一个，被中止的 transaction 需应用重试。

**性能。** 2PL 最大的缺点、也是它自 1970 年代以来没能成为多数系统默认值的原因，就是性能：**吞吐和响应时间都明显差于弱隔离**。一部分是获取释放大量锁的开销，更重要的是**并发度降低**——按设计，只要两个并发 transaction 可能以任何方式造成竞态，其中一个就必须等另一个完成。原书举了个很有说服力的例子：如果一个 transaction 需要读整张表（备份、分析查询、完整性检查），它必须对整张表加共享锁——得先等所有正在写该表的 transaction 完成，然后在整表被读期间（大表可能很久），所有想写该表的 transaction 都被阻塞。**实际上数据库在相当长一段时间里对写入不可用了。** 所以跑 2PL 的数据库延迟可以相当不稳定，有争用时**高百分位会非常慢**：**只要一个慢 transaction，或一个访问大量数据、获取大量锁的 transaction，就可能让系统其余部分停摆。** 死锁在基于锁的 read committed 下也会发生，但在 2PL 下**频繁得多**，而重试意味着把活重做一遍，如果死锁频繁就是大量浪费的工作。

**predicate lock 与 index-range locking。** phantom read——一个 transaction 改变了另一个 transaction 搜索查询的结果——是**serializable 必须防住**的。会议室例子里，如果一个 transaction 搜索了某房间某时间窗的已有预订，另一个 transaction 就**不允许**并发插入或更新同房间同时段的预订（并发插入其他房间的、或不重叠时段的是允许的）。怎么实现？概念上需要**predicate lock（谓词锁）**（predicate lock）：它和共享/排他锁类似，但**不属于某个特定对象（比如表里的一行），而属于所有匹配某个搜索条件的对象**。想读匹配某条件的对象，必须对查询条件获取**共享模式**的 predicate lock；想插入、更新或删除任何对象，必须**先检查旧值或新值是否匹配任何已存在的 predicate lock**，若匹配且被别的 transaction 持有就得等。关键想法是：**predicate lock 连数据库中尚不存在、但将来可能被添加的对象（幻影）也管住**。

可惜**predicate lock 性能不好**：活跃 transaction 的锁一多，检查匹配锁就很耗时。所以多数 2PL 数据库实现的是**index-range locking（索引范围锁）**（index-range locking，也叫 next-key locking），即 predicate lock 的简化近似。**把谓词放宽成匹配更大集合的对象是安全的**：比如「房间 123 在正午到 1 点」可以近似成锁「房间 123 的任意时间」，或锁「所有房间在正午到 1 点」——任何匹配原谓词的写必然也匹配这些近似。于是数据库可以**直接在索引项上挂共享锁**（表示「有事务搜过房间 123 的预订」），或在**索引的一段值范围上挂共享锁**。另一个 transaction 要插入、更新或删除同房间和/或重叠时段的预订，就必须更新索引的同一部分，从而撞上共享锁、被迫等候。这为 phantom read 和 write skew 提供了有效保护；index-range locking**不如 predicate lock 精确**（可能锁住比严格所需更大的范围），但开销低得多，是不错的折中。如果**没有合适的索引可以挂范围锁**，数据库可以退回**对整张表加共享锁**——性能不好（阻塞所有其他写），但至少安全。

> 💡 **补充**：这里藏着一个很实际的调优结论——**2PL 数据库的 serializable 性能强烈依赖索引设计**。谓词条件能命中索引，锁就落在窄范围；命中不了，退化成整表锁，写入直接停摆。所以「开了 serializable 之后系统卡死」这类事故，排查方向往往不是 isolation level 本身，而是某个查询的 WHERE 条件上没有索引。

### 5.3 Serializable Snapshot Isolation（SSI）

![2PL 与 SSI 的根本差别](/images/posts/ddia/ch8/04-2pl-vs-ssi.svg)

两者的差别可以压成一句话：**2PL 把冲突变成等待，SSI 把冲突变成中止**。
这也解释了为什么 SSI 场景下必须准备好重试——它靠失败来保证正确性。


到这儿本章画了一幅灰暗的图：一边是**性能不好的 serializable 实现**（2PL）**或扩展性不好的**（串行执行），另一边是**性能好但容易出各种竞态**的弱隔离。**serializable 与良好性能真的根本对立吗？** 看起来不是。**Serializable Snapshot Isolation**（Serializable Snapshot Isolation, SSI）提供完整的 serializable，而相比 snapshot isolation 只有很小的性能代价。SSI 比较新，最早在 2008 年被描述，今天用在单机数据库（PostgreSQL 的 serializable、SQL Server 的 In-Memory OLTP/Hekaton、HyPer）、分布式数据库（CockroachDB、FoundationDB），以及 BadgerDB 这类嵌入式存储引擎里。

**悲观 vs 乐观。** 2PL 是**悲观**的：只要有可能出问题（比如别的事务持着锁），就等局势安全了再动，类似互斥锁。**串行执行是悲观到极致**：基本等价于每个 transaction 在整个执行期间对全库（或一个分片）持排他锁，我们用「让 transaction 执行得非常快」来补偿。**SSI 是乐观**的：遇到可能危险的事**不阻塞，让 transaction 继续跑**，指望一切都会好起来；当 transaction 想提交时才检查是否发生了坏事（违反隔离），是的话中止并重试——**只有 serializable 执行的 transaction 才被允许提交**。乐观并发控制是个老想法；**高争用下它表现很差**（很多事务试图访问同一批对象），会导致很高比例的中止，如果系统已经接近最大吞吐，重试带来的额外负载会让性能更糟。但如果**有足够空闲容量、且争用不太高**，乐观技术往往比悲观更好。争用可以用**可交换的原子操作**降低：比如多个 transaction 并发给计数器自增，自增顺序无关紧要（只要不在同一事务里读它），这些并发自增可以都不冲突地应用。SSI 基于 snapshot isolation，**在其之上增加了一个检测读写之间串行化冲突、并判定哪些 transaction 要中止的算法。**

**基于过期前提做决策。**

![SSI 的两个检测点](/images/posts/ddia/ch8/06-ssi-detection.svg)

两次检测各管一半：一个查「我读时有没有被我忽略的写」，另一个查「我写时有没有人读过这段数据」。都不阻塞，只在中止时生效。
 前面讲 snapshot isolation 下的 write skew 时，有个反复出现的模式：transaction 读数据、检查查询结果、**基于看到的结果决定采取动作**。但在 snapshot isolation 下，**到提交时原始查询的结果可能已经不再最新**。换个说法：transaction 是**基于一个前提（premise）**行动的——那个前提在 transaction 开始时为真（比如「当前有两位医生值班」）；后来当 transaction 想提交时，原始数据可能已经变了，**前提可能不再成立**。当应用发出查询，数据库并不知道应用逻辑如何使用结果。为了安全，数据库必须假设**查询结果的任何变化（前提的变化）都可能使该 transaction 的写无效**——transaction 里的查询与写之间可能存在**因果依赖**。要提供 serializable，数据库必须检测「transaction 可能基于过期前提行动了」的情况并中止它。两种情况：**检测读到了过期的 MVCC 对象版本**（读之前发生了未提交的写），和**检测影响先前读的写**（写发生在读之后）。

**检测过期的 MVCC 读。** transaction 从一致快照读时会忽略在快照建立时**尚未提交**的其他 transaction 的写。图 8-10 里 transaction 43 看到 Aaliyah 的 `on_call = true`，因为修改她状态的 transaction 42 **未提交**；但到 transaction 43 想提交时，transaction 42 已经提交了。这意味着**读快照时被忽略的那个写现在生效了，transaction 43 的前提不再为真**。要防住这个异常，数据库需要**跟踪「transaction 因为 MVCC 可见性规则忽略了哪些其他 transaction 的写」**；当 transaction 想提交时检查**被忽略的写中是否有已经提交的**，若有就必须中止该 transaction。**为什么等到提交才做？** 因为如果 transaction 43 是只读 transaction，它根本不需要被中止——没有 write skew 风险；而且在它读的那一刻，数据库还不知道它后面会不会写；再者 transaction 42 也可能又中止了，或者在 transaction 43 提交时仍未提交，那么这次读**最终可能并不算过期**。**通过避免不必要的中止，SSI 保留了 snapshot isolation 对长跑一致快照读的支持。**

**检测影响先前读的写。** 第二种情况是另一个 transaction 在读之后修改了数据（图 8-11）。2PL 里我们用 index-range locking 锁住匹配搜索查询的所有行，这里可以用类似技术，**只是 SSI 的锁不阻塞其他 transaction**。transaction 42 和 43 都搜索了班次 1234 的值班医生；如果 `shift_id` 上有索引，数据库可以利用索引项 1234 **记录「transaction 42 和 43 读过这份数据」**（没有索引就在表级别跟踪）。这个信息只需保留一阵：当 transaction 结束且所有并发 transaction 也结束后，数据库就可以忘掉它读过什么。当 transaction 写数据库时，它必须**在索引里查找最近读过受影响数据的其他 transaction**。这类似对受影响的键范围获取写锁，但**不是阻塞到读者提交，而是把锁当作绊线（tripwire）**：它只是通知那些 transaction，它们读过的数据可能已不最新。图 8-11 里，transaction 43 通知 42 它先前的读已过期，反之亦然；transaction 42 先提交并成功——虽然 43 的写影响了 42，但 43 还没提交，那个写还没生效；但到 transaction 43 想提交时，42 那个冲突的写已经提交了，所以 **43 必须中止**。

**SSI 的性能。** 一个取舍是**跟踪读写的粒度**：跟踪得细就能精确判定谁该中止，但记账开销可能显著；跟踪得粗更快，但可能导致比严格必要更多的中止。某些情况下 transaction 读到被别的 transaction 覆盖的信息也没关系——取决于还发生了什么，有时能证明结果仍是 serializable 的，PostgreSQL 用这套理论来减少不必要的中止。相比 2PL，SSI 最大的优势是**一个 transaction 不需要阻塞等待另一个 transaction 持有的锁**：写不阻塞读、读不阻塞写。这条原则让**查询延迟可预测得多、波动更小**，特别是**只读查询可以在没有任何锁的情况下跑在一致快照上**，这对读多的负载非常有吸引力。相比串行执行，SSI **不受单核吞吐限制**——FoundationDB 把冲突检测分布到多台机器上，即使数据 sharding 在多机，transaction 也可以读写多个 sharding 并保证 serializable。相比非 serializable 的 snapshot isolation，串行化检查带来一些开销，这个开销是否值得是有争议的：有人认为不值得，也有人认为 serializable 如今已经好到**没必要再用更弱的 snapshot isolation**。**中止率显著影响 SSI 的整体性能**：一个在很长时间里读写数据的 transaction 很可能撞上冲突并被中止，所以 SSI 要求读写 transaction 相当短（**长跑的只读事务没问题**），但它对慢 transaction 的敏感度低于 2PL 或串行执行。

> 💡 **补充**：SSI 的「不阻塞」有一个容易忽略的代价——**它靠中止来保证正确性，所以你必须写好重试**。2PL 下冲突表现为「等待」（延迟变高但最终成功），SSI 下冲突表现为「中止」（延迟低但可能反复失败）。这个差别在业务上很关键：如果 transaction 里包了发短信、扣款之类的副作用，SSI 的重试会比 2PL 制造更多重复副作用，所以 SSI 场景下把副作用挪到 transaction 外（或用幂等 + 去重表）比在 2PL 下更迫切。

---

## 6. 分布式 transaction

单节点 transaction 里，一台机器负责执行 transaction 逻辑（包括保证隔离的并发控制算法）。如果数据库用 single-leader replication（单主复制），transaction 执行只发生在 leader 上，follower 只是应用 leader 已提交 transaction 的写日志。但如果**多个节点**参与一个 transaction 呢？比如 transaction 需要触及 sharding 数据库的多个 sharding，或触及全局 secondary index（索引项可能和主数据不在同一个节点）。这就是**分布式 transaction**。它的并发控制算法与单节点粗线条相似：串行执行、2PL 在分布式下都能用，SSI 也有分布式的串行化检查器。这些不细讲。**在分布式 transaction 中实现原子性才是全新的挑战**，这是本节剩下的重点。

单节点下，原子性通常由存储引擎实现：客户端请求提交时，数据库把写变持久（通常写进 WAL），然后在磁盘日志上追加一条提交记录。中途崩溃的话，节点重启时从日志恢复：提交记录在崩溃前成功写盘就算已提交，否则该 transaction 的写被回滚。所以**单节点上，提交关键取决于落盘顺序：先数据，后提交记录**。决定提交还是中止的关键时刻是**磁盘写完提交记录**那一瞬——之前还可能中止，之后 transaction 就已提交（即使数据库崩溃）。于是**是一个单一设备（某节点上某块盘的控制器）让提交成为原子的**。

分布式 transaction 里，判断 transaction 是否已提交就没这么直接。想提交时，**光向所有节点发提交请求、让每个节点各自独立提交是不够的**。很容易出现某些节点提交成功、某些失败（图 8-12）：有些节点检测到约束违反或冲突必须中止，而其他节点能提交；有些提交请求在网络中丢失最终超时中止，而其他请求送达；有些节点在提交记录写完前崩溃、恢复时回滚，而其他节点成功提交。如果一些节点提交、另一些中止，节点之间就不一致了。而且**transaction 一旦在某个节点提交，就不能在事后发现它在另一个节点被中止时再撤回**——因为数据一旦提交，在 read committed 或更强隔离下就对其他 transaction 可见了。图 8-12 里，等用户 1 发现它在数据库 1 上提交失败时，用户 2 已经读到数据库 2 上同一 transaction 的数据了；如果用户 1 的 transaction 后来被中止，用户 2 的 transaction 也得回滚，因为它基于的数据被追溯性地宣布不存在。更好的做法是确保参与的节点**要么全部提交、要么全部中止**——这就是**atomic commit 问题**（atomic commitment problem）。

### 6.1 two-phase commit（2PC，两阶段提交）

2PC 是跨多节点实现原子 transaction 提交的算法，是分布式数据库里的经典算法。它被一些数据库内部使用，也以 **XA transaction**的形式提供给应用（比如 Java Transaction API 支持），或通过 SOAP 的 WS-AtomicTransaction 提供。它引入了一个单节点 transaction 里通常不出现的组件：**协调者**（coordinator，也叫事务管理器）——常被实现为请求 transaction 的那个应用进程里的一个库（比如嵌在 Java EE 容器里），但也可以是独立进程或服务，例子包括 Narayana、JOTM、BTM、MSDTC。用 2PC 时，分布式 transaction 从应用在多个数据库节点上正常读写开始，这些节点叫**参与者**（participants）。当应用准备提交时，协调者开始**阶段一**：向每个节点发 prepare 请求，问它们是否能提交，然后跟踪响应——所有参与者都回 yes → 协调者在**阶段二**发出 commit 请求；任何一个参与者回 no → 向所有节点发 abort 请求。原书用西方婚礼作类比：司仪分别问双方是否愿意，通常都得到「我愿意」；收到两个确认后宣布结婚（提交），并把喜讯广播给所有来宾；如果任一方没说 yes，仪式中止。

**一个承诺系统。** 从这个简短描述看不出为什么 2PC 能保证原子性——prepare 和 commit 请求不也一样会丢吗？把过程拆细：

1. 应用想开分布式 transaction 时，**向协调者申请一个全局唯一的 transaction ID**。
2. 应用**在每个参与者上开一个单节点 transaction**，把全局 ID 附上去，所有读写都在这些单节点 transaction 里完成。这个阶段出任何问题（节点崩溃、请求超时），协调者或任何参与者都可以中止。
3. 应用准备提交时，协调者向所有参与者发送带全局 ID 的 prepare 请求。如果任何请求失败或超时，协调者向所有参与者发送该 ID 的 abort 请求。
4. 参与者收到 prepare 时，**必须确保自己在任何情况下都一定能提交**：把所有 transaction 数据写到磁盘（崩溃、断电、磁盘满都不是事后拒绝提交的正当理由），并检查冲突和约束违反。**对协调者回 yes，就等于承诺「被要求时一定无错提交」**——参与者**交出了中止的权利，但还没有真正提交**。
5. 协调者收到所有 prepare 响应后做出**最终决定**（只有全员 yes 才提交），并**必须把这个决定写到自己磁盘上的 transaction 日志**，以便自己随后崩溃时知道当时怎么决定的。这就是**提交点**。
6. 决定写盘后，把 commit 或 abort 请求发给所有参与者。如果请求失败或超时，**协调者必须永远重试直到成功**。没有回头路：决定是提交就必须强制执行，不管要重试多少次。如果参与者在此期间崩溃了，transaction 会在它恢复时提交——既然它投了 yes，它就不能拒绝提交。

所以协议包含**两个关键的「不可回头点」**：参与者投 yes 时承诺以后一定能提交（尽管协调者仍可能选择中止）；协调者一旦做出决定，决定不可撤销。**正是这些承诺保证了 2PC 的原子性。**（单节点的原子提交把这两个事件合并成一个：写提交记录到事务日志。）回到婚礼类比：说「我愿意」之前你还有自由说「不」；说了之后就不能收回，说完晕过去、没听到司仪宣布，也不改变 transaction 已提交的事实。

**协调者故障。** 如果协调者在发出 prepare 之前挂了，参与者可以安全中止。但**一旦参与者收到 prepare 并投了 yes，它就不能单方面中止了**——必须等协调者告知 transaction 是提交还是中止；如果协调者此时崩溃或网络断了，参与者**除了等别无他法**。处于这个状态的参与者 transaction 叫**存疑**（in doubt / uncertain）。图 8-14 里，协调者实际决定了提交，数据库 2 也收到了 commit 请求，但协调者在把 commit 请求发给数据库 1 之前崩了，于是数据库 1 不知道该怎么办。**连超时也帮不上忙**：如果它超时后单方面中止，就和已提交的数据库 2 不一致了；单方面提交也不安全，因为另一个参与者可能已经中止。原则上参与者可以**互相通信**搞清楚各自投了什么票、达成一致，但那**不是 2PC 协议的一部分**。2PC **唯一能完成的办法是等协调者恢复**。这就是为什么协调者必须在发送 commit/abort 之前先把决定写到磁盘日志：恢复时通过读日志判定所有存疑 transaction 的状态，**日志里没有提交记录的 transaction 一律中止**。于是 **2PC 的提交点归结为协调者上的一次普通的单节点 atomic commit**。此外，如果协调者的磁盘坏了、日志丢了，系统就无法自动恢复，唯一选项是管理员手工提交或中止这些存疑 transaction；如果只丢了日志最近一部分，恢复的协调者可能以为已提交的 transaction 还没提交、试图中止它们，**这会违反原子性**。

**三阶段提交。** 2PC 被称为**阻塞式**atomic commit 协议，因为会卡在等协调者恢复上。理论上可以让它变成**非阻塞**的，但实践中做出来并不简单。作为替代有人提出了**三阶段提交**（3PC），但 **3PC 假设网络延迟有上界、节点响应时间有上界**；在多数网络延迟无上界、进程可能长时间暂停的实际系统里（第 9 章），3PC 无法保证原子性。实践中更好的方案是**把单节点协调者替换成容错的 consensus 协议**——第 10 章会讲怎么用 consensus 算法实现 atomic commit，这类算法通过自动故障切换（无需人工介入）容忍故障，同时继续保证强一致性质。

### 6.2 跨异构系统的分布式 transaction

分布式 transaction 和 2PC 名声两极：一方面被认为提供了否则很难获得的重要安全保证；另一方面被批评造成运维问题、拖垮性能、承诺多于兑现。**很多云服务因为运维问题选择不实现分布式 transaction。** 有些实现有严重的性能代价，2PC 固有的成本很大部分来自崩溃恢复所需的额外 `fsync` 和额外的网络往返。但作者说不要一口否定，因为它们有重要经验值得学。首先要精确区分**两种常被混为一谈的分布式 transaction**：

| 类型 | 定义 | 例子 |
|---|---|---|
| **数据库内部** | 分布式数据库在自己节点之间的内部 transaction，所有参与者跑**同一套软件** | YugabyteDB、TiDB、FoundationDB、Spanner、VoltDB、Cassandra、MySQL Cluster 的 NDB |
| **异构** | 参与者是两种或更多技术——不同厂商的数据库，甚至消息代理这类非数据库系统 | XA transaction、message queue（消息队列） + 数据库 |

数据库内部 transaction 不需要兼容任何其他系统，所以可以用任意协议、做针对性优化，因此**往往工作得相当好**；跨异构技术的 transaction**挑战大得多**，是本节重点。

**exactly-once（恰好一次） 的消息处理。** 异构分布式 transaction 能让各种系统以强大的方式集成。比如：**一条来自 message queue 的消息，当且仅当处理它的数据库 transaction 成功提交时，才被确认为已处理**——靠把「消息确认」和「数据库写」放在单个 transaction 里 atomic commit 实现。即使消息代理和数据库是两个不相关的技术、跑在不同机器上，这也做得到。如果消息投递或数据库 transaction 任一失败，两者都中止，于是代理可以稍后安全地重投消息。通过 atomic commit 消息和它处理的副作用，我们可以确保消息**实际上只被处理一次**，即使中间需要几次重试；中止会丢弃部分完成 transaction 的任何副作用。这就是 **exactly-once 语义**。但这种分布式 transaction**只有在所有受影响的系统都能使用同一个 atomic commit 协议时才可能**：比如副作用是发邮件而邮件服务器不支持 2PC，那么消息处理失败重试时邮件可能被发两次或更多次；但如果所有副作用在 transaction 中止时都被回滚，处理步骤就可以安全重试，就像什么都没发生过。

**XA transaction。** X/Open XA（eXtended Architecture 的缩写）是跨异构技术实现 2PC 的**标准**，1991 年提出，被广泛实现：许多传统关系数据库（PostgreSQL、MySQL、Db2、SQL Server、Oracle）和消息代理（ActiveMQ、HornetQ、MSMQ、IBM MQ）都支持 XA。**XA 不是网络协议——它只是一个用于和 transaction 协调者对接的 C API。** 其他语言有对应绑定：Java EE 世界里 XA transaction 用 Java Transaction API（JTA）实现，而 JTA 又被很多 JDBC 驱动和 JMS 驱动支持。XA 假设应用用网络驱动或客户端库与参与者通信：驱动若支持 XA，就会调用 XA API 判断某个操作是否应属于某个分布式 transaction，并把必要信息发给数据库服务器；驱动还暴露回调，让协调者可以要求参与者 prepare、commit 或 abort。**协调者实现 XA API**——标准没规定怎么实现，但实践中它常常就是**加载到发起 transaction 的应用同一进程里的一个库**。它跟踪参与者、在要求 prepare 后收集响应，并用本地磁盘日志记录每个 transaction 的提交/中止决定。**如果应用进程崩溃，或应用所在机器挂了，协调者跟着一起完蛋**：所有已 prepare 但未提交的参与者卡在存疑状态。因为协调者的日志在应用服务器的本地磁盘上，那台服务器必须重启、协调者库必须读日志恢复每个 transaction 的结果；只有到那时，协调者才能用数据库驱动的 XA 回调要求参与者提交或中止。**数据库服务器无法直接联系协调者，因为所有通信都必须经过它的客户端库。**

**存疑期间一直持锁。** 为什么我们这么在意 transaction 卡在存疑状态？系统其余部分不能继续干活、把它放着不管吗？**问题在锁。** 数据库通常对修改的行加行级排他锁以防 dirty write，2PL 下还要对读过的行加共享锁，而**数据库在 transaction 提交或中止之前不能释放这些锁**。所以用 2PC 时，transaction 在整个存疑期间必须一直持锁：协调者崩了要 20 分钟才重启，这些锁就被持有 20 分钟；**如果协调者日志彻底丢了，这些锁会被永久持有**，或者至少直到管理员手工解决。锁被持有期间没有其他 transaction 能修改那些行，取决于 isolation level 甚至可能被阻止读。于是其他 transaction 不能就这么继续干自己的活——它们要访问同一份数据就会被阻塞，**这可能让应用的大片功能在存疑 transaction 解决前都不可用。**

**从协调者故障中恢复。** 理论上协调者重启后应该能从日志干净地恢复并解决所有存疑 transaction。但实践中**孤儿存疑 transaction**（orphaned in-doubt transactions）确实会出现——协调者因为某种原因（比如日志因软件 bug 丢失或损坏）无法判定结果的 transaction。它们无法自动解决，于是**永远躺在数据库里，持有锁、阻塞其他 transaction**。**连重启数据库服务器都解决不了**，因为正确实现的 2PC 必须让存疑 transaction 的锁**跨越重启**依然保留（否则就有违反原子性的风险）。唯一的出路是**管理员手工决定提交还是回滚**：他必须检查每个存疑 transaction 的参与者、判断是否有参与者已提交或中止，然后把同样结果施加到其他参与者上。这可能要大量手工工作，而且**很可能是在严重生产故障的高压和时间压力下做的**。很多 XA 实现有应急逃生舱叫**启发式决定**（heuristic decisions）：允许参与者**在没有协调者最终决定的情况下单方面决定**中止或提交。作者说得很清楚：**这里的 heuristic 是「很可能破坏原子性」的委婉说法**，因为它违反了 2PC 的承诺系统。所以它只用于从灾难局面逃生，不能常规使用。

**XA 的问题。** **单节点协调者是整个系统的 single point of failure（单点故障）**；把它放进应用服务器也有问题，因为协调者本地磁盘上的日志成了持久系统状态的关键部分——**和数据本身一样重要**。原则上协调者可以做成高可用、可 replication，但这**仍然解决不了 XA 的一个根本问题**：它**没有提供任何让协调者和参与者直接通信的方式**，它们只能通过调用 transaction 的应用代码和数据库驱动来通信。所以即使协调者被 replication 了，**应用代码仍然是 single point of failure**；要解决这个问题需要彻底重新设计应用代码的运行方式，让它可 replication 或可重启——这可能看起来类似 durable execution（第 5 章 p187），但实践中似乎没有工具采用这条路。另一个问题是，因为 XA 需要兼容范围广泛的数据系统，它**必然是最小公分母**：**无法检测跨系统的死锁**（那需要标准化协议让系统交换各自事务在等哪些锁），也**不能配合 SSI**（那需要跨系统识别冲突的协议）。

### 6.3 数据库内部的分布式 transaction

跨多个异构存储技术的分布式 transaction，与系统**内部**的分布式 transaction（所有参与节点都是同一个数据库、跑同一套软件）差别很大。这类内部 transaction 是 CockroachDB、TiDB、Spanner、FoundationDB、YugabyteDB 这些 NewSQL 的**标志性特征**；有些消息代理（如 Kafka）也支持。这些系统**很多用 2PC** 来保证写入多个 sharding 的 transaction 的原子性，**却不像 XA 那样受同样问题困扰**：因为它们的分布式 transaction 不需要和其他技术对接，就**避开了最小公分母的陷阱**，设计者可以自由采用更可靠、更快的协议。XA 最大的几个问题可以这样修：**replication 协调者**并在主协调者崩溃时自动故障切换；**允许协调者和数据 sharding 直接通信**，不需要中间的应用代码；**replication 参与的 sharding**以降低因 sharding 故障而中止 transaction 的风险；**把 atomic commit 协议与分布式并发控制协议耦合**，后者支持跨 sharding 的死锁检测和一致读。consensus 算法常被用来 replication 协调者和数据库 sharding（第 10 章）。这些算法通过自动故障切换容忍故障、无需人工介入，同时继续保证强一致性质。分布式 transaction 提供的 isolation level 取决于系统，但跨 sharding**snapshot isolation**（snapshot isolation）和**SSI**都是可能的。

### 6.4 再谈 exactly-once 的消息处理

前面说过分布式 transaction 的一个重要用途：确保某个操作**恰好生效一次**，即使处理过程中崩溃、需要重试。但**你其实不需要分布式 transaction 来实现 exactly-once 语义**。另一种做法只需要**数据库内的 transaction**：

1. 假设每条消息有唯一 ID，数据库里有一张**已处理消息 ID 表**。开始处理时在数据库上开一个新 transaction 并检查 ID；若已在库里，说明处理过，于是向代理确认并丢弃。
2. 若 ID 不在库里，就把它加进表。然后处理消息（可能在同一事务里产生更多数据库写），处理完提交。
3. 数据库 transaction 成功提交后，向代理确认消息。
4. 消息成功确认后，你就知道代理不会再重投，于是可以（在另一个事务里）把该 ID 从库里删掉。

原书把每种崩溃点都过了一遍：

| 崩溃时机 | 结果 |
|---|---|
| 提交数据库 transaction**之前** | transaction 中止，代理会重试处理 |
| 提交之后、向代理确认**之前** | 代理也重试，但重试会看到库里已有该 ID，于是丢弃 |
| 确认之后、删 ID **之前** | 库里留一条旧 ID，除占一点存储外无害 |
| 数据库 transaction 中止**之前**发生重试（比如通信中断） | 消息 ID 表上的**唯一性约束**应阻止两个并发 transaction 插入同一个 ID |

所以**实现 exactly-once 处理只需要数据库内的 transaction——数据库和消息代理之间的原子性对这个用例并不必要**。在数据库里记录消息 ID 让消息处理变得**idempotent**（idempotent），于是可以安全重试而不产生重复副作用（Kafka Streams 这类框架用的就是类似办法，第 12 章）。话虽如此，**数据库内部的分布式 transaction 对这类模式的可扩展性仍然有用**：比如它允许消息 ID 存在一个 sharding 上、而消息处理要更新的主数据存在其他 sharding 上，并保证跨 sharding 的提交是原子的。

> 💡 **补充**：这一节是全章的落点，也是最容易被跳过的一节，但它给出的结论非常强：**你不需要分布式 transaction，也能得到 exactly-once。** 需要的只是「一个唯一键 + 一张去重表 + 同一个本地 transaction」。这解释了为什么大多数生产系统在「消息 + 数据库」场景里选的是 idempotent 消费而不是 XA。代价是把正确性责任从协议挪到了表结构上——**那个唯一性约束不是可选项，它就是正确性本身**。

---

## 本章取舍总表

### isolation level × 异常现象（原书表 8-1，务必背下来）

| isolation level | dirty read | read skew / nonrepeatable read | phantom read | lost update | write skew |
|---|---|---|---|---|---|
| **Read uncommitted** | ✗ 可能 | ✗ 可能 | ✗ 可能 | ✗ 可能 | ✗ 可能 |
| **Read committed** | ✓ 已阻止 | ✗ 可能 | ✗ 可能 | ✗ 可能 | ✗ 可能 |
| **Snapshot isolation** | ✓ 已阻止 | ✓ 已阻止 | ✓ 已阻止 | **? 视实现** | ✗ 可能 |
| **Serializable** | ✓ 已阻止 | ✓ 已阻止 | ✓ 已阻止 | ✓ 已阻止 | ✓ 已阻止 |

原书注释：**dirty write**（dirty write）几乎被所有 transaction 实现阻止，所以没进这张表。下面几条是读这张表最容易误读的地方（我加的解释）：snapshot isolation 那格的「phantom read ✓ 已阻止」指的是**只读查询**里不会看到幻影，但**读写 transaction**中的幻影（也就是写偏斜那一类）snapshot isolation 挡不住——原书正文明确说了这个区分，这张表容易让人以为「snapshot isolation 已经解决 phantom read」，实际上它只解决了一半；「lost update ? 视实现」的具体事实是 PostgreSQL repeatable read、Oracle serializable、SQL Server snapshot 会检测并中止，而 **MySQL/InnoDB repeatable read 不检测**；**read committed 不防 lost update**，这点最常被误解——`SET x = x + 1` 之所以安全，是因为它是**原子操作**，不是因为你处在 read committed。

### 五种防 lost update 手段的适用面

| 手段 | 单机 | replication（多主/无主） | 多对象 | 需改应用代码 |
|---|---|---|---|---|
| 原子写操作 | ✓ | ✗（除非可交换，如 CRDT） | ✗ | 是 |
| 显式加锁（`FOR UPDATE`） | ✓ | ✗ | ✓（有死锁风险） | 是 |
| 自动检测（快照隔离扩展） | ✓ | — | ✗（只对同一对象） | 否（但要重试） |
| 条件写 / CAS | ✓ | ✗ | ✗ | 是 |
| 冲突合并（siblings / CRDT） | — | ✓（需可交换） | ✓ | 是 |

### 三种 serializable 实现

| | 串行执行 | 2PL | SSI |
|---|---|---|---|
| **思路** | 彻底消除并发 | 悲观：可能冲突就等 | 乐观：先跑，提交时检查 |
| **吞吐上限** | 单核；靠 sharding 线性扩展 | 受锁争用限制 | 多核/多机（可分布检测） |
| **延迟特征** | 一个慢 transaction 卡住全部 | 高百分位很差、不稳定 | 接近 snapshot isolation、可预测 |
| **冲突表现** | 队头阻塞 | 等待（+ 死锁中止） | 中止（+ 重试） |
| **跨 sharding** | 极慢（约 1,000 写/秒，加机器无用） | 可行 | 可行（FoundationDB 分布检测） |
| **适用场景** | 短 transaction、活跃集在内存、写吞吐不高 | 需要 serializable 又不想改架构 | 读多写少、争用不高、能接受重试 |
| **致命约束** | 必须用存储过程、不能交互式多语句 | 长只读查询会让写入停摆；依赖索引 | 读写 transaction 必须短；争用高时中止率爆炸 |

### 分布式 atomic commit

| | 单节点提交 | 2PC（XA） | 内部 2PC + consensus |
|---|---|---|---|
| **提交点** | 磁盘写完提交记录 | 协调者日志落盘 | consensus replication 后的协调者日志 |
| **故障表现** | 崩溃后从日志恢复 | **存疑 transaction 持锁不放**，可能永久 | 自动故障切换 |
| **单点** | 那块盘 | 协调者 + 应用进程 | 无（协调者与分片都复制） |
| **跨异构系统** | — | ✓（唯一选择，但最弱公分母） | ✗（只限同构） |

---

## 四点读后感

**一、这一章真正的主题不是「transaction」，而是「异常的命名与归属」。** 作者花极大力气做的事，是给每种竞态起准确的名字（脏读、脏写、读偏斜、丢失更新、写偏斜、幻读），再把它们和 isolation level 一一对上。这看起来学究，实际是排障的基础：**你说不出自己遇到的是哪种异常，就不可能知道该升到哪个 isolation level、或者该加哪把锁。** 而现实更麻烦——同一个名字在不同数据库里含义不同，所以最终你还是得回到具体实现的行为上验证。

**二、write skew 是本章的分水岭。** 在它之前，所有异常都可以靠「小心一点」或「加个原子操作」解决；到了它，光小心没用了，你必须理解**transaction 的读集合与写集合是否重叠**。而 write skew 的常见形态——配额、余额、唯一性、「至少/至多 N 个」——恰恰是业务系统里最核心的那批不变量。这也解释了为什么本章最后三分之一的篇幅都在讲 serializable：**它不是一个可选的性能开关，而是唯一能保护基数约束的东西。**

**三、ACID 里最弱的是 C，被误解最深的是 I。** C 根本不是数据库的属性，它取决于你有没有把不变量声明成约束。而 I 被严重高估：多数人以为「用了 transaction」就安全，实际 read committed 连 read skew 都不防，snapshot isolation 也照样被 write skew 击穿。**「ACID 兼容」这个词今天依然基本等于没有信息量。**

**四、分布式 transaction 的教训不在 2PC 本身，而在「不要跨异构系统做 atomic commit」。** 2PC 在同一个数据库内部工作得相当好（NewSQL 都在用），一旦跨越不同厂商的技术就变成运维灾难：单点协调者、存疑 transaction 持锁、启发式决定破坏原子性。而本章最后给出的替代方案出人意料地轻——**一张去重表加一个唯一性约束**，就能在不需要分布式 transaction 的前提下拿到 exactly-once。这大概是全章最实用的一条结论：**能用 idempotent 解决的问题，不要用分布式协议解决。**

---

## 下一章

第 9 章 *The Trouble with Distributed Systems*（p345 起）把悲观情绪开到最大：网络会丢包、会延迟、会重复，时钟不同步，进程会长时间暂停，而**你无法区分「节点挂了」和「网络慢」**。它是本章末尾 2PC 那些麻烦的根源——如果网络延迟有上界，3PC 就能用；正因为没有上界，我们才需要 consensus。建议紧接着读，两章合起来才是「分布式为什么难」的完整答案。
