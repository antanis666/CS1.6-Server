# CS 1.6 be interneto

AI administratoriui skirtas AGENTS.md yra paketo šaknyje.

Paketui reikia x86-64 „Linux“ su 32 bitų programų palaikymu, veikiančio
„Docker Engine“, „Compose v2“ su --wait, Bash, GNU tar ir coreutils.
Diegimo komandas vykdyk savo paskyra. Išjunk kitą vietinę panelę ir serverį.

```bash
tar -xzf CS16-Server-Offline.tar.gz
cd CS16-Server-Offline
./start.sh
```

Pirmą kartą išskleidžiamas serveris ir sugeneruojama nauja „ReUnion“ druska.
Scenarijus įkelia vietinius atvaizdus, paleidžia tris paslaugas ir žaidimą.
Saugok terminale rodomą panelės nuorodą. Prisijunk žaidime su
`connect 127.0.0.1:27015`. LAN naudok serverio IP. Svetainė su klientu
pasiekiama http://127.0.0.1:8085/ . Patikra su curl ir Python 3 yra
`./check-public.sh`. LAN atsisiuntimams į .env įrašyk PUBLIC_BIND ir
FASTDL_BIND su serverio LAN IP, iš naujo paleisk paslaugas ir pakeisk
sv_downloadurl į http://LAN_IP:8080/cstrike/ aktyviame server/cstrike/server.cfg.

Stabdyk su `docker compose --profile fastdl down`. Pakartotinai paleisk
`./start.sh`. Jei reikia tik paslaugų, rinkis `./start.sh --no-game`.
Esamas server/ neperrašomas. Jame išlieka nustatymai ir nauja statistika.
Prieš atnaujindamas išsaugok visą sustabdytą server/ ir backups/.
Naują paketą išskleisk atskirame kataloge. Nepaleisk dviejų kopijų vienu metu.

Pradinė kopija skirta LAN. Žurnalai, ankstesnė statistika, administratorių
paskyros, SQL nustatymai, blokavimai ir serverio slaptažodžiai neperkeliami.
Jei yra, kliento ZIP kopijuojamas nepakeistas. Laikyk paketą privačiai.
