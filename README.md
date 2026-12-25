# stem-derivation-exam

## 故事与初衷

> 昔者，作者修机器学习于大学，苦无专门之复习资料与习题，唯抱课纲强记，惨遭期末滑铁卢。兢兢业业一学期，一朝梦碎转头空。
>
> 既败，乃回顾数十载求学之途。初则受业填鸭，徒事刷题，久而惘然。继而遍寻学法，冀获捷径，然涉猎虽广，未及深究，终若走马观花。又进而求诸底层原理与高层抽象，欲执一理以通万法，然闻其理而自以为通，临题则无以自措。终乃悟：根基未固，径学高论不能自补其下；他人之解，亦不因闻之而尽为己有。于是复归习题，所求不在多，而在有意、有据、有质。
>
> 盖题目非为求量，实为试炼思维之场：学生须亲自推理，由反馈见基础之阙，辨其误解而正之，所思所学乃渐坚实。故曰：使思维于题目与实践中反复磨砺，乃成学之捷径。作者本此志，与 GPT-6.3-Astra 共研此 skill，参校诸家出题之法，以 DeepSeek-V4.1-Flash-1214 屡试屡改，期使出题质优而费省，能示原理之适用、推理之链与边界，而不徒易数套式；且可移用于数理诸科。

## 安装

本仓库本身就是一个 skill 目录，安装时保留全部文件，目录名用 `stem-derivation-exam`。任选所用 harness 的一键安装命令：

| Harness | 一键安装 |
| --- | --- |
| oh-my-pi | `git clone --depth 1 https://github.com/Krimoire/stem-derivation-exam.git ~/.omp/agent/skills/stem-derivation-exam` |
| dsh | `git clone --depth 1 https://github.com/Krimoire/stem-derivation-exam.git ~/.dsh/skills/stem-derivation-exam` |
| Codex | `git clone --depth 1 https://github.com/Krimoire/stem-derivation-exam.git ~/.agents/skills/stem-derivation-exam` |
| Claude Code | `git clone --depth 1 https://github.com/Krimoire/stem-derivation-exam.git ~/.claude/skills/stem-derivation-exam` |

其他支持 Agent Skills 的 harness 可装到 `~/.agents/skills/stem-derivation-exam`。更新已安装副本：

```bash
git -C <技能目录> pull --ff-only
```

## 核心理念与能力

**适用范围**：本 skill 专为数理学科设计，侧重原理推演、变式训练与知识点融合，供自学时配合教材做习题补充；它不替代基础课程与教材。

- **原文为本，补充另账**：先保留教材原文，再整理或复用配套复习材料。教材和整理稿分开长期保存，不随草稿清理；已有练习保留旧名和链接；原文缺失的补编稿不冒充原稿。原素材覆盖与补充知识覆盖分开统计。
- **默认受控补充**：缺少定义、公式推导或基础技巧时直接补讲；相邻知识能用原先修讲清时，在“补充知识”中注明来源与适用条件；需要全新理论体系或大量先修时，只列为后续建议。严格按教材或考纲时不引入新知识，已有原理的推导可展开，但不能通过改写复习稿把新增知识变成原教材内容。
- **交付以学生自推为中心**：默认给读者三份 Markdown：复习材料、学生卷与解析（含评分点和教师支撑表）。复习材料讲一般原理，不泄露本套题答案；教师版逐小问映射知识出处或先修。
- **按判断覆盖，不按题量凑数**：先固定原素材核心目标与补充目标，用独立判断而非题目数量衡量覆盖；只换参数、重复提示或可逐行照抄同解的题不重复记覆盖。
- **配套工具**：仓库内部保留题包的 JSON 合并、结构校验、复核与统计工具，也能从有限材料提炼考点，支持变式、跨章、逆向、欠定与测量设计等题型，并提供规划器、推导图检查和复杂变换审计。

完整规范见 [SKILL.md](SKILL.md)，任务与覆盖见 [任务构型与覆盖](references/task-and-coverage.md)，内部题包与记录格式见 [题包格式](references/pack-format.md)，验证清单见 [验证方法](references/verification.md)，推导图契约见 [推导图](references/chain-schema.md)。

## 标准出题流程：输入与输出

**人的入口**：把教材文本或文件、允许先修、题量或重点、是否严格按原文交给助手即可。例如：

- “按这段教材出 3 道推导题，给出复习材料、学生卷、解析和评分点，严格只用原文。”
- “用这份整理稿出一组变式与跨章题，补充知识单独标注并给教师支撑表。”
- “检查这批题的覆盖缺口和审核退回项，给出接下来要补的题槽。”

### 1. 定材料与目标

- **输入**：教材原文或可读整理稿、允许先修、题量或重点、严格模式或受控补充。
- **输出**：保留的原文与整理稿、原素材核心目标清单、补充目标清单。出题前先分列目标，明确哪些内容属于原文、哪些属于已讲清的补充或课堂外建议；严格模式不得把补充写成原文。

