# ClickHouse 中的 JIT

> 原文标题：JIT in ClickHouse
> 原文链接：https://clickhouse.com/blog/clickhouse-just-in-time-compiler-jit
> 发布日期：2022-11-23
> 原文作者：Maksim Kita

---

## 核心要点

- **JIT 编译的本质是把动态配置变成静态配置**：表达式、聚合函数、`ORDER BY` 比较器在运行期才知道"要对哪些类型做什么运算"，编译成一段专用机器码后，虚函数调用、临时列、分支判断这些解释开销就全部消失了。
- ClickHouse 用 **LLVM** 做这件事：`llvm::Module` 装 IR，`IRBuilder` 逐条生成，`TargetMachine` 出目标码，`RuntimeDyld` 分配代码页并解析重定位，最后按符号名取出函数指针直接调用。
- 单个表达式 JIT 编译耗时约 **5–15 ms**，编译产物平均占 **1 页代码 + 1 页数据**，在多数配置下即 **8 KB**。
- 因为编译有成本，ClickHouse 只在同一个表达式重复出现够多次时才编译，阈值由 `min_count_to_compile_expression`、`min_count_to_compile_aggregate_expression`、`min_count_to_compile_sort_description` 控制，**默认都是 3**；编译结果还有 LRU 缓存避免重复编译。
- **收益分层**：表达式求值提升 **1.5–3 倍**（个别场景超过 20 倍），聚合提升 **1.15–2 倍**，`ORDER BY` 比较器提升 **1.15–1.5 倍**。
- 聚合的收益来自把多个聚合函数融合成一个：`sum(UserID), avg(ClientIP), min(CounterID)` 会变成单个 `sum_avg_min(UserID, ClientIP, CounterID)`，每行原本 N 次虚调用的 `add` 变成 1 次。

## 导读

这篇文章回答的是"为什么一个分析型数据库需要内置编译器"。ClickHouse 的列式存储和向量化引擎已经把 IO 与内存访问压得很低，于是剩下的瓶颈变成了执行期的解释开销：每个算子是次虚函数调用，中间结果要落进临时列，常量识别不出来，LLVM 也就没有机会做指令级优化。作者的讲法是从最底层往上走——先手写几行 x86 机器码看看 JIT 到底在做什么，再引出 LLVM 的 `Module`/`PassManager`/`RuntimeDyld` 这套组件，然后把它们对到 ClickHouse 的三个具体场景：表达式 DAG、聚合函数、排序比较器。每一节都给出编译前后的 IR 与汇编对照。读完你能理解 JIT 在哪些场景划算、在哪些场景根本不值得编译。

