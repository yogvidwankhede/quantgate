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
    std::puts("metrics ok");
    return 0;
}
