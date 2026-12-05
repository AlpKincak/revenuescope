# Equal-dollar wrong scopes in the dataset (structural, no model runs)

| task | eligible records | wrong subsets with the exact correct total | smallest example |
|---|---:|---:|---|
| heldout_cobalt_001_t01 | 9 | 10 | D001, D004, D006 |
| heldout_cobalt_001_t02 | 9 | 10 | D001, D002, D006 |
| heldout_cobalt_001_t03 | 9 | 1 | D003, D008 |
| heldout_granite_001_t01 | 8 | 7 | D002, D005, D007 |
| heldout_granite_001_t02 | 8 | 5 | D001, D002 |
| heldout_granite_001_t03 | 8 | 2 | D004, D005, D008 |
| heldout_harbor_001_t01 | 8 | 5 | D001, D003, D007, D008 |
| heldout_harbor_001_t02 | 8 | 4 | D003, D004, D006 |
| heldout_harbor_001_t03 | 8 | 1 | D004, D007 |
| heldout_kestrel_001_t01 | 8 | 1 | D001, D003, D004, D006 |
| heldout_kestrel_001_t02 | 8 | 4 | D001, D002, D005 |
| heldout_kestrel_001_t03 | 8 | 0 | — |
| heldout_lumen_001_t01 | 10 | 1 | D002, D003, D008 |
| heldout_lumen_001_t02 | 10 | 2 | D001, D004 |
| heldout_lumen_001_t03 | 10 | 1 | D008 |
| heldout_marlin_001_t01 | 7 | 1 | D001, D004, D005, D007 |
| heldout_marlin_001_t02 | 7 | 1 | D001, D005, D007 |
| heldout_marlin_001_t03 | 7 | 0 | — |
| heldout_ridgeway_001_t01 | 8 | 3 | D002, D003, D004, D008 |
| heldout_ridgeway_001_t02 | 8 | 3 | D002, D003, D008 |
| heldout_ridgeway_001_t03 | 8 | 0 | — |
| heldout_tidewater_001_t01 | 8 | 3 | D001, D002, D005, D007 |
| heldout_tidewater_001_t02 | 8 | 4 | D001, D003, D006 |
| heldout_tidewater_001_t03 | 8 | 2 | D003, D008 |
| pilot_helix_001_t01 | 7 | 0 | — |
| pilot_helix_001_t02 | 7 | 1 | D002, D003, D005 |
| pilot_helix_001_t03 | 7 | 1 | D003, D007 |
| pilot_orion_001_t01 | 7 | 3 | D001, D004, D006 |
| pilot_orion_001_t02 | 7 | 1 | D001, D003, D005, D007 |
| pilot_orion_001_t03 | 7 | 0 | — |
| pilot_quanta_001_t01 | 9 | 4 | D002, D009 |
| pilot_quanta_001_t02 | 9 | 0 | — |
| pilot_quanta_001_t03 | 9 | 2 | D001, D006 |

pilot: 6/9 tasks have at least one wrong scope whose total equals the correct total.

heldout: 21/24 tasks have at least one wrong scope whose total equals the correct total.
