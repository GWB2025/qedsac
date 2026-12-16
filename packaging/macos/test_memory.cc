#include <cassert>
#include <iostream>
#include "attributes.h"
#include "tank.h"

int main() {
    static_assert(MAX_HIWORD == 131071 && MAX_LOWORD == 262143);
    static_assert(MAX_LONGWORD == 34359738367ULL);
    assert(sign_extend(SIGN_BIT) == -65536);
    assert(sign_extend(MAX_HIWORD) == -1);
    assert(sign_extend(MAX_LOWORD, MAX_HIWORD) == -1);
    assert(long_word(MAX_LOWORD, MAX_HIWORD) == MAX_LONGWORD);
    for (unsigned a = 0; a != NUM_LONG_TANKS * LONG_TANK_WORDS; ++a)
        assert(tank_num(a) * LONG_TANK_WORDS + (a & OFFSET_MASK) == a);
    Tank words(LONG_TANK_WORDS);
    for (unsigned i = 0; i < LONG_TANK_WORDS; ++i) store_word_at(&words, i, i + 1);
    for (unsigned i = 0; i < LONG_TANK_WORDS; ++i) assert(word_at(&words, i) == i + 1);
    words.clear();
    for (auto word : words) assert(word == 0);
    std::cout << "17/35-bit words, sign extension, all 1,024 storage locations, tank read/write and clear passed.\n";
}
