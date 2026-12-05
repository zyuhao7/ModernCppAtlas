// C++14 允许 constexpr 函数体包含局部变量、循环和多条语句。
#include <iostream>

// [1] 循环累加：C++11 只能用递归或三元表达式表达。
constexpr int sum_to(int n) {
  int total = 0;
  for (int i = 1; i <= n; ++i) {
    total += i;
  }
  return total;
}

// [2] 局部变量配合循环计算阶乘。
constexpr int factorial(int n) {
  int result = 1;
  for (int i = 2; i <= n; ++i) {
    result *= i;
  }
  return result;
}

// [3] 多条 return 语句在 C++14 的 constexpr 函数里是合法的。
constexpr int clamp_value(int value, int low, int high) {
  if (value < low) {
    return low;
  }
  if (value > high) {
    return high;
  }
  return value;
}

// [4] constexpr 构造函数同样可以使用循环填充成员。
struct fixed_array {
  int data[4]{};

  constexpr explicit fixed_array(int seed) {
    for (int i = 0; i < 4; ++i) {
      data[i] = seed + i;
    }
  }

  constexpr int at(int index) const { return data[index]; }
};

static_assert(sum_to(10) == 55, "sum_to must work at compile time");
static_assert(factorial(5) == 120, "factorial must work at compile time");
static_assert(clamp_value(42, 0, 10) == 10, "clamp must work at compile time");
static_assert(fixed_array{7}.at(3) == 10,
              "constexpr constructor must fill members");

int main() {
  constexpr int compile_time = factorial(6);
  constexpr fixed_array values{7};

  std::cout << "[1] sum_to(10) = " << sum_to(10) << '\n';
  std::cout << "[2] factorial(5) = " << factorial(5) << '\n';
  std::cout << "[3] clamp_value(42, 0, 10) = " << clamp_value(42, 0, 10)
            << '\n';
  std::cout << "[4] compile-time factorial(6) = " << compile_time << '\n';
  std::cout << "[5] fixed_array[3] = " << values.at(3) << '\n';

  // [6] 同一函数接受运行期实参时退化为普通函数。
  int runtime = 4;
  std::cout << "[6] runtime sum_to(4) = " << sum_to(runtime) << '\n';
}
