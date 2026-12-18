# 对 SQL 数据库做负载测试

> 原文标题：Load testing SQL databases
> 原文链接：https://grafana.com/blog/load-testing-sql-databases/
> 发布日期：2021-07-15

---

## 核心要点

- 想单独压测数据库时，k6 可以用 `xk6` 构建带扩展的二进制，`xk6-sql` 支持 PostgreSQL、MySQL、SQLite3 与 Microsoft SQL Server 四种关系型数据库。
- 构建 SQLite3 版本必须开 `CGO_ENABLED=1`（需要 C 编译器）；其它数据库用 `xk6 build master --with github.com/grafana/xk6-sql` 即可。
- 脚本里用 `sql.open(type, name)` 建立连接，`db.exec()` 跑 DDL/DML，`sql.query(db, ...)` 跑查询，配合 `check()` 断言结果行数。
- 同一份脚本、只改 VU 数就能画出容量曲线：1 VU 约 6812 次/秒（迭代均值 143.57µs），10 VU 约 8446 次/秒，100 VU 约 19034 次/秒（迭代均值升到 5.07ms）。
- 结论要一直压到数据库被打满、性能拐点出现为止，才能拿到真正的**数据库容量上限**，而不是只验证「100 个用户能跑」。
- `xk6` 支持多扩展组合，例如一次构建同时带上 `xk6-redis` 与 `xk6-sql`。

## 导读

这篇文章回答的是：当你想把数据库这个组件单独拎出来压测——不考虑 web 服务器和微服务——该怎么做。作者以 SQLite3 为例，从编译带 SQL 扩展的 k6 二进制开始，一步步写出含 setup/teardown 的脚本，然后把并发从 1 拉到 10 再到 100，观察吞吐与延迟如何变化。读完你能自己搭出一套数据库压测流程，并知道该把压力加到什么程度才叫「测出了上限」。

---

在性能测试中，我们经常发起负载测试来模拟真实的用户流，尤其是生产环境中最常出现的那部分流程。这类验收测试通常会与基础设施的多个部分交互：web 服务器、微服务、数据库等等。

但如果你想单独测试某一个基础设施资源的性能或可扩展性呢？

