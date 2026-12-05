// make_unique_for_overwrite / make_shared_for_overwrite 默认初始化对象，
// 不保证零初始化；适合马上会被完整覆盖的缓冲区。
#include <algorithm>
#include <cstddef>
#include <iostream>
#include <memory>
#include <string>

int main() {
  // [1] make_unique<T[]> 对数组做值初始化，元素为 0。
  auto zeroed = std::make_unique<int[]>(4);
  std::cout << "[1] zero-initialized: ";
  for (std::size_t i = 0; i < 4; ++i) {
    if (i != 0) {
      std::cout << ' ';
    }
    std::cout << zeroed[i];
  }
  std::cout << '\n';

  // [2] for_overwrite 版本不初始化，写入后可安全读取。
  auto raw = std::make_unique_for_overwrite<int[]>(4);
  std::fill_n(raw.get(), 4, 7);
  std::cout << "[2] overwrite then fill: " << raw[0] << ' ' << raw[3] << '\n';

  // [3] 非数组版本同样只是默认初始化。
  auto single = std::make_unique_for_overwrite<int>();
  *single = 42;
  std::cout << "[3] single value: " << *single << '\n';

  // [4] shared_ptr 版本返回的字符串经过默认构造，因此为空。
  auto shared_text = std::make_shared_for_overwrite<std::string>();
  std::cout << "[4] shared string empty: " << shared_text->empty()
            << ", use_count: " << shared_text.use_count() << '\n';

  // [5] 类类型下 make_shared 与 for_overwrite 都调用默认构造函数。
  auto shared_zero = std::make_shared<std::string>();
  std::cout << "[5] make_shared string empty: " << shared_zero->empty() << '\n';

  // [6] 字节缓冲区按需写入，不需要预先清零。
  auto bytes = std::make_unique_for_overwrite<unsigned char[]>(3);
  bytes[0] = 0x41;
  bytes[1] = 0x42;
  bytes[2] = 0x43;
  std::cout << "[6] bytes: " << static_cast<char>(bytes[0])
            << static_cast<char>(bytes[1]) << static_cast<char>(bytes[2])
            << '\n';
}