### 2. 写题与交付

- **输入**：上一步的原文、目标清单和先修限制。
- **输出**：默认三份 Markdown —— `00-复习材料.md`（先修、条件、公式、思路与误区）、`01-习题.md`（学生卷）、`02-解析.md`（推导、评分点、常见错误和教师支撑表）。
- **做法**：先定考点再写题，答案与评分点先于学生题面确定；每道题至少有一个新的独立判断，题面只写自然问题，不暴露内部字段或覆盖标签。写完后从学生视角逐题重解、回代边界、检查绕路与评分一致性，按 [验证方法](references/verification.md) 复核。

### 3. 内部检查与统计

- **输入**：题目与解答的 JSON 题包、依据原文、计划与逐题复核记录；这些 JSON 只在仓库内部流转，读者不必手填。
- **输出**：结构检查结果、覆盖缺口与补充题槽、带复核的质量报告。流程是内部合并题包、做结构校验、人工逐题复核，再用复核记录运行覆盖与质量统计；未复核只能看临时结果，退回题不进入正式覆盖，仅未覆盖的判断会生成修复建议。
- **范围开关**：使用已核准的补充知识时，在合并、校验和统计三步一致传入 `--allow-extensions`；纯基础卷和严格模式不传，输入文件不得自行宣称该开关。开关不能替代来源核对和教学判断。
- **契约**：字段、复核记录与质量报告格式见 [题包格式](references/pack-format.md)，覆盖与验证原则见 [任务构型与覆盖](references/task-and-coverage.md)、[验证方法](references/verification.md)。结构脚本只检查字段、引用和声明形式，不验证数学正确性。

## 可直接运行的端到端样例

仓库自带一套样例，输入都在 `fixtures/`，无需另写 JSON。命令需在仓库根目录运行，依赖 Bash 与 Python 3.10+（仅标准库）。

| 角色                       | 文件                                                |
| -------------------------- | --------------------------------------------------- |
| 学生题面                   | `fixtures/end-to-end/questions.json`                |
| 草稿解答、判断清单与评分点 | `fixtures/end-to-end/solutions.json`                |
| 覆盖与质量配置             | `fixtures/end-to-end/plan.json`                     |
| 逐题复核记录               | `fixtures/end-to-end/review.json`                   |
| 出题依据原文               | `fixtures/source-material/particle-acceleration.md` |
| 预期结果对照               | `fixtures/end-to-end/expected.json`                 |

整段放在子 shell 中，任一步失败即中止并清理临时目录；输入只读，合并结果只写入临时目录，不污染工作树：

```bash
(
  set -eu
  tmp="$(mktemp -d)"
  trap 'rm -rf "$tmp"' EXIT
  python3 scripts/merge_pack.py \
    fixtures/end-to-end/questions.json \
    fixtures/end-to-end/solutions.json \
    "$tmp/pack.json" \
    --source-material fixtures/source-material/particle-acceleration.md
  python3 scripts/verify_pack.py "$tmp/pack.json"
  python3 scripts/coverage_plan.py fixtures/end-to-end/plan.json "$tmp/pack.json" \
    --review fixtures/end-to-end/review.json
)
```

样例演示“合并 → 结构校验 → 带复核的覆盖与质量统计”。`quality` 是 `coverage_plan --review` 输出 JSON 报告中的一个对象，不是 `verify_pack.py` 的结果，也不是单独文件；没有复核记录时不带 `--review` 只能得到临时覆盖或 `pending`，不能作正式结论。

**Q3 与 Q4**：Q3 先由电场加速得到速度，速度又进入磁场半径关系，删去电场加速后半径题缺速度，因此是真实的跨章承重依赖，审核通过。Q4 的周期推导在半径与周期关系中约去了速度，最终周期不依赖电场加速；数学结果正确，但“电场→磁场”跨章承重声明不成立，因此 Q4 被标记退回。Q4 仍留在全部候选和跨章声明的分母内，只是不进入 `admitted` 与正式覆盖，也不否定粒子经历电场与磁场或其他关联（如 Q3 的半径依赖）。

**本示例的预期读数**（仅针对这个固定样例）：通过复核进入 `admitted` 的是 Q1–Q3，正确性、依据与可解性在全部候选上均通过。`coverage_plan --review` 报告中的四项读数为：

- 核心覆盖 `3/4`：核心目标 K1–K4 共 4 项，Q1–Q3 覆盖 K1–K3，K4 未覆盖。
- 变式率 `1/3`：`admitted` 的 3 道有效题（Q1–Q3）为分母，只有 Q2 是条件变式；Q4 未进入 `admitted`，不在分母。
- 重复率 `0/4`：全部 4 道候选为分母，无重复题。
- 跨章承重 `1/2`：全部候选中声称跨章的 Q3、Q4 共 2 道为分母，仅 Q3 承重成立；Q4 虽未进入 `admitted`，仍在跨章声明分母内。

