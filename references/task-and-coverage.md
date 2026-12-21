# 任务构型与覆盖

## 任务构型

同一 DAG 可配置多种任务。最低字段与题包结构见[题包格式](pack-format.md)；建议再加 `source_excerpt`、`answer_outline`、`verification_plan`。

- `derive`：推导或解释关系；
- `condition_change`：替换初始条件、假设或上游子链；替换中间关系或条件后重推受影响的下游，禁止只换数字、字母、情境；
- `inverse`：同一图反向求未知；只换已知与目标，不倒置整张图；
- `invariance`：证明某输入不改变目标；
- `error_diagnosis`：给出错误解法，定位失效原理/边；
- `information_sufficiency`：判断未知量和观测量是否足够；
- `measurement_design`：设计控制量与观测量，或用已有关系消元；
- `cross_chapter`：必须经过跨章节端口；只在解析中提到的章节不计。

`accepted_solution_paths` 是允许的解法族，不是唯一答案。评分点必须对应学生实际必须完成的操作；题面有更短绕路时，应修改构型或降低覆盖声明。

## 范围与难度模式

出题前按下列模式确定范围与难度，可组合；用户的范围和先修优先。只给范例且边界不明时限于原理等价的迁移。任务类型语义见上节，难度画像校准见[参考题难度校准](#参考题难度校准)。

- `material_driven`：指定教材界定原素材范围；严格模式下也是知识上限。示范题只调难度，不扩大授权。
- `example_driven`：先按最短合法解法提取范例的建模步数、耦合未知量、分支、证明和迁移跨度。匹配各维负担；允许提高时最多一维升一级。不能靠更长计算或提供关键中间结论匹配难度。
- `topic_driven`：只有专题时先声明范围与先修，列明可用定义、定律与出处；无教材时将所用基础整理为明确的专题材料，不得虚构教材来源。专题可与范例难度组合。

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

## 组合结构与删除测试

组卷先列多维“教学对象/知识 → 学生操作 → 依赖结构 → 评分动作”，再按预算选互补题。除知识覆盖外，按素材性质记录有价值的纵向推理结构（正推、逆推、条件变化、边界、错误/反例、不变量、条件强弱、方法比较），及横向组合结构（串联依赖、并联汇合、共同约束、条件变更的多分支影响、竞争/抵消、跨模型/跨章迁移）；不要求每个知识点穷尽所有类型，也不凑组合排列。

- **删除测试**：出组合题须逐项做删除测试：去掉任一声称必要的输入关系后，题目是否仍能用另一条短路径解决？若能，则该依赖不计组合覆盖；多个独立小题拼接、仅背景提及或公式并列不算综合。
- **去重与覆盖清单**：抽象每题最短合法解法，标出共享子链、首次分叉和新评分动作；局部复用只计一次，完整解法可照搬且无新判断才判整题重复。覆盖清单由原素材独立判断建立，候选方不得靠拆细 ID 扩大分母；相似判断须按“学生实际要证明/计算的命题与评分动作”合并或说明独立性。题目共享核心知识但训练了新证明义务、模型选择或连接关系时保留，并把新增训练目标记录清楚。
- **难度与计算负担分开估计**：难度可按建模步骤、未知量耦合、分支、证明、迁移评估；另列计算负担（标量/向量维数、运算步数、数字精度、手算可行性）。不得以大矩阵、长小数或重复核算伪装思维难度。用户要求多套分级卷时，可按教学目标给层级，但每套和全套都先做小问级去重；不能因题量目标牺牲必要判断或核心正确性。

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

## 陌生迁移与多卷统计

陌生迁移单列，不从“应用题”或“跨章题”标签推定。题面若直接命名方法、给出关键不变量/替换公式，或限定模型使方法选择近乎显然，则计作有提示应用/证明，不计自主方法识别。陌生迁移覆盖须指出学生实际自行识别的方法、去掉了哪些直接提示、以及如何把已学工具迁移到新表述；是否真正陌生由独立审核者判断。多卷组题须同时报告逐卷教学覆盖与跨卷合并去重覆盖，同一核心判断跨卷重复可练习，但不重复增加全套覆盖分子。

## 规划器与复评边界

可选 `scripts/plan_practice.py` 仅依据已声明输入辅助筛选；其覆盖分数、题族标签与共享指纹是提案而非独立验收。复杂组卷须在教师报告中额外列“知识/判断、推理结构、组合关系、认知操作、迁移距离、计算负担”实际证据，并让独立审核者把每项映射到具体小问/评分动作。定稿时按实际解法复评难度和删除测试，超界、重复或只是声明组合则改题或报告缺口。

CLI 入口（在仓库根目录运行，输入为本节的 `practice-plan/v1` JSON；输出文件已存在时 `--output` 拒绝覆盖）：

```bash
python3 scripts/plan_practice.py <practice-plan.json> --output <result.json>
```

省略 `--output` 时结果打印到标准输出。其他内部工具命令见[内部工具命令入口](pack-format.md#内部工具命令入口)。

## 支持等级

每条前提单独记录等级；记录格式见[题包格式](pack-format.md#保存前逐题核对)：

- `explicit`：原素材直接写出，或题面明确给定的数据/前提；不含新增实体关系或假设；
- `derivable`：只用原素材、题给数据和原先允许的先修即可推出；
- `extension`：必须依赖新增知识，或额外教材外原理、仪器模型、拟合或误差理论；即使已补教，判断仍保留此级并单列覆盖；
- `unsupported`：素材和题面都不能支撑；不出题，记入缺口。

每个判断逐条注明依赖与出处，整题取必要依赖的最高等级；一题含 `extension` 时，其中 `explicit`/`derivable` 判断仍可计入覆盖。无须新模型即可独立完成的部分单独列判断。复述原文或展开原本可推的代数步骤不算新规律；证明信息不足不等于题目缺依据。`measurement_design` 本身不决定等级。

## 覆盖维度

候选题必须声明覆盖维度（记录对象见[题包格式](pack-format.md#solutionsjson)）：

- `judgments`：出题前 `inventory` 中本题实际考到的独立判断 ID，须能由学生实际作答与评分动作支撑。后续题可重用已有判断但照样声明，覆盖规划器全包去重；跨题族的同义判断也要归并；旧题能整套照搬就不新增；被 `revise`/`reject` 的题不计覆盖。
- `nodes`：真正使用且新增的知识节点；
- `edges`：学生必须走过的新推导边；
- `operations`：推导、逆向、条件变化、诊断、充分性、不变量、测量设计等；
- `families`：题族 ID，防止换皮题重复计数；题族按关键解法命名，不按题号或背景命名；
- `chapters`：跨章连接；只在解析中提到的章节不计，消元后不受上游影响的目标单独按不变量考，不计承重边。

基础换数题可入熟练度集合，但覆盖声明不能伪造为新的结构覆盖。跨章承重、质量阈值与正式统计边界见[题包格式](pack-format.md#质量报告与逐题复核)。
