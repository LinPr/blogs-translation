# 一次搞定多个 Kubernetes 对象/ConfigMap 的更新！

> 原文标题：Update multiple Kubernetes objects/configmaps in one go!
> 原文链接：https://www.cncf.io/blog/2024/05/31/update-multiple-kubernetes-objects-configmaps-in-one-go/
> 发布日期：2024-05-31
> 原文作者：Sunny Bhambhani

---

## 核心要点

- 改一两个 ConfigMap 用 `kubectl edit` 就够了，但要改 100+ 个同名键，手工编辑必然漏改且容易出错。
- 正确做法是 `kubectl patch` 配合 JSON 合并补丁：`kubectl patch configmap <名字> -n <命名空间> -p '{"data":{"KEY":"VALUE"}}'`。
- `patch` 是合并语义而非替换：键不存在时会**自动创建**，键已存在时只覆盖该键，其余数据不受影响。
- 加 `-o yaml`（或 `-o json`）可以让 patch 命令直接回显更新后的对象，省掉一次 `kubectl get`。
- 批量场景用一个 bash `while` 循环读名单文件即可，正文脚本里 `NAMESPACE`、`CONFIGMAP_FILE`、`DATA` 三个变量是全部需要改的地方。
- 脚本是单次批处理、无重试、无并发控制；作者本人也给出了免责声明：这类操作应通过版本控制而非手工 patch 完成。

## 导读

这篇是一则短小的实操笔记，解决一个具体到不能再具体的问题：当同一个键值要在上百个 ConfigMap 里一起改，怎么避免手抖。作者的路径是「先看 `kubectl patch` 单条命令怎么用、语义是什么、怎么回显结果」，再把这个命令塞进一个读名单文件的 `while` 循环。文中脚本只有二十来行，但值得注意的细节不少：`rm` 掉旧日志、名单文件不存在时提前退出、patch 输出重定向到独立日志。真正的结论其实在最后的免责声明里——patch 是应急手段，长期还是应该回到声明式的版本控制。

---

有时候我们就是需要按自己的需求去更新某个 Kubernetes ConfigMap 或其它 Kubernetes 对象。

而如果只是一两个 ConfigMap（这里为了简单只讲 ConfigMap，但这些做法同样适用于其它 Kubernetes 对象），那没问题吧？我们直接这样做就行：

- 执行 `kubectl edit -n NAMESPACE_NAME configmap CONFIGMAP_NAME`
- 按需求更新。
- 保存。

但设想这样一个场景：我们需要用相同的值更新 +100 个 ConfigMap，该怎么做？

我们不能逐个去更新或编辑每个对象，因为那既繁琐又容易出错。而且还有可能漏掉其中一些。

所以，最好的做法是用自动化的方式来使用 `patch` 命令。

参考：<https://kubernetes.io/docs/reference/kubectl/generated/kubectl_patch/> 了解它的更多细节。

来看看实际操作：

- 我有一个非常精简的 ConfigMap，里面包含一些数据库信息。

```
apiVersion: v1
data:
  DATABASE_HOST: "api01.ybdb.io"
  DATABASE_NAME: "api01"
  DATABASE_PORT: "5433"
kind: ConfigMap
metadata:
  name: api01-configmap
  namespace: default
```

- 现在，假设要更新：端口不再是 5433，我们的数据库现在监听 5444。
- 用 `kubectl edit` 很容易做到，但这里看看 `patch` 的表现：

```
$ kubectl patch configmap api01-configmap -n default -p '{"data":{"DATABASE_PORT":"5444"}}'
configmap/api01-configmap patched
$ kubectl get cm -n default -o yaml api01-configmap
apiVersion: v1
data:
  DATABASE_HOST: api01.ybdb.io
  DATABASE_NAME: api01
  DATABASE_PORT: "5444"
kind: ConfigMap
metadata:
  creationTimestamp: "2024-05-22T10:06:39Z"
  name: api01-configmap
  namespace: default
  resourceVersion: "67651"
  uid: 2d49a0ea-6910-420c-b2bf-00e42e6c08d7
```

- 这条命令非常直白：`kubectl patch configmap api01-configmap -n default -p '{"data":{"DATABASE_PORT":"5444"}}'`
- `-n` 用于指定 ConfigMap 所在命名空间的名称。
- `-p` 用于指定我们想对 Kubernetes 对象做哪种 patch/更新。
- 这里，我们在 `data:` 下把名为 `DATABASE_PORT:` 的键更新为 `5444`。
- 注意：如果 `DATABASE_PORT:` 这个键不存在，它会替我们创建该键。

假设你想在同一条命令里也看到输出，那就加上 `-o` 或 `--output` 标志，并指定类型 [json,name,yaml,etc]。

