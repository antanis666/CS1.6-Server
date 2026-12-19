# CS 1.6 serverio priežiūra kitam AI

Pirmiausia nustatyk, kuriame kataloge dirbi. Jei yra images.tar ir server.tar,
tai paruoštas autonominis paketas. Jei yra seed/ ir offline/, tai Git projektas.
Veikiančio serverio konfigūracija yra server/cstrike/. Prieš keisdamas ją
patikrink, ar vyksta žaidimas. Nestabdyk aktyvios sesijos be suderintos pertraukos.

## Ką gauna Docker administratorius

Šis vadovas yra ir panelės atvaizde, faile `/app/AGENTS.md`. Diegimo komandas
vykdyk pagrindiniame kompiuteryje iš katalogo su compose.yaml. Vien images.tar
nepakanka. Reikia ir server.tar arba jau paruošto server/ su to paties leidimo
įskiepiais bei žemėlapiais. Jei trūksta komplekto, nenaudok tuščio server/ tomo.

| Compose paslauga | Atvaizdas | Paskirtis |
|---|---|---|
| panel | cs16-pbu-panel:local | Per host tinklą paleidžia HLDS ir vietinę valdymo panelę. Tomai server/, backups/, public-state/ ir .run/ turi būti rašomi UID ir GID, nurodytiems Compose. |
| public | cs16-pbu-public:local | Skaito public-state/ ir pateikia tik viešą būseną. |
| fastdl | cs16-pbu-fastdl:local | Teikia žemėlapius, tekstūras, modelius ir garsus. Įjungia Compose profilis fastdl. |

Atnaujinant užsirašyk esamus image ID, nes docker load gali perkelti :local
žymas. Kartu su server/ išsaugok ankstesnius atvaizdus arba turėk ankstesnį
patikrintą paketą. Nenaudok docker compose down -v. Nekelk .run/key, .csadmin/,
žurnalų ar administratoriaus nuorodos į viešą atsakymą.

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
docker compose exec -T panel ./cs start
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

## 3a. Atnaujinimas ir profilių patikra

Švariame autonominiame pakete pirmiausia naudok `./start.sh --no-game`.
Esamo server/ šis skriptas nekeičia. Vien panelės atvaizdo atnaujinimas
neatnaujins AMXX. Esamoje Git kopijoje per pertrauką, sustabdęs žaidimą
ir padaręs kopiją pagal 5 skyrių, paleisk `./cs update-modes`. Tikrink ir
pbu_admin.amxx versiją. Jei ji sena, įdiek ją pagal docs/ARCHITECTURE.md.
Atnaujinant iš autonominio paketo pirmiausia išskleisk naują server.tar
atskirai. Sulygink pbu_modes, pbu_rtv ir pbu_admin įskiepius ir jų šaltinius,
trūkstamus pbu_*.txt sąrašus, configs/dm_spawns ir FastDL resursus.
Nekeisk naudotojo nustatymų, slaptažodžių ir ReUnion druskos automatiškai.

Pradinė kopija naudoja LAN. Jei savininkas pasirinko interneto režimą,
prieš žaidimo paleidimą vykdyk `docker compose exec -T panel ./cs sv_lan 0`
arba pasirink „Internetas“ panelėje. Patikrink UDP 27015 iš išorinio tinklo.
Versijoje 137298b NAS administratorius užfiksavo HLDS nutrūkimą (−11)
paleidžiant su `sv_lan 0`, `+setmaster enable` ir `+heartbeat`. Šių dviejų
komandų į paleidimo argumentus negrąžink. Jei NAS naudoja
`panel-settings.py:/app/settings.py`, išsaugok failą ir palygink su nauju
atvaizdu be prijungtų katalogų. Patikrink su
`docker run --rm --network none --entrypoint cat cs16-pbu-panel:local /app/settings.py`.
Veikiantis prijungtas failas uždengia atvaizdo kopiją. Nuimk tik šį
prijungimą per suderintą pertrauką, jei visi reikalingi vietiniai pakeitimai
išsaugoti. Perkurk tik panelės konteinerį naudodamas esamus Compose failus.
Patikrink `sv_lan`, `status`, prisijungimą ir ar procesas išlieka aktyvus.
Jei vėl nutrūksta, atkurk ankstesnį prijungimą ir atvaizdą.

Panelė lieka 127.0.0.1:8765. HTTPS prisijungimui, tik jei to reikia, NAS
šaknyje naudok `python3 csadmin.py setup` ir `python3 csadmin.py serve`.
Paskyrą įveda administratorius. Patikrink --host, --lan, --vpn ir --port
pagal vietinį tinklą. Sertifikato atspaudą palygink su administratoriaus
terminalu. Nesiųsk privataus rakto. Rust procesas yra papildomas, įjungiamas
pagal README.md per compose.monitor.yaml, jei pateiktas jo vykdomasis failas.

Paleisk `docker compose exec -T panel ./cs start` be žemėlapio argumento,
kad būtų naudojamas aktyvaus profilio pirmas žemėlapis. Per bandomąją sesiją
patikrink „PBU Modes 1.7“, „PBU Rock the Vote 1.1“ ir „PBU Admin 1.2“.
GunGame turi 39 žemėlapius, lygio HUD, garsą ir po pergalės pagal nutylėjimą
keičia žemėlapį. Atsitiktinis atgimimas taikomas tik DM. RTV sąraše turi būti
tik profilio žemėlapiai, išskyrus dabartinį. Testuodamas nekeisk profilio
vykstant žaidimui. FastDL patikrink ir su /cstrike/maps/gg_minidust2.bsp.

## 4. Patikra ir gedimų paieška

```bash
docker compose --profile fastdl ps
docker compose exec -T panel ./cs check
docker compose exec -T panel ./cs cmd "status"
docker compose exec -T panel ./cs cmd "meta list"
docker compose exec -T panel ./cs cmd "amxx plugins"
docker compose exec -T panel ./cs cmd "yb list"
./check-public.sh
port=$(docker compose --profile fastdl port fastdl 80 | head -1)
curl -fsSI "http://127.0.0.1:${port##*:}/cstrike/maps/gg_minidust2.bsp"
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

## Panelės atnaujinimas su PBU Modes 1.7

NAS kompiuteryje išsaugok ankstesnio panelės atvaizdo ID ir server/cstrike kopiją.
Įkelk panel.tar su docker load -i panel.tar. Per pertrauką sustabdęs žaidimą,
iš naujo atvaizdo ištrauk failus į atskirą katalogą.

```bash
id=$(docker create cs16-pbu-panel:local)
docker cp "$id:/app/update" ./pbu-1.7
docker rm "$id"
```

Iš pbu-1.7/cstrike į server/cstrike perkelk pbu_modes.amxx ir jo .sma
išlaikydamas katalogus. Palygink motd.txt ir abiejų profilių INI, išsaugok
vietinius pakeitimus. Esamame pbu_dm.ini įrašyk dm_random_gun 1 atsitiktiniam
ginklui arba 0 komandos ginklui. Perkurk panelę su esamais Compose nustatymais
ir --no-build. Jei naudojamas cs16-admin-proxy, perkrauk jį po panelės
perkūrimo ir atnaujink jo vietinius admin.js bei style.css iš /app.
Paleidęs žaidimą patikrink amxx plugins ir panelės prieigą.
