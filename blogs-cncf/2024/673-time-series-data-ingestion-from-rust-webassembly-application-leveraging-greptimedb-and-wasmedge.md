# 从 Rust WebAssembly 应用写入时序数据：GreptimeDB + WasmEdge 实践

> 原文标题：Time-series data ingestion from Rust WebAssembly application, leveraging GreptimeDB and WasmEdge
> 原文链接：https://www.cncf.io/blog/2024/01/17/time-series-data-ingestion-from-rust-webassembly-application-leveraging-greptimedb-and-wasmedge/
> 发布日期：2024-01-17

---

## 核心要点

- 把 Rust 应用编译到 `wasm32-wasi` 后，可以直接在 WasmEdge 里用 MySQL 协议连接 GreptimeDB 写入时序数据，不需要为沙箱重写业务逻辑。
- 关键前提是 WasmEdge 维护了 `mysql_async_wasi` 与 `tokio_wasi` 两个分支库，编程接口与原版完全兼容。
- GreptimeDB 建表需要显式声明 `TIME INDEX(ts)` 与 `PRIMARY KEY(hostname, environment)`，前者决定时间轴，后者决定标签维度。
- 示例工程通过 `DATABASE_URL` 环境变量注入连接串，`cargo build` 产出 `greptimedb.wasm` 即可运行。
- 该模式的价值在于：应用以 WASI 沙箱形式部署在边缘侧，仍能像普通客户端一样写库。

## 导读

这篇文章回答一个很实际的问题：如果我的采集程序要跑在 WebAssembly 沙箱里（比如 CDN 边缘节点、IoT 网关），它还能不能像正常程序那样写时序数据库？Greptime 团队给出的答案是能，路径是把 Rust 应用编译成 `wasm32-wasi`，用 WasmEdge 提供的 WASI 版 `mysql_async` 连 GreptimeDB。全文是一份可以照抄的工程教程，从装库、改 `Cargo.toml`、定义数据结构、建连接池，到建表、批量插入、查询，每一段都有完整代码。

---

## 什么是 WebAssembly

WebAssembly 是一种新的指令格式，提供跨平台兼容性，执行速度接近原生机器码。把 C/C++ 或 Rust 代码编译成 WebAssembly，可以提升程序在浏览器内的性能。

此外，在浏览器之外的环境里——尤其是 CDN 或 IoT 的边缘——WebAssembly 还能用于实现沙箱、插件动态加载等高级能力。

## 什么是 WasmEdge

WasmEdge 是云原生计算基金会（CNCF）的沙箱项目，提供前面提到的沙箱能力。它允许开发者在标准 WebAssembly 之上扩展可访问的资源与接口。例如，WasmEdge 为 Wasm 额外提供了 TLS、网络、AI 等能力，显著拓宽了它的应用范围。

WasmEdge 的 GitHub 地址：<https://github.com/WasmEdge/WasmEdge>。

> 💡 **译注**：为什么「WASI 版第三方库」是这里的胜负手？标准 WebAssembly 只有计算指令，没有 socket、没有文件系统、没有时钟，一个普通的异步 MySQL 客户端链接根本编译不过去。WasmEdge 的做法是 fork 出 `tokio_wasi` / `mysql_async_wasi`，保持 API 不变、把底层系统调用换成 WASI 导入，于是业务代码一行不改就能编译到 wasm。这也是判断一个语言生态能否上边缘的实用标准：先看它的关键库有没有 WASI 分支。

## 安装 GreptimeDB 与 WasmEdge

如果你已经装好 GreptimeDB，可以跳过这一步。

下载并运行 GreptimeDB：

```
curl -L https://github.com/GreptimeTeam/greptimedb/raw/develop/scripts/install.sh | sh  
./greptime standalone start
```

安装 WasmEdge：

```
curl -sSf https://raw.githubusercontent.com/WasmEdge/WasmEdge/master/utils/install.sh | bash -s
```

## 编写一个 GreptimeDB 的 WASM 应用

在 WasmEdge 中，我们可以用 MySQL 协议把 Rust 编写的应用连到 GreptimeDB。

首先用 `cargo new` 创建一个新的 Rust 项目。我们的编译目标是 `wasm32-wasi`。你可以在项目根目录创建一个 `.cargo/config.toml` 来指定默认编译目标，这样就不必在每次 `cargo build` 后面都加 `--target`。

```
# .cargo/config.toml  
[build]  
target = "wasm32-wasi"
```

