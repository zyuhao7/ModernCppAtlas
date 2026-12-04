---
id: cpp23.ranges-contains
title: std::ranges::contains 与 contains_subrange
standard: C++23
kind: library
category: [算法, 范围]
difficulty: 2
status: final
tier: A
compilers: {gcc: "13", clang: "19", msvc: "19.34"}
tags: [ranges, contains, contains_subrange, projection, 范围算法]
alternatives: [std::find, std::any_of, 成员 contains, std::ranges::find, 手写循环]
proposal: P2302R4
last_verified: "2026-12-03"
claims:
  - id: c1
    statement: "ranges::contains 直接在监视器范围上判断成员是否存在"
    evidence: [ev-hyprland-ranges-contains-monitor-001]
  - id: c2
    statement: "转发按键前用 ranges::contains 判断键码是否已经按下"
    evidence: [ev-hyprland-ranges-contains-key-002]
  - id: c3
    statement: "收集命中绑定时用 ranges::contains 避免重复追加"
    evidence: [ev-hyprland-ranges-contains-bind-003]
review:
  author: "zyuhao7"
  level: manual
  reviewers: ["zyuhao7"]
---

## 解决什么问题

在范围里找一个值，C++20 之前通常写 `std::find(v.begin(), v.end(), value) != v.end()`，或者为了自定义比较再包一层 `std::any_of`。这两个写法都把“存在性”拆成迭代器操作：要记得比较的是 `end()`，要保证首尾迭代器来自同一个范围，投影或成员访问还得手写 lambda。

C++23 的 P2302R4 为范围算法补上 `std::ranges::contains` 与 `std::ranges::contains_subrange`。前者判断单个值是否出现在范围中，后者判断一个子范围是否连续出现。两者都接收范围而不是迭代器对，并支持投影，让“按某个成员比较”直接写进调用。

## 基础用法

`std::ranges::contains(range, value)` 返回 `bool`，可以附加投影。

<!-- compile -->

```cpp
#include <algorithm>
#include <iostream>
#include <string>
#include <vector>

struct User {
  int id;
  std::string name;
};

int main() {
  std::cout << std::boolalpha;

  std::vector<std::string> urls{"https://a", "http://b"};
  std::cout << "[1] url present = "
            << std::ranges::contains(urls, std::string{"http://b"}) << '\n';
  std::cout << "[2] url missing = "
            << std::ranges::contains(urls, std::string{"ftp://c"}) << '\n';

  std::vector<User> users{{1, "ada"}, {2, "bob"}};
  std::cout << "[3] id 2 = " << std::ranges::contains(users, 2, &User::id) << '\n';

  std::vector<int> empty;
  std::cout << "[4] empty = " << std::ranges::contains(empty, 0) << '\n';

  std::cout << "[5] subrange = "
            << std::ranges::contains_subrange(urls, std::vector<std::string>{"http://b"})
            << '\n';
}
```

输出 `true false true false true`。完整示例见 [`examples/cpp23/ranges_contains.cpp`](../../examples/cpp23/ranges_contains.cpp)，五个场景的输出为：

```text
[1] url present = true
[2] url missing = false
[3] id 2 = true
[4] empty = false
[5] subrange = true
```

场景 1 与 2 展示命中和未命中，场景 3 用成员指针投影，比较的是 `User::id` 而不是整个对象；场景 4 说明空范围不包含任何值；场景 5 用 `contains_subrange` 检查子范围是否连续出现。

## 进阶用法

**投影避免构造临时键。** `contains(users, 2, &User::id)` 只把每个元素投影成整数再比较，不需要为查询构造一个完整的 `User`。成员指针、lambda 和函数对象都可以作为投影，返回类型只需与待查值可比较。

**接受范围而不是迭代器对。** 调用方传入容器、视图、数组或任何满足 `input_range` 的对象即可，哨兵由算法内部处理。对 `std::span`、`std::string_view` 或不规则结尾的范围，这比手工维护 `begin()` 与 `end()` 更不容易错。

**`contains_subrange` 检查连续片段。** 它判断第二个范围是否作为连续子序列出现在第一个范围中，语义接近 `std::ranges::search(...).begin() != end`。空模式返回 `true`，因为空序列在任何位置都能匹配。

**复杂度是线性的，不是对数的。** `contains` 等价于范围版 `find`，最坏扫描整个范围；`contains_subrange` 最坏是 `O(N*M)`，其中 `M` 是模式长度。它们不会利用容器的有序性，也不提供哈希加速。

**关联容器仍优先用成员函数。** `std::map`、`std::set` 和它们的无序版本已有自己的 `contains` 成员，查找复杂度是对数或平均常数。`std::ranges::contains` 对所有元素做线性比较，适合序列容器和视图，不适合替代有序容器的成员查询。

**特性测试宏。** `__cpp_lib_ranges_contains` 在 C++23 下的值是 `202207L`。GCC 13、Clang 19、MSVC 19.34 起实现；更早的库即使开启 C++23 模式也可能找不到这两个算法。

