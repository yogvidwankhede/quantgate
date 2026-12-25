#pragma once
// Reading items and writing result lines; no llama.cpp dependency, so it is testable alone.
#include <cstdio>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace quantgate {

struct Item {
    std::string id, category, question;
    std::vector<std::string> choices;
    size_t answer = 0;
};

inline std::vector<std::string> split(const std::string & s, char sep) {
    std::vector<std::string> out;
    std::stringstream ss(s);
    for (std::string part; std::getline(ss, part, sep);) out.push_back(part);
    return out;
}

inline Item parse_item(const std::string & line) {
    const auto f = split(line, '\t');
    if (f.size() != 5) throw std::runtime_error("bad item line: " + line);
    Item item{f[0], f[1], f[2], split(f[3], '|'), 0};
    while (item.answer < item.choices.size() && item.choices[item.answer] != f[4]) ++item.answer;
    if (item.choices.size() < 2 || item.answer == item.choices.size()) {
        throw std::runtime_error("answer is not one of the choices: " + line);
    }
    for (const auto & c : item.choices) {
        if (c.empty()) throw std::runtime_error("empty choice: " + line);
    }
    return item;
}

inline std::vector<Item> read_items(const std::string & path) {
    std::ifstream in(path);
    if (!in) throw std::runtime_error("cannot open items file: " + path);
    std::vector<Item> items;
    for (std::string line; std::getline(in, line);) items.push_back(parse_item(line));
    if (items.empty()) throw std::runtime_error("no items in " + path);
    return items;
}

inline std::string json_string(const std::string & s) {
    std::string out = "\"";
    for (const char c : s) {
        if (c == '"' || c == '\\') {
            out += '\\';
            out += c;
        } else if (static_cast<unsigned char>(c) < 0x20) {
            char buf[8];
            std::snprintf(buf, sizeof(buf), "\\u%04x", c);
            out += buf;
        } else {
            out += c;
        }
    }
    return out + "\"";
}

inline std::string result_json(const Item & item, const std::vector<double> & logprob,
                               const std::vector<size_t> & tokens, double kl, bool top1) {
    std::ostringstream out;
    out.precision(7);
    out << "{\"id\":" << json_string(item.id) << ",\"category\":" << json_string(item.category)
        << ",\"answer\":" << item.answer << ",\"logprob\":[";
    for (size_t i = 0; i < logprob.size(); ++i) out << (i ? "," : "") << logprob[i];
    out << "],\"tokens\":[";
    for (size_t i = 0; i < tokens.size(); ++i) out << (i ? "," : "") << tokens[i];
    out << "],\"kl\":" << kl << ",\"top1_agree\":" << (top1 ? "true" : "false") << "}";
    return out.str();
}

} // namespace quantgate
