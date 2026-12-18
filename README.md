# CS 1.6 Server

„Linux“ skirtas „Counter-Strike 1.6“ serveris su lietuviška valdymo panele,
šešiais žaidimo profiliais, „YaPB“ botais, statistika ir viešu būsenos puslapiu.

[Diegimas](#diegimas) · [Valdymas](#valdymas) · [Administravimas](#administravimas) · [Architektūra ir atnaujinimai](docs/ARCHITECTURE.md)

## Diegimas

[AI administratoriaus instrukcija](AGENTS.md) apima paleidimą, patikrą ir atkūrimą.

Naujoje Git kopijoje yra pradinė serverio versija su žemėlapiais ir garsais.
„Windows“ klientas į viešą istoriją neįtrauktas. Įdiegęs Python 3 ir Docker
su Compose, projekto šaknyje vykdyk

```bash
./offline/setup.sh
./docker-build.sh --check
```

Tęsk pagal „Docker diegimas“ skyrių. Jei jau turi server/, setup.sh praleisk.

### Alternatyvus diegimas per SteamCMD

Jei jau turi įdiegtą `server/`, pereik prie [valdymo](#valdymas).
Naujam diegimui „Debian“ arba „Ubuntu“ x86-64 sistemoje reikia interneto
ir 32 bitų bibliotekų. Diegimo scenarijus vykdyk paprasto naudotojo teisėmis.

```bash
sudo dpkg --add-architecture i386
sudo apt update
sudo apt install git curl file python3 tar unzip xz-utils libc6-i386 lib32gcc-s1 lib32stdc++6
git clone https://github.com/antanis666/CS1.6-Server.git
cd CS1.6-Server
./install.sh
./install-aqs.sh
```

Pirmasis scenarijus per „SteamCMD“ įdiegia „HLDS“ (app 90, steam_legacy),
serverio komponentus ir sukompiliuoja PBU įskiepius. Jis atsisako perrašyti
netuščią `server/`. Antrasis įdiegia [Advanced Quake Sounds](https://github.com/ClaudiuHKS/AdvancedQuakeSounds),
jo konfigūraciją ir WAV failus. Prieš viešą paleidimą peržiūrėk „ReUnion“
autentifikavimo nustatymus ir aktyvų `server/cstrike/server.cfg`.

**Papildomi failai.** Prieš paleisdama net standartinį žemėlapį panelė
vykdo `./cs check`, todėl reikia viso rinkinio. Nukopijuok turimą `downloads/maps/`
katalogą į tą pačią vietą naujame projekte. Reikalingi failai išvardyti
[manifesto faile](config/maps.sha256). Tada vykdyk

```bash
./cs maps
./cs check
```

Jei nori siūlyti klientą svetainėje, vietoje pridėk `downloads/CS16-PBU.zip`.
Prieš skelbdamas patikrink, ar turi teisę platinti archyvą.
Be ZIP svetainė veikia su paslėpta atsisiuntimo skiltimi.

## Valdymas

Esamam serveriui paleisk `./cs web` ir naršyklėje atverk visą terminale išspausdintą
nuorodą su raktu. Laikyk ją privačiai. Pasirink žemėlapį ir spausk „Paleisti serverį“.
Numatyta 16 vietų, LAN režimas, UDP 27015. Žaidime šiame kompiuteryje įvesk
`connect 127.0.0.1:27015`. LAN klientams naudok serverio LAN IP.

Valdymas pasiekiamas tik per 127.0.0.1:8765. Konsolė siunčia HLDS komandas
tiesiai jos paleistam procesui. Prie atskirai paleisto HLDS ji neprisijungia.
Naršyklę gali užverti. Ctrl+C valdymo terminale sustabdo ir žaidimą.
Po paleidimo žurnale patikrink žemėlapio užkrovimą, `meta list`, `amxx plugins`,
`status`, `yb list`. Būsenos indikatorius rodo proceso gyvavimą.

| Komanda | Veiksmas |
|---|---|
| `./cs check` | Patikrina diegimo skriptų sintaksę, žemėlapius, įskiepių ir garsų failus |
| `./cs backup` | Kuria privačią konfigūracijos kopiją kataloge backups |
| `./cs start fy_pool_day` | Per veikiančią konsolę paleidžia žaidimą |
| `./cs cmd "changelevel de_dust2"` | Perjungia žemėlapį |
| `./cs stop` | Stabdo žaidimą ir palieka konsolę |
| `./cs maps` | Iš vietinio rinkinio atkuria papildomus žemėlapius ir rotacijos pradžią |
| `./cs fastdl` | Atnaujina fastdl/cstrike katalogą |
| `python3 -m unittest` | Tikrina konsolę su bandomuoju procesu |

Prieš atkūrimą sustabdyk žaidimą, paleisk `./cs backup` ir iš projekto šaknies
vykdyk `tar -xzf backups/PASIRINKTA_KOPIJA.tar.gz`. Tai perrašys archyve esančias
konfigūracijas. Kopijos gali turėti slaptažodžių. Skriptas `install.sh` skirtas
tik naujam diegimui ir saugo esamą serverio katalogą.

## Žemėlapiai

Vietinis rinkinys yra downloads/maps, kontrolinės sumos config/maps.sha256.
Perkeliant projektą būtina atskirai nukopijuoti downloads/maps ir server.
Pool Day, Snow, Iceworld ir Iceworld2k paimti iš HLCS/game/cstrike_downloads,
Buzzkill ir Pool Day garsas iš CS1.6GameZip, AWP India bei Dust2 2x2 iš CS16-PBU.zip.
YaPB naujiems žemėlapiams dar neturi grafų. Įjungta automatinė analizė ir
išsaugojimas. Pirmą kartą užkrovus patikrink botų judėjimą ir žurnalą.

## Docker diegimas „Linux“ sistemoje

Reikia „Docker Engine“, „Compose“, Python 3, jau įdiegto `server/`,
`downloads/maps/` iš `./offline/setup.sh`. Kliento ZIP neprivalomas.

| Atvaizdas | Turinys |
|---|---|
| cs16-pbu-panel:local | Valdymo programa ir 7 papildomų žemėlapių rinkinys. Žaidimo variklis, aktyvūs žemėlapiai, konfigūracija ir įskiepiai lieka prijungtame `server/`. |
| cs16-pbu-fastdl:local | Visi diegimo metu esantys BSP, Pool Day RES, sprayer.wav ir AQS WAV. |
| cs16-pbu-public:local | Svetainė ir, jei įdėtas, originalus „Windows“ kliento ZIP ir SHA-256 suma. |

```bash
./docker-build.sh --check
./docker-build.sh
```

Antroji komanda sukuria ir patikrina atvaizdus. Ji nekeičia veikiančio
serverio ir neatveria prievadų. Kai būsi pasiruošęs perjungti serverį,
sustabdyk vietinę panelę (Ctrl+C sustabdys ir žaidimą). Jei naudotojo
UID arba GID skiriasi nuo 1000, įrašyk CS_UID ir CS_GID į vietinį .env.

```bash
docker compose --profile fastdl up -d --no-build
docker compose logs panel
./check-public.sh
curl -fI http://127.0.0.1:8080/cstrike/maps/fy_pool_day.bsp
```

Panelės žurnale surask privačią nuorodą ir per ją paleisk žaidimą.
Jei pridėtas, klientas pasiekiamas http://127.0.0.1:8085/ . ZIP turinys nekoreguojamas.
Papildomus žemėlapius žaidėjai gauna jungdamiesi prie serverio.
Pagal nutylėjimą naudojamas žaidimo failų siuntimas. Norėdamas įjungti
FastDL tinkle, vietiniame .env nustatyk FASTDL_BIND į serverio LAN IP,
perkurk FastDL paslaugą ir aktyviame `server/cstrike/server.cfg` įrašyk
`sv_downloadurl "http://LAN_IP:8080/cstrike/"`, pakeitęs LAN_IP adresu.
Valdymo prievadą palik vietinį.

Pakeitęs žemėlapius arba garsus vykdyk `docker compose --profile fastdl up -d --build fastdl`.
Komanda `./cs fastdl` skirta atskirai failų kopijai už „Docker“ ribų.
Visas paslaugas sustabdysi su `docker compose --profile fastdl down`.

## Statistikos skiltis

Atverk „Statistika“ prisijungęs prie valdymo konsolės. Kas 5 sekundes lentelė
atnaujinama iš server/cstrike/logs/L*.log užbaigtų nukovimo eilučių. HLDS gali
rašyti su uždelsimu. Ištrynus žurnalus prarandami jų rezultatai. Vienodi žmonių
slapyvardžiai sujungiami, botai atskiriami. Filtras atrenka lentelės dalyvius,
įtraukiant ir jų kovas su kitomis grupėmis. K/D be žūčių žymimas brūkšniu.

## Būsena

Atverk „Būsena“ arba http://127.0.0.1:8765/live . Vietinis GET /status grąžina
tik žaidimo būseną be administravimo rakto. Valdymo API lieka apsaugota.
Paleidžiant galima nurodyti žaidimo adresą, pvz.
`CS_CONNECT=192.168.1.10:27015 ./cs web`. Tai pakeičia tik rodomą adresą.

AMXX įskiepis pbu_status.amxx įkeliamas keičiant žemėlapį arba paleidžiant
žaidimą. Kas 3 s jis atnaujina addons/amxmodx/data/pbu_status.txt.
Naršyklė tikrina būseną kas 5 s. OFFLINE rodoma ir tada, kai įskiepio
duomenys senesni nei 12 s. Tuomet patikrink `amxx plugins`.
Kito žemėlapio pavadinimas imamas iš amx_nextmap.
Diegimo skriptas sukompiliuoja ir įregistruoja visus šešis PBU įskiepius.

## Greitos komandos ir balsavimas

Valdymo skiltyje išskleisk norimą grupę. Užvedus pelę rodoma tiksli komanda.
„Tikrinti“ išveda reikšmę į konsolę. Mygtukai keičia veikiančio serverio
nustatymus. Po žemėlapio keitimo arba perkrovimo konfigūracija gali juos atstatyti.
„Balsavimas dėl žemėlapio“ naudoja AMXX amx_votemap su 1–4 skirtingais variantais.
Paleidžiant žaidimą per panelę maps.ini papildomas trūkstamais žemėlapiais.

Žaidimo pokalbyje tinka /RTV, rtv arba !rtv. Kiekvienas prisijungęs žmogus
įskaitomas vieną kartą, įskaitant stebėtojus. Surinkus 60 % prašymų, AMXX
pradeda įprastą balsavimą iš iki 4 atsitiktinių kitų maps.ini žemėlapių.
Galioja amx_votemap_ratio. Tarp RTV balsavimų paliekama 120 s, o paskutines
150 s laukiama mapchooser. Nustatymai pbu_rtv_percent ir pbu_rtv_cooldown.
Būtini adminvote.amxx, mapsmenu.amxx ir pbu_rtv.amxx.

Adminui /maps atidaro amx_mapmenu (teisė f), /votemap atidaro amx_votemapmenu
(teisė j). Teises tikrink su amx_who. Žaidėjo teisės atskiros nuo web prieigos.
## Našumas

Po panelės ir žaidimo paleidimo atverk „Našumas“. Pirmas FPS rodmuo
pasirodo gavus dvi pbu_perf.amxx išklotines (apie 6–8 s).
Paleidus naują HLDS procesą pradedama nauja 10 min. istorija.
Naršyklės užvėrimas rinkimo nestabdo. Rodmenys prieinami tik su panelės raktu.
Linux /proc duomenys naudojami HLDS CPU ir RSS, 100 % atitinka vieną branduolį.
FPS skaičiuojamas iš AMXX server_frame skaitiklio pokyčio per realų laiką.
Trijų sekundžių vidurkis gali paslėpti trumpus strigimus. Botai ir HLTV
neįtraukiami į ping ir paketų praradimo rodmenis.

Perspėjama dėl CPU ≥ 90 %, ping ≥ 100 ms, paketų praradimo > 0 %,
FPS kritimo daugiau nei 30 % nuo iki 20 ankstesnių matavimų medianos
(turint bent 5) ir trūkstamų duomenų. Tai orientaciniai slenksčiai.
AMXX klaidoms tikrinama po 64 KiB iš 12 naujausių žurnalų pabaigos.
Našumo įskiepiui reikalingas AMXX engine modulis.

## Viešas būsenos puslapis ir Windows klientas

„public“ yra atskiras Nginx atvaizdas su pasirenkamu downloads/CS16-PBU.zip. Archyvas
įtraukiamas kuriant atvaizdą. Pakeitęs ZIP iš naujo vykdyk
`docker compose up -d --build public`. Kliento ZIP į main nepatenka.
Administravimo atvaizdas kliento ZIP nekopijuoja.

Jei žaidimą valdai per vietinį `./cs web`, atnaujintą panelę paleisk po
žaidimo sesijos. Vienu metu paleisk tik vieną panelę. Tada paleisk svetainę:

```bash
docker compose up -d --build public
./check-public.sh
```

Jei ir panelę paleidi per Docker, naudok `docker compose up -d --build panel public`.
Žaidimas paleidžiamas per privačią panelę. Patikros skriptas atsisiunčia visą
archyvą kontrolinės sumos palyginimui. Jį naudok vietoje.

- Svetainė pasiekiama http://127.0.0.1:8085/ ir /live, būsena /status.
- Atsisiuntimas /files/CS16-PBU.zip ir kontrolinė suma /files/CS16-PBU.zip.sha256.
- Panelė kas 2 s atnaujina public-state/status.json. Nginx šį katalogą prijungia
  tik skaityti. Žaidėjų vardai, komandos ir taškai matomi lankytojams.
- DNS vardą nukreipk į svetainės serverį. HTTPS tarpinis serveris tame pačiame
  kompiuteryje turi perduoti visą domeno šaknį į http://127.0.0.1:8085.
  8765 skirtas vien vietiniam administravimui. Jei tarpinis serveris kitame
  kompiuteryje, .env nustatyk PUBLIC_BIND į pasiekiamą privatų tinklo IP.
- Prisijungimo komanda naudoja svetainės vardą su 27015. Kitam adresui .env
  įrašyk PUBLIC_GAME_ADDRESS=play.example.org:27015 ir perkurk panelės
  konteinerį. Paleidžiant be Docker naudok
  `PUBLIC_GAME_ADDRESS=play.example.org:27015 ./cs web`.
- Svetainės ir žaidimo matomumas valdomi atskirai.

## Tinklas ir botų rodymas

Skiltyje „Valdymas“ pasirink „Serverio nustatymai“. Nustatymai išlieka
pakeitus žemėlapį ir perkrovus serverį, nes panelė redaguoja server/cstrike/server.cfg
ir server/cstrike/addons/yapb/conf/yapb.cfg. Taip pat tinka pavienės komandos
panelės konsolėje arba `./cs cmd "yb_show_latency 1"`.

| Komanda | Veikimas |
|---|---|
| `yb_show_latency 1` | Rezultatų lentelėje ir būsenos puslapyje botai pažymėti BOT |
| `yb_show_latency 0` | Tuščias botų ping laukelis |
| `yb_show_latency 2` | YaPB imituoja ping |
| `sv_lan 1` | LAN su -nomaster |
| `sv_lan 0` | Internetas su setmaster enable ir heartbeat |

Tinklo režimui keisti sustabdyk HLDS, palik panelę veikti, pasirink režimą
ir vėl paleisk žaidimą. Terminale veikia ir `./cs cmd "sv_lan 0"`, kai HLDS
sustabdytas. Interneto režimas prašo registracijos serverių sąraše.
Prieš paleidžiant peržiūrėk ReUnion autentifikaciją, administratorių teises
ir UDP 27015 pasiekiamumą iš išorės. Panelės prievadas 8765 lieka vietinis.

## Botų vardai

Valdymas → Serverio nustatymai → Botų vardai. Galima naudoti ir komandas
`pbu_bot_names lt`, `pbu_bot_names en` arba `pbu_bot_names` pasirinkimui patikrinti.
Po įskiepio įdiegimo pirmą kartą perkrauk panelę ir paleisk žaidimą.
Paskui kalbą galima keisti sesijos metu. Nustatymas saugomas
server/cstrike/addons/amxmodx/configs/pbu_names.ini.
Įskiepis pbu_names.amxx skaito server/cstrike/addons/yapb/conf/lang/lt_names.cfg
ir en_names.cfg. Naujo diegimo lietuviškas sąrašas yra config/lt_names.cfg.
Vienam vardui skirk vieną eilutę, iki 31 baito. Sąraše yra necenzūrinių vardų.
YaPB pokalbių kalba nesikeičia. Istorinė statistika skaičiuojama pagal vardą.

## Administravimas

Po atnaujinimo sustabdyk seną panelę ir vėl paleisk `./cs web`. Tai sustabdo
ir jos valdomą HLDS procesą. Jei naudoji Docker, perkurk panelės atvaizdą.
Nauji įskiepiai turėtų būti matomi paleidus `amxx plugins`.
„Administravimas“ pasiekiamas tik privačioje panelėje.

| Profilis | Pradinis žemėlapis | Taisyklės |
|---|---|---|
| Classic Public | de_dust2 | Įprastas žaidimas. Tinklo režimas lieka pasirinktas atskirai. |
| Small Maps | fy_pool_day | 7 žemėlapių pbu_small.txt rotacija ir /rtv. Automatinis mapchooser pristabdytas. |
| AWP Only | awp_india | AWP, peilis judėjimui. Žala varžovui tik su AWP. |
| Deathmatch | de_dust2 | T su AK, CT su M4, atgimimas po 2 s. |
| GunGame | fy_iceworld | Po nukovimo reikiamu ginklu gauni kitą. Po paskutinio lygio su peiliu pradedama iš naujo. |
| Private | de_dust2 | Įėjimas su slaptažodžiu. Įjungti ir išjungti sustabdžius HLDS. |

Profilis išsaugomas pbu_mode.ini. Veikiančio žaidimo profilio pakeitimas po
patvirtinimo iškart keičia žemėlapį. Private slaptažodis saugomas server.cfg
ir patenka į konfigūracijos kopijas. Išėjus iš šio profilio jis išvalomas.
Po naujo diegimo prieš naudodamas profilius įkelk žemėlapius su `./cs maps`.

### Botai

Pagal nutylėjimą YaPB užpildo iki 10 dalyvių, įskaitant žmones.
Net ir be žmonių botai lieka. Pasirink „Kai nėra žmonių → Išjungti botus“,
jei nori taupyti CPU. Sudėtingumas automatiškai pritaikomas pagal komandų
rezultatus. Čia pakeisti nustatymai saugomi yapb.cfg, o Valdymo greitosios
komandos skirtos einamajai sesijai. Kalbos jungiklis kopijuoja lietuvišką
arba anglišką šabloną į YaPB en_chat.cfg, atskirai nuo vardų. Pokytį
taikyk prieš paleidimą. Žemėlapių patikra tikrina .graph failų buvimą.
Patikrink botų judėjimą žaidime po pirmojo automatinio analizavimo.

### Žaidėjai ir turinys

- Kick išmeta, Slay nužudo, Mute nutildo balsą ir pokalbį iki atjungimo arba
  žemėlapio pakeitimo. Atšaukti galima su Unmute.
- Panelės Ban sąrašas yra atskiras nuo rankinių AMXX banų. PBU tikrina jį kas
  2 s ir atjungia užblokuotus žaidėjus. Naudojama autentifikatoriaus arba
  IP maiša. Jei keli žmonės turi bendrą IP, IP blokas paveiks juos visus.
- Pokalbis rodo iki 16 paskutinių bendro kanalo žinučių šiame žemėlapyje.
- Įkelk tik patikimus, savarankiškus BSP. Tikrinamas formatas ir starto taškai,
  papildomi WAD, modeliai bei garsai neįkeliami. Atnaujink FastDL pagal diegimo būdą.
- AMXX jungikliai keičia plugins.ini. Pakeitimai įsigalioja nuo kito žemėlapio.
  Svarbiausi valdymo ir autentifikavimo įskiepiai neturi išjungimo mygtuko.

## Autonominio paketo kūrimas

Pirma įrašyk kodą į main. Iš projekto šaknies vykdyk

```bash
./offline/snapshot.sh
git push origin main
./offline/package.sh
```

Pirmas žingsnis išsaugo vietinį „Git“ įrašą su serveriu, žemėlapiais ir
pasirenkamu kliento ZIP. Įprastas main įkėlimas jo neperduoda. Norint perkelti ir šią
istoriją, saugioje vietoje sukurk atskirą kopiją
`git bundle create dist-private.bundle "refs/offline/$(git rev-parse HEAD)"`.
Nenaudok viešo „mirror“ įkėlimo. Po serverio pakeitimų pakartok kopijavimą.
Pakavimo scenarijus naudoja tik išsaugotą versiją. Kūrimo kompiuteriui
gali reikėti interneto baziniams atvaizdams. Patikra be „Docker“ galima su
`./offline/package.sh --check`. Rezultatas – `dist/CS16-Server-Offline.tar.gz`.
[Diegimas be interneto](offline/README.md).
