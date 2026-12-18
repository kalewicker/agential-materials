#include "schedule_bank.hpp"
#include <iostream>
#include <string>

using namespace am::junction;

int main(int argc, char** argv) try {
    const bool fresh = argc==2 && std::string(argv[1])=="fresh";
    if (argc!=1 && !fresh) throw std::invalid_argument("expected fresh or no arguments");
    unsigned seed,arm,branch,rank;
    uint64_t parent,child;
    std::cin.tie(nullptr);
    while (std::cin >> seed) {
        if (!(std::cin >> arm >> branch >> rank >> parent >> child) ||
            arm>1 || branch<10 || branch>13 || (fresh ? (rank<1024 || rank>=1792) : rank>=4) || parent==child)
            throw std::invalid_argument("invalid delayed pair");
        const auto bank = training(seed,branch<12 ? contextual : ordered,branch%2);
        const unsigned stream = fresh ? rank : 100+8*branch+rank;
        constexpr unsigned horizon = 13;
        const unsigned charge = 128*(24+13*(arm ? 18 : 16));
        for (auto code : {parent,child}) {
            Pop start;
            start.fill(unpack(code));
            auto history = search(start,seed,arm,stream,false,charge,charge*population*horizon,
                                  [&](const Genome& g){ return fitness(g,arm,bank); },
                                  KeepProposals{},horizon);
            unsigned t = 0;
            for (const auto& gen : history) {
                ++t;
                for (unsigned i=0; i<population; ++i)
                    std::cout << seed << ' ' << arm << ' ' << branch << ' ' << t << ' ' << i
                              << ' ' << gen.parent[i] << ' ' << gen.genomes[i].code()
                              << ' ' << gen.fitness[i] << '\n';
            }
        }
    }
    if (!std::cin.eof() || !std::cout) throw std::runtime_error("delayed I/O failure");
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
