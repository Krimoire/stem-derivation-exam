# 推导 DAG 契约

用 `stem-derivation/graph/v1`，见 [静止出发的完整图](../fixtures/graphs/electric-to-magnetic.json)。`evidence` 为素材编号列表或带 `id` 的原文记录列表，节点引用必须存在。节点写 `id/kind/chapter/inputs/outputs/relation/assumptions/evidence`；每个端口写 `name/type/unit`，方向和符号约定放在适用条件。边用 `from/from_port/to/to_port/kind`，类型、单位严格一致；每个输入只有一个来源，尚待接线的输入端口标 `external:true`。同名证据冲突、缺端口、重复接线和环均拒绝。

`replace` 的 [完整 spec](../fixtures/specs/initial-energy-replacement.json) 把从静止的 K1=W 换成带初动能的 K1=K0+W。`target_nodes` 必须连通；`replacement.nodes/edges` 只含替换段内部。入边按 `input_bindings` 的 old_to/old_port → new_to/new_port 映射，出边按 `output_bindings` 的 old_from/old_port → new_from/new_port 映射。保留下游所有分支。写 `new_obligations` 和 `recovery_condition`，说明原解在哪一步失效、什么条件下能恢复。

`compose` 接两个 ID 不冲突的图。示例 spec：

```json
{"source_output":{"node":"speed","port":"v"},"target_input":{"node":"radius","port":"v"},"dependency_evidence":"电场所得速率决定粒子进入磁场后的轨道半径"}
```

脚本检查连线，还需从最终设问逆查这条边：半径可能需要速率，而周期可约去速率。不能用放在同一张图上代替必要性证明。
