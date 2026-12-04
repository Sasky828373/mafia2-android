#include "uniform_plan.hpp"
#include <cassert>
#include <cstdio>
#include <random>
struct Bytes {const void* data;std::size_t size;};
struct Uniform {unsigned bank,first,count;};
struct Literal {unsigned offset;std::array<std::uint8_t,16> value;};
struct Stage {unsigned uniformBytes=0;std::vector<Uniform> uniforms;std::vector<Literal> literals;};
int main(){
    std::mt19937 rng(131);
    std::array<std::array<std::uint8_t,1024>,3> regs{};
    unsigned tested=0;
    for(unsigned n=0;n<50000;++n){
        Stage stage;
        for(auto& bank:regs)for(auto& x:bank)x=static_cast<std::uint8_t>(rng());
        for(unsigned j=0,groups=1+rng()%12;j<groups;++j){
            Uniform u{unsigned(rng()%3),unsigned(rng()%80),1u+unsigned(rng()%12)};
            stage.uniforms.push_back(u);stage.uniformBytes+=u.count*16;
        }
        // Unsorted literals and overlapping duplicate offsets are intentional.
        for(unsigned j=0,num=1+rng()%20;j<num;++j){
            Literal l{16u*unsigned(rng()%(stage.uniformBytes/16)),{}};
            for(auto& x:l.value)x=static_cast<std::uint8_t>(rng());
            stage.literals.push_back(l);
        }
        std::array<Bytes,3> banks;
        for(unsigned j=0;j<3;++j)banks[j]={(rng()%8)?regs[j].data():nullptr,rng()%1025};
        std::vector<std::uint8_t> expected(stage.uniformBytes,0),actual(stage.uniformBytes,0xff);
        unsigned pos=0;
        // The original pack operation, independent of the plan.
        for(auto u:stage.uniforms){
            auto b=banks[u.bank];
            const auto stride=u.bank==2?4u:16u;
            for(unsigned j=0;j<u.count;++j){
                if(b.data && u.first+j<b.size/stride){
                    const auto* in=static_cast<const std::uint8_t*>(b.data)+(u.first+j)*stride;
                    if(u.bank==2){std::uint32_t v;std::memcpy(&v,in,4);v=v!=0;std::memcpy(expected.data()+pos, &v,4);}
                    else std::memcpy(expected.data()+pos,in,16);
                }
                pos+=16;
            }
        }
        for(const auto& l:stage.literals)std::memcpy(expected.data()+l.offset,l.value.data(),16);
        auto p=m2v131::build(stage,2);
        assert(p.bytes==stage.uniformBytes);
        m2v131::execute<false>(p,banks,2,actual.data(),nullptr);
        assert(actual==expected);
        assert(m2v131::execute<true>(p,banks,2,nullptr,actual.data()));
        actual[rng()%actual.size()]^=1;
        assert(!m2v131::execute<true>(p,banks,2,nullptr,actual.data()));
        ++tested;
    }
    Stage bad{16,{{0,0,1}},{{1,{}}}};
    assert(!m2v131::build(bad,2).bytes);
    bad.literals[0].offset=16;assert(!m2v131::build(bad,2).bytes);
    // No-literal boolean plans also avoid packing a scratch buffer just to compare.
    Stage boolean{32,{{2,0,2}},{}};
    std::uint32_t data[2]={0,19};std::array<Bytes,3> b{{{nullptr,0},{nullptr,0},{data,sizeof(data)}}};
    std::array<std::uint32_t,8> result{};
    auto p=m2v131::build(boolean,2);
    assert(p.bytes==32);
    m2v131::execute<false>(p,b,2,reinterpret_cast<std::uint8_t*>(result.data()),nullptr);
    assert(result[0]==0&&result[4]==1);
    assert(m2v131::execute<true>(p,b,2,nullptr,reinterpret_cast<std::uint8_t*>(result.data())));
    std::printf("V131: %u exact randomized pack/compare tests, duplicate literals, missing banks and boolean normalization passed\n",tested);
}
