// Scores multiple-choice items with a GGUF model and compares its next-token
// distribution with a reference run.
//
// Items: one per line, tab separated: id, category, question, choices (| separated), answer.
// Reference: runner --model bf16.gguf --items items.tsv --out ref.jsonl --dump ref.bin
// Candidate: runner --model q4.gguf   --items items.tsv --out q4.jsonl  --ref ref.bin
//
// The dump holds each item's next-token log-probabilities as 16-bit floats.
#include "ggml.h"
#include "items.hpp"
#include "llama.h"
#include "metrics.hpp"

#include <algorithm>
#include <cstdio>
#include <fstream>
#include <map>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

// llama.cpp's built-in template matcher does not know every Jinja template, so the
// ChatML turns used by Qwen models are written out here. Reasoning models get an
// empty think block so that the next token is the answer itself.
std::string chat_prompt(const std::string & question, const std::string & style) {
    const std::string turns = "<|im_start|>user\n" + question + "<|im_end|>\n<|im_start|>assistant\n";
    return style == "chatml" ? turns : turns + "<think>\n\n</think>\n\n";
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

struct Model {
    llama_model * model = nullptr;
    llama_context * ctx = nullptr;
    int n_vocab = 0;

    Model(const std::string & path, int gpu_layers) {
        llama_model_params mp = llama_model_default_params();
        if (gpu_layers >= 0) mp.n_gpu_layers = gpu_layers;
        model = llama_model_load_from_file(path.c_str(), mp);
        if (!model) throw std::runtime_error("cannot load model: " + path);
        llama_context_params cp = llama_context_default_params();
        cp.n_ctx = 1024;
        cp.n_batch = 1024;
        if (gpu_layers == 0) {
            cp.offload_kqv = false;
            cp.op_offload = false;
        }
        ctx = llama_init_from_model(model, cp);
        if (!ctx) throw std::runtime_error("cannot create context");
        n_vocab = llama_vocab_n_tokens(llama_model_get_vocab(model));
    }
    ~Model() {
        if (ctx) llama_free(ctx);
        if (model) llama_model_free(model);
    }
    Model(const Model &) = delete;
    Model & operator=(const Model &) = delete;

    std::vector<float> decode(std::vector<llama_token> tokens) {
        if (llama_decode(ctx, llama_batch_get_one(tokens.data(), static_cast<int32_t>(tokens.size()))) != 0) {
            throw std::runtime_error("llama_decode failed");
        }
        return quantgate::log_softmax(llama_get_logits_ith(ctx, -1), n_vocab);
    }
};

int run(const std::map<std::string, std::string> & args) {
    const auto items = quantgate::read_items(args.at("--items"));
    const std::string style = args.count("--template") ? args.at("--template") : "chatml-nothink";
    if (style != "chatml" && style != "chatml-nothink") throw std::runtime_error("unknown template: " + style);
    const int gpu_layers = args.count("--gpu-layers") ? std::stoi(args.at("--gpu-layers")) : -1;
    // --redecode feeds the prompt again for every choice instead of restoring its state.
    // It is slower and exists to check that restoring changes nothing.
    const bool redecode = args.count("--redecode") && args.at("--redecode") == "1";

    Model m(args.at("--model"), gpu_layers);
    const llama_vocab * vocab = llama_model_get_vocab(m.model);

    std::ofstream out(args.at("--out"));
    if (!out) throw std::runtime_error("cannot write output");
    std::ofstream dump;
    std::ifstream ref;
    if (args.count("--dump")) {
        dump.open(args.at("--dump"), std::ios::binary);
        if (!dump) throw std::runtime_error("cannot write reference dump");
    }
    if (args.count("--ref")) {
        ref.open(args.at("--ref"), std::ios::binary);
        if (!ref) throw std::runtime_error("cannot open reference dump");
    }

    std::vector<ggml_fp16_t> half(m.n_vocab);
    std::vector<uint8_t> state;
    for (const auto & item : items) {
        const auto prompt = tokenize(vocab, chat_prompt(item.question, style), true);

        llama_memory_clear(llama_get_memory(m.ctx), true);
        const auto first = m.decode(prompt);
        state.resize(llama_state_seq_get_size(m.ctx, 0));
        if (llama_state_seq_get_data(m.ctx, state.data(), state.size(), 0) == 0) {
            throw std::runtime_error("cannot save prompt state");
        }

        double kl = 0.0;
        bool top1 = true;
        if (dump.is_open()) {
            ggml_fp32_to_fp16_row(first.data(), half.data(), m.n_vocab);
            dump.write(reinterpret_cast<const char *>(half.data()), m.n_vocab * sizeof(ggml_fp16_t));
        }
        if (ref.is_open()) {
            ref.read(reinterpret_cast<char *>(half.data()), m.n_vocab * sizeof(ggml_fp16_t));
            if (!ref) throw std::runtime_error("reference dump does not match items or vocabulary");
            std::vector<float> wide(m.n_vocab);
            ggml_fp16_to_fp32_row(half.data(), wide.data(), m.n_vocab);
            const auto reference = quantgate::log_softmax(wide.data(), wide.size()); // renormalise
            kl = quantgate::kl_divergence(reference, first);
            top1 = quantgate::argmax(reference) == quantgate::argmax(first);
        }

        std::vector<double> scores;
        std::vector<size_t> lengths;
        for (const auto & choice : item.choices) {
            const auto tokens = tokenize(vocab, choice, false);
            double score = first[tokens[0]];
            if (tokens.size() > 1 || redecode) {
                llama_memory_clear(llama_get_memory(m.ctx), true);
                if (redecode) {
                    m.decode(prompt);
                } else if (llama_state_seq_set_data(m.ctx, state.data(), state.size(), 0) == 0) {
                    throw std::runtime_error("cannot restore prompt state");
                }
                for (size_t t = 1; t < tokens.size(); ++t) score += m.decode({tokens[t - 1]})[tokens[t]];
            }
            scores.push_back(score);
            lengths.push_back(tokens.size());
        }

        out << quantgate::result_json(item, scores, lengths, kl, top1) << '\n';
    }
    if (ref.is_open() && ref.peek() != std::ifstream::traits_type::eof()) {
        throw std::runtime_error("reference dump is longer than the items");
    }
    return 0;
}

} // namespace

int main(int argc, char ** argv) {
    std::map<std::string, std::string> args;
    for (int i = 1; i + 1 < argc; i += 2) args[argv[i]] = argv[i + 1];
    if (!args.count("--model") || !args.count("--items") || !args.count("--out")) {
        std::fprintf(stderr,
                     "usage: runner --model M.gguf --items items.tsv --out out.jsonl\n"
                     "              [--dump ref.bin | --ref ref.bin] [--template chatml-nothink|chatml]\n"
                     "              [--gpu-layers N] [--redecode 1]\n");
        return 2;
    }
    try {
        llama_backend_init();
        const int code = run(args);
        llama_backend_free();
        return code;
    } catch (const std::exception & e) {
        std::fprintf(stderr, "error: %s\n", e.what());
        return 1;
    }
}
