# ModernCppAtlas

> **C++11 到 C++26 的现代 C++ 特性图谱**：每个特性配可编译示例、固定 commit 的真实项目证据、进阶用法与开源库联动。

[![CI](https://github.com/zyuhao7/ModernCppAtlas/actions/workflows/ci.yml/badge.svg)](https://github.com/zyuhao7/ModernCppAtlas/actions/workflows/ci.yml) [![Content License](https://img.shields.io/badge/content-CC%20BY%204.0-lightgrey)](LICENSE-CONTENT) [![Code License](https://img.shields.io/badge/code-MIT-blue)](LICENSE)

**在线阅读：** <https://zyuhao7.github.io/ModernCppAtlas/>

快速入口：[按使用场景](https://zyuhao7.github.io/ModernCppAtlas/features/scenarios/) · [按标准版本](https://zyuhao7.github.io/ModernCppAtlas/features/) · [按难度](https://zyuhao7.github.io/ModernCppAtlas/features/difficulties/) · [证据索引](https://zyuhao7.github.io/ModernCppAtlas/evidence/)

## 这是什么

不是语法速查表，也不是 API 参考手册。每个特性回答四个问题：

1. 它解决什么问题，没有它时怎么写？
2. 真实开源项目怎么用它（可点击到具体 commit 与行号）？
3. 进阶怎么用，有哪些陷阱和边界？
4. 能和哪些开源库组合，组合的收益与代价是什么？

每个 A 级条目还带一个可直接编译运行的示例：多个编号场景、中文注释、稳定输出，页面把程序输出原样贴出来并逐场景解释。

## 当前规模

| 标准  | 条目 | 其中 A 级 | 说明                                        |
| ----- | ---- | --------- | ------------------------------------------- |
| C++11 | 55   | 53        | 语言基础、容器和并发                        |
| C++14 | 11   | 11        | 泛型 lambda、变量模板和库工具               |
| C++17 | 34   | 34        | 库设施、类型工具和对象生命周期              |
| C++20 | 39   | 38        | 含 concepts、ranges、协程，modules 为 B 级  |
| C++23 | 20   | 12        | 含 `std::expected`、`std::print` 与 ranges  |
| C++26 | 4    | 0         | 反射、就地固定容量容器、文本编码与 `#embed` |

合计 **163 个条目**（148 条 A 级、14 条 B 级、1 条 C 级）、**479 条证据**、**148 个可编译示例**、**25 张库联动卡片**，语料固定到 **21 个开源仓库**的具体 commit。当前处于单人维护阶段，已发布证据全部为 `manual` 级。

## 不是什么

- 不是 C++ 入门教程（假定读者会 C++03）。
- 不是 cppreference 的全量 API 索引。
- 不做性能排名，只引用可复现的公开数据。
- 不收录无真实项目证据的“纸上特性”。
- 不自己维护编译器支持矩阵，直接引用 cppreference 并注明读取日期。
- 不以条目数量作为成功标准。

## 内容分级

| 级别             | 定位                       | 证据                         | 示例            | 单条耗时  |
| ---------------- | -------------------------- | ---------------------------- | --------------- | --------- |
| **A · 深度条目** | 高频、易误用、有库联动价值 | ≥3 条，至少 1 条来自生产路径 | ≥1 个可编译示例 | 6–10 人时 |
| **B · 标准条目** | 常规特性，讲清用法与边界   | ≥2 条                        | 可选            | 3–5 人时  |
| **C · 索引条目** | 低频或证据稀薄             | ≥1 条                        | 否              | 1–2 人时  |

只有 A/B 级算“完整条目”。C 级页面显示“索引条目，正文待补”，不计入覆盖率与证据强度指标。

## 内容结构

每个特性一个 Markdown 文件，YAML frontmatter + 固定章节。A 级七节：

| 章节         | 内容                                      | 篇幅参考     |
| ------------ | ----------------------------------------- | ------------ |
| 解决什么问题 | 痛点与旧写法对比                          | 300 字       |
| 基础用法     | 最小可编译示例 + 输出，或多场景示例与解读 | 1 示例 + 200 |
| 进阶用法     | 组合、泛型、性能相关细节                  | 800          |
| 真实项目证据 | 项目 / 路径 / commit / 用法 / 为什么典型  | 表格         |
| 陷阱与边界   | 生命周期、未定义行为、可移植性            | 500          |
| 库联动       | 与哪些库组合、收益与代价                  | 409          |
| 横向对比     | 替代方案与跨标准演进                      | 500          |

B 级只写问题、基础用法、证据、陷阱、横向对比。写作规则：删除一切不能帮助读者判断“该不该用、怎么用、什么时候别用”的内容。篇幅是写作参考，不由 CI 强制。

示例的约定：

- 放在 `examples/cppNN/<snake_case>.cpp`，标准由目录决定，文件名不参与判断。
- 3–6 个编号场景，输出形如 `[2] emplace apple inserted = false`，每个场景只演示一个机制。
- 输出必须确定：不打印随机值、地址、核数或计时；需要展示随机性时断言取值范围。
- 快照放在 `examples/expected/cppNN/<name>.out`，由 `verify_examples.py --run` 逐字节比对。
- 页面把输出贴进“基础用法”，并逐场景解释，而不是让读者自己跑。

## 证据标准

一条证据必须同时满足：

- 指向固定 commit，禁止 `main`、`master`、tag 等浮动链接。
- 文件路径与行号可验证，链接格式为 `blob/<commit>/<path>#Lx-Ly`。
- 许可证为 MIT、Apache-2.0、BSD-2/3-Clause、BSL-1.0、CC0-1.0 等宽松协议；MPL-2.0、GPL、AGPL 项目只记录位置，不摘录代码。
- 摘录不超过 15 行、1200 字符，且保留理解用法所需的上下文。
- 排除生成代码、vendored 第三方目录与明显反模式；测试代码可用，但不能作为唯一证据。
- 至少一名审核者确认“用法典型且正确”；`verified` 需要两名不同审核者，其中至少一名不是作者。审核者必须是真实参与复核的人，禁止虚构或挂名。

**生成代码默认拒绝。** 扫描器会跳过 `single_include`、`bundled`、`vendored` 等已知目录，但目录排除只是第一道过滤，不是完整检测。生成文件要作为证据，必须同时满足：

- 它是用户实际使用或分发的唯一形式，手写源不可直接引用；
- 固定 commit 下的内容是稳定的，并且确实展示了预期 API 或惯用法；
- 证据显式标记 `"generated": true`，填写 `submitted_by`，并提供 `generated_review`：至少一名不是提交者的审核人、审核日期与书面理由。

例外会在证据页显示“生成代码（例外已评审）”，不会混在普通证据里。缺少标记、缺少独立审核人或理由为空时 CI 拒绝。

**主张与证据账本。** 特性页 frontmatter 的 `claims` 把可检验的主张映射到证据 ID：

```yaml
claims:
  - id: c1
    statement: "读路径用 shared_lock 快速命中，未命中再升级为 unique_lock 创建并二次检查"
    evidence: [ev-mold-shared-mutex-output-section-001]
review:
  author: "zyuhao7"
  level: manual
  reviewers: ["zyuhao7"]
```

规则：

- A 级条目必须提供账本；B、C 级可选，但有账本时同样适用以下约束。
- 一条主张只能引用属于该特性的已发布证据（`manual` / `verified`）。
- 该特性的每条已发布证据都必须被至少一条主张引用；孤证说明页面没有说明它支持什么。
- 账本中的主张必须能在正文或证据页找到对应论述，不能只写 `id` 占位。
- `review.level: manual` 表示至少一人复核，允许作者自审；`verified` 表示两名不同审核者，且至少一人不是作者。`review.reviewers` 必须真实。

账本会渲染到站点页面的“主张与证据”表格，并随正文一起审阅。只有 `verified` 才显示“双审”；单审页面不会伪装成双审。

证据分四级：

| 等级        | 含义                                              | 展示                       |
| ----------- | ------------------------------------------------- | -------------------------- |
| `verified`  | 自动校验 + 两名不同审核者，其中至少一名不是提交者 | 进入正文，绿色标记         |
| `manual`    | 作者人工提交，自动校验通过，尚无第二审核者        | 进入正文，黄色“单审”标记   |
| `candidate` | 扫描器发现但未复核                                | 只进内部报告               |
| `stale`     | 曾可用，但仓库删除、历史改写或许可证变化导致失效  | 从正文移除，保留记录与原因 |

**单审与双审。** `manual` 证据至少一位审核者并记录 `verified_at`；`verified` 证据需要两位不同审核者、至少一位不是 `submitted_by` 填写的提交者，并记录日期。没有第二人真实复核时保持 `manual`。

**关于失效：** 固定 commit 的 permalink 中行号不会漂移，因此月度任务不重比摘录原文。它做两件事：发现同一特性的更新用法；对已发布证据做结构性存活检查（仓库、commit、路径、许可证）。存活检查失败时自动开 issue，不直接改动数据；维护者确认后运行 `tools/check_evidence_freshness.py --apply-stale` 降级，并同步修正相关主张账本和库卡片。网络或 API 限流记为 `unknown`，不会触发降级。

## 社区投稿与审核流程

接受社区投稿。流程如下：

1. **提交 Issue / PR**，填写特性 ID、项目 URL、固定 commit、路径与行号、许可证、用法说明、为什么典型。
2. **自动校验（CI）**：
   - commit 与路径存在，行段在文件范围内；
   - permalink 使用固定 commit；
   - 许可证在白名单内；
   - 摘录长度未超限；
   - 证据未重复；
   - `id` 与 `standard` 一致，日期字段是有效的日历日期；
   - 主张账本引用的证据存在且属于该特性，没有未被引用的已发布证据；
   - 已发布证据中至少一条不是测试代码；
   - `review` 与证据审核人数满足单审/双审规则；
   - 生成代码已标记，且例外有独立审核人与书面理由；
   - 编译器下限与 `data/compilers.yaml` 一致，并指向对应标准的 cppreference 表；
   - A/B 级“基础用法”代码块带 `<!-- compile -->` 标记，并在页面标准下编译通过；
   - 示例代码在对应标准下编译通过，运行输出与快照一致。
3. **人工复核**：
   - 领域审核：用法是否正确、是否典型、是否反模式；
   - 证据审核：可追溯性、许可证、上下文是否断章取义；
   - 主张审核：正文中可检验的说法是否逐条落入账本，账本是否真的由证据支持。
4. **定级与合并**：通过后按审核人数标记 `manual` 或 `verified`；有争议时以标准文本、提案或编译器实际行为为准，要求提供最小可复现示例。
5. **失效处理。** 月度任务发现结构性失效后开 issue。维护者确认后标记为 `stale`，保留原定位、理由和日期，并更新引用该证据的主张和库卡片。证据少于当前分级要求时，补充可核验证据或调整分级。若上游仓库已删除，从语料清单中移除该仓库。

单人维护阶段，新条目默认 `manual`。引入第二名审核者后再开放 `verified`，避免把“单人确认”包装成“双人复核”。

## C++26 收录政策

当前已收录 4 个 C++26 条目，均为 B 级；`std::text_encoding` 依据 GCC 14，`#embed` 依据 GCC 15 与 Clang 19 扩展实现，其余两项依据 GCC 16 实验实现，尚无支持的版本栏记为 `未支持`。新增时按以下规则标记：

已投票通过的提案与仍在讨论的草案都收录，但严格标记：

- `status: final`：已进入标准草案（Committee Draft）或已投票通过。
- `status: draft`：仍在演进，页面顶部显示“草案，可能变更”，并注明提案编号与编译器实验性支持开关。
- `status: deprecated`：被标记废弃，给出替代方案与迁移方式。
- `status: removed`：被后续提案替代或移除，保留条目并指向替代方案。

## 新增一个条目

以 A 级条目为例：

1. 复制 `data/features/` 下同标准的现有页面，改 `id`（必须等于文件名去 `.md`，且前缀与 `standard` 一致）、`title`、`compilers`、`last_verified`。
2. 在 `data/evidence/` 下每条约 3 个证据文件，填固定 commit、路径、行段、许可证与摘录；摘录必须与 commit 原文一致。
3. 在 frontmatter 的 `claims` 中把每条可检验主张映射到证据 ID，保证没有孤证。
4. 写 `examples/cppNN/<name>.cpp`，跑 `uv run tools/verify_examples.py --run --update-expected` 生成快照，再把输出贴回页面。
5. 本地跑一遍 `uv run tools/validate.py --check-corpus`、`uv run tools/check_snippets.py --compiler g++-14` 与单元测试。
6. 按 `.github/pull_request_template.md` 的清单自查后提交 PR。

## 构建与演示示例

示例编译到 `build/examples/<标准>/`，不写入源码目录；二进制不提交：

```bash
make examples   # 编译全部示例
make run        # 编译并逐个运行
make verify     # 编译运行并比对 examples/expected 快照
make clean      # 删除 build/
```

只编译一个示例可以直接指定目标：

```bash
make build/examples/cpp11/unordered_map
```

完整构建需要 GCC 14，或使用 Clang 18 搭配支持 C++23 `<print>` 的标准库。用 `make examples CXX=g++-14` 选择编译器。

## 本地验证

按 CI 顺序执行：

```bash
uv run tools/fetch_corpus.py                  # 拉取固定 commit 的语料
uv run tools/scan/scan.py                     # 输出候选到 .cache/candidates.json
uv run tools/check_evidence_freshness.py      # 检查已发布证据的上游结构是否仍存在
uv run tools/validate.py --check-corpus       # 校验 schema、固定链接、路径与行段，并比对摘录原文
uv run tools/verify_examples.py --compiler g++-14 --run  # 编译运行并比对 examples/expected 输出快照
uv run tools/check_snippets.py --compiler g++-14  # 编译正文中标记的代码块
uv run python -m unittest discover -s tests -v  # 工具与输出目录安全边界回归测试
uv run tools/build_site.py && uv run --extra docs mkdocs build --strict  # 先生成再构建站点
uv run tools/check_links.py                   # 站内链接与锚点检查（需先构建站点）
uv run tools/check_search.py                  # 中文搜索冒烟（需先构建站点）
```

`tools/validate.py` 默认校验数据契约。加 `--check-corpus` 后，从 `.cache/corpus` 核对未失效证据的固定 commit、路径、行段、许可证与摘录原文，缺失的历史 commit 会自动尝试浅拉取。标记为 `stale` 的记录仍需通过数据校验，包括失效理由和日期。

月度扫描在独立缓存中获取各上游默认分支。用 `uv run tools/fetch_corpus.py --latest` 获取版本，再用 `uv run tools/scan/scan.py --latest` 生成候选。扫描以本轮成功拉取的固定 commit 为准，并在候选报告的 `failed_fetches` 中列出失败仓库。若全部失败，扫描仍写出报告，然后以非零状态退出。

`build_site.py` 必须先于 `mkdocs`、`check_links.py`、`check_search.py`；顺序颠倒会检查到旧的 `.site-docs/`。

示例行为变化时，用 `uv run tools/verify_examples.py --run --update-expected` 更新 `examples/expected/` 下的输出快照，并在 PR 中说明预期变化。

格式化（与 CI 的 `format` job 一致）：

```bash
uv sync --group dev
make fmt         # 就地格式化并修复 lint
make fmt-check   # 只检查，失败即退出，可直接复现 CI
```

`make hooks` 会把 `.githooks/pre-commit` 软链到 `.git/hooks/`，提交时只检查暂存内容，格式不合规直接拒绝提交。

## 持续集成

`.github/workflows/ci.yml` 跑五个独立任务：

| 任务       | 内容                                                                                       |
| ---------- | ------------------------------------------------------------------------------------------ |
| `format`   | ruff、clang-format、mdformat 检查                                                          |
| `validate` | schema 与数据契约；拉取固定语料后逐条复核 permalink 与摘录原文                             |
| `tests`    | 工具链单元测试                                                                             |
| `examples` | GCC 14 与 Clang 18 双编译器矩阵，编译运行全部示例、比对快照、编译正文片段、`make examples` |
| `site`     | 生成站点源码、`mkdocs build --strict`、链接与中文搜索检查                                  |

`site` 通过后，`main` 分支的推送会部署到 GitHub Pages；`monthly.yml` 每月扫描候选用法并检查证据新鲜度，失败时自动开 issue。

## 参与贡献

- **低门槛参与 — 复核已有条目（推荐）**：使用 [证据 / 条目复核模板](.github/ISSUE_TEMPLATE/review_entry.yml) 提交人工复核意见，帮助将 `manual` 条目升级为双审 `verified`。
- 发现错误或有真实项目用例：提交 Issue。
- 新增或修订条目：提交 PR，并附固定 commit 的证据。
- 讨论标准细节：引用提案编号（Pxxxx 或 Nxxxx）或标准章节。
- 新增特性：先确认它是否有至少一条高质量真实用法；没有则只建 C 级索引条目。

## 许可证

- 正文与结构化数据：CC BY 4.0，全文见 [LICENSE-CONTENT](LICENSE-CONTENT)。
- 示例代码与工具脚本：MIT，全文见 [LICENSE](LICENSE)。
- 第三方项目摘录：遵循原项目许可证，并在证据条目中标注来源与许可证。弱 copyleft（如 MPL-2.0）与 GPL/AGPL 项目只记录位置，不摘录代码。
