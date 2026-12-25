// Scores multiple-choice items with a GGUF model and compares its next-token
// distribution with a reference run.
//
// Items: one per line, tab separated: id, category, question, choices (| separated), answer.
// Reference: runner --model bf16.gguf --items items.tsv --out ref.jsonl --dump ref.bin
// Candidate: runner --model q4.gguf   --items items.tsv --out q4.jsonl  --ref ref.bin
#include "llama.h"
#include "metrics.hpp"

#include <cstdio>
#include <fstream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

// Text appended after the chat template. Reasoning models need an empty think block
// so that the next token is the answer itself.
const char * const kNoThink = "<think>\n\n</think>\n\n";

struct Item { std::string id, category, question, answer; std::vector<std::string> choices; };

std::vector<std::string> split(const std::string & s, char sep) {
    std::vector<std::string> out;
    std::stringstream ss(s);
    for (std::string part; std::getline(ss, part, sep);) out.push_back(part);
    return out;
}

std::vector<Item> read_items(const std::string & path) {
    std::ifstream in(path);
    if (!in) throw std::runtime_error("cannot open items file: " + path);
    std::vector<Item> items;
    for (std::string line; std::getline(in, line);) {
        const auto f = split(line, '\t');
        if (f.size() != 5) throw std::runtime_error("bad item line: " + line);
        items.push_back({f[0], f[1], f[2], f[4], split(f[3], '|')});
    }
    if (items.empty()) throw std::runtime_error("no items in " + path);
    return items;
}

std::vector<llama_token> tokenize(const llama_vocab * vocab, const std::string & text, bool parse_special) {
    const int len = static_cast<int>(text.size());
    const int n = -llama_tokenize(vocab, text.c_str(), len, nullptr, 0, false, parse_special);
    std::vector<llama_token> out(n > 0 ? n : 0);
    if (n <= 0 || llama_tokenize(vocab, text.c_str(), len, out.data(), n, false, parse_special) != n) {
        throw std::runtime_error("tokenize failed: " + text);
    }
    return out;
}

// llama.cpp's built-in template matcher does not know every Jinja template,
// so the ChatML turn format used by Qwen models is written out here.
std::string chat_prompt(const std::string & question) {
    return "<|im_start|>user\n" + question + "<|im_end|>\n<|im_start|>assistant\n" + kNoThink;
}

std::vector<float> decode_log_probs(llama_context * ctx, std::vector<llama_token> tokens, int n_vocab) {
    if (llama_decode(ctx, llama_batch_get_one(tokens.data(), static_cast<int32_t>(tokens.size()))) != 0) {
        throw std::runtime_error("llama_decode failed");
    }
    return quantgate::log_softmax(llama_get_logits_ith(ctx, -1), n_vocab);
}

int run(const std::map<std::string, std::string> & args) {
    const auto items = read_items(args.at("--items"));

    llama_backend_init();
    llama_model * model = llama_model_load_from_file(args.at("--model").c_str(), llama_model_default_params());
    if (!model) throw std::runtime_error("cannot load model");
    llama_context_params cp = llama_context_default_params();
    cp.n_ctx = 1024;
    cp.n_batch = 1024;
    llama_context * ctx = llama_init_from_model(model, cp);
    if (!ctx) throw std::runtime_error("cannot create context");
    const llama_vocab * vocab = llama_model_get_vocab(model);
    const int n_vocab = llama_vocab_n_tokens(vocab);

    std::ofstream out(args.at("--out"));
    if (!out) throw std::runtime_error("cannot write output");
    std::ofstream dump;
    std::ifstream ref;
    if (args.count("--dump")) dump.open(args.at("--dump"), std::ios::binary);
    if (args.count("--ref")) {
        ref.open(args.at("--ref"), std::ios::binary);
        if (!ref) throw std::runtime_error("cannot open reference dump");
    }

    for (const auto & item : items) {
        const auto prompt = tokenize(vocab, chat_prompt(item.question), true);

        llama_memory_clear(llama_get_memory(ctx), true);
        const auto first = decode_log_probs(ctx, prompt, n_vocab);

        double kl = 0.0;
        bool top1 = true;
        if (dump.is_open()) {
            dump.write(reinterpret_cast<const char *>(first.data()), n_vocab * sizeof(float));
        }
        if (ref.is_open()) {
            std::vector<float> reference(n_vocab);
            ref.read(reinterpret_cast<char *>(reference.data()), n_vocab * sizeof(float));
            if (!ref) throw std::runtime_error("reference dump does not match items or vocabulary");
            kl = quantgate::kl_divergence(reference, first);
            top1 = quantgate::argmax(reference) == quantgate::argmax(first);
        }

        // Mean log-likelihood per token of each choice, from a fresh prompt.
        std::string best;
        double best_score = 0.0, correct_score = 0.0;
        for (size_t c = 0; c < item.choices.size(); ++c) {
            llama_memory_clear(llama_get_memory(ctx), true);
            auto log_probs = decode_log_probs(ctx, prompt, n_vocab);
            const auto tokens = tokenize(vocab, item.choices[c], false);
            double score = 0.0;
            for (size_t t = 0; t < tokens.size(); ++t) {
                score += log_probs[tokens[t]];
                if (t + 1 < tokens.size()) log_probs = decode_log_probs(ctx, {tokens[t]}, n_vocab);
            }
            score /= static_cast<double>(tokens.size()); // so long choices are not penalised
            if (c == 0 || score > best_score) { best = item.choices[c]; best_score = score; }
            if (item.choices[c] == item.answer) correct_score = score;
        }

        // ids, categories and choices come from items.py and contain no quotes or backslashes.
        out << "{\"id\":\"" << item.id << "\",\"category\":\"" << item.category
            << "\",\"predicted\":\"" << best << "\",\"correct\":" << (best == item.answer ? "true" : "false")
            << ",\"answer_logprob\":" << correct_score << ",\"kl\":" << kl
            << ",\"top1_agree\":" << (top1 ? "true" : "false") << "}\n";
    }

    llama_free(ctx);
    llama_model_free(model);
    llama_backend_free();
    return 0;
}

} // namespace

int main(int argc, char ** argv) {
    std::map<std::string, std::string> args;
    for (int i = 1; i + 1 < argc; i += 2) args[argv[i]] = argv[i + 1];
    if (!args.count("--model") || !args.count("--items") || !args.count("--out")) {
        std::fprintf(stderr, "usage: runner --model M.gguf --items items.tsv --out out.jsonl [--dump ref.bin | --ref ref.bin]\n");
        return 2;
    }
    try {
        return run(args);
    } catch (const std::exception & e) {
        std::fprintf(stderr, "error: %s\n", e.what());
        return 1;
    }
}