## 真实项目证据

| 项目            | 固定源码                                                                                                                                                                              | 用法                               | 为什么典型                                       |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------- | ------------------------------------------------ |
| hyprwm/Hyprland | [`src/state/MonitorStateTracker.cpp#L12-L13`](https://github.com/hyprwm/Hyprland/blob/0aa6745f705f2c4b0a5004eb019ef76e5bbdb426/src/state/MonitorStateTracker.cpp#L12-L13)             | 直接在监视器范围上判断成员是否存在 | 函数只关心存在性，返回语句与函数名同形           |
| hyprwm/Hyprland | [`src/managers/input/InputManager.cpp#L1754-L1757`](https://github.com/hyprwm/Hyprland/blob/0aa6745f705f2c4b0a5004eb019ef76e5bbdb426/src/managers/input/InputManager.cpp#L1754-L1757) | 转发按键前判断键码是否已按下       | 输入路径需要快速去重，结果直接参与重复按键过滤   |
| hyprwm/Hyprland | [`src/keybinds/Manager.cpp#L534-L535`](https://github.com/hyprwm/Hyprland/blob/0aa6745f705f2c4b0a5004eb019ef76e5bbdb426/src/keybinds/Manager.cpp#L534-L535)                           | 收集命中绑定时避免重复追加         | 候选绑定可能从多条路径命中，去重条件紧邻插入操作 |

三条证据来自固定 commit 的生产路径，现为 `manual` 级：作者复核，尚未引入第二名审核者。

## 陷阱与边界

- **C++23 且标准库较新。** GCC 13、Clang 19、MSVC 19.34 起提供；只检查编译器版本不够，还要确认标准库实现了 `__cpp_lib_ranges_contains`。
- **线性复杂度容易被误用。** 在 `std::set` 或 `std::map` 上调用 `ranges::contains` 会退化为逐元素扫描；成员 `contains` 才是对数或平均常数时间。
- **不能自定义比较器。** 算法只接受投影，不接受“先排序再比较”的比较函数。需要小于比较、等价类或自定义谓词时，用 `std::ranges::find_if` 或 `std::ranges::any_of`。
- **要求可比较，不要求可排序。** 投影结果与待查值之间需要满足相等比较；类型不提供 `==` 时可给投影返回一个可比较的键。
- **无限范围可能不返回。** `contains` 在没有命中时会一直读取，直到范围结束；对 `views::iota` 这类无限范围查询不存在值会挂起。
- **`contains_subrange` 需要前向范围。** 子范围搜索需要多次扫描，模式与主范围都要满足前向迭代器要求；输入范围不能直接用于该算法。
- **空模式恒为真。** `contains_subrange(range, empty)` 返回 `true`。把空模式当成“没有匹配”是逻辑错误。
- **名字相近但语义不同。** `ranges::contains` 比较单个元素，`string::contains` 比较子串，关联容器的成员 `contains` 用容器索引。阅读代码时要看清接收者类型。

## 库联动

- [Ranges](cpp20.ranges.md)：`ranges::contains` 是范围算法家族的成员，共享投影、哨兵和约束模型。
- [关联容器 contains](cpp20.associative-contains.md)：`map` 与 `set` 的成员 `contains` 用索引查找，序列范围上的存在性判断才用 `ranges::contains`。
- [string::contains](cpp23.string-contains.md)：字符串比较的是子串，范围算法比较单个元素；两者名字相同但层次不同。
- [C++11 谓词算法](cpp11.algorithms.md)：`any_of` 仍适合带自定义谓词的存在性检查，`contains` 覆盖默认相等比较。
- [ranges::to](cpp23.ranges-to.md)：从视图物化容器后再做存在性查询时，先转换再调用，避免在一次性视图上重复扫描。

## 横向对比

| 写法                    | 比较方式   | 自定义投影 | 复杂度         | 主要限制                     |
| ----------------------- | ---------- | ---------- | -------------- | ---------------------------- |
| `ranges::contains`      | 相等       | 支持       | 线性           | 仅 C++23 起，不利用索引      |
| `find(...) != end()`    | 相等       | 需手写     | 线性           | 迭代器对冗长，容易比较错哨兵 |
| `ranges::any_of`        | 任意谓词   | 支持       | 线性           | 需要一个返回 `bool` 的谓词   |
| 关联容器成员 `contains` | 容器键相等 | 不适用     | 对数或平均常数 | 只适用于关联容器             |
| `string::contains`      | 子串或字符 | 不适用     | 线性           | 只适用于字符串和字符串视图   |

序列容器、视图和临时范围上的“有没有这个值”用 `ranges::contains`；需要自定义比较逻辑时退回 `any_of`；有序或哈希容器继续用成员 `contains`。把线性算法用在关联容器上是这类工具最常见的性能陷阱。