```
$ kubectl patch configmap api01-configmap -n default -p '{"data":{"DATABASE_PORT":"5444"}}' -o yaml
apiVersion: v1
data:
  DATABASE_HOST: api01.ybdb.io
  DATABASE_NAME: api01
  DATABASE_PORT: "5444"
kind: ConfigMap
metadata:
  creationTimestamp: "2024-05-22T10:47:41Z"
  name: api01-configmap
  namespace: default
  resourceVersion: "69416"
  uid: a303bd0e-7f61-49c0-b671-06649ecdf999
```

但还有另一个问题：你也不可能把 patch 命令跑 +100 次——我的意思是，你当然可以，但那同样容易出错。

所以在那种情况下，我们可以写一个简单的、可复用的 bash 脚本，让它替我们完成这项工作，帮我们一次更新 100+ 个 ConfigMap。

用什么语言都行，但我选了 `bash`，因为它足够常见。

脚本速览：

- 这里有三个变量：`NAMESPACE`（对象所在的命名空间）、`CONFIGMAP_FILE`（输入文件，包含所有需要更新的 ConfigMap 名单）、`DATA`（需要替换/添加的一组 key:value 对）。
- 这里我也在生成日志文件（`update_cm.log` 存放一般可读信息，`patch.log` 存放 patch 命令的输出）。
- 目前我只加了 `add` 这个动作，但我们也可以有其它动作，比如 `replace` 或 `remove`（按需而定）。

```
#!/bin/bash

NAMESPACE="default"
CONFIGMAP_FILE="configmaps"
DATA='{"data":{"DATABASE_PORT":"5444"}}'

rm patch.log update_cm.log

if [ ! -f "$CONFIGMAP_FILE" ]; then
  echo "File $CONFIGMAP_FILE not found."
  exit 1
fi

echo `date` >> update_cm.log
echo "----------------------------" >> update_cm.log

action=$1

if [ "$action" == "add" ]; then
  echo "Action: $action"
  echo "Action: $action" >> update_cm.log
  while IFS= read -r cm; do
    echo "Updating ConfigMap: $cm"
    echo "Updating ConfigMap: $cm" >> update_cm.log
    kubectl patch configmap "$cm" -n "$NAMESPACE" -p $DATA >> patch.log 2>&1
  done < "$CONFIGMAP_FILE"

else
  echo "Invalid action, please specify add".
  exit 1
fi

echo "----------------------------" >> update_cm.log
```

{{< figure src="/images/posts/cncf/835-update-multiple-kubernetes-objects-configmaps-in-one-go/01-batch-patch.svg"
    caption="脚本的三段结构：名单文件提供对象名，while 循环逐行读取，kubectl patch 每次都带上同一份 JSON 补丁，输出汇总到独立日志。" >}}

尽管拿去用，按你的需求随意调整。这个脚本是针对 ConfigMap 的，但如果有需要，同样的逻辑也可以写来操作其它对象。

**学习愉快 🙂**

**参考资料：**

- Google。
- Kubernetes 文档（<https://kubernetes.io/docs/home/>）。
- `kubectl explain`

**免责声明：**

- 我们不应该手工更新/patch Kubernetes 对象，只有在绝对必要或需要临时处理时才这样做。
- 理想情况下，这些值都应该来自版本控制系统——那里维护着 values 文件。

> 💡 **译注**：为什么 `patch` 在这里比 `edit` 合适？`kubectl edit` 是「取回完整对象 → 本地编辑 → 整体提交」的路径，对 100 个对象既无法并行也无法复用同一份改动；`kubectl patch` 提交的是一份差异（这里是 JSON merge patch），同一份 patch 文本可以原样复用到任意多个对象上，这就是它能被脚本化的原因。代价是 merge patch 对数组是整体替换而非合并，改容器列表之类的字段时要格外小心。

---

## 总结

- **`kubectl patch` 是幂等的差异提交**：同一份 `-p` JSON 可以对任意多个对象重复执行，键不存在则新建、存在则覆盖，正好符合「批量改同一个值」的需求。
- **`-o yaml` 让验证留在同一条命令里**，尤其在脚本里省掉了「执行完再 get 一次」的往返。
- **脚本的最小骨架值得记住**：三个变量 + 名单文件 + 前置存在性检查 + 双日志。任何「对一批对象做同一件事」的任务都可以套这个形状。
- **注意脚本的边界**：没有重试、没有并发、失败只写日志不中断，等于假设所有 patch 都会成功。生产环境用之前至少要把 `patch.log` 里的失败捞出来重跑。
- **作者自己的免责声明是重点**：patch 属于应急/一次性操作，长期一致性应当由 GitOps 或 Helm 这类声明式工具保证，否则集群状态会与版本库悄悄漂移。
