#include <charconv>
#include <expected>
#include <iostream>
#include <string>
#include <string_view>
#include <system_error>

std::expected<int, std::string> parse_positive(std::string_view text) {
  int value = 0;
  auto [ptr, ec] =
      std::from_chars(text.data(), text.data() + text.size(), value);
  if (ec != std::errc{} || ptr != text.data() + text.size()) {
    return std::unexpected{std::string{"not an integer: "} + std::string{text}};
  }
  if (value <= 0) {
    return std::unexpected{std::string{"not positive: "} + std::string{text}};
  }
  return value;
}

int main() {
  auto doubled = parse_positive("21").transform([](int v) { return v * 2; });
  std::cout << "[1] doubled: " << doubled.value_or(-1) << '\n';

  auto halved = parse_positive("12").and_then(
      [](int v) -> std::expected<int, std::string> {
        if (v % 2 != 0) {
          return std::unexpected{std::string{"odd value"}};
        }
        return v / 2;
      });
  std::cout << "[2] halved: " << halved.value_or(-1) << '\n';

  std::cout << "[3] parse error: " << parse_positive("abc").error() << '\n';

  std::cout << "[4] range error: " << parse_positive("0").error() << '\n';

  auto recovered = parse_positive("oops").or_else(
      [](const std::string&) { return std::expected<int, std::string>{7}; });
  std::cout << "[5] recovered: " << recovered.value_or(-1) << '\n';

  auto mapped = parse_positive("0").transform_error(
      [](const std::string& e) { return std::string{"invalid input: "} + e; });
  std::cout << "[6] mapped error: " << mapped.error() << '\n';
}
