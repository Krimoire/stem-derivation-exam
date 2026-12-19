# stem-derivation-exam

使用示例：根据这两节教材，最多出 6 道题。优先考推导中间步骤和跨章节应用，题面与解析分开列出。若材料不足，指出缺少的前提。

直接提供教材即可出题。需要保存、检查或复用题包时，按 [输出格式](SKILL.md) 准备学生卷 `questions.json` 和解析 `solutions.json`。以下命令从仓库根目录运行，使用 Python 3.10+ 标准库。`D` 为题包目录，`M` 为材料文件。

```bash
S=.  # 在技能根目录执行；其他位置请指定技能路径
D=.temp/round1
M=.temp/lesson.txt
python3 "$S/scripts/merge_pack.py" "$D/questions.json" "$D/solutions.json" "$D/pack.json" --source-material "$M"
python3 "$S/scripts/verify_pack.py" "$D/pack.json"
```

合并不会覆盖已有题包。默认仅使用教材内依据。仅当用户明确允许时，调用方在合并、校验、统计三条命令上都加 `--allow-extensions`。两份输入均不得写 `allow_extensions`；合并器记录调用范围，后续命令检查是否一致。请用实际要求的范围重新执行检查，题包和先前的校验报告都不能授权扩展。新增的实体规律即使写在题面也应标为扩展。结构检查不验证数学正确性。计划文件 `plan.json` 写 `{}` 即使用题包中的判断清单；还可指定 `nodes/edges/operations/families/chapters` 目标和 `task_slots` 选题需求。例如 `requires` 为 `{"judgments":["J1"]}` 时，只有覆盖 J1 才移除此需求。详见[覆盖约定](references/task-and-coverage.md)。

第一条命令按题包声明找缺口。如果已有逐题复核记录，可用第二条按实际考到的判断重新统计。`review.json` 按题号记录，例如 `{"Q1":{"decision":"revise","content_decision":"pass","metadata_decision":"revise","reason":"解法成立但证据 ID 错误","repair_scope":["evidence"],"accepted_delta":{"judgments":["J1"]}}}`。`content_decision` 和 `metadata_decision` 可分别记录内容与证据质量；只有总体 `decision` 为 `pass` 的题才按 `accepted_delta` 计正式覆盖，该范围必须是题目声明的子集。`revise`、`reject` 和未审题不计入已复核覆盖。按判断筛除扩展项；混合题可保留独立成立的素材内判断。退回时查看 `suggested_task_slots` 中的原题号、理由和待补判断。欠定题在 `identifiability_check` 内提供结构化反例；判断通过 `evidence_id` 数组引用本题证据。结构检查核对引用和反例形式，仍需对照原文、回代计算。

```bash
python3 "$S/scripts/coverage_plan.py" "$D/plan.json" "$D/pack.json"
python3 "$S/scripts/coverage_plan.py" "$D/plan.json" "$D/pack.json" --review "$D/review.json"
```

### 质量报告

在 `plan.json` 增加 `"quality":{"core":{"K1":"核心判断描述"},"targets":{"core_coverage":0.9,"variation":0.4,"duplicate":0.1},"explanations":{}}`。`targets` 可省，只有这三项可调。硬约束固定为 100%。`core` 覆盖范围由教学材料决定，不从候选题反推。无复核记录时仅返回 pending。缺失审核项会拒绝统计。

使用上述 `--review` 命令。每条记录另给 `question_sha256`（题面字符串 UTF-8 原样摘要）、`reason`、布尔值 `correct`（数学物理）、`supported`（依据及等级）、`solvable`（完整可解）、`teaching`（有教学价值）、`dependency`（跨章承重，非跨章填 false）、`variation`（变式为真须给 `new_obligation`）、`duplicate`（重复时给 `duplicate_of` 题号）。`core_map` 将核心编号映射到本题已核准的素材内判断，例如 `{"K1":"J1"}`；未通过填 `{}`。脚本核对题面摘要和声明一致性，不能替代重解和语义判断。

硬指标及重复率在整批候选上核算，跨章只统计声称跨章的题；有效题为通过全部复核且有独立教学价值的题。只用有效题计变式和核心覆盖。未达项在 `explanations` 按指标名填 `{"cause":"原因","supplement":"建议补充的材料"}`。`N/A` 不参与达标判断。`admitted` 是可用题号；原始题包状态仍为草稿。

用户提供范例题用于难度校准、或要求按专题广覆盖时，可用[规划器与完整输入示例](references/task-and-coverage.md#参考题难度校准)。规划文件放在题目工作目录，`target_judgments` 必须来自独立阅读素材建立的清单；`candidates` 只是拟议题槽，不是已验证题。每个指纹步骤含抽象 `operation`、输入/输出判断 ID 与成立条件。运行：

```bash
python3 "$S/scripts/plan_practice.py" "$D/practice-plan.json" --output "$D/practice-plan-result.json"
```

规划器只按覆盖增益、范例难度距离、覆盖轴分布和共享子链提示排序。可把此前候选的签名放入 `prior_signatures`。共享步骤不会自动判重复，也不会自动宣告题目正确；只在完整解法可照搬且没有新增独立判断时，由审核者标实质重复。未覆盖判断附带原因和建议补充项。

复杂变换或修订可另建 `audit.json`，运行通用检查器：

```bash
python3 "$S/scripts/audit_derivations.py" "$D/audit.json"
```

它校验变换定义域、条件、排除分支、端点、每条证明义务的说明，以及步骤依赖闭包中所有受影响结论/评分是否已复算。它不证明填写的依据正确。普通短题按 [验证清单](references/verification.md) 人工记录即可。

[推导图工具](references/chain-schema.md)使用示例：

```bash
python3 "$S/scripts/chain_ops.py" validate "$S/fixtures/graphs/electric-to-magnetic.json"
python3 "$S/scripts/chain_ops.py" replace "$S/fixtures/graphs/electric-to-magnetic.json" "$S/fixtures/specs/initial-energy-replacement.json" "$D/variant.json"
python3 -B -m unittest discover -s "$S/tests" -p test_skill.py
```
