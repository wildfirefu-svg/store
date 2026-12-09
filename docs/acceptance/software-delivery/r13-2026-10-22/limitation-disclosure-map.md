# 交付阻断残留 → 用户可见说明的映射（e484）

`residue-registry.json` 里 `blocks_delivery: true` 的 open 残留，表示当前交付物件在用户那里会直接出问题。
用户能读到的只有 `docs/user/known-limitations.md`；本表把每一件阻断项绑到文档里**具体一节**与**必须出现的一句话**，
由 `scripts/check_limitation_disclosure.py`（第 49 道门）逐行核对。

| 残留 | 章节锚点 | 必现文字 |
|---|---|---|
当前没有 `blocks_delivery: true` 的 open 残留：R-90 已于 e704 结案（r136 实机验证通过），本表暂为空。

判据见门的 docstring：锚点必须存在且唯一、必现文字必须落在**那一节正文**里；映射到不存在或已结案的残留算陈旧声明；
同一残留只能声明一处。本表只保证「用户被告知了一句明确的话」，这句说明是否充分由人审。
