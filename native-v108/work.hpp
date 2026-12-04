#pragma once
#include <cstdio>
#include <cstddef>
namespace m2v108 {
// Single cache owner; all calls remain under the owning cache mutex.
// Flush each complete record, so force-stop does not lose libc-buffered data.
class AppendFile {
    std::FILE* file=nullptr;
    bool failed=false;
public:
    AppendFile()=default;
    AppendFile(const AppendFile&)=delete;
    AppendFile& operator=(const AppendFile&)=delete;
    ~AppendFile(){if(file)std::fclose(file);}
    bool append(const char* path,const void* header,std::size_t headerBytes,
                const void* input,std::size_t inputBytes,const void* output,std::size_t outputBytes) {
        if(failed)return false;
        if(!file){file=std::fopen(path,"ab");if(!file)return false;}
        const bool ok=std::fwrite(header,1,headerBytes,file)==headerBytes &&
            (!inputBytes || std::fwrite(input,1,inputBytes,file)==inputBytes) &&
            (!outputBytes || std::fwrite(output,1,outputBytes,file)==outputBytes) &&
            std::fflush(file)==0;
        if(!ok){failed=true;std::fclose(file);file=nullptr;}
        return ok;
    }
};
struct RenderPolicy {bool batch,overwrite;};
inline constexpr RenderPolicy policy(bool reference,bool legacy,bool batch,bool overwrite){
    if(reference)return {false,false};
    if(legacy)return {true,true};
    // Never combine experimental modes unless explicitly using legacy bundle.
    return {batch&&!overwrite,overwrite&&!batch};
}
}
