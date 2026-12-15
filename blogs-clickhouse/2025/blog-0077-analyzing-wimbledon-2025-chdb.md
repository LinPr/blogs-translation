# 用 chDB 分析温网网球数据

> 原文标题：Analyzing Wimbledon tennis data with chDB
> 原文链接：https://clickhouse.com/blog/analyzing-wimbledon-2025-chdb
> 发布日期：2025-07-03

---

## 核心要点

- 作者用 ClickHouse 的 SQL 用户自定义函数把网球计分规则写成 **8 个 UDF**（`pointsToWinGame`、`pointsToWinSet`、`pointsToWinMatch`、`pointsToWinTiebreak` 等），直接查 `system.functions WHERE origin = 'SQLUserDefined'` 就能列出来。
- 整个项目跑在 **`clickhouse-local`** 上：`./clickhouse -mn --path wimbledon.chdb` 一条命令启动，不用起 server；`--path` 让数据与函数定义都持久化到本地目录。
- `chDB`（进程内嵌的 ClickHouse OLAP 引擎）**能直接打开 `clickhouse-local` 建的库**，于是同一份 `wimbledon.chdb` 可以被 Python 的 `pytest` 拿来跑参数化测试——不用切换成 ClickHouse Server。
- 用 `uv run --with chdb pytest test_game.py` 一条命令拉起依赖，`pointsToWinGame` 的 15 组比分用例连同其它函数一起，**23 个测试 0.97 秒全通过**。
- 结论验证了作者凭直觉的判断：Alcaraz 首轮虽打满五盘，但在拿到赛点前对手 Fognini 距离赢球一度需要**再打满一整场比赛（72 分）**，实际从未真正构成威胁。
- 最后用 Streamlit + plot.ly 把「距获胜还差几分」画成逐分曲线，整个分析过程没有用 Python 处理过任何一行业务数据。

## 导读

这篇是 Mark Needham 的一次「用 SQL 而不是 Python 做分析」的实验记录。起点是一个很具体的疑问：温网首轮 Alcaraz 打满五盘，他到底有没有真的差点输？要回答它，得先解决网球计分规则里那些反直觉的分支——deuce、advantage、抢七、决胜盘抢十、以及「必须净胜两分」。作者的路径是先在 `clickhouse-local` 里把规则写成 UDF，再用 chDB 让 pytest 直接对这些 UDF 做参数化测试，最后把「距胜利还差几分」算成逐分数列画出来。读完你能拿到一套可复用的小工具链：把业务规则写进数据库的 UDF，用同一个库目录做测试和可视化。

---

