# CS 1.6 serverio priežiūra kitam AI

Pirmiausia nustatyk, kuriame kataloge dirbi. Jei yra images.tar ir server.tar,
tai paruoštas autonominis paketas. Jei yra seed/ ir offline/, tai Git projektas.
Veikiančio serverio konfigūracija yra server/cstrike/. Prieš keisdamas ją
patikrink, ar vyksta žaidimas. Nestabdyk aktyvios sesijos be suderintos pertraukos.

## 1. Pradinė diagnostika

Naudok x86-64 Linux su 32 bitų programų palaikymu, Bash, GNU tar, coreutils,
Docker Engine ir Compose v2 su --wait. Projektui reikia Python 3, Git, curl,
Node.js sąsajos testui. Patikrink dabartinį Docker kontekstą ir laisvą vietą.

```bash
uname -m
df -h .
docker context show
docker info
docker compose version
docker compose --profile fastdl config -q
docker compose --profile fastdl ps
```

Jei Docker nepasiekiamas, patikrink tarnybą ir vartotojo teises. Nekeisk
docker.sock į visiems rašomą failą. Vienu metu naudok tik vieną panelę.
Panelė per host tinklą valdo HLDS procesą ir jo konsolę. UDP 27015 skirtas
žaidimui, TCP 8765 privačiai panelei, 8085 svetainei, 8080 FastDL.

## 2. Paleidimas iš autonominio paketo

Išskleisk archyvą į atskirą katalogą. Jo šaknyje paleisk `./start.sh`.
Skriptas tikrina SHA-256, įkelia vietinius atvaizdus, pirmą kartą išskleidžia
serverį ir paleidžia paslaugas be atsisiuntimų. Esamas server/ išsaugomas.
Jei žaidimą nori paleisti rankiniu būdu, rinkis `./start.sh --no-game`.
Privačią nuorodą rodyk tik administratoriui. Toliau eik į 4 skyrių.

## 3. Paleidimas iš naujos Git kopijos

```bash
git status -sb
./offline/setup.sh
python3 -m unittest
node test_ui.cjs
./docker-build.sh --check
./docker-build.sh
export CS_UID=$(id -u) CS_GID=$(id -g)
docker compose --profile fastdl up -d --no-build --wait
docker compose exec -T panel ./cs start de_dust2
```

setup.sh naudok tik tuščiam diegimui. Jis iš seed/ sukuria rašomas server/
ir downloads/maps/ kopijas, sugeneruoja ReUnion druską. Esamame projekte šį
žingsnį praleisk. Jei trūksta bazinių atvaizdų, statybai reikės interneto.
Klientas neprivalomas. Jei savininkas jo pageidauja vietiniame pakete,
prieš statybą įdėk jo ZIP į downloads/CS16-PBU.zip. Be ZIP atsisiuntimo
skiltis paslėpta. Prisijungimo nuoroda rodoma vietiniuose panelės žurnaluose.

Norėdamas sukurti perkeliamą paketą, po kodo commit paleisk
`./offline/snapshot.sh`, tada `./offline/package.sh --check`. Kai ši main
versija jau įkelta į origin/main, vykdyk `./offline/package.sh`.
Rezultatas yra dist/CS16-Server-Offline.tar.gz. Po naujo commit arba
serverio turinio pakeitimo iš naujo sukurk momentinę kopiją.

## 4. Patikra ir gedimų paieška

```bash
docker compose --profile fastdl ps
docker compose exec -T panel ./cs check
docker compose exec -T panel ./cs cmd "status"
docker compose exec -T panel ./cs cmd "meta list"
docker compose exec -T panel ./cs cmd "amxx plugins"
docker compose exec -T panel ./cs cmd "yb list"
./check-public.sh
curl -fsSI http://127.0.0.1:8080/cstrike/maps/fy_pool_day.bsp
```

Komandų atsakymus skaityk privačioje panelėje. Panelės sveikatos patikra
tikrina HTTP. Žaidimą patvirtink per status, aktyvius įskiepius ir prisijungimą
su `connect 127.0.0.1:27015`. Jei nepavyksta, patikrink server/cstrike/logs/,
addons/amxmodx/logs/ ir katalogų savininkus. Jei svetainės būsena pasenusi,
patikrink public-state/status.json laiką ir skaitymo teises. FastDL LAN tinklui
nustatyk FASTDL_BIND ir sv_downloadurl pagal README.md. Panelės neviešink.

## 5. Pakeitimai ir atkūrimas

Prieš atnaujinimą paleisk `docker compose exec -T panel ./cs backup`.
Tai tik konfigūracijos kopija. Suderinęs pertrauką, sustabdyk žaidimą su
`docker compose exec -T panel ./cs stop`, tada paslaugas su
`docker compose --profile fastdl down`. Atskirai išsaugok server/ ir backups/.
Atkurdamas naudok ankstesnį paketą ir jo duomenų kopiją atskirame kataloge.

Python ir UI keitimams perkurk panel, svetainės ar ZIP keitimams public,
žemėlapiams ir garsams fastdl. AMXX šaltinius reikia sukompiliuoti pagal
docs/ARCHITECTURE.md ir įdiegti į veikiančio serverio katalogą. Naujiems
diegimams skirti pakeitimai turi atsirasti ir seed/ kopijoje. Niekada
neperrašyk jos visais gyvo serverio duomenimis.

Viešai siųsk tik main. Nekelk kliento ZIP, refs/offline/*, *.bundle,
dist/, .env, panelės rakto, vartotojų duomenų, žurnalų ar atsarginių kopijų.
Nenaudok git push --mirror. Prieš siųsdamas peržiūrėk git diff --cached --stat.

## 6. Jei nepavyksta gauti bazinių atvaizdų

Kūrimo kompiuteryje paleisk `./offline/check-docker.sh`. Jis patikrina
vietinius atvaizdus ir atsisiunčia trūkstamus. Jei „docker pull“ rodo
„no such host“, palygink `resolvectl query registry-1.docker.io` ir
`getent ahosts registry-1.docker.io`. Jei nepavyksta abu, tikrink aktyvaus
ryšio DNS su `resolvectl status`. Jei kompiuteris vardą randa, o Docker
nepavyksta, patikrink `docker context show` ir Docker tarnybos žurnalą.
Nekeisk viso kompiuterio DNS ir neperkrauk veikiančių konteinerių aklai.
Pirmą kartą kuriant panelę reikia ir Debian paketų šaltinių. Paruošto
autonominio archyvo paleidimui šie atsisiuntimai nereikalingi.
