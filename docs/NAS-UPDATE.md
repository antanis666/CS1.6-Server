# PBU Modes 1.7 · esamo NAS atnaujinimas

Paketas skirtas esamam x86-64 NAS su server/ ir Compose. FastDL resursai nesikeitė.
Išskleisk atskirai. Paketo kataloge vykdyk `sha256sum -c SHA256SUMS`.
VERSION nurodo Git commitą. images.tar yra panel ir public su Windows ZIP.
Neplatink viso NAS paketo viešai.

1. Išsaugok esamą Compose projektą, jo papildomus failus, .env, prijungtus
   failus ir abiejų konteinerių image ID. Pažymėk senus atvaizdus atskiromis
   žymomis prieš `docker load -i images.tar`. Patikrink abiejų :local atvaizdų
   org.opencontainers.image.revision pagal VERSION. Kol vyksta žaidimas,
   nekeisk serverio failų ir neperkurk panelės.
2. Esamo Compose projekto kataloge per pertrauką vykdyk
   `docker compose exec -T panel ./cs backup`, tada `docker compose exec -T panel ./cs stop`.
   Išsaugok server/ kopiją su teisėmis. Naudok esamą projekto vardą ir Compose failus.
3. Iš paketo server/cstrike/ perkelk motd.txt, addons/amxmodx/plugins/pbu_modes.amxx
   ir scripting/pbu_modes.sma į atitinkamas esamo serverio vietas. Palygink vietinius
   pakeitimus. Trūkstamus pbu_dm.ini ir pbu_gg.ini įdėk į addons/amxmodx/configs/.
   Esamus sujunk išlaikydamas individualius nustatymus. DM įrašyk dm_random_gun 1,
   jei norima atsitiktinio ginklo kiekvieną atgimimą. 0 grąžina komandos ginklą.
   GunGame numatyti 25 lygiai, 3 nukovimai lygiui. Palik aktyvų profilį ir žemėlapių ciklus.
4. Patikrink, ar seni CSS, JS ir settings.py prijungimai neuždengia naujų failų.
   Išsaugok vietinius pakeitimus. Negrąžink +heartbeat ar +setmaster enable.
   Jeigu tarpininkas pateikia statinius failus, atnaujink juos iš paketo ui/.
   Palygink public.nginx su vietiniu, išsaugok vietines taisykles ir leisk ZIP bei SHA256 atsisiuntimą.
5. Vykdyk `docker compose up -d --no-build --pull never --force-recreate --wait panel public`.
   Jei naudojamas cs16-admin-proxy, vykdyk `docker restart cs16-admin-proxy`.
   Palik panelę privačią LAN ir VPN. Jei prieš atnaujinimą žaidimas veikė,
   vykdyk `docker compose exec -T panel ./cs start`.
6. Patikrink panelės prisijungimą, API, abu dialogus telefone, /live, /status ir
   /files/CS16-PBU.zip pagal client.sha256. Žurnale patikrink amxx plugins,
   PBU Modes 1.7 ir sv_lan. Su nauju klientu patikrink krovimo juostą ir MOTD.
   Esamiems klientams nukopijuok client/cstrike/resource/images į jų cstrike/resource/.
   Jei MOTD nuotrauka nerodoma, užfiksuok kliento versiją ir ekrano vaizdą.
7. Jei nepavyko, sustabdyk žaidimą, grąžink išsaugotus failus, ankstesnes
   atvaizdų žymas ir Compose nustatymus. Perkurk tas pačias dvi paslaugas,
   perkrauk tarpininką ir atkurk ankstesnę žaidimo būseną. Nenaudok down -v.
