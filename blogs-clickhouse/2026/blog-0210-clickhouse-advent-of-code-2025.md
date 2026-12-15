# 在 ClickHouse 里解「不可能」：2025 年 Advent of Code

> 原文标题：Solving the "Impossible" in ClickHouse: Advent of Code 2025
> 原文链接：https://clickhouse.com/blog/clickhouse-advent-of-code-2025
> 发布日期：2026-07-30

---

## 核心要点

- Advent of Code 2025 的 12 道算法题全部用**纯 ClickHouse SQL** 解出，不用任何 UDF、不预处理输入、不建临时表，整题必须是一条原子查询。
- 关键武器是 `arrayFold`、`arrayReduce` 这类高阶函数，加上 `WITH RECURSIVE`、`format()` 表函数和几何/位运算/距离函数库，把命令式循环改写成向量化数据流。
- 三道题的技术点最有代表性：Day 4 用递归 CTE 做细胞自动机式收敛，Day 7 用 `arrayFold` + `sumMap` 做「多世界」波前传播，Day 8 用 `L2Distance` + 并查集求最小生成树。
- 结果与 Python/Rust 实现完全一致（例如 Day 1 的 Part 1 = 1100、Part 2 = 6358），但作者承认计算效率未必最优。
- 该实验证明 ClickHouse 更接近一台高性能向量计算引擎：字符串、数组、递归、几何、位运算都在一个引擎内闭环，无需把数据搬出去。

## 导读

每年 12 月的 Advent of Code 以需要复杂数据结构、图遍历、三维几何和状态机著称，社区普遍认为用 SQL 解这些题属于「自找麻烦」。本文记录 ClickHouse 团队给自己立下三条硬规矩——纯 SQL、只吃原始输入、单条查询——然后把 12 天题目逐个解完的全过程。读者能从中看到：哪些 SQL 原语可以替代命令式循环、每条查询为什么这么写、以及「向量化 + 高阶函数 + 递归 CTE」这套组合在什么边界内够用。

---

## 引言