很多情况下，内部组件使用自定义协议，测试工具必须支持这些协议才能单独测试该资源。幸运的是，用 Grafana k6 你可以使用或创建[扩展](https://k6.io/docs/ecosystem/)，来测试不同的协议，例如 ZMTQ、SQL、Avro、MLLP 等。

你可能想单独测试的组件之一就是数据库。数据库对应用性能起着关键作用，在用户量很高时它们可能成为瓶颈。

直接对数据库做[负载测试](https://grafana.com/load-testing/?pg=load-testing-sql-databases&plcmt=in-text)，能让你提前对数据库性能获得更好的洞察。因此，你可以充分规划数据库架构，并确定如何正确地扩展它。

在这个[负载测试示例](https://grafana.com/load-testing/load-testing-examples/?pg=load-testing-sql-databases&plcmt=in-text)中，我们来看看如何用 [xk6-sql 扩展](https://github.com/grafana/xk6-sql)对数据库做负载测试。为简单起见，测试将使用 SQLite3 执行，但该扩展支持以下关系型数据库：

- PostgreSQL
- MySQL
- SQLite3
- Microsoft SQL Server

## 构建

本节中，你将安装所有必需组件，并构建一个带 SQL 能力的 k6 二进制。

### 安装 SQLite3 所需的 C 编译器

如果你用 SQLite3，就需要一个 C 编译器。如果你用的是基于 Debian 的操作系统，直接安装 build-essential 包即可。Windows 用户请下载 [tdm-gcc 编译器](https://jmeubank.github.io/tdm-gcc/)，解压后放到任意你喜欢的目录。然后把 bin 目录的路径加入环境变量，如下所示：

### 安装 Golang 工具链

前往 Golang 的安装页面，根据你的机器操作系统下载安装程序。安装完成后，运行以下命令验证版本。

```
go version
```

你应该会看到 Go 的版本号以及你的系统架构信息：

```
go version go1.16.4 windows/amd64
```

### 构建包含 SQL 扩展的 k6 二进制

对于非 SQLite 的数据库，运行以下命令构建 k6 二进制：

```
xk6 build master --with github.com/grafana/xk6-sql
```

为 SQLite3 构建时，需要把 `CGO_ENABLED` 设为 1，以确保使用 C 编译器：

```
CGO_ENABLED=1 xk6 build master --with github.com/grafana/xk6-sql
```

在 Windows 平台上，需要显式设置它，先用 `set` 再调用构建命令：

```
set CGO_ENABLED=1
xk6 build master --with github.com/grafana/xk6-sql
```

你应该会在控制台看到如下输出：

```
2021/06/17 14:29:43 [INFO] Temporary folder: C:\Users\wfng\AppData\Local\Temp\buildenv_2021-06-17-1429.359000039
2021/06/17 14:29:43 [INFO] Writing main module: C:\Users\wfng\AppData\Local\Temp\buildenv_2021-06-17-1429.359000039\main.go
2021/06/17 14:29:43 [INFO] Initializing Go module
2021/06/17 14:29:43 [INFO] exec (timeout=10s): C:\Program Files\Go\bin\go.exe mod init k6
go: creating new go.mod: module k6
go: to add module requirements and sums:
        go mod tidy
2021/06/17 14:29:44 [INFO] Pinning versions
2021/06/17 14:29:44 [INFO] exec (timeout=0s): C:\Program Files\Go\bin\go.exe get -d -v go.k6.io/k6@master
go: downloading go.k6.io/k6 v0.32.1-0.20210616133500-9f3dd60fbdc1
go get: added go.k6.io/k6 v0.32.1-0.20210616133500-9f3dd60fbdc1
2021/06/17 14:30:50 [INFO] exec (timeout=0s): C:\Program Files\Go\bin\go.exe get -d -v github.com/grafana/xk6-sql
go get: added github.com/grafana/xk6-sql v0.0.0-20210517160107-d222ad8b93eb
2021/06/17 14:30:52 [INFO] Build environment ready
2021/06/17 14:30:52 [INFO] Building k6
2021/06/17 14:30:52 [INFO] exec (timeout=0s): C:\Program Files\Go\bin\go.exe mod tidy
2021/06/17 14:30:56 [INFO] exec (timeout=0s): C:\Program Files\Go\bin\go.exe build -o C:\Users\wfng\Documents\k6_test\k6.exe -ldflags -w -s -trimpath
2021/06/17 14:31:15 [INFO] Build complete: .\k6.exe
2021/06/17 14:31:15 [INFO] Cleaning up temporary folder: C:\Users\wfng\AppData\Local\Temp\buildenv_2021-06-17-1429.359000039
```

之后，你的工作目录里就会有一个新的 k6 二进制。由于我是在 Windows 平台上构建的，得到的是 k6.exe 可执行文件。

> 💡 **译注**：`xk6` 的构建模型值得说清楚「为什么」——k6 的扩展不是运行时插件，而是在编译期由 `xk6` 生成一个 `main.go`，把官方 k6 与扩展的 Go 代码一起编译成一个新二进制。这解释了文中几处细节：为什么每次加扩展都要重新 build、为什么版本号写的是 `master` 而不是固定 tag、为什么 Windows 上要用 `set` 单独设环境变量（`CGO_ENABLED` 在 Windows 下需显式设置）。同时也意味着，扩展里的 C 依赖（SQLite3 走 cgo）会把「必须装 C 编译器」变成硬性前提。

## k6 脚本

要使用 k6 做负载测试，你需要写一个 JavaScript 文件。我们来看一个简单的、通过 HTTP 压测 API 的示例脚本：

```
import http from 'k6/http';
import { sleep } from 'k6';

export default function () {
  http.get('https://test.k6.io');
  sleep(1);
}
```

每个测试脚本都需要一个 default 函数，它在测试期间会被反复执行。上面的脚本向 k6 自己的测试 API 发起一次 GET 调用，每次执行后 sleep 一秒（针对单个 VU）。

要对数据库做负载测试，你只需要导入前面创建的 SQL 模块，并在 default 函数里写相应代码。

在与 k6 二进制相同的目录里，新建一个名为 script.js 的 JavaScript 文件。

### 导入 SQL 模块

把下面这行加到 `script.js` 中，即可导入刚创建的 SQL 模块：

```
import sql from 'k6/x/sql';
```

命名取决于 [Go 文件](https://github.com/grafana/xk6-sql/blob/master/sql.go)里的定义。在这个例子里，它被定义为 `k6/x/sql`。

### 连接数据库

调用 `sql.open` 函数即可轻松连接数据库：

```
const db = sql.open('sqlite3', './test.db');
```

它接受两个输入参数：

- type - 数据库类型（mysql、postgres、sqlite3、sqlserver）
- name - 数据库名称

### setup 与 teardown 函数

在执行 SQL 命令之前，我们先多了解一点 [k6 测试生命周期](https://grafana.com/docs/k6/latest/using-k6/test-lifecycle/?pg=load-testing-sql-databases&plcmt=in-text)。它通常遵循这样的结构：

```
// 1. init code (call once per VU)

export function setup() {
  // 2. setup code (call once at the beginning of test)
}

export default function (data) {
  // 3. VU code
}

export function teardown(data) {
  // 4. teardown code (call once at the end of test)
}
```

你可以在 setup、default 函数和 teardown 之前加入任意 init 代码。init 代码负责初始化，会为每个虚拟用户（VU）调用一次。

另外，你可以指定 setup 函数，它在测试开始时被调用一次，此时 VU 为 0。相对应地，teardown 在测试结束时被调用一次。

如前所述，default 函数就是 VU 代码，测试期间会被持续执行。

**执行 SQL 命令**

连接数据库之后，你可以使用 `db` 对象调用 exec 来执行任意 SQL 命令。

例如，作为 setup 流程的一部分，在「负载」跑起来之前，你可以新建一张表并往表里插入几行数据：

```
export function setup() {
  db.exec(`CREATE TABLE IF NOT EXISTS person (
           id integer PRIMARY KEY AUTOINCREMENT,
           email varchar NOT NULL,
           first_name varchar,
           last_name varchar);`);

  db.exec(
    "INSERT INTO person (email, first_name, last_name) VALUES('johndoe@email.com', 'John', 'Doe');"
  );
  db.exec(
    "INSERT INTO person (email, first_name, last_name) VALUES('marysue@email.com', 'Mary', 'Sue');"
  );
  db.exec(
    "INSERT INTO person (email, first_name, last_name) VALUES('dorydoe@email.com', 'Dory', 'Doe');"
  );
}
```

同时别忘了在测试结束时用 teardown 函数清理数据库。这个例子删掉表并关闭数据库连接：

```
export function teardown() {
  db.exec('DELETE FROM person;');
  db.exec('DROP TABLE person;');
  db.close();
}
```

### 从数据库查询数据

用 query 函数即可轻松查询输出。我们把它用到负载测试里，看看查询数据库能完成多少次迭代：

```
export default function () {
  const results = sql.query(db, 'SELECT * FROM person;');
}
```

照常，你可以用 check 语句来判定输出。让我们对数据库中的数据总行数做一个简单检查：

```
import sql from 'k6/x/sql';
import { check } from 'k6';

// additional...

export default function () {
  const results = sql.query(db, 'SELECT * FROM person;');
  check(results, {
    'is length 3': (r) => r.length === 3,
  });
}
```

**完整脚本代码**如下：

```
import sql from 'k6/x/sql';
import { check } from 'k6';

const db = sql.open('sqlite3', './test.db');

export function setup() {
  db.exec(`CREATE TABLE IF NOT EXISTS person (
           id integer PRIMARY KEY AUTOINCREMENT,
           email varchar NOT NULL,
           first_name varchar,
           last_name varchar);`);

  db.exec(
    "INSERT INTO person (email, first_name, last_name) VALUES('johndoe@email.com', 'John', 'Doe');"
  );
  db.exec(
    "INSERT INTO person (email, first_name, last_name) VALUES('marysue@email.com', 'Mary', 'Sue');"
  );
  db.exec(
    "INSERT INTO person (email, first_name, last_name) VALUES('dorydoe@email.com', 'Dory', 'Doe');"
  );
}

export function teardown() {
  db.exec('DELETE FROM person;');
  db.exec('DROP TABLE person;');
  db.close();
}

export default function () {
  const results = sql.query(db, 'SELECT * FROM person;');
  check(results, {
    'is length 3': (r) => r.length === 3,
  });
}
```

## 运行测试

脚本写完之后就可以运行测试了。我们先跑一个 5 秒的负载测试：

```
k6 run script.js --duration 5s
```

默认只使用一个虚拟用户（VU），但你可以通过 `--vus` 参数修改。你应该会看到如下输出：

```
          /\      |‾‾| /‾‾/   /‾‾/
     /\  /  \     |  |/  /   /  /
    /  \/    \    |     (   /   ‾‾\
   /          \   |  |\  \ |  (‾)  |
  / __________ \  |__| \__\ \_____/ .io

  execution: local
     script: script.js
     output: -

  scenarios: (100.00%) 1 scenario, 1 max VUs, 35s max duration (incl. graceful stop):
           * default: 1 looping VUs for 5s (gracefulStop: 30s)

running (05.1s), 0/1 VUs, 34467 complete and 0 interrupted iterations
default ✓ [======================================] 1 VUs  5s

     ✓ is length 3

     █ setup

     █ teardown

     checks...............: 100.00% ✓ 34467       ✗ 0
     data_received........: 0 B     0 B/s
     data_sent............: 0 B     0 B/s
     iteration_duration...: avg=143.57µs min=0s med=0s max=43.24ms p(90)=519.2µs p(95)=985.47µs
     iterations...........: 34467   6812.032587/s
     vus..................: 1       min=1         max=1
     vus_max..............: 1       min=1         max=1
```

在这个例子中，输出显示该数据库每秒大约能处理 6812 次查询，每次迭代平均耗时 144µs。

### 加大负载

上一次测试只指定了单个虚拟用户。让我们把并发提到 10，看看 SQLite 表现如何。运行以下命令：

```
k6 run script.js --duration 5s --vus 10
```

你应该会得到如下结果：

```
running (05.1s), 00/10 VUs, 43228 complete and 0 interrupted iterations
default ✓ [======================================] 10 VUs  5s

    ✓ is length 3

    █ setup

    █ teardown

    checks...............: 100.00% ✓ 43228      ✗ 0
    data_received........: 0 B  0 B/s
    data_sent............: 0 B  0 B/s
    iteration_duration...: avg=1.16ms min=0s med=0s max=136.03ms p(90)=522.5µs p(95)=570.15µs
    iterations...........: 43228   8446.461494/s
    vus..................: 10   min=10      max=10
    vus_max..............: 10   min=10      max=10
```

继续这个测试，这次把 VU 设为 100。

```
k6 run script.js --duration 5s --vus 100
```

输出如下：

```
default ✓ [======================================] 100 VUs  5s

    ✓ is length 3

    █ setup

    █ teardown

    checks...............: 100.00% ✓ 97490      ✗ 0
    data_received........: 0 B  0 B/s
    data_sent............: 0 B  0 B/s
    iteration_duration...: avg=5.07ms min=0s med=506.55µs max=140.07ms p(90)=18.13ms p(95)=28.58ms
    iterations...........: 97490   19034.709634/s
    vus..................: 100  min=100     max=100
    vus_max..............: 100  min=100     max=100
```

它表明 SQLite 能支撑 100 个用户，平均每次事务耗时 5.07ms。

在实际场景中，你应该继续加压，直到把数据库压到拥塞、出现性能崩溃为止。这样你才能对自己的**数据库容量上限**有更清楚的判断。

下图把这三轮压测的吞吐与迭代耗时放在一起对照：

![同一脚本只改 --vus：吞吐随并发上涨，但迭代均值的涨幅快得多——这才是判断容量拐点的信号。](/images/posts/grafana/701-load-testing-sql-databases/01-vu-scaling.svg)

> 如果你刚开始用 k6，可以看看如何在脚本里配置[负载选项](https://grafana.com/docs/k6/latest/get-started/running-k6/?pg=load-testing-sql-databases&plcmt=in-text#set-options)，或用 k6 跑一次[压力测试](https://grafana.com/blog/2024/01/30/stress-testing/?pg=load-testing-sql-databases&plcmt=in-text)。

## 关于 k6 扩展

顺带一提，你可以组合多个扩展，构建自己定制的 k6 二进制。例如，用下面的命令构建一个同时支持 sql 与 redis 的 k6 二进制：

```
xk6 build v0.32.0 --with github.com/dgzlopes/xk6-redis --with github.com/grafana/xk6-sql
```

通过这篇教程，我想展示的是：用 k6 单独压测你的数据库或其它依赖有多么容易。如果有任何问题，或者你有兴趣构建扩展，欢迎加入 k6 社区的 [Slack](https://k6.io/slack)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 Grafana k6 与性能测试最省事的方式。我们提供长期免费额度和覆盖各种场景的付费方案。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

## 总结

- **单组件压测的价值在于隔离变量**：把 web 服务器、微服务摘掉之后，测出来的延迟与吞吐才是数据库自身的属性，而不是整条链路叠加的结果。
- **容量结论要压到拐点**：1→10→100 VU 的三轮里吞吐仍在涨（6812→8446→19034），但迭代均值从 143.57µs 涨到 5.07ms，说明延迟已在恶化；只看吞吐会误判「还很宽裕」。
- **指标配对看**：吞吐（iterations/s）和延迟（iteration_duration 的 p95/max）必须一起看，单看任何一项都会得出偏乐观或偏悲观的结论。
- **构建是硬性前提**：SQLite3 需要 `CGO_ENABLED=1` 加 C 编译器，其余数据库不需要；扩展是编译期注入的，换扩展就得重新 build。
- **容易踩的坑**：用 setup 建数据、teardown 清数据时，`db.close()` 必须放在最后，否则后续 `exec` 会失败；另外别忘了这段脚本用的是本地文件数据库，换成远程数据库后网络 RTT 会主导延迟，容量数字不能直接迁移。
