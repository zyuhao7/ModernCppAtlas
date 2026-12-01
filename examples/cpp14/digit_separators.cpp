#include <cstdint>
#include <iostream>

int main() {
  constexpr std::int32_t million = 1'000'000;
  constexpr std::uint32_t high_nibble = 0b1111'0000;
  constexpr std::uint32_t word = 0xFFFF'FFFF;
  constexpr std::int64_t light = 299'792'458;
  static_assert(1'000'000 == 1000000, "separators do not change the value");

  std::cout << "[1] million = " << million << '\n';
  std::cout << "[2] high nibble = " << high_nibble << '\n';
  std::cout << "[3] word = " << word << '\n';
  std::cout << "[4] light = " << light << '\n';
  std::cout << "[5] assert ok\n";
}
