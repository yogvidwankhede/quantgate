#pragma once
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <vector>

namespace quantgate {

// Natural-log softmax, shifted by the maximum for numerical stability.
inline std::vector<float> log_softmax(const float * logits, size_t n) {
    std::vector<float> out(n);
    if (n == 0) return out;
    const float peak = *std::max_element(logits, logits + n);
    double sum = 0.0;
    for (size_t i = 0; i < n; ++i) sum += std::exp(static_cast<double>(logits[i] - peak));
    const float log_z = peak + static_cast<float>(std::log(sum));
    for (size_t i = 0; i < n; ++i) out[i] = logits[i] - log_z;
    return out;
}

// KL(p || q) in nats, both given as log-probabilities.
inline double kl_divergence(const std::vector<float> & log_p, const std::vector<float> & log_q) {
    double kl = 0.0;
    for (size_t i = 0; i < log_p.size(); ++i) {
        kl += std::exp(static_cast<double>(log_p[i])) * (static_cast<double>(log_p[i]) - log_q[i]);
    }
    return std::max(kl, 0.0);
}

inline size_t argmax(const std::vector<float> & v) {
    return static_cast<size_t>(std::max_element(v.begin(), v.end()) - v.begin());
}

} // namespace quantgate
