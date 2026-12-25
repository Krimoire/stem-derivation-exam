# AGENTS.md

## 安装

本仓库即 skill 目录，入口 `SKILL.md`；须完整保留全部文件，目录名 `stem-derivation-exam`。按 harness 安装到用户级 skill 根：

- oh-my-pi：`~/.omp/agent/skills/stem-derivation-exam`
- dsh：`~/.dsh/skills/stem-derivation-exam`
- Codex：`~/.agents/skills/stem-derivation-exam`
- Claude Code：`~/.claude/skills/stem-derivation-exam`

一键命令见 [README 安装](README.md#安装)。

## 使用示例

```text
用 stem-derivation-exam 按这份教材出 3 道推导题：先给复习材料，再给独立学生卷、解析和评分点；严格只用原文。
```

## 维护

- 改动后运行：`python3 -B -m unittest discover -s tests -p test_skill.py`
- 行为、流程、字段、样例或读数变化时，同步更新 `SKILL.md`、`references/`、`fixtures/end-to-end/expected.json`、`tests/test_skill.py` 与 `README.md` 的受影响部分。
- 原始教材、整理稿保留不删不改；草稿、定稿与原始资料分开保存。
- 回归通过后提交；更新已安装副本时同步整个目录。