2025 年法网 Sinner 对 Alcaraz 的决赛，完美体现了网球那种毫厘之差。Sinner 离胜利只差一分，第四盘拿到过三个冠军点——却不知怎么就眼看着比赛从手里被夺走，[正如 Andy Marshall 那张令人印象深刻的动画所示](https://x.com/AndyMarshall86/status/1931993645378658533)。

在看 Carlos Alcaraz 的温网首轮比赛时，我想起了 Andy 的那张动画。我当时有个直觉：虽然打到了五盘，但 Alcaraz 其实从未真正面临输球的危险。不过我想看看数据能不能支持这个直觉。

我最初试着用 AI 编程助手做点什么，但很快就撞墙了。Claude 和 ChatGPT 似乎都没搞懂网球那套独特的计分系统。它们生成的代码根本跑不通，而且即使有我引导，我也发现自己更多是在受挫而不是在产出。

我起初打算用 Python 写，但转念一想，为什么不用 ClickHouse 来做呢？！下面就是我最后做出来的东西：

![2025-07-03_10-20-29.png](https://clickhouse.com/uploads/2025_07_03_10_20_29_6a6a209642.png)

> 剧透：Alcaraz 其实从来没有真正面临输球的危险！

## 网球计分系统是怎么运作的

我们会看到我是怎么搭的，但先来复习一下网球计分系统是怎么运作的。

一场比赛是三盘两胜或五盘三胜，也就是说你要赢 2 盘或 3 盘才能获胜。在大满贯赛事中，女子比赛是三盘两胜，男子是五盘三胜。

先拿到六局的球员赢下这一盘。但如果双方都打到 5 局，你就必须到 7 局才能赢下这一盘。如果双方都打到 6 局，就要打抢七。抢七是先拿到 7 分者胜，除非是决胜盘——那种情况是先到 10 分。而且在这两种情况下，你都需要净胜两分。

接下来是稍微麻烦一点的部分：一局的计分！

每一局都从 0–0 开始，由一方发球。分数是这样往上走的：

* 第一分：15
* 第二分：30
* 第三分：40

在 40 之后赢下下一分，你就赢下这一局——但前提是你领先两分。

**40–40（Deuce，平分）时会发生什么？**
如果双方都到 40，就叫 deuce。从 deuce 开始，你需要连赢两分才能赢下这一局：

* 赢一分 → 你拿到 Advantage（Ad，占先）。
* 再赢一分 → 你赢下这一局。
* 下一分输了 → 回到 deuce。

这可以来回好几次，直到有人从 deuce 起连赢两分。

## clickhouse-local 简介

现在我们知道了计分规则，是时候在 ClickHouse 里动手做点东西了。ClickHouse 最广为人知的是 ClickHouse Server，它跑在标准的客户端/服务器架构上。

但做这样一个项目，还要跑个服务器再用客户端连上去，实在是太费事了！幸运的是，我们可以用 clickhouse-local——一个独立的命令行工具，提供 ClickHouse 的全部功能，却不需要你跑一个服务器实例。

像平常一样下载 ClickHouse：

```bash
curl https://clickhouse.com  | sh
```

然后启动 clickhouse-local：

```bash
./clickhouse -mn --path wimbledon.chdb
```

我们提供了 `path` 参数，这样插入的任何数据都会持久化到本地磁盘。

## 写一个函数计算赢下一局需要多少分

现在 ClickHouse 已经跑起来了，是时候写一个函数，根据当前比分计算球员赢下这一局还需要多少分。

最终成型的函数如下：

```sql
CREATE OR REPLACE FUNCTION pointsToWinGame AS (p1Score, p2Score) ->
  multiIf(
    p1Score = '40' AND p2Score = 'AD', 3,
    p1Score = '40' AND p2Score = '40', 2,
    p1Score = '40' AND (p2Score = '0' OR p2Score = '15' OR p2Score = '30'), 1,
    p1Score = '30' AND (p2Score = '0' OR p2Score = '15' OR p2Score = '30'), 2,
    p1Score = '30' AND p2Score = '40', 3,
    p1Score = '15' AND (p2Score = '0' OR p2Score = '15' OR p2Score = '30'), 3,
    p1Score = '15' AND p2Score = '40', 4,
    p1Score = '0' AND (p2Score = '0' OR p2Score = '15' OR p2Score = '30'), 4,
    p1Score = '0' AND p2Score = '40', 5,
    p1Score = 'AD', 1,
    0
    );
```

这个函数接收两名球员当前这一局的比分，返回第一位球员距离赢下这一局还差几分。

举例来说，如果比分是 15-40，他需要赢下四分——两分把比分扳回 40-40，另外两分赢下这一局。

我们可以像调用任何内置函数一样调用它，我一开始是通过手动跑各种比分来测试的：

```sql
SELECT
    p1 as player1_score,
    p2 as player2_score,
    pointsToWinGame(p1, p2) as points_to_win
FROM VALUES(
    'p1 String, p2 String',
    ('0', '0'), ('0', '15'), ('0', '30'),
    ('15', '30'),
    ('30', '15'),
    ('30', '40'),
    ('40', '30'),
    ('40', '40'),
    ('AD', '40'),
    ('0', '40'), ('15', '40'), ('30', '40'),
    ('40', 'AD')
);
```

对这个函数来说这不算问题，因为它相对简单；但当我写其它函数时，为了适配不同的计分场景，我不断引入 bug。

我需要写一些自动化测试，能对着我的函数跑，确保它们能用。

## 用 chDB 测试用户自定义函数

做这件事的一种方式是切换到 ClickHouse Server，然后写测试，通过某个 ClickHouse 客户端库来执行函数。

另一种方式是使用 [chDB](https://clickhouse.com/docs/chdb)——一个由 ClickHouse 驱动的快速进程内 SQL OLAP 引擎，支持 Python、Go、Rust、NodeJS 和 Bun。

chDB 的一个妙处是它[能直接操作 clickhouse-local 创建的数据库](https://clickhouse.com/docs/chdb/guides/clickhouse-local)。把一切接起来应该相当容易。

比分的组合足够少，可以全部测一遍。我不是 fancy Python 测试框架的专家，所以用的是老牌的 pytest。

下面是我写的一个[参数化测试](https://docs.pytest.org/en/stable/how-to/parametrize.html)，用来检查 `pointsToWinGame` 函数是否正常工作：

```python
from chdb import session as chs
import pytest

sess = chs.Session("wimbledon.chdb")

@pytest.mark.parametrize("p1,p2,expected", [
  ("'0'", "'40'", 5),
  ("'0'", "'0'", 4),
  ("'0'", "'15'", 4),
  ("'0'", "'30'", 4),
  ("'15'", "'40'", 4),
  ("'15'", "'15'", 3),
  ("'15'", "'30'", 3),
  ("'30'", "'40'", 3),
  ("'40'", "'AD'", 3),
  ("'30'", "'30'", 2),
  ("'40'", "'40'", 2),
  ("'40'", "'30'", 1),
  ("'40'", "'15'", 1),
  ("'40'", "'0'", 1),
  ("'AD'", "'40'", 1),

])
def test_points_to_win_normal_game(p1, p2, expected):
    result = sess.query(f"""
    SELECT pointsToWinGame({p1}, {p2}) as points
    """, "DataFrame")

    assert result["points"].values[0] == expected
```

在脚本顶部，我们初始化 chDB 数据库，它指向 `wimbledon.chdb` 目录，那里加载着全部函数。

再往下看，可以看到我们的测试接收三个参数：

* `p1`——第一位球员这一局的比分
* `p2`——另一位球员这一局的比分
* `expected`——第一位球员赢下这一局还需要的分数

然后我们可以用 [uv 包管理器](https://docs.astral.sh/uv/)来跑这些测试：

```bash
uv run --with chdb pytest test_game.py
```

```
test_game.py .......................                                                                                                                                                                                                                                                   [100%]

===================================================================================================================================== 23 passed in 0.97s =====================================================================================================================================
```

我重复了这个「写函数 + 写测试」的工作流，来确定赢下当前这一盘剩余局数、以及剩余盘数各需要多少分。

我们还有别的函数，但这里就不逐个过一遍了——你可以到 [wimbledon-chdb](https://github.com/mneedham/wimbledon-chdb) GitHub 仓库里看它们的定义和对应的测试。

我们可以写下面这条查询来看这些函数的列表：

```sql
SELECT name
FROM system.functions
WHERE origin = 'SQLUserDefined';
```

```
┌─name─────────────────────┐
│ pointsToWinTiebreak      │
│ pointsToWinMatch         │
│ pointsToWinFinalSet      │
│ pointsToWinGame          │
│ pointsToWinSet           │
│ pointsToWinOtherSetsBO3  │
│ pointsToWinOtherSetsBO5  │
│ pointsToWinMatchTiebreak │
└──────────────────────────┘
```

{{< figure src="/images/posts/clickhouse/blog-0077-analyzing-wimbledon-2025-chdb/01-flow.svg" caption="一份 wimbledon.chdb 目录贯穿全程：clickhouse-local 把 8 个计分 UDF 写进去，chDB 在 pytest 里用同一个目录读回这些函数做校验，Streamlit 再把算出的逐分数列画成曲线。" >}}

## 把网球数据存进 ClickHouse

[温网官网](https://www.wimbledon.com/en_GB/scores/results/day10.html)有逐分数据，可以用来探索比赛，看看 Alcaraz 离输掉首轮有多近。

我们首先创建一张 `matches` 表，存一点关于比赛的元数据：

```sql
CREATE TABLE matches
(
    p1Name String,
    p2Name String,
    match String,
    event String
)
ENGINE = MergeTree
ORDER BY match;
```

`event` 列标明这是男子还是女子比赛，这样我们就知道该用三盘两胜还是五盘三胜的计分方式。

```sql
SELECT * FROM matches LIMIT 3;
```

```
┌─p1Name─────────┬─p2Name───────────┬─match─┬─event─┐
│ Jannik Sinner  │ Luca Nardi       │ 1101  │ Men   │
│ Pedro Martinez │ George Loffhagen │ 1103  │ Men   │
│ Mariano Navone │ Denis Shapovalov │ 1104  │ Men   │
└────────────────┴──────────────────┴───────┴───────┘
```

接下来这张 `points` 表记录那些比赛里的每一分。

```sql
CREATE TABLE points
(
    MatchWinner String,
    SetWinner String,
    GameWinner String,
    p1 Tuple(setsWon UInt8, gamesWon UInt8, score String),
    p2 Tuple(setsWon UInt8, gamesWon UInt8, score String),
    ElapsedTime String,
    PointNumber UInt16,
    match String
)
ORDER BY match;
```

每一行都含有判断某位球员离获胜还有多近所需的全部数据——我们不需要考虑任何其它行。下面是 Alcaraz 的赛点：

```sql
SELECT *
FROM points
WHERE match = '1164' AND MatchWinner <> '0
FORMAT Vertical;
```

```
Row 1:
──────
MatchWinner: 2
SetWinner:   2
GameWinner:  2
p1:          (2,1,'0')
p2:          (3,6,'0')
ElapsedTime: 4:36:56
PointNumber: 357
match:       1164
```

> 💡 **译注**：上面这条查询的 `MatchWinner <> '0` 少了一个收尾单引号，是原文里就有的手误——直接复制会报语法错误，补成 `MatchWinner <> '0'` 即可。顺带解释这张表为什么「一行就够」：`p1`/`p2` 两个 `Tuple` 把「已赢盘数、本盘已赢局数、本局比分」三件事塞进一个值，所以任意一分的行都是自包含的——不需要回溯历史行去重建比分状态。这正是这类逐分分析能用 SQL 而不是用 Python 循环的关键：**状态被物化进了每一行**。

## 计算离获胜还差几分

数据已经加载好了，现在我们要写查询来确定一位球员离胜利还差几分。Alcaraz 首轮比赛的查询如下：

```sql
WITH
  pointsToWinMatch(
    matches.event = 'Men', MatchWinner, GameWinner, SetWinner, '1', p1.setsWon, p2.setsWon, p1.gamesWon, p2.gamesWon, p1.score, p2.score
  ) AS p1PointsToWin,
  pointsToWinMatch(
    matches.event = 'Men', MatchWinner, GameWinner, SetWinner, '2', p2.setsWon, p1.setsWon, p2.gamesWon, p1.gamesWon, p2.score, p1.score
  ) AS p2PointsToWin
select PointNumber, p1Name, p1PointsToWin AS p1, p2PointsToWin AS p2, p2Name
FROM points
JOIN matches ON matches.match = points.match
WHERE match = '1164'
ORDER BY PointNumber;
```

最后五行如下：

```
┌─PointNumber─┬─p1Name────────┬─p1─┬─p2─┬─p2Name─────────┐
│         353 │ Fabio Fognini │ 24 │  2 │ Carlos Alcaraz │
│         354 │ Fabio Fognini │ 23 │  2 │ Carlos Alcaraz │
│         355 │ Fabio Fognini │ 22 │  2 │ Carlos Alcaraz │
│         356 │ Fabio Fognini │ 23 │  1 │ Carlos Alcaraz │
│         357 │ Fabio Fognini │ 72 │  0 │ Carlos Alcaraz │
└─────────────┴───────────────┴────┴────┴────────────────┘
```

我们可以看到 Alcaraz 一步步逼近胜利，直到他不再有任何分数需要去赢，而 Fognini 要想赢就得把整场比赛重打一遍！

## 用 Streamlit 和 plot.ly 可视化「离胜利的距离」

最后，我想把它打包成一个小应用，方便探索不同的比赛。我用的是 Streamlit 和 [plot.ly](http://plot.ly)。所有代码都在仓库里，主要由 ChatGPT 写成，我做了一些调整。

你可以用 `uv` 在本地运行它：

```bash
uv run --with chdb --with plotly --with streamlit \
streamlit run app.py  --server.headless True
```

下面是这个应用长什么样的动画：

![2025-07-03_12-01-42 (1).gif](https://clickhouse.com/uploads/2025_07_03_12_01_42_1_e33f0f1548.gif)

你也可以访问 [wimbledon2025.streamlit.app/](https://wimbledon2025.streamlit.app/) 自己玩一下。

---

## 总结

- **把规则写进 SQL，而不是写进 Python**：网球计分是有明确状态机的领域，用 `multiIf` + `CREATE FUNCTION` 表达比用 Python 层层 `if` 更贴近原始规则，也天然能在查询里被逐行调用。
- **`clickhouse-local --path` 是一个被低估的形态**：它给出「一个目录就是一个数据库」的体验，没有 server、没有端口、没有连接串，适合数据分析脚本和一次性项目。
- **chDB 的价值在于复用而不是替代**：它打开的就是 clickhouse-local 的库目录，所以 UDF、表、数据全都能被 Python 侧的测试直接读到——不需要为了测试专门搭一套 server。
- **测试成本低到值得做**：比分组合是可穷举的，15 组参数化用例配上 `uv run --with`，新增依赖零配置、整套 23 个测试 0.97 秒跑完。规则类 UDF 的 bug 往往只在边界比分上出现（deuce、AD），手测很难覆盖全。
- **AI 助手的失败点是领域知识而不是语法**：作者明确指出两个模型都没理解网球计分。规则本身能被表述成条件表，让模型去猜反而不如自己把条件写清楚。
- 结论层面：Alcaraz 从未真正处在输球边缘——对手在赛点时理论上还需再赢 72 分，而一场完整比赛通常也就这个量级。
