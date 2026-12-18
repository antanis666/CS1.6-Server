# Kaip veikia serveris

[Grįžti į valdymo vadovą](../README.md)

## Duomenų kelias

1. `./cs web` paleidžia `panel.py`. Naršyklė užkrauna `index.html`, `ui.js`,
   `admin.js` ir `style.css`. Vietinė panelė paleidžia HLDS procesą ir rašo
   komandas į jo standartinę įvestį. `./cs cmd "status"` naudoja tą pačią panelę.
2. „ReHLDS“ vykdo žaidimą su „ReGameDLL_CS“. „Metamod-R“ įkelia „ReUnion“,
   „AMX Mod X“ ir „YaPB“. Versijos nurodytos `install.sh` pradžioje.
3. `management.py` tvarko administravimo veiksmus, `settings.py` – nustatymus,
   `leaderboard.py` – žaidėjų statistiką, `performance.py` – našumo duomenis.
   `live.py` ruošia viešą būseną.
4. Viešas „Nginx“ skaito `public-state/status.json` per tik skaitymui prijungtą
   katalogą. `live.html`, `live.js` ir `live.css` pateikia duomenis lankytojams.
   `public.nginx` aprašo maršrutus. FastDL yra atskira failų paslauga.

| Paslauga | Numatytasis prievadas | Kas jungiasi |
|---|---|---|
| HLDS | UDP 27015 | Žaidėjai |
| Panelė | TCP 8765 | Vietinis administratorius su raktu |
| Public | TCP 8085 | Vietinis naršyklės klientas arba atvirkštinis tarpinis serveris |
| FastDL | TCP 8080 | Žaidimo klientai, jei paslauga jiems pasiekiama |

## AMXX įskiepiai

| Šaltinis kataloge `plugins/` | Paskirtis |
|---|---|
| pbu_admin.sma | Žaidėjų valdymas, blokavimas ir viešas pokalbis |
| pbu_modes.sma | Žaidimo profilių taisyklės |
| pbu_names.sma | Botų vardai |
| pbu_rtv.sma | Žemėlapio keitimo balsavimas |
| pbu_status.sma | Žaidėjų ir žaidimo būsenos duomenys |
| pbu_perf.sma | Serverio našumo matavimai |

## Kaip atnaujinti esamą diegimą

Prieš keisdamas failus paleisk `./cs backup`. Tai konfigūracijos kopija.
Jei perkeli visą instaliaciją, sustabdęs serverį atskirai išsaugok visą
`server/` ir reikalingus `downloads/` failus. Pakeitimai šakniniame
`server.cfg` savaime nepakeičia aktyvaus `server/cstrike/server.cfg`.

Pakeitęs Python arba naršyklės kodą, suplanuok žaidimo sustabdymą ir iš naujo
paleisk panelę. „Compose“ atveju perkurk atitinkamą paslaugą. Panelės
atvaizdas naudoja jau įdiegtą `server/` iš pagrindinio kompiuterio.

Pakeitęs įskiepio šaltinį, sustabdęs žaidimą iš projekto šaknies vykdyk
(pavyzdyje atnaujinamas administravimo įskiepis)

```bash
(
  set -e
  amxx=server/cstrike/addons/amxmodx
  cp plugins/pbu_admin.sma "$amxx/scripting/"
  cd "$amxx/scripting"
  ./amxxpc pbu_admin.sma -o../plugins/pbu_admin.amxx
)
```

Paleidęs žaidimą patikrink `./cs cmd "amxx plugins"` rezultatą panelės
žurnale. Jei įskiepis neįsikėlė, patikrink AMXX katalogo `configs/plugins.ini`
ir `logs/`. Po žemėlapių arba garsų pakeitimų atnaujink FastDL.

## Patikra prieš įkeliant kodą

```bash
python3 -m unittest
node test_ui.cjs
git status --short
git diff --cached --stat
```

Testams reikia Python 3 ir Node.js. Įdiegtam serveriui papildomai vykdyk
`./cs check`. Jei trūksta žemėlapių, patikrink `sha256sum -c config/maps.sha256`.
Jei panelė nepasiekiama, patikrink terminale išspausdintą adresą ir ar
nepaleista antra panelė. Jei viešame puslapyje duomenys pasenę, patikrink
`public-state/status.json` keitimo laiką ir panelės rašymo teises.

Į „Git“ nekelk prisijungimo nuorodų, slaptažodžių, žaidėjų duomenų ar
atsarginių kopijų. Prieš skelbdamas žurnalų ištraukas pašalink IP adresus ir raktus.
