#include <GPU/FLOWDOT.H>

#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
    if (argc != 2 && argc != 8)
        return 2;

    S32 values[7];
    for (int i = 1; i < argc; i++)
        values[i - 1] = (S32)strtol(argv[i], NULL, 10);

    if (argc == 2) {
        printf("%d\n", (int)FlowDot_IsSpark((U8)values[0]));
    } else {
        printf("%d\n", (int)FlowDot_PreviousY(values[0], values[1], values[2], values[3],
                                               values[4], values[5], values[6]));
    }
    return 0;
}
