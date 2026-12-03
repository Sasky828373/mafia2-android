#pragma once
#include <cerrno>
#include <cstddef>
#include <string>
namespace m2v103 {
inline std::string normalize(const std::string& path) {
    std::string r=path.substr(0,2);
    const auto base=r.size();
    r.reserve(path.size());
    for(std::size_t i=2;i<=path.size();) {
        auto j=path.find_first_of("\\/",i);
        if(j==std::string::npos)j=path.size();
        const auto n=j-i;
        if(n==2 && path[i]=='.' && path[i+1]=='.') {
            if(r.size()>base)r.resize(r.find_last_of('\\'));
        } else if(n && !(n==1 && path[i]=='.')) {
            r.push_back('\\');r.append(path,i,n);
        }
        i=j+1;
    }
    if(r.size()==base)r.push_back('\\');
    return r;
}
template<class T> struct ReadResult {T bytes;int error;};
template<class Read,class Clock,class Report>
inline auto readMeasured(bool enabled,Read read,Clock clock,Report report) {
    using T=decltype(read());
    if(!enabled){const T r=read();return ReadResult<T>{r,r<0?errno:0};}
    const auto start=clock();
    const T r=read();const int error=r<0?errno:0;
    report(r,clock()-start);
    return ReadResult<T>{r,error};
}
}
