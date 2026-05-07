# Magnetitega kera STL-id

See projekt sisaldab kliendiga jagamiseks ette valmistatud STL-faile magnetitega kinnituva eemaldatava sektoriga kera jaoks.

## Failid

Valmis prinditavad failid asuvad kaustas `modified_stl/`:

- `kera_poolkera_taielik.stl` - alumine täiuslik poolkera, ilma magnetiaukudeta.
- `kera_poolkera_sektoripuuduga_magnetipesad_15_2x1_2.stl` - ülemine poolkera, millest on sektor puudu; sektoriga kokkupuutepindadel on magnetipesad.
- `kera_kaheksandik_magnetipesad_15_2x1_2.stl` - eemaldatav kaheksandiksektor sobivate magnetipesadega.
- `manifest.json` - mõõdud ja ekspordi kontrollinfo.

## Mõõdud

- Magnetipesa diameeter: `15.2 mm`
- Magnetipesa sügavus: `1.2 mm`
- Poolkerade lõike- ja liimipind: `z=0`
- Magnetipesad on ainult sektori kinnitamiseks tasapindadel `x=0` ja `y=0`
- Poolkerade vahele magnetipesasid ei tehtud, sest need pooled on mõeldud liimimiseks

Pärast alumise ja ülemise poolkera liimimist jääb väliskuju täiskeraks. Eemaldatav sektor kinnitub magnetitega oma kohale.

## Kontroll

Kõik eksporditud STL-id kontrolliti pärast loomist üle:

- watertight: jah
- üks ühendatud keha: jah
- magnetipesade kontrollitud ekvivalentdiameeter: umbes `15.197 mm`

`modify_sphere_stls.py` on kasutatud genereerimisskript, mis dokumenteerib lõike- ja magnetipesade loogika.
