# 推出 Grafana k6 Cloud for Education：一项帮助教学性能测试的免费计划

> 原文标题：Introducing Grafana k6 Cloud for Education, a free program to help teach performance testing
> 原文链接：https://grafana.com/blog/introducing-grafana-k6-cloud-for-education-a-free-program-to-help-teach-performance-testing/
> 发布日期：2022-02-17

---

## 核心要点

- Grafana Labs 推出 **k6 Cloud for Education** 计划，为讲授 k6 相关课程与工作坊的社区成员提供免费的 k6 Cloud 订阅。
- 订阅用途限于教学：备课与授课期间可用，覆盖压测基础设施管理、结果解读、分组与进度跟踪等 Cloud 能力。
- 申请流程是「填表 → 审核用途 → 为组织激活订阅」，仅面向教育场景做校验。
- 学员想自己跑云测试、看结果，需由讲师把其邮箱作为组织成员邀请进来，建议在开课前集中操作。
- 需注意：该计划现已停止，k6 官方建议改从 [k6 community page](https://k6.io/community/) 了解其他参与方式。

## 导读

性能测试课在很多高校和训练营里都有，但真正难的不是讲概念，而是给每个学员准备一套能跑压测、能看结果的环境——这件事的开销通常比备课本身还大。k6 Cloud for Education 就是针对这个痛点推出的一项免费计划：讲师申请到订阅后，把学员加进同一个组织，就能共享压测基础设施与结果视图。本文说明了这项计划的适用边界、申请流程和邀请学员的方式，以及当时正在筹备的 k6 workshop 教材。需要提醒的是，这项计划如今已不再提供，阅读时请把它当作一份历史记录。

---

> **更新**：k6 Cloud for Education 计划已不再提供。想了解参与 Grafana k6 的其他方式，请访问 [k6 社区页面](https://k6.io/community/)。

Grafana k6 是我们的开源工具，帮助你以[现代且对开发者友好的方式](https://k6.io/modern-load-testing-for-engineering-teams/)做性能测试，从而交付可靠的应用程序。

[性能测试](https://grafana.com/go/webinar/intro-to-load-testing-with-grafana-and-k6/?pg=blog&plcmt=body-txt)对很多人来说仍然陌生，但它并不是一个新话题。事实上，性能测试课程随处可见——甚至大学里也在开。

我们的热情之一，是与 Grafana k6 社区一起，把性能测试的最佳实践教给更多人。我们知道，准备一门课程需要投入相当大的精力，而为参与者搭好合适的环境本身就是可观的开销！因此，为了帮助教育工作者讲授性能测试，我们推出了 `Grafana k6 Cloud for Education`。

> 💡 **译注**：为什么这项计划瞄准的是「环境」而不是「教材」？因为压测和普通单元测试不同，它需要真实的负载发生器、足够长的运行时间和可观测的结果视图；学员在自己笔记本上跑，几百个虚拟用户的并发就会把本地机器压垮，测出来的数字也不可信。把负载放到 Cloud 上跑，是这个计划真正的价值点。

这项新的教育计划为社区成员提供免费的 `k6 Cloud` 订阅，适用于那些向学生或同行讲授 k6 课程与工作坊的人。该订阅的使用仅限于教育目的，且限于备课与授课期间。

对教师和参与者来说，拥有一个 k6 Cloud 账号可以帮助：

- 轻松管理测试基础设施
- 方便地解读性能结果
- 组织分组并跟踪进度
- 以及[更多能力](https://k6.io/docs/cloud/#cloud-features)

## **申请 k6 Cloud for Education 计划**

首先，我们需要确认用途确实是教育目的。前往 `Grafana k6 Cloud for Education page`，点击 `Apply Now` 按钮，然后在表单里提交你的申请。

我们审核并确认你的信息后，会为你的组织激活订阅。之后你就可以运行云测试来准备课程材料了。

如果你希望参与者能访问你的性能测试结果并自行运行云测试，把他们添加为你组织的成员即可。只需收集他们的邮箱，在课程开始前发出邀请就行！

## 接下来的计划

Grafana Labs 与 k6 致力于通过支持用户所需的系统与项目来为他们赋能，而教育是我们社区繁荣的关键要素。

目前，我们正在为社区准备一套完整的 Grafana k6 工作坊。[k6 workshop](https://github.com/grafana/k6-workshop) 将为教育工作者提供示例，说明如何用 k6 讲授性能测试，以及使用这个工具的最佳实践。我们的目标是让参与者快速获得动手经验。敬请期待！

---

## 总结

- **计划定位**：给讲授 k6 的教师和社区讲师一份免费的 k6 Cloud 订阅，解决「压测环境搭不起来」这个真实瓶颈。
- **适用边界**：只限教育用途、只限备课与授课期间；商业项目、生产压测不在覆盖范围内。
- **操作路径**：申请表单 → Grafana Labs 审核教育用途 → 为组织激活 → 讲师收集学员邮箱并邀请成员 → 学员即可跑云测试、看结果。
- **替代方案**：该计划已停止，现在应通过 [k6 社区页面](https://k6.io/community/)了解 k6 的其他上手与参与方式；k6 Cloud 本身仍是商业产品。
- 遗留价值是 [k6 workshop](https://github.com/grafana/k6-workshop) 仓库：即使计划关停，这套面向教学者的示例与最佳实践仍然可用。
