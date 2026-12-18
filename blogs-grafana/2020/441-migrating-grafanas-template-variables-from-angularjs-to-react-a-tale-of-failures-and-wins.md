# 把 Grafana 的模板变量从 AngularJS 迁到 React：一次失败与收获并存的历险

> 原文标题：Migrating Grafana’s template variables from AngularJS to React: A tale of failures and wins
> 原文链接：https://grafana.com/blog/migrating-grafanas-template-variables-from-angularjs-to-react-a-tale-of-failures-and-wins/
> 发布日期：2020-06-23

---

## 核心要点

- Grafana 用 AngularJS 写成，转向 React 的迁移已经持续约两年，模板变量系统是最后一块难啃的骨头。
- 前两次尝试都失败：第一次用 getter/setter 把状态偷偷代理进 Redux，作者自己都觉得这像 hack；第二次自上而下只迁 `query` 一种变量类型，花了近一个月才发现跨栈双向通知与变量依赖成环无解。
- 最终方案是把新系统做成一套独立的 React/Redux 实现，用 feature toggle 整体切换，不再与 Angular 混跑；不到一个月完成。
- 收益是把逻辑从 UI 移进 thunk 与 reducer，测试覆盖率上升、状态集中，也给以后在 Grafana 其他位置复用变量系统铺了路。
- 遗留问题：插件生态访问变量状态没有明确接口，`TemplateSrv` 至今仍是新旧两套设计的混合体。

## 导读

这是一篇工程复盘：当一个横跨整个前端的状态系统要从 AngularJS 迁到 React/Redux 时，怎么切才不会把整个产品卡死。作者试了三次才成功，中间两次的失败原因非常具体——一次是「用 getter/setter 假装状态还在原地」，一次是「只迁一种变量类型，让新旧两套系统必须互相通知」。真正的转折点是放弃混跑，改用 feature toggle 让新系统整体接管。读完你能拿走三条经验：复杂系统的局部迁移极难、新功能藏在开关后面能救命、以及迁移最大的阻力往往不是代码量而是隐式依赖。

---

## 背景

