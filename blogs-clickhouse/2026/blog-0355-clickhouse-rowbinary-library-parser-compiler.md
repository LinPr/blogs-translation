# @clickhouse/rowbinary：当你的库同时也是一个 parser 编译器

> 原文标题：@clickhouse/rowbinary: when your library is also a parser compiler
> 原文链接：https://clickhouse.com/blog/clickhouse-rowbinary-library-parser-compiler
> 发布日期：2026-07-14
> 原文作者：Peter Leonov

---

## 核心要点

- 新发布的 `@clickhouse/rowbinary` 是 ClickHouse 的 RowBinary、RowBinaryWithNames、RowBinaryWithNamesAndTypes 三种格式的 Node.js 读写库，既能当普通库调用 `parseRowBinary(...)`，也能作为 Agent Skill 交给编码 agent 读。
- 让 agent 读 `SKILL.md` 后，它会为你的查询列类型**生成专用 parser**：比循环调用库函数的版本快 **1.5–3.4 倍**，每个 parser 的生成成本约 **$0.20**。
- 基准（5 万行/schema）：RowBinary 在宽整数财务账本 schema 上比「正确的 JSON 路径」快 **3.3 倍**（Apple M4 Max）与 **2.5 倍**（CI 上的 4 核 AMD EPYC 7763）；IoT schema 在两台机器上都稳定在约 **2.1 倍**。
- 裸 `JSONEachRow` 的差距看起来只有 1.8 倍，但它会把 `UInt128`、`Int128` 以及超过 `Number.MAX_SAFE_INTEGER` 的 `UInt64` **静默舍入成 `float64`**——解码成功、数字错，直到对账才发现。
- 真正驱动这个设计的不是速度而是**静默的数据损坏**：RowBinary 把 UUID 存成两个小端 `UInt64`（各自相对文本形式字节序反转），纯靠记忆写这个解码器时，Sonnet 4.6 在 5 次里有 3 次搞错字节序，产出看似合法的错误 UUID。
- 生成出来的 parser 是**普通源码**，要人提交、评审、测试；skill 本身就是 markdown 加带密集注释的 TypeScript，全在 npm tarball 里，可审计。

## 导读

一个库能不能同时扮演「运行时依赖」和「代码生成器」？这篇文章给了一个具体答案：把编译器拆成 agent 能读的两样东西——带密集注释的读取原语，加一份教 agent 如何拼装的 `SKILL.md`——然后让模型在推理时按你的查询列类型现场拼出一个单态化的 parser。文章用三组基准说明为什么值得（RowBinary 对 JSON 的 2.1–3.3 倍，生成 parser 对通用 reader 的 1.5–3.4 倍），但重心其实在另一件事上：模型凭记忆手写二进制解码器时会产出「解析成功但内容错」的 bug，而在数十亿行的规模上这类 bug 比慢十倍更致命。读完你能拿到的是一套可直接使用的 npm 包、一条 $0.20 的代码生成路径，以及一个可复用的判断标准——什么时候该继续写 codegen 编译器，什么时候该交给 agent。

---

