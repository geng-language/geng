#include <stdio.h>
#include "t.h"
int main(void) {
    printf("init %d\n", (int) t_init());
    int32_t out = 0;
    for (int32_t i = -2; i < 6; i++) {
        geng_status s = t_pick(i, &out);
        printf("pick(%d) -> status %d value %d\n", i, (int) s, out);
    }
    geng_status s = t_pick(2000000000, &out);
    printf("pick(4e8) -> status %d value %d\n", (int) s, out);
    return 0;
}