每年 12 月，编程社区都会聚在一起做一场集体仪式：[Advent of Code](https://adventofcode.com/)。它由 Eric Wastl 创建，是一本小小的编程谜题年历，从 12 月 1 日到 12 月 12 日每天放出一道新题。

这些题目不是那种典型的「修 bug」或「写个 API」任务，而是算法挑战：需要复杂数据结构、图遍历、三维几何、元胞自动机模拟、寻路算法。开发者自然通常会拿 Python、Rust、Go、C++ 这类通用语言去解。

### 为什么不用 SQL？

让数据库来解这些题，一般被认为是走错了方向。标准 SQL 是声明式语言，为检索和聚合关系型数据而设计，而不是为命令式游戏循环或复杂状态管理而设计。它缺乏这些谜题通常需要的数据结构（栈、队列、树）的原生支持，而试图用标准 JOIN 去解，通常换来性能灾难或语法错误。简而言之，用 SQL 做 Advent of Code 被普遍认为是「不可能的」——或者至少是极其痛苦的。

### ClickHouse 的路子

在 ClickHouse，我们不喜欢「不可能」这个词。我们相信，只要工具对，**一切**都是数据问题。ClickHouse 不只是快的 OLAP 数据库，它是一个向量化查询引擎，配有一个庞大的分析函数库，可以被 ~~滥用~~ 弯折去解通用计算问题。

为了证明这一点，我们决定不按常规方式完成 2025 年 Advent of Code：用**纯 ClickHouse SQL**。

### 规则

为了确保没有走捷径，我们给自己的解法立了三条严格规则：

1. **只用纯 ClickHouse SQL**：绝对不允许用户定义函数（UDF），尤其不允许 *executable* UDF——那等于允许我们通过 shell 调 Python 或 Bash 来「作弊」。如果查询引擎原生做不到，那我们就做不到。

2. **只吃原始输入**：Advent of Code 的输入通常是一个杂乱的文本文件，有时是一列数字，有时是一张 ASCII 字符画地图，有时是一段晦涩的指令。我们不允许预处理这些数据。解法查询必须原封不动地接受 AoC 挑战给出的那串原始输入字符串，并在查询内部完成解析。

3. **「单条查询」约束**：这是最难的一条。不允许建表、建物化视图、建临时表来存中间状态。整个谜题——从解析输入，到解出 Part 1，再到解出（通常复杂得多的）Part 2——必须作为**一条原子查询**执行。这迫使我们大量依赖 CTE，把逻辑串在一次不中断的执行里。

以下是 2025 年 Advent of Code 全部 12 天的解法，展示了我们如何把「不可能」的算法挑战变成纯 ClickHouse SQL 查询。

> **Note**：为了遵守 Advent of Code 的分发政策，下面的查询用一个包装过的 `URL()` 表来获取原始谜题输入，从而不把输入暴露出来。带直接字符串输入处理的原始查询版本可以在我们的 [ClickHouse/TreeHouse](https://github.com/ClickHouse/TreeHouse) 仓库里找到。

单条查询约束逼出一条固定的骨架：解析 → 展开 → 折叠 → 聚合。下面每一道题的解法都可以放回这条流水线上看——区别只在于用 `arrayJoin` 还是 `ngrams` 展开、用 `arrayFold` 还是递归 CTE 折叠。

{{< figure src="/images/posts/clickhouse/blog-0210-clickhouse-advent-of-code-2025/01-flow.svg" caption="单条查询的通用骨架：原始输入在 CTE 内被解析成列、展开成行，再由累加器折叠出状态，最后聚合出两问结果，全程不落任何表。" >}}

## Day 1：秘密入口

**谜题**：精灵们用一台旋转表盘保险柜锁住了秘密入口。题目要求模拟一个标着 0-99 的表盘，按 `L68`（向左转 68 格）、`R48`（向右转 48 格）这样的指令序列移动。

- **Part 1** 求从 50 出发、所有旋转结束后表盘的最终位置。
- **Part 2** 要求更复杂的模拟：统计整个过程中表盘指向 0 的**确切次数**，包括它在旋转途中多次经过 0 的中间点击。

**我们怎么用 ClickHouse SQL 解**：我们把这段模拟当成流处理问题，而不是过程式循环。既然表盘的状态完全取决于历史移动，我们就可以一次性算出每条指令对应的累计位置。我们把方向解析成正（右）负（左）整数，然后用窗口函数生成步数的运行总和。Part 2 需要检测「穿越零点」，所以我们把当前运行总和与上一行的总和比较，判断表盘是否经过了 0。

**实现细节**：

1. [`sum() OVER (...)`](https://clickhouse.com/docs/en/sql-reference/window-functions)：用标准 SQL 窗口函数维护表盘位置的「运行总和」。把左右方向归一成正负值之后，我们在一次扫描中跟踪了每一行的累计位置。

```sql
sum(normalized_steps) OVER (ORDER BY instruction_id) AS raw_position
```

2. [`lagInFrame`](https://clickhouse.com/docs/en/sql-reference/window-functions)：要数清经过零点的次数，我们需要知道本次旋转之前表盘在哪。用 `lagInFrame` 窥视上一行的位置，就能比较一次旋转的起点和终点，从数学上判断 0 是否落在两者之间。

> 💡 **译注**：这里特意用 `lagInFrame` 而不是 `lag`，原因不是风格偏好。ClickHouse 早期的 `lag`/`lead` 等函数对窗口帧的处理有已知缺陷（可能读到帧外的行），官方把它们标记为 deprecated 并收进 `allow_deprecated_error_prone_window_functions` 开关后面，Day 8 的完整解法末尾就能看到这个 setting；`lagInFrame` 才是按当前帧语义取值的安全版本。写递归/累加类逻辑时，取上一行的值必须走 `lagInFrame`。

**完整解法**：

```sql
WITH
--Fetch puzzle input
input_wrapper AS (SELECT raw_blob AS input FROM aoc.input1),

-- Parse the input string into individual instructions
parsed_instructions AS (
    -- Initial placeholder row
    SELECT
        0 AS instruction_id,
        'R50' AS raw_instruction,
        'R' AS direction,
        50::Int16 AS steps

    UNION ALL

    -- Parse each line from input
    SELECT
        rowNumberInAllBlocks() + 1 AS instruction_id,
        raw AS raw_instruction,
        substring(raw, 1, 1) AS direction,
        substring(raw, 2)::Int16 AS steps
    FROM format(TSV, 'raw String', (SELECT input FROM input_wrapper))
),

-- Part 1: Calculate positions with simple modulo wrapping
part1_positions AS (
    SELECT
        instruction_id,
        raw_instruction,
        direction,
        steps,

        -- Normalize direction: positive for R, negative for L
        if(direction = 'R', steps % 100, -1 * (steps % 100)) AS normalized_steps,

        -- Calculate cumulative position
        sum(normalized_steps) OVER (
            ORDER BY instruction_id
        ) AS raw_position,

        -- Wrap position to 0-99 range
        ((raw_position % 100) + 100) % 100 AS position
    FROM parsed_instructions
),

-- Part 2: Calculate positions with full movement tracking
position_calculations AS (
    SELECT
        instruction_id,
        raw_instruction,
        direction,
        steps,

        -- Normalize direction (no modulo yet)
        if(direction = 'R', steps, -1 * steps) AS normalized_steps,

        -- Calculate cumulative raw position
        sum(normalized_steps) OVER (
            ORDER BY instruction_id ASC
        ) AS raw_position,

        -- Wrap to 0-99 range
        ((raw_position % 100) + 100) % 100 AS position
    FROM parsed_instructions
),

-- Track turn counts based on position changes
turn_tracking AS (
    SELECT
        *,

        -- Get previous position for comparison
        lagInFrame(position) OVER (
            ORDER BY instruction_id ASC
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS previous_position,

        -- Calculate turns for this instruction
        if(
            instruction_id = 0,
            0,

            -- Base turns from full rotations
            floor(steps / 100) +

            -- Additional turn if we wrapped around
            if(
                direction = 'R',
                (position != 0 AND previous_position != 0 AND position < previous_position) ? 1 : 0,
                (position != 0 AND previous_position != 0 AND position > previous_position) ? 1 : 0
            )
        ) +

        -- Extra turn if we land exactly on position 0
        if(instruction_id != 0 AND position = 0, 1, 0) AS turn_count
    FROM position_calculations
),

-- Calculate cumulative turn counts
part2_turn_counts AS (
    SELECT
        instruction_id,
        raw_instruction,
        direction,
        steps,
        position,
        turn_count,

        -- Running sum of turns
        sum(turn_count) OVER (
            ORDER BY instruction_id ASC
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS cumulative_turns
    FROM turn_tracking
)

-- Final results for both parts
SELECT
    'Part 1' AS part,
    countIf(position = 0) AS solution -- Should be 1100 with my input
FROM part1_positions

UNION ALL

SELECT
    'Part 2' AS part,
    max(cumulative_turns)::UInt64 AS solution -- Should be 6358 with my input
FROM part2_turn_counts;
```

[查看完整题目描述](https://adventofcode.com/2025/day/1)

---

## Day 2：礼品店

**谜题**：你在帮忙清理一个塞满无效产品 ID 的礼品店数据库。输入是一组 ID 区间（例如 11-22、95-115）。

- **Part 1** 把「无效 ID」定义为一个序列恰好重复两次（如 1212 或 55）。
- **Part 2** 把定义放宽到任何序列重复**至少**两次（如 123123123 或 11111）。目标是求和所有落在给定区间内的无效 ID。

**我们怎么用 ClickHouse SQL 解**：我们不去写循环遍历数字，而是借助 ClickHouse 「炸开」数据的能力。把紧凑的输入区间（如 11-22）瞬间展开成上百万行——区间里每个整数一行。有了每个候选 ID 一行之后，把它们转成字符串，再并行地用数组函数检查重复模式。

**实现细节**：

1. [`arrayJoin`](https://clickhouse.com/docs/en/sql-reference/functions/array-functions#arrayjoin)：这是我们生成行的主力函数。用 `range(start, end)` 为每一行输入造一个整数数组，再用 `arrayJoin` 把它炸成多行。这样筛出无效 ID 就退化成一条简单的 `WHERE` 条件。

```sql
SELECT arrayJoin(range(bounds[1], bounds[2] + 1)) AS number
```

2. [`arrayExists`](https://clickhouse.com/docs/sql-reference/functions/array-functions#arrayExists)：Part 2 需要检查是否存在某个子串长度（从 1 到字符串长度）能构成重复模式。我们用带 lambda 的 `arrayExists` 遍历所有可能的子串长度；只要任一长度让 lambda 返回 1，这个 ID 就被标记。

```sql
arrayExists(
    x -> (string_length % x = 0) AND (repeat(substring(..., x), ...) = number_string),
    range(1, string_length)
)
```

**完整解法**：

```sql
-- Define puzzle input
WITH input_wrapper AS (SELECT trimRight(raw_blob,'\n') AS input FROM aoc.input2),

-- Parse range bounds from input string
range_bounds AS (
    SELECT arrayMap(
        x -> x::UInt64,
        splitByChar('-', arrayJoin(splitByChar(',', (SELECT input FROM input_wrapper)::String)))
    ) AS bounds
),

-- Expand ranges into individual numbers
expanded_numbers AS (
    SELECT
        arrayJoin(range(bounds[1], bounds[2] + 1)) AS number,
        toString(number) AS number_string,
        length(number_string) AS string_length
    FROM range_bounds
),

-- Analyze each number for repeating patterns
repeating_analysis AS (
    SELECT
        number_string,
        toUInt64(number_string) AS number,

        -- Part 2: Check if string is made of any repeating pattern
        -- (e.g., "123123" = "123" repeated, "1111" = "1" repeated)
        arrayExists(
            x -> (string_length % x = 0)
                AND (
                    repeat(
                        substring(number_string, 1, x),
                        (string_length / x)::UInt32
                    ) = number_string
                ),
            range(1, string_length)
        ) AS has_pattern_repeat,

        -- Part 1: Check if second half equals first half
        -- (e.g., "1212" -> "12" = "12", "123123" -> "123" = "123")
        if(
            string_length % 2 = 0
            AND substring(number_string, (string_length / 2) + 1, string_length / 2)
                = substring(number_string, 1, string_length / 2),
            1,
            0
        ) AS has_half_repeat
    FROM expanded_numbers
    WHERE
        has_pattern_repeat != 0
        OR has_half_repeat != 0
    ORDER BY number ASC
)

-- Calculate final solutions
SELECT
    sumIf(number, has_half_repeat = 1) AS part_1_solution, -- Should be 24043483400 with my input
    sumIf(number, has_pattern_repeat = 1) AS part_2_solution -- Should be 38262920235 with my input
FROM repeating_analysis
```

[查看完整题目描述](https://adventofcode.com/2025/day/2)

---

## Day 3：大堂

**谜题**：你要用一排排电池（每个电池组是一串数字，如 987654321）启动一部扶梯。

- **Part 1** 要求恰好挑两个电池（数字），拼成尽可能大的两位数，并保持它们原来的相对顺序。
- **Part 2** 规模放大：恰好挑 12 个电池，拼成尽可能大的 12 位数。这就变成一个贪心优化问题——你总想取当前可选的最大数字，同时还要保证它后面剩下的数字足够拼完整个序列。

**我们怎么用 ClickHouse SQL 解**：Part 1 是直白的字符串操作，但 Part 2 需要我们在遍历数字的过程中维护状态。我们要同时跟踪「还差几位」和「当前在字符串中的位置」，才不会乱序取数。我们用 `arrayFold` 直接在 SQL 里实现这个贪心算法，把当前约束打包成一个累加器元组一路携带。

**实现细节**：

1. [`arrayFold`](https://clickhouse.com/docs/sql-reference/functions/array-functions#arrayFold)：用这个高阶函数实现 `reduce()` 式逻辑。累加器存一个元组：`(digits_remaining, current_position, accumulated_value)`。折叠的每一步都计算出下一个合法的最优数字，并相应更新状态元组。

```sql
arrayFold(
    (accumulator, current_element) -> ( ... ), -- Update logic
    digits,
    (num_digits_needed, 0, 0) -- Initial state
)
```

2. [`ngrams`](https://clickhouse.com/docs/sql-reference/functions/splitting-merging-functions#ngrams)：为了把数字串当数组处理，我们用 `ngrams(string, 1)`。它本来用于文本分析，在这里正好顺手把字符串切成单字符数组，再转成整数喂给 `arrayFold`。

**完整解法**：

```sql
-- Define puzzle input
WITH input_wrapper AS (SELECT trimBoth(raw_blob,'\n') AS input FROM aoc.input3),

-- Convert input to array of digit values for Part 2
digit_array AS (
    SELECT
        arrayMap(
            x -> toUInt8(x),
            ngrams(arrayJoin(splitByChar('\n', (SELECT input FROM input_wrapper)::String)), 1)
        ) AS digits,
        length(digits) AS total_digits
),

-- Constants
12 AS num_digits_needed,

-- Part 1: Find largest two-digit number from each line
part1_largest_pairs AS (
    SELECT
        ngrams(arrayJoin(splitByChar('\n', (SELECT input FROM input_wrapper)::String)), 1) AS chars,
        arraySlice(chars, 1, length(chars) - 1) AS chars_without_last,

        -- Find first max digit, then find max digit after it
        concat(
            arrayMax(chars_without_last),
            arrayMax(
                arraySlice(
                    chars,
                    arrayFirstIndex(
                        x -> x = arrayMax(chars_without_last),
                        chars
                    ) + 1
                )
            )
        )::Int16 AS largest_two_digit
),

-- Part 2: Build largest N-digit number by greedily selecting max digits
part2_greedy_selection AS (
    SELECT
        digits,

        -- Iteratively build number by selecting maximum available digit
        arrayFold(
            (accumulator, current_element) -> (
                -- Decrement remaining digits counter
                greatest(accumulator.1 - 1, 0)::Int64,

                -- Update position: find where max digit is in remaining slice
                accumulator.2 + (
                    arrayFirstIndex(
                        x -> x = arrayMax(
                            arraySlice(
                                digits,
                                accumulator.2 + 1,
                                total_digits - accumulator.1 - accumulator.2 + 1
                            )
                        ),
                        arraySlice(
                            digits,
                            accumulator.2 + 1,
                            total_digits - accumulator.1 - accumulator.2 + 1
                        )
                    )
                )::UInt64,

                -- Accumulate joltage: add max digit * 10^(remaining-1)
                accumulator.3 + if(
                    accumulator.1 = 0,
                    0::UInt64,
                    arrayMax(
                        arraySlice(
                            digits,
                            accumulator.2 + 1,
                            total_digits - accumulator.1 - accumulator.2 + 1
                        )
                    ) * intExp10(greatest(0, accumulator.1 - 1))
                )
            ),
            digits,

            -- Initial accumulator state:
            -- (digits_remaining, current_position, accumulated_value)
            (num_digits_needed::Int64, 0::UInt64, 0::UInt64)
        ).3 AS joltage  -- Extract the accumulated value (3rd element)

    FROM digit_array
)

-- Combine results from both parts
SELECT
    'Part 1' AS part,
    sum(largest_two_digit)::UInt64 AS solution -- Should be 17263 with my input
FROM part1_largest_pairs

UNION ALL

SELECT
    'Part 2' AS part,
    sum(joltage) AS solution -- Should be 170731717900423 with my input
FROM part2_greedy_selection
```

[查看完整题目描述](https://adventofcode.com/2025/day/3)

---

## Day 4：印刷部

**谜题**：精灵们要打穿一堵纸卷墙。这道题是康威生命游戏的变体。给你一个网格，`@` 表示一卷纸。

- **Part 1** 定义规则：若一卷纸的邻居少于 4 个，它就可以被「取用」（移除）。统计初始状态下有多少卷符合这个条件。
- **Part 2** 要求递归模拟这个过程。移除一卷纸可能让别的纸变得可访问。你要不断移除可访问的纸卷，直到系统稳定，再统计总共移除了多少。

**我们怎么用 ClickHouse SQL 解**：因为这道题需要迭代模拟、每一步依赖上一步，我们用了递归 CTE。网格表示成一组 `(x, y)` 坐标。每一轮递归做一次自连接，为每个点统计邻居数；然后过滤只保留「活下来」的点（邻居数 >= 4），其余隐式地被移除。递归一直跑到点的数量不再变化为止。

**实现细节**：

1. [`WITH RECURSIVE`](https://clickhouse.com/docs/sql-reference/statements/select/with#recursive-queries)：用标准 SQL 递归 CTE 处理图遍历。基础情形选出所有初始纸卷位置，递归步骤根据邻居数修剪这个集合。

```sql
WITH RECURSIVE recursive_convergence AS (
    -- Base case: all points
    UNION ALL
    -- Recursive step: keep points with >= 4 neighbors
    SELECT ... HAVING countIf(...) >= 4
)
```

2. [`argMin`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/argmin)：为了找到模拟稳定的确切时刻，我们记录每一层递归深度上的点数。用 `argMin(point_count, depth)` 取出「点数不再变化」的最小深度上剩余点的数量。

> 💡 **译注**：为什么非要用 `argMin` 而不是先 `ORDER BY depth LIMIT 1`？因为这里要的不是「按深度排第一的那行」，而是「在满足 `point_count = previous_count` 的那些行里，深度最小的那行所携带的计数」。`argMin(point_count, depth)` 正是这个语义：按 `depth` 取最小，返回同一行上的 `point_count`。聚合函数比排序取首行更省一次全量排序，而且不会因为后续再加过滤条件而改变语义。

**完整解法**：

```sql
WITH RECURSIVE
-- Define puzzle input (grid with '@' symbols)
input_wrapper AS (SELECT raw_blob AS input FROM aoc.input4),

-- Split input into lines
input_lines AS (
    SELECT splitByChar('\n', (SELECT input FROM input_wrapper)::String) AS lines
),

-- Find all '@' symbol positions in the grid
grid_points AS (
    SELECT arrayJoin(
        arrayFlatten(
            arrayMap(
                line_tuple ->
                    arrayMap(
                        x_pos -> (x_pos, line_tuple.2),
                        arrayFilter(
                            (pos, val) -> val = '@',
                            arrayEnumerate(line_tuple.1),
                            line_tuple.1
                        )
                    ),
                arrayMap(
                    (line, line_num) -> (ngrams(line, 1), line_num),
                    lines,
                    range(1, length(lines) + 1)
                )
            )
        )::Array(Tuple(UInt8, UInt8))
    ) AS point
    FROM input_lines
),

-- Expand points into separate columns
initial_points AS (
    SELECT
        point.1 AS x,
        point.2 AS y
    FROM grid_points
),

-- Recursive CTE: Keep only points with 4+ neighbors at each iteration
recursive_convergence AS (
    -- Base case: all initial points at depth 1
    SELECT
        x,
        y,
        1 AS depth
    FROM initial_points

    UNION ALL

    -- Recursive case: keep points with at least 4 neighbors
    SELECT
        p.x,
        p.y,
        depth + 1 AS depth
    FROM recursive_convergence AS p
    CROSS JOIN recursive_convergence AS q
    WHERE depth < 256  -- Maximum recursion depth
    GROUP BY p.x, p.y, depth
    HAVING countIf(
        q.x BETWEEN p.x - 1 AND p.x + 1
        AND q.y BETWEEN p.y - 1 AND p.y + 1
        AND NOT (p.x = q.x AND p.y = q.y)
    ) >= 4
),

-- Track point counts at each depth level
depth_statistics AS (
    SELECT
        depth,
        count() AS point_count,
        lagInFrame(point_count, 1) OVER (ORDER BY depth) AS previous_count
    FROM recursive_convergence
    GROUP BY depth
    ORDER BY depth
),

-- Find the depth where the count stabilizes (no more points removed)
stabilization_analysis AS (
    SELECT
        min(depth) AS stabilization_depth,
        argMin(point_count, depth) AS stabilized_count
    FROM depth_statistics
    WHERE point_count = previous_count
        AND point_count > 0
),

-- Part 1: Points removed after first iteration (depth 2)
part1_solution AS (
    SELECT
        (SELECT count() FROM initial_points) -
        (SELECT point_count FROM depth_statistics WHERE depth = 2 LIMIT 1) AS solution
),

-- Part 2: Points removed when convergence stabilizes
part2_solution AS (
    SELECT
        (SELECT count() FROM initial_points) - stabilized_count AS solution
    FROM stabilization_analysis
),

-- Combine results from both parts (necessary to prevent a bug with recursive CTE/external UNIONs)
combined_solutions AS (
SELECT
    'Part 1' AS part,
    solution -- Should be 1604 with my input
FROM part1_solution

UNION ALL

SELECT
    'Part 2' AS part,
    solution -- Should be 9397 with my input
FROM part2_solution)

select * from combined_solutions settings use_query_cache=true, query_cache_share_between_users = 1, query_cache_nondeterministic_function_handling = 'save', query_cache_ttl = 80000000, result_overflow_mode = 'throw', read_overflow_mode = 'throw'
```

[查看完整题目描述](https://adventofcode.com/2025/day/4)

---

## Day 5：食堂

**谜题**：精灵们遇到一个库存问题，涉及若干「新鲜」ID 区间（例如 3-5、10-14）。

- **Part 1** 问有多少个具体物品 ID 落在任一新鲜区间内。
- **Part 2** 问新鲜区间覆盖的**唯一整数总数**（即所有区间的并集）。例如区间 1-5 与 3-7，并集是 1-7（大小 7），而不是 1-5 加 3-7（大小 10）。

**我们怎么用 ClickHouse SQL 解**：这是经典的区间求交/求并问题。Part 1 是简单过滤，Part 2 需要合并重叠区间。手写区间合并从数学上很繁琐，但 ClickHouse 有一个专门为此设计的聚合函数，把一个复杂几何算法变成了一行。

**实现细节**：

1. [`intervalLengthSum`](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/intervalLengthSum)：用这个专用聚合函数计算区间并集的总长度。它自动处理重叠和嵌套区间，省掉了我们自己写合并逻辑。

```sql
SELECT intervalLengthSum(range_tuple.1, range_tuple.2) AS solution
```

2. [`arrayExists`](https://clickhouse.com/docs/sql-reference/functions/array-functions#arrayExists)：Part 1 用 `arrayExists` 检查某个 ID 是否落在数组里**任一**合法区间内。这样不用把区间炸成几十亿行就能高效完成判断。

**完整解法**：

```sql
-- Define puzzle input
WITH input_wrapper AS (SELECT trimRight(raw_blob,'\n') AS input FROM aoc.input5),

-- Split input into two sections
input_sections AS (
    SELECT
        splitByString('\n\n', (SELECT input FROM input_wrapper)::String)[1] AS ranges_section,
        splitByString('\n\n', (SELECT input FROM input_wrapper)::String)[2] AS ids_section
),

-- Parse ranges from first section (format: "min-max" per line)
parsed_ranges AS (
    SELECT arrayMap(
        x -> (
            toUInt64(splitByChar('-', x)[1]),
            toUInt64(splitByChar('-', x)[2]) + 1 -- Make max half-open
        ),
        splitByChar('\n', ranges_section)
    ) AS ranges
    FROM input_sections
),

-- Parse IDs from second section (one ID per line)
parsed_ids AS (
    SELECT arrayMap(
        x -> toUInt64(x),
        splitByChar('\n', ids_section)
    ) AS ids
    FROM input_sections
),

-- Explode ranges into individual rows for Part 2 interval calculation
exploded_ranges AS (
    SELECT arrayJoin(ranges) AS range_tuple
    FROM parsed_ranges
),

-- Part 1: Count how many IDs fall within any range
part1_solution AS (
    SELECT
        length(
            arrayFilter(
                id -> arrayExists(
                    range -> id BETWEEN range.1 AND range.2,
                    ranges
                ),
                ids
            )
        ) AS solution
    FROM parsed_ranges, parsed_ids
),

-- Part 2: Calculate total interval length (union of all ranges)
part2_solution AS (
    SELECT
        intervalLengthSum(range_tuple.1, range_tuple.2) AS solution
    FROM exploded_ranges
)

-- Combine results from both parts
SELECT
    'Part 1' AS part,
    solution -- Should be 707 with my input
FROM part1_solution

UNION ALL

SELECT
    'Part 2' AS part,
    solution -- Should be 361615643045059 with my input
FROM part2_solution;
```

[查看完整题目描述](https://adventofcode.com/2025/day/5)

---

## Day 6：垃圾压缩机

**谜题**：你找到一张数学练习纸，题目按列排布。

- **Part 1** 把输入理解为用空格分隔的若干列数字，按每列底部的运算符求和或求积。
- **Part 2** 揭示输入其实是「从右向左」按列写的，一个数的各位数字在列中纵向堆叠。你必须重新解析网格、重建数字、按空列分组，再施加运算符。

**我们怎么用 ClickHouse SQL 解**：这道题全是解析和数组操作。我们把输入文本当成一个二维字符矩阵。要从「按行组织的文本」切换到「按列的数学题」，我们实际上做了一次矩阵转置：把文本行转成字符数组，再「旋转」过来按列处理，最后用数组函数重建数字并施加运算。

**实现细节**：

1. [`splitByWhitespace`](https://clickhouse.com/docs/sql-reference/functions/splitting-merging-functions#splitByWhitespace)：Part 1 用这个函数解析「横向」表示。它自动处理列之间不等的空格，换成朴素的字符串切分会翻车。

2. [`arrayProduct`](https://clickhouse.com/docs/sql-reference/functions/array-functions#arrayProduct)：ClickHouse 没有标准的 `product()` 聚合函数，于是我们把每列映射成整数数组，用 `arrayProduct` 求乘积。

```sql
toInt64(arrayProduct(
    arrayMap(x -> toInt64(x), arraySlice(column, 1, length(column) - 1))
))
```

3. [`arraySplit`](https://clickhouse.com/docs/sql-reference/functions/array-functions#arraySplit)：Part 2 抽出原始数字之后，需要把它们分组成合法表达式。用 `arraySplit` 在遇到运算符列时把大数组切开，正好把一道道数学题分开。

**完整解法**：

```sql
-- Define puzzle input
WITH input_wrapper AS (SELECT trimRight(raw_blob,'\n') AS input FROM aoc.input6),

-- Part 1: Parse input into columns and apply operations
part1_parsed_rows AS (
    SELECT arrayMap(
        x -> splitByWhitespace(x),
        splitByChar('\n', (SELECT input FROM input_wrapper)::String)
    ) AS rows
),

part1_columns AS (
    SELECT arrayMap(
        column_index -> arrayMap(
            row -> row[column_index],
            rows
        ),
        range(1, length(rows[1]) + 1)
    ) AS columns
    FROM part1_parsed_rows
),

part1_solution AS (
    SELECT arraySum(
        arrayMap(
            column -> if(
                -- Check if last element is multiplication operator
                arrayLast(x -> 1, column) = '*',

                -- Multiply all numbers in column
                toInt64(arrayProduct(
                    arrayMap(
                        x -> toInt64(x),
                        arraySlice(column, 1, length(column) - 1)
                    )
                )),

                -- Otherwise, add all numbers in column
                toInt64(arraySum(
                    arrayMap(
                        x -> toInt64(x),
                        arraySlice(column, 1, length(column) - 1)
                    )
                ))
            ),
            columns
        )
    ) AS solution
    FROM part1_columns
),

-- Part 2: Parse with character-level precision to handle multi-digit numbers
part2_parsed_chars AS (
    SELECT arrayMap(
        x -> ngrams(x, 1),
        splitByChar('\n', (SELECT input FROM input_wrapper)::String)
    ) AS char_rows
),

part2_columns_raw AS (
    SELECT arrayMap(
        column_index -> arrayMap(
            row -> row[column_index],
            char_rows
        ),
        range(1, length(char_rows[1]) + 1)
    ) AS columns
    FROM part2_parsed_chars
),

part2_columns_filtered AS (
    SELECT arrayFilter(
        x -> NOT arrayAll(y -> y = ' ', x),
        columns
    ) AS non_empty_columns
    FROM part2_columns_raw
),

part2_numbers_extracted AS (
    SELECT arrayMap(
        column -> replaceAll(
            arrayStringConcat(
                arraySlice(column, 1, length(column) - 1)
            ),
            ' ',
            ''
        ),
        non_empty_columns
    ) AS number_strings
    FROM part2_columns_filtered
),

part2_numbers_grouped AS (
    SELECT
        number_strings,
        non_empty_columns,

        -- Split numbers by operator positions
        arraySplit(
            (number_str, has_operator) -> has_operator,
            number_strings,
            arrayMap(
                column -> hasAny(column, ['+', '*']),
                non_empty_columns
            )
        ) AS number_groups
    FROM part2_numbers_extracted, part2_columns_filtered
),

part2_operations AS (
    SELECT arrayZip(
        -- Extract operators from columns
        arrayFilter(
            x -> has(['+', '*'], x),
            arrayFlatten(non_empty_columns)
        ),
        -- Pair with corresponding number groups
        number_groups
    ) AS operations_with_numbers
    FROM part2_numbers_grouped
),

part2_solution AS (
    SELECT arraySum(
        arrayMap(
            operation -> if(
                -- Check operator type
                operation.1 = '*',

                -- Multiply all numbers in group
                toInt64(arrayProduct(
                    arrayMap(
                        x -> toInt64(x),
                        operation.2
                    )
                )),

                -- Otherwise, add all numbers in group
                toInt64(arraySum(
                    arrayMap(
                        x -> toInt64(x),
                        operation.2
                    )
                ))
            ),
            operations_with_numbers
        )
    ) AS solution
    FROM part2_operations
)

-- Combine results from both parts
SELECT
    'Part 1' AS part,
    solution -- 5782351442566 with my input
FROM part1_solution

UNION ALL

SELECT
    'Part 2' AS part,
    solution -- 10194584711842 with my input
FROM part2_solution;
```

[查看完整题目描述](https://adventofcode.com/2025/day/6)

---

## Day 7：传送实验室

**谜题**：你在分析网格中的一束快子流。

- **Part 1** 模拟光束向下运动。撞到分裂器 `^` 时，光束一分为二（左、右）。统计总分裂次数。
- **Part 2** 加入「量子多世界」的转折：分裂的不是光束，而是宇宙。你要算出网格底部一共有多少条活跃「时间线」（路径）。

**我们怎么用 ClickHouse SQL 解**：逐条模拟路径会导致指数爆炸。于是我们把它当成波前传播来处理（类似计算帕斯卡三角）。用 `arrayFold` 逐行处理网格：每一行维护一张「每个列位置上的活跃世界数」映射表，再根据分裂器算出这些计数如何流入下一行。

**实现细节**：

1. [`arrayFold`](https://clickhouse.com/docs/sql-reference/functions/array-functions#arrayFold)：用 `arrayFold` 实现逐行推进的状态机。我们携带一个复杂状态对象——`(left_boundary, right_boundary, worlds_map, part1_counter)`——针对网格的每一行更新它。

2. [`sumMap`](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/summap)：为了处理光束合并（例如左支与右支在同一点相遇），我们用 `sumMap`。它能把世界映射表中相同 key 的值聚合起来，轻松合并汇聚到同一坐标的「时间线」计数。

```sql
arrayReduce('sumMap', arrayMap(position -> map(...), ...))
```

**完整解法**：

```sql
-- Define puzzle input
WITH input_wrapper AS (SELECT raw_blob AS input FROM aoc.input7),

-- Parse input into character grid
parsed_grid AS (
    SELECT arrayMap(
        x -> ngrams(x, 1),
        splitByChar('\n', (SELECT input FROM input_wrapper)::String)
    ) AS rows
),

-- Find starting position in first row
initial_state AS (
    SELECT
        arrayFirstIndex(x -> x = 'S', rows[1])::UInt8 AS start_position,
        map(
            arrayFirstIndex(x -> x = 'S', rows[1])::UInt8,
            1::UInt64
        )::Map(UInt8, UInt64) AS initial_worlds
    FROM parsed_grid
),

-- Filter to only rows with '^' markers (active rows)
active_rows AS (
    SELECT arrayFilter(
        x -> has(x, '^'),
        rows
    ) AS filtered_rows
    FROM parsed_grid
),

-- Main iteration: propagate world counts through rows
world_propagation AS (
    SELECT
        start_position,
        initial_worlds,
        filtered_rows,

        -- Fold through each row, updating state
        arrayFold(
            (accumulator, current_row) -> (
                -- Update left boundary (shrink inward)
                (accumulator.1 - 1)::UInt8,

                -- Update right boundary (shrink inward)
                (accumulator.2 + 1)::UInt8,

                -- Update world map: propagate counts based on '^' positions
                mapSort(
                    (key, value) -> key,
                    mapUpdate(
                        accumulator.3,
                        arrayReduce(
                            'sumMap',
                            arrayMap(
                                position -> if(
                                    -- Check if position has '^' and exists in current worlds
                                    current_row[position] = '^'
                                    AND mapContains(accumulator.3, position),

                                    -- Propagate world count to adjacent positions
                                    map(
                                        -- Left neighbor gets count (unless blocked by another '^')
                                        (position - 1)::UInt8,
                                        (
                                            accumulator.3[position] + if(
                                                current_row[greatest(0, position - 2)] = '^',
                                                0,
                                                accumulator.3[position - 1]
                                            )
                                        )::UInt64,

                                        -- Current position resets to 0
                                        (position)::UInt8,
                                        0::UInt64,

                                        -- Right neighbor gets count
                                        (position + 1)::UInt8,
                                        (accumulator.3[position + 1] + accumulator.3[position])::UInt64
                                    ),

                                    -- No propagation if conditions not met
                                    map()::Map(UInt8, UInt64)
                                ),
                                -- Only process positions within current boundaries
                                arraySlice(
                                    arrayEnumerate(current_row),
                                    accumulator.1,
                                    (accumulator.2 - accumulator.1) + 1
                                )
                            )
                        )
                    )
                ),

                -- Part 1 counter: count '^' positions with non-zero worlds
                accumulator.4 + arrayCount(
                    position ->
                        current_row[position] = '^'
                        AND mapContains(accumulator.3, position)
                        AND accumulator.3[position] > 0,
                    arraySlice(
                        arrayEnumerate(current_row),
                        accumulator.1,
                        (accumulator.2 - accumulator.1) + 1
                    )
                )
            ),
            filtered_rows,

            -- Initial accumulator state:
            -- (left_boundary, right_boundary, worlds_map, part1_counter)
            (
                start_position,
                start_position,
                initial_worlds,
                0::UInt64
            )
        ) AS final_state
    FROM initial_state, active_rows
),

-- Part 1: Count of '^' positions encountered with non-zero worlds
part1_solution AS (
    SELECT final_state.4 AS solution
    FROM world_propagation
),

-- Part 2: Sum of all world counts across all positions
part2_solution AS (
    SELECT arraySum(mapValues(final_state.3)) AS solution
    FROM world_propagation
)

-- Combine results from both parts
SELECT
    'Part 1' AS part,
    solution -- 1633 with my input
FROM part1_solution

UNION ALL

SELECT
    'Part 2' AS part,
    solution -- 34339203133559 with my input
FROM part2_solution;
```

[查看完整题目描述](https://adventofcode.com/2025/day/7)

---

## Day 8：游乐场

**谜题**：精灵们在连接三维电气接线盒。

- **Part 1** 要求连接最近的 1000 对点，并分析由此形成的电路规模（连通分量）。
- **Part 2** 要求持续连接最近的点，直到**所有**盒子构成一个巨型电路（最小生成树问题）。

**我们怎么用 ClickHouse SQL 解**：这是图论问题，需要并查集（union-find）思路。我们生成点之间所有可能的边并按距离排序，然后用 `arrayFold` 遍历这些边：每当一条边桥接了原本分离的两个组，就把它们合并成一个连通分量。

**实现细节**：

1. [`L2Distance`](https://clickhouse.com/docs/sql-reference/functions/distance-functions#L2Distance)：用 ClickHouse 原生的 `L2Distance` 高效计算三维坐标 `[x, y, z]` 之间的欧氏距离，从而能按长度给候选连接排序。

2. [`runningAccumulate`](https://clickhouse.com/docs/sql-reference/functions/other-functions#runningAccumulate)：Part 2 需要知道何时已经见到足够多的唯一点、足以构成单一电路。与其对每一行做慢速的 `DISTINCT` 计数，我们用 `uniqCombinedState` 生成紧凑的唯一点草图，再用 `runningAccumulate` 逐行合并这些草图，得到高效的运行计数。

```sql
runningAccumulate(points_state) AS unique_points_seen
```

**完整解法**：

```sql
-- Define puzzle input
WITH input_wrapper AS (SELECT raw_blob AS input FROM aoc.input8),

-- Parse 3D coordinate points
parsed_points AS (
    SELECT (x, y, z) AS point
    FROM format('CSV', 'x UInt32, y UInt32, z UInt32', (SELECT input FROM input_wrapper)::String)
),

-- Generate all point pairs with L2 distances, sorted by distance
point_pairs_by_distance AS (
    SELECT
        t1.point AS point1,
        t2.point AS point2,
        L2Distance(
            [point1.1, point1.2, point1.3],
            [point2.1, point2.2, point2.3]
        ) AS distance
    FROM parsed_points AS t1
    CROSS JOIN parsed_points AS t2
    WHERE point1 < point2
    ORDER BY distance ASC
),

-- Take the 1000 closest pairs
closest_pairs AS (
    SELECT groupArray([point1, point2]) AS pairs
    FROM (
        SELECT point1, point2
        FROM point_pairs_by_distance
        ORDER BY distance ASC
        LIMIT 1000
    )
),

-- Part 1: Build connected components from closest pairs
connected_components AS (
    SELECT
        pairs,

        -- Fold through pairs to merge into connected components
        arrayFold(
            (accumulator, pair) -> if(
                -- Check if any existing components contain points from current pair
                length(
                    arrayFilter(
                        component -> hasAny(component, pair),
                        accumulator
                    )
                ) > 0,

                -- Merge matching components with current pair
                arrayConcat(
                    -- Keep non-matching components unchanged
                    arrayFilter(
                        component -> NOT hasAny(component, pair),
                        accumulator
                    ),
                    -- Add merged component
                    [
                        arrayDistinct(
                            arrayFlatten(
                                arrayConcat(
                                    arrayFilter(
                                        component -> hasAny(component, pair),
                                        accumulator
                                    ),
                                    [pair]
                                )
                            )
                        )
                    ]
                ),

                -- No matches found, add pair as new component
                arrayConcat(accumulator, [pair])
            ),
            pairs,
            []::Array(Array(Tuple(UInt32, UInt32, UInt32)))
        ) AS components
    FROM closest_pairs
),

component_analysis AS (
    SELECT
        components,
        arrayMap(x -> length(x), components) AS component_sizes
    FROM connected_components
),

part1_solution AS (
    SELECT arrayProduct(
        arraySlice(
            arrayReverseSort(component_sizes),
            1,
            3
        )
    ) AS solution
    FROM component_analysis
),

-- Part 2: Find first pair where 1000 unique points have been seen
point_pair_states AS (
    SELECT
        point1,
        point2,
        distance,
        arrayReduce('uniqCombinedState', [point1, point2]) AS points_state
    FROM point_pairs_by_distance
),

part2_solution AS (
    SELECT
        point1,
        point2,
        distance,
        runningAccumulate(points_state) AS unique_points_seen,
        point1.1 * point2.1 AS solution
    FROM point_pair_states
    WHERE unique_points_seen >= 1000
    ORDER BY distance ASC
    LIMIT 1
)

-- Combine results from both parts
SELECT
    'Part 1' AS part,
    solution::UInt64 AS solution -- 135169 with my input
FROM part1_solution

UNION ALL

SELECT
    'Part 2' AS part,
    solution::UInt64 AS solution -- 302133440 with my input
FROM part2_solution

SETTINGS allow_deprecated_error_prone_window_functions = 1;
```

[查看完整题目描述](https://adventofcode.com/2025/day/8)

---

## Day 9：电影院

**谜题**：电影院地板是一个网格，其中一些地砖是红色的。

- **Part 1** 求以两块红砖为对角能构成的最大面积矩形。
- **Part 2** 增加约束：矩形必须完全落在所有红/绿地砖围成的环路内部。

**我们怎么用 ClickHouse SQL 解**：我们没有做网格搜索，而是当成几何问题。为候选矩形和边界环路分别构造多边形，把包围盒转成「环」（ring），再用 ClickHouse 原生的几何函数算面积、做包含判断。

**实现细节**：

1. [`polygonAreaCartesian`](https://clickhouse.com/docs/sql-reference/functions/geo/polygons#polygonareacartesian)：我们不去手算宽高，而是为矩形构造多边形对象，直接用 `polygonAreaCartesian` 算出面积。

2. [`polygonsWithinCartesian`](https://clickhouse.com/docs/sql-reference/functions/geo/polygons#polygonswithincartesian)：判断矩形是否落在环路内时用这个包含函数。这里用了一个小技巧：几何函数对「正好落在边上」的点处理起来很棘手，所以我们构造了一个略微**内缩**的候选矩形（缩小 0.01 个单位），确保包含检查严格验证矩形落在边界多边形**内部**，不受边对齐误差干扰。

```sql
-- Create slightly inset test bounds (0.01 units inside)
(least(x1, x2) + 0.01, least(y1, y2) + 0.01) AS bottom_left, ...
polygonsWithinCartesian(test_bounds, all_points_ring)
```

**完整解法**：

```sql
-- Define puzzle input
WITH input_wrapper AS (SELECT raw_blob AS input FROM aoc.input9),

-- Parse 2D coordinate points
parsed_points AS (
    SELECT *
    FROM format('CSV', 'x Float64, y Float64', (SELECT input FROM input_wrapper)::String)
),

-- Generate all unique pairs of points
point_pairs AS (
    SELECT
        c1.x AS x1,
        c1.y AS y1,
        c2.x AS x2,
        c2.y AS y2
    FROM parsed_points AS c1
    CROSS JOIN parsed_points AS c2
    WHERE (c1.x, c1.y) < (c2.x, c2.y)
),

-- Create bounding box polygons for each pair
bounding_boxes AS (
    SELECT
        x1,
        y1,
        x2,
        y2,

        -- Exact bounding box (corners at point coordinates)
        [
            (least(x1, x2), least(y1, y2)),        -- bottom-left
            (least(x1, x2), greatest(y1, y2)),     -- top-left
            (greatest(x1, x2), greatest(y1, y2)),  -- top-right
            (greatest(x1, x2), least(y1, y2)),     -- bottom-right
            (least(x1, x2), least(y1, y2))         -- close the ring
        ]::Ring AS exact_bounds,

        -- Expanded bounding box (extends 0.5 units beyond points)
        [
            (least(x1, x2) - 0.5, least(y1, y2) - 0.5),        -- bottom-left
            (least(x1, x2) - 0.5, greatest(y1, y2) + 0.5),     -- top-left
            (greatest(x1, x2) + 0.5, greatest(y1, y2) + 0.5),  -- top-right
            (greatest(x1, x2) + 0.5, least(y1, y2) - 0.5),     -- bottom-right
            (least(x1, x2) - 0.5, least(y1, y2) - 0.5)         -- close the ring
        ]::Ring AS expanded_bounds
    FROM point_pairs
),

-- Create polygon containing all points (for Part 2 containment test)
all_points_array AS (
    SELECT groupArray((x, y)) AS points_array
    FROM parsed_points
),

all_points_polygon AS (
    SELECT arrayPushBack(points_array, points_array[1])::Ring AS ring
    FROM all_points_array
),

-- Part 1: Find largest bounding box by area
part1_candidates AS (
    SELECT
        x1,
        y1,
        x2,
        y2,
        exact_bounds,
        expanded_bounds,
        polygonAreaCartesian(expanded_bounds) AS area
    FROM bounding_boxes
    ORDER BY area DESC
    LIMIT 1
),

part1_solution AS (
    SELECT area AS solution
    FROM part1_candidates
),

-- Part 2: Find largest bounding box that contains all points
part2_candidates AS (
    SELECT
        bb.x1,
        bb.y1,
        bb.x2,
        bb.y2,

        -- Create slightly inset test bounds (0.01 units inside)
        (least(x1, x2) + 0.01, least(y1, y2) + 0.01) AS bottom_left,
        (least(x1, x2) + 0.01, greatest(y1, y2) - 0.01) AS top_left,
        (greatest(x1, x2) - 0.01, greatest(y1, y2) - 0.01) AS top_right,
        (greatest(x1, x2) - 0.01, least(y1, y2) + 0.01) AS bottom_right,

        -- Create test bounds polygon
        [
            bottom_left,
            top_left,
            top_right,
            bottom_right,
            bottom_left
        ]::Ring AS test_bounds,

        -- Check if all points are within test bounds
        polygonsWithinCartesian(test_bounds, app.ring) AS all_points_contained,

        polygonAreaCartesian(bb.expanded_bounds) AS area
    FROM bounding_boxes AS bb
    CROSS JOIN all_points_polygon AS app
    WHERE all_points_contained != 0
    ORDER BY area DESC
    LIMIT 1
),

part2_solution AS (
    SELECT area AS solution
    FROM part2_candidates
)

-- Combine results from both parts
SELECT
    'Part 1' AS part,
    solution AS area -- 4739623064 with my input
FROM part1_solution

UNION ALL

SELECT
    'Part 2' AS part,
    solution AS area -- 1654141440 with my input
FROM part2_solution;
```

[查看完整题目描述](https://adventofcode.com/2025/day/9)

---

## Day 10：工厂

**谜题**：你要通过按按钮来配置工厂机器。

- **Part 1** 涉及切换灯的状态（XOR 逻辑）以匹配某个图案。
- **Part 2** 涉及递增「joltage」计数器，用最少的按键次数把计数推到很大的目标整数。

**我们怎么用 ClickHouse SQL 解**：Part 1 搜索空间够小，可以暴力枚举：生成所有按钮组合，用位掩码检查。Part 2 需要更聪明的办法，我们在 SQL 里实现了一个自定义的递归折半算法：反复减去按钮效果、把剩余目标值「减半」，一步步把大目标数降到零。

**实现细节**：

1. [`bitTest`](https://clickhouse.com/docs/sql-reference/functions/bit-functions#bitTest) 与 [`bitCount`](https://clickhouse.com/docs/sql-reference/functions/bit-functions#bitCount)：我们把按钮组合当成二进制整数。`bitTest` 检查某个组合里是否按了某个按钮，`bitCount` 给出总按键数（即代价）。

2. [`ARRAY JOIN`](https://clickhouse.com/docs/en/sql-reference/statements/select/array-join)：为 Part 1 生成搜索空间时，我们造了一个整数区间（0 到 2^N），用 `ARRAY JOIN` 炸成行。这样按键序列的每一种排列都有一行。

```sql
ARRAY JOIN range(0, toUInt32(pow(2, num_buttons)))
```

**完整解法**：

```sql
WITH RECURSIVE
-- Define puzzle input
    input_wrapper AS (SELECT raw_blob AS input FROM aoc.input10),

-- Parse raw input into structured format
raw_split AS (
    SELECT
        row_number() OVER () AS puzzle_id,
        splitByChar(' ', raw) AS components
    FROM format('TSVRaw', 'raw String', (SELECT input FROM input_wrapper)::String)
),

parsed_puzzles AS (
    SELECT
        puzzle_id,

        -- Parse diagram: '#' becomes 1, '.' becomes 0
        arrayMap(
            x -> if(x = '#', 1, 0),
            ngrams(replaceRegexpAll(components[1], '[\\[\\]]', ''), 1)
        ) AS target_diagram,

        -- Parse buttons: each button affects specific positions
        arrayMap(
            button_str -> arrayMap(
                pos_str -> (toUInt16(pos_str) + 1),
                splitByChar(',', replaceRegexpAll(button_str, '[\\(\\)]', ''))
            ),
            arraySlice(components, 2, length(components) - 2)
        ) AS button_effects,

        -- Parse joltages: target values for Part 2
        arrayMap(
            x -> toUInt32(x),
            splitByChar(',', replaceRegexpAll(components[-1], '[\\{\\}]', ''))
        ) AS target_joltages
    FROM raw_split
),

puzzle_metadata AS (
    SELECT
        puzzle_id,
        target_diagram,
        button_effects,
        target_joltages,
        length(button_effects) AS num_buttons,
        length(target_joltages) AS num_positions
    FROM parsed_puzzles
),

-- PART 1: Brute force - enumerate all button combinations
part1_button_combinations AS (
    SELECT
        p.puzzle_id,
        p.target_diagram,
        p.button_effects,
        p.num_buttons,
        p.num_positions,
        combination_id,
        toUInt32(bitCount(combination_id)) AS button_presses,

        -- Calculate resulting diagram from this combination
        arrayMap(
            position -> toUInt8(
                modulo(
                    arrayReduce(
                        'sum',
                        arrayMap(
                            button_index -> if(
                                bitTest(combination_id, button_index)
                                AND has(button_effects[button_index + 1], position),
                                1,
                                0
                            ),
                            range(0, num_buttons)
                        )
                    ),
                    2
                )
            ),
            range(1, num_positions + 1)
        ) AS resulting_diagram
    FROM puzzle_metadata p
    ARRAY JOIN range(0, toUInt32(pow(2, num_buttons))) AS combination_id
),

part1_minimum_solutions AS (
    SELECT
        puzzle_id,
        min(button_presses) AS minimum_presses
    FROM part1_button_combinations
    WHERE target_diagram = resulting_diagram
    GROUP BY puzzle_id
),

-- PART 2: Pre-compute button combination patterns for recursive algorithm
button_combination_patterns AS (
    SELECT
        p.puzzle_id,
        p.button_effects,
        p.num_buttons,
        p.num_positions,
        combination_id,
        toUInt32(bitCount(combination_id)) AS pattern_cost,

        -- Pattern: numeric effect on each position
        arrayMap(
            position -> toUInt32(
                arrayReduce(
                    'sum',
                    arrayMap(
                        button_index -> if(
                            bitTest(combination_id, button_index)
                            AND has(button_effects[button_index + 1], position),
                            1,
                            0
                        ),
                        range(0, num_buttons)
                    )
                )
            ),
            range(1, num_positions + 1)
        ) AS effect_pattern,

        -- Parity pattern: XOR constraint (mod 2)
        arrayMap(
            position -> toUInt8(
                modulo(
                    arrayReduce(
                        'sum',
                        arrayMap(
                            button_index -> if(
                                bitTest(combination_id, button_index)
                                AND has(button_effects[button_index + 1], position),
                                1,
                                0
                            ),
                            range(0, num_buttons)
                        )
                    ),
                    2
                )
            ),
            range(1, num_positions + 1)
        ) AS parity_pattern
    FROM puzzle_metadata p
    ARRAY JOIN range(0, toUInt32(pow(2, num_buttons))) AS combination_id
),

-- Group patterns by parity for efficient lookup
patterns_grouped_by_parity AS (
    SELECT
        puzzle_id,
        button_effects,
        num_buttons,
        num_positions,
        parity_pattern,
        groupArray(tuple(effect_pattern, pattern_cost)) AS available_patterns
    FROM button_combination_patterns
    GROUP BY puzzle_id, button_effects, num_buttons, num_positions, parity_pattern
),

-- Recursive halving algorithm: iteratively reduce joltages to zero
recursive_halving_solver AS (
    -- Base case: start with target joltages
    SELECT
        puzzle_id,
        button_effects,
        num_buttons,
        num_positions,
        target_joltages AS current_goal,
        toUInt64(0) AS accumulated_cost,
        0 AS recursion_depth
    FROM puzzle_metadata

    UNION ALL

    -- Recursive case: apply pattern, subtract, halve, and continue
    SELECT
        puzzle_id,
        button_effects,
        num_buttons,
        num_positions,
        current_goal,
        min(accumulated_cost) AS accumulated_cost,
        min(recursion_depth) AS recursion_depth
    FROM (
        SELECT
            solver.puzzle_id,
            solver.button_effects,
            solver.num_buttons,
            solver.num_positions,

            -- New goal: (current - pattern) / 2
            arrayMap(
                i -> intDiv(
                    solver.current_goal[i] - pattern_tuple.1[i],
                    2
                ),
                range(1, solver.num_positions + 1)
            ) AS current_goal,

            -- Accumulate cost: pattern_cost * 2^depth
            solver.accumulated_cost +
                toUInt64(pattern_tuple.2) * toUInt64(pow(2, solver.recursion_depth)) AS accumulated_cost,

            solver.recursion_depth + 1 AS recursion_depth
        FROM recursive_halving_solver solver
        INNER JOIN patterns_grouped_by_parity patterns
            ON patterns.puzzle_id = solver.puzzle_id
            AND patterns.parity_pattern = arrayMap(
                x -> if(x % 2 = 0, toUInt8(0), toUInt8(1)),
                solver.current_goal
            )
        ARRAY JOIN patterns.available_patterns AS pattern_tuple
        WHERE
            solver.recursion_depth < 100
            AND NOT arrayAll(x -> x = 0, solver.current_goal)
            -- Ensure pattern doesn't overshoot (feasibility constraint)
            AND arrayAll(
                i -> pattern_tuple.1[i] <= solver.current_goal[i],
                range(1, solver.num_positions + 1)
            )
    )
    GROUP BY puzzle_id, button_effects, num_buttons, num_positions, current_goal
),

part2_minimum_solutions AS (
    SELECT
        puzzle_id,
        min(accumulated_cost) AS minimum_cost
    FROM recursive_halving_solver
    WHERE arrayAll(x -> x = 0, current_goal)
    GROUP BY puzzle_id
),

-- Aggregate final solutions
combined_solutions AS (
    SELECT 'Part 1' AS part, sum(minimum_presses) AS solution -- 527 with my input
    FROM part1_minimum_solutions

    UNION ALL

    SELECT 'Part 2' AS part, sum(minimum_cost) AS solution -- 19810 with my input
    FROM part2_minimum_solutions
)

-- Combine results from both parts
SELECT * FROM combined_solutions settings use_query_cache=true, query_cache_share_between_users = 1, query_cache_nondeterministic_function_handling = 'save', query_cache_ttl = 80000000, result_overflow_mode = 'throw', read_overflow_mode = 'throw';
```

[查看完整题目描述](https://adventofcode.com/2025/day/10)

---

## Day 11：反应堆

**谜题**：你在调试一张反应堆控制图。

- **Part 1** 要求统计从 `you` 到 `out` 的所有不同路径。
- **Part 2** 要求统计从 `svr` 到 `out`、且必须同时经过 `dac` 和 `fft` 这两个中间节点的路径数。

**我们怎么用 ClickHouse SQL 解**：用递归 CTE 遍历图。为处理 Part 2 的约束，我们在递归状态里携带「已访问标记」：遍历过程中一旦命中检查点节点就置位，最后只需过滤两个标记都为真的路径。

**实现细节**：

1. [`cityHash64`](https://clickhouse.com/docs/sql-reference/functions/hash-functions#cityHash64)：在大规模递归连接里比较字符串很慢。我们用 `cityHash64` 把节点名（如 `svr`、`dac`）转成确定的 64 位整数，让连接操作明显更快、内存占用更低。

```sql
cityHash64('svr') AS svr_node
```

2. **状态跟踪**：我们在递归表上增加了布尔列来跟踪状态，这样「必须经过 X 和 Y」的约束一次遍历就能解出，不需要复杂的后处理。

```sql
paths.visited_dac OR (edges.to_node = kn.dac_node) AS visited_dac
```

**完整解法**：

```sql
WITH RECURSIVE
-- Define puzzle input
input_wrapper AS (SELECT raw_blob AS input FROM aoc.input11),

-- Define key node identifiers
key_nodes AS (
    SELECT
        cityHash64('svr') AS svr_node,
        cityHash64('you') AS you_node,
        cityHash64('dac') AS dac_node,
        cityHash64('fft') AS fft_node,
        cityHash64('out') AS out_node
),

-- Parse input connections
raw_connections AS (
    SELECT splitByString(': ', raw) AS parsed_parts
    FROM format('TSV', 'raw String', (SELECT input FROM input_wrapper)::String)
),

parsed_connections AS (
    SELECT
        parsed_parts[1] AS input_node,
        splitByWhitespace(parsed_parts[2]) AS output_nodes
    FROM raw_connections
),

-- Create graph edges with hashed node IDs
graph_edges AS (
    SELECT
        cityHash64(input_node) AS from_node,
        cityHash64(arrayJoin(output_nodes)) AS to_node
    FROM parsed_connections
),

-- Part 2: Count paths from 'svr' to 'out' that visit both 'dac' and 'fft'
paths_from_svr AS (
    -- Base case: start at 'svr' node
    SELECT
        0 AS generation,
        svr_node AS current_node,
        0::UInt8 AS visited_dac,
        0::UInt8 AS visited_fft,
        1::UInt64 AS paths_count
    FROM key_nodes

    UNION ALL

    -- Recursive case: traverse edges and track checkpoint visits
    SELECT
        generation,
        current_node,
        visited_dac,
        visited_fft,
        sum(paths_count) AS paths_count
    FROM (
        SELECT
            paths.generation + 1 AS generation,
            edges.to_node AS current_node,
            paths.visited_dac OR (edges.to_node = kn.dac_node) AS visited_dac,
            paths.visited_fft OR (edges.to_node = kn.fft_node) AS visited_fft,
            paths.paths_count AS paths_count
        FROM paths_from_svr paths
        JOIN graph_edges edges ON edges.from_node = paths.current_node
        CROSS JOIN key_nodes kn
        WHERE
            edges.to_node != kn.out_node
            AND paths.generation < 628
    )
    GROUP BY generation, current_node, visited_dac, visited_fft
),

-- Part 1: Count all paths from 'you' to 'out'
paths_from_you AS (
    -- Base case: start at 'you' node
    SELECT
        0 AS generation,
        you_node AS current_node,
        1::UInt64 AS paths_count
    FROM key_nodes

    UNION ALL

    -- Recursive case: traverse edges
    SELECT
        generation,
        current_node,
        sum(paths_count) AS paths_count
    FROM (
        SELECT
            paths.generation + 1 AS generation,
            edges.to_node AS current_node,
            paths.paths_count AS paths_count
        FROM paths_from_you paths
        JOIN graph_edges edges ON edges.from_node = paths.current_node
        CROSS JOIN key_nodes kn
        WHERE
            edges.to_node != kn.out_node
            AND paths.generation < 628
    )
    GROUP BY generation, current_node
),

-- Part 1 solution: paths from 'you' to 'out'
part1_solution AS (
    SELECT sum(paths.paths_count) AS solution
    FROM paths_from_you paths
    JOIN graph_edges edges ON edges.from_node = paths.current_node
    CROSS JOIN key_nodes kn
    WHERE edges.to_node = kn.out_node
),

-- Part 2 solution: paths from 'svr' to 'out' visiting both checkpoints
part2_solution AS (
    SELECT sum(paths.paths_count) AS solution
    FROM paths_from_svr paths
    JOIN graph_edges edges ON edges.from_node = paths.current_node
    CROSS JOIN key_nodes kn
    WHERE
        edges.to_node = kn.out_node
        AND paths.visited_dac = 1
        AND paths.visited_fft = 1
),

solutions_combined as (
SELECT
    'Part 1' AS part,
    (SELECT solution FROM part1_solution) AS solution -- 724 with my input

UNION ALL

SELECT
    'Part 2' AS part,
    (SELECT solution FROM part2_solution) AS solution -- 473930047491888 with my input
)

SELECT * FROM solutions_combined;
```

[查看完整题目描述](https://adventofcode.com/2025/day/11)

---

## Day 12：圣诞树农场

**谜题**：精灵们要把形状不规则的礼物（用 `#` 网格定义）装进矩形区域。看起来是个复杂的二维装箱问题，但题目输入允许一个启发式捷径：只要检查礼物的**总面积**是否小于等于区域的**总面积**就够了。

**我们怎么用 ClickHouse SQL 解**：既然用体积检查就能解，我们的重点放在了解析上。把 ASCII 字符画形状转成二进制的网格（由 1 和 0 组成的数组），算出每个形状的面积（1 的个数）；再把每种礼物要求的数量乘上其面积求和，与区域总面积比较。

**实现细节**：

1. [`replaceRegexpAll`](https://clickhouse.com/docs/sql-reference/functions/string-replace-functions#replaceRegexpAll)：用正则替换把可视的 `#` 变成 `1`、`.` 变成 `0`，把「字符画」变成可计算的二进制串，再解析成数组。

2. [`arraySum`](https://clickhouse.com/docs/sql-reference/functions/array-functions#arraySum)：用带 lambda 的 `arraySum` 做「点积」：把每种礼物的体积乘面积再求和，一个表达式搞定。

```sql
arraySum(
    (volume, area) -> volume * area,
    requested_shape_volumes,
    areas_per_shape
)
```

**完整解法**：

```sql
-- Define puzzle input
WITH input_wrapper AS (SELECT trimRight(raw_blob,'\n') AS input FROM aoc.input12),

-- Split input into sections
input_sections AS (
    SELECT arrayMap(
        section -> splitByChar('\n', section),
        splitByString('\n\n', (SELECT input FROM input_wrapper)::String)
    ) AS sections
),

-- Extract regions section (last section)
regions_section AS (
    SELECT sections[-1] AS region_lines
    FROM input_sections
),

-- Extract shape sections (all except last)
shapes_sections AS (
    SELECT arrayJoin(
        arraySlice(sections, 1, length(sections) - 1)
    ) AS shape_lines
    FROM input_sections
),

-- Parse shape data
parsed_shapes AS (
    SELECT
        shape_lines,

        -- Transform shape lines: first line is name, rest is pattern
        arrayMap(
            line_index -> if(
                line_index = 1,
                -- First line: remove ':' from name
                replaceAll(shape_lines[line_index], ':', ''),
                -- Other lines: convert '#' to 1, '.' to 0
                replaceRegexpAll(
                    replaceRegexpAll(shape_lines[line_index], '#', '1'),
                    '\\.',
                    '0'
                )
            ),
            arrayEnumerate(shape_lines)
        ) AS transformed_lines
    FROM shapes_sections
),

-- Convert shape patterns to binary arrays
shape_patterns AS (
    SELECT
        transformed_lines,
        arrayMap(
            line -> arrayMap(
                char -> toUInt8(char),
                ngrams(line, 1)
            ),
            arraySlice(transformed_lines, 2)
        ) AS shape_grid
    FROM parsed_shapes
),

-- Calculate area needed for each shape
shape_areas AS (
    SELECT groupArray(
        arrayCount(
            cell -> cell = 1,
            arrayFlatten(shape_grid)
        )
    ) AS areas_per_shape
    FROM shape_patterns
),

-- Parse region specifications
parsed_regions AS (
    SELECT
        arrayJoin(
            arrayMap(
                line -> splitByString(': ', line),
                region_lines
            )
        ) AS region_parts
    FROM regions_section
),

-- Calculate region dimensions and requested volumes
region_specifications AS (
    SELECT
        region_parts,

        -- Calculate total region area (product of dimensions)
        arrayProduct(
            arrayMap(
                dim -> toUInt32(dim),
                splitByChar('x', region_parts[1])
            )
        ) AS total_region_area,

        -- Extract requested volumes for each shape
        arrayMap(
            vol -> toUInt8(vol),
            splitByChar(' ', region_parts[2])
        ) AS requested_shape_volumes
    FROM parsed_regions
),

-- Check if each region can fit the requested shapes
region_fit_analysis AS (
    SELECT
        total_region_area,
        requested_shape_volumes,
        areas_per_shape,

        -- Calculate total area needed: sum of (volume * area) for each shape
        arraySum(
            (volume, area) -> volume * area,
            requested_shape_volumes,
            areas_per_shape
        ) AS total_area_needed,

        -- Check if shapes fit in region
        total_area_needed <= total_region_area AS shapes_fit
    FROM region_specifications
    CROSS JOIN shape_areas
),

-- Count regions where shapes fit
solution AS (
    SELECT countIf(shapes_fit) AS solution
    FROM region_fit_analysis
)

-- Return final answer
SELECT solution -- 463 with my input
FROM solution
```

[查看完整题目描述](https://adventofcode.com/2025/day/12)

---

## 结语

我们能用纯 ClickHouse SQL 解出全部 12 道题，这本身就说明了查询引擎有多强。能做到这点，是因为 ClickHouse 自带一个庞大的内置函数标准库，填平了 SQL 与通用编程之间的沟壑。整个挑战中，我们用到了十几种 [String 函数](https://clickhouse.com/docs/en/sql-reference/functions/string-functions)以及 [format](https://clickhouse.com/docs/en/sql-reference/table-functions/format) 表函数，把杂乱输入整理成可用数据集；也大量依赖 [Array 函数](https://clickhouse.com/docs/en/sql-reference/functions/array-functions)比如 [`arrayMap`](https://clickhouse.com/docs/sql-reference/functions/array-functions#arrayMap) 和 [`arrayProduct`](https://clickhouse.com/docs/sql-reference/functions/array-functions#arrayProduct)。但真正的功臣是 [`arrayReduce`](https://clickhouse.com/docs/sql-reference/functions/array-functions#arrayReduce) 和 [`arrayFold`](https://clickhouse.com/docs/sql-reference/functions/array-functions#arrayFold)——它们让我们能在迭代中实现复杂的函数式编程逻辑并维护状态。再叠上原生 [递归 CTE](https://clickhouse.com/docs/en/sql-reference/statements/select/with#recursive-cte) 做寻路、[距离函数](https://clickhouse.com/docs/en/sql-reference/functions/distance-functions) 做三维几何、[Polygon 函数](https://clickhouse.com/docs/sql-reference/functions/geo/polygons) 做空间分析、[位运算](https://clickhouse.com/docs/en/sql-reference/functions/bit-functions) 做逻辑门，ClickHouse 就不再像一个数据库，而更像一台高性能向量计算引擎。

受限于自定的约束，这些 SQL 解法在计算效率上可能不如用 Rust 或 Python 这类「真正的」编程语言写的实现，但它们给出了完全相同的结果。这个实验说明：工具对了，SQL 里看似「不可能」的问题，只是 ClickHouse 的又一个有趣数据挑战。完整解法查询集可以在我们的 [ClickHouse/TreeHouse](https://github.com/ClickHouse/TreeHouse) 仓库查看。

> **Note**：Thomas Neumann 在 2024 年用 Umbra DB 完成了全部 Advent of Code 题目，他的作品见[这里](https://github.com/neumannt/aoc24)。

## 总结

- **三条规则的乘数效应**：「纯 SQL + 只吃原始输入 + 单条查询」看似只是自律，实际逼迫作者把每道题都写成数据流——解析、展开、折叠、聚合——而不是状态机。这套约束反而更适合向量化引擎。
- **`arrayFold` 是命令式循环的通用替代品**：携带元组累加器、逐元素更新，就能在一条查询里表达贪心、并查集、波前传播这些原本必须写 `for` 循环的算法；配合 `arrayReduce` 还能在元素之间做归约。
- **递归 CTE 覆盖迭代类题目**：Day 4 的收敛模拟与 Day 11 的路径计数都靠它，代价是必须设一个最大深度（文中分别是 256 和 628）来兜底。
- **别自己造轮子，先翻函数库**：`intervalLengthSum` 一行解决区间并集，`polygonAreaCartesian`/`polygonsWithinCartesian` 处理几何包含，`L2Distance` 处理三维距离——这些专用函数才是「SQL 不可能」论断失效的真正原因。
- **适用边界要清楚**：这套写法适合一次性分析、教学与极端约束下的验证；生产里更该用 UDF 之外的原生能力，或把解析放到上游。作者自己也承认效率不如通用语言实现，只是结果一致。