编辑 `Cargo.toml` 添加依赖。`mysql_async` 应用需要 `tokio` 运行时，而 WasmEdge 维护了这两个库的修改版本，使它们能被编译成 WebAssembly 代码并在 WasmEdge 环境中运行。

```
[package]  
name = "greptimedb"  
version = "0.1.0"  
edition = "2021"  
[dependencies]  
mysql_async_wasi = "0.31"  
time = "0.3"  
tokio_wasi = { version = "1", features = [ "io-util", "fs", "net", "time", "rt", "macros"] }
```

接下来编辑 `src/main.rs`，写入数据库访问逻辑。下面的代码将演示：

1. 从环境变量读取数据库地址并创建连接池。

2. 执行 SQL 语句创建数据表。

3. 插入数据。

4. 查询数据。

下图示意整个链路的形状——注意 Rust 应用是被编译成 wasm 文件，再由 WasmEdge 提供 socket 能力去连库的：

{{< figure src="/images/posts/cncf/673-time-series-data-ingestion-from-rust-webassembly-application-leveraging-greptimedb-and-wasmedge/01-ingest-path.svg"
    caption="Rust 应用编译成 greptimedb.wasm，在 WasmEdge 的 WASI 运行时里通过 mysql_async_wasi 走 MySQL 协议写入 GreptimeDB，表由 ts 时间索引与标签主键共同定义。" >}}

### 定义数据结构

```
#[derive(Debug)]  
struct CpuMetric {  
hostname: String,  
environment: String,  
usage_user: f64,  
usage_system: f64,  
usage_idle: f64,  
ts: i64,  
}  
impl CpuMetric {  
fn new(  
hostname: String,  
environment: String,  
usage_user: f64,  
usage_system: f64,  
usage_idle: f64,  
ts: i64,  
) -> Self {  
Self {  
hostname,  
environment,  
usage_user,  
usage_system,  
usage_idle,  
ts,  
}  
}  
}
```

### 初始化数据库连接池

```
use mysql_async::{  
prelude::*, Opts, OptsBuilder, Pool, PoolConstraints, PoolOpts, Result,  
};  
use time::PrimitiveDateTime;  
fn get_url() -> String {  
if let Ok(url) = std::env::var("DATABASE_URL") {  
let opts = Opts::from_url(&url).expect("DATABASE_URL invalid");  
if opts  
.db_name()  
.expect("a database name is required")  
.is_empty()  
{  
panic!("database name is empty");  
}  
url  
} else {  
"mysql://root:pass@127.0.0.1:3306/mysql".into()  
}  
}  
#[tokio::main(flavor = "current_thread")]  
async fn main() -> Result<()> {  
// Alternative: The "easy" way with a default connection pool  
// let pool = Pool::new(Opts::from_url(&*get_url()).unwrap());  
// let mut conn = pool.get_conn().await.unwrap();  
// Below we create a customized connection pool  
let opts = Opts::from_url(&*get_url()).unwrap();  
let builder = OptsBuilder::from_opts(opts);  
// The connection pool will have a min of 1 and max of 2 connections.  
let constraints = PoolConstraints::new(1, 2).unwrap();  
let pool_opts = PoolOpts::default().with_constraints(constraints);  
let pool = Pool::new(builder.pool_opts(pool_opts));  
let mut conn = pool.get_conn().await.unwrap();  
Ok(())  
}
```

### 创建数据表

```
// Create table if not exists  
r"CREATE TABLE IF NOT EXISTS wasmedge_example_cpu_metrics (  
hostname STRING,  
environment STRING,  
usage_user DOUBLE,  
usage_system DOUBLE,  
usage_idle DOUBLE,  
ts TIMESTAMP,  
TIME INDEX(ts),  
PRIMARY KEY(hostname, environment)  
);"  
.ignore(&mut conn)  
.await?;
```

### 插入数据

