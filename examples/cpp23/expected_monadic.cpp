#include <charconv>
#include <iostream>
#include <string>
#include <string_view>
#include <system_error>
#include <version>

#if defined(__cpp_lib_expected) && __cpp_lib_expected >= 202211L
#include <expected>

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

#else
#ifdef MODERN_CPP_ATLAS_REQUIRE_STD
#error "MODERN_CPP_ATLAS_REQUIRE_STD requires __cpp_lib_expected >= 202211L"
#endif

// 标准库缺少 monadic 操作时（例如 Clang 配旧版 libstdc++），
// 用显式分支演示同样的六个场景。

struct ParseResult {
  bool ok;
  int value;
  std::string error;
};

ParseResult parse_positive(std::string_view text) {
  int value = 0;
  auto [ptr, ec] =
      std::from_chars(text.data(), text.data() + text.size(), value);
  if (ec != std::errc{} || ptr != text.data() + text.size()) {
    return {false, 0, std::string{"not an integer: "} + std::string{text}};
  }
  if (value <= 0) {
    return {false, 0, std::string{"not positive: "} + std::string{text}};
  }
  return {true, value, {}};
}

int main() {
  const ParseResult parsed = parse_positive("21");
  std::cout << "[1] doubled: " << (parsed.ok ? parsed.value * 2 : -1) << '\n';

  const ParseResult twelve = parse_positive("12");
  const int halved =
      !twelve.ok ? -1 : (twelve.value % 2 != 0 ? -1 : twelve.value / 2);
  std::cout << "[2] halved: " << halved << '\n';

  std::cout << "[3] parse error: " << parse_positive("abc").error << '\n';

  std::cout << "[4] range error: " << parse_positive("0").error << '\n';

  const ParseResult failed = parse_positive("oops");
  std::cout << "[5] recovered: " << (failed.ok ? failed.value : 7) << '\n';

  const ParseResult zero = parse_positive("0");
  std::cout << "[6] mapped error: invalid input: " << zero.error << '\n';
}

#endif
