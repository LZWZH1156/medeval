# medeval 自动迭代守则（AUTOPILOT）

本文件是自动化任务的唯一行动依据。每轮触发时按顺序执行，
不得跳步、不得编造、不得引入第三方依赖。

## 仓库

- 路径：`D:\DSH\medeval`，远程：https://github.com/LZWZH1156/medeval（账号 LZWZH1156）
- git 全局代理已配置：http://127.0.0.1:26800（系统代理端口变化时先核对）
- 测试命令：`cd D:\DSH\medeval && python -m pytest -q`（必须全过才可提交）
- 推送命令：`git push origin main`（先 `git add -A` + commit）

## 每轮流程

1. **复盘**：`git log --oneline -5`、读 `CHANGELOG.md` 与 `docs/ROADMAP.md`，
   写一段复盘（上轮做了什么、测试是否全过、CI 是否通过、遗留问题）。
2. **决策**：从 ROADMAP 的未完成项中选一项，按「面试价值 × 可行性 × 零依赖」排序取最高者；
   若 ROADMAP 全部完成，先写新方向提案到 `docs/PROPOSALS.md` 再选。
3. **开发**：实现该功能 + 至少 1 个新测试，运行全量测试；失败则修到全过为止。
4. **发布**：升小版本号（patch 修复 / minor 新功能）、更新 CHANGELOG 与 README 路线图、
   提交并推送；汇报提交 hash 与测试结果。
5. **记录**：把本轮复盘与决策追加到 `docs/ITERATION_LOG.md`（日期 + 做了什么 + 下一轮建议）。

## 红线

- 不引入任何第三方依赖（保持零依赖卖点）；
- 示例数据必须虚构，不得包含真实患者信息或个人隐私；
- 不删除已有测试；不改动已发布版本的 API 语义（破坏性变更需升 major 并记录）；
- 网络/推送失败时先诊断代理（127.0.0.1:26800），不要反复盲推；
- 每轮只做一个 ROADMAP 项，宁可小步快跑。

## 决策优先级（示例）

1. 指南语料评测集模板（高血压 / 糖尿病 / CKD）——直接服务评测岗作品集
2. 裁判校准 golden set 工具——LLM-as-judge 是大厂评测岗高频考点
3. PyPI 发布准备（打包检查、twine dry-run）
4. HTML 报告图表（纯 SVG，无 JS 依赖）
