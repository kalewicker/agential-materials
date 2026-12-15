#pragma once
#include <algorithm>
#include <array>
#include <cstdint>
#include <optional>
#include <stdexcept>
#include <vector>

namespace am {
struct Repair {
    double initial_loss, improvement, excess;
    bool restored(double margin) const {
        return initial_loss > margin && improvement > margin && excess > margin;
    }
};

inline Repair repair(double before, double damaged, double late, double disabled) {
    for (double q : {before, damaged, late, disabled})
        if (!(q >= 0 && q <= 1)) throw std::invalid_argument("invalid score");
    return {before-damaged, late-damaged, late-disabled};
}

struct Sorting {
    unsigned initial, remaining, attempts, swaps;
};

inline Sorting develop(std::vector<int> ranks, unsigned k) {
    const unsigned n = ranks.size();
    if (n<2 || n>50 || k>64) throw std::invalid_argument("invalid sorting budget or length");
    std::vector<bool> seen(n);
    for (int r : ranks) {
        if (r<0 || unsigned(r)>=n || seen[r]) throw std::invalid_argument("invalid permutation");
        seen[r] = true;
    }
    auto inversions = [&]() {
        unsigned count = 0;
        for (unsigned i=0; i<n; ++i)
            for (unsigned j=i+1; j<n; ++j) count += ranks[i]>ranks[j];
        return count;
    };
    Sorting result{inversions(),0,0,0};
    while (result.attempts < k) {
        const auto i = result.attempts++ % (n-1);
        if (ranks[i] > ranks[i+1]) {
            std::swap(ranks[i],ranks[i+1]);
            ++result.swaps;
        }
    }
    result.remaining = inversions();
    return result;
}

// Parent indices refer to a birth-ordered archive, with the founder at 0.
// Multiple founders at entry are genetically identical copies.
struct Birth { unsigned parent; uint64_t genome; };
struct Observation {
    unsigned id;
    bool solved, anchors;
};
enum class Outcome { entry, missing, no_acquisition, retained };
using Followup = std::array<std::optional<Observation>,3>;

inline Outcome classify(const std::vector<Birth>& births, bool entry_pass, const Followup& obs) {
    if (births.empty()) throw std::invalid_argument("missing founder");
    for (unsigned i=1; i<births.size(); ++i)
        if (births[i].parent >= i) throw std::invalid_argument("invalid ancestry");
    for (const auto& x : obs)
        if (x && x->id>=births.size()) throw std::invalid_argument("unknown birth");
    if (entry_pass) return Outcome::entry;
    for (const auto& x : obs) if (!x) return Outcome::missing;
    unsigned previous = 0;
    for (const auto& x : obs) {
        if (!x->solved || !x->anchors || x->id<=previous)
            return Outcome::no_acquisition;
        unsigned ancestor = x->id;
        while (ancestor > previous) ancestor = births[ancestor].parent;
        if (ancestor != previous) return Outcome::no_acquisition;
        previous = x->id;
    }
    return births[obs[0]->id].genome != births[0].genome
        ? Outcome::retained : Outcome::no_acquisition;
}
} // namespace am
