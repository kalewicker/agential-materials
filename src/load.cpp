#include <array>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string_view>

namespace {
using Value = std::int64_t;
using Vector = std::array<Value,8>;
constexpr Value unit = Value{1} << 48;
constexpr unsigned size = 16;

Value exact(Value x, Value divisor) {
    if (x%divisor) throw std::runtime_error("inexact score");
    return x/divisor;
}

Value dot(const Vector& memory, const Vector& x) {
    Value sum=0;
    for (int j=0;j<8;++j) sum += memory[j]*x[j];
    return exact(sum,8);
}

Vector cue(unsigned i) {
    Vector x{};
    for (unsigned j=0;j<8;++j) {
        unsigned bits = i & j;
        int sign = i>=8 && j<3 ? -1 : 1;
        while (bits) {
            sign *= bits&1 ? -1 : 1;
            bits >>= 1;
        }
        x[j] = sign;
    }
    return x;
}

struct Memory {
    Vector activation{}, weight{};
    Value probe(const Vector& x) const {
        Value output = dot(weight,x);
        if (output!=dot(activation,x)) throw std::runtime_error("implementation drift");
        return output;
    }
    void learn(const Vector& x, int sign, unsigned rule) {
        const Value feedback = exact(rule*dot(activation,x),2);
        const Value residual = sign*unit-exact(rule*dot(weight,x),2);
        Vector next{};
        for (int i=0;i<8;++i) {
            next[i] = activation[i]+x[i]*(sign*unit-feedback);
            weight[i] += residual*x[i];
            // Before the next dot product this bounds the sum by 256 units.
            if (next[i]!=weight[i] || next[i] < -32*unit || next[i] > 32*unit)
                throw std::runtime_error("state mismatch or bound");
        }
        activation = next;
    }
};

struct Stream {
    unsigned order, rule;
    std::array<Vector,size> input{};
    Stream(unsigned o,unsigned r):order(o),rule(r) {
        for (unsigned i=0;i<size;++i) input[i]=cue(o ? i/2+8*(i%2) : i);
    }

    // Prefixes are identical until the first differing outcome. Score each
    // once and fork by value. Work accounting charges full replays.
    void visit(const Memory& parent, unsigned t, unsigned prefix) const {
        for (unsigned bit=0;bit<2;++bit) {
            Memory child = parent;
            unsigned code = prefix | (bit<<t);
            Value prior = parent.probe(input[t]);
            child.learn(input[t],bit ? 1 : -1,rule);
            std::cout << order << ' ' << rule << ' ' << t+1 << ' ' << code << ' ' << prior;
            for (unsigned i=0;i<=t;++i) std::cout << ' ' << child.probe(input[i]);
            if ((t+1)%4==0) {
                Memory reset{};
                for (unsigned i=0;i<=t;++i)
                    if (reset.probe(input[i])!=0) throw std::runtime_error("reset");
            }
            std::cout << '\n';
            if (t+1<size) visit(child,t+1,code);
        }
    }
};

void fixture() {
    Memory m;
    for (unsigned i=0;i<8;++i) m.learn(cue(i),-1,2);
    for (unsigned i=0;i<8;++i)
        if (m.probe(cue(i))!=-unit) throw std::runtime_error("orthogonal recall");
    Memory n;
    n.learn(cue(0),1,2);
    if (n.probe(cue(8))!=unit/4 || n.probe(cue(4))!=0)
        throw std::runtime_error("cross projection");
    n.learn(cue(8),-1,2);
    if (n.probe(cue(8))!=-unit || n.probe(cue(0))!=11*unit/16)
        throw std::runtime_error("interference");
}
}

int main(int argc,char** argv) {
    std::string_view mode = argc==2 ? argv[1] : "";
    fixture();
    if (mode=="fixture") return 0;
    if (mode!="panel") return 2;
    for (unsigned order=0;order<2;++order)
        for (unsigned rule=0;rule<3;++rule) Stream(order,rule).visit({},0,0);
    return std::cout.flush() ? 0 : 1;
}
