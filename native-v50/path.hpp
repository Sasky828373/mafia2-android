#pragma once
#include <string>
#include <cstddef>
#include <utility>
namespace m2v50 {
inline std::string normalize(const std::string& path) {
    std::string result=path.substr(0,2);
    const auto root=result.size();
    result.reserve(path.size()+1);
    for(std::size_t i=2;i<path.size();) {
        auto j=path.find_first_of("\\/",i);
        if(j==std::string::npos)j=path.size();
        const auto n=j-i;
        if(n==2 && path[i]=='.' && path[i+1]=='.') {
            if(result.size()>root)result.resize(result.find_last_of('\\'));
        } else if(n && !(n==1 && path[i]=='.')) {
            result.push_back('\\');
            result.append(path,i,n);
        }
        i=j+1;
    }
    if(result.size()==root)result.push_back('\\');
    return result;
}
template<class Exists,class Match>
std::string resolve(std::string host,const std::string& rest,Exists exists,Match match) {
    std::string exact=host;
    exact.reserve(host.size()+rest.size()+1);
    std::size_t count=0;
    for(std::size_t i=0;i<rest.size();) {
        if(rest[i]=='\\'){++i;continue;}
        auto j=rest.find('\\',i);
        if(j==std::string::npos)j=rest.size();
        exact.push_back('/');exact.append(rest,i,j-i);
        ++count;i=j;
    }
    if(!count)return host;
    if(count>1 && exists(exact))return exact;
    // Missing files, case differences and other failures retain the original
    // component-by-component resolver. Never persist filesystem results.
    for(std::size_t i=0;i<rest.size();) {
        if(rest[i]=='\\'){++i;continue;}
        auto j=rest.find('\\',i);
        if(j==std::string::npos)j=rest.size();
        auto component=match(host,rest.substr(i,j-i));
        host.push_back('/');host+=component;
        i=j;
    }
    return host;
}
}
