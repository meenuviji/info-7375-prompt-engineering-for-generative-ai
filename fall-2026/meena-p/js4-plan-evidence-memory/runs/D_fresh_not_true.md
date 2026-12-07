# Fresh is not true: postings v1 recorded as listed that day 2 shows unlisted

Run 20261207T004201Z. v1 = Nov 10 JS2 capture seeded into JS4; day 2 = live listing fetched 2026-12-07T00:42:01.091826+00:00 (Date header Mon, 07 Dec 2026 00:42:01 GMT).

88 ids were listed in v1 and are unlisted on day 2: 6185452, 6522865, 6759702, 6761448, 7172466, 7439152, 7439573, 7496237, 7536154, 7560815, 7582679, 7584250, 7645709, 7658810, 7683226, 7785319, 7868711, 7939294, 7976683, 7982644, 7984983, 7989348, 7996907, 8002771, 8024670, 8030598, 8047666, 8048106, 8052118, 8080601, 8092004, 8094179, 8096323, 8096400, 8113116, 8126000, 8127916, 8128764, 8129799, 8136510, 8138482, 8148092, 8163359, 8167729, 8170070, 8171303, 8175708, 8180459, 8188800, 8196977, 8204629, 8222279, 8226275, 8226522, 8230270, 8231877, 8233540, 8236080, 8237240, 8238472, 8238655, 8239749, 8242859, 8244033, 8247250, 8257217, 8257306, 8257324, 8263060, 8281450, 8282552, 8284998, 8289964, 8300636, 8301039, 8301113, 8303622, 8310668, 8311586, 8324702, 8326311, 8330644, 8334003, 8334273, 8335262, 8347905, 8355189, 8358479.

## Sampled ids (O32, R9), side by side

| id | role | listing day 1 | listing day 2 | url_status | final URL | final status | redirect chain | derived status |
|---|---|---|---|---|---|---|---|---|
| 6185452 | gone | listed | unlisted | closed (status 404) | https://careers.datadoghq.com/detail/6185452/?gh_jid=6185452 | 404 | https://careers.datadoghq.com/detail/6185452/?gh_jid=6185452 (404) | gone |
| 6522865 | gone | listed | unlisted | closed (status 404) | https://careers.datadoghq.com/detail/6522865/?gh_jid=6522865 | 404 | https://careers.datadoghq.com/detail/6522865/?gh_jid=6522865 (404) | gone |
| 6759702 | gone | listed | unlisted | closed (status 404) | https://careers.datadoghq.com/detail/6759702/?gh_jid=6759702 | 404 | https://careers.datadoghq.com/detail/6759702/?gh_jid=6759702 (404) | gone |
| 6761448 | gone | listed | unlisted | closed (status 404) | https://careers.datadoghq.com/detail/6761448/?gh_jid=6761448 | 404 | https://careers.datadoghq.com/detail/6761448/?gh_jid=6761448 (404) | gone |
| 7172466 | gone | listed | unlisted | closed (status 404) | https://careers.datadoghq.com/detail/7172466/?gh_jid=7172466 | 404 | https://careers.datadoghq.com/detail/7172466/?gh_jid=7172466 (404) | gone |
| 7439152 | gone | listed | unlisted | closed (status 404) | https://careers.datadoghq.com/detail/7439152/?gh_jid=7439152 | 404 | https://careers.datadoghq.com/detail/7439152/?gh_jid=7439152 (404) | gone |
| 1497543 | control | listed | listed | open | https://careers.datadoghq.com/detail/1497543/?gh_jid=1497543 | 200 | https://careers.datadoghq.com/detail/1497543/?gh_jid=1497543 (200) | live |
| 1694375 | control | listed | listed | open | https://careers.datadoghq.com/detail/1694375/?gh_jid=1694375 | 200 | https://careers.datadoghq.com/detail/1694375/?gh_jid=1694375 (200) | live |
| 3851927 | control | listed | listed | open | https://careers.datadoghq.com/detail/3851927/?gh_jid=3851927 | 200 | https://careers.datadoghq.com/detail/3851927/?gh_jid=3851927 (200) | live |

## Disputed ids

- none: no sampled id was unlisted with its URL open, or listed with its URL closed.

Sampled ids whose URL was not checked: none. For those, unlisted means gone by listing only; the page itself was not seen.
