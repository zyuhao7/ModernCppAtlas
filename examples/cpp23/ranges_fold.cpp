#include <algorithm>
#include <functional>
#include <iostream>
#include <string>
#include <vector>

int main() {
  std::vector<int> values{1, 2, 3, 4};

  auto sum = std::ranges::fold_left(values, 0, std::plus<>());
  std::cout << "[1] sum: " << sum << '\n';

  auto product = std::ranges::fold_left(values, 1, std::multiplies<>());
  std::cout << "[2] product: " << product << '\n';

  std::vector<std::string> tags{"alpha", "beta", "gamma"};
  auto joined = std::ranges::fold_left(
      tags, std::string{}, [](std::string acc, const std::string& tag) {
        return acc.empty() ? tag : acc + ", " + tag;
      });
  std::cout << "[3] joined: " << joined << '\n';

  auto longest = std::ranges::fold_left(
      tags, std::string{}, [](std::string best, const std::string& tag) {
        return tag.size() > best.size() ? tag : best;
      });
  std::cout << "[4] longest: " << longest << '\n';

  std::vector<int> empty;
  std::cout << "[5] empty sum: "
            << std::ranges::fold_left(empty, 0, std::plus<>()) << '\n';

  auto csv = std::ranges::fold_left(
      values, std::string{}, [](std::string acc, int value) {
        return acc.empty() ? std::to_string(value)
                           : acc + "," + std::to_string(value);
      });
  std::cout << "[6] csv: " << csv << '\n';
}
