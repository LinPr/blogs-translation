# ClickHouse 中的 CPU Dispatch

> 原文标题：CPU Dispatch in ClickHouse
> 原文链接：https://clickhouse.com/blog/cpu-dispatch-in-clickhouse
> 发布日期：2023-10-02

---

## 核心要点

- 问题定义：用 AVX2 编译的程序跑在不支持 AVX2 的 CPU 上会直接收到 **SIGILL** 非法指令信号，所以「用最新指令压榨性能」和「在老机器上能跑」天然冲突。
- CPU dispatch 的解法是把同一份代码按不同指令集编译出多个版本，运行时用 **CPUID** 指令检测 CPU 能力，再分派到最快的那个版本——代价只是编译体积与一次分支判断。
- ClickHouse 的 dispatch 框架用 `TargetArch` 枚举 + `BEGIN_*_SPECIFIC_CODE` 宏 + `TargetSpecific::AVX2` 命名空间，并用 `MULTITARGET_FUNCTION_*` 宏解决类成员函数无法包进命名空间的限制。
- 实测收益：`sum` / `avg` 等聚合函数提速 **1.2–1.6 倍**，一元函数提速 **1.15–2 倍**，个别函数如 `roundDuration` 提速 **2–7 倍**（1.632s → 0.229s，7.119 倍）。
- 找优化点的方法：用 `-Rpass=loop-vectorize` 系列选项看编译器有没有向量化；或用不同编译器/选项/分配器各编译一遍，比对性能报告里的差异点。
- 提示：`__restrict` 缺失会让编译器放弃向量化，或只在函数开头插入昂贵的运行期别名检查后才向量化。

## 导读

这篇文章回答的是 C++ 库作者的老问题：想用 AVX-512 提速，又不能让只支持 SSE4.2 的机器崩掉，怎么办？答案不算新鲜（运行时按 CPUID 分派），但难的是工程化——在 ClickHouse 这种几十万行的代码库里，怎么让一份循环体同时产出 AVX512BW / AVX-512F / AVX2 / SSE4.2 / 默认五个版本而不复制粘贴。作者先讲清楚向量化的原理与编译器为什么有时拒绝向量化，再逐层拆开 ClickHouse 的宏框架，最后给出三张真实性能报告。读完你能自己判断一段热点循环值不值得做 dispatch，也能照着这套宏在自己的项目里落地。

---

## 概述

本文要讲的是：向量化是怎么工作的、CPU dispatch 是什么、怎么找出适合做 CPU dispatch 优化的地方，以及我们在 ClickHouse 里是怎么用 CPU dispatch 的。

