---
id: cpp23.ranges-fold
title: std::ranges::fold_left 折叠算法
standard: C++23
kind: library
category: [算法, 范围]
difficulty: 2
status: final
tier: A
compilers: {gcc: "13", clang: "18", msvc: "19.35"}
tags: [fold_left, fold_right, ranges, 折叠, 累加]
alternatives: [std::accumulate, 手写循环, std::reduce, transform_reduce]
proposal: P2322R6
last_verified: "2026-12-05"
claims:
  - id: c1
    statement: "IPC 标签序列用 ranges::fold_left 拼成 JSON 数组文本"
    evidence: [ev-hyprland-ranges-fold-json-001]
  - id: c2
    statement: "纯文本模式用 fold_left 拼接逗号分隔标签"
    evidence: [ev-hyprland-ranges-fold-plain-002]
  - id: c3
    statement: "通知图标候选序列用 fold_left 与 std::plus 合并字形串"
    evidence: [ev-hyprland-ranges-fold-icons-003]
review:
  author: "zyuhao7"
  level: manual
  reviewers: ["zyuhao7"]
---

## 解决什么问题

把一个范围折叠成单个值时，标准库长期只有 `std::accumulate`。它接受一对迭代器，不接收范围，也不理解投影；调用方要写 `begin()` / `end()`，想对元素做变换还得再套一层 `std::transform`。手写循环虽然直观，却把累加、分隔符和边界处理混在一起。

P2322R6 在 C++23 增加 ranges 版的折叠算法：`fold_left`、`fold_right`、`fold_left_first`、`fold_right_last` 以及带迭代器返回值的变体。它们直接接收范围、初值和合并函数，用一条表达式表达“从头或从尾，把元素依次合并进累加器”。

## 基础用法

`std::ranges::fold_left(range, init, op)` 从第一个元素开始，把 `op(acc, element)` 的结果作为新的累加器；空范围直接返回 `init`。

<!-- compile -->

```cpp
#include <algorithm>
#include <functional>
#include <iostream>
#include <string>
#include <vector>

int main() {
  std::vector<int> values{1, 2, 3, 4};
  auto sum = std::ranges::fold_left(values, 0, std::plus<>());
  std::cout << sum << '\n';

  std::vector<std::string> tags{"alpha", "beta", "gamma"};
  auto joined =
      std::ranges::fold_left(tags, std::string{},
                             [](std::string acc, const std::string& tag) {
                               return acc.empty() ? tag : acc + ", " + tag;
                             });
  std::cout << joined << '\n';
}
```

输出为 `10` 和 `alpha, beta, gamma`。第一次折叠用现成的 `std::plus<>`；第二次用 lambda 处理分隔符，初值是空字符串，因此第一项不需要前置逗号。

完整示例见 [`examples/cpp23/ranges_fold.cpp`](../../examples/cpp23/ranges_fold.cpp)，六个场景的输出为：

```text
[1] sum: 10
[2] product: 24
[3] joined: alpha, beta, gamma
[4] longest: alpha
[5] empty sum: 0
[6] csv: 1,2,3,4
```

场景 1 与 2 用 `std::plus<>`、`std::multiplies<>` 做数值折叠；场景 3 拼接字符串；场景 4 在折叠过程中保留最长元素；场景 5 验证空范围返回初值；场景 6 把整数序列转成 CSV 文本。

## 进阶用法

**合并函数的参数顺序是固定的。** `fold_left` 调用 `op(accumulator, element)`；`fold_right` 从尾部开始，调用 `op(element, accumulator)`。可交换的操作看不出差别，字符串拼接、减法、插入顺序敏感的操作必须确认方向。

**`fold_left_first` 不需要初值。** 它把第一个元素作为初始累加器，返回 `std::optional<T>`；空范围得到 `std::nullopt`。适合“容器非空才有意义”的归并，但调用方必须处理可选值。

**`fold_right` 要求双向范围。** 它从最后一个元素向第一个元素合并，不能用于只能单向遍历的范围；输入范围必须满足 `bidirectional_range`。

**带迭代器的变体返回位置。** `fold_left_with_iter` 返回 `std::ranges::in_value_result`，同时给出累加器和结束迭代器；需要知道折叠停在哪里时用它，而不是再遍历一次。

**折叠算法没有投影参数。** 想先变换元素时，把 `views::transform` 接在前面，或者把变换写进合并函数。后者只在需要时计算，前者更接近管道风格。

**没有短路。** 折叠一定会访问整个范围；需要在第一个不满足条件的元素处停止时，用 `find_if`、`all_of` 或普通循环，不要指望折叠回调提前结束。

**Clang 的支持是分阶段的。** cppreference 把整个 fold 家族（含 `fold_right` 等）记为 Clang 23，其中 `fold_left` 与 `fold_left_with_iter` 从 Clang 18 起提供。本页示例只用 `fold_left`，因此 GCC 13、Clang 18、MSVC 19.35 可以编译。

**特性测试宏。** 折叠算法对应 `__cpp_lib_ranges_fold >= 202207L`。需要兼容 C++20 时退回 `std::accumulate`，或把范围转成迭代器对。

