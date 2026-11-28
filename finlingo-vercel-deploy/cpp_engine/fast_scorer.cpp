// High-speed C++17 Lexical & Discipline Difficulty Engine for FinLingo
// Compile: g++ -O3 -std=c++17 fast_scorer.cpp -o fast_scorer
#include <algorithm>
#include <cctype>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

struct EvalResult {
    int word_count;
    int finance_tech_hits;
    int score;
    std::string difficulty_mode;
};

std::string to_lower(std::string s) {
    std::transform(s.begin(), s.end(), s.begin(), [](unsigned char c) { return std::tolower(c); });
    return s;
}

EvalResult evaluate_response(const std::string& text, int days_away) {
    static const std::vector<std::string> domain_terms = {
        "arr", "mrr", "saas", "ebitda", "opex", "capex", "runway", "churn",
        "cash", "margin", "roi", "sla", "api", "cloud", "budget", "liquidity",
        "payback", "valuation", "revenue", "working", "capital", "strategy"
    };

    std::istringstream iss(text);
    std::string token;
    int words = 0;
    int hits = 0;

    while (iss >> token) {
        words++;
        std::string clean;
        for (char c : token) {
            if (std::isalnum(static_cast<unsigned char>(c))) clean.push_back(c);
        }
        std::string low = to_lower(clean);
        if (std::find(domain_terms.begin(), domain_terms.end(), low) != domain_terms.end()) {
            hits++;
        }
    }

    bool hard_mode = days_away > 2;
    int base = (words >= 25) ? 62 : (words >= 12 ? 50 : 25);
    int bonus = std::min(38, hits * 9);
    int raw_score = std::min(100, base + bonus);
    // In >2-day Discipline Hard Mode, stricter grading threshold applies
    int final_score = hard_mode ? std::max(0, raw_score - 8) : raw_score;

    return {words, hits, final_score, hard_mode ? "HARD_DISCIPLINE_C1" : "STANDARD"};
}

int main(int argc, char* argv[]) {
    int days_away = (argc > 1) ? std::stoi(argv[1]) : 0;
    std::ostringstream buffer;
    buffer << std::cin.rdbuf();
    EvalResult r = evaluate_response(buffer.str(), days_away);
    std::cout << "{\"word_count\":" << r.word_count
              << ",\"domain_hits\":" << r.finance_tech_hits
              << ",\"score\":" << r.score
              << ",\"difficulty_mode\":\"" << r.difficulty_mode << "\"}\n";
    return 0;
}
