# 任务构型与覆盖

## 任务构型

同一 DAG 可配置多种任务。最低字段见 `SKILL.md`；建议再加 `source_excerpt`、`answer_outline`、`verification_plan`。

- `derive`：推导或解释关系；
- `condition_change`：替换初始条件、假设或上游子链；
- `inverse`：同一图反向求未知；
- `invariance`：证明某输入不改变目标；
- `error_diagnosis`：给出错误解法，定位失效原理/边；
- `information_sufficiency`：判断未知量和观测量是否足够；
- `measurement_design`：设计控制量与观测量，或用已有关系消元；
- `cross_chapter`：必须经过跨章节端口。

`accepted_solution_paths` 是允许的解法族，不是唯一答案。评分点必须对应学生实际必须完成的操作；题面有更短绕路时，应修改构型或降低覆盖声明。

## 支持等级

每条前提单独记录：

- `explicit`：素材直接写出；
- `derivable`：只用素材已给关系和题面明确条件可推出；
- `extension`：需要额外教材外原理、仪器模型、拟合或误差理论；
- `unsupported`：素材和题面都不能支撑。

整题等级取关键必要前提中最高者。每个 coverage judgment 另有 `judgment_support`，仅该判断所需的前提决定其等级；一题含 extension 时，其中 explicit/derivable 判断仍可计入覆盖。`support_evidence` 对象逐项标 `evidence_id`、`source`、`support_level`、`role`、`claim`，用本题唯一的 `evidence_id` 引用；原文明写的前提必须是 `explicit`，由前提推出的判断另标 `derivable`。`measurement_design` 本身不决定等级。

## 覆盖维度

候选题必须给 `coverage_delta`：

- `judgments`：出题前 `inventory` 中本题实际考到的 ID；每个 ID 必须有 `judgment_support`，其证据来源和等级要对应本判断。跨题族的同义判断也要归并；旧题能整套照搬就不新增；被 `revise`/`reject` 的题不计覆盖。

- `nodes`：真正使用且新增的知识节点；
- `edges`：学生必须走过的新推导边；
- `operations`：推导、逆向、条件变化、诊断、充分性、不变量、测量设计等；
- `families`：题族 ID，防止换皮题重复计数；
- `chapters`：跨章连接。

基础换数题可入熟练度集合，但 `coverage_delta` 不能伪造为新的结构覆盖。
