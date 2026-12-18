#include "schedule_bank.hpp"
#include <iostream>
#include <string>

using namespace am::junction;

namespace {
bool block_change(bool restricted, const Generation& gen, const Generation& prev, unsigned i) {
    const unsigned parent = gen.parent[i];
    return restricted && i>=2 && gen.fitness[i]==prev.fitness[parent] &&
           gen.genomes[i].code()!=prev.genomes[parent].code();
}

void block(unsigned seed, std::ostream& out) {
    am::Pcg32 rng(seed);
    Pop start;
    for (auto& g : start) g = fresh(rng);
    for (bool slow : {false,true}) {
        const auto history = evolve(start,seed,slow,base,0,false);
        unsigned t = 0;
        for (const auto& gen : history) {
            ++t;
            for (unsigned i=0; i<population; ++i)
                out << seed << ' ' << slow << " 0 " << t << ' ' << i << ' ' << gen.parent[i]
                    << ' ' << gen.genomes[i].code() << ' ' << gen.fitness[i] << '\n';
        }
        Pop clones;
        clones.fill(history.back().genomes[history.back().winner()]);
        for (Task task : {contextual,ordered}) for (bool crossed : {false,true}) {
            const auto bank = training(seed,task,crossed);
            const unsigned charge = 128*(24+13*(slow ? 18 : 16));
            const unsigned stream = task==contextual ? 10 : 12;
            for (bool restricted : {false,true}) {
                auto inherit = [&](unsigned generation, Generation& gen, const Generation* prev) {
                    for (unsigned i=0; i<population; ++i) {
                        const auto proposed = gen.genomes[i].code();
                        if (prev && block_change(restricted,gen,*prev,i))
                            gen.genomes[i] = prev->genomes[gen.parent[i]];
                        out << seed << ' ' << slow << ' ' << stream+crossed << ' ' << generation
                            << ' ' << i << ' ' << gen.parent[i] << ' ' << proposed << ' '
                            << gen.fitness[i] << ' ' << restricted << ' ' << gen.genomes[i].code() << '\n';
                    }
                };
                search(clones,seed,slow,stream,false,charge,charge*population*generations(slow),
                       [&](const Genome& g){ return fitness(g,slow,bank); },inherit);
            }
        }
    }
}

void controls() {
    Generation prev,gen;
    gen.genomes[2].mask = 1;
    if (!block_change(true,gen,prev,2) || block_change(false,gen,prev,2) ||
        block_change(true,gen,prev,3)) throw std::runtime_error("neutral control");
    gen.fitness[2] = 1;
    if (block_change(true,gen,prev,2)) throw std::runtime_error("improvement blocked");
    prev.fitness[0] = 2;
    if (block_change(true,gen,prev,2)) throw std::runtime_error("decline blocked");
}
}

int main(int argc, char** argv) try {
    if (argc==2 && std::string(argv[1])=="fixture") {
        controls();
        block(95,std::cout);
    } else if (argc==2 && std::string(argv[1])=="pilot") {
        for (unsigned seed=2901; seed<=2924; ++seed) block(seed,std::cout);
    } else if (argc==2 && std::string(argv[1])=="replication") {
        for (unsigned seed=3001; seed<=3024; ++seed) block(seed,std::cout);
    } else throw std::invalid_argument("expected fixture, pilot or replication");
    if (!std::cout) throw std::runtime_error("write failure");
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
