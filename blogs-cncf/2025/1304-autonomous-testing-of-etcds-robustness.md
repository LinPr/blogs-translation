# etcd 的自主化健壮性测试

> 原文标题：Autonomous testing of etcd’s robustness
> 原文链接：https://www.cncf.io/blog/2025/09/25/autonomous-testing-of-etcds-robustness/
> 发布日期：2025-09-25

---

## 核心要点

- etcd 团队把 Antithesis 的确定性仿真平台接进健壮性测试流程，在 3 节点与 1 节点集群上累计跑了 **830 小时** wall-clock，等效模拟了 **4.5 年**的真实使用量。
- 这轮测试找出了 etcd 全部已知 bug（作为「Brown M&M」基准集），证明「随机健壮性测试 + 确定性仿真」的组合确实能抓到回归。
- 顺带发现一个影响**所有稳定版本**的关键 watch bug：对未来 revision 建立 watch 时可能收到旧事件/旧通知，已在 **3.6.2** 修复。
- 测试反向暴露了 etcd 自己工具的缺陷：健壮性测试里的线性一致性（linearizability）检查模型有误，main 分支的测试已修正。
- 主开发分支上的新发现：两个 Medium 的 watch 语义错误（同一 issue #20221 的两种表现）已在 **3.6.2** 修复，另一个 Low 的 `db page` 断言 panic（#20271）仍 Open。
- 方法论的差异在于「可复现」：确定性超管（deterministic hypervisor）接管了网络、线程调度与系统时钟，任何发现的 bug 都能被完美重放。

## 导读

这篇文章由 Kubernetes/etcd 维护者 Marek Siarkowicz 执笔，讲 etcd 团队如何把「自主测试（Autonomous Testing）」引入发布质量保障。背景是 v3.5 之后社区对 etcd 正确性的信任一度受损，团队先自研了健壮性测试框架，再接入 Antithesis 的确定性仿真平台，把测试从「写死预期结果的场景用例」换成「声明必须永真、然后主动去打破它」。结果是一轮 830 小时的仿真跑出了包括一个全版本通用 watch bug 在内的多项发现，也反向修好了 etcd 自己的校验器。如果你在维护有状态分布式系统，文中「为什么必须确定性」和「性质（property）怎么写」这两段是最有迁移价值的部分。

---

作为包括 Kubernetes 在内的众多生产系统的关键组件，etcd 项目的首要优先级是可靠性。要保证一致性与数据安全，项目贡献者必须持续改进测试方法。本文介绍我们如何使用先进的仿真测试来发现隐蔽 bug、验证发布的健壮性，并提升我们对 etcd 稳定性的信心。我们会分享关键发现，以及这些发现如何改进了 etcd。

## **强化 etcd 的健壮性测试**

