#include "uniform_work.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
struct Copy{unsigned bank,first,count;};
struct Literal{unsigned offset;std::array<std::uint8_t,16> value;};
struct Stage{std::vector<Copy> uniforms;std::vector<Literal> literals;unsigned uniformBytes=0;};
struct Bytes{const void* data;std::size_t size;};
int main(){
    using namespace m2v116;
    std::mt19937 rng(116);
    for(unsigned t=0;t<50000;++t){
        const std::size_t n=16*(1+rng()%256);
        std::vector<std::uint8_t> a(n),b(n),shadow(n),dst(n);
        for(auto& x:a)x=static_cast<std::uint8_t>(rng());
        b=a;for(unsigned i=0;i<t%32;++i)b[rng()%n]^=1;
        shadow=dst=a;
        std::size_t expected=0;
        for(std::size_t i=0;i<n;i+=16)if(std::memcmp(a.data()+i,b.data()+i,16))expected+=16;
        assert(upload(dst.data(),shadow.data(),b.data(),n)==expected);
        assert(dst==b && shadow==b);
        dst=a;assert(upload(dst.data(),dst.data(),b.data(),n)==expected && dst==b);
        assert(!canDelta(false,true,n,n) && !canDelta(true,false,n,n) && !canDelta(true,true,n-1,n));
        assert(canDelta(true,true,n,n));
    }
    for(unsigned t=0;t<50000;++t){
        Stage st;
        std::array<std::vector<std::uint8_t>,3> data;
        std::array<Bytes,3> banks;
        for(unsigned b=0;b<3;++b){
            data[b].resize((rng()%32)*(b==2?4:16));
            for(auto& x:data[b])x=static_cast<std::uint8_t>(rng());
            banks[b]={data[b].data(),data[b].size()};
        }
        std::vector<std::uint8_t> packed;
        for(unsigned i=0,n=1+rng()%8;i<n;++i){
            Copy c{static_cast<unsigned>(rng()%3),static_cast<unsigned>(rng()%40),static_cast<unsigned>(1+rng()%16)};
            st.uniforms.push_back(c);
            for(unsigned j=0;j<c.count;++j){
                std::array<std::uint8_t,16> out{};
                const auto stride=c.bank==2?4u:16u,reg=c.first+j;
                if(reg<data[c.bank].size()/stride){
                    if(c.bank==2){std::uint32_t val;std::memcpy(&val,data[c.bank].data()+reg*4,4);val=val!=0;std::memcpy(out.data(),&val,4);}
                    else std::memcpy(out.data(),data[c.bank].data()+reg*16,16);
                }
                packed.insert(packed.end(),out.begin(),out.end());
            }
        }
        st.uniformBytes=static_cast<unsigned>(packed.size());
        for(unsigned o=0;o<st.uniformBytes;o+=16)if(rng()%5==0 || (o==0 && st.literals.empty())){
            Literal l{o,{}};
            for(auto& x:l.value)x=static_cast<std::uint8_t>(rng());
            st.literals.push_back(l);
            std::memcpy(packed.data()+o,l.value.data(),16);
            if(t%13==0){l.value[0]^=1;st.literals.push_back(l);std::memcpy(packed.data()+o,l.value.data(),16);}
        }
        assert(literalMatch(st,banks,packed.data(),2)==Match::equal);
        auto changed=packed;changed[rng()%changed.size()]^=1;
        assert(literalMatch(st,banks,changed.data(),2)==Match::different);
        auto malformed=st;malformed.literals[0].offset=1;
        assert(literalMatch(malformed,banks,packed.data(),2)==Match::unavailable);
    }
    std::puts("V116: 50000 exact delta and 50000 literal overlay regression cases");
}
