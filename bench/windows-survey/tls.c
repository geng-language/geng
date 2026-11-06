/* Thread-locals (§WN4): clang makes them native TLS, gcc emulated (__emutls). */
static __thread int depth;
int bump(void){ return ++depth; }