这些 `miss` 是有意保留的示例，用来展示缺口和补充建议如何出现在报告中；Q4 的修复建议只针对其未覆盖的 J4，并非所有退回都会自动生成建议。重复率 `0/4` 为通过。实际核对以报告内容和 `fixtures/end-to-end/expected.json` 的 `coverage`、`quality`、`rejected_case` 为准。样例中的审核记录和读数仅是契约演示，不是出题能力、模型能力或教学质量的凭证。

独立运行仓库回归检查：

```bash
python3 -B -m unittest discover -s tests -p test_skill.py
```

## 质量指标与能力边界

### 质量指标

质量汇总只在带 `--review` 的 `coverage_plan.py` 调用中生成，位于该命令输出的 JSON 报告内；没有复核记录时只返回待定状态。硬约束固定要求全部通过，仅核心覆盖、变式率和重复率三项优化目标可调；核心覆盖范围由教学材料预先决定，不能从候选题反推。题目需通过复核、具有独立教学价值且不重复，才进入 `admitted` 并计入核心覆盖与变式率；退回题、未审题和重复题不计正式覆盖，但仍会出现在相关候选统计的分母中。硬约束与优化目标分开报告，零分母记为 `N/A` 不参与达标判断；未达项需说明原因与补充方向。

必要知识支撑率要求 100%，各类覆盖率按实际考到且审核通过的独立判断数除以该类目标数计算；原教材缺失时不推算其覆盖率。支撑表与补充覆盖由教师人工核验。完整字段、分母口径与报告规则见 [题包格式](references/pack-format.md#质量报告与逐题复核)，统计含义见 [任务构型与覆盖](references/task-and-coverage.md)。

### 能力边界

- **脚本只检查结构与流程**：合并、校验、覆盖统计、规划、审计和推导图工具都不证明数学正确性、题目可解性、依据充分性或教学价值；结构通过不等于题目成立。
- **人工判断不可省略**：原素材与补充分账、独立判断划分、隐藏条件与欠定反例、跨章删除测试、证明义务复算、评分动作与题面一致性、支撑表核验都需人工完成；样例审核记录不构成能力凭证。
- **不越过材料边界**：严格模式不引入新知识；受控补充须讲清来源、适用条件和推导并单列覆盖；材料无法支持的目标记为缺口，不靠删减目标、放宽等级或复制题目凑通过。

## 目录结构及参考与借鉴来源

### 目录结构

```text
.
├── README.md                      # 使用说明、流程与样例
├── AGENTS.md                      # 安装与维护流程
├── SKILL.md                       # 出题主规范
├── LICENSE
├── references/
│   ├── verification.md            # 定稿验证清单与修订审计
│   ├── task-and-coverage.md       # 任务构型、支持等级、覆盖与规划
│   ├── pack-format.md             # 题包、复核与质量记录格式契约
│   └── chain-schema.md            # 推导图工具契约
├── scripts/
│   ├── merge_pack.py              # 合并题面与草稿解答
│   ├── verify_pack.py             # 校验题包结构与证据声明
│   ├── coverage_plan.py           # 覆盖规划与质量汇总
│   ├── plan_practice.py           # 专题练习规划器
│   ├── audit_derivations.py       # 复杂变换审计记录检查
│   └── chain_ops.py               # 推导图校验与替换
├── fixtures/
│   ├── end-to-end/                # 端到端样例与预期结果
│   ├── graphs/electric-to-magnetic.json
│   ├── specs/initial-energy-replacement.json
│   ├── source-material/particle-acceleration.md
│   └── coverage-inventory.json
└── tests/
    └── test_skill.py              # 回归检查
```

### 参考与借鉴来源

本 skill 的若干设计取法于下列项目；仅列经原文核对且实际用于本项目者。它们是设计参考，并非运行时依赖。

- [textbook-writer-skills](https://github.com/cabbage2000-lab/textbook-writer-skills)：参考 `SKILL.md`、`references/exercise-design.md` 与 `profiles/stem.md` 中的示范—引导—独立练习梯度、Bloom 认知层次及逐题验证。本文的变式推导、DAG 和覆盖规则为本项目自行扩展。
- [university-teacher-skills](https://github.com/EtherealMingo/university-teacher-skills)：参考 `skills/quiz-generator/` 及其 `skills/ibook-skills/question-writing/` 底座中的概念优先级、题目设计与质量检查思路。
- [dsh-exam-gen](https://github.com/hj178250/dsh-exam-gen)：参考专项练习与变式说明的组织方式；本项目未采用其题库或考试专用流程。
