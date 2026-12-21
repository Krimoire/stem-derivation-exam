# stem-derivation-exam

> 昔者，作者修机器学习于大学，苦无专门之复习资料与习题，唯抱课纲强记，惨遭期末滑铁卢。兢兢业业一学期，一朝梦碎转头空。
>
> 既败，乃回顾数十载求学之途。初则受业填鸭，徒事刷题，久而惘然。继而遍寻学法，冀获捷径，然涉猎虽广，未及深究，终若走马观花。又进而求诸底层原理与高层抽象，欲执一理以通万法，然闻其理而自以为通，临题则无以自措。终乃悟：根基未固，径学高论不能自补其下；他人之解，亦不因闻之而尽为己有。于是复归习题，所求不在多，而在有意、有据、有质。
>
> 盖题目非为求量，实为试炼思维之场：学生须亲自推理，由反馈见基础之阙，辨其误解而正之，所思所学乃渐坚实。故曰：使思维于题目与实践中反复磨砺，乃成学之捷径。作者本此志，与 GPT-6.3-Astra 共研此 skill，参校诸家出题之法，以 DeepSeek-V4.1-Flash-1214 屡试屡改，期使出题质优而费省，能示原理之适用、推理之链与边界，而不徒易数套式；且可移用于数理诸科。

**适用范围**：本 skill 专为数理学科设计，侧重原理推演、变式训练与知识点融合，供自学时配合教材做习题补充；它不替代基础课程与教材。

先保留教材原文，再整理或复用配套复习材料。默认交付复习材料、学生卷、解析与评分点；复习材料讲一般原理，不泄露本套题答案。教师版附必要知识支撑表，逐小问映射材料出处/先修，必要知识支撑率要求 100%；原素材覆盖与补充知识覆盖分开统计。

默认文件为 `00-复习材料.md`（先修、条件、公式、思路与误区）、`01-习题.md`（学生卷）、`02-解析.md`（推导、评分点、常见错误和支撑表）。已有练习保留旧名和链接。教材和整理稿分开长期保存，不随草稿清理；原文缺失的补编稿不冒充原稿。

默认受控补充：缺少定义、公式推导或基础技巧时直接补讲；相邻知识能用原先修讲清时，在“补充知识”中注明来源与适用条件；需要全新理论体系或大量先修时，只列为后续建议。严格按教材或考纲时不引入新知识。已有原理的推导可展开，但不能通过改写复习稿把新增知识变成原教材内容。

出题前分列原素材核心与补充目标。教师版按“小问｜评分动作｜必要知识｜复习稿节号或先修｜学生需推导的部分”逐项核对，支撑率为有依据的必要步骤数 / 全部必要步骤数。缺一步就补教或退回。各类覆盖率分别用实际考到且审核通过的独立判断数 / 该类目标数，零分母为 `N/A`。原教材缺失时不推算其覆盖率。支撑表和补充覆盖手工核验，不由结构脚本自动评分。

### 可选结构化题包

按 [输出格式](SKILL.md) 准备 `questions.json` 和 `solutions.json`。以下 Bash 示例使用 Python 3.10+ 标准库。`D` 为题包目录，`M` 指向出题依据，补充条目另引复习稿章节。

```bash
S=.  # 在技能根目录执行；其他位置请指定技能路径
D=.temp/round1
M=.temp/lesson.txt
scope=()  # 基础卷或严格模式；使用已审核的受控补充时改为 scope=(--allow-extensions)
python3 "$S/scripts/merge_pack.py" "$D/questions.json" "$D/solutions.json" "$D/pack.json" --source-material "$M" "${scope[@]}"
python3 "$S/scripts/verify_pack.py" "$D/pack.json" "${scope[@]}"
```

合并不覆盖已有题包。新增知识即使已补教，依赖它的判断仍标 `extension`，不放进原素材 `quality.core`；能由原素材推得的公式展开仍是 `derivable`。两份输入均不得写 `allow_extensions`。仅当题包使用已核准的补充知识时，调用方在合并、校验和覆盖三步一致传 `--allow-extensions`；纯基础卷与严格模式不传。未讲清或未获支持的内容不得放行。结构检查不验证数学正确性。计划文件 `plan.json` 写 `{}` 即使用题包中的判断清单；还可指定 `nodes/edges/operations/families/chapters` 目标和 `task_slots` 选题需求。例如 `requires` 为 `{"judgments":["J1"]}` 时，只有覆盖 J1 才移除此需求。详见[覆盖约定](references/task-and-coverage.md)。

第一条命令按题包声明找缺口。如果已有逐题复核记录，可用第二条按实际考到的判断重新统计。`review.json` 按题号记录，例如 `{"Q1":{"decision":"revise","content_decision":"pass","metadata_decision":"revise","reason":"解法成立但证据 ID 错误","repair_scope":["evidence"],"accepted_delta":{"judgments":["J1"]}}}`。`content_decision` 和 `metadata_decision` 可分别记录内容与证据质量；只有总体 `decision` 为 `pass` 的题才按 `accepted_delta` 计正式覆盖，该范围必须是题目声明的子集。`revise`、`reject` 和未审题不计入已复核覆盖。按判断筛除扩展项；混合题可保留独立成立的素材内判断。退回时查看 `suggested_task_slots` 中的原题号、理由和待补判断。欠定题在 `identifiability_check` 内提供结构化反例；判断通过 `evidence_id` 数组引用本题证据。结构检查核对引用和反例形式，仍需对照原文、回代计算。

