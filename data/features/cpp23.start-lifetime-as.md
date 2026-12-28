---
id: cpp23.start-lifetime-as
title: std::start_lifetime_as 显式开始对象生命周期
standard: C++23
kind: library
category: [对象模型, 内存管理]
difficulty: 4
status: final
tier: B
compilers: {gcc: "16", clang: "未支持", msvc: "19.51"}
tags: [start_lifetime_as, 对象生命周期, launder, 类型擦除, 存储重用]
alternatives: [std::launder, std::construct_at, std::memcpy, placement new]
proposal: P2590R2
last_verified: "2026-12-28"
claims:
  - id: c1
    statement: "可用 __cpp_lib_start_lifetime_as 特性宏判断标准库是否提供 start_lifetime_as，并为旧标准库保留 launder 回退"
    evidence: [ev-stdexec-start-lifetime-as-macro-001]
  - id: c2
    statement: "类型擦除容器可用 std::start_lifetime_as 在已有字节存储上恢复被保存的具体对象"
    evidence: [ev-stdexec-start-lifetime-as-factory-002, ev-stdexec-start-lifetime-as-any-003]
---

## 解决什么问题

C++17 的 `std::launder` 可以把指向存储的指针调整为指向该位置已存在的对象，但它不负责开始对象生命周期；`std::construct_at` 与 placement new 会真正构造对象并可能执行初始化。对于类型擦除、字节缓冲区、内存映射或反序列化场景，程序往往已经有一段类型正确的字节表示，只想在指定地址“宣告”一个对象的生命周期开始，又不希望调用构造函数。

C++23 通过 P2590R2 / P2679R2 引入 `std::start_lifetime_as<T>(void*)` 及 const 重载：它在对齐且大小匹配的存储上隐式创建类型为 `T` 的完整对象，不执行初始化，也不改变字节内容。调用者必须保证存储对齐、大小足够，且该存储中没有仍存活的对象。

## 基础用法

`std::start_lifetime_as<T>` 定义在 `<memory>`，返回指向新对象的 `T*`。对已有字节缓冲区使用前要先确认特性宏：

<!-- compile -->

```cpp
#include <cstdio>
#include <version>

#if defined(__cpp_lib_start_lifetime_as) && __cpp_lib_start_lifetime_as >= 202207L
#include <memory>
#endif

int main() {
#if defined(__cpp_lib_start_lifetime_as) && __cpp_lib_start_lifetime_as >= 202207L
  alignas(int) unsigned char bytes[sizeof(int)]{};
  int* value = std::start_lifetime_as<int>(bytes);
  *value = 42;
  std::printf("%d\n", *value);
#else
  std::puts("start_lifetime_as unavailable");
#endif
}
```

`start_lifetime_as` 适合“存储原本就是某个 `T` 的对象表示”的场景。若需要从任意字节序列复制并构造对象，应使用 `std::memcpy` 或 `std::construct_at`；若只是重新获得已有对象的指针，`std::launder` 更轻量。

## 真实项目证据

| 项目           | 位置                                                                                                                                                                                   | 用法                                                                 | 为什么典型                                                               |
| -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| NVIDIA/stdexec | [`include/stdexec/__detail/__utility.hpp#L313-L321`](https://github.com/NVIDIA/stdexec/blob/6d7ad689f4d4831c5136e4abe1c601f9a3b64e43/include/stdexec/__detail/__utility.hpp#L313-L321) | 特性宏可用时引入 `std::start_lifetime_as`，否则回退到 `std::launder` | 库头文件需要在旧标准库上保持可编译，用统一封装隔离标准设施差异           |
| NVIDIA/stdexec | [`include/exec/function.hpp#L146-L158`](https://github.com/NVIDIA/stdexec/blob/6d7ad689f4d4831c5136e4abe1c601f9a3b64e43/include/exec/function.hpp#L146-L158)                           | 从 `void* storage` 恢复类型擦除保存的 `Factory` 对象                 | 类型擦除容器把具体工厂对象存进字节缓冲区，连接时需在原存储上恢复对象引用 |
| NVIDIA/stdexec | [`include/stdexec/__detail/__any.hpp#L965-L970`](https://github.com/NVIDIA/stdexec/blob/6d7ad689f4d4831c5136e4abe1c601f9a3b64e43/include/stdexec/__detail/__any.hpp#L965-L970)         | 在交换路径上用 `std::start_lifetime_as` 恢复 `__tagged_ptr`          | 小对象缓冲区保存指针状态，移动或交换前要显式开始对象生命周期             |

三条证据均为 `manual` 级生产路径，均来自同一项目的类型擦除与存储重用代码。当前 CI 编译器尚未提供该设施，页面按 B 级收录。

## 陷阱与边界

- **不执行构造与初始化。** `std::start_lifetime_as<T>(p)` 假定 `p` 指向的字节已经是一个合法 `T` 的对象表示；它不会调用构造函数，也不会验证字节是否满足 `T` 的不变式。从未初始化的缓冲区读取字段是未定义行为。
- **存储必须满足对齐与大小要求。** `p` 必须对齐到 `alignof(T)`，指向至少 `sizeof(T)` 字节的可写存储；否则行为未定义。对 `const` 重载返回 `const T*`，但底层对象仍不可被修改。
- **存储内不能有仍存活的对象。** 使用前应确保该位置没有其他类型的活跃对象；若有，需先结束其生命周期，或改用 `std::construct_at` / placement new 显式重建。
- **与 `std::launder` 的职责不同。** `launder` 只接受已存在对象的指针并返回其指针，不开始生命周期；缺少 `start_lifetime_as` 时用 `launder` 回退只在“对象实际已由其他方式构造”的前提下成立，不能替代创建对象。
- **与 `std::bit_cast` 的边界。** `bit_cast` 产生一个新对象的值副本，适合小尺寸且可平凡复制类型；`start_lifetime_as` 作用于已有存储并返回指针，适合缓冲区与类型擦除场景。对需要严格对象表示检查的场景，两者都应配合 `std::is_trivially_copyable_v` 使用。
- **编译器支持仍在推进。** 据 cppreference，GCC 16、MSVC 19.51 提供实现，Clang 尚未支持；库代码应以 `__cpp_lib_start_lifetime_as`（202207L）门控并保留回退。

## 横向对比

| 方案                        | 开始生命周期 | 执行构造/初始化 | 返回形式 | 主要代价                                         |
| --------------------------- | ------------ | --------------- | -------- | ------------------------------------------------ |
| `std::start_lifetime_as<T>` | 是           | 否              | `T*`     | 编译器支持有限，需调用者保证存储已是对应对象表示 |
| `std::construct_at`         | 是           | 是              | `T*`     | 会执行构造，不适用于已有字节表示                 |
| placement new               | 是           | 是              | `T*`     | 需要手动管理生命周期，不适用于非构造语义         |
| `std::launder`              | 否           | 否              | `T*`     | 只调整指针，不创建对象                           |
| `std::memcpy`               | 否           | 否              | `void*`  | 复制字节，需要目标已有对象或配合构造使用         |

跨标准演进：C++17 引入 `std::launder` 处理指针优化与存储重用，C++23 通过 P2590 补上“只开始生命周期、不构造”的显式操作，适用于类型擦除、内存映射与序列化缓冲区；C++26 继续扩展 `constexpr` 与对象模型相关能力。
