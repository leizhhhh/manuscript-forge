# Manuscript Forge 中文说明

> 本文件是 `SKILL.md` 的中文可读版，便于发布、审阅和维护。Codex 的 Skill 触发入口仍以英文 `SKILL.md` 中的 frontmatter 为准。

## 概览

使用本 Skill 建立可审计的论文图表工作流：配置数据来源，把每个图表连接到脚本和输出文件，生成可用于稿件的图表资产，并在投稿前检查图表、表格、标签和引用的一致性。

本 Skill 不得编造数据、结果、引用、设备参数或实验设置。原始数据应保持只读。不要把私有数据集、凭据、模型权重或大型结果目录复制进 Skill 包。

## 工作流

1. 确认项目根目录，并阅读本地规则文件，例如 `AGENTS.md`。
2. 使用 `assets/templates/project_config.yaml` 选择或创建项目配置。
3. 用以下两种模式之一配置数据来源：
   - `script-generated`：运行或描述一个脚本来生成派生数据。
   - `user-imported`：检查用户提供的文件、文件夹或外部结果目录。
4. 根据 `assets/templates/figure_spec.yaml` 创建或更新图表规格。
5. 使用 `scripts/generate_plot_script.py` 生成或更新作图脚本。
6. 使用 `scripts/render_figure.py` 运行生成的脚本，让输出保存到项目图表目录，而不是 Skill 目录。
7. 使用 `scripts/generate_latex_scaffold.py` 生成 LaTeX 图表或表格片段；插入稿件前必须审阅。
8. 使用 `scripts/audit_manuscript_figures.py` 检查 LaTeX 标签、引用、图表文件、标题和位置。
9. 在应用期刊规则前，使用 `scripts/fetch_journal_requirements.py` 拉取并缓存目标期刊要求。
10. 当用户想在 Codex 中使用该 Skill 时，使用 `scripts/install_local_skill.py` 安装或同步本地 Skill。
11. 当用户想发布或分享该 Skill 时，使用 `scripts/package_skill.py` 打包。
12. 发布前使用 `scripts/run_demo_project.py` 运行端到端 demo。
13. 记录命令、路径、校验和以及未解决的验证警告。

## 数据来源

当用户想要一个易用的数据来源设置流程时，从 `scripts/init_data_source.py` 开始。用户已经导入文件或文件夹、需要 Codex 推断结构时，使用 `scripts/inspect_data_source.py`。作图或打包前，使用 `scripts/check_data_manifest.py` 检查数据清单。

详细字段说明见 `references/data_manifest_schema.md`。

### 脚本生成数据

当数据需要通过运行脚本生成时，使用该模式。运行昂贵、破坏性或耗时较长的命令前必须先询问用户。记录：

- 命令和工作目录
- 脚本路径和校验和
- 参数
- 生成的输出
- 可用时记录输出校验和
- 时间戳

未经用户明确批准，不要覆盖已有结果文件。

### 用户导入数据

当用户让 Codex 使用 CSV、Excel 工作簿、MAT 文件、NPZ 文件、图片文件夹或结果目录时，使用该模式。能自动检查的内容先自动检查，然后只询问缺失的语义信息，例如列名含义或哪个图使用该来源。

写入可复用清单时，优先使用 `%PAPER_DATA_ROOT%` 等环境变量或项目相对路径，而不是私有绝对路径。

## LaTeX 与作图

使用期刊规则时，先拉取当前官方作者指南，并缓存来源 URL、检查时间、原始页面、提取文本和清单草稿。把提取文本转为稿件修改前必须先审阅。

保守生成 LaTeX 源码：

- 使用选定的期刊模板。
- 保留已有稿件内容。
- 可根据图表规格生成图表或表格片段，但不要自动编辑稿件。
- 生成表格脚手架时使用 `booktabs`。
- 只有在用户要求或验证需要时才编译。

保守生成作图脚本：

- 从 manifest 读取输入。
- 从 figure spec 的 `plot` 块读取图表选择。
- 缺少文件或列不匹配时清晰失败。
- 默认导出适合稿件使用的 PDF。
- 在生成输出旁保存小型 run log。
- 保持原始数据只读。

计划中的生成规则见 `references/workflow.md`。

## 验证

按以下顺序运行验证：

```text
python scripts/check_data_manifest.py --manifest paper_data_manifest.yaml
python scripts/generate_plot_script.py --manifest paper_data_manifest.yaml --figure-spec figure_specs/figure01.yaml
python scripts/render_figure.py --manifest paper_data_manifest.yaml --figure-spec figure_specs/figure01.yaml
python scripts/generate_latex_scaffold.py --figure-spec figure_specs/figure01.yaml
python scripts/audit_manuscript_figures.py --manuscript main.tex --specs-dir figure_specs
python scripts/fetch_journal_requirements.py --url <official-author-guidelines-url> --project-config project_config.yaml
python <skill-creator>/scripts/quick_validate.py <path-to-this-skill>
python scripts/install_local_skill.py --dry-run
python scripts/package_skill.py --output-dir <release-output-dir>
python scripts/run_demo_project.py
```

稿件检查至少包括：

- 每个 `\ref{}` 都有对应的 `\label{}`
- 每个图表 label 都被引用
- 被引用的图表文件存在
- 标题存在
- 表格风格符合项目规则
- 生成资产不包含原始数据、凭据、大型缓存或模型权重

## 资源

- `assets/templates/project_config.yaml`：项目配置起始模板。
- `assets/templates/data_manifest.yaml`：数据清单起始模板。
- `assets/templates/figure_spec.yaml`：图表规格起始模板。
- `assets/templates/journal_requirements.yaml`：期刊要求缓存和清单结构模板。
- `assets/templates/matplotlib_figure.py`：生成的 Python/Matplotlib 脚本模板。
- `references/workflow.md`：工作流细节和里程碑顺序。
- `references/data_manifest_schema.md`：manifest 字段和示例。
- `scripts/init_data_source.py`：创建或更新 manifest 条目。
- `scripts/inspect_data_source.py`：检查文件和文件夹。
- `scripts/check_data_manifest.py`：验证 manifest 结构和路径。
- `scripts/generate_plot_script.py`：根据 manifest 和 figure spec 生成作图脚本。
- `scripts/render_figure.py`：验证 manifest 并运行生成的作图脚本。
- `scripts/generate_latex_scaffold.py`：生成待审阅的 LaTeX 图表或表格片段。
- `scripts/audit_manuscript_figures.py`：检查 LaTeX 标签、引用、标题和图表文件。
- `scripts/fetch_journal_requirements.py`：拉取并缓存官方期刊要求。
- `scripts/install_local_skill.py`：把本 Skill 安装或同步到本地 Codex skills 目录。
- `scripts/package_skill.py`：创建可分发 zip 和 sha256 manifest。
- `scripts/run_demo_project.py`：运行端到端 demo 项目和发布包 smoke test。
