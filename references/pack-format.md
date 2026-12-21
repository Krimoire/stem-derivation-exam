# 题包格式与内部流程

所有产出统一按内部题包流程走：准备 `questions.json` 与 `solutions.json` → `merge_pack.py` 合并 → `verify_pack.py` 结构校验 → 从题面独立重解并形成完整 `review.json` → `coverage_plan.py ... --review`（含 `quality`）统计 → 定稿或退回。JSON 只在仓库内部流转，学生卷、复习材料和题面不出现内部字段，也不向学生展示。选题规划器、推导图工具和复杂变换审计是可选辅助工具。

任务类型、覆盖维度与支持等级语义见[任务构型与覆盖](task-and-coverage.md)，推导图契约见[链式推导](chain-schema.md)，命令入口见[内部工具命令入口](#内部工具命令入口)。[README](../README.md) 的端到端样例仅作演示，不作为运行时唯一命令来源；脚本参数以本节入口与源码为准。

没有源资料、指定原文不可读，或工具无法执行时：报告阻塞和缺口，保留草稿并明确未完成验证，不得声称统计通过或脚本检查完成。

## questions.json

顶层为 `{"questions":[{"task_id":"唯一题号","question":"完整纯题面"}]}`。每条记录只有 `task_id` 和 `question` 两个键，均须非空且 `task_id` 唯一。题面只呈现自然问题：不出现内部字段、算子、证据标签、任务分类、评分提示或其他题的结果；每道独立可读，条件不可藏在元数据里。

## solutions.json

合并前先固定原素材核心目标清单与补充目标清单（核心清单写入 `plan.json` 的 `quality.core`），并固定独立判断 `inventory`；不得等到合并后再由候选题反推核心清单。

顶层必须包含：

- `inventory`：非空对象，每个判断一个固定短 ID 到描述；“在出第一题前”固定，用来建立原素材核心目标清单。
- `gaps`：字符串数组，可空（`[]`）。未覆盖的 inventory 判断须在 `gaps` 写明缺什么、补什么最有用；缺可靠依据的方向也记入其中。
- `solutions`：解答记录数组，与 `questions.json` 按同一 `task_id` 一一对应，不得缺失或多余。
- 可选顶层 `source_material`（也可由 `merge_pack.py --source-material` 提供，二者冲突报错；最终题包必须指向真实、非空、可读取的依据文件）。`questions.json` 与 `solutions.json` 顶层均不得设置 `allow_extensions`。

单条解答记录的字段（除特别说明外，列表均为非空字符串数组）：

- `task_id`、`status`（固定 `draft`）、`task_type`（单选；取值与语义见[任务构型](task-and-coverage.md#任务构型)）。
- `graph_scope`（节点 ID 列表）、`knowns`、`targets`、`expected_operations`（学生实际操作）、`constraints`（可空数组 `[]`）、`information_status`（`determined` / `underdetermined` / `determined_by_design` 之一）。
- `candidate_solution`（完整推导；脚本接受非空字符串，或非空字符串数组/字符串映射）、`scoring_points`（每个判断对应的得分动作，至少一条）、`accepted_solution_paths`（允许的等价解法）。
- `support_level`（单个等级，取值 `explicit`/`derivable`/`extension`，语义见[支持等级](task-and-coverage.md#支持等级)；缺可靠依据、`unsupported` 的题不出题，列入 `gaps`）、`support_evidence`（对象数组，每项含唯一 `evidence_id`、`source`、`support_level`、`role`、`claim`；`source` 是原文段号或题给条件来源，同一 `source` 可有多条不同用途的证据）、`judgment_support`（按 `coverage_delta.judgments` 的 ID 给出 `{support_level, evidence, claim}`；`evidence` 必须为 `support_evidence` 中已声明的 `evidence_id` 数组）、`coverage_delta`（对象：`judgments` 列出本题实际考到的全部 inventory ID；后续题可重用已有判断但照样声明，覆盖规划器全包去重；`nodes`、`edges`、`operations`、`families` 各为非空字符串数组；`chapters` 为跨章连接数组，无则 `[]`，但 `cross_chapter` 必须非空）。

`coverage_delta` 的覆盖维度语义与题族命名规则见[覆盖维度](task-and-coverage.md#覆盖维度)；被 `revise`/`reject` 的题不计覆盖。

### 条件变化与跨章附加字段

- `condition_change` 必须额外给 `target_subgraph`（被换节点 ID 数组）、`new_obligations`（照抄在哪一步失败，数组）、`recovery_condition`（如何恢复或为何无法恢复，字符串），且 `expected_operations` 中单列字符串 `replace_subchain`。替换中间关系或条件，重推受影响的下游，禁止只换数字、字母、情境。
- `cross_chapter` 必须额外给 `dependency_evidence`（字符串，写清哪个输出进入哪个输入、删去上游为何不能解），`expected_operations` 中单列 `compose`，且 `coverage_delta.chapters` 非空。只在解析中提到的章节不计；消元后不受上游影响的目标单独按不变量考，不计承重边。

### 可识别性检查

`information_sufficiency`、`measurement_design`，以及任何 `information_status` 为 `underdetermined` 或 `determined_by_design` 的记录，都要写 `identifiability_check`。内部 `unknowns`、`independent_relations`、`boundary_conditions` 为非空字符串数组。欠定时在其中加 `free_parameters` 与 `counterexample`（见下例）；测量设计或设计确定时在其中加 `design_controls`、`observables`、`elimination_steps` 三个非空字符串数组。不能只数方程；若一题比较多种条件，逐一说明哪些量能确定、哪些只能定范围。上述嵌套字段不可放到记录顶层。

以下为 `identifiability_check` 内部的欠定示例。两组参数要用相同键、不同取值，观测要完全一致；亲自代回全部条件，说明目标确实不同。不可把反例、控制量或消元步骤放到顶层。

```json
{"unknowns":["a","b"],"independent_relations":["a+b=y"],"boundary_conditions":["a,b>0"],"free_parameters":["0<a<y"],"counterexample":{"cases":[{"parameters":{"a":1,"b":2},"observables":{"y":3}},{"parameters":{"a":2,"b":1},"observables":{"y":3}}]}}
```

## 保存前逐题核对

### 支持等级与判断证据

等级语义与取级规则见[支持等级](task-and-coverage.md#支持等级)：整题取所有必要证据和判断中的最高等级；`explicit` 前提必须对应原文直述或题面明确给定（新增实体关系不因此变成原文）；从前提推得的结论另标 `derivable`；依赖新模型的结论按扩展计，无须新模型即可独立完成的部分单独列判断。`source` 指向段号或题给条件，同段可以有多条证据；`evidence_id` 在本题内唯一；判断引用证据编号，不引用段号，也不附加解释。`judgment_support` 的键必须与 `coverage_delta.judgments` 完全一致；每个判断的 `support_level` 不得低于其引用的证据等级，且 `evidence` 必须非空并引用已声明的 `evidence_id`。不能用同一道题已给的答案充当考点。

```json
{"support_level":"derivable","support_evidence":[{"evidence_id":"E1","source":"S1","support_level":"explicit","role":"定义","claim":"原文中的定义"}],"judgment_support":{"J1":{"support_level":"derivable","evidence":["E1"],"claim":"应用定义得到的新结论"}}}
```

## 题包流程与扩展授权

所有定稿和修订统一按以下顺序执行；JSON 只在内部流转，不进入学生卷或复习材料：

1. **合并前固定清单**：在出题前固定原素材核心目标清单与补充目标清单，写入 `plan.json` 的 `quality.core` 与文本计划；固定 `inventory` 判断清单，不按候选题反推或拆细 ID。
2. **合并**：按 `task_id` 合并 `questions.json` 与 `solutions.json`。题目记录只能含 `task_id`/`question`；解答状态必须为 `draft`，不得覆盖题面，不得含 `question`/`题面`/`题目`；输出文件已存在时拒绝覆盖；依据文件由 `--source-material` 或输入顶层声明提供，冲突或缺失报错。
3. **结构校验**：校验 schema、草稿状态、依据文件存在且非空、字段、引用、条件变化/跨章/欠定结构与覆盖声明。结构校验不验证数学正确性，也不替代人工审题。
4. **独立重解复核**：从题面逐题独立复算、回代并核对解析与评分，形成覆盖全部候选的 `review.json`；不能只凭脚本结果宣称题目成立，未核实题保留草稿。
5. **覆盖与质量统计**：运行 `coverage_plan.py ... --review`。正式覆盖统计按 `review.json` 中总体 `decision == "pass"` 的题及 `accepted_delta`；正式质量统计要求 `plan.json` 配置 `quality` 且 `review.json` 覆盖全部候选（完整复核），否则只有覆盖报告或 `pending`，不得当作正式结论。
6. **定稿或退回**：只有通过全部复核关卡、有独立教学价值且不重复的题计入正式覆盖与有效题；退回或修订题按影响闭包复算后在新目录重新合并，不得靠删除题目、缩小判断清单或虚改等级通过。退回修复建议只在该题声明的判断仍有未被其他通过题覆盖的项时生成；若全部声明判断已被其他题覆盖，不保证生成 `repair_task_id` 对应槽，缺口仍以 `missing` 为准。

**扩展授权**：仅在调用方已核准补充范围，且题包包含 `extension` 题时，合并、校验、统计三步都传 `--allow-extensions`；纯基础卷与严格模式均不传。两份输入不得自行设置 `allow_extensions`。开关只允许声明扩展，不能替代核对来源和教学负担；扩展判断不混入原素材 `quality.core`。

复杂变换或多轮修订的审计是可选辅助工具：记录格式见[验证方法](verification.md#可选批量检查记录)，CLI 见下节；脚本只校验记录结构，不验证数学语义。

## 内部工具命令入口

以下均在仓库根目录运行，以 `<...>` 表示位置参数；完整参数以脚本 `--help` 与源码为准。输入文件位于仓库外时使用实际路径，结果写入新目录避免覆盖已有输出。

```bash
# 题包主流程
python3 scripts/merge_pack.py <questions.json> <solutions.json> <pack.json> --source-material <依据文件>
python3 scripts/verify_pack.py <pack.json>
python3 scripts/coverage_plan.py <plan.json> <pack.json> --review <review.json>

# 可选辅助工具
python3 scripts/plan_practice.py <practice-plan.json> [--output <result.json>]
python3 scripts/audit_derivations.py <audit.json>
python3 scripts/chain_ops.py validate <graph.json>
python3 scripts/chain_ops.py replace <graph.json> <spec.json> <output.json>
python3 scripts/chain_ops.py compose <left.json> <right.json> <spec.json> <output.json>
```

- `merge_pack.py`：`--source-material` 可由输入顶层 `source_material`/`source` 代替，二者冲突报错；`--allow-extensions` 按上节授权规则使用；输出文件用创建模式，已存在时失败。
- `verify_pack.py`：可选 `--min-types N`（默认 1）与 `--allow-extensions`；输出 `valid`、`errors`、`warnings`、`summary`。
- `coverage_plan.py`：`<plan.json>` 可写 `{}` 使用题包判断清单；`--review` 需要 `pack.json`；配置 `quality` 但未传 `--review` 时 `quality` 为 `pending`，未配置 `quality` 时输出不含 `quality` 字段。质量报告位于该命令输出 JSON 的 `quality` 对象，不是单独文件，也不是 `verify_pack.py` 的输出。
- `plan_practice.py`：省略 `--output` 时打印到标准输出；`--output` 拒绝覆盖已有文件。
- `audit_derivations.py`：校验审计记录结构，不改变题包格式。
- `chain_ops.py`：`validate` 校验图；`replace` 按规格替换子链；`compose` 连接两图；契约见[链式推导](chain-schema.md)。

## 质量报告与逐题复核

`plan.json` 可写 `{}` 用于基础覆盖规划（使用题包 `inventory`）；也可指定 `nodes/edges/operations/families/chapters` 目标与 `task_slots` 选题需求（`requires` 如 `{"judgments":["J1"]}` 时，只有覆盖 J1 才移除该需求）。要获得正式质量统计，必须配置 `quality`：

```json
{"quality":{"core":{"K1":"核心判断描述"},"targets":{"core_coverage":0.9,"variation":0.4,"duplicate":0.1},"explanations":{}}}
```

`quality` 中 `core` 必填，映射核心编号到描述；覆盖范围由教学材料决定，不从候选题反推，描述不得重复，且须在合并前固定。`targets` 可省，只有 `core_coverage`、`variation`、`duplicate`（重复率上限）三项可调且须在 `[0,1]`；硬约束固定为 100%。`explanations` 仅在指标未达时为必需项，按指标名给出 `{"cause":"原因","supplement":"建议补充的材料"}`。配置 `quality` 但无 `--review` 时 `quality` 返回 `pending`；缺失审核项、未逐题覆盖全部候选或摘要不一致会拒绝统计。

`coverage_plan.py ... --review` 的 `review.json` 按题号记录：

- **覆盖复核（使用 `--review` 即可，字段按需；可为部分候选，未审题不计覆盖）**：`decision` 必填（`pass` / `revise` / `reject`）；`content_decision`、`metadata_decision` 可选（若填写，总体 `pass` 时不得为其他值）；`reason`、`repair_scope` 可选（用于退回修复建议）；`accepted_delta` 在 `decision == "pass"` 时必填且必须显式包含 `judgments`，各维度只能是题目声明范围的子集。只有 `pass` 的题按 `accepted_delta` 计正式覆盖；`revise`、`reject` 和未审题不计入已复核覆盖。扩展判断按等级筛除，混合题只保留独立成立的素材内判断。退回修复槽只在该题仍有未被其他通过题覆盖的声明判断时生成；若全部声明判断已被其他题覆盖，不保证生成 `repair_task_id` 对应槽，缺口仍以 `missing` 为准。
- **质量复核（配置 `quality` 时必需，且 `review.json` 必须逐题覆盖全部候选）**：每条记录还必须有 `question_sha256`（题面字符串 UTF-8 原样摘要，与题面一致）、`reason`（非空理由）、布尔值 `correct`（学科内容、模型与推导正确性）、`supported`（依据及等级）、`solvable`（完整可解）、`teaching`（有教学价值）、`variation`、`duplicate`，以及 `core_map`（对象，键属于 `quality.core`；未通过填 `{}`）与 `decision`。条件必填项：`variation` 为 true 时给 `new_obligation`；`duplicate` 为 true 时给 `duplicate_of`（须为另一候选、不映射核心且 `variation` 为 false）；声称跨章时（`task_type == "cross_chapter"` 或 `coverage_delta.chapters` 非空）必须给布尔 `dependency`，非跨章填 false 或省略；`pass` 的题还须给 `accepted_delta`（含 `judgments`）。`core_map` 映射的判断须在 `judgment_support` 中且不得为 `extension`。
- **质量口径与审核边界**：只有通过全部复核关卡、有独立教学价值且不重复的题才进入 `admitted` 并参与变式率与核心覆盖统计；`decision` 为 `pass` 的题须满足 `correct`、`supported`、`solvable`、`teaching`、`!duplicate`，声称跨章时还须 `dependency`，且 `core_map` 指向的判断须在 `accepted_delta.judgments` 中且非 `extension`。`correct`、`supported`、`solvable` 在全部候选上按 100% 核算；`dependency` 只在声称跨章的候选上按 100% 核算，没有声称跨章题时零分母报 `N/A`，不参与达标判断。优化指标：`core_coverage` = 覆盖核心数 / 核心目标总数（默认目标 0.9）、`variation` = 有效变式数 / `admitted` 题数（默认目标 0.4）、`duplicate` = 重复题数 / 候选总题数（默认上限 0.1）；任何零分母均报 `N/A`，不折作满分、不参与达标判断；重复率为上限（`<=`），其余为下限（`>=`）。未达项写入 `gaps`，对应 `explanations` 必填。输出 `quality` 对象含 `status`（`pending` / `reviewed`）、`hard`、`goals`、`admitted`、`covered_core`、`missing_core`、`gaps`。脚本只核对摘要、声明一致性和引用形式，不替代重解和语义判断；原始题包状态仍为 `draft`。
