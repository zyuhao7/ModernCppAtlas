---
id: cpp17.uninitialized-memory
title: 未初始化内存算法（std::uninitialized_* / std::destroy_n）
standard: C++17
kind: library
category: [内存管理]
difficulty: 3
status: final
tier: A
compilers: {gcc: "7.1", clang: "4", msvc: "19.11"}
tags: [未初始化内存, 对象生命周期, placement new, 容器实现]
alternatives: [placement new 循环, allocator_traits::construct, std::vector, memset]
proposal: P0040R3
last_verified: "2026-11-27"
claims:
  - id: c1
    statement: "扩容时用 std::uninitialized_move_n 把旧对象搬进新分配的内存，再统一销毁"
    evidence: [ev-abseil-uninit-move-001]
  - id: c2
    statement: "带长度构造时用 std::uninitialized_value_construct_n 初始化指定数量的槽位"
    evidence: [ev-glaze-uninit-construct-002]
  - id: c3
    statement: "resize 增长时只对新增尾部调用 std::uninitialized_value_construct_n"
    evidence: [ev-glaze-uninit-resize-003]
review:
  author: "zyuhao7"
  level: manual
  reviewers: ["zyuhao7"]
---

## 解决什么问题

实现容器或对象池时，内存已经分配，但对象还没有构造。C++17 之前只能写循环调用 placement new，再手写循环调用析构函数。每个项目都要重复处理三件事：构造到第几个元素时抛异常怎么办、扩容时如何把旧对象搬到新内存、销毁时计数是否对应。漏掉一次析构就是资源泄漏，对未构造的对象调用析构则是未定义行为。

C++17 的 P0040R3 扩充了 `<memory>` 的未初始化内存工具：加入 `std::destroy_at`、`std::destroy_n`、`std::uninitialized_default_construct`、`std::uninitialized_value_construct`、`std::uninitialized_move` 及对应的 `_n` 版本。它们把“在裸内存上构造对象”和“销毁一段对象”封成算法，异常发生在构造中途时会销毁已经构造的部分，调用方只需负责释放原始内存。

## 基础用法

算法接收指向原始存储的指针和元素个数；调用前该地址不能有活对象，调用后必须由对应算法销毁。

<!-- compile -->

```cpp
#include <iostream>
#include <memory>

int main() {
  constexpr int n = 3;
  int* buffer = static_cast<int*>(::operator new(n * sizeof(int)));
  std::uninitialized_value_construct_n(buffer, n);
  std::cout << buffer[0] << buffer[1] << buffer[2] << '\n';
  std::destroy_n(buffer, n);
  ::operator delete(buffer);
}
```

输出 `000`。完整示例见 [`examples/cpp17/uninitialized_memory.cpp`](../../examples/cpp17/uninitialized_memory.cpp)，四个场景的输出为：

```text
[1] value-init = 0 0 0 alive = 3
[2] moved = 7 8 9 alive = 9
[3] after destroy moved alive = 6
[4] after cleanup alive = 0
```

示例用一个会统计存活对象的 `Tracked` 类型替代 `int`，让构造与销毁次数可见。场景 1 在 `::operator new` 分配的裸内存上值初始化 3 个对象，值都是 0，存活计数变为 3。场景 2 先在源数组里构造 `7 8 9`，再用 `std::uninitialized_move_n` 把它们移动构造到第二块裸内存；源对象仍然存活，所以计数为 9。场景 3 只销毁新缓冲区里的 3 个对象，计数回到 6。场景 4 销毁第一块缓冲区，源数组随作用域结束自动析构，计数归零。

## 进阶用法

**区分 default 与 value 初始化。** `std::uninitialized_default_construct_n` 执行默认初始化；对 `int` 这类标量，元素保持不确定值。`std::uninitialized_value_construct_n` 执行值初始化，标量得到 0。容器构造函数通常需要值初始化，扩容时则常用默认初始化以避免额外清零。

**拷贝、移动与填充各有对应算法。** `std::uninitialized_copy_n`、`std::uninitialized_move_n` 和 `std::uninitialized_fill_n` 分别从源范围或填充值构造对象，非 `_n` 版本接收一对迭代器。移动版本不会销毁源对象，调用方之后仍要按正常生命周期销毁它们。

**销毁必须与构造数量一致。** `std::destroy_at` 销毁单个对象，`std::destroy_n` 销毁连续一段。只能对已经构造成功的对象调用；对裸内存或重复调用都是未定义行为。大括号里的构造次数与销毁次数要由同一个计数器驱动，扩容和缩容路径都要覆盖。

**异常安全语义。** 如果构造过程中抛出异常，算法会销毁本次已经构造的元素，然后把异常继续抛出；调用方仍需释放原始内存。这个保证只覆盖算法创建的对象，之前已存在的对象不在算法职责内。

**与 allocator 和 `std::launder` 配合。** 使用分配器时，裸内存来自 `allocator_traits::allocate`，构造应交给 `allocator_traits::construct` 或这些算法；两者不要混用同一块存储。C++17 起在复用存储后需要通过 `std::launder` 取得新对象的指针，尤其是含有 `const` 或引用成员的类型。

**`constexpr` 支持很晚才到。** 这些算法在 C++17 引入时不是 `constexpr`；直到 C++26 才补上编译期版本。需要编译期容器逻辑时，不能假设 C++17 或 C++20 的标准库实现支持。