![just_in_time.jpg](https://clickhouse.com/uploads/large_just_in_time_d9c935fa41.jpg)

*这篇博文最初发表在 [Maksim 的个人博客](https://maksimkita.com/) 上。如果你对性能工程、查询分析与规划、JIT 编译、系统编程和分布式系统的底层细节感兴趣，我们推荐你去看看。*

## 概述

本文介绍 JIT 编译是什么、如何用 LLVM 基础设施做 JIT 编译，以及 JIT 编译在 ClickHouse 中如何工作。

本文大部分内容是我在 C++ Russia 2021 "JIT in ClickHouse"、HighLoad 2022 "JIT compilation of queries in ClickHouse"、C++ Russia 2022 "ClickHouse performance optimization practices" 这几次演讲的总结，另外补充了一些这些演讲里没有覆盖的例子和内容。

## JIT 基础

先说说 JIT 编译是什么。[JIT](https://en.wikipedia.org/wiki/Just-in-time_compilation)——just-in-time compilation，即时编译。核心思路是在运行期生成机器码并执行它。这类系统的例子有 JVM Hotspot 和 V8。大多数数据库系统都支持 JIT 编译。

为了更好地理解 JIT 编译如何工作，我们可以从最底层开始——用双手做一次 JIT 编译。

看这个代码例子：

```c++
int64_t sum(int64_t value_1, int64_t value_2)
{
    return value_1 + value_2;
}

int main(int argc, char ** argv)
{
    printf("Sum %ld\n", sum(1, 2));
    return 0;
}
```
我们有一个 `sum` 函数，接受两个整数值，算出它们的和并返回。在 `main` 函数里，我们用常量 1 和 2 打印 `sum` 函数执行的结果。

如果用 gcc 编译这个例子，再用 [objdump](https://en.wikipedia.org/wiki/Objdump) 探索二进制，就能把 `sum` 函数的汇编提取出来。

```bash
g++ --version
g++ (Ubuntu 10.3.0-1ubuntu1~20.04) 10.3.0
```

```bash
$ g++ -O2 jit_example.cpp -o jit_example
$ objdump -D jit_example | grep sum -A5

0000000000001180 <_Z3sumll>:
  1180:	f3 0f 1e fa             endbr64
  1184:	48 8d 04 37             lea    (%rdi,%rsi,1),%rax /// %rax = %rdi + %rsi * 1
  1188:	c3                      retq
  1189:	0f 1f 80 00 00 00 00    nopl   0x0(%rax)
```

要看懂这段汇编，需要知道在我的机器上是 [`System_V_AMD64_ABI` 调用约定](https://en.wikipedia.org/wiki/X86_calling_conventions#System_V_AMD64_ABI)：前两个函数参数通过 `rdi`、`rsi` 寄存器传递，函数结果放在 `rax` 寄存器里。在 `sum` 函数体中，`endbr64` 指令用于探测控制流违规，`lea` 指令用于计算 `rdi` 与 `rsi` 两个寄存器的和并把结果放进 `rax` 寄存器。

现在看看 [ELF（Executable and Linkable Format）](https://en.wikipedia.org/wiki/Executable_and_Linkable_Format)。

![elf.svg](https://clickhouse.com/uploads/elf_8377a7d54e.svg)

一个 ELF 由 ELF 头、程序头、节头和各个节组成。程序头表描述段（segment）以及节到段的映射信息，这些是操作系统执行二进制所需的（可执行文件的视角）。节头表描述各个节的信息（链接器的视角）。更多信息可以看 [man page](https://man7.org/linux/man-pages/man5/elf.5.html) 和 [linux base specification](https://refspecs.linuxbase.org/elf/gabi4+/ch4.intro.html)。

我们关心的是链接器的视角。用 [readelf](https://en.wikipedia.org/wiki/Readelf) 看看 ELF 文件里有哪些节。

```bash
$ readelf -S jit_example

There are 31 section headers, starting at offset 0x39a8:

Section Headers:

...

[16] .text             PROGBITS         0000000000001060  00001060
00000000000001a5  0000000000000000  AX       0     0     16
[18] .rodata           PROGBITS         0000000000002000  00002000
000000000000000d  0000000000000000   A       0     0     4
[25] .data             PROGBITS         0000000000004000  00003000
0000000000000010  0000000000000000  WA       0     0     8

...

Key to Flags:
  W (write), A (alloc), X (execute), M (merge), S (strings), I (info),
  L (link order), O (extra OS processing required), G (group), T (TLS),
  C (compressed), x (unknown), o (OS specific), E (exclude),
  l (large), p (processor specific)
```

这里要注意的要点是：`.text` 节具有 READ + EXECUTE 权限，`.rodata` 节只有 READ 权限，`.data` 节具有 READ + WRITE 权限。

如果看一下 `.rodata` 节的 dump，可以看到链接器把 `printf` 函数第一个参数所用的常量放了进去。

```c++
printf("Sum %ld\n", sum(1, 2));
```

```bash
$ readelf -x .rodata jit_example

Hex dump of section '.rodata':
0x00002000 01000200 53756d20 256c640a 00       ....Sum %ld..
```
我们可以显式确认我们的 `sum` 函数在 `.text` 节里。

```bash
$ objdump -D jit_example | grep sum -A5

0000000000001180 <_Z3sumll>:
    1180:	f3 0f 1e fa          	endbr64
    1184:	48 8d 04 37          	lea    (%rdi,%rsi,1),%rax
    1188:	c3                   	retq
    1189:	0f 1f 80 00 00 00 00 	nopl   0x0(%rax)
```

```bash
$ readelf -x .text jit_example

Hex dump of section '.text':
0x00001060 f30f1efa 4883ec08 ba030000 00bf0100 ....H...........
...
0x00001180 f30f1efa 488d0437 c30f1f80 00000000 ....H..7........
0x00001190 f30f1efa 41574c8d 3d1b2c00 00415649 ....AWL.=.,..AVI
0x000011a0 89d64155 4989f541 544189fc 55488d2d ..AUI..ATA..UH.-
...
0x00001200 f30f1efa c3                         ....
```

现在我们有了一切所需，可以亲手做同样的事。

```
1144:   48 8d 04 37             lea    (%rdi,%rsi,1),%rax
1148:   c3                      retq
```

```c++
int64_t jitSum(int64_t value_1, int64_t value_2)
{
    /// Allocate page with READ + WRITE + EXECUTE permissions
    char * res = static_cast(mmap(NULL, 4096, PROT_READ | PROT_WRITE | PROT_EXEC,
            MAP_PRIVATE | MAP_ANON, -1, 0));

    size_t instruction = 0;

    /// lea (%rdi, %rsi, 1), %rax => rax = rdi + rsi * 1
    res[instruction++] = 0x48;
    res[instruction++] = 0x8d;
    res[instruction++] = 0x04;
    res[instruction++] = 0x37;

    /// retq
    res[instruction++] = 0xc3;

    using SumFunction = int64_t (*)(int64_t, int64_t);
    SumFunction func = reinterpret_cast<SumFunction>(res);

    return func(value_1, value_2);
}

int main(int argc, char ** argv)
{
    printf("Sum %ld\n", jitSum(1, 2));
    return 0;
}
```

这个例子稍复杂，我解释一下这里发生了什么。

1. 用 `mmap` 分配内存，用来放要执行的代码。也可以用任意页对齐的内存再加 `mprotect`。
2. 把编码后的指令直接写进内存：`lea` 是 `48 8d 04 37`，`retq` 是 `0xc3`。
3. 把页面指针 cast 成我们期望的函数指针类型。之后这个函数就可以执行了。

我们可以验证它按预期工作。

```bash
$ g++ -O2 jit_example.cpp -o jit_example
$ ./jit_example

$ Sum 3
```

但还有一个问题没回答：我们如何从 JIT 代码里与自己的程序交互？看这个例子：

```c++
void test_function()
{
   printf("JIT example\n");
}

void jitTestFuncCall()
{
   /// Allocate page with READ + WRITE + EXECUTE permissions
   char * res = static_cast<char *>(mmap(NULL, 4096, PROT_READ | PROT_WRITE | PROT_EXEC,
       MAP_PRIVATE | MAP_ANON, -1, 0));

   size_t instruction = 0;

   /// movabs [pointer_to_test_function], %rax
   res[instruction++] = 0x48;
   res[instruction++] = 0xb8;

   ptrdiff_t test_function_raw_ptr = reinterpret_cast<ptrdiff_t>(test_function);
   memcpy(res + instruction, &test_function_raw_ptr, sizeof(ptrdiff_t));
   instruction += sizeof(ptrdiff_t);

   /// callq *%rax
   res[instruction++] = 0xff;
   res[instruction++] = 0xd0;

   /// retq
   res[instruction++] = 0xc3;

   using VoidFunction = void (*)(void);
   VoidFunction func = reinterpret_cast<VoidFunction>(res);
   func();
}

int main(int argc, char ** argv)
{
   jitTestFuncCall();
   return 0;
}
```

这个例子里，我们想从 JIT 代码中调用 `test_function`。做的事和上一个例子几乎一样，但不再编码 `lea` 指令，而是编码 `movabs [pointer_to_test_function], %rax` 和 `callq *%rax` 两条指令。

我们可以验证它能工作。

```bash
$ g++ -O2 jit_example.cpp -o jit_example
$ ./jit_example

$ JIT example
```

JIT 代码与主程序代码之间的所有交互通常都是这样做的：把函数指针传进 JIT 代码，由 JIT 代码来调用。

> 💡 **译注**：为什么一定要手写机器码走一遍？因为 JIT 的全部魔法就在这里——它是"把一段字节流当成函数来调用"。理解到这一步，后面 LLVM 做的事就只是把这几个字节从手工编码换成自动生成：`mmap` 出可执行页、填入指令、cast 成函数指针，三步一步都不少。反过来说，这也解释了 JIT 为什么有安全面：一个 RWX 页既是数据也是代码。

## 用于 JIT 编译的 LLVM 基础设施

在高层面，LLVM 为 JIT 编译提供了这些：

- 优化编译器。优化 pass 可以配置，你也可以按具体用例调整优化级别。例如你可以先不带优化地编译代码，之后再带优化重编译一次。
- 动态链接器，用于解析[重定位](https://en.wikipedia.org/wiki/Relocation_(computing))、分配必要的代码段与数据段，并把编译好的目标文件准备成可执行状态。
- LLVM IR（LLVM 中间语言表示）。
- 大量 LLVM 工具，比如 IR 打印器、汇编打印器。还有专门支持 GDB 和 perf 的 JIT 工具。MCJIT、ORCJIT 这类 JIT 编译器。在 ClickHouse 里我们没用到它们，但你可以看看它们的实现来理解内部如何工作。

LLVM IR 是 LLVM 使用的中间语言表示。

- [静态单赋值](https://en.wikipedia.org/wiki/Static_single-assignment_form)（SSA）。每个变量只被赋值一次。
- 强类型。如果类型没弄对，编译会在 IR 校验阶段失败。
- 允许把高层构造映射到低层表示。LLVM IR 支持 module、function、structure。

看看它长什么样：

```c++
int64_t sum(int64_t value_1, int64_t value_2)
{
    return value_1 + value_2;
}
```
```bash
/usr/bin/clang++-12 -S -emit-llvm jit_example.cpp

; Function Attrs: noinline nounwind optnone uwtable mustprogress
define dso_local i64 @_Z3sumll(i64 %0, i64 %1) #0 {
  %3 = alloca i64, align 8 /// alloca - allocate memory on stack
  %4 = alloca i64, align 8
  store i64 %0, i64* %3, align 8 /// store - store value in pointer
  store i64 %1, i64* %4, align 8
  %5 = load i64, i64* %3, align 8 /// load - load value from pointer
  %6 = load i64, i64* %4, align 8
  %7 = add nsw i64 %5, %6 /// nsw - No Signed Wrap
  ret i64 %7
}
```

本文后面不会大量使用 LLVM IR，但我强烈建议你去读读 LLVM IR 的文档。

现在看看 LLVM 的高层组件。

 - TargetMachine——与目标机器相关的信息。允许使用的 CPU 指令、数据布局等等。
 - LLVMContext——LLVM 全局数据的上下文。
 - IRBuilder——LLVM IR 的构造器。
 - Value——所有被计算出的值的基类（局部变量、全局变量、函数参数、常量）。
 - Function——BasicBlock 的函数容器。
 - BasicBlock——LLVM IR 指令的容器，这些指令顺序执行直到终止指令（return、jump）。
 - Module——IR 对象的容器，包括函数与全局变量。它还存储目标特征的信息。
 - PassManager——模块级 pass 管理器。
 - FunctionPassManager——函数级 pass 管理器。
 - PassManagerBuilder——模块与函数优化 pass 的构造器，用来填充 PassManager 和 FunctionPassManager。
 - ObjectFile——目标文件。
 - RuntimeDyld——动态链接器，接受目标文件并启动动态链接过程，分配并填充代码段与数据段，解析[重定位](https://en.wikipedia.org/wiki/Relocation_(computing))。
 - RTDyldMemoryManager——动态链接器的内存管理器。在链接过程中分配必要的代码段与数据段。它是链接期所分配内存的所有者。
 - JITSymbolResolver——在动态链接过程中解析外部符号。

用 LLVM 高层组件做 JIT 代码编译的策略：

1. 创建一个 Module，用 Function 填充它。用 PassManagerBuilder、FunctionPassManager、PassManager 施加优化。
2. 在 PassManager 里配置好 pass，用 TargetMachine 从 Module 产出 ObjectFile。
3. 创建 JITSymbolResolver，用于解析外部符号，例如 `memset`。
4. 为 RuntimeDyld 动态链接器创建 RTDyldMemoryManager。
5. 用 RuntimeDyld 动态链接器解析[重定位](https://en.wikipedia.org/wiki/Relocation_(computing))，为 ObjectFile 创建必要的代码段与数据段。
6. 用 RuntimeDyld 动态链接器从编译后的代码里取出函数符号指针。

我们包在 JIT 编译外面的封装接口是这样的：

```c++
class CHJIT
{
    struct CompiledModule
    {
        /// Size of compiled module code in bytes
        size_t size;

        /// Module identifier. Should not be changed by client
        uint64_t identifier;

        /// Map of compiled functions. Should not be changed by client
        std::unordered_map<std::string, void *> function_name_to_symbol;
    };

    /// Compile module. Client must fill module with necessary IR code.
    CompiledModule compileModule(std::function<void (llvm::Module &)> compile_function);

    /** Delete compiled module.
      * Pointers to functions from module become invalid after this call.
      */
    void deleteCompiledModule(const CompiledModule & module_info);

    /// Register external symbol for CHJIT instance to use, during linking.
    void registerExternalSymbol(const std::string & symbol_name, void * address);

    /// Total compiled code size for modules that are currently valid.
    inline size_t getCompiledCodeSize() const;
}
```

在实现里，我们的封装用了上面描述的同一套策略。此外它还：

- 为每个编译后的模块保存 RTDyldMemoryManager，以便在需要时删除它。
- 用编译器可能生成的常见函数 `memset`、`memcpy`、`memcmp` 配置 JITSymbolResolver。
- 为 JIT 代码使用自定义分配器。
- 提供线程安全性。

现在看一个使用这个抽象的小例子。

```c++
auto jit = DB::CHJIT();

auto compiled_sum_module = jit.compileModule([](llvm::Module & module)
{
    llvm::LLVMContext & context = module.getContext();
    llvm::IRBuilder<> b(context);

    llvm::Type * int64_type = b.getInt64Ty();
    std::vector params = {int64_type, int64_type};
    bool is_var_args = false;
    llvm::FunctionType * func_type =
        llvm::FunctionType::get(int64_type, params, is_var_args);

    llvm::Function::LinkageTypes linkage =
    llvm::Function::ExternalLinkage;
    llvm::Function * function =
        llvm::Function::Create(func_type, linkage, "sum", module);

    /// Get first argument
    llvm::Value * first_argument = function->args().begin();

    /// Get second argument
    llvm::Value * second_argument = function->args().begin() + 1;

    /// Create function entry basic block
    llvm::BasicBlock * entry =
    llvm::BasicBlock::Create(context, "entry", function);
    b.SetInsertPoint(entry);

    /// Sum arguments
    llvm::Value * sum = b.CreateAdd(first_argument, second_argument);

    /// Return sum result
    b.CreateRet(sum);
});

using SumFunc = int64_t (*)(int64_t, int64_t);
auto sum_func =
reinterpret_cast(compiled_sum_module.function_name_to_symbol["sum"]);
printf("Sum %ld\n", sum_func(1, 2));

jit.deleteCompiledModule(compiled_sum_module);
```

这里我们创建 CHJIT 封装，调用 `compileModule` 函数，用 IRBuilder 把 `sum` 这个 LLVM 函数（由 1 个 BasicBlock 组成）加进 Module。这样的 `sum` 函数会被编译成这段 IR：

```c++
define i64 @sum(i64 %0, i64 %1) {
    entry:
    %2 = add i64 %0, %1
    ret i64 %2
}
```

随后编译成这段汇编（如果指定 O3 优化）：

```
.text
	.file	"jit0"
	.globl	sum                             # -- Begin function sum
	.p2align	4, 0x90
	.type	sum,@function
sum:                                    # @sum
# %bb.0:                                # %entry
	leaq	(%rdi,%rsi), %rax
	retq
.Lfunc_end0:
	.size	sum, .Lfunc_end0-sum # -- End function
```

{{< figure src="/images/posts/clickhouse/blog-0283-clickhouse-just-in-time-compiler-jit/01-llvm-jit.svg" caption="LLVM 的 JIT 编译链路：Module 里的 IR 经 PassManager 优化、TargetMachine 出目标码，再由 RuntimeDyld 分配可执行页并解析重定位，最终得到一个可以按符号名取出的函数指针。" >}}

> 💡 **译注**：注意上文的第 6 步"从编译后的代码里取出函数符号指针"——这正是 ClickHouse 能"缓存"JIT 结果的原因。编译产物是一块稳定的可执行内存，只要不删除模块，函数指针就一直有效；真正的开销只有那 5–15 ms 的编译时间，所以只要一个表达式会被复用，摊薄之后就非常划算。这也是为什么 ClickHouse 用 LRU 缓存编译结果，而不是每次查询都重新编译。

另一个要注意的地方是与 LLVM 的集成。LLVM 是关闭异常编译的，很多地方用 assert 校验不变式。在 release 构建里这会成为问题，因为这些 assert 不会被检查。在我们的场景中，最大的问题是：如果你构造的 LLVM IR 不合法，LLVM 会崩溃，或者编译出的代码是坏的、可能在运行时崩溃。我们用额外测试和 CI/CD 基础设施中的 AST fuzzing 来解决这个问题。

## ClickHouse 基础

ClickHouse 是一个列式 DBMS。它有列式存储和向量化查询执行引擎。

在列式存储中，数据按列物理存储。

- 查询时只从磁盘读取必需的列。
- 压缩效果更好，因为相似的数据挨在一起。

这两个因素都显著减少了查询执行期间的 IO 量。

向量化查询执行引擎以 block 为单位处理数据。一个 block 包含多个列，每列最多 `max_block_size` 行（默认 65505）。每一列都存成基本类型的向量或它们的组合：

- 更好地利用 CPU 缓存与流水线。
- 数据可以用 SIMD 指令处理。

最重要的组件是 IColumn：

```c++
class IColumn
{
    ...

    virtual ~IColumn() = default;

    [[nodiscard]] virtual Ptr filter(const Filter & filt, ssize_t result_size_hint) const = 0;

    [[nodiscard]] virtual Ptr permute(const Permutation & perm, size_t limit) const = 0;

    virtual void insertFrom(const IColumn & src, size_t n);

    virtual void insertRangeFrom(const IColumn & src, size_t start, size_t length) = 0;

    ...
}
```

它声明了所有具体列类型都要支持的方法，例如 `filter` 或 `permute`。在大多数函数里，IColumn 会被解包成具体类型。每一列都存成基本类型的数组或它们的组合。

数值列用 PaddedPODArray 存储。它和 `std::vector` 几乎一样，只有几处区别：

- 它使用我们自己的分配器，支持 `realloc`（对于大的内存块，用 `mremap` 实现）。
- resize 时不做额外的 `memset`。
- 末尾填充 15 个字节。这让 `memcpy` 的实现可以更高效，不必额外检查尾部残留。

其他列实现为数值列的组合：

- Nullable 列包含一个数据列和一个 UInt8 列，后者每个值表示该元素是否为 null。
- String 列包含一个 UInt8 数据列和一个存放偏移量的 UInt64 列。
- Array 列包含一个数据列和一个存放偏移量的 UInt64 列。
- Const 列包含 1 个常量值。

执行引擎里下一个重要组件是 IFunction：

```c++
class IFunction
{
    ...

    virtual ~IFunction() = default;

    virtual ColumnPtr executeImpl(
        const ColumnsWithTypeAndName & arguments,
        const DataTypePtr & result_type,
        size_t input_rows_count) const = 0;

    ...
}
```

函数有大量特化：

- 针对不同类型及其组合的特化。
- 针对常量列的特化。

函数 `plus` 有：

```
UInt8 UInt16 UInt32 UInt64      UInt8 UInt16 UInt32 UInt64
    Int8 Int16 Int32 Int64  ✕      Int8 Int16 Int32 Int64
            Float32 Float64             Float32 Float64
```

针对不同类型的特化。另外还有针对"其中一列是常量列"的特化。结果就是单个 `plus` 函数有 20 x 20 = 400 个特化。

当前接口的优势：

- 代码隔离。在函数内部很容易实现复杂操作或非平凡逻辑，而且会被很好地隔离在函数里。
- 高效率。针对不同类型的特化可以用模板生成。
- 编译器可以用 SIMD 指令向量化循环。如前所述，列就是数组，所以大多数函数都是遍历数组并施加某种运算。

劣势：

- 模板用得重。对某些函数，模板会变得很复杂。
- 二进制代码膨胀。这主要与大量使用模板有关。
- 没有运行期的 CPUID 分发就无法使用 AVX256、AVX512 指令，因为 ClickHouse 是以最小指令集 SSE4.2 的可移植二进制分发的。

现在讨论 ClickHouse 的查询执行。ClickHouse 的查询执行从高层看是这样：

1. 把查询解析成 AST。
2. 做 AST 优化（大部分需要迁移到逻辑查询计划上的优化）。
3. 构建逻辑查询计划 + 做逻辑查询计划优化。
4. 构建物理查询计划 + 做物理查询计划优化。
5. 执行物理查询计划。

我们可以用 EXPLAIN 查询轻松观察每一步的输出。

解释 AST：

```sql
EXPLAIN AST value * 2 + 1 FROM test_table
WHERE value > 10 ORDER BY value;

┌─explain─────────────────────────────────────┐
│ SelectWithUnionQuery (children 1)           │
│  ExpressionList (children 1)                │
│   SelectQuery (children 4)                  │
│    ExpressionList (children 1)              │
│     Function plus (children 1)              │
│      ExpressionList (children 2)            │
│       Function multiply (children 1)        │
│        ExpressionList (children 2)          │
│         Identifier value                    │
│         Literal UInt64_2                    │
│       Literal UInt64_1                      │
│    TablesInSelectQuery (children 1)         │
│     TablesInSelectQueryElement (children 1) │
│      TableExpression (children 1)           │
│       TableIdentifier test_table            │
│    Function greater (children 1)            │
│     ExpressionList (children 2)             │
│      Identifier value                       │
│      Literal UInt64_10                      │
│    ExpressionList (children 1)              │
│     OrderByElement (children 1)             │
│      Identifier value                       │
└─────────────────────────────────────────────┘
```

解释逻辑查询计划：

```sql
EXPLAIN PLAN SELECT value * 2 + 1 FROM test_table
WHERE value > 10 ORDER BY value;

┌─explain──────────────────────────────────────────────────────────┐
│ Expression ((Projection + Before ORDER BY [lifted up part]))     │
│   Sorting (Sorting for ORDER BY)                                 │
│     Expression (Before ORDER BY)                                 │
│       Filter (WHERE)                                             │
│         SettingQuotaAndLimits                                    │
│           ReadFromMergeTree (default.test_table)                 │
└──────────────────────────────────────────────────────────────────┘
```

解释物理查询计划：

```sql
EXPLAIN PIPELINE SELECT value * 2 + 1 FROM test_table
WHERE value > 10 ORDER BY value;

┌─explain────────────────────────────────────┐
│ (Expression)                               │
│ ExpressionTransform                        │
│   (Sorting)                                │
│   MergingSortedTransform 16 → 1            │
│     MergeSortingTransform × 16             │
│       LimitsCheckingTransform × 16         │
│         PartialSortingTransform × 16       │
│           (Expression)                     │
│           ExpressionTransform × 16         │
│             (Filter)                       │
│             FilterTransform × 16           │
│               (SettingQuotaAndLimits)      │
│                 (ReadFromMergeTree)        │
│                 MergeTreeThread × 16 0 → 1 │
└────────────────────────────────────────────┘
```

## ClickHouse 对表达式的编译

在 SQL 查询执行的各个步骤中，执行引擎都需要计算表达式。例如：

```sql
EXPLAIN PIPELINE SELECT value * 2 + 1 FROM test_table
WHERE value > 10 ORDER BY value;

┌─explain────────────────────────────────────┐
│ (Expression)                               │
│ ExpressionTransform                        │
│   (Sorting)                                │
│   MergingSortedTransform 16 → 1            │
│     MergeSortingTransform × 16             │
│       LimitsCheckingTransform × 16         │
│         PartialSortingTransform × 16       │
│           (Expression)                     │
│           ExpressionTransform × 16         │
│             (Filter)                       │
│             FilterTransform × 16           │
│               (SettingQuotaAndLimits)      │
│                 (ReadFromMergeTree)        │
│                 MergeTreeThread × 16 0 → 1 │
└────────────────────────────────────────────┘
```
执行引擎必须在查询执行过程中计算 `value > 10` 和 `value * 2 + 1` 这两个表达式。在物理查询计划里，这一步叫 `ExpressionTransform`。表达式被表示为表达式 [DAG](https://en.wikipedia.org/wiki/Directed_acyclic_graph)，其节点类型有 `input`、`function`、`constant`。

`plus(plus(a, multiply(b, c)), 5)` 的 DAG 例子：

![actions_dag.svg](https://clickhouse.com/uploads/actions_dag_dc019485f0.svg)

DAG 解释执行的主要问题是数据要在函数之间移动，运算没有被融合。例如对于 DAG `plus(plus(a, b), c))`，先执行 `plus(a, b)`，结果存进一个临时列，然后再执行临时列与列 `c` 的 `plus`。

为支持 JIT 编译，IFunction 接口里加入了支持：

```c++
class IFunction
{
    ...

    bool isCompilable(const DataTypes & arguments) const;

    llvm::Value * compile(
        llvm::IRBuilderBase & builder,
        const DataTypes & arguments_types,
        std::vector<llvm::Value *> arguments) const;

    ...
}
```

如果一个函数能针对特定数据类型编译，它的 `isCompilable` 方法必须返回 true。而在 `compile` 方法调用期间，要用 IRBuilder 对参数施加逻辑并返回结果。

目前支持编译的有：

- 二元运算符。例如 `plus`、`minus`、`multiply`、`xor`。
- 一元运算符。例如 `abs`。
- 逻辑函数。例如 `and`、`or`、`not`。
- 条件函数。例如 `if`、`multiIf`。
- 位移函数。例如 `bitShiftLeft`。

JIT 表达式编译算法：

1. 对 DAG 中每个节点计算 `children_size`、`compilable_children_size`。
2. 按 `compilable_children_size` 降序排序节点，先编译子节点最多的节点。
3. 用启发式规则检查节点是否能被编译。目前我们要求一个节点至少包含 1 个可编译子节点。
4. 把该节点与其可编译的子节点一起编译成一个函数。这个函数接受原始列数据指针，返回表达式结果。
5. 在 DAG 中把该节点替换成特殊的 `LLVMFunction` 节点。`LLVMFunction` 的 execute 方法把列转换成原始数据并调用编译出的函数。

假设我们有这样的 DAG `plus(plus(a, multiply(b, c)), 5)`：

![actions_dag.svg](https://clickhouse.com/uploads/actions_dag_dc019485f0.svg)

JIT 编译之后，DAG 会变成这样：

![actions_dag_after_compilation.svg](https://clickhouse.com/uploads/actions_dag_after_compilation_2627221906.svg)

多个函数被融合成单个函数，常量被内联。

{{< figure src="/images/posts/clickhouse/blog-0283-clickhouse-just-in-time-compiler-jit/02-fuse.svg" caption="解释执行与 JIT 融合的对比：前者每个算子一次虚函数调用、中间结果落临时列；后者整条表达式打成一段循环，常量直接变成立即数。" >}}

此外，JIT 还在这些方面帮到我们：

- 改善 L1、L2 缓存的使用。
- 要执行的代码更少。整段放在 1 页里。CPU 分支预测器用得更好。
- 消除间接寻址。
- 多个运算融合进一个函数。编译器因此能做更多优化。
- 必要时使用目标 CPU 的指令（AVX256、AVX512）。LLVM 编译器在编译期间可以使用你 CPU 上可用的最新指令集（AVX2、AVX512）。

改善 L1、L2 缓存的使用很重要。如果我们看那张著名的[数字表](http://norvig.com/21-days.html#answers)，主存引用比 L2 缓存访问慢 20 倍，比 L1 缓存访问慢 200 倍。

考虑这个例子 `SELECT a + b * c + 5 FROM test_table`。这个表达式的 DAG `plus(plus(a, multiply(b, c)), 5)` 会被编译成这样的 LLVM IR：

```
define void @"plus(plus(UInt64, multiply(UInt64, UInt64)), 5 : UInt8)"(i64 %0, ptr %1) {
entry:
  %2 = getelementptr inbounds { ptr, ptr }, ptr %1, i64 0
  %3 = load { ptr, ptr }, ptr %2, align 8
  %4 = extractvalue { ptr, ptr } %3, 0
  %5 = getelementptr inbounds { ptr, ptr }, ptr %1, i64 1
  %6 = load { ptr, ptr }, ptr %5, align 8
  %7 = extractvalue { ptr, ptr } %6, 0
  %8 = getelementptr inbounds { ptr, ptr }, ptr %1, i64 2
  %9 = load { ptr, ptr }, ptr %8, align 8
  %10 = extractvalue { ptr, ptr } %9, 0
  %11 = getelementptr inbounds { ptr, ptr }, ptr %1, i64 3
  %12 = load { ptr, ptr }, ptr %11, align 8
  %13 = extractvalue { ptr, ptr } %12, 0
  %14 = icmp eq i64 %0, 0
  br i1 %14, label %end, label %loop

end:                                              ; preds = %loop, %entry
  ret void

loop:                                             ; preds = %loop, %entry
  %15 = phi i64 [ 0, %entry ], [ %26, %loop ]     /// PHI loop counter
  %16 = getelementptr i64, ptr %4, i64 %15        /// Adjust first argument ptr using loop counter
  %17 = load i64, ptr %16, align 8                /// Load first argument data from adjusted ptr
  %18 = getelementptr i64, ptr %7, i64 %15        /// Adjust second argument ptr using loop counter
  %19 = load i64, ptr %18, align 8                /// Load second argument data from adjusted ptr
  %20 = getelementptr i64, ptr %10, i64 %15       /// Adjust third argument ptr using loop counter
  %21 = load i64, ptr %20, align 8                /// Load third argument data from adjusted ptr
  %22 = mul i64 %19, %21                          /// Multiply second and third argument
  %23 = add i64 %17, %22                          /// Add first argument
  %24 = add i64 %23, 5                            /// Add constant 5
  %25 = getelementptr i64, ptr %13, i64 %15       /// Adjust result ptr using loop counter
  store i64 %24, ptr %25, align 8                 /// Write result value thought adjusted result ptr
  %26 = add i64 %15, 1                            /// Increment loop counter
  %27 = icmp eq i64 %26, %0                       /// Check if loop need to be terminated
  br i1 %27, label %end, label %loop              /// Terminate loop or jump to the next iteration
}
```
这段 LLVM IR 可以表示为这样的代码：

```c++
void aPlusBMulitplyCPlusConstant5(
    int64_t * a,
    int64_t * b,
    int64_t * c,
    int64_t * result,
    size_t size)
{
    for (size_t i = 0; i < size; ++i)
    {
        result[i] = a[i] + b[i] * c[i] + 5;
    }
}
```

最终生成的汇编里，循环会变成这样：

```asm
.LBB0_8:                                # %vector.body
    vmovdqu	(%r11,%rax,8), %ymm1
    vmovdqu	(%r9,%rax,8), %ymm3
    vmovdqu	32(%r11,%rax,8), %ymm2
    vmovdqu	32(%r9,%rax,8), %ymm4
    vpsrlq	$32, %ymm3, %ymm5
    vpsrlq	$32, %ymm1, %ymm6
    vpmuludq	%ymm1, %ymm5, %ymm5
    vpmuludq	%ymm6, %ymm3, %ymm6
    vpmuludq	%ymm1, %ymm3, %ymm1
    vpsrlq	$32, %ymm4, %ymm3
    vpmuludq	%ymm2, %ymm3, %ymm3
    vpaddq	%ymm5, %ymm6, %ymm5
    vpsllq	$32, %ymm5, %ymm5
    vpaddq	%ymm5, %ymm1, %ymm1
    vpsrlq	$32, %ymm2, %ymm5
    vpmuludq	%ymm2, %ymm4, %ymm2
    vpaddq	(%r14,%rax,8), %ymm1, %ymm1
    vpmuludq	%ymm5, %ymm4, %ymm5
    vpaddq	%ymm3, %ymm5, %ymm3
    vpsllq	$32, %ymm3, %ymm3
    vpaddq	%ymm3, %ymm2, %ymm2
    vpaddq	32(%r14,%rax,8), %ymm2, %ymm2
    vpaddq	%ymm0, %ymm1, %ymm1 /// in ymm0 there is constant 5
    vmovdqu	%ymm1, (%r10,%rax,8)
    vpaddq	%ymm0, %ymm2, %ymm2
    vmovdqu	%ymm2, 32(%r10,%rax,8)
    addq	$8, %rax
    cmpq	%rax, %r8
```

## ClickHouse 对聚合的编译

先看看聚合在物理查询计划里长什么样：

```sql
EXPLAIN PIPELINE SELECT sum(UserID)
FROM default.hits_100m_single GROUP BY WatchID;

┌─explain────────────────────────────────┐
│ (Expression)                           │
│ ExpressionTransform                    │
│   (Aggregating)                        │
│   Resize 16 → 1                        │
│     AggregatingTransform × 15          │
│       StrictResize 16 → 16             │
│         (Expression)                   │
│         ExpressionTransform × 16       │
│           (SettingQuotaAndLimits)      │
│             (ReadFromMergeTree)        │
│             MergeTreeThread × 16 0 → 1 │
└────────────────────────────────────────┘
```
高层架构是这样的：

![clickhouse_aggregation.svg](https://clickhouse.com/uploads/clickhouse_aggregation_7ad2c6b91a.svg)

聚合函数接口是这样的：

```c++
class IAggregateFunction
{
    ...

    virtual ~IAggregateFunction() = default;

    /// AggregateDataPtr pointer to aggregate data for unique key during GROUP BY

    /// Create empty data for aggregation with `placement new` at the specified location.
    virtual void create(AggregateDataPtr place) const = 0;

    /** Adds a value into aggregation data on which place points to.
      * columns points to columns containing arguments of aggregation function.
      * row_num is number of row which should be added.
      */
    virtual void add(
        AggregateDataPtr place,
        const IColumn ** columns,
        size_t row_num,
        Arena * arena) const = 0;

    /// Merges state (on which place points to) with other state of current aggregation function.
    virtual void merge(AggregateDataPtr place, ConstAggregateDataPtr rhs, Arena * arena) const = 0;

    /// Inserts results into a column. This method might modify the state (e.g.
    /// sort an array), so must be called once, from a single thread.
    virtual void insertResultInto(AggregateDataPtr place, IColumn & to, Arena * arena) const = 0;

    ...
}
```

总的来说，聚合函数由它的状态以及作用于该状态的操作定义：

 - 创建状态。
 - 向状态中添加值。
 - 合并状态。如果聚合是多线程执行的，这个操作是必需的。
 - 把状态物化成列值，并把该物化值插入结果列。这个操作在聚合结束时执行一次。

对每个聚合函数，状态可以不同。例如对 `sum` 函数，状态可以就是一个 UInt64。对 `avg` 函数，状态可以是求和的 UInt64 与计数的 UInt64，在状态物化时最终值是求和除以计数。

在聚合过程中，会为每个唯一聚合键创建一个状态并存入哈希表。我们有一套高度优化的哈希表框架（值得单独写一篇文章），聚合函数的状态就存在里面。

现在看一个示例查询：

```sql
SELECT sum(UserID)
FROM default.hits_100m_obfuscated
GROUP BY WatchID
```

这个例子中聚合键是 `WatchID`，我们有一个 `sum` 聚合函数，`UserID` 是 `sum` 聚合函数的参数。

在聚合执行期间：

1. 对每一行，在哈希表中查找该聚合键（本例中是 WatchID）对应的聚合状态。如果状态已存在，就把聚合函数参数值（本例中是 UserID）加进该状态。否则为该聚合键创建聚合函数状态，并把聚合函数参数值加进去。
2. 对每个唯一聚合键，合并聚合函数状态——当聚合使用多线程时会这样（ClickHouse 中大多数时候并行 GROUP BY 算子都在处理）。
3. 对每个唯一聚合键，物化聚合函数状态并把结果插入最终列。

在这些步骤中我们会调用：

- 每个唯一键调用一次 `create` 聚合函数方法。
- 每一行调用一次 `add` 聚合函数方法。
- 每个唯一键调用一次 `merge` 聚合函数方法。
- 每个唯一键调用一次 `insertResultInto` 聚合函数方法。

主要问题是我们做了大量虚函数调用。有多个聚合函数时情况更糟，因为我们必须做与单函数例子同样数量的虚函数调用，还要再乘以聚合函数的个数。

这个做法还有别的问题：

- 对 Nullable 列，我们有一个 Nullable 包装器，它包装任意聚合函数以处理可空列。这引入了一层额外的间接。
- 我们还有聚合组合器，比如 `-If`、`-Array`。它们包装任意聚合函数并加入特定逻辑。这也引入了一层额外的间接。例子：`SELECT sumIf(column, metric > value)`。

解决方案很明显：我们需要把多个聚合函数融合成一个。聚合函数在聚合期间基本使用 4 个动作：`create`、`add`、`merge`、`insertResultInto`。我们可以为多个函数融合这些动作，从而避免间接、减少虚函数调用次数。

以下聚合函数支持编译：

- 最常见的聚合函数 `sum`、`count`、`min`、`max`、`avg`、`avgWeighted`。
- Nullable 聚合函数适配器。
- 聚合函数组合器 `-If`。

例如取这个查询：

```sql
SELECT
    sum(UserID),
    avg(ClientIP),
    sum(CounterClass),
    min(CounterID),
    max(WatchID)
FROM default.hits_100m_obfuscated
GROUP BY WatchID
```

多个聚合函数会被融合成一个：

```sql
SELECT
    sum_avg_sum_min_max(
        UserID,
        ClientIP,
        CounterClass,
        CounterID,
        WatchID)
FROM default.hits_100m_obfuscated
GROUP BY WatchID
```

> 💡 **译注**：为什么聚合的收益（1.15–2 倍）明显小于表达式（1.5–3 倍）？因为聚合的热点不只是虚函数调用，哈希表查找本身就是大头，而且 `add` 每行都要走一次、无法像表达式那样把整批数据塞进一个紧凑循环。JIT 在这里消灭的是"每行 N 次间接跳转"，剩下的哈希与内存访问它管不了——所以优化上限天然更低。

## ClickHouse 对排序的编译

先看看 `ORDER BY` 在物理查询计划里长什么样：

```sql
EXPLAIN PIPELINE SELECT WatchID FROM hits_100m_single
ORDER BY WatchID, CounterID;

┌─explain──────────────────────────────────┐
│ (Expression)                             │
│ ExpressionTransform                      │
│   (Sorting)                              │
│   MergingSortedTransform 16 → 1          │
│     MergeSortingTransform × 16           │
│       LimitsCheckingTransform × 16       │
│         PartialSortingTransform × 16     │
│           (Expression)                   │
│           ExpressionTransform × 16       │
│             (SettingQuotaAndLimits)      │
│               (ReadFromMergeTree)        │
│               MergeTreeThread × 16 0 → 1 │
└──────────────────────────────────────────┘
```

物理查询计划中有多个 transform 协同完成排序：

- PartialSortingTransform——对单个 block 排序，如果指定了 LIMIT 则应用特殊优化。
- MergeSortingTransform——用 k 路归并算法对多个 block 排序，这个 transform 的输出是一串有序 block 的流。
- MergingSortedTransform——用 [k 路归并](https://en.wikipedia.org/wiki/K-way_merge_algorithm)算法对多路有序 block 流排序。

PartialSortingTransform 中对单个 block 的排序可以批量完成，没有间接寻址。IColumn 里有 `getPermutation`、`updatePemuration` 方法，返回或更新置换（permutation）。这个置换之后可以用 `permute` 方法高效地应用到任意列上。

问题出在 MergeSortingTransform 和 MergingSortedTransform。它们必须执行 k 路归并算法，而这个算法是按单行而不是按列操作的。最坏情况下，在 MergeSortingTransform、MergingSortedTransform 期间我们要对每一行应用 `ORDER BY WatchID, CounterID` 比较器 `N * log(N) * 2` 次。

IColumn 的 `compareAt` 与排序游标的 `greaterAt` 方法代码示例：

```c++
class IColumn
{
    ...
    virtual int compareAt(size_t n, size_t m, const IColumn & rhs, int nan_direction_hint) const = 0;
    ...
}
```

```c++
struct SortCursor : SortCursorHelper<SortCursor>
{
   using SortCursorHelper<SortCursor>::SortCursorHelper;

   /// The specified row of this cursor is greater than the specified row of another cursor.
   bool greaterAt(const SortCursor & rhs, size_t lhs_pos, size_t rhs_pos) const
   {
       for (size_t i = 0; i < impl->sort_columns_size; ++i)
       {
           const auto & sort_description = impl->desc[i];
           int direction = sort_description.direction;
           int nulls_direction = sort_description.nulls_direction;
           int res = direction * impl->sort_columns[i]->compareAt(lhs_pos, rhs_pos,
               *(rhs.impl->sort_columns[i]), nulls_direction);

           if (res > 0)
               return true;
           if (res < 0)
               return false;
       }

       return impl->order > rhs.impl->order;
   }
};
```

对列式 DBMS 来说最糟的事就是按行处理元素。而这里最大的问题是：对 `ORDER BY` 比较器里指定的每个列，我们都要调用 `compareAt` 方法。如果比较器里指定了多个列，我们可以把多个 `compareAt` 方法融合成一个函数，避免不必要的间接寻址、减少虚函数调用次数。

对 Nullable 列，性能可能更好一些，因为它的 `compareAt` 实现会先检查 null，如果两个值都非 null，再使用内层列的 `compareAt` 方法。

## JIT 编译的成本

现在说说编译成本？表达式、聚合函数或 `ORDER BY` 比较器的 JIT 编译时间约 5–15 ms，并随代码大小线性增长。平均而言，编译出的函数代码段用 1 页、数据段用 1 页。在多数配置下是 4096 * 2 = 8192 字节。

在 ClickHouse 内部，可以通过每个查询都有的 `CompileExpressionsMicroseconds`、`CompileExpressionsBytes` 指标来观察这件事。

```sql
SELECT
    ProfileEvents['CompileExpressionsMicroseconds'] AS compiled_time,
    ProfileEvents['CompileExpressionsBytes'] AS compiled_bytes
FROM system.query_log
WHERE compiled_time > 0;

┌─compiled_time─┬─compiled_bytes─┐
│         16258 │           8192 │
│         26792 │           8192 │
│         15280 │           8192 │
│         11594 │           8192 │
│         14989 │           8192 │
└───────────────┴────────────────┘
```

在 ClickHouse 中，只有当看到同一个表达式重复出现一定次数后我们才会编译它。聚合函数和 `ORDER BY` 比较器同理。这个次数可以用 `min_count_to_compile_expression`、`min_count_to_compile_aggregate_expression`、`min_count_to_compile_sort_description` 设置控制，默认值都是 3。为避免不必要的重复编译，我们为 JIT 编译后的代码使用了 LRU 缓存。

## 小结

JIT 编译可以把动态配置变成静态配置：

- 编译多个表达式的求值。例子：`SELECT a + b * c + 5 FROM test_table;`。
- 编译 GROUP BY 算子中的聚合函数。例子：`SELECT sum(a), avg(b), count(c) FROM test_table;`。
- 编译 ORDER BY 中的比较器。例子：`SELECT * FROM test_table ORDER BY a, b, c;`。

在所有情况下，我们都是把动态配置转换成静态配置。

不是所有函数和算法都能轻易编译。JIT 编译有自己的成本：编译时间、内存与维护。但尽管如此，在能应用的许多特殊场景里它能大幅提升性能。

在 ClickHouse 中，用于表达式求值的 JIT 编译可把性能提升 1.5–3 倍（某些情况下超过 20 倍）。用于聚合的 JIT 编译可提升 1.15–2 倍。用于 `ORDER BY` 比较器的 JIT 编译可提升 1.15–1.5 倍。

---

## 总结

- **JIT 的边界是"运行期才知道什么"**：表达式要算哪些类型、聚合要合成哪几个函数、`ORDER BY` 要比哪几个列——这些在编译 ClickHouse 二进制时都不可知，于是只能解释执行；把它们固定下来写成机器码，解释开销就消失了。这就是文中"动态配置转静态配置"的含义。
- **三项优化的收益递减，原因各不相同**：表达式能做到 1.5–3 倍甚至 20 倍，因为整条 DAG 被打成一个紧凑循环、常量内联、还能吃到 AVX2/AVX512；聚合只有 1.15–2 倍，因为哈希表查找才是大头；`ORDER BY` 只有 1.15–1.5 倍，因为 k 路归并本质上是逐行处理，JIT 只能省掉每次比较的虚调用。
- **编译不是免费午餐，所以有阈值**：5–15 ms 的编译时间和 8 KB 的代码页只有在一个表达式会被反复执行时才赚得回来。`min_count_to_compile_*` 三个设置默认都是 3，低于这个次数就纯亏。
- **JIT 的结果可以被缓存，因为它是稳定内存**：编译产物是一块可执行页加一块数据页，只要 `CompiledModule` 不删除，函数指针就有效。LRU 缓存正是建立在这个前提上，否则每次查询都重编译会把收益全部吃掉。
- **运行时切换指令集是 JIT 相对 AOT 的独有优势**：ClickHouse 发布的是 SSE4.2 的可移植二进制，AOT 阶段不敢用 AVX2/AVX512；JIT 在目标机上编译时能看到真实 CPU，于是可以针对它出码。这是"手写特化 + 运行期 CPUID 分发"很难做到的。
- **代价是维护复杂度**：LLVM 关闭了异常、大量依赖 assert 校验不变式，所以构造出不合法的 IR 会直接崩溃或产出坏代码。ClickHouse 用 AST fuzzing 加 CI 测试来兜这个风险——引入 JIT 就是引入了一套新的失败模式。
