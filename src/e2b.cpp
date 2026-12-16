#include "junction.hpp"
#include <iostream>
#include <fstream>
#include <filesystem>
#include <charconv>
using namespace am::junction;

void write_archive(std::ostream& out, unsigned seed, bool slow, unsigned stream,
                   const std::vector<Generation>& generations) {
    for (unsigned t=0; t<generations.size(); ++t) {
        const auto& g = generations[t];
        for (unsigned i=0; i<population; ++i)
            out << seed << ' ' << slow << ' ' << stream << ' ' << t+1 << ' ' << i
                << ' ' << g.parent[i] << ' ' << g.genomes[i].code() << ' ' << g.fitness[i] << '\n';
    }
}

void run(unsigned seed, std::ostream& log, std::ostream& probes) {
    am::Pcg32 rng(seed);
    Pop initial;
    for (auto& g : initial) g = fresh(rng);
    for (bool slow : {false,true}) {
        Pop start = initial;
        for (unsigned r=0; r<=2; ++r) {
            auto hist = evolve(start,seed,slow,Task(r),r,false);
            write_archive(log,seed,slow,r,hist);
            start = hist.back().genomes;
            if (r==1) continue;
            const auto founder = start[hist.back().winner()];
            Pop clones;
            clones.fill(founder);
            for (Task task : {delayed,ordered}) for (bool frozen : {false,true}) {
                unsigned id = 10 + 2*r + 2*(task-delayed) + frozen;
                auto fork = evolve(clones,seed,slow,task,id,frozen);
                write_archive(log,seed,slow,id,fork);
                unsigned pos = fork.back().winner();
                const auto size = fork.size();
                auto measure = [&](unsigned t, const Genome& g) {
                    probes << seed << ' ' << slow << ' ' << id << ' ' << t << ' ' << pos
                           << ' ' << g.code() << ' ' << test(g,slow,seed,task,1)
                           << ' ' << test(g,slow,seed,task,2)
                           << ' ' << test(g,slow,seed,maintain,1)
                           << ' ' << test(g,slow,seed,repair,1) << '\n';
                };
                for (unsigned t=size; t>0; --t) {
                    if (t==size || t==size*3/4 || t==size/2)
                        measure(t,fork[t-1].genomes[pos]);
                    pos = fork[t-1].parent[pos];
                }
                measure(0,founder);
            }
        }
    }
}

int main(int argc, char** argv) try {
    if (argc!=3) throw std::invalid_argument("usage: am_e2b NEW_DIRECTORY pilot|test");
    const std::string mode = argv[2];
    if (mode!="pilot" && mode!="test") throw std::invalid_argument("unknown mode");
    std::filesystem::path dst(argv[1]);
    if (!std::filesystem::create_directory(dst)) throw std::runtime_error("directory exists");
    std::ofstream log, probes;
    for (auto file : {&log,&probes}) file->exceptions(std::ios::failbit|std::ios::badbit);
    log.open(dst/"births.txt");
    probes.open(dst/"probes.txt");
    if (mode=="test") run(97,log,probes);
    else for (unsigned seed=2101; seed<=2106; ++seed) run(seed,log,probes);
    log.close();
    probes.close();
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
