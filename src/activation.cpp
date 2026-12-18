#include "schedule_bank.hpp"
#include <iostream>

using namespace am::junction;

int main() try {
    constexpr unsigned seed = 3212, horizon = 13, charge = 128*(24+13*18);
    const auto bank = training(seed,contextual,false);
    unsigned stream,blocked;
    uint64_t code;
    std::cin.tie(nullptr);
    while (std::cin >> stream) {
        if (!(std::cin >> blocked >> code) || stream>=65536 || blocked>1)
            throw std::invalid_argument("bad activation assignment");
        Pop start;
        start.fill(unpack(code));
        auto score = [&](Genome expressed) {
            // Keep the inherited genome and its mutation draws intact.
            if (blocked) expressed.mask &= ~(1u<<3);
            return fitness(expressed,true,bank);
        };
        auto archive = search(start,seed,true,stream,false,charge,charge*population*horizon,
                              score,KeepProposals{},horizon);
        unsigned t = 0;
        for (const auto& gen : archive) {
            ++t;
            for (unsigned i=0; i<population; ++i)
                std::cout << seed << " 1 10 " << t << ' ' << i << ' ' << gen.parent[i]
                          << ' ' << gen.genomes[i].code() << ' ' << gen.fitness[i] << '\n';
        }
    }
    if (!std::cin.eof() || !std::cout) throw std::runtime_error("activation I/O failure");
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
