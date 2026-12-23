/* miner HEADERHEX BITS -> nonce hash tries.  Bitcoin's own rule: SHA256(SHA256(header || nonce)) must fall below a target. */
#include <immintrin.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define T 4
static const uint32_t K[64]={0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
static const uint32_t IV[8]={0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
static inline void block(uint32_t s[8],const uint8_t*p){
  const __m128i M=_mm_set_epi64x(0x0c0d0e0f08090a0bULL,0x0405060700010203ULL);
  __m128i t=_mm_shuffle_epi32(_mm_loadu_si128((void*)s),0xB1),b=_mm_shuffle_epi32(_mm_loadu_si128((void*)(s+4)),0x1B),a=_mm_alignr_epi8(t,b,8);b=_mm_blend_epi16(b,t,0xF0);
  __m128i a0=a,b0=b,w[4];for(int i=0;i<4;i++)w[i]=_mm_shuffle_epi8(_mm_loadu_si128((void*)(p+16*i)),M);
  for(int i=0;i<16;i++){__m128i x=w[i&3];
    if(i>3){x=_mm_sha256msg1_epu32(w[i&3],w[(i+1)&3]);x=_mm_add_epi32(x,_mm_alignr_epi8(w[(i+3)&3],w[(i+2)&3],4));x=_mm_sha256msg2_epu32(x,w[(i+3)&3]);w[i&3]=x;}
    __m128i m=_mm_add_epi32(x,_mm_loadu_si128((void*)(K+4*i)));b=_mm_sha256rnds2_epu32(b,a,m);a=_mm_sha256rnds2_epu32(a,b,_mm_shuffle_epi32(m,0x0E));}
  a=_mm_add_epi32(a,a0);b=_mm_add_epi32(b,b0);t=_mm_shuffle_epi32(a,0x1B);b=_mm_shuffle_epi32(b,0xB1);a=_mm_blend_epi16(t,b,0xF0);b=_mm_alignr_epi8(b,t,8);
  _mm_storeu_si128((void*)s,a);_mm_storeu_si128((void*)(s+4),b);}
static uint8_t head[256];static int hl,bits;static volatile int done;static uint64_t win,tries[T];static uint8_t wh[32];static pthread_mutex_t mu=PTHREAD_MUTEX_INITIALIZER;
static void*run(void*v){int id=(long)v;uint8_t buf[320];memset(buf,0,320);memcpy(buf,head,hl);int len=hl+8,tot=((len+8)/64+1)*64;buf[len]=0x80;uint64_t bl=len*8;for(int i=0;i<8;i++)buf[tot-1-i]=bl>>(8*i);
  uint32_t mid[8];memcpy(mid,IV,32);int pre=hl/64;for(int i=0;i<pre;i++)block(mid,buf+64*i);
  uint8_t b2[64];memset(b2,0,64);b2[32]=0x80;b2[62]=1;
  for(uint64_t n=id;!done;n+=T){for(int i=0;i<8;i++)buf[hl+i]=n>>(56-8*i);uint32_t s[8];memcpy(s,mid,32);for(int i=pre;i<tot/64;i++)block(s,buf+64*i);
    for(int i=0;i<8;i++){uint32_t x=__builtin_bswap32(s[i]);memcpy(b2+4*i,&x,4);}uint32_t r[8];memcpy(r,IV,32);block(r,b2);tries[id]++;
    if((r[0]>>(32-bits))==0){pthread_mutex_lock(&mu);if(!done){done=1;win=n;for(int i=0;i<8;i++){uint32_t x=__builtin_bswap32(r[i]);memcpy(wh+4*i,&x,4);}}pthread_mutex_unlock(&mu);}}
  return 0;}
int main(int c,char**v){hl=strlen(v[1])/2;bits=atoi(v[2]);for(int i=0;i<hl;i++)sscanf(v[1]+2*i,"%2hhx",head+i);
  pthread_t t[T];for(long i=0;i<T;i++)pthread_create(t+i,0,run,(void*)i);uint64_t s=0;for(int i=0;i<T;i++){pthread_join(t[i],0);s+=tries[i];}
  printf("%llu ",(unsigned long long)win);for(int i=0;i<32;i++)printf("%02x",wh[i]);printf(" %llu\n",(unsigned long long)s);}
