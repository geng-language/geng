/* §FD2: fdlibm 5.3 itself, built from ./fdlibm by runtimes.sh. `fdlibm.h`
   does not recognise x86-64 as little-endian, so the build says so. */
#include <stdio.h>
#include <string.h>
#include <stdint.h>
double __ieee754_pow(double,double), __ieee754_log(double), __ieee754_log10(double),
  __ieee754_atan2(double,double), __ieee754_asin(double), __ieee754_acos(double),
  fd_sin(double), fd_cos(double), fd_tan(double), fd_atan(double);
static double d(uint64_t u){double x;memcpy(&x,&u,8);return x;}
static uint64_t u(double x){uint64_t v;memcpy(&v,&x,8);return v;}
int main(int c,char**v){
  char *fn=v[1]; unsigned long long a,b;
  if(!strcmp(fn,"pow")||!strcmp(fn,"atan2")){
    while(scanf("%llx %llx",&a,&b)==2){double r= fn[0]=='p'?__ieee754_pow(d(a),d(b)):__ieee754_atan2(d(a),d(b)); printf("%016llx\n",(unsigned long long)u(r));}
  } else while(scanf("%llx",&a)==1){double x=d(a),r;
    if(!strcmp(fn,"sin"))r=fd_sin(x);else if(!strcmp(fn,"cos"))r=fd_cos(x);else if(!strcmp(fn,"tan"))r=fd_tan(x);
    else if(!strcmp(fn,"atan"))r=fd_atan(x);else if(!strcmp(fn,"asin"))r=__ieee754_asin(x);else if(!strcmp(fn,"acos"))r=__ieee754_acos(x);
    else if(!strcmp(fn,"log"))r=__ieee754_log(x);else r=__ieee754_log10(x);
    printf("%016llx\n",(unsigned long long)u(r));}
}