我们发布了 [@clickhouse/rowbinary](https://www.npmjs.com/package/@clickhouse/rowbinary)，这是一个 Node.js 的读取器与写入器，支持 ClickHouse 的 [RowBinary](https://clickhouse.com/docs/interfaces/formats/RowBinary)、RowBinaryWithNames 和 RowBinaryWithNamesAndTypes 三种格式。你可以像用任何其他库一样 import 它，调用它的通用 parser。但它同时也以 Agent Skill 的形式发布：把编码 agent 指向随包附带的 `SKILL.md`，agent 就不再去调用这个库，而是读懂它，然后针对你查询里确切的列类型**写一个专用 parser**。这些生成出来的 parser 比在循环里组合库函数快 **1.5–3.4 倍**，每个的生成成本约 **0.20 美元**，而且避免了模型凭记忆写二进制解码器时那种静默的数据损坏 bug。

## 为什么我们要做这个

RowBinary 是把数据从 ClickHouse 里取出来最高效的方式之一，也是最让 JavaScript 头疼的格式之一。线上格式本身很简单：小端原语、变长用 [LEB128](https://en.wikipedia.org/wiki/LEB128) varint、没有逐行开销。痛点全在读的一侧。每一种叶子类型都有自己的读取模式。`Nullable`、`Array`、`Map`、`Tuple`、`LowCardinality` 可以任意嵌套。`DateTime64` 需要按精度做缩放，还要处理可选的时区。`Variant`、`Dynamic`、`JSON` 类型是自描述的、递归的：每个值都自带类型标签，并重新跳回同一套解析机制。

于是大多数应用退回 JSON 格式，这要付出真实的 CPU 代价，更糟的是它会静默地把超过 `Number.MAX_SAFE_INTEGER` 的 `UInt64` 舍入成 `float64`——除非你走「先 stringify 再重新 parse」这条慢路径。真正采用 RowBinary 的团队最终会得到一个通用的、按类型分发的 parser：每种类型一个函数，运行时逐单元格分发。它容易维护却很难做快，因为每个单元格都要付一次分发的代价，而 V8 的内联器在[巨态（megamorphic）](https://people.dsv.su.se/~beatrice/python/dls15_large_images.pdf)调用点上会直接放弃。在高 QPS 下你真正想要的是一个**针对你的查询单态化（monomorphized）**的 parser：正确的读取操作、以正确的顺序、针对你确切的列内联展开，完全不需要分发。但没人会为自己上线的每一条查询手工写这些。

这就是这个包要填的空白。库给你的是覆盖整个 ClickHouse 类型系统的、正确且经过测试的读取原语。skill 教编码 agent 把这些原语拼装成那个你永远不会自己去写的、手工调优的、针对具体查询的 parser。

## 它是什么，怎么用

这个包分两层。

第一层是一组按类型划分的读取原语库：每个叶子类型一个小函数，加上 `Nullable`、`Array`、`Map`、`Tuple` 以及类型代数里其余部分的组合式包装器，并且都提供全缓冲区（full-buffer）与分块流（chunked-stream）两种变体。每个原语都被写成**可单态化**的样子（小、单一用途、不产生巨态分发），这样它才能被内联进查询专用的 parser 而不至于破坏 V8 的优化器。这一层本身就是一个完全可用的库：import 它，调用 `parseRowBinary(...)`，拿到正确结果。它还导出了写入器、双向流式接口，以及一条基于 [@clickhouse/datatype-parser](https://www.npmjs.com/package/@clickhouse/datatype-parser) 的动态 RowBinaryWithNamesAndTypes 流水线。

第二层是 [SKILL.md](https://github.com/ClickHouse/clickhouse-js/blob/main/skills/clickhouse-js-node-rowbinary/SKILL.md)。它不描述如何调用 API，而是教编码 agent 一套**策略**：如何针对给定查询的列类型，把这些原语拼装成一个定制 parser。库源码里的注释解释了每段代码为什么长这样、哪些轴可以安全改动：缓冲区所有权、64 位整数用 `BigInt` 还是 `number`、`Date` 映射钩子、`Decimal` 的 scale 处理、`Array` 的物化策略、定宽列的快速路径。库是参考实现，注释是设计理由，`SKILL.md` 是代码生成策略。

安装：

```shell
npm i @clickhouse/rowbinary
```

这个 skill 注册在包的 `agents.skills` 字段里，所以任何会扫描 `node_modules` 找 skill 的 agent 都能自动发现它。你也可以直接添加：

```shell
npx skills add ClickHouse/clickhouse-js --skill clickhouse-js-node-rowbinary
```

### agent 会生成什么

以我们基准测试里的 orders schema 为例：

```sql
id     UInt8
uid    UUID
price  Decimal64(2)
status Enum8('new' = 1, 'shipped' = 2, 'done' = 3)
```

组合库的公开 API 能得到一个正确的 parser，这也是最显而易见会写出来的版本：

```ts
export const readOrderRow: Reader<OrderRow> = (s) => ({
  id: readUInt8(s),
  uid: formatUUID(readUUID(s)),
  price: readDecimal64(2)(s),   // closure rebuilt every row
  status: readInt8(s),
});
```

但每个字段都自己做边界检查，`readDecimal64(2)` 每一行都要重建一个闭包，`formatUUID` 还要绕一圈 `BigInt`。加载了 skill 之后，agent 会发现所有列都是定宽的，于是改成这样：

```ts
export const readOrderRowFast: Reader<OrderRow> = (s) => {
  const { buf, view } = s;
  // Every column is fixed-width: 1 + 16 + 8 + 1 = 26 bytes.
  // One bounds check for the whole row, then read at constant offsets.
  const o = advance(s, 26);
  const id = buf[o]!;
  const uid = formatUUIDTable(buf.subarray(o + 1, o + 17)); // table, not BigInt
  const price: DecimalValue = [view.getBigInt64(o + 17, true), 2];
  const status = view.getInt8(o + 25);
  return { id, uid, price, status };
};
```

整个 26 字节的行只做一次边界检查，按常量偏移读取，`Decimal` 的 scale 被烘进代码里，UUID 用查表格式化。输出与组合版本逐字节相同，速度快 **3.41 倍**。

正因为 parser 反正已经专门化了，`.map()` 式的变换就变得免费：重命名一列、派生一个字段、或者丢掉一个你永远不用的字段，这些变换都会移入读取循环，不产生额外开销，也不给库增加任何额外选项。

在采用它之前，有几条性质值得知道：

- **生成的 parser 就是一段普通代码。** 由人提交，像任何其他模块一样被评审、测试、压测。skill 产出的是你**读**的源码，而不是你**信**的二进制。库附带一套完整的测试套件，你可以借来覆盖这个已经归属你应用的 reader。
- **skill 是可审计的。** 它就是一个 markdown 文件，加上带密集注释、经过测试的 TypeScript，全都在 npm tarball 里。
- **通用 reader 依然可用。** 完全可以跳过 agent，直接调用 `parseRowBinary(...)` 走一条已验证的路径。skill 是乘数，不是替换。
- **它在能读完整库、并能跟随多步参考指令的模型上效果最好。** 小模型会退化，但配合聚焦的子 agent 仍然可用：Haiku 的通过率从 52% 跳到了 86%。

## 我们是怎么走到这一步的

### 常规答案是写一个编译器

schema 驱动的二进制格式，要产出单态化 parser 有一套标准打法：写一个 codegen 编译器。`protoc`、`flatc`、Cap'n Proto 采用的正是这个形态：拿一份 schema，跑一遍编译器，为每种目标语言生成专用代码。它有效，但一个 codegen 编译器是真正的软件工程产品——要有 schema 语言的 parser、一个 IR、每种目标语言一个后端、一个选项矩阵、一个发布节奏、一个维护者队列。用户想要的每一点定制（换一个 decimal 库、自定义 `Date` 映射、`Int64` 用 `BigInt` 还是 `number`、`Array` 急切还是惰性物化、给 `LowCardinality` 配字符串驻留表）都得被设计成一个 flag，起名、写文档、跨版本保持稳定，并且和所有其他 flag 的组合一起测试。

我们本可以为 JavaScript 的 RowBinary 造这么一个编译器。但我们没有，而是把编译器**分解**成 agent 能读、并在推理时重新组合的产物：带密集注释的原语，加一个 markdown 文件。定制面不再是一份固定的 flag 列表，而是与一个已经读过你的库的模型进行对话。如果你想把 `Decimal128` 映射到某个自定义大数库、把 `DateTime64(9)` 当作纳秒级的 `BigInt`、或者让 `LowCardinality(String)` 通过字符串驻留表物化，这些都不是我们必须发布的 flag。agent 只花几百个 token 就处理掉了，因为它读懂了 `decimal.ts` 里的注释。

### eval 告诉了我们什么

我们在每个 schema 5 万行上基准测试了三条解码路径：正确的 JSON 路径（服务端把宽整数 stringify，客户端再 parse 回 `BigInt`）、用库 API 组合出的通用 RowBinary reader、以及 agent 生成的单态 parser。硬件与版本列在文末。

在一个宽整数财务账本 schema 上，RowBinary 在 Apple M4 Max 上比 JSON 快 **3.3 倍**（[基准源码](https://github.com/ClickHouse/clickhouse-js/blob/8c51d9a12e67e82ef431e8158d5b77ce26e40e3a/skills/clickhouse-js-node-rowbinary/tests/ledger.bench.ts)），在 CI 的 4 核 AMD EPYC 7763 上快 **2.5 倍**（[运行记录](https://github.com/ClickHouse/clickhouse-js/actions/runs/28439460847/job/84273435913#step:9:40)）。硬件越新，差距越大，因为 RowBinary 的工作是指针算术和连续内存读取，而 JSON 的工作是带分支的分词和 `BigInt` 分配。IoT schema 在两台机器上都稳定在约 **2.1 倍**。注意这些数字对比的是**正确**的 JSON 路径。裸的 `JSONEachRow` 看起来接近得多，只有 1.8 倍，但它会静默地把每个 `UInt128`、`Int128`，以及任何超过 `Number.MAX_SAFE_INTEGER` 的 `UInt64` 舍入成 `float64`。解码会成功，数字是错的，而且在拿总和与服务端对账之前不会有任何提示。

agent 生成的 parser 又在组合 reader 之上再快 **1.5–3.4 倍**：

| Schema | 形态 | 相对组合 reader 的加速 |
| :---- | :---- | :---- |
| 财务账本 | 宽整数（`UInt128`、`Int128`） | 1.55x |
| IoT 遥测 | `Float64` / 整数 | 2.46x |
| Orders | 定宽、反范式化 | 3.41x |

我们测过的每一个数值密集型 schema 都达到 1.5 倍或更好。但 RowBinary 并非处处都赢。在一个字符串密集的日志 schema 上，`JSONCompactEachRow` 甚至比优化过的 RowBinary reader 更快，而 skill 自己的指引也说了那里不该用 RowBinary。这个 skill 知道自己能力的边界。

生成成本，在四个数值密集型 schema 上取平均、用 Claude Sonnet 4.6：输入约 23 万 token（几乎全部由 agent 循环中的 prompt cache 提供；单次调用中 skill 自身的唯一占用约 2.8 万 token），输出约 2100 token，**每个 parser 0.20 美元**（带缓存），不缓存时的上界是 0.72 美元。每次部署都重新生成也完全在预算之内。

eval 还说明了为什么这个 skill 的意义不止于速度。RowBinary 把 UUID 存成两个小端 `UInt64`，各自相对文本形式是字节序反转的。让模型完全凭记忆写这个解码器——没有文档、没有工具、没有「测了再改」的循环——Sonnet 4.6 在 5 次里有 **3 次搞错了字节序**，而且每次都产出相同的静默损坏结果：把 16 个线上字节按原序转成十六进制，格式化成一个看起来完全合理的 UUID 字符串。Opus 4.8 在 5 次里 5 次都对。而加载了 skill 之后，每一次运行从构造上就是对的，因为参考原语就在库里、离 agent 正在读的位置只有两次函数调用。

真正让我们在意的不是加速，而是这种失败模式。ClickHouse 用户拿这些 parser 去跑数十亿行。一条把 `UInt128` 舍入成 `float64` 的 JSON 路径，会让数百万条记录的总和有一点偏差，然后有人在六周后做财务报告、发现对不平时才注意到。一个按源码顺序把线上字节转十六进制的 UUID 解码器，产出的字符串能通过 schema 校验，却会悄悄破坏 join 条件。正是这类 bug，让团队干脆拒绝把 AI 生成的代码放到数据通路上。这个 skill 的应对方式，是让生成的 parser 成为对我们维护的、官方的、经过测试与代码评审的原语的**重新组合**。当你在 PR 里评审生成的 parser 时，你评审的是用我们写的代码拼出来的代码。

### 做这个 skill 的成本

一个公道的反驳是：足够强的编码 agent 本来就应该能不用任何 skill 写出这个 parser。它确实能，而这个 skill 就是这么来的。Claude Code 配 Opus，拿到 RowBinary 规范和 ClickHouse 源码作为参考，产出了一个能工作的 reader。代价是数百万 token、大约一整天连续提示、若干轮「写测试 → 调基准」的迭代，以及每一轮都要人来看。

这个 skill 就是那一天的**编译产物**。它把积累下来的经验（LEB128 读取、`Decimal` scale 处理、哪些整数宽度需要 `BigInt`、V8 在什么时候内联、什么时候不）烘了进去，而这些经验本来是模型每次都要从零重新发现的。编译器就是一种摊薄式的工程投入：有人花几个月教它类型系统和代码生成规则，让下游每个用户都能廉价地拿到专用输出。这里的投入是一天的人机协作，冻结成 markdown 与带注释的代码，然后下游每个人花一次 0.20 美元的推理调用就能拿到。

### 这件事在版图上的位置

Agent Skills 作为一种格式在 2025 年 10 月落地，并在 2025 年 12 月成为开放标准。到目前为止最常见的模式是**在你的 npm 包旁边附带一份 `SKILL.md`，好让 agent 正确地调用你的 API**：Vercel Labs 的 `skills` CLI、antfu 的 `skills-npm`、`npm-agentskills` 等等。这些都有用，我们也已经发布了一个这种形态的：[clickhouse-js-node-troubleshooting](https://github.com/ClickHouse/clickhouse-js/tree/main/skills/clickhouse-js-node-troubleshooting)，一份出问题时 agent 去查的 runbook。

`@clickhouse/rowbinary` 是另一种形态：**库作为参考**，而不是库作为 API。agent 不再把库当成要调用的黑盒，而是当成一份透明实现，按每条查询去 fork 它。如果你在写这类 skill，这会改变你写代码的方式。**用来被调用的代码**需要诚实准确的描述；**用来被阅读的代码**需要密集的注释、内部一致性，以及不要有任何无法被复现的「小聪明」。

我们预计这个模式会泛化。凡是你会去拿 codegen 编译器的场景（输出窄、schema 驱动、性能敏感），现在都有了一个替代方案，成本是一个 markdown 文件加一次推理调用。如果你发现这个 skill 产出了糟糕的输出，修复该放在库的注释里；请[提交 issue](https://github.com/ClickHouse/clickhouse-js/issues)。

### 基准环境

本地：Apple M4 Max，Node v24.6.0，macOS 26.5.1，ClickHouse 26.1.1.200。CI：AMD EPYC 7763（4 vCPU），Node v24.17.0，ClickHouse 26.6.1.1193（[基准工作流](https://github.com/ClickHouse/clickhouse-js/blob/8c51d9a12e67e82ef431e8158d5b77ce26e40e3a/.github/workflows/bench-skill-rowbinary.yml)、[最近一次运行](https://github.com/ClickHouse/clickhouse-js/actions/runs/28439460847)）。源码固定在 [`8c51d9a`](https://github.com/ClickHouse/clickhouse-js/tree/8c51d9a12e67e82ef431e8158d5b77ce26e40e3a)。每个 schema 5 万行，通过 `npm run bench` 跑。

## 总结

- **把编译器拆成「参考实现 + 生成策略」是这次的核心手法。** 不再维护一套 flag 矩阵，而是让模型读带注释的原语现场拼装，定制面从固定列表变成对话。代价是每次生成都要一次模型调用，收益是省掉一个后端与选项矩阵的长期维护。
- **单态化的收益是真的，但有边界。** 数值密集型 schema 1.5 倍起步（定宽 orders 到 3.41 倍），而字符串密集的日志 schema 上通用 JSON 格式反而更快——skill 自己也这样写。别把 RowBinary 当万能解。
- **比「快多少」更重要的是「错不错」。** 超过 `Number.MAX_SAFE_INTEGER` 的整数被舍入、UUID 字节序搞反，这两类 bug 都能通过类型检查与 schema 校验，只在数周后的对账里暴露；在数十亿行规模上，这是不可接受的失败模式。
- **生成物必须当源码对待。** 提交进仓库、评审、测试、压测；借库里那套测试套件覆盖生成出来的 reader。skill 可审计（markdown + 注释过的 TS，都在 tarball 里），这点让 PR 评审有据可依。
- **适用前提。** 需要能读完整库、跟随多步指令的模型；小模型会退化，但配聚焦子 agent 仍可用（Haiku 52% → 86%）。纯靠记忆写二进制解码器，即使强模型也在 UUID 字节序上翻过车。
- **一句话：** 库负责「已知的正确」，agent 负责「针对你的查询重排这些正确」，而这恰好也是 codegen 编译器一直在做的事——只是现在实现它的成本是一个 markdown 文件。
