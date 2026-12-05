#include <cstring>
#include <iostream>
#include <type_traits>

struct Pair {
  int x;
  int y;
};

struct Padded {
  char tag;
  int value;
};

enum class Mode : unsigned char { off, on };

bool operator==(const Padded& lhs, const Padded& rhs) {
  return lhs.tag == rhs.tag && lhs.value == rhs.value;
}

template <class T>
bool same_value(const T& lhs, const T& rhs) {
  if constexpr (std::has_unique_object_representations_v<T>) {
    return std::memcmp(&lhs, &rhs, sizeof(T)) == 0;
  } else {
    return lhs == rhs;
  }
}

int main() {
  std::cout << "[1] int unique: "
            << std::has_unique_object_representations_v<int> << '\n';
  std::cout << "[2] Pair unique: "
            << std::has_unique_object_representations_v<Pair> << '\n';
  std::cout << "[3] Padded unique: "
            << std::has_unique_object_representations_v<Padded> << '\n';
  std::cout << "[4] Mode unique: "
            << std::has_unique_object_representations_v<Mode> << '\n';
  std::cout << "[5] int* unique: "
            << std::has_unique_object_representations_v<int*> << '\n';

  Pair a{1, 2};
  Pair b{1, 2};
  Padded p{'x', 7};
  Padded q{'x', 7};
  std::cout << "[6] pair same: " << same_value(a, b)
            << ", padded same: " << same_value(p, q) << '\n';
}