```
let metrics = vec![  
CpuMetric::new(  
"host0".into(),  
"test".into(),  
32f64,  
3f64,  
4f64,  
1680307200050,  
),  
CpuMetric::new(  
"host1".into(),  
"test".into(),  
29f64,  
32f64,  
50f64,  
1680307200050,  
),  
CpuMetric::new(  
"host0".into(),  
"test".into(),  
32f64,  
3f64,  
4f64,  
1680307260050,  
),  
CpuMetric::new(  
"host1".into(),  
"test".into(),  
29f64,  
32f64,  
50f64,  
1680307260050,  
),  
CpuMetric::new(  
"host0".into(),  
"test".into(),  
32f64,  
3f64,  
4f64,  
1680307320050,  
),  
CpuMetric::new(  
"host1".into(),  
"test".into(),  
29f64,  
32f64,  
50f64,  
1680307320050,  
),  
];  
r"INSERT INTO wasmedge_example_cpu_metrics (hostname, environment, usage_user, usage_system, usage_idle, ts)  
VALUES (:hostname, :environment, :usage_user, :usage_system, :usage_idle, :ts)"  
.with(metrics.iter().map(|metric| {  
params! {  
"hostname" => &metric.hostname,  
"environment" => &metric.environment,  
"usage_user" => metric.usage_user,  
"usage_system" => metric.usage_system,  
"usage_idle" => metric.usage_idle,  
"ts" => metric.ts,  
}  
}))  
.batch(&mut conn)  
.await?;
```

### 查询数据

```
let loaded_metrics = "SELECT * FROM wasmedge_example_cpu_metrics"  
.with(())  
.map(  
&mut conn,  
|(hostname, environment, usage_user, usage_system, usage_idle, raw_ts): (  
String,  
String,  
f64,  
f64,  
f64,  
PrimitiveDateTime,  
)| {  
let ts = raw_ts.assume_utc().unix_timestamp() * 1000;  
CpuMetric::new(  
hostname,  
environment,  
usage_user,  
usage_system,  
usage_idle,  
ts,  
)  
},  
)  
.await?;  
println!("{:?}", loaded_metrics);
```

WasmEdge 团队提供的 `tokio` 与 `mysql_async` 库与原版的编程接口完全兼容，因此 Rust 应用可以无缝迁移到 WebAssembly 平台。

编译这个项目，我们就能得到 `greptimedb.wasm` 文件。

```
cargo build  
ls -lh target/wasm32-wasi/debug/greptimedb.wasm
```

通过 WasmEdge 运行我们的应用：

```
wasmedge --env "DATABASE_URL=mysql://localhost:4002/public" target/wasm32-wasi/debug/greptimedb.wasm
```

上面的示例程序已经加入 WasmEdge 的数据库使用演示。完整源码可以在 GitHub 仓库 <https://github.com/WasmEdge/wasmedge-db-examples/tree/main/greptimedb> 中找到。

> 💡 **译注**：注意表结构里两个声明的分工——`TIME INDEX(ts)` 告诉 GreptimeDB 哪一列是时间轴，只有声明了它，写入才会进入时序引擎并按时间分区/压缩；`PRIMARY KEY(hostname, environment)` 则定义标签（tag）列，它们构成 series 的身份。把两者搞反（比如把时间戳放进主键）会导致时间范围查询退化成全表扫描，这是从关系型数据库迁过来时最常见的踩坑点。

## 结语

WasmEdge 为 WebAssembly 应用提供了扩展能力。如果你把应用部署在 WebAssembly 环境中，未来还可以使用 OpenTelemetry SDK 采集指标数据并直接存入 GreptimeDB。现在就[下载 GreptimeDB](https://greptime.com/resources)，或开通一个 [GreptimeCloud 实例](https://greptime.com/product/cloud)跑一遍上面的示例，体验 Rust WebAssembly 应用写入时序数据的便利。

---

## 总结

- **可行性的关键是库，不是运行时**：WasmEdge 把 `tokio` 和 `mysql_async` 移植成 WASI 版本，才让「异步 MySQL 客户端跑在沙箱里」这件事成立；换一个没有对应 WASI 分支的生态，同样的教程就走不通。
- **改动面极小**：业务代码基本原样保留，只需要一个 `.cargo/config.toml` 指定 `wasm32-wasi` 目标、换两个依赖名，剩下的建表与读写逻辑与原生 Rust 完全相同。
- **连接串用环境变量注入**：`DATABASE_URL` 由 `wasmedge --env` 传入，示例里 `localhost:4002` 是 GreptimeDB standalone 的 MySQL 协议端口，容易和默认的 3306 混淆。
- **建表要显式声明时序语义**：`TIME INDEX(ts)` 决定时间轴与分区，`PRIMARY KEY(hostname, environment)` 决定 series 标签，两者共同决定查询性能。
- **这条路适合边缘侧采集**：应用以 wasm 形式分发、按需加载、沙箱隔离，同时保持普通数据库客户端的写法——这正是 WebAssembly 在 CDN/IoT 边缘被看好的原因。
