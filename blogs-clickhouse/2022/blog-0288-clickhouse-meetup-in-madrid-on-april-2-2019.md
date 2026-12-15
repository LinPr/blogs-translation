# 2019 年 4 月 2 日的马德里 ClickHouse Meetup

> 原文标题：ClickHouse Meetup in Madrid on April 2, 2019
> 原文链接：https://clickhouse.com/blog/clickhouse-meetup-in-madrid-on-april-2-2019
> 发布日期：2022-07-12
> 原文作者：ClickHouse Editor

---

## 核心要点

- 马德里这场 meetup 参会人数**远超一百人**，是当时欧盟范围内规模最大的一场 ClickHouse 社区活动。
- 参会者不只有马德里本地人，还有不少人专程长途赶来，讨论 ClickHouse 的使用场景与新特性。
- **Altinity 的 CTO Alexander Zaitsev 与 CEO Robert Hodges** 都到场演讲，后者从加州出发，是行程最远的一位。
- Yandex 的 Alexey Milovidov 介绍了近期特性进展与当前 roadmap。
- 生产案例有两个：Idealista 从"遗留"商业 DBMS 迁到 ClickHouse，并在 SQL 里直接做 **CatBoost** 模型推理；Corunet 用 ClickHouse 单机就完成了稠密模型训练所需的数据准备。

## 导读

这是一份 2019 年社区活动的现场记录，篇幅不长，但信息密度在于它展示了 ClickHouse 早期生态的样子：Yandex 讲路线图、Altinity 讲入门、西班牙本地公司在生产上用它。最有价值的两处细节是 Idealista 把 CatBoost 推理直接写进 ClickHouse SQL 查询、以及 Corunet 用单台服务器完成建模前的数据准备——这两个用法在 2019 年都还相当新鲜。想了解 ClickHouse 社区是怎么从"Yandex 内部项目"长成"有线下聚会和第三方咨询公司"的生态，这篇是很好的切片。

---

马德里 ClickHouse Meetup 大概是当时欧盟范围内规模最大的一场，参会者远超一百人。和往常一样，我们见到的不仅是工作、生活在马德里本地的人，也有不少人长途跋涉赶来参加活动，聊 ClickHouse 的使用场景、了解新的和即将到来的特性。

开场致辞由 [Javi Santana](https://twitter.com/javisantana) 完成。正是他亲自把所有参与者聚到一起，并落实了 Google Campus for Startups 提供的场地，这场活动才得以举办：
![2019-meetup-madrid-april-1.jpeg](https://clickhouse.com/uploads/2019_meetup_madrid_april_1_9405cdaced.jpeg)

Altinity 的 CTO Alexander Zaitsev 为那些刚开始用 ClickHouse、或者只是考虑将来要用的人做了一场入门介绍（[幻灯片](https://www.slideshare.net/Altinity/clickhouse-introduction-by-alexander-zaitsev-altinity-cto)）：
![2019-meetup-madrid-april-2.jpeg](https://clickhouse.com/uploads/2019_meetup_madrid_april_2_652217363a.jpeg)

Altinity 的 CEO Robert Hodges 大概是行程最远的一位参会者，因为他常驻加州。他也把[对这场活动的感想发在了 Altinity 博客上](https://www.altinity.com/blog/2019/4/9/madrid-clickhouse-meetup-summary)。

来自 Yandex 的 Alexey Milovidov 展示了 ClickHouse 特性的近期进展，并简要带听众过了一遍当前的 roadmap（[幻灯片](https://presentations.clickhouse.com/meetup21/new_features/)）：
![2019-meetup-madrid-april-3.jpeg](https://clickhouse.com/uploads/2019_meetup_madrid_april_3_a66019912c.jpeg)

来自 Idealista 的 Iago Enriquez 讲了他们从"遗留"商业 DBMS 迁移到 ClickHouse 的过程。这是我们第一次听人说，有人在生产环境里同时使用 Yandex 的两个旗舰开源产品。他们在 ClickHouse 的 SQL 查询里直接做 [CatBoost](https://catboost.ai/) 模型推理，用来补全源数据的不完整之处。遗憾的是，Iago 这场演讲的幻灯片未获准公开。
![2019-meetup-madrid-april-4.jpeg](https://clickhouse.com/uploads/2019_meetup_madrid_april_4_7d52c2fa27.jpeg)

来自 Corunet 的 David Pardo Villaverde 讲了他们如何用 ClickHouse 为某个客户准备稠密模型生成所需的数据。在一台服务器上，这件事花的时间相当短。他结论里有一句有趣的引用："如果我不是已经结婚了，我会娶它！\[ClickHouse\]"（[幻灯片](https://presentations.clickhouse.com/meetup21/predictive_models.pdf)）：
![2019-meetup-madrid-april-5.jpeg](https://clickhouse.com/uploads/2019_meetup_madrid_april_5_d7db725501.jpeg)

活动的闭幕演讲由来自 Adjust Gmbh 的 Murat Kabilov 带来，他演示了自己的开源项目 [pg2ch](https://github.com/mkabilov/pg2ch)，它可以把数据从 PostgreSQL 实时同步到 ClickHouse（[幻灯片](https://presentations.clickhouse.com/meetup21/postgres_to_clickhouse.pdf)）。
![2019-meetup-madrid-april-6.jpeg](https://clickhouse.com/uploads/2019_meetup_madrid_april_6_5caee7eb50.jpeg)

## 总结

- **这是 ClickHouse 生态成型期的一张快照**：Yandex 讲 roadmap、Altinity 做入门培训、本地公司贡献生产案例，三方角色已经清晰。三年后 ClickHouse 独立成公司、Altinity 成为主要商业支持方，这场活动的分工就是雏形。
- **两个生产案例都指向"用 SQL 直接做机器学习"**。Idealista 在查询里跑 CatBoost 推理补全缺失数据，Corunet 用单机准备稠密模型训练数据——共同点是省掉了"导出到 Python 再算"这一步，减少数据搬运。
- **`pg2ch` 这类第三方工具的出现是个信号**：用户开始有"把 OLTP 数据实时搬进 ClickHouse"的刚需，而官方当时还没有托管 CDC。今天 ClickPipes 的 Postgres CDC 就是这条需求的正式答案。
- **活动本身的信息价值有限**：这是一篇现场报道，不含技术细节，幻灯片链接才是真正可看的内容。想深入的话应该顺着 slides 与 Altinity 的会后总结去读。

> 💡 **译注**：为什么"在 ClickHouse 的 SQL 里跑 CatBoost 推理"值得单独提一句？2019 年时，机器学习推理的标准做法是把数据从数据库导出到 Python 进程里调模型，再把结果写回。这套流程的问题在于数据搬运成本——补全一批缺失字段可能要来回搬几十 GB。ClickHouse 提供 `catboostEvaluate` 这类模型求值函数，让推理变成查询里的一个表达式，数据不出库就能算出结果。Idealista 的案例之所以被认为是"第一次听说"，是因为它证明了这条路径在生产上可行，而不只是 demo。
