#include "probes.hpp"
#include <charconv>
#include <iomanip>
#include <iostream>
#include <string_view>

uint64_t parse(std::string_view input) {
    uint64_t n;
    auto end = input.data()+input.size();
    auto [ptr, ec] = std::from_chars(input.data(),end,n);
    if (ec!=std::errc{} || ptr!=end) throw std::invalid_argument("expected unsigned integer");
    return n;
}

int main(int argc, char** argv) try {
    using namespace am;
    if (argc!=4 || std::string_view(argv[1])!="fixtures")
        throw std::invalid_argument("usage: am_run fixtures SEED MAX_TICKS");
    const auto seed = parse(argv[2]);
    Ledger budget{parse(argv[3])};
    const auto histories = assignments(seed);
    const auto rows = screen(budget);
    const Specificity tests[] = {
        discriminate(Path{gain_switch(),budget},histories),
        discriminate(Path{Learner{},budget},histories),
        discriminate(Path{Constant{},budget},histories)
    };
    const double gain = rows[0].cs - rows[1].cs;
    const bool ok = gain>.1 && !tests[0].passes() && tests[1].passes() && !tests[2].passes();
    // Emit only complete sets.
    std::cout << std::setprecision(17) << std::boolalpha
              << R"({"protocol":"fixture-1.1","seed":)" << seed
              << R"(,"ticks":)" << budget.used << R"(,"max_ticks":)" << budget.limit
              << R"(,"gain":)" << gain << R"(,"checks_passed":)" << ok
              << R"(,"screen":{)";
    const char* labels[] = {"paired","separated","backward","cs_only","us_only","sham"};
    for (unsigned i=0; i<rows.size(); ++i) {
        const auto& x = rows[i];
        std::cout << (i ? ",\"" : "\"") << labels[i] << R"(":{"baseline":)" << x.baseline
                  << R"(,"cs":)" << x.cs << R"(,"weak":)" << x.weak << R"(,"us":)" << x.us << "}";
    }
    std::cout << R"(},"specificity":{)";
    const char* names[] = {"gain_switch","learner","constant"};
    for (int i=0; i<3; ++i) {
        auto d = tests[i].d;
        std::cout << (i ? ",\"" : "\"") << names[i] << R"(":{"d":[)"
                  << d[0] << "," << d[1] << "," << d[2]
                  << R"(],"passes":)" << tests[i].passes() << "}";
    }
    std::cout << "}}\n";
    return ok ? 0 : 1;
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 2;
}