```bash
python3 "$S/scripts/coverage_plan.py" "$D/plan.json" "$D/pack.json" "${scope[@]}"
python3 "$S/scripts/coverage_plan.py" "$D/plan.json" "$D/pack.json" --review "$D/review.json" "${scope[@]}"
```

### 质量报告

在 `plan.json` 增加 `"quality":{"core":{"K1":"核心判断描述"},"targets":{"core_coverage":0.9,"variation":0.4,"duplicate":0.1},"explanations":{}}`。`targets` 可省，只有这三项可调。硬约束固定为 100%。`core` 覆盖范围由教学材料决定，不从候选题反推。无复核记录时仅返回 pending。缺失审核项会拒绝统计。

使用上述 `--review` 命令。每条记录另给 `question_sha256`（题面字符串 UTF-8 原样摘要）、`reason`、布尔值 `correct`（数学物理）、`supported`（依据及等级）、`solvable`（完整可解）、`teaching`（有教学价值）、`dependency`（跨章承重，非跨章填 false）、`variation`（变式为真须给 `new_obligation`）、`duplicate`（重复时给 `duplicate_of` 题号）。`core_map` 将核心编号映射到本题已核准的素材内判断，例如 `{"K1":"J1"}`；未通过填 `{}`。脚本核对题面摘要和声明一致性，不能替代重解和语义判断。

硬指标及重复率在整批候选上核算，跨章只统计声称跨章的题；有效题为通过全部复核且有独立教学价值的题。只用有效题计变式和核心覆盖。未达项在 `explanations` 按指标名填 `{"cause":"原因","supplement":"建议补充的材料"}`。`N/A` 不参与达标判断。`admitted` 是可用题号；原始题包状态仍为草稿。

用户提供范例题用于难度校准、或要求按专题广覆盖时，可用[规划器与完整输入示例](references/task-and-coverage.md#参考题难度校准)。规划文件放在题目工作目录，`target_judgments` 必须来自独立阅读素材建立的清单；`candidates` 只是拟议题槽，不是已验证题。每个指纹步骤含抽象 `operation`、输入/输出判断 ID 与成立条件。综合候选可选填 `composition`（模式、具体依赖删除测试、认知操作），估算规模可选填 `calculation_load`（标量运算数、向量宽度、矩阵乘法次数、所需近似位数）；脚本只验证这些记录字段，不验证其语义，也不以此自动计分。运行：

```bash
python3 "$S/scripts/plan_practice.py" "$D/practice-plan.json" --output "$D/practice-plan-result.json"
```

规划器只按覆盖增益、范例难度距离、覆盖轴分布和共享子链提示排序。可选 `composition` 记录候选组合模式、具体必要依赖/删除测试及学生认知动作；可选 `calculation_load` 粗记手算规模。这些字段只保存作者声明，不参与覆盖分数，也不证明组合必要或计算负担真实。审核者须逐个删除被声称必要的输入，检查题是否仍可绕路解出；覆盖新增只按具体设问、评分动作与独立推理核准。共享步骤不会自动判重复；只有完整解法可照搬且无新增独立判断时，由审核者认定实质重复。未覆盖判断附带原因和建议补充项。

复杂变换或修订可另建 `audit.json`，运行通用检查器：

```bash
python3 "$S/scripts/audit_derivations.py" "$D/audit.json"
```

它校验变换定义域、条件、排除分支、端点、每条证明义务的说明，以及步骤依赖闭包中所有受影响结论/评分是否已复算。变换相关的对象合法性、退化分支和极值比较可分别记在 `object_checks`、`degenerate_cases`、`extrema_checks`。脚本只校验记录结构，不证明填写的依据正确。普通短题按 [验证清单](references/verification.md) 人工记录即可。

[推导图工具](references/chain-schema.md)使用示例：

```bash
python3 "$S/scripts/chain_ops.py" validate "$S/fixtures/graphs/electric-to-magnetic.json"
python3 "$S/scripts/chain_ops.py" replace "$S/fixtures/graphs/electric-to-magnetic.json" "$S/fixtures/specs/initial-energy-replacement.json" "$D/variant.json"
python3 -B -m unittest discover -s "$S/tests" -p test_skill.py
```

### 参考来源

本 skill 的若干设计取法于下列项目；仅列经原文核对且实际用于本项目者。它们是设计参考，并非运行时依赖。

- [textbook-writer-skills](https://github.com/cabbage2000-lab/textbook-writer-skills)：参考 `SKILL.md`、`references/exercise-design.md` 与 `profiles/stem.md` 中的示范—引导—独立练习梯度、Bloom 认知层次及逐题验证。本文的变式推导、DAG 和覆盖规则为本项目自行扩展。
- [university-teacher-skills](https://github.com/EtherealMingo/university-teacher-skills)：参考 `skills/quiz-generator/` 及其 `skills/ibook-skills/question-writing/` 底座中的概念优先级、题目设计与质量检查思路。
- [dsh-exam-gen](https://github.com/hj178250/dsh-exam-gen)：参考专项练习与变式说明的组织方式；本项目未采用其题库或考试专用流程。

上述目录名按原文核对记录 `S-261218-出题skill原文核对.md` 摘录。GitHub API 本次因 rate limit 未能复查实时树；链接指向项目仓库，若上游改名或迁移，请以其当前目录为准。
