#include "../src/items.hpp"
#include "../src/metrics.hpp"
#include <cassert>
#include <cstdio>

int main() {
    using namespace quantgate;
    const float logits[3] = {1000.0f, 1000.0f, 1000.0f}; // large values must not overflow
    const auto lp = log_softmax(logits, 3);
    assert(std::fabs(lp[0] - std::log(1.0 / 3.0)) < 1e-4);
    assert(kl_divergence(lp, lp) == 0.0);

    const std::vector<float> p{std::log(0.5f), std::log(0.5f)};
    const std::vector<float> q{std::log(0.9f), std::log(0.1f)};
    const double expected = 0.5 * std::log(0.5 / 0.9) + 0.5 * std::log(0.5 / 0.1);
    assert(std::fabs(kl_divergence(p, q) - expected) < 1e-5);
    assert(argmax(q) == 0);

    const auto item = parse_item("a-1\ta\tPick \"b\"\ta|b\tb");
    assert(item.answer == 1 && item.choices.size() == 2);
    assert(json_string("a\"b\\c\n") == "\"a\\\"b\\\\c\\u000a\"");
    assert(result_json(item, {-1.5, -0.25}, {1, 2}, 0.0, true) ==
           "{\"id\":\"a-1\",\"category\":\"a\",\"answer\":1,\"logprob\":[-1.5,-0.25],"
           "\"tokens\":[1,2],\"kl\":0,\"top1_agree\":true}");
    bool threw = false;
    try {
        parse_item("a-1\ta\tq\ta|b\tc");
    } catch (const std::runtime_error &) {
        threw = true;
    }
    assert(threw);
    std::puts("metrics ok");
    return 0;
}
