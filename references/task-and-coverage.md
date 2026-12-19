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

## 参考题难度校准

先独立拆解范例中拿分必需的动作，剔除题面已给的步骤、可选长解和重复计算。每维按下表记录 1/2/3 级和对应理由。多份范例分档匹配，别把各题最难处拼成一题。无范例时以用户目标为准；没有难度要求就不设画像。

| 维度 | 1 | 2 | 3 |
|---|---|---|---|
| modeling_steps 建模 | 直接用已给关系 | 自建中间关系 | 多步选择和组合关系 |
| free_parameters 未知量 | 至多一个 | 两个相互制约 | 三个以上耦合或需辨识参数族 |
| branching 分类 | 单一路径 | 一个关键分界 | 多分支或退化条件交织 |
| proof_burden 论证 | 代入验证 | 解释必要性或排除反例 | 全局证明、完整分类或双向证明 |
| transfer_distance 迁移 | 同一表征 | 转换表征 | 跨主题组合且依赖不可删 |

相近难度默认每维最多降低一级，不提高；严格同档用 `max_axis_distance:0`。用户明确允许略难时设 `allow_harder:true`，最多一维提高一级，仍受距离上限约束。例：已给关系改为自己建模时，若又加入证明分类，就要撤掉另一处加难或拆题。

## 专题覆盖与子链比较

1. 从已定素材和允许先修建能力地图：按对象/模型、观测或表征、推理任务、成立条件分轴，按学科删减。每个核心判断只归一个主轴并给稳定 ID，标出对应的设问和得分动作。超出范围的方向单列，不能占覆盖分母。
2. 先拟多于预算的题槽，在动笔前比较每槽新增判断、难度和可替代解法。先覆盖高优先级核心，再补空白轴。全覆盖或没有新增动作就停。预算不足说明舍弃项、理由和最小补充材料。规划结果为贪心建议，必要时以两个互补槽替换一个大槽。
3. 按最短合法路径写 `derivation_signature.steps`：去掉数字、符号名与背景，保留有序动作、输入输出判断、影响合法性的条件。共用同一词表。分支分路径复核，不能把两条不相连的路径拼成共享子链。比较共同前缀和中间连续段，标明各自第一个不同的步骤和新增评分点。例如同为“平衡→消元”，后续一题验证极限、一题构造同观测反例，保留两题；只改单位则替换。题族名不同不证明解法不同。
4. 回看整卷的最短解法：共享步骤只贡献一次覆盖。若能照搬完整解法且不增加判断，改考遗漏条件或换题。将结果落实到 `inventory` 与 `coverage_delta`，被绕过的得分点不计。授课用题面不显示内部画像。

可选 `practice-plan.json` 示例（以下为规划文件，不改题包契约）：

```json
{
  "schema":"stem-derivation/practice-plan/v1",
  "topic":{"id":"relations","description":"关系与可行域","allowed_prerequisites":["代数"]},
  "reference_profile":{"modeling_steps":1,"free_parameters":1,"branching":2,"proof_burden":2,"transfer_distance":1},
  "question_budget":2,
  "target_judgments":{"J1":{"description":"建立数量关系","axis":"建模","priority":2},"J2":{"description":"排除越界候选","axis":"条件"}},
  "candidates":[
    {"slot_id":"A","task_type":"derive","coverage_axis":"建模","judgments":["J1"],"difficulty_profile":{"modeling_steps":1,"free_parameters":1,"branching":1,"proof_burden":1,"transfer_distance":1},"derivation_signature":{"steps":[{"operation":"列式","input_judgments":[],"output_judgments":["J1"],"conditions":[]}] }},
    {"slot_id":"B","task_type":"inverse","coverage_axis":"条件","judgments":["J1","J2"],"difficulty_profile":{"modeling_steps":1,"free_parameters":1,"branching":2,"proof_burden":2,"transfer_distance":1},"derivation_signature":{"steps":[{"operation":"列式","input_judgments":[],"output_judgments":["J1"],"conditions":[]},{"operation":"回代","input_judgments":["J1"],"output_judgments":["J2"],"conditions":["原约束"]}]}}
  ]
}
```

`priority` 是正整数，默认 1。可选 `prior_signatures` 各含 `id` 和同格式 `derivation_signature`，只提供对照，不代表考点已经覆盖。不设 `reference_profile` 时可省略各槽 `difficulty_profile`。工具按加权新增判断、空白轴、难度距离和重合度依次择优。`shared_subchains` 给最长连续共享段的位置（从 1 起）和相对短链的比例，仅作人工对照；不会自动认定语义相同或直接删题。例中 B 可独立覆盖两项，故不再为填满预算选 A。

### 横向组合与计算负担记录

规划候选槽可选以下两项；它们只是作者侧计划记录，不是数学正确性、独立覆盖或组合必要性的证明。

```json
{
  "composition": {
    "patterns": ["serial", "parallel_merge", "joint_constraints", "branch_impact", "competition", "cross_model", "cross_chapter"],
    "necessary_dependencies": [{
      "source_judgments": ["J1"],
      "target_judgments": ["J3"],
      "removal_test": true,
      "without_source": "去掉 J1 后失去的关系/信息",
      "path_when_removed": "删除后是否仍有其他合法解法"
    }],
    "cognitive_operations": ["compute", "derive", "choose_model", "compare", "diagnose", "prove", "construct_counterexample", "interpret", "design"]
  },
  "calculation_load": {
    "scalar_operations": 8,
    "vector_width": 1,
    "matrix_multiply_sizes": 0,
    "decimal_precision_digits": 0
  }
}
```

`source_judgments` 和 `target_judgments` 必须属于该候选槽自己的 `judgments`，不能挂接别题的判断。`removal_test` 只说明作者是否做过删除测试；工具会检查字段和引用范围，不会证明删除后真的无解或组合真的承重。手算负担不参与推理难度距离、覆盖率或通过率，须按实际最短解法另审。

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
