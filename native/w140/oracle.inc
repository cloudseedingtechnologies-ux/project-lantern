    // This mode has explicitly fetched the FULL packets and is never used for online planning.
    // Reconstruct every prefix, sharing the parent accumulator while preserving r,c order.
    if(trace.mode==Probe::FullOracle && steps==0) {
        std::vector<double> cache(4*6*8192);
        std::vector<uint16_t> partial(8192);
        for(int page=0;page<4;++page)for(int s=0;s<6;++s){
            for(int i=0;i<8192;++i)
                partial[i]=uint16_t((unsigned(codes[8192*page+i])>>(16-kLev[s]))<<(16-kLev[s]));
            auto& m=pages[page];
            decode_progressive_value_page_v65(partial.data(),kLev[s],m.mean,m.top,m.lut,
                m.has_exc,m.exc,m.n_exc,cache.data()+(6*page+s)*8192);
        }
        auto walk=[&](auto&& self,int p,const std::vector<double>& parent,int cost)->void{
            for(int s=0;s<6;++s){
                st[p]=s;
                const int total=cost+four::price(p,s,exact12_flags.data());
                const auto page_dec=std::span<const double>(cache.data()+(6*p+s)*8192,8192);
                auto y_cur=parent;
                /* DOT */
                if(p<3){self(self,p+1,y_cur,total);continue;}
                ++trace.evaluated;
                /* GATE */
                trace.landscape[trace.evaluated-1]=all_certified?total:-1;
                if(all_certified){
                    ++trace.accepted;
                    if(total<trace.best){
                        trace.best=total;
                        std::copy_n(st.begin(),4,trace.winner.begin());
                    }
                }
            }
        };
        walk(walk,0,hot_out,0);
        if(trace.evaluated!=1296 || !trace.accepted)return {};
    }
