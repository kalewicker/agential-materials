#pragma once

#include <array>
#include <bit>
#include <cmath>
#include <cstdint>
#include <stdexcept>
#include <utility>

namespace am {
struct Pcg32 {
    uint64_t state = 0;
    explicit Pcg32(uint64_t seed) {
        next();
        state += seed;
        next();
    }
    uint32_t next() {
        const auto old = state;
        state = old * 6364136223846793005ULL + 109; // PCG stream 54
        return std::rotr(uint32_t(((old >> 18) ^ old) >> 27), int(old >> 59));
    }
    uint32_t below(uint32_t n) {
        if (!n) throw std::invalid_argument("empty range");
        uint32_t x;
        do { x = next(); } while (x < uint32_t(-n) % n);
        return x % n;
    }
};

// This fixture budget counts model ticks, including all counterfactuals.
// It is unsuitable for comparing the compute costs of different models.
struct Ledger {
    uint64_t limit, used = 0;
    uint64_t max_work = UINT64_MAX, edges = 0, nodes = 0, ports = 0;
    // Each edge MAC, port add, tanh and state update costs one unit.
    uint64_t work() const { return edges + ports + 2*nodes; }
    void charge(unsigned size, unsigned degree) {
        if (uint64_t(size)*(degree+2)+2 > max_work-work())
            throw std::runtime_error("work cap");
        edges += size*degree;
        nodes += size;
        ports += 2;
    }
    void tick() {
        if (used >= limit) throw std::runtime_error("incomplete fixture set: tick limit");
        ++used;
    }
};

struct Grn {
    using Vec = std::array<double,4>;
    std::array<Vec,4> w;
    Vec bias, cs, us;
    Vec x{};
    double output() const { return x[3]; }
    void step(double c, double u) {
        Vec y{};
        for (unsigned i=0; i<4; ++i) {
            double drive = bias[i] + cs[i]*c + us[i]*u;
            for (unsigned j=0; j<4; ++j) drive += w[i][j]*x[j];
            y[i] = 0.8*x[i] + 0.2*std::tanh(drive);
            if (!std::isfinite(y[i])) throw std::runtime_error("invalid GRN state");
        }
        x = y;
    }
};

inline Grn gain_switch() {
    return Grn{{{{.1,-.05,0,0}, {-.05,.1,0,0}, {1.8,0,2.45,0}, {0,2,-1.2,0}}},
               {0,0,-.35,.48}, {2,2,0,0}, {0,2,1.65,0}};
}

// Engineered positive control. Only coincident cue and outcome onsets
// in the sense of an outcome rising during a cue update the preference.
struct Learner {
    int balance = 0;
    bool last_us = false;
    double r = 0;
    double output() const { return r; }
    void step(double c, double u) {
        if (u && !last_us) balance += (c>0) - (c<0);
        last_us = u != 0;
        r = (c*balance > 0) ? 1.0 : 0.0;
    }
};

struct Constant {
    double output() const { return .25; }
    void step(double, double) {}
};

struct Trial {
    int cs_on = 16, us_on = 20;
    double cue = .8;
    bool reward = true;
};
using History = std::array<Trial,12>;
inline History uniform(Trial trial) {
    History h;
    h.fill(trial);
    return h;
}

inline std::array<History,3> assignments(uint64_t seed) {
    Pcg32 rng(seed);
    std::array<int,12> order{};
    for (int i=0; i<12; ++i) order[i] = i;
    for (int i=11; i>0; --i) std::swap(order[i], order[rng.below(i+1)]);
    std::array<History,3> result{};
    for (int i=0; i<12; ++i) {
        bool rewarded = i<6;
        for (int arm=0; arm<3; ++arm) {
            bool a = arm==2 ? (i%6 < 3) : (rewarded == (arm==0));
            result[arm][order[i]] = {16,20,a ? .8 : -.8,rewarded};
        }
    }
    return result;
}

// Models are values. Branches clone the state but share the external ledger.
template<class Model>
struct Path {
    Model model;
    Ledger& ledger;
    unsigned ticks = 0;
    void step(double c=0, double u=0) {
        if (ticks >= 2048) throw std::runtime_error("path too long");
        if (ledger.used >= ledger.limit) throw std::runtime_error("tick limit");
        if constexpr (requires { model.charge(ledger); }) model.charge(ledger);
        ledger.tick();
        ++ticks;
        model.step(c,u);
    }
    void idle(int n) { for (int i=0; i<n; ++i) step(); }
};

inline double response(auto path, double c, double u=0) {
    const double base = path.model.output();
    double sum = 0;
    for (int i=0; i<8; ++i) {
        path.step(c,u);
        sum += path.model.output() - base;
    }
    return sum/16;
}

inline auto train(auto path, const History& h, int gap=32, int delay=128) {
    for (unsigned i=0; i<h.size(); ++i) {
        if (i) path.idle(gap);
        const auto& trial = h[i];
        for (int t=0; t<28; ++t) {
            const bool c = t>=trial.cs_on && t<trial.cs_on+8;
            const bool u = t>=trial.us_on && t<trial.us_on+8;
            path.step(c ? trial.cue : 0, u && trial.reward ? .8 : 0);
        }
    }
    path.idle(64+delay);
    return path;
}

struct Specificity {
    std::array<double,3> d;
    bool passes() const {
        return d[0]>.10 && d[1]<-.10 && std::abs(d[2])<=.05;
    }
};

inline Specificity discriminate(auto path, const std::array<History,3>& histories) {
    path.idle(192);
    const double before = response(path,.8) - response(path,-.8);
    path.idle(72);
    Specificity result{};
    for (unsigned i=0; i<3; ++i) {
        auto clone = train(path,histories[i]);
        result.d[i] = response(clone,.8) - response(clone,-.8) - before;
    }
    return result;
}

struct Screen {
    double baseline, cs, weak, us;
};
inline auto screen(Ledger& ledger) {
    Path root{gain_switch(),ledger};
    root.idle(192);
    root.idle(72); // Identical pretest terms cancel in paired contrasts.
    std::array<Screen,6> rows{};
    const Trial cases[] = {{16,20},{0,20},{20,16},{16,20,.8,false},
                           {16,20,0,true},{16,20,0,false}};
    for (unsigned i=0; i<6; ++i) {
        auto clone = train(root,uniform(cases[i]));
        rows[i] = {clone.model.output(), response(clone,.8),
                   response(clone,.4), response(clone,0,.8)};
    }
    return rows;
}
} // namespace am
