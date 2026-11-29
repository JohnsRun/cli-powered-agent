---
name: Excel 文件差异比对
description: 比较两份 Excel 工作簿，按 Change ID 识别新增、删除和修改，并生成带红绿高亮的差异报告。
---

使用仓库中的 `.github/agents/excel_diff/compare_excel.py` 比较 Excel 文件，不要手动按行号比较或修改原始文件。

- 用户未提供两个输入文件时，先询问基准文件（before）和当前文件（after）的路径。
- 默认识别每个首行包含 `Change ID` 的工作表；按整个工作簿范围内的 `Change ID` 匹配记录，因此工作表顺序、记录行顺序不同，以及记录移到另一个工作表，都能被识别。
- `Change ID` 必须唯一且非空；遇到重复、缺失、公式键或无效工作簿时，说明脚本报错原因，不声称已完成比较。
- 在仓库根目录执行命令：

  ```sh
  python .github/agents/excel_diff/compare_excel.py "基准文件.xlsx" "当前文件.xlsx"
  ```

- 可用 `--output "报告路径.xlsx"` 指定报告路径。默认报告放在当前文件旁边；若目标已存在，指定新的报告路径，不覆盖输入文件或已有报告。
- 报告包含 Summary 和 Difference Report。Difference Report 逐列列出变更类型、Change ID、字段名、两侧工作表及单元格地址和值；新增值标绿，删除值标红，修改前值标红、修改后值标绿。
- 检查脚本结果与输出路径后，向用户报告新增、删除、修改记录数、变化单元格数和报告文件路径。原始工作簿不会被修改。
- 脚本按单元格存储值比较，不会计算 Excel 公式。
