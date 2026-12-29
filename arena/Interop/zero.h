#ifndef ZERO_BRIDGE_H
#define ZERO_BRIDGE_H
#include <stdint.h>
typedef struct ZeroModel ZeroModel;
typedef struct ZeroSearch ZeroSearch;
// Every char * that is returned is owned UTF-8 JSON. Release it once with
// zero_free. Moves are the digits 0 to 6, one for each column played.
void zero_free(char *text);
char *zero_board(const char *moves);
// NULL if the text is not a model. A model may be shared between threads and
// must outlive no search: a search keeps its own copy.
ZeroModel *zero_model(const char *text);
void zero_model_drop(ZeroModel *model);
char *zero_terms(const ZeroModel *model);
char *zero_direct(const ZeroModel *model, const char *moves);
// Frozen Zero III role 0 Direct, 1 Guided, 2 Champion. Reports root decisions.
char *zero_iii_play(uint32_t role, const char *moves, uint32_t simulations);
// Without the terms in the list, for example "3,17". "" removes none.
char *zero_explain(const ZeroModel *model, const char *without, const char *moves);
// The same position computed by a Knotrail session, and compared bit for bit.
char *zero_knotrail(const ZeroModel *model, const char *without, const char *moves);
// The exact value of every move, or null where the solver gives up.
char *zero_truth(const char *moves, uint64_t limit);
// model NULL: conventional search with random playouts. One thread at a time
// may use a search.
ZeroSearch *zero_search(const ZeroModel *model, const char *without, const char *moves, uint64_t seed);
void zero_search_drop(ZeroSearch *search);
// Do more simulations and describe the search, with so many branches.
char *zero_search_step(ZeroSearch *search, uint32_t simulations, uint32_t branches);
#endif
