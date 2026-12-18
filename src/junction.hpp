#pragma once
#include "probes.hpp"
#include <algorithm>
#include <vector>

namespace am::junction {
enum Task { base, transport, detour, delayed, ordered, maintain, repair, contextual };
enum class Intervention { intact, no_cue, no_pulse, no_trace, no_noise };

struct Genome {
    unsigned mask = 0;
    std::array<int,8> w{};
    uint64_t code() const {
        uint64_t id = mask;
        for (int v : w) id = (id<<4) | uint64_t(v+7);
        return id;
    }
};

inline Genome unpack(uint64_t code) {
    Genome g;
    if (code>>40) throw std::invalid_argument("genome overflow");
    g.mask = unsigned(code>>32);
    for (int j=7; j>=0; --j) {
        g.w[j] = int(code & 15)-7;
        if (g.w[j]>7) throw std::invalid_argument("invalid weight");
        code >>= 4;
    }
    return g;
}

struct Episode {
    Task task;
    int sign, initial, length;
    unsigned noise;
    bool blocked, reverse;
};

// Counter-based exogenous tapes are invariant to selection and branch order.
inline uint64_t mix(uint64_t x) {
    x = (x ^ (x >> 30))*0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27))*0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}

inline Episode scenario(unsigned seed, Task task, unsigned bank, unsigned i) {
    // Pair nuisance and timing across all cue x context counterfactuals.
    const unsigned tape = task==contextual ? (i & ~5u) : i;
    uint64_t x = mix((uint64_t(seed)<<32) | (unsigned(task)<<16) | (bank<<8) | tape);
    constexpr int lengths[] = {1,2,6,7};
    Task kind = task==base ? ((i&4) ? repair : maintain) : task;
    return {kind,(i&1)?1:-1,(i&2)?1:-1,bank ? lengths[i/8] : 3+int(x%3),
            unsigned(x>>32),kind==detour && (i&4),kind==contextual && (i&4)};
}

struct Local {
    int cue, gate, obstruction, receipt, noise, token;
};

// Two fractional bits per tick make the dyadic trace exact.
template<unsigned Bits>
struct FixedController {
    static_assert(Bits <= 48);
    static constexpr int64_t one = int64_t{1} << Bits;
    int64_t z = 0;
    int choose(const Genome& g, bool slow, Local v, bool clamp=false) {
        if (slow) z = clamp ? 0 : (3*z + v.cue*one)/4;
        const int64_t features[] = {v.cue*one, v.gate*one, v.obstruction*one,
            v.receipt*v.gate*one, one, slow ? z : v.cue*one, v.noise*one, v.token*one};
        int64_t sum = 0;
        for (int j=0; j<8; ++j) sum += ((g.mask>>j)&1) * features[j] * g.w[j];
        return sum>=0 ? 1 : -1;
    }
};

using Controller = FixedController<24>;

inline bool episode(const Genome& g, bool slow, Episode e,
                    Intervention edit=Intervention::intact) {
    Controller policy;
    int gate = e.initial;
    bool ok = true;
    const bool memory = e.task==delayed || e.task==ordered || e.task==contextual;
    for (int t=0; t<12; ++t) {
        if (e.task==repair && t==8) gate = -e.sign;
        const bool token = ((memory || e.task==transport || e.task==detour) && t==8)
                           || (e.task==ordered && t==10);
        int cue = memory && t>=e.length ? 0 : e.sign;
        if (edit==Intervention::no_cue) cue=0;
        const bool pulse = (e.task==ordered && t==9) ||
                           (e.reverse && t==7 && edit!=Intervention::no_pulse);
        const int noise = (e.noise>>t)&1 ? 1 : -1;
        Local v{cue,gate,e.blocked ? e.sign : 0,pulse,
                edit==Intervention::no_noise ? 0 : noise,token};
        gate = policy.choose(g,slow,v,edit==Intervention::no_trace);
        if (token) {
            const int sink = t==10 || e.blocked || e.reverse ? -e.sign : e.sign;
            ok &= gate==sink;
        }
        if ((e.task==maintain && (t==5 || t==8)) || (e.task==repair && t==8))
            ok &= gate==e.sign;
    }
    return ok;
}

