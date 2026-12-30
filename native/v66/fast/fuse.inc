// Q48 weights w split as w0 + 2^16 w1 + 2^32 w2. The largest limb is
// at most 65536. 128*255*65536 < 2^31 even for an unnormalized page.
void fuse(Page &p,Head*heads,int page,unsigned nh){
 using Y=__m256i;
 Y acc[3][3][8]{},sum[8]{};
 const Y f=_mm256_set1_epi8(15);
 Y v[2];
 for(int i=0;i<128;i++){
  Y a=_mm256_loadu_si256((const Y*)(p.b+i*32));
  Y hi=_mm256_and_si256(_mm256_srli_epi16(a,4),f),lo=_mm256_and_si256(a,f);
  if(p.seen==2){
   Y b=_mm256_loadu_si256((const Y*)(p.b+4096+i*32));
   hi=_mm256_or_si256(_mm256_slli_epi16(hi,4),_mm256_and_si256(_mm256_srli_epi16(b,4),f));
   lo=_mm256_or_si256(_mm256_slli_epi16(lo,4),_mm256_and_si256(b,f));
  }
  Y u0=_mm256_unpacklo_epi8(hi,lo),u1=_mm256_unpackhi_epi8(hi,lo);
  v[0]=_mm256_permute2x128_si256(u0,u1,0x20);v[1]=_mm256_permute2x128_si256(u0,u1,0x31);
  Y x[8];
  for(int j=0;j<2;j++){
    __m128i L=_mm256_castsi256_si128(v[j]),H=_mm256_extracti128_si256(v[j],1);
    x[j*4]=_mm256_cvtepu8_epi32(L);x[j*4+1]=_mm256_cvtepu8_epi32(_mm_srli_si128(L,8));
    x[j*4+2]=_mm256_cvtepu8_epi32(H);x[j*4+3]=_mm256_cvtepu8_epi32(_mm_srli_si128(H,8));
  }
  for(int j=0;j<8;j++)sum[j]=_mm256_add_epi32(sum[j],x[j]);
  for(unsigned h=0;h<nh;h++){
   auto w=heads[h].w[page*128+i];
   for(int k=0;k<3;k++){
    Y limb=_mm256_set1_epi32(k==2?(w>>32):((w>>(16*k))&65535));
    for(int j=0;j<8;j++)acc[h][k][j]=_mm256_add_epi32(acc[h][k][j],_mm256_mullo_epi32(x[j],limb));
   }
  }
 }
 N row[64],data[3][64];memcpy(row,sum,sizeof(row));
 for(unsigned h=0;h<nh;h++){
  I mass=heads[h].sums[page];memcpy(data,acc[h],sizeof(data));
  for(int j=0;j<64;j++){
   I dot=data[0][j]+(I(data[1][j])<<16)+(I(data[2][j])<<32);
   heads[h].v[j]+=mass*p.mean[j]+(128*dot-mass*row[j])*p.span[j]*(p.seen==1?16:1);
  }
 }
}
