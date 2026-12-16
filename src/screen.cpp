#include "matched.hpp"
#include <charconv>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string_view>

uint64_t number(std::string_view arg) {
    uint64_t value;
    auto end = arg.data()+arg.size();
    auto [ptr,ec] = std::from_chars(arg.data(),end,value);
    if (ec!=std::errc{} || ptr!=end) throw std::invalid_argument("unsigned integer required");
    return value;
}

int main(int argc, char** argv) try {
    using namespace am;
    const bool extended = argc==5 && std::string_view(argv[4])=="--matched";
    if (!extended && argc!=4)
        throw std::invalid_argument("usage: am_screen CELL SEED MAX_WORK [--matched]");
    auto cell = number(argv[1]), seed = number(argv[2]);
    if (cell>=32) throw std::invalid_argument("cell out of range");
    Ledger ledger{extended ? 17624u : 6000u,0,number(argv[3])};
    Path root{Network(unsigned(cell),seed),ledger};
    std::ostringstream out;
    out << std::setprecision(17);
    if (extended) {
        const auto results = matched(root,seed);
        const auto paths = am::access(root.model);
        out << R"({"access":[)" << std::boolalpha << paths[0] << ',' << paths[1]
            << R"(],"pre":)";
        emit(out,results.pre);
        out << R"(,"blocks":)";
        emit(out,results.blocks);
        out << R"(,"traces":)";
        emit(out,results.timing);
    } else {
        auto record = [&](auto branch, double c, double u) {
            out << '[' << branch.model.output();
            for (unsigned t=0; t<8; ++t) {
                branch.step(c,u);
                out << ',' << branch.model.output();
            }
            out << ']';
        };
        root.idle(192);
        out << R"({"pre":)";
        record(root,.8,0);
        root.idle(72);
        out << R"(,"traces":[)";
        const Trial cases[] = {{16,20},{0,20},{20,16},{16,20,.8,false},
                               {16,20,0,true},{16,20,0,false}};
        bool first = true;
        for (auto trial : cases) {
            auto branch = train(root,uniform(trial));
            if (!first) out << ',';
            first = false;
            out << '[';
            record(branch,.8,0);
            out << ',';
            record(branch,.4,0);
            out << ',';
            record(branch,0,.8);
            out << ']';
        }
        out << ']';
    }
    out << R"(,"seed":)" << seed << R"(,"cell":)" << cell
        << R"(,"ticks":)" << ledger.used << R"(,"edges":)" << ledger.edges
        << R"(,"ports":)" << ledger.ports << R"(,"nodes":)" << ledger.nodes
        << R"(,"work":)" << ledger.work() << '}';
    std::cout << out.str() << '\n';
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 2;
}