很多人已经知道，Grafana 最初是用 AngularJS 写的，而我们已经向 React 迁移了大约两年。迁移拼图里缺失的一大块，是[模板系统](https://grafana.com/docs/grafana/latest/variables/templates-and-variables/?pg=migrating-grafanas-template-variables-from-angularjs-to-react-a-tale-of-failures-and-wins&plcmt=in-text)。这篇文章从 2019 年末讲起——那时我第一次接手 Grafana 代码库里这块神秘又复杂的领域。

### 旧系统的挑战

那感觉几乎像是在开启一场《指环王》式的史诗远征。神秘感确实有，更有资深 Grafanista 们提前警告过我的重重难关。

#### 复杂度

我最早撞上的问题之一，是旧系统里变量的初始化流程。我最后写下了[这段 38 行的注释来描述整个流程](https://github.com/grafana/grafana/blob/54284ed9f728152f8c35e2d46d3b9d7381197714/public/app/features/variables/state/actions.ts#L45)。

### 状态到处被修改

在旧的模板系统里，不同的组件、服务和工具函数被粘在一起。你在旧模板系统的某处做一个改动，这个改动就会修改所有被粘在一起的部件。这本身倒不一定是坏事——所有相连的部件因此始终保持最新——但它让拆分变得极其困难。

### 某种意义上的多态

旧系统用[多态](https://en.wikipedia.org/wiki/Polymorphism_(computer_science))做了优雅的设计，若干类遵循同一个接口。可惜系统并不总是按多态的方式来使用，某些地方存在对具体实现的假设。

## 第一集：代理方案

### 背景

先看旧变量系统的结构，下面是高度简化的版本。所有变量的父级是 [dashboard model](https://grafana.com/docs/grafana/latest/reference/dashboard/?pg=migrating-grafanas-template-variables-from-angularjs-to-react-a-tale-of-failures-and-wins&plcmt=in-text) 里的一个列表。当 Grafana 加载一个 dashboard 时，这个列表会被传给一个叫 VariableSrv 的服务。VariableSrv 负责变量初始化相关的所有重活，好让其他 Angular 服务或 controller 能使用初始化好的变量。

每个变量实例各自持有自己的状态，这些状态通过 public 属性暴露出去。

#### 目标

这里的终极目标是把模板的状态处理迁到 [Redux](https://redux.js.org/)，并把 UI 组件从 [AngularJS](https://angularjs.org/) 迁到 [React](https://reactjs.org/)。旧模板系统非常庞大、牵涉 Grafana 太多地方，所以挑战在于如何以增量方式重写它。

### 引入代理

第一次迁移尝试，是给所有变量类型的所有 public 属性加上 [getter](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Functions/get)/[setter](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Functions/set)。给属性加上 getter 和 setter 之后，我就能把变量状态存进 Redux store，而所有 Angular 服务、controller 和 directive 都不需要知道这件事。我设想的简化结构是这样：变量实例表面上的 public 属性仍在原地被读写，实际存的值已经落到 Redux store 里。

当时的想法是：既然状态到了 Redux 里，把 Angular UI 迁到 React 就会更容易。

### 为什么没能走通

代理方案感觉像是一种 hack，而且很难预见「要先把所有 Angular UI 迁完、才能删掉这个准 hack 方案」到底需要多久。此外它还意味着，Grafana 最终的 Redux store 可能达不到应有的优化程度。

这个方案其实算不上真正失败，但讨论之后我们决定换一条新路。

## 第二集：自顶向下方案

### 思路

第二次迁移尝试，是把一种变量类型从 UI 一路迁到状态层。

我挑的是最复杂的变量类型 `query`。我的想法是：这种类型要么最快暴露问题，要么一旦成功就覆盖了最难、最复杂的区域。而且就算我失败了，迁好的组件也仍然可用。

迁完之后，变量类型 `query` 从旧的变量系统里消失了，它变成了我们 Redux store 的一部分。但这还不够：我需要把系统设计成能让我随后逐一迁移其他变量类型。

### 引入 adapter

所以我需要造一个足够灵活的系统，能一种接一种地迁移变量类型。

我想出了这个 adapter 模式，认为它能解决这个挑战。Grafana 会持有一个 adapter 集合，我每迁完一种变量类型就往里加一个。每个 adapter 包含这几个关键属性：

- Reducer：处理该变量类型独有（不与所有变量类型共享）的状态
- Actions：该变量类型独有的 actions
- Picker：用来选择/修改变量值的 UI 组件
- Editor：用来编辑变量定义的 UI 组件

每个 adapter 都实现了同一套接口，迁移进度因此可以用「已注册多少个 adapter」来衡量，而不是「改了多少个文件」。

### 为什么没能走通

自顶向下方案没有像我期望的那样快速失败——我花了将近一个月才意识到这条路走不通。

第一，只迁一种变量类型，意味着新系统里任何变化发生时 Grafana 都必须通知 Angular；反过来也一样，Angular 里发生任何变化，Grafana 都要通知新系统。我是用一个 Redux middleware 做的，但它很快变得非常复杂。

第二，我忽略掉了变量系统里一个非常重要的特性，也就是依赖关系如何工作。我解决了「旧系统变量依赖新系统变量」以及反向的情况，但可能存在这样的场景：旧系统变量依赖新系统变量，而那些新系统变量又依赖旧的系统变量。一旦意识到这个方案里的固有限制，我几乎放弃了这次远征。

## 最后一集：feature toggle 方案

### 思路

上一次失败之后我心情很糟。幸运的是，在那之前一段时间，[Marcus Andersson](https://github.com/mckn) 加入了这场远征。多亏 Marcus，我重新找回了信心；我们和 Grafana 的创始人 Torkel Ödegaard 讨论了各种备选方案，然后做了迁移模板系统的最后一次尝试。

这一次，我们决定不再混用 Angular 与 React/Redux，而是引入一套独立的 React/Redux 系统，用一个 feature toggle 把它打开。这带来了几个好处：

- 可以删掉那个在 Angular 与 Redux 之间处理通知的复杂 middleware。
- 可以复用第二集里几乎所有的代码。
- feature toggle 让我们即使功能没做到 100% 完成，也能把工作合入 master。

### 设计目标

关于这次新尝试的设计目标，我们之前有过一些讨论，我觉得值得分享：

- 复用第二集的 adapter 模式。
- 只有 actions 能修改状态，这是显然的。 :)
- 让 UI 组件尽可能少承载复杂度，也就是做成非常简单的组件。
- 复杂度归 actions 和 reducers，这样容易测试。（把所有东西都放进 state 也引入了其他挑战——下面会讲。）
- UI 做 1:1 迁移。这把这次尝试的范围限制住了。

## 我们新的 React/Redux 模板系统

不到一个月，我们就成功构建了一套基于 React/Redux 的新模板系统。乌拉，大成功！

### 收益

这次迁移最大的影响，当然来自离开 AngularJS、改用 React/Redux 所带来的一切好处。比如 React/Redux 会自然而然地引入「UI 与状态分离」的架构；而以前状态是到处被修改的，这是个大难题。

我们（大部分）把逻辑从 UI 移到了 thunk 和 state 里。逻辑搬出来意味着更多代码被测试覆盖，这会让将来 review PR 更容易，也会带来更高质量的代码。

此外，Redux 里有一份集中式的状态，将来要在 Grafana 其他位置使用变量系统会非常方便。

### 挑战

我们也发现了一些能够解决的挑战，还有一些至今仍未解决。

#### 怎么写好 mock 数据？

开始写测试时我们很清楚，需要一种统一的方式来构造变量的 mock 数据。Marcus 没有用现成的框架，而是提出了一个简单又优雅的 builder 模式[方案](https://github.com/grafana/grafana/blob/master/public/app/features/variables/shared/testing/builders.ts)。

#### 一切都在 Redux state 里时，怎么写 Thunk 测试？

把所有东西都放进 state 的唯一缺点是：测试 [thunks](https://github.com/reduxjs/redux-thunk) 的时候很麻烦。我们几乎每个 thunk 都会调用 `getState`，而我们的 state 又依赖其他 thunk 或 action 的结果。

我们讨论后提出了两个替代方案：

- 我们可以 mock `getState`。
- 我们可以用「真实的」reducers 和 store。

##### Mock getState

对最简单的 thunk 来说，mock `getState` 会是最好的方案，但对绝大多数 thunk 而言这会引入复杂度。我们有些 thunk 会调用多次 `getState`，这意味着我们的 mock 必须模拟出同样的行为。

有人可能会说，应该把那些 thunk 拆成只调用一次 `getState` 的更小 thunk——这确实仍然值得考虑。

##### 引入 reduxTester

我们最终造了一个测试工具，叫 [reduxTester](https://github.com/grafana/grafana/blob/master/public/test/core/redux/reduxTester.ts)，它让我们在测试 thunk 时能用上「真实的」store 和 reducers。你几乎可以说，reduxTester 成了我们 Redux store 的集成测试框架。

这样一来，我们不需要为某个特定 thunk 去 mock state，而是需要按正确顺序调用对应的 actions 来构造 state。

这个问题大概有更好的解法，但这就是我们当时的做法。

#### 插件应该怎样访问状态和状态变更？

有一个我们至今还没着手处理的挑战：Grafana 生态里的插件该如何与新的变量系统通信。

这不是新问题，旧的变量系统里也没有明确、成文的做法，所以这个挑战仍有待排优先级。社区站点上有几个相关讨论：

- [在 React 中通过插件修改模板变量](https://community.grafana.com/t/how-can-i-change-template-varibale-in-a-react-plugin-in-grafana-7-0/31345?pg=migrating-grafanas-template-variables-from-angularjs-to-react-a-tale-of-failures-and-wins&plcmt=in-text)
- [从插件修改 dashboard 变量的值](https://community.grafana.com/t/how-to-change-a-dashboard-variable-value-from-a-plugin/10107/8?pg=migrating-grafanas-template-variables-from-angularjs-to-react-a-tale-of-failures-and-wins&plcmt=in-text)

具体来说，插件生态里用得很多的 [TemplateSrv](https://github.com/grafana/grafana/blob/master/public/app/features/templating/template_srv.ts) 服务，至今仍是旧变量系统设计与新设计之间的混合体。

下图对比了三次尝试在架构上的分野：

![前两次尝试让 Angular 与 React/Redux 混跑，状态必须双向同步、依赖还能成环；第三次改用 feature toggle 整体切换，才把问题收敛成「一次替换」。](/images/posts/grafana/441-migrating-grafanas-template-variables-from-angularjs-to-react-a-tale-of-failures-and-wins/01-three-attempts.svg)

> 💡 **译注**：为什么「混跑」这条路的代价远高于预期？因为模板变量的状态不是一份孤立数据，而是被 dashboard 的查询、面板、URL 参数、插件同时读写的共享变量。只要新旧两套系统并存，每一次状态变更都要在两套模型之间做等价映射，而这种映射本身没有唯一正解：Angular 侧靠 watcher 与可变对象传播变更，Redux 侧要求不可变更新与单向数据流，两者的时序语义不同。于是 middleware 不只是转发消息，还得在语义层面做翻译，复杂度随依赖关系呈组合式增长——这正是第二集失败的根因。feature toggle 的价值就在于让这段翻译代码彻底不存在。

## 总结

虽然我们在这场远征里达成了一个目标——成功构建了基于 React/Redux 的新模板系统——但还有其他目标已在触手可及之处。

这篇文章发布时，旧变量系统只剩 `TemplateSrv` 还留着。所以我们需要弄清并记录：Grafana 生态里的插件应当如何与变量系统通信。

一路走来，我们也学到了一些教训。

把复杂系统的局部从一个技术栈迁到另一个技术栈，是非常困难的。

把新功能藏在 feature toggle 后面，往往是个好主意。

最后但同样重要的一点：每当你开启一段史诗般的远征，务必让其他人加入这支远征队。这会让过程轻松很多，也有趣很多。

干杯，Hugo

---

## 总结

- **局部迁移的成本不在代码量，而在「两种状态模型必须互译」**：只要新旧两套系统同时运行，每一处状态变更都要做语义等价的映射，依赖一旦成环就无解。用 feature toggle 做整体切换，等于直接消掉这部分复杂度。
- **先拿最复杂的那一种去试，失败得最有价值**：作者选择 `query` 类型做自顶向下验证，虽然最终没走通，但产出的 adapter 模式与组件在第三集被几乎全部复用。探路本身不是浪费。
- **adapter 模式是这个故事里唯一全须全尾活下来的设计**：Reducer / Actions / Picker / Editor 四件套把「变量类型」的差异关进一个接口后面，迁移范围因此可枚举。
- **把所有东西放进 Redux state 不是免费的**：thunk 测试失去隔离性，只能用真实 store 做集成测试（reduxTester）；生产代码的可测性提升，测试代码的复杂度上升，这笔账要提前算。
- **迁移会留下「混合体」这种长期债务**：`TemplateSrv` 作为插件生态的事实接口，至今仍是新旧两套设计的拼接处，插件如何读写变量状态也一直缺乏成文答案。迁移收尾时最该优先处理的，往往正是这类被所有人依赖的边界组件。