先说清楚问题。硬件厂商在不断给现代 CPU 的指令集加新指令，我们经常想用最新的指令做优化，其中最重要的是 [SIMD](https://en.wikipedia.org/wiki/Single_instruction,_multiple_data) 指令。但主要麻烦在兼容性：例如你的程序用 [AVX2](https://en.wikipedia.org/wiki/Advanced_Vector_Extensions#Advanced_Vector_Extensions_2) 指令集编译，而你的 CPU 只支持 [SSE4.2](https://en.wikipedia.org/wiki/SSE4#SSE4.2)，那跑起来就会收到非法指令信号（[SIGILL](https://en.wikipedia.org/wiki/Signal_(IPC)#SIGILL)）。

还有一点很重要：数据结构和算法可以专门围绕 SIMD 指令来设计，例如现代[整数压缩编解码器](https://onlinelibrary.wiley.com/doi/10.1002/spe.2203)；也可以事后移植到这类指令上，例如 [JSON 解析](https://arxiv.org/pdf/1902.08318.pdf)。

为了在提升性能的同时保持对老硬件的兼容，你代码中的一部分可以针对不同指令集分别编译，然后在运行时把执行分派给性能最好的那个版本。

本文所有示例都使用 clang-15 编译器。

## 向量化基础

向量化是一种优化：用向量运算代替标量运算来处理数据。现代 CPU 有专门的指令，让你通过 [SIMD](https://en.wikipedia.org/wiki/Single_instruction,_multiple_data) 指令以向量的方式处理数据。这类优化可以手工完成，编译器也可以做[自动向量化](https://en.wikipedia.org/wiki/Automatic_vectorization)。

来看下面这段示例代码：

```c++
void plus(int64_t * __restrict a, int64_t * __restrict b, int64_t * __restrict c, size_t size)
{
   for (size_t i = 0; i < size; ++i) {
       c[i] = b[i] + a[i];
   }
}
```

我们有一个 `plus` 函数，接受分别指向 `a`、`b`、`c` 三个数组的指针，以及这些数组的长度。它计算 `a` 与 `b` 数组对应元素之和，写入数组 `c`。

如果编译时用 `fno-unroll-loops` 选项关掉循环展开、并用 `-mavx2` 选项开启 AVX2 支持，会生成如下汇编：

```bash
$ /usr/bin/clang++-15 -mavx2 -fno-unroll-loops -O3 -S vectorization_example.cpp
```

```asm
# %bb.0:
	testq	%rcx, %rcx
	je	.LBB0_7
# %bb.1:
	cmpq	$4, %rcx
	jae	.LBB0_3
# %bb.2:
	xorl	%r8d, %r8d
	jmp	.LBB0_6
.LBB0_3:
	movq	%rcx, %r8
	andq	$-4, %r8
	xorl	%eax, %eax
	.p2align	4, 0x90
.LBB0_4:                                # =>This Inner Loop Header: Depth=1
	vmovdqu	(%rdi,%rax,8), %ymm0
	vpaddq	(%rsi,%rax,8), %ymm0, %ymm0
	vmovdqu	%ymm0, (%rdx,%rax,8)
	addq	$4, %rax
	cmpq	%rax, %r8
	jne	.LBB0_4
# %bb.5:
	cmpq	%rcx, %r8
	je	.LBB0_7
	.p2align	4, 0x90
.LBB0_6:                                # =>This Inner Loop Header: Depth=1
	movq	(%rdi,%r8,8), %rax
	addq	(%rsi,%r8,8), %rax
	movq	%rax, (%rdx,%r8,8)
	incq	%r8
	cmpq	%r8, %rcx
	jne	.LBB0_6
.LBB0_7:
	vzeroupper
	retq
```

最终汇编里有两个循环。一个是向量化循环，一次处理 4 个元素：

```asm
.LBB0_4:                                # =>This Inner Loop Header: Depth=1
	vmovdqu	(%rdi,%rax,8), %ymm0
	vpaddq	(%rsi,%rax,8), %ymm0, %ymm0
	vmovdqu	%ymm0, (%rdx,%rax,8)
	addq	$4, %rax
	cmpq	%rax, %r8
	jne	.LBB0_4
```

另一个是标量循环：

```asm
.LBB0_6:                                # =>This Inner Loop Header: Depth=1
	movq	(%rdi,%r8,8), %rax
	addq	(%rsi,%r8,8), %rax
	movq	%rax, (%rdx,%r8,8)
	incq	%r8
	cmpq	%r8, %rcx
	jne	.LBB0_6
```

函数汇编的开头有一段根据数组长度判断该走哪个循环的检查：

```asm
# %bb.1:
	cmpq	$4, %rcx
	jae	.LBB0_3
# %bb.2:
	xorl	%r8d, %r8d
	jmp	.LBB0_6
```

另外要注意 `vzeroupper` 指令。编译器插入它是为了避免混用 SSE 与 VEX AVX 指令带来的惩罚。相关细节可读 [Agner Fog《Optimizing subroutines in assembly language: An optimization guide for x86 platforms》13.2 节 Mixing VEX and SSE code](https://www.agner.org/optimize/)。

另一个要注意的是输入数组指针上的 `__restrict` 关键字。它[告诉编译器](https://en.wikipedia.org/wiki/Restrict)函数参数之间不互为别名，也就是说它们不指向重叠的内存区域。如果不指定 `__restrict`，编译器要么完全不向量化这个循环，要么只在函数开头做一次昂贵的[运行期检查](https://llvm.org/docs/Vectorizers.html#runtime-checks-of-pointers)确认数组确实不重叠之后才向量化。

此外，如果我们不带 `fno-unroll-loops` 编译这个例子并查看生成的循环，会发现编译器展开了向量化循环，现在一次处理 16 个元素。

```asm
.LBB0_4:                                # =>This Inner Loop Header: Depth=1
	vmovdqu	(%rdi,%rax,8), %ymm0
	vmovdqu	32(%rdi,%rax,8), %ymm1
	vmovdqu	64(%rdi,%rax,8), %ymm2
	vmovdqu	96(%rdi,%rax,8), %ymm3
	vpaddq	(%rsi,%rax,8), %ymm0, %ymm0
	vpaddq	32(%rsi,%rax,8), %ymm1, %ymm1
	vpaddq	64(%rsi,%rax,8), %ymm2, %ymm2
	vpaddq	96(%rsi,%rax,8), %ymm3, %ymm3
	vmovdqu	%ymm0, (%rdx,%rax,8)
	vmovdqu	%ymm1, 32(%rdx,%rax,8)
	vmovdqu	%ymm2, 64(%rdx,%rax,8)
	vmovdqu	%ymm3, 96(%rdx,%rax,8)
	addq	$16, %rax
	cmpq	%rax, %r8
	jne	.LBB0_4
```

有一个非常有用的工具，能帮你找出编译器在哪里做了、哪里没做向量化，省得你去读汇编。给 clang 加上 `-Rpass=loop-vectorize`、`-Rpass-missed=loop-vectorize` 和 `-Rpass-analysis=loop-vectorize` 选项即可。gcc 也有[类似选项](https://www.gnu.org/software/gcc/projects/tree-ssa/vectorization.html#using)。

用这些选项编译我们的例子，会得到如下输出：

```asm
$ /usr/bin/clang++-15 -mavx2 -Rpass=loop-vectorize -Rpass-missed=loop-vectorize -Rpass-analysis=loop-vectorize -O3

vectorization_example.cpp:7:5: remark: vectorized loop (vectorization width: 4, interleaved count: 4) [-Rpass=loop-vectorize]
    for (size_t i = 0; i < size; ++i) {
```

再看另一个例子：

```c++
class SumFunction
{
public:
    void sumIf(int64_t * values, int8_t * filter, size_t size);

    int64_t sum = 0;
};

void SumFunction::sumIf(int64_t * values, int8_t * filter, size_t size)
{
    for (size_t i = 0; i < size; ++i) {
        sum += filter[i] ? 0 : values[i];
    }
}
```

```none
/usr/bin/clang++-15 -mavx2 -O3 -Rpass-analysis=loop-vectorize -Rpass=loop-vectorize -Rpass-missed=loop-vectorize -c vectorization_example.cpp

...

vectorization_example.cpp:28:9: remark: loop not vectorized [-Rpass-missed=loop-vectorize]
        for (size_t i = 0; i < size; ++i) {
```

在编译器无法向量化的情况下，有两种可选做法：

1. 你可以尝试修改代码，让它可被向量化。在某些复杂场景下，可能需要重新设计数据的表示方式。强烈建议你读一遍 [LLVM 文档](https://llvm.org/docs/Vectorizers.html)和 [gcc 文档](https://www.gnu.org/software/gcc/projects/tree-ssa/vectorization.html)，它们能帮你理解自动向量化在什么情况下能做、什么情况下不能。
2. 你可以用 [intrinsics](https://www.intel.com/content/www/us/en/docs/intrinsics-guide/index.html) 手工向量化这个循环。这个方案不太受推荐，因为额外增加了维护负担。

要修好我们例子里的问题，需要在函数内部做一个局部累加：

```c++
class SumFunction
{
public:
    void sumIf(int64_t * values, int8_t * filter, size_t size);

    int64_t sum = 0;
};

void SumFunction::sumIf(int64_t * values, int8_t * filter, size_t size)
{
    int64_t local_sum = 0;

    for (size_t i = 0; i < size; ++i) {
        local_sum += filter[i] ? 0 : values[i];
    }

    sum += local_sum;
}
```

这样编译器就能向量化它了：

```
/usr/bin/clang++-15 -mavx2 -O3 -Rpass-analysis=loop-vectorize -Rpass=loop-vectorize -Rpass-missed=loop-vectorize -c vectorization_example.cpp

vectorization_example.cpp:31:5: remark: vectorized loop (vectorization width: 4, interleaved count: 4) [-Rpass=loop-vectorize]
    for (size_t i = 0; i < size; ++i) {
```

生成的汇编里，向量化循环长这样：

```asm
.LBB0_5:                                # =>This Inner Loop Header: Depth=1
	vmovd	(%rdx,%rax), %xmm5              # xmm5 = mem[0],zero,zero,zero
	vmovd	4(%rdx,%rax), %xmm6             # xmm6 = mem[0],zero,zero,zero
	vmovd	8(%rdx,%rax), %xmm7             # xmm7 = mem[0],zero,zero,zero
	vmovd	12(%rdx,%rax), %xmm1            # xmm1 = mem[0],zero,zero,zero
	vpcmpeqb	%xmm5, %xmm8, %xmm5
	vpmovsxbq	%xmm5, %ymm5
	vpcmpeqb	%xmm6, %xmm8, %xmm6
	vpmovsxbq	%xmm6, %ymm6
	vpcmpeqb	%xmm7, %xmm8, %xmm7
	vpmovsxbq	%xmm7, %ymm7
	vpcmpeqb	%xmm1, %xmm8, %xmm1
	vpmaskmovq	-96(%r8,%rax,8), %ymm5, %ymm5
	vpmovsxbq	%xmm1, %ymm1
	vpmaskmovq	-64(%r8,%rax,8), %ymm6, %ymm6
	vpaddq	%ymm0, %ymm5, %ymm0
	vpmaskmovq	-32(%r8,%rax,8), %ymm7, %ymm5
	vpaddq	%ymm2, %ymm6, %ymm2
	vpmaskmovq	(%r8,%rax,8), %ymm1, %ymm1
	vpaddq	%ymm3, %ymm5, %ymm3
	vpaddq	%ymm4, %ymm1, %ymm4
	addq	$16, %rax
	cmpq	%rax, %r9
	jne	.LBB0_5
```

## CPU Dispatch 基础

CPU dispatch 是一种技术：你的代码针对不同 CPU 特性编译出多个版本，运行时程序检测本机具备哪些 CPU 特性，并使用性能最好的那个版本。你最需要检查的指令集是 SSE4.2、AVX、AVX2 和 AVX-512。

要实现 CPU dispatch，首先得用 [CPUID](https://en.wikipedia.org/wiki/CPUID) 指令检查当前 CPU 是否支持某些特性。

你可以用内联汇编调用 `cpuid` 指令，也可以用定义了这些函数的 `cpuid.h` 头文件：

```c++
/* x86-64 uses %rbx as the base register, so preserve it. */
#define __cpuid(__leaf, __eax, __ebx, __ecx, __edx) \
   __asm("  xchgq  %%rbx,%q1\n" \
         "  cpuid\n" \
         "  xchgq  %%rbx,%q1" \
       : "=a"(__eax), "=r" (__ebx), "=c"(__ecx), "=d"(__edx) \
       : "0"(__leaf))

#define __cpuid_count(__leaf, __count, __eax, __ebx, __ecx, __edx) \
   __asm("  xchgq  %%rbx,%q1\n" \
         "  cpuid\n" \
         "  xchgq  %%rbx,%q1" \
       : "=a"(__eax), "=r" (__ebx), "=c"(__ecx), "=d"(__edx) \
       : "0"(__leaf), "2"(__count))
#endif
```

接下来要检查某个 CPU 特性是否被支持，你需要查 [Intel Software Optimization Reference Manual 第 5 章](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html)里对具体指令的说明。例如对 SSE4.2：

```c++
bool hasSSE42()
{
    uint32_t eax = 0;
    uint32_t ebx = 0;
    uint32_t ecx = 0;
    uint32_t edx = 0;

    __cpuid(0x1, eax, ebx, ecx, edx);

    return (ecx >> 20) & 1ul;
}
```

现在我们得用不同指令集来编译函数。在 `clang` 里有 [target](https://clang.llvm.org/docs/AttributeReference.html#target) 属性正好能做这件事。在 `gcc` 里有同样的[属性](https://gcc.gnu.org/onlinedocs/gcc-12.2.0/gcc/Function-Multiversioning.html#Function-Multiversioning)。例如：

```c++
void plusDefault(int64_t * __restrict a, int64_t * __restrict b, int64_t * __restrict c, size_t size)
{
    for (size_t i = 0; i < size; ++i) {
        c[i] = a[i] + b[i];
    }
}

__attribute__((target("sse,sse2,sse3,ssse3,sse4,avx,avx2")))
void plusAVX2(int64_t * __restrict a, int64_t * __restrict b, int64_t * __restrict c, size_t size)
{
    for (size_t i = 0; i < size; ++i) {
        c[i] = a[i] + b[i];
    }
}

__attribute__((target("sse,sse2,sse3,ssse3,sse4,avx,avx2,avx512f")))
void plusAVX512(int64_t * __restrict a, int64_t * __restrict b, int64_t * __restrict c, size_t size)
{
    for (size_t i = 0; i < size; ++i) {
        c[i] = a[i] + b[i];
    }
}
```

这个例子里，我们额外为 AVX2 和 AVX-512 编译了 `plus` 函数。从最终汇编可以确认编译器用 AVX2 向量化了 `plusAVX2` 的循环：

```asm
...

.globl	_Z8plusAVX2PlS_S_m              # -- Begin function _Z8plusAVX2PlS_S_m

...

.LBB4_4:                                # =>This Inner Loop Header: Depth=1
	vmovdqu	(%rsi,%rax,8), %ymm0
	vmovdqu	32(%rsi,%rax,8), %ymm1
	vmovdqu	64(%rsi,%rax,8), %ymm2
	vmovdqu	96(%rsi,%rax,8), %ymm3
	vpaddq	(%rdi,%rax,8), %ymm0, %ymm0
	vpaddq	32(%rdi,%rax,8), %ymm1, %ymm1
	vpaddq	64(%rdi,%rax,8), %ymm2, %ymm2
	vpaddq	96(%rdi,%rax,8), %ymm3, %ymm3
	vmovdqu	%ymm0, (%rdx,%rax,8)
	vmovdqu	%ymm1, 32(%rdx,%rax,8)
	vmovdqu	%ymm2, 64(%rdx,%rax,8)
	vmovdqu	%ymm3, 96(%rdx,%rax,8)
	addq	$16, %rax
	cmpq	%rax, %r8
	jne	.LBB4_4

...
```

而 `plusAVX512` 的向量化循环用了 AVX-512：

```asm
...

.globl	_Z10plusAVX512PlS_S_m    # -- Begin function _Z10plusAVX512PlS_S_m

...

.LBB5_4:    # =>This Inner Loop Header: Depth=1
	vmovdqu64	(%rsi,%rax,8), %zmm0
	vmovdqu64	64(%rsi,%rax,8), %zmm1
	vmovdqu64	128(%rsi,%rax,8), %zmm2
	vmovdqu64	192(%rsi,%rax,8), %zmm3
	vpaddq	(%rdi,%rax,8), %zmm0, %zmm0
	vpaddq	64(%rdi,%rax,8), %zmm1, %zmm1
	vpaddq	128(%rdi,%rax,8), %zmm2, %zmm2
	vpaddq	192(%rdi,%rax,8), %zmm3, %zmm3
	vmovdqu64	%zmm0, (%rdx,%rax,8)
	vmovdqu64	%zmm1, 64(%rdx,%rax,8)
	vmovdqu64	%zmm2, 128(%rdx,%rax,8)
	vmovdqu64	%zmm3, 192(%rdx,%rax,8)
	addq	$32, %rax
	cmpq	%rax, %r8
	jne	.LBB5_4

...
```

现在做 CPU dispatch 所需的一切都齐了：

```c++
void plus(int64_t * __restrict a, int64_t * __restrict b, int64_t * __restrict c, size_t size)
{
    if (hasAVX512()) {
        plusAVX512(a, b, c, size);
    } else if (hasAVX2()) {
        plusAVX2(a, b, c, size);
    } else {
        plusDefault(a, b, c, size);
    }
}
```

这个例子里我们造了一个 `plus` 函数，根据可用的指令集分派到具体实现。这种 CPU dispatch 方式也叫「每次调用都分派」（dispatch on each call）。其他方式可以读 [Agner Fog《Optimizing software in C++: An optimization guide for Windows, Linux and Mac platforms》13.1 CPU dispatch strategies](https://www.agner.org/optimize/)。

每次调用都分派是最灵活的方式，因为它能支持模板函数和类成员函数，也能根据运行时采集的某些统计信息来选择实现。唯一的缺点是分支判断，不过如果你的函数本身做很多工作，这点开销可以忽略。

{{< figure src="/images/posts/clickhouse/blog-0429-cpu-dispatch-in-clickhouse/01-flow.svg" caption="运行时 CPU dispatch 的分支路径：入口函数按 CPUID 检测结果逐级降级，同一份循环体被编译成 AVX-512 / AVX2 / SSE4.2 与默认等多个版本，只有最匹配的一支会被执行。" >}}

## CPU Dispatch 的优化位置

那么怎么找出可以应用 SIMD 优化的地方？

1. 如果你知道程序里哪些循环是热点，可以尝试对它们应用 CPU dispatch。
2. 如果你有性能测试，可以用 AVX、AVX2、AVX-512 分别编译程序，比对性能报告，找出程序里哪些地方可以通过 CPU dispatch 优化。

这种借助性能测试的技巧不只适用于 CPU dispatch，对许多其他有用的优化同样适用。核心思路是用不同配置（编译器、编译选项、库、内存分配器）编译代码，如果某些地方出现性能提升，你就可以手工优化它们。例如：

1. 尝试不同的分配器和不同的库。
2. 尝试不同的编译选项（循环展开、内联阈值）。
3. 在构建时启用 AVX/AVX2/AVX-512。

> 💡 **译注**：为什么「用不同配置各编译一遍再比对」比「直接读汇编找热点」更实用？因为编译器是否向量化、向量化得好不好，往往取决于一些不显眼的因素——`__restrict`、循环能否确定没有携带依赖、分支预测的形状。人肉判断这些的准确率很低，而让编译器自己产出性能差异，等于把「哪里值得优化」这个问题外包给了测量结果。这也是 ClickHouse 后续维护 dispatch 框架的方式：先用编译选项差异筛出候选点，再决定要不要为它写一套多版本实现。

## ClickHouse 中的 CPU Dispatch

> 我们要感谢 Dmitriy Kovalkov 的工作，他为 ClickHouse 添加了 [CPU dispatching 框架](https://github.com/ClickHouse/ClickHouse/pull/10058)。它是本文所述后续工作的基础。

先展示一下我们在 ClickHouse 里是怎么设计 dispatch 框架的。

```c++
enum class TargetArch : UInt32
{
    Default  = 0,         /// Without any additional compiler options.
    SSE42    = (1 << 0),  /// SSE4.2
    AVX      = (1 << 1),
    AVX2     = (1 << 2),
    AVX512F  = (1 << 3),
    AVX512BW    = (1 << 4),
    AVX512VBMI  = (1 << 5),
    AVX512VBMI2 = (1 << 6),
};

/// Runtime detection.
bool isArchSupported(TargetArch arch);
```

我们为目标的体系结构定义了 `TargetArch` 枚举，并在 `isArchSupported` 函数里使用前面已经讨论过的 CPUID 指令集检查。然后我们定义了一批 `BEGIN_INSTRUCTION_SET_SPECIFIC_CODE` 区段，把 target 属性应用到整个代码块。

例如，对 clang：

```c++
#   define BEGIN_AVX512F_SPECIFIC_CODE \
_Pragma("clang attribute push(__attribute__((target(\"sse,sse2,sse3,ssse3,sse4,\
    popcnt,avx,avx2, avx512f\"))), apply_to=function)")
\
#   define BEGIN_AVX2_SPECIFIC_CODE \
_Pragma("clang attribute push(__attribute__((target(\"sse,sse2,sse3,ssse3,sse4,\
    popcnt, avx,avx2\"))), apply_to=function)") \
\
#   define END_TARGET_SPECIFIC_CODE \
_Pragma("clang attribute pop")
```

接着为每个指令集定义一个独立的命名空间 `TargetSpecific::INSTRUCTION_SET`。下面是 AVX2 与 AVX512 的例子：

```c++
#define DECLARE_AVX2_SPECIFIC_CODE(...) \
BEGIN_AVX2_SPECIFIC_CODE \
namespace TargetSpecific::AVX2 { \
    DUMMY_FUNCTION_DEFINITION \
    using namespace DB::TargetSpecific::AVX2; \
    __VA_ARGS__ \
} \
END_TARGET_SPECIFIC_CODE

#define DECLARE_AVX512F_SPECIFIC_CODE(...) \
BEGIN_AVX512F_SPECIFIC_CODE \
namespace TargetSpecific::AVX512F { \
    DUMMY_FUNCTION_DEFINITION \
    using namespace DB::TargetSpecific::AVX512F; \
    __VA_ARGS__ \
} \
END_TARGET_SPECIFIC_CODE
```

用法如下：

```c++
DECLARE_DEFAULT_CODE (
    int funcImpl() {
        return 1;
    }
) // DECLARE_DEFAULT_CODE

DECLARE_AVX2_SPECIFIC_CODE (
    int funcImpl() {
        return 2;
    }
) // DECLARE_AVX2_SPECIFIC_CODE

/// Dispatcher function
int dispatchFunc() {
#if USE_MULTITARGET_CODE
    if (isArchSupported(TargetArch::AVX2))
        return TargetSpecific::AVX2::funcImpl();
#endif
    return TargetSpecific::Default::funcImpl();
}
```

上面这些例子对独立函数很好用，但遇到类成员函数就不行了，因为成员函数没法包进命名空间。对这种情况我们另有一套宏。我们需要在类成员函数名之前插入特定属性，并生成函数名不同的版本，理想情况下后缀形如 SSE42、AVX2、AVX512。

我们可以用 `MULTITARGET_FUNCTION_HEADER` 和 `MULTITARGET_FUNCTION_BODY` 宏把一个函数拆成函数头与函数体，然后把特定属性插到函数名之前。例如，对 AVX-512（BW）、AVX-512（F）、AVX2 和 SSE4.2 可以写成：

```c++
/// Function header
#define MULTITARGET_FUNCTION_HEADER(...) __VA_ARGS__

/// Function body
#define MULTITARGET_FUNCTION_BODY(...) __VA_ARGS__

#define MULTITARGET_FUNCTION_AVX512BW_AVX512F_AVX2_SSE42(FUNCTION_HEADER, name, FUNCTION_BODY) \
    FUNCTION_HEADER \
    \
    AVX512BW_FUNCTION_SPECIFIC_ATTRIBUTE \
    name##AVX512BW \
    FUNCTION_BODY \
    \
    FUNCTION_HEADER \
    \
    AVX512_FUNCTION_SPECIFIC_ATTRIBUTE \
    name##AVX512 \
    FUNCTION_BODY \
    \
    FUNCTION_HEADER \
    \
    AVX2_FUNCTION_SPECIFIC_ATTRIBUTE \
    name##AVX2 \
    FUNCTION_BODY \
    \
    FUNCTION_HEADER \
    \
    SSE42_FUNCTION_SPECIFIC_ATTRIBUTE \
    name##SSE42 \
    FUNCTION_BODY \
    \
    FUNCTION_HEADER \
    \
    name \
    FUNCTION_BODY \
```

我们在计算密集的地方使用 CPU dispatch，例如哈希、几何函数、字符串处理函数、随机数生成函数、一元函数和聚合函数。

以聚合函数为例看看我们怎么用它。在 ClickHouse 里，如果 `GROUP BY` 不带键，例如 `SELECT sum(value), avg(value) FROM test_table`，聚合函数会直接在批次上处理数据。对 `sum` 函数，有如下实现：

```c++
template <typename Value>
void NO_INLINE addManyImpl(const Value * __restrict ptr, size_t start, size_t end)
{
    ptr += start;
    size_t count = end - start;
    const auto * end_ptr = ptr + count;

    /// Loop
    T local_sum{};
    while (ptr < end_ptr)
    {
        Impl::add(local_sum, *ptr);
        ++ptr;
    }
    Impl::add(sum, local_sum);
}
```

把这个循环包进我们的 dispatch 框架之后，函数代码会变成这样：

```c++
MULTITARGET_FUNCTION_AVX512BW_AVX512F_AVX2_SSE42(
MULTITARGET_FUNCTION_HEADER(
template <typename Value>
void NO_SANITIZE_UNDEFINED NO_INLINE
), addManyImpl,
MULTITARGET_FUNCTION_BODY((const Value * __restrict ptr, size_t start, size_t end)
{
    ptr += start;
    size_t count = end - start;
    const auto * end_ptr = ptr + count;

    /// Loop
    T local_sum{};
    while (ptr < end_ptr)
    {
        Impl::add(local_sum, *ptr);
        ++ptr;
    }
    Impl::add(sum, local_sum);
}))
```

现在就可以根据当前可用的最快 CPU 指令集分派到正确的实现：

```c++
template <typename Value>
void NO_INLINE addMany(const Value * __restrict ptr, size_t start, size_t end)
{
#if USE_MULTITARGET_CODE
 if (isArchSupported(TargetArch::AVX512BW))
    {
        addManyImplAVX512BW(ptr, start, end);
        return;
    }
    else if (isArchSupported(TargetArch::AVX512F))
    {
        addManyImplAVX512F(ptr, start, end);
        return;
    }
    else if (isArchSupported(TargetArch::AVX2))
    {
        addManyImplAVX2(ptr, start, end);
        return;
    }
    else if (isArchSupported(TargetArch::SSE42))
    {
        addManyImplSSE42(ptr, start, end);
        return;
    }
#endif

    addManyImpl(ptr, start, end);
}
```

以下是这项优化生效后性能报告的一小部分：

|                              查询                               | 旧（秒） | 新（秒） | 加速(-)或减速(+)倍数 | 相对差异 (new - old) / old |
|:---------------------------------------------------------------:|:-------:|:-------:|:----------------------------------:|:-------------------------------------:|
| SELECT sum(toNullable(toUInt8(number))) FROM numbers(100000000) |  0.110  |  0.077  |               -1.428x              |                 -0.300                |
|            SELECT sum(number) FROM numbers(100000000)           |  0.044  |  0.035  |               -1.228x              |                 -0.185                |
|         SELECT sumOrNull(number) FROM numbers(100000000)        |  0.044  |  0.036  |               -1.226x              |                 -0.183                |
|            SELECT avg(number) FROM numbers(100000000)           |  0.416  |  0.341  |               -1.219x              |                 -0.180                |

总体而言，这类针对 `sum` 和 `avg` 聚合函数的优化带来 1.2–1.6 倍的性能提升。类似的优化也可以应用到其他聚合函数上。

再看看一元函数里的 CPU dispatch 优化：

```c++
template <typename A, typename Op>
struct UnaryOperationImpl
{
    using ResultType = typename Op::ResultType;
    using ColVecA = ColumnVectorOrDecimal<A>;
    using ColVecC = ColumnVectorOrDecimal<ResultType>
    using ArrayA = typename ColVecA::Container;
    using ArrayC = typename ColVecC::Container;

    static void vector(const ArrayA & a, ArrayC & c)
    {
        /// Loop Op::apply is template for operation
        size_t size = a.size();
        for (size_t i = 0; i < size; ++i)
            c[i] = Op::apply(a[i]);
    }

    static void constant(A a, ResultType & c)
    {
        c = Op::apply(a);
    }
};
```

例子里有一个循环，用 `Op::apply` 这个模板操作施加到数组 `a` 的元素上，并把结果写进数组 `c`。把这个循环包进 dispatch 框架后，循环代码会变成这样：

```c++
MULTITARGET_FUNCTION_WRAPPER_AVX2_SSE42(
MULTITARGET_FH(static void NO_INLINE),
vectorImpl,
MULTITARGET_FB((const ArrayA & a, ArrayC & c) /// NOLINT
{
    /// Loop Op::apply is template for operation
    size_t size = a.size();
    for (size_t i = 0; i < size; ++i)
        c[i] = Op::apply(a[i]);
}))
```

接下来要根据当前可用的 CPU 指令集分派到合适的函数：

```c++
static void NO_INLINE vector(const ArrayA & a, ArrayC & c)
{
#if USE_MULTITARGET_CODE
    if (isArchSupported(TargetArch::AVX2))
    {
        vectorImplAVX2(a, c);
        return;
    }
    else if (isArchSupported(TargetArch::SSE42))
    {
        vectorImplSSE42(a, c);
        return;
    }
#endif

    vectorImpl(a, c);
}
```

以下是这项优化生效后性能报告的一小部分：

|                             查询                             | 旧（秒） | 新（秒） | 加速(-)或减速(+)倍数 | 相对差异 (new - old) / old |
|:--------------------------------------------------------------:|:-------:|:-------:|:----------------------------------:|:-------------------------------------:|
| SELECT roundDuration(toInt32(number))) FROM numbers(100000000) |  1.632  |  0.229  |               -7.119x              |                 -0.860                |
|     SELECT intExp2(toInt32(number)) FROM numbers(100000000)    |  0.148  |  0.105  |               -1.413x              |                 -0.293                |
|   SELECT roundToExp2(toUInt8(number)) FROM numbers(100000000)  |  0.144  |  0.102  |               -1.41x               |                 -0.291                |

总体而言，这类针对一元函数的优化带来 1.15–2 倍的性能提升。对某些特定函数如 `roundDuration`，这类优化带来了 2–7 倍的性能提升。

## 小结

编译器可以用 SIMD 指令向量化哪怕复杂的循环。此外，你也可以手工向量化代码，或设计面向 SIMD 的算法。但最大的问题是：如果你想用现代指令集，程序或库的可移植性就可能下降。运行期 CPU 分派能帮你消除这个问题，代价是要把一部分代码针对不同体系结构编译多次。

你可以借助性能测试、用不同配置编译代码，来找出可提升性能的地方。对 CPU dispatch 优化，你可以用 AVX、AVX2、AVX512 编译代码，并在出现性能提升的地方手工应用 CPU dispatch。

在 ClickHouse 里，我们专门为这类优化设计了一个框架，并因此在很多地方提升了性能。

## 总结

- **问题本质是二选一**：AVX2 编译产物跑在只支持 SSE4.2 的机器上会 SIGILL，所以「用最新指令」和「兼容老硬件」只能靠多版本共存来解决，而不是靠编译期开关。
- **dispatch 的成本很低**：一次 CPUID 检测加一次分支判断，对本身工作量大的函数可以忽略。ClickHouse 选择「每次调用都分派」，正是因为它同时支持模板函数和类成员函数，还能按运行时统计动态选实现。
- **收益分布不均**：聚合函数 1.2–1.6 倍，一元函数 1.15–2 倍，但 `roundDuration` 这类函数能到 7 倍。是否值得为某个函数加一套多版本实现，要用性能测试来判断，别凭直觉。
- **先修代码再加 dispatch**：`SumFunction::sumIf` 那个例子说明，把累加变量改成局部变量就能让编译器自动向量化——这比手写 intrinsics 便宜得多。相反，缺 `__restrict` 会让编译器直接放弃向量化。
- **工程化的关键是宏**：`TargetArch` 枚举 + `BEGIN_*_SPECIFIC_CODE` 的 `_Pragma` push/pop 管理命名空间，`MULTITARGET_FUNCTION_*` 处理类成员函数，这样一份循环体可以生成五个版本而不用复制粘贴。
- **诊断靠 `-Rpass`**：`-Rpass=loop-vectorize`、`-Rpass-missed=loop-vectorize`、`-Rpass-analysis=loop-vectorize` 直接告诉你哪里向量化了、哪里没。gcc 有等价选项。
