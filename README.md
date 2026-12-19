# CS 1.6 Server

„Docker“ skirtas „Counter-Strike 1.6“ serveris su lietuviška CS Admin panele,
6 žaidimo profiliais, „YaPB“ botais, RTV balsavimu ir „FastDL“. Rinkinyje yra
71 žemėlapis, iš jų 39 skirti „GunGame“. „Deathmatch“ palaiko atsitiktinį
atgimimą. Galima papildomai įjungti „Rust“ stebėseną ir privačią HTTPS
prieigą per LAN arba VPN.

[Docker diegimas AI administratoriui](AGENTS.md) · [Profilių valdymas](#administravimas) · [Privati prieiga](#cs-admin-per-https)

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

Vietinė panelė klausosi tik 127.0.0.1:8765. Prieigai iš namų LAN ar maršrutizatoriaus VPN naudok [CS Admin per HTTPS](#cs-admin-per-https). Konsolė siunčia HLDS komandas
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
„Administravimas“ → „Žemėlapiai“ prie kiekvieno profilio leidžia
pasirinkti iki 256 įdiegtų žemėlapių ir pradinį žemėlapį. Sąrašai saugomi
`server/cstrike/pbu_<profilis>.txt`. Pirmas įrašas yra pradinis žemėlapis.
Naują BSP po įkėlimo priskirk vienam arba keliems profiliams. Valdymo
pasirinkimai atsinaujina po išsaugojimo. Žaidime pakeitimai įsigalioja
įkėlus žemėlapį. Paleidžiant ir keičiant profilį jo sąrašas pakeičia
AMXX `configs/maps.ini`. Redaguok profilį, nes tiesioginiai maps.ini
pakeitimai neišlieka.

Pokalbyje rašyk /rtv, rtv arba !rtv. Kiekvienas žmogus (ir stebėtojas)
įskaitomas vieną kartą. Kol nesurinkta 60 % prašymų, rodomas profilio
sąrašas peržiūrai. Pasiekus slenkstį, visi žmonės gauna balsavimo meniu su
puslapiais. Dabartinis žemėlapis nerodomas. Balsavimas trunka 30–90 s
pagal amx_vote_time + 2. Uždarius meniu, prieš balsuojant jį galima vėl
atidaryti su /rtv. Laimi daugiausia balsų gavęs žemėlapis, jei surenkama
amx_votemap_ratio dalis atiduotų balsų. Lygiųjų atveju parenkama atsitiktinai.
Tarp RTV balsavimų paliekama 120 s. Paskutines 150 s laukiama mapchooser,
išskyrus Small Maps ir AWP Only. Nustatymai pbu_rtv_percent ir pbu_rtv_cooldown.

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
| `sv_lan 0` | Internetas be priverstinių registracijos komandų |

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
| Deathmatch | de_dust2 | T su AK, CT su M4, numatytoji atgimimo delsa 2 s. |
| GunGame | gg_minidust2 | Pasiekęs nustatytą nukovimų skaičių su lygio ginklu gauni kitą. Po pergalės pagal nutylėjimą įkeliamas kitas profilio žemėlapis. |
| Private | de_dust2 | Įėjimas su slaptažodžiu. Įjungti ir išjungti sustabdžius HLDS. |

„Administravimas“ → „Žaidimo profilis“ → „Redaguoti taisykles“.
Paieška veikia pagal pavadinimą ir komandos vardą. Skaičius galima
išvalyti, jei rodomas užrašas „Kaip serveryje“. Tokia taisyklė naudoja
bendrą serverio nustatymą. Prieš išsaugant galima atkurti numatytąsias
reikšmes. Kiekvienas profilis išsaugomas atskirai.

- Abu profiliai leidžia keisti atgimimą, apsaugą, gyvybes, šarvus,
  amuniciją, granatas, komandas, raundus, pirkimą, judėjimą, ryšį ir RTV.
  Kai kurios
  taisyklės priklauso nuo įjungtų modulių ir žemėlapio užduočių.
- Tik Deathmatch turi atsitiktinį atgimimą. Jis įjungtas pagal nutylėjimą.
  Dešimties pradinės rotacijos žemėlapių taškai paruošti iš YaPB grafų.
  AMXX configs/dm_spawns/<žemėlapis>.ini eilutėje yra X Y Z koordinatės.
  Įskiepis išbando iki 32 taškų, tikrina pagrindą, laisvą vietą, atstumą
  iki priešo (600 vienetų), tiesioginį matomumą ir atstumą nuo paskutinės
  žūties (250 vienetų). Jei sąrašo arba tinkamos vietos nėra, lieka standartinis
  komandos taškas. Mažuose žemėlapiuose galima sumažinti atstumus.
  Taip pat galima pasirinkti T ir CT ginklą bei papildomą pistoletą.
- GunGame lygių sekoje gali būti 1–32 ginklai. Paskutinio lygio nukovimų
  skaičius toks pat kaip kituose lygiuose. Numatytasis finalas su peiliu.
  Po pergalės įskiepis laukia 5 s ir pagal pbu_gg.txt eilę renkasi kitą
  galiojantį žemėlapį. Po paskutinio grįžta į pirmą. Jei kito nėra arba
  pasirinkta „Kartoti šį žemėlapį“, išvalo progresą ir perkrauna raundą.
  Žemėlapio trukmės ar nukovimų ribos gali užbaigti žaidimą iki pergalės.

„Lygio pakėlimo garsas“ girdimas tik naują GunGame lygį pasiekusiam
žaidėjui. Numatytasis garsas yra varpelis. Galima pasirinkti trumpą
signalą, įkrovimo signalą arba garsą išjungti. Naudojami įprasti kliento
garsai. Atgimimas, dalinis progresas ir galutinė pergalė signalo nesukelia.

Įjungus „Rodyti lygį ir progresą“, viršuje kas sekundę rodoma vieta
tarp T ir CT žaidėjų, įskaitant botus. Vienodas lygis ir progresas reiškia
vienodą vietą. Centre po atgimimo, įskaityto nukovimo ir ginklo keitimo
trumpai matoma, pavyzdžiui, `GunGame 1/26: glock18 [1/3]`.

Išsaugoma AMXX configs kataloge į pbu_dm.ini ir pbu_gg.ini. Taisyklės
įsigalioja kitą kartą įkėlus to profilio žemėlapį. Norėdamas pritaikyti
iškart, pasirink tą patį profilį ir patvirtink žemėlapio perkrovimą.
Reikia PBU Modes 1.6 ir PBU RTV 1.1. Esamoje Git kopijoje per žaidimo pertrauką naudok
`./cs update-modes`. Sena įskiepio versija išsaugoma backups/modes-*.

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

## Našumo testai

Projekto šaknyje paleisk `python3 -m unittest` ir `node test_ui.cjs`.
Komanda `python3 benchmark.py` laikinoje vietoje sukuria 29 ir 300 žurnalų
po 500 sintetinių įvykių. Rodomas pirmos užklausos CPU laikas ir dešimties
pakartojimų medianos nekeičiant failų bei papildžius vieną failą.
Statistika atmintyje laiko po vieną suvestinę kiekvienam esamam žurnalui.
Pašalintų failų suvestinės išvalomos per kitą užklausą.

Komanda `python3 benchmark_hlds.py --seconds 60` reikalauja veikiančio
32 bitų HLDS palaikymo „Linux“, įdiegto `server/`, YaPB, pbu_status ir
pbu_perf įskiepių, laisvo 127.0.0.1 UDP 27065 prievado ir vietos vienai
serverio kopijai laikinajame kataloge. Bandymas apkrauna procesorių,
todėl rinkis laiką be žaidėjų arba atskirą kompiuterį.

Kiekvienam scenarijui programa sukuria naują laikiną kopiją, paleidžia
de_dust2 su 32 vietomis, laukia 0, 8, 16, 24 arba 32 botų ir skiria 15 s apšilimui.
Kiekviena JSON eilutė rodo vieno scenarijaus rezultatus. 100 % CPU atitinka
vieną branduolį. RSS yra didžiausia kas sekundę užfiksuota atminties reikšmė.
FPS skaičiuojamas iš maždaug 3 s intervalų. Tik laikinoje kopijoje
įkeliamas lab/frame_time.amxx kiekviename kadre tikrina variklio
GL_frametime, registruoja didžiausią trukmę ir skaičiuoja kadrus virš
20 ms. Variklio laikas gali skirtis nuo realios trukmės. Pats įskiepis
taip pat prideda darbo kiekvienam kadrui. Lygink rezultatus tame pačiame kompiuteryje vienodomis sąlygomis.

Komanda `python3 benchmark_hlds.py --compare-admin` kiekvienam botų
skaičiui atskirai palygina `server/` ir `seed/server/` administravimo
įskiepius. Pakeičiamas tik laikinos kopijos `pbu_admin.amxx`.
Patikrink, ar rezultatų `admin_sha256` skiriasi. Jei sutampa, abi kopijos
naudoja tą patį įskiepį. Botų scenarijai netikrina žmonių blokavimo.

## Papildomas „Rust“ stebėjimo procesas

Projekto šaknyje, „Linux“ kompiuteryje su „Rust“ ir „Cargo“, vykdyk

```bash
cargo test --offline --manifest-path monitor/Cargo.toml
RUSTFLAGS='-C target-feature=+crt-static' cargo build --offline --release --manifest-path monitor/Cargo.toml
python3 -m unittest
```

Vietinė panelė automatiškai aptinka sukompiliuotą failą, kai valdo HLDS.
„Docker“ atveju naudok tos pačios architektūros statinį failą ir per
suplanuotą pertrauką, sustabdęs žaidimą, paleisk
`docker compose -f compose.yaml -f compose.monitor.yaml up -d --build panel`.
Papildomas tinklo prievadas nereikalingas. Be šio proceso išlieka įprasti
„Python“ matavimai.

Panelė perduoda procesui laiko žymą, CPU procentus, RSS MiB ir FPS
maždaug kas 3 s. Trūkstamas FPS žymimas -1. „Rust“ rašo dienos failus
`.run/monitor/samples-<UTC diena nuo 1970-01-01>.csv`. Prasidėjus naujai
UTC dienai arba procesui, gavęs pirmą įrašą jis palieka paskutinių 30 dienų
failus. Žaidėjų duomenys neperduodami. Našumo skiltyje rodoma dabartinio
stebėjimo proceso suvestinė. Kritimu laikomas kiekvienas matavimas žemiau
70 % ankstesnių iki 20 galiojančių FPS matavimų medianos (bent 5 reikšmės).

## CS Admin per HTTPS

Atskiras procesas veikia NAS kompiuteryje prie vietinės panelės.
Jis klausosi tik nurodyto LAN IPv4 adreso. Numatytas adresas
`https://192.168.0.211:9443/login`, LAN `192.168.0.0/24`, maršrutizatoriaus
VPN `10.5.5.0/24`. Tai pradinės prielaidos. Patikrink faktinį NAS adresą ir
VPN klientui priskirtą adresą. Jei 9443 užimtas, pasirink kitą HTTPS prievadą.
Nekurk WAN prievadų peradresavimo. NAS ugniasienėje leisk pasirinktą TCP
prievadą tik LAN ir VPN klientams. Maršrutizatorius turi leisti VPN klientams
pasiekti NAS. Patikrai naudok kompiuterį, prijungtą iš kito tinklo per VPN.

Atnaujinto projekto šaknyje, NAS naudotojo, galinčio skaityti panelės
`.run/key`, vardu paleisk šias komandas. Reikia Python 3 su scrypt ir OpenSSL.
Paskyrą sukurk interaktyviai. Slaptažodis į komandų istoriją nepatenka.

```bash
./cs admin setup
./cs admin serve
```

Kito tinklo atveju prie abiejų komandų pridėk savo reikšmes, pvz.
`--host 192.168.0.211 --lan 192.168.0.0/24 --vpn 10.5.5.0/24 --port 9443`.
Procesas veikia, kol veikia komanda. Jį galima valdyti per NAS paslaugų
tvarkyklę. Pagrindinė panelė turi veikti tame pačiame kompiuteryje.
Jei ją paleidi per Docker, per suplanuotą pertrauką sustabdęs žaidimą
atnaujink panelę su `docker compose up -d --build panel`. HTTPS komandą
vykdyk pačiame NAS, ne panelės konteineryje.

Jei sertifikato nėra, setup sukuria vienus metus galiojantį vietinį
sertifikatą su NAS IP ir parodo SHA-256 atspaudą. Prieš įvesdamas slaptažodį
sutikrink atspaudą ir patikimame įrenginyje sukonfigūruok pasitikėjimą
sertifikatu arba įdiek savo patikimos CA sertifikatą su atitinkamu IP.
Keičiant IP reikia ir naujo sertifikato. Esamų TLS failų setup nekeičia.
Tik viešą `.csadmin/cert.pem` galima perkelti į klientą. Privataus rakto
`.csadmin/tls.key`, paskyros failo ir `.run/key` neplatink.

Bitwarden įraše išsaugok tikslų HTTPS adresą, CS Admin vardą ir slaptažodį.
Formoje yra `username` ir `current-password` laukai. Sesija galioja iki 8 val.
Atsijungimas panaikina naršyklės sesiją. Pakartotinis `./cs admin setup`
pakeičia paskyrą ir panaikina senas sesijas. Vieša svetainė atskira.

### GunGame rinkinys

Rinkinyje yra 39 BSP. `gg_$3000$_b5` įdiegtas kaip `gg_3000_b5`.
Archyve nebuvo gg_33_mario dangaus ir sound/mario/smb31.wav. Vietoj
trūkstamo dangaus panaudotos rinkinio simpsons tekstūros. Garso nėra.
gg_dusty turi 6 starto vietas kiekvienai komandai. YaPB navigacijos
grafų ZIP nebuvo. Žemėlapio pirmasis paleidimas gali užtrukti.

Esamoje Git kopijoje per pertrauką vykdyk `./cs update-modes`. Komanda
sukuria kopijas, perkelia trūkstamus rinkinio failus iš seed, išsaugo
esamus profilių sąrašus ir atnaujina abu įskiepius. Failus patikrink su
`(cd server/cstrike && sha256sum --quiet -c ../../config/gg.sha256)`.
Atnaujink panelę ir FastDL per `docker compose --profile fastdl up -d --build panel fastdl`
arba vietiniam failų katalogui vykdyk `./cs fastdl`. FastDL teikia tik
failus, žaidimo rotaciją valdo pasirinktas profilis.
