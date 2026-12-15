---
id: cpp11.addressof
title: std::addressof 获取真实对象地址
standard: C++11
kind: library
category: [内存管理, 泛型编程]
difficulty: 2
status: final
tier: B
compilers: {gcc: "4.4", clang: "3.0", msvc: "16.0"}
tags: [addressof, operator&, 泛型编程, 自赋值]
alternatives: [直接使用 & 运算符, reinterpret_cast 到字符指针再转回, std::pointer_traits::pointer_to]
proposal: N2768
last_verified: "2026-12-11"
---

## 解决什么问题

一元 `&` 可以被重载。类作者可以返回代理对象、空指针或完全不同的地址，用于句柄、迭代器或引用语义。对普通代码这是特性，对泛型代码是陷阱：库内部需要“对象在内存中的真实地址”时，`&value` 可能拿到伪造结果，自赋值检查、放置 new、容器重定位都会出错。

C++11 之前只能用 `reinterpret_cast<T*>(&reinterpret_cast<char&>(value))` 之类的技巧绕过重载，可读性差且容易写错 cv 限定。`std::addressof` 把这个需求标准化：无论 `operator&` 如何定义，它都返回对象的真实地址。标准提案为 N2768。

## 基础用法

`std::addressof` 定义在 `<memory>`，接收左值并返回指向该对象的指针，绕过任何重载的 `operator&`。

<!-- compile -->

```cpp
#include <iostream>
#include <memory>

struct Tricky {
  int value = 7;
  Tricky* operator&() { return nullptr; }
};

int main() {
  Tricky item;
  Tricky* real = std::addressof(item);

  std::cout << std::boolalpha << "overloaded & is null = " << (&item == nullptr)
            << ", addressof non-null = " << (real != nullptr)
            << ", same object = " << (real == std::addressof(item))
            << ", value = " << real->value << '\n';
}
```

输出 `overloaded & is null = true, addressof non-null = true, same object = true, value = 7`。`&item` 走用户重载返回空指针，`std::addressof(item)` 仍然指向栈上的真实对象。

## 真实项目证据

| 项目    | 位置                                                                                                                                                                           | 用法                                                 | 为什么典型                                     |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------- | ---------------------------------------------- |
| Abseil  | [`absl/container/inlined_vector.h#L543-L547`](https://github.com/abseil/abseil-cpp/blob/2065f4ded0558c6f89fee67c8e5228feb4eb960e/absl/container/inlined_vector.h#L543-L547)    | `this != std::addressof(other)` 做拷贝赋值自赋值检查 | 容器实现不能假设元素类型没有重载 `operator&`   |
| stdexec | [`include/stdexec/__detail/__any.hpp#L934-L943`](https://github.com/NVIDIA/stdexec/blob/6d7ad689f4d4831c5136e4abe1c601f9a3b64e43/include/stdexec/__detail/__any.hpp#L934-L943) | 移动赋值中比较 `this` 与 `std::addressof(__other)`   | 类型擦除包装器在泛型容器里同样要防御重载的 `&` |

两条证据均为 `manual` 级生产路径，展示容器与类型擦除设施中的自赋值检查。当前以 B 级发布。

## 陷阱与边界

**只对对象有效。** `std::addressof` 接收左值对象，不能用于函数、位域或无地址的纯右值。对临时对象取地址通常说明生命周期设计有问题。

**返回值带 cv 限定。** 传入 `const T` 得到 `const T*`，不会通过 `addressof` 意外获得写权限。需要去 const 时仍需显式 `const_cast`。

**它不复制、不移动、不延长生命周期。** 返回的指针与 `&obj` 指向同一对象；对象销毁后指针随即悬垂。

**`operator&` 被删除或私有不影响。** `addressof` 不经过重载决议，这正是它存在的原因；不要为了“配合”而把 `operator&` 设为 public。

**C++17 起是 `constexpr`。** 在常量求值中可以对静态存储期对象取地址；早期标准库实现不保证，跨编译器使用时注意标准版本。

**不要用它绕过访问控制。** `addressof` 返回真实地址，但类型系统仍然生效；把内部对象地址暴露给调用方会破坏封装，除非 API 明确需要。

## 横向对比

| 方案                                                  | 绕过重载 `operator&` | 可读性 | 需要 C++11 | 主要代价                             |
| ----------------------------------------------------- | -------------------- | ------ | ---------- | ------------------------------------ |
| `std::addressof(obj)`                                 | 是                   | 高     | 是         | 需要包含 `<memory>`                  |
| `&obj`                                                | 否                   | 高     | 否         | 结果取决于类型是否重载 `operator&`   |
| `reinterpret_cast<T*>(&reinterpret_cast<char&>(obj))` | 是                   | 低     | 否         | 冗长、易错，cv 与对齐细节容易写错    |
| `std::pointer_traits<Ptr>::pointer_to(obj)`           | 取决于指针类型       | 中     | 是         | 面向自定义指针类型，普通场景过度设计 |

跨标准演进：C++11 引入 `std::addressof`；C++17 将其标记为 `constexpr`；C++20 的 `std::to_address` 解决的是另一侧问题——从类指针对象取原始地址。两者常在同一段泛型代码中配合使用。