## 真实项目证据

| 项目               | 固定源码                                                                                                                                                                                             | 用法                                       | 为什么典型                                         |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ | -------------------------------------------------- |
| abseil/abseil-cpp  | [`absl/debugging/symbolize_elf.inc#L242-L245`](https://github.com/abseil/abseil-cpp/blob/2065f4ded0558c6f89fee67c8e5228feb4eb960e/absl/debugging/symbolize_elf.inc#L242-L245)                        | 扩容时移动构造旧对象，再销毁并释放旧缓冲区 | 地址表容量翻倍时完整呈现“移动、销毁、释放”三步     |
| stephenberry/glaze | [`include/glaze/containers/inplace_vector.hpp#L522-L528`](https://github.com/stephenberry/glaze/blob/d78832c82289c61a9315bfbc35332cec9f4e93ca/include/glaze/containers/inplace_vector.hpp#L522-L528) | 带长度构造时值初始化 n 个槽位              | 内联向量持有固定缓冲区，构造数量与存储大小直接对应 |
| stephenberry/glaze | [`include/glaze/containers/inplace_vector.hpp#L666-L673`](https://github.com/stephenberry/glaze/blob/d78832c82289c61a9315bfbc35332cec9f4e93ca/include/glaze/containers/inplace_vector.hpp#L666-L673) | `resize` 增长时只初始化新增尾部            | 已有元素不能重复构造，区间起点由当前存储大小决定   |

三条证据来自固定 commit 的生产路径，现为 `manual` 级：作者复核，尚未引入第二名审核者。

## 陷阱与边界

- **只能作用于未构造的内存。** 对已经存在对象的地址调用未初始化算法会重叠构造，是未定义行为；容器需要区分“已构造元素”和“已分配槽位”两个计数。
- **销毁次数必须匹配。** `std::destroy_n` 不检查对象是否真的构造过；少销毁会泄漏，多销毁会调用不存在的析构函数。异常路径也要维护计数。
- **default 与 value 初始化不同。** 对内置类型，默认初始化不写值，读取未初始化元素是未定义行为；需要确定初值时使用 value 版本或显式填充。
- **移动后源对象仍然存活。** `std::uninitialized_move_n` 只在新地址构造对象，不会销毁源；源数组之后仍要正常析构，示例中的存活计数就是为此设计。
- **裸内存的分配与释放要配对。** `::operator new` 必须配 `::operator delete`；分配器分配必须通过分配器释放。算法只负责对象生命周期，不负责内存块。
- **对齐要覆盖类型要求。** 用 `char` 数组或手动偏移分块时，起始地址必须满足 `alignof(T)`；普通 `::operator new` 只保证默认最大对齐，超对齐类型需要带对齐参数的分配。
- **复用存储后考虑 `std::launder`。** C++17 起，在同一块存储上反复构造对象时，旧指针不一定自动指向新对象；含有 `const` 或引用成员的场景尤其需要重新取得指针。
- **编译期不可用。** C++17 和 C++20 的标准库不保证这些函数是 `constexpr`，C++26 才加入编译期支持；不要把它们写进编译期容器。

## 库联动

- [std::construct_at](cpp20.construct-at.md)：单个对象的构造对应 `std::construct_at`，批量构造对应未初始化算法，两者共享同一套生命周期规则。
- [std::destroy_at](cpp17.destroy-at.md)：销毁单个对象用 `destroy_at`，销毁区间用 `destroy_n`；容器通常两者都会用到。
- [std::launder](cpp17.launder.md)：在复用存储后重新取得对象指针，避免编译器沿用旧对象的假设。
- [移动语义](cpp11.move-semantics.md)：`std::uninitialized_move_n` 依赖移动构造，移动后源对象仍处于有效但未指定状态。
- [std::pmr](cpp17.pmr.md)：多态分配器负责内存块，未初始化算法负责对象生命周期；分配器适配容器时两者必须成对使用。
- [std::byte](cpp17.byte.md)：裸缓冲区常用 `std::byte` 表达，构造对象前需要显式转换并对齐。

## 横向对比

| 方案                          | 异常安全           | 生命周期管理         | 代码量 | 主要限制                                   |
| ----------------------------- | ------------------ | -------------------- | ------ | ------------------------------------------ |
| `std::uninitialized_*` 算法   | 构造中途异常会清理 | 构造与销毁成对       | 低     | 仅 C++17 起，C++26 前不是 `constexpr`      |
| placement new 循环            | 需手写清理         | 完全手工             | 高     | 异常路径容易漏析构                         |
| `allocator_traits::construct` | 依赖分配器实现     | 与分配器生命周期绑定 | 中     | 需要完整分配器上下文                       |
| `std::vector`                 | 库保证             | 自动                 | 最低   | 不暴露未构造槽位，无法原地控制对象生命周期 |
| `memset` / `memcpy`           | 不适用             | 不构造对象           | 低     | 对非平凡类型是未定义行为                   |

需要自己实现容器、对象池或定长缓冲区时，用未初始化算法替代手写 placement new 循环；只是存放普通数据时，优先使用 `std::vector` 或 `std::array`，不要把生命周期管理变成业务代码的负担。
