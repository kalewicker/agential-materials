#pragma once
#include "probes.hpp"
#include <algorithm>
#include <numeric>

namespace am {
struct Network {
    struct Node {
        std::array<unsigned,4> source{};
        std::array<double,4> weight{};
        double bias{}, alpha{};
    };
    unsigned n, k;
    std::array<Node,32> nodes{};
    std::array<double,32> x{};

    Network(unsigned cell, uint64_t seed) : n(4u << ((cell/8)%4)), k(2+2*((cell/4)%2)) {
        if (cell>=32) throw std::invalid_argument("unknown parameter cell");
        const double scale = (.5*(1u << (cell%4)))/std::sqrt(double(k));
        Pcg32 rng(seed);
        auto unit = [&]{ return rng.next()*0x1p-32; };
        for (unsigned i=0; i<n; ++i) {
            auto& v = nodes[i];
            v.bias = unit()-.5;
            v.alpha = .1/(.5+1.5*unit());
            x[i] = .2*unit()-.1;
            std::array<unsigned,32> order{};
            std::iota(order.begin(),order.end(),0);
            for (unsigned j=0; j<k; ++j) {
                std::swap(order[j],order[j+rng.below(n-j)]);
                v.source[j] = order[j];
                v.weight[j] = scale*(2*unit()-1);
            }
        }
    }
    void charge(Ledger& budget) const { budget.charge(n,k); }
    double output() const { return x[n-1]; }
    void step(double c, double u) {
        std::array<double,32> y{};
        for (unsigned i=0; i<n; ++i) {
            const auto& v = nodes[i];
            double drive = v.bias;
            if (i==0) drive += c;
            if (i==1) drive += u;
            for (unsigned j=0; j<k; ++j)
                drive += v.weight[j]*x[v.source[j]];
            y[i] = x[i]+v.alpha*(std::tanh(drive)-x[i]);
            if (!(std::abs(y[i])<=1)) throw std::runtime_error("invalid state");
        }
        x = y;
    }
};

// Boolean synchronous lookup adapter. Bit j in the address corresponds
// to the j-th incoming edge. A clamp replaces that node's next state.
struct Boolean {
    std::array<std::array<unsigned,2>,8> inputs{};
    std::array<uint8_t,8> table{};
    std::array<bool,8> x{};
    double output() const { return x.back(); }
    void step(double c, double u) {
        auto next = x;
        for (unsigned i=0; i<8; ++i) {
            auto [a,b] = inputs[i];
            unsigned address = unsigned(x.at(a)) + 2*unsigned(x.at(b));
            next[i] = (table[i] >> address) & 1;
        }
        if (c!=0) next[0] = c>0;
        if (u!=0) next[1] = u>0;
        x = next;
    }
};
}
