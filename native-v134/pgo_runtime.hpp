#pragma once
#include "v134_pgo_id.hpp"
#include <chrono>
#include <cstdio>
#include <thread>
#include <unistd.h>
extern "C" void __llvm_profile_set_filename(const char*);
extern "C" int __llvm_profile_write_file(void);
namespace m2v134 {
inline void startTraining() {
    // Training only. Never started in normal or profile-use builds.
    __llvm_profile_set_filename("mafia2-v134.profraw");
    std::remove("mafia2-pgo-id.txt");
    std::remove("mafia2-pgo-dump.failed");
    std::remove("mafia2-pgo-dump.request");
    std::thread([] {
        for (;;) {
            std::this_thread::sleep_for(std::chrono::seconds(1));
            if (access("mafia2-pgo-dump.request",F_OK)!=0)continue;
            if (std::remove("mafia2-pgo-dump.request")!=0)continue;
            if (__llvm_profile_write_file()==0) {
                if(auto* f=std::fopen("mafia2-pgo-id.tmp","w")) {
                    const bool ok=std::fprintf(f,"%s\n",M2V134_PGO_ID)>0;
                    const int closed=std::fclose(f);
                    if(ok&&!closed&&std::rename("mafia2-pgo-id.tmp","mafia2-pgo-id.txt")==0)
                        return;
                }
            }
            if(auto* f=std::fopen("mafia2-pgo-dump.failed","w"))std::fclose(f);
        }
    }).detach();
}
}