inline unsigned test(const Genome& g, bool slow, unsigned seed, Task task, unsigned bank,
                     Intervention edit=Intervention::intact, std::array<unsigned,4>* bins=nullptr) {
    unsigned score = 0;
    for (unsigned i=0; i<(bank ? 32u : 8u); ++i) {
        const auto e = scenario(seed,task,bank,i);
        const bool ok = episode(g,slow,e,edit);
        if (bins) (*bins)[2*e.reverse+(e.sign>0)] += ok;
        score += ok;
    }
    return score;
}

constexpr unsigned population = 64;
constexpr unsigned budget = 4423680;
constexpr unsigned price(bool slow) { return slow ? 1920 : 1728; }
constexpr unsigned generations(bool slow) { return budget/(population*price(slow)); }
static_assert(generations(false)*population*price(false)==budget);
static_assert(generations(true)*population*price(true)==budget);

inline Genome fresh(Pcg32& rng) {
    Genome g;
    g.mask = rng.below(256);
    for (int& v : g.w) v = int(rng.below(15))-7;
    return g;
}
template<class Draws>
inline void mutate(Genome& g, Draws& rng) {
    if (rng.below(8)==0) g.mask ^= 1u<<rng.below(8);
    if (rng.below(4)<3) {
        auto& v = g.w[rng.below(8)];
        int step = rng.below(2) ? 1 : -1;
        if (std::abs(v+step)>7) step = -step;
        v += step;
    }
}

using Pop = std::array<Genome,population>;
struct Generation {
    Pop genomes{};
    std::array<unsigned,population> parent{}, fitness{};
    std::array<unsigned,population> priority = [] {
        std::array<unsigned,population> order{};
        for (unsigned i=0; i<population; ++i) order[i] = i;
        return order;
    }();
    std::array<unsigned,population> tournament_priority = priority;
    bool better(unsigned a, unsigned b, bool tournament=false) const {
        const auto& rank = tournament ? tournament_priority : priority;
        return fitness[a]==fitness[b] ? rank[a]<rank[b] : fitness[a]>fitness[b];
    }
    unsigned winner(unsigned omit=population) const {
        unsigned best = omit==0 ? 1 : 0;
        for (unsigned i=0; i<population; ++i)
            if (i!=omit && better(i,best)) best=i;
        return best;
    }
};

struct KeepProposals {
    void operator()(unsigned, Generation&, const Generation*) const {}
};

template<class Score, class Inherit=KeepProposals>
inline auto search(const Pop& start, unsigned seed, bool slow, unsigned stream,
                   bool frozen, unsigned charge, unsigned limit, Score score,
                   Inherit inherit = {}, unsigned horizon = 0) {
    Pcg32 rng(mix((uint64_t(seed)<<32) | (unsigned(slow)<<16) | stream));
    std::vector<Generation> archive(horizon ? horizon : generations(slow));
    unsigned work = 0;
    for (unsigned t=0; t<archive.size(); ++t) {
        auto& gen = archive[t];
        if (!t) gen.genomes = start;
        else {
            auto& prev = archive[t-1];
            gen.parent[0] = prev.winner();
            gen.parent[1] = prev.winner(gen.parent[0]);
            for (unsigned i=0; i<population; ++i) {
                if (i>=2) {
                    auto best = rng.below(population);
                    for (int j=0; j<2; ++j) {
                        auto challenger = rng.below(population);
                        if (prev.better(challenger,best,true)) best=challenger;
                    }
                    gen.parent[i] = best;
                }
                gen.genomes[i] = prev.genomes[gen.parent[i]];
                if (i>=2 && !frozen) mutate(gen.genomes[i],rng);
            }
        }
        for (unsigned i=0; i<population; ++i) {
            if (charge>limit-work) throw std::runtime_error("budget exhausted");
            work += charge;
            gen.fitness[i] = score(gen.genomes[i]);
        }
        inherit(t+1,gen,t ? &archive[t-1] : nullptr);
    }
    if (work!=limit) throw std::runtime_error("incomplete round");
    return archive;
}

inline auto evolve(const Pop& start, unsigned seed, bool slow, Task task,
                   unsigned stream, bool frozen) {
    return search(start,seed,slow,stream,frozen,price(slow),budget,
                  [&](const Genome& g){ return test(g,slow,seed,task,0); });
}
}