许多关键软件系统依赖 etcd 的正确性与一致性，其中最著名的是作为 Kubernetes 的主数据存储。在 v3.5 发布后出现一些问题之后，etcd 维护者开发了一套新的[健壮性测试框架](https://github.com/etcd-io/etcd/issues/14045)，以便更好地在各种故障场景下测试正确性。为了进一步增强测试能力，我们又把 [Antithesis](https://antithesis.com/) 的确定性仿真测试平台集成进了工作流。

这个平台的运行方式是：把整个 etcd 集群跑在一个确定性超管（deterministic hypervisor）里。这个特殊环境让测试软件能够完全控制每一个非确定性的来源，比如网络行为、线程调度和系统时钟。这意味着它发现的任何 bug 都可以被完美、可靠地复现。

{{< figure src="/images/posts/cncf/1304-autonomous-testing-of-etcds-robustness/01-architecture.svg"
    caption="测试架构：确定性超管接管网络、线程调度与系统时钟，etcd 集群整条跑在仿真环境内，故障注入与不变量断言都由平台统一调度。" >}}

在这种模拟环境里，测试方法也脱离了传统的场景式测试。它不再用命令式的方式为某一个特定结果写严格断言，而是使用对系统行为的声明式、基于性质的断言（property-based assertions）。这些性质是关于系统的高层不变量，必须永远成立。例如「数据一致性永不被破坏」，或者「watch 事件永不被丢弃」。

接着，平台并不把这些性质当作被动检查项，而是当作要被打破的目标。它把自动探索与定向故障注入结合起来，主动搜索那个能导致性质被违反的精确事件与故障序列。正是这种对违规的主动搜索，让平台能发现由复杂因素组合引发的隐蔽 bug。Antithesis 把这种方法称为自主测试（Autonomous Testing）。

> 💡 **译注**：这里的关键不是「仿真」而是「确定性」。分布式系统的 bug 往往由线程调度与网络时序的某个特定交错触发，在真实机器上跑一百次可能一次都复现不出来——抓到了也等于没抓到，因为无法定位。确定性超管记录并回放每一次调度决策，等价于给整次运行装了一个可倒带的录放机，所以「发现」和「能复现」是同一件事。这也是为什么作者说原框架像蒙着眼扔飞镖：能中，但中在哪不知道。

{{< figure src="/images/posts/cncf/1304-autonomous-testing-of-etcds-robustness/02-autonomous-loop.svg"
    caption="自主测试的循环：声明不变量后，平台主动探索时序并定向注入故障，一旦打破不变量即可确定性复现，再缩减成回归用例回到起点。" >}}

这套做法建立在 etcd 既有的健壮性测试之上，后者同样使用了基于性质的方法。但如果没有确定性环境和自动探索，原框架就像蒙着眼睛扔飞镖、指望正中靶心：bug 也许会被发现，但过程严重依赖随机运气，而且难以复现。Antithesis 的确定性仿真与主动探索摘掉了眼罩，让搜索 bug 变成系统化、可复现的过程。

## **我们如何测试**

这次测试工作的目标是：

1. **验证 etcd v3.6 的健壮性。**
2. **通过发现并修复 bug 来提升 etcd 的软件质量。**
3. **用自主测试增强我们现有的测试框架。**

我们把既有的健壮性测试跑在 Antithesis 仿真平台上，用 3 节点和 1 节点的 etcd 集群面对各种故障，包括：

- **网络故障：** 延迟、拥塞和分区。
- **容器级故障：** 线程暂停、杀进程、时钟抖动和 CPU 限流。

我们既测试了已知存在 bug 的 etcd 旧版本（用来验证测试方法本身有效），也测试了各个稳定发布版（3.4、3.5、3.6）和主开发分支。总计我们跑了 830 小时的 wall-clock 测试，模拟了 4.5 年的使用量。

## **我们发现了什么**

结果令人印象深刻。仿真测试不仅找到了我们用作基准的全部已知 bug，还在主开发分支上发现了若干个新问题。

以下是部分关键发现：

- **发现了一个关键的 watch bug**，而这是我们既有测试漏掉的。该 bug 存在于 etcd 的所有稳定发布版本中。
- **全部已知 bug 均被找到**，这让我们对「组合测试方法能发现回归」这件事有了信心。
- **我们自己的测试也得到了改进**——它揭示了我们的线性一致性检查器模型存在缺陷。

### **主开发分支上的问题**

| **描述** | **报告链接** | **状态** | **影响** | **详情** |
| --- | --- | --- | --- | --- |
| [对未来 revision 的 watch 可能收到旧事件](https://github.com/etcd-io/etcd/issues/20221) | [Triage Report](https://linuxfoundation.antithesis.com/report/LAbnx9WBHxp0BPeEDSFrTxl3/798H3lSB7pQb6x2LYB65zGlNhM_OmxZAza0PfRbjpQo.html?auth=v2.public.eyJzY29wZSI6eyJSZXBvcnRTY29wZVYxIjp7ImFzc2V0IjoiNzk4SDNsU0I3cFFiNngyTFlCNjV6R2xOaE1fT214WkF6YTBQZlJianBRby5odG1sIiwicmVwb3J0X2lkIjoiTEFibng5V0JIeHAwQlBlRURTRnJUeGwzIn19LCJuYmYiOiIyMDI1LTA3LTAyVDA2OjI2OjA5Ljc5MjM0NTQ2OVoifaf6ZskL_GQSGDCZ7ESxV5SbygmAq_NiZZ9Oj2wcMnFOZlEjL5QEfgxM1zjSkF20PrjCjrmKzr4U7fJVJOPT3Qo#/run/e3a65c762111a06ab412abbdec1e3a73-32-6/finding/984b7ce364030642155dcd71d492711c9f9f73a9) | 已在 3.6.2 修复（[#20281](https://github.com/etcd-io/etcd/pull/20281)） | 中 | Antithesis 发现的新 bug |
| [对未来 revision 的 watch 可能收到旧通知](https://github.com/etcd-io/etcd/issues/20221) | [Triage Report](https://linuxfoundation.antithesis.com/report/UZjUP_KGxboJepL7k1q_8pa4/ZqL0Vt9a7YESiiBmGecPMkBP8YgM1IwlTZJ4dcYjmZ8.html?auth=v2.public.eyJuYmYiOiIyMDI1LTA2LTI1VDAzOjE4OjIzLjM4MDU2MDQwMFoiLCJzY29wZSI6eyJSZXBvcnRTY29wZVYxIjp7ImFzc2V0IjoiWnFMMFZ0OWE3WUVTaWlCbUdlY1BNa0JQOFlnTTFJd2xUWko0ZGNZam1aOC5odG1sIiwicmVwb3J0X2lkIjoiVVpqVVBfS0d4Ym9KZXBMN2sxcV84cGE0In19feIAsYO4-UIigcL4eMu7QUqA6XFbCU3Hnw7BeyZW06o9x11mFqleHbSbRWdIcLdTH2Xzx42DXNB7dBqYq25Ujg4#/run/e35cadd61e2b01c494095b06141fcc8b-32-6/finding/984b7ce364030642155dcd71d492711c9f9f73a9) | 已在 3.6.2 修复（[#20221](https://github.com/etcd-io/etcd/issues/20221)） | 中 | Antithesis 与健壮性测试共同发现的新 bug |
| [短时间内收到两份快照时 panic](https://github.com/etcd-io/etcd/issues/18055) | [Triage Report](https://linuxfoundation.antithesis.com/report/HqTiW-VhiXU25CCPP8vkSUPB/3Q73gnvlcEpEb6XVWcl4H3qTOnXZ7pFAdkpbpHr8mMI.html?auth=v2.public.eyJzY29wZSI6eyJSZXBvcnRTY29wZVYxIjp7ImFzc2V0IjoiM1E3M2dudmxjRXBFYjZYVldjbDRIM3FUT25YWjdwRkFka3BicEhyOG1NSS5odG1sIiwicmVwb3J0X2lkIjoiSHFUaVctVmhpWFUyNUNDUFA4dmtTVVBCIn19LCJuYmYiOiIyMDI1LTA2LTA2VDAxOjA5OjE5Ljc1MDg1NDI2NVoifW8RMYqVcS2V3idTzyvalEO2SnPqycds-Cn710lY-wlfqYPe1MAb2U0R2wEKVwPtSsr79WcnR8yYCyZyCQNqhAc#/run/31f74082d85b5ffdaf9f34ed37480bbd-32-6/finding/138fa550c81efa6efc7170191b75c4a22caea51f) | Open | 低 | 此前由健壮性测试发现 |
| [db page 期望为 5 时发生 panic](https://github.com/etcd-io/etcd/issues/20271) | [Triage Report](https://linuxfoundation.antithesis.com/report/G-9rIjiZJiwodTEN5avQ7wgK/u_uFsWOwZSxS5mOmbEprwMUijNhsWdV6mfde_CT-y4k.html?auth=v2.public.eyJuYmYiOiIyMDI1LTA3LTAzVDA3OjMxOjUyLjQzMzQ2ODk3NFoiLCJzY29wZSI6eyJSZXBvcnRTY29wZVYxIjp7ImFzc2V0IjoidV91RnNXT3daU3hTNW1PbWJFcHJ3TVVpak5oc1dkVjZtZmRlX0NULXk0ay5odG1sIiwicmVwb3J0X2lkIjoiRy05cklqaVpKaXdvZFRFTjVhdlE3d2dLIn19fUHU0wnVRoDtfilwOCROUiDTtcOlIZkrVaddCqjorH3utgcIEPIzlsrMAJGXFC6NTZMneLqAWWU_lq-9prD_tQc#/run/9088730ba7972869a3e2b68b66708b55-32-6/finding/b9cbdf1bc8bd74cab1388e30ebdbf0b37c6f1420) | Open | 低 | Antithesis 发现的新 bug |
| [基于 watch 响应的操作时间不正确](https://github.com/etcd-io/etcd/issues/19998) | [Triage Report](https://linuxfoundation.antithesis.com/report/IVzVnBQKQ0aInboRbRdsVDIE/xlfYJ3eyHooIxRJqHjimRYPrnttrULyr8PqOfRD0pS8.html?auth=v2.public.eyJuYmYiOiIyMDI1LTA1LTIxVDA5OjMzOjUzLjcyODgwNTA4MVoiLCJzY29wZSI6eyJSZXBvcnRTY29wZVYxIjp7ImFzc2V0IjoieGxmWUozZXlIb29JeFJKcUhqaW1SWVBybnR0clVMeXI4UHFPZlJEMHBTOC5odG1sIiwicmVwb3J0X2lkIjoiSVZ6Vm5CUUtRMGFJbmJvUmJSZHNWRElFIn19fc8p5s8qWPm5KxSC8oqMFj8HzTze7dxXhyPVt3l-GLwxSHIsuAIk1-2W7tgrh9mNXpZkFRhedvGSYNyhZ272kAo#/run/2e0ec6758e3603c3e4f5fd43dd26ffab-31-8/finding/5a95b2983bca202814eaa6a3fe594910a72cd2c6) | 已在 main 分支修复测试（[#19998](https://github.com/etcd-io/etcd/issues/19998)） | 低 | 健壮性测试自身的 bug，由 Antithesis 发现 |

### **已知问题**

Antithesis 还成功在旧版本中找出并复现了这些已知问题——也就是 etcd 维护者设下的「[Brown M&M](https://www.safetydimensions.com.au/van-halen/)」检验集。

| **描述** | **报告链接** |
| --- | --- |
| [删除时 compaction 会导致 watch 丢事件](https://github.com/etcd-io/etcd/issues/18089) | [Triage Report](https://linuxfoundation.antithesis.com/report/eYAhUOXW751VmJwPvGPa6R52/SFgfiy4PFXUGW5JkKt-uOnLFUVk9ZDIxFNQDRIS-eLE.html?auth=v2.public.eyJuYmYiOiIyMDI1LTA2LTAyVDIxOjI5OjMwLjAxNjk5OTQ5NloiLCJzY29wZSI6eyJSZXBvcnRTY29wZVYxIjp7ImFzc2V0IjoiU0ZnZml5NFBGWFVHVzVKa0t0LXVPbkxGVVZrOVpESXhGTlFEUklTLWVMRS5odG1sIiwicmVwb3J0X2lkIjoiZVlBaFVPWFc3NTFWbUp3UHZHUGE2UjUyIn19feadk3puhf0lkOv5k8GN_uQ74jb64WhykomO8nUZVBbUqRC-dLOnb7ENYLEjLW_rConu9ADWMFK_WVX7_zpX-wE#/run/6f713ca33a385cfa6d1987f125cbd951-31-8/finding/984b7ce364030642155dcd71d492711c9f9f73a9) |
| [compaction 期间崩溃导致 revision 回退](https://github.com/etcd-io/etcd/issues/17780) | [Triage Report](https://linuxfoundation.antithesis.com/report/aRbi2JR9dqoXK2xvN-DfZi9S/r4GRi-BLXj6-kpaqz5fo8j8W-qUV1diKw6_x8vonLNk.html?auth=v2.public.eyJuYmYiOiIyMDI1LTA2LTAyVDIxOjMyOjQ5LjU1OTQ3Nzg2MFoiLCJzY29wZSI6eyJSZXBvcnRTY29wZVYxIjp7ImFzc2V0IjoicjRHUmktQkxYajYta3BhcXo1Zm84ajhXLXFVVjFkaUt3Nl94OHZvbkxOay5odG1sIiwicmVwb3J0X2lkIjoiYVJiaTJKUjlkcW9YSzJ4dk4tRGZaaTlTIn19fR5EmgiseZ02ngQHRC5uYXTIekPT7Z9Ta903abbN1xq-t2XYheG4YSlJFDdRIfyMpKKclB_uZGQOPd2kXKeutwM#/run/6a08b1cd0efe3d19b9bd89c6815e84e4-31-8/finding/5a95b2983bca202814eaa6a3fe594910a72cd2c6) |
| [watch 进度通知与流不同步](https://github.com/etcd-io/etcd/issues/15220) | [Triage Report](https://linuxfoundation.antithesis.com/report/ymTYOGwzB-UwlmrjT8VrC_Kn/Y-D2b7S_BKdIl67UqZtXafn0xPhbRulSZVQvPqsBZak.html?auth=v2.public.eyJuYmYiOiIyMDI1LTA1LTI5VDEyOjAyOjIzLjUzMTc3MTg2MloiLCJzY29wZSI6eyJSZXBvcnRTY29wZVYxIjp7ImFzc2V0IjoiWS1EMmI3U19CS2RJbDY3VXFadFhhZm4weFBoYlJ1bFNaVlF2UHFzQlphay5odG1sIiwicmVwb3J0X2lkIjoieW1UWU9Hd3pCLVV3bG1yalQ4VnJDX0tuIn19fRmIEwPnKRaq1qnN9tKlGw0m--zs7uFUMMi3AaZM_Kz6Uy0IzsO-af3D1DDBFzSyclF13rqyjI-3ki2d9ufDNQk#/run/fa475411ad6b37641065963bc37b5dd4-31-8/finding/984b7ce364030642155dcd71d492711c9f9f73a9) |
| [defrag 期间崩溃导致 revision 不一致](https://github.com/etcd-io/etcd/pull/14685) | [Triage Report](https://linuxfoundation.antithesis.com/report/kuUVd-WEW4jkcEp7Uzsh-649/doX_RaZAkZxIOxxBn51bdhfjFzrV5ipnJYAQUAT2454.html?auth=v2.public.eyJuYmYiOiIyMDI1LTA2LTE5VDAxOjM3OjAxLjYyODQzMjM4OVoiLCJzY29wZSI6eyJSZXBvcnRTY29wZVYxIjp7ImFzc2V0IjoiZG9YX1JhWkFrWnhJT3h4Qm41MWJkaGZqRnpyVjVpcG5KWUFRVUFUMjQ1NC5odG1sIiwicmVwb3J0X2lkIjoia3VVVmQtV0VXNGprY0VwN1V6c2gtNjQ5In19fW1TcMbQfba6iffW4KX_yGOjmwg2qHbRsqzxhJOh8ywc6fxgJa8Lemw1ShkuhQs3caqWHlEEojyAEMVjlLPK4Ac#/run/8b12e3b98a5b206e30c5d0067746083e-32-6/finding/5a95b2983bca202814eaa6a3fe594910a72cd2c6) |
| [Watchable runlock bug](https://github.com/etcd-io/etcd/pull/13505) | [Triage Report](https://linuxfoundation.antithesis.com/report/6zkMqkEjjJuinArwLZTkJehM/7h42qHA5soBgxYPsMiDa4dSbA-O_g2SL9vkJqxvGON8.html?auth=v2.public.eyJzY29wZSI6eyJSZXBvcnRTY29wZVYxIjp7ImFzc2V0IjoiN2g0MnFIQTVzb0JneFlQc01pRGE0ZFNiQS1PX2cyU0w5dmtKcXh2R09OOC5odG1sIiwicmVwb3J0X2lkIjoiNnprTXFrRWpqSnVpbkFyd0xaVGtKZWhNIn19LCJuYmYiOiIyMDI1LTA1LTMwVDAwOjUyOjM2LjUwMjc3MTMyNFoifSYHsw1ZLCSfxME2keN58uGgi2yHTLvlg5_mFLkmePovjDjan-8SH72WdrmeWc4OMoRR-F3Pmi9UkU546_rtkgI#/run/8b82751143d9baaf98535089301d7af4-31-8/finding/984b7ce364030642155dcd71d492711c9f9f73a9) |

> 💡 **译注**：所谓「Brown M&M」是演出行业的典故：Van Halen 的巡演合同里埋了一条后台必须备一碗 M&M 豆且不能有棕色豆的条款，看着像耍大牌，实际是快速检验主办方有没有逐条读完技术需求——发现棕豆就说明整份 rider 可能都没看。这里等于是给测试方法设一个已知答案集：如果连这些旧 bug 都复现不出来，说明平台本身不可信，后面「新发现」也就不必当真。

## **结论**

把这套先进的仿真测试集成进开发流程是成功的。它让我们发现并修复了关键 bug，改进了既有的测试框架，也提升了我们对 etcd 可靠性的信心。我们会继续利用这项技术，确保 etcd 始终是社区可以信赖、稳定可靠的分布式键值存储。

## 总结

- **确定性是这套方法的地基。** 分布式系统的 bug 藏在线程调度与网络时序的特定交错里，只有确定性超管能保证「发现即可复现」，否则再多发现也无法定位。
- **断言从「某个用例的预期结果」升级为「永不违反的不变量」。** 「数据一致性永不破坏」「watch 事件永不丢失」这类性质写起来更省事，覆盖面也更宽，代价是需要平台主动去搜索破坏路径。
- **旧 bug 是测试方法的校准器。** 先用 3.4/3.5 等已知有问题的版本验证平台有效性，再用它去测 main 分支，避免把「没测出问题」误读为「没有问题」。
- **测试基础设施自身也需要被测。** 这轮最大的副产物之一是发现 etcd 自研健壮性测试的线性一致性检查器建模有误——工具错了，后面所有结论都会跟着错。
- **发现分布值得一提：** 两个 Medium 的 watch 语义错误是同一个 issue（#20221）的两种表现，且落在「对所有稳定版本成立」的路径上，说明长期存在的语义边界比崩溃类问题更隐蔽；另一个新发现的 `db page` panic（#20271）影响为 Low、至今 Open，属于边角。
- 一句话概括：etcd 把「碰运气的压力测试」换成了「可复现的、以打破不变量为目标的自动搜索」，这是有状态基础设施项目质量保障可以照搬的范式。