## 真实项目证据

| 项目            | 固定源码                                                                                                                                                                                | 用法                                | 为什么典型                                      |
| --------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------- | ----------------------------------------------- |
| hyprwm/Hyprland | [`src/ipc/s1/Commands.cpp#L414-L416`](https://github.com/hyprwm/Hyprland/blob/0aa6745f705f2c4b0a5004eb019ef76e5bbdb426/src/ipc/s1/Commands.cpp#L414-L416)                               | JSON 输出用 `fold_left` 拼接标签    | 分隔符与引号逻辑留在回调，调用点无手写循环      |
| hyprwm/Hyprland | [`src/ipc/s1/Commands.cpp#L418-L418`](https://github.com/hyprwm/Hyprland/blob/0aa6745f705f2c4b0a5004eb019ef76e5bbdb426/src/ipc/s1/Commands.cpp#L418-L418)                               | 纯文本输出用 `fold_left` 拼接标签   | 同一范围换合并函数即可切换输出格式              |
| hyprwm/Hyprland | [`src/notification/NotificationOverlay.cpp#L20-L25`](https://github.com/hyprwm/Hyprland/blob/0aa6745f705f2c4b0a5004eb019ef76e5bbdb426/src/notification/NotificationOverlay.cpp#L20-L25) | 图标候选序列用 `fold_left` 合并字形 | 合并操作直接用 `std::plus`，结果交给 Pango 检查 |

三条证据来自固定 commit 的生产 IPC 与通知渲染路径，现为 `manual` 级：作者复核，尚未引入第二名审核者。三处都把“范围到单值”的转换写成一次调用，没有单独的循环变量。

## 陷阱与边界

- **方向写反会悄悄改变结果。** `fold_right` 的合并函数是 `op(element, accumulator)`；把 `fold_left` 的 lambda 原样搬过去，字符串或非交换运算会得到相反顺序。
- **空范围行为不同。** `fold_left` 返回初值；`fold_left_first` 返回 `nullopt`；解引用 `fold_left_first` 的结果前先检查。
- **没有投影。** 折叠算法不接收成员指针或投影函数；需要变换时接 `views::transform`，否则在回调里重复写取值逻辑。
- **不能提前退出。** 回调返回的只是新的累加器，无法中止遍历；需要短路时换算法。
- **累加器类型要明确。** 初值决定累加器类型；用 `0` 和 `0LL` 会得到不同的溢出行为，字符串折叠要用 `std::string{}` 而不是字面量。
- **累加器按右值传入回调。** 标准规定 `fold_left` 内部以 `std::move(acc)` 调用合并函数，因此默认触发移动而非拷贝；但如果回调把参数写成 `const T&` 并在内部拷贝构造新对象，大对象仍会产生额外分配。需要原地追加（如拼接长字符串）时，按值或右值引用接收后直接修改并返回即可复用缓冲。
- **不是并行算法。** `fold_left` 按顺序合并；想并行归约用 `std::reduce` 或 `transform_reduce`，但它们要求操作满足结合律。
- **Clang 18 只覆盖部分变体。** 使用 `fold_right`、`fold_left_first` 等接口时，需要完整支持 fold 家族的标准库。
- **C++23 才有。** 头文件是 `<algorithm>`；C++20 及更早版本没有这些算法。

## 库联动

- [ranges](cpp20.ranges.md)：折叠算法接收 range，和 `views::transform`、`views::filter` 组合时不需要迭代器。
- [字符串与范围工具](cpp20.string-range-utilities.md)：`fold_left` 常与字符串视图、拆分结果一起使用，把片段拼回单个字符串。
- [ranges::to](cpp23.ranges-to.md)：先折叠成值，再用 `to` 构造目标容器，二者方向相反但常出现在同一处理链。
- [并行算法](cpp17.parallel-algorithms.md)：需要并行归约时用 `reduce`，顺序语义用 `fold_left`。
- [std::format](cpp20.format.md)：Hyprland 在折叠回调里用 `format` 生成 JSON 引号和逗号分隔文本。

## 横向对比

| 方案                     | 输入形态        | 空范围行为     | 能否短路 | 适合场景                 |
| ------------------------ | --------------- | -------------- | -------- | ------------------------ |
| `std::accumulate`        | 迭代器对        | 返回初值       | 否       | C++20 及更早、简单累加   |
| `std::ranges::fold_left` | range + 初值    | 返回初值       | 否       | 现代范围代码、字符串拼接 |
| `fold_left_first`        | range           | 返回 `nullopt` | 否       | 非空范围、无需初值       |
| `std::reduce`            | 迭代器对 + 策略 | 返回初值       | 否       | 可并行、操作满足结合律   |
| 手写循环                 | 任意            | 自定义         | 是       | 需要提前退出或精细控制   |

需要顺序折叠且已有范围时用 `fold_left`；空范围有明确语义时用 `fold_left_first`；需要并行或提前退出时，换 `reduce` 或普通循环。
