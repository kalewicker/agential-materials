#pragma once
#include "network.hpp"
#include <ostream>

namespace am {
inline std::array<bool,2> access(const Network& model) {
    std::array<bool,32> seen{};
    seen[model.n-1] = true;
    for (unsigned pass=0; pass<model.n; ++pass)
        for (unsigned i=0; i<model.n; ++i)
            if (seen[i])
                for (unsigned j=0; j<model.k; ++j)
                    if (model.nodes[i].weight[j]!=0)
                        seen[model.nodes[i].source[j]] = true;
    return {seen[0],seen[1]};
}

// Each response clone starts at the same instant. Column zero is its baseline.
using Trace = std::array<double,9>;
using Probes = std::array<Trace,4>;
inline Trace trace(auto path, double c, double u) {
    Trace values{};
    values[0] = path.model.output();
    for (unsigned i=1; i<values.size(); ++i) {
        path.step(c,u);
        values[i] = path.model.output();
    }
    return values;
}

inline Probes observe(const auto& path, double second) {
    return {trace(path,.8,0),trace(path,second,0),trace(path,0,.8),trace(path,0,0)};
}

struct Matched {
    Probes pre;
    std::array<Probes,7> timing;
    std::array<std::array<std::array<Probes,2>,3>,2> blocks;
};

inline Matched matched(auto root, uint64_t seed) {
    Matched result{};
    root.idle(192);
    result.pre = observe(root,-.8);
    root.idle(72);
    const Trial cases[] = {{16,20},{0,20},{20,16},{16,20,.8,false},
                           {16,20,0,true},{16,20,0,false},{0,20,.8,false}};
    for (unsigned i=0; i<result.timing.size(); ++i)
        result.timing[i] = observe(train(root,uniform(cases[i])),.4);

    const auto histories = assignments(seed ^ 0x50404ULL);
    for (unsigned b=0; b<2; ++b) {
        for (unsigned arm=0; arm<3; ++arm) {
            auto h = histories[arm];
            if (b) for (auto& t : h) {
                t.cue = -t.cue;
                t.reward = !t.reward;
            }
            auto& pair = result.blocks[b][arm];
            pair[0] = observe(train(root,h),-.8);
            for (auto& t : h) t.reward = false;
            pair[1] = observe(train(root,h),-.8);
        }
    }
    return result;
}

inline void emit(std::ostream& out, double x) { out << x; }
template<class T, size_t N>
void emit(std::ostream& out, const std::array<T,N>& values) {
    out << '[';
    for (size_t i=0; i<N; ++i) {
        if (i) out << ',';
        emit(out,values[i]);
    }
    out << ']';
}
} // namespace am
