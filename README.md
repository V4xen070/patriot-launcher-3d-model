# Patriot 3D models: PAC-2 and PAC-3 CRI launchers, AN/MPQ-53 radar (MIM-104 / HEMTT tractor + trailer)

Статичные декоративные 3D-модели: тягач с прицепом-пусковой установкой и тот же тягач с радаром. PBR-текстуры до 4K.
Static decorative game assets with PBR textures: GLB, USDZ, Blender. Outer shell only: no weapon internals, no functional simulation, not prepared for 3D printing.

Две пусковые на одном шасси: **PAC-2** (4 одиночных контейнера) и **PAC-3 CRI** (4 блока по 4 ракеты, всего 16). К обеим готовы анимации, см. ниже. Отдельно лежит советская **С-300ПС (5П85С)**, см. [ниже](#с-300пс-пусковая-5п85с-на-маз-543м--s-300ps-launcher-5p85s), и её станция наведения **5Н63С** с антенной 30Н6: это [лёгкая модель для Roblox](#5н63с-станция-подсвета-и-наведения--flap-lid-b-radar). Третья машина: **радар AN/MPQ-53** с тем же тягачом.

| PAC-2 | PAC-3 CRI | Радар AN/MPQ-53 |
|---|---|---|
| ![PAC-2](renders/01_hero_deployed.jpg) | ![PAC-3 CRI](renders/pac3_01_hero.jpg) | ![AN/MPQ-53](renders/radar_01_hero.jpg) |

Как делать новые машины: [инструкция](docs/MODEL_GUIDE.md), инструменты и образец в [`kit/`](kit).

Новая **С-400**: две пусковые и станция 92Н6 с анимациями и звуками, см. [ниже](#с-400-пусковые-5п85т2-и-51п6-станция-92н6--s-400-launchers-and-grave-stone-radar).

Новые **Искандер-М** и **Искандер-К** с анимациями и звуками, см. [ниже](#искандер-м-и-искандер-к--iskander-m-and-iskander-k-launchers).

Новый **M-SHORAD** на «Страйкере» с анимациями и звуками, см. [ниже](#m-shorad-на-страйкере--m-shorad-stryker).

Новый **ADATS** на «Брэдли» с анимациями и звуками, см. [ниже](#adats-на-брэдли--adats-bradley).

Новый бомбардировщик **B-1B Lancer** с анимациями, сбросом крылатых ракет и звуками, см. [ниже](#b-1b-lancer).

## Файлы PAC-2 / Files

| Файл | Что это | Размер |
|---|---|---|
| `models/Patriot_deployed_2K.glb` | боевое положение, текстуры 2K. **Начинайте с него** | 31 МБ |
| `models/Patriot_deployed_4K.glb` | боевое положение, текстуры 4K | 74 МБ |
| `models/Patriot_travel_2K.glb` | походное положение, текстуры 2K | 31 МБ |
| `models/Patriot_AAA.blend` | Blender 5.3, обе позы (сцены `Deployed` и `Travel`), текстуры внутри файла | 69 МБ |
| `models/Patriot_iPad.usdz` | просмотр на iPad / iPhone | 23 МБ |
| `models/Tractor_HEMTT.blend` | **только тягач**, основа для других машин, текстуры внутри файла | 29 МБ |
| `models/Tractor_HEMTT_2K.glb`, `models/Tractor_HEMTT_4K.glb` | только тягач для игры | 13 и 31 МБ |
| `textures/` | отдельные карты Color, Normal (OpenGL), Roughness, Metalness для всех вариантов | |
| `renders/` | рендеры: так модель должна выглядеть | |
| `docs/ANIMATION_PROMPT.md` | задание на анимации в Blender | |

### Прямые ссылки на скачивание / Direct downloads

- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Patriot_deployed_2K.glb
- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Patriot_deployed_4K.glb
- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Patriot_travel_2K.glb
- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Patriot_AAA.blend
- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Patriot_iPad.usdz
- Текстуры: `https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/textures/<имя файла>`, например https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/textures/cab_Color.jpg

## Анимации PAC-2 / Animations

![Launch](anim/stills/loading_day_1080.png)

Всё лежит в папке `anim/`. Начинайте с общего ролика: [`anim/video/presentation_PAC2.mp4`](anim/video/presentation_PAC2.mp4), 2 минуты 14 секунд, со звуком и подписями.

| Папка или файл | Что это |
|---|---|
| `anim/glb/` | движение для игры, одна анимация на файл: езда, повороты, торможение, развёртывание, сворачивание, поворот пусковых, слежение, работа на месте, пуски 1–4 и парный. `tractor_*` это отдельный тягач |
| `anim/roblox/` | спрайты дыма, огня и пыли 8×8, `launch_assets.glb`: ракета, вскрытый контейнер, куски крышки, камни |
| `anim/sounds/` | звуки к клипам, OGG |
| `anim/video/`, `anim/storyboards/` | ролик и раскадровка на каждый клип |
| `anim/stills/` | кадры для загрузочного экрана, день и ночь, 4K и 1080p |
| `anim/Patriot_Anim.blend`, `anim/Tractor_Anim.blend` | риг и все движения для Blender 5.3 |
| `anim/TIMELINE.md`, `anim/timeline.json` | время событий, скорости, где включать дым, звук и свет |
| `anim/REPORT.md` | что подтверждено видео, что сделано по смыслу, проверки и известные мелочи |
| `docs/SOURCES.md` | видео и записи, с которых всё снято, с таймкодами |

Формы, развёртки и текстуры исходной модели анимации не меняют. В Roblox Studio файлы анимаций **ещё не проверялись**.

## PAC-3 CRI

![PAC-3 CRI front](renders/pac3_08_front.jpg)

Шасси то же, что у PAC-2. Вместо четырёх одиночных контейнеров стоят четыре блока по 4 ракеты. У каждой ракеты своя крышка спереди и сзади: 16 + 16. Между блоками есть просветы.

| Файл | Что это | Размер |
|---|---|---|
| `models/Patriot_PAC3_CRI_deployed_2K.glb` | боевое положение, текстуры 2K. **Начинайте с него** | 32 МБ |
| `models/Patriot_PAC3_CRI_deployed_4K.glb` | боевое положение, текстуры 4K | 76 МБ |
| `models/Patriot_PAC3_CRI_travel_2K.glb` | походное положение, текстуры 2K | 32 МБ |
| `models/Patriot_PAC3_CRI.blend` | Blender 5.3, обе позы (сцены `Deployed` и `Travel`), текстуры внутри файла | 71 МБ |
| `models/Patriot_PAC3_CRI_iPad.usdz` | просмотр на iPad / iPhone | 24 МБ |
| `textures/canister_pac3_*.jpg` | карты блоков PAC-3, остальные текстуры общие с PAC-2 | 11 МБ |
| `renders/pac3_*.jpg` | 8 рендеров этого варианта | |

Прямые ссылки / Direct downloads:

- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Patriot_PAC3_CRI_deployed_2K.glb
- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Patriot_PAC3_CRI_deployed_4K.glb
- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Patriot_PAC3_CRI_travel_2K.glb
- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Patriot_PAC3_CRI.blend
- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Patriot_PAC3_CRI_iPad.usdz

### Анимации PAC-3 / Animations

Лежат в `anim/pac3/`, устроены так же, как у PAC-2. Начинайте с ролика [`anim/pac3/video/presentation_PAC3.mp4`](anim/pac3/video/presentation_PAC3.mp4).

| Папка или файл | Что это |
|---|---|
| `anim/pac3/glb/` | те же движения машины; `launch_11…launch_44`: пуск из каждой из 16 труб, `launch_pair` это две ракеты подряд |
| `anim/pac3/roblox/` | ракета PAC-3, вскрытый блок, крышки, колодка, камни; числа следа ракеты. Спрайты дыма общие, в `anim/roblox/` |
| `anim/pac3/sounds/` | звук пуска PAC-3. Звуки движения общие, в `anim/sounds/` |
| `anim/pac3/video/`, `anim/pac3/storyboards/` | ролики и раскадровки |
| `anim/pac3/Patriot_Anim.blend`, `Tractor_Anim.blend` | риг и движения для Blender 5.3 |
| `anim/pac3/TIMELINE.md`, `timeline.json` | время событий и настройки эффектов |
| `anim/pac3/REPORT.md` | что подтверждено видео, что принято, проверки |

**Если PAC-2 уже в Roblox**, всю машину заново загружать не нужно. От PAC-2 отличаются только:

- `Canister_PAC3` ×4 вместо `Canister` ×4 и их `*_Decals` (надписи уже в текстуре);
- `Launcher_PAC3`: опоры блоков и кабели, новый меш;
- `Launcher`: убраны старые кабели;
- четыре карты `canister_pac3_*`, материал `M_canister_pac3` для `Canister_PAC3` и `Launcher_PAC3`.

Остальные меши и текстуры совпадают полностью.

**CRI или MSE?** У CRI контейнеры собраны в блоки по четыре, на машине их 16. У PAC-3 MSE контейнеры одиночные, до 12 на машину. Здесь сделан CRI.

Что известно не до конца:

- Чёткого открытого фото боевых контейнеров CRI спереди найти не удалось. Отдельная крышка на каждую ракету подтверждается описанием программы PAC-3 и съёмкой пусков, а рамка и швы между крышками сделаны по расположению труб. Надписей на передних крышках нет.
- Опорные площадки под блоками подобраны по зазорам: на фото это место видно не полностью.
- Все четыре блока являются копиями одного меша, поэтому номера и бирки на них одинаковые.
- Мелкий текст, который не читается на фото, нарисован как неразборчивые строки.

## Радар AN/MPQ-53

![Radar antenna](renders/radar_04_cells.jpg)

Полуприцеп с радаром, сцепленный с нашим тягачом HEMTT: одна машина, расцеплять не нужно. Круг антенны набран из мелких ячеек. Они сделаны рельефом и цветом в отдельной текстуре, поэтому видны и вблизи, и с игровой камеры.

| Файл | Что это | Размер |
|---|---|---|
| `models/Radar_MPQ53_deployed_2K.glb` | боевое положение, с тягачом, текстуры 2K. **Начинайте с него** | 51 МБ |
| `models/Radar_MPQ53_deployed_4K.glb` | боевое положение, с тягачом, текстуры 4K | 86 МБ |
| `models/Radar_MPQ53_travel_2K.glb` | походное положение, с тягачом, текстуры 2K | 51 МБ |
| `models/Radar_MPQ53.blend` | Blender 5.3, обе позы (сцены `Deployed` и `Travel`), с тягачом, текстуры внутри файла | 91 МБ |
| `models/Radar_MPQ53_iPad.usdz` | просмотр на iPad / iPhone | 35 МБ |
| `models/Radar_MPQ53_trailer_only_deployed_2K.glb` | только прицеп с радаром, без тягача | 40 МБ |
| `textures/radar_*`, `textures/decals_radar_Color.png` | карты радара 4K, карты тягача и колёс общие с PAC-2 | 73 МБ |
| `textures/roblox/` | цветовые карты радара, тягача и колёс, где затенение щелей уже внесено в цвет: у `SurfaceAppearance` нет отдельного канала для него | 29 МБ |
| `renders/radar_*.jpg` | 10 рендеров | |

Прямые ссылки / Direct downloads:

- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Radar_MPQ53_deployed_2K.glb
- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Radar_MPQ53_deployed_4K.glb
- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Radar_MPQ53_travel_2K.glb
- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Radar_MPQ53.blend
- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Radar_MPQ53_iPad.usdz
- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Radar_MPQ53_trailer_only_deployed_2K.glb

В файлах 2K карты цвета и рельефа ячеек (`radar_array`) оставлены в 4K, иначе ячейки сливаются.

**Что двигается.** Подвижные части лежат отдельными мешами под пустышками, их точки вращения уже стоят на осях:

| Узел | Что двигает |
|---|---|
| `MPQ53_Root` | вся машина, внутри `Tractor_Root` и `Radar_Root` |
| `Radar_Azimuth` | поворот кунга вместе с антенной вокруг вертикальной оси |
| `Radar_Elevation` | подъём антенны из походного положения в боевое |
| `Radar_Outrigger_FL`, `_FR`, `_RL`, `_RR` | четыре опоры из деталей `RadarOut_*` |
| `Radar_Trailer_Stoplights`, `Radar_Trailer_Markers` | стоп-сигналы и габариты отдельно от корпуса, чтобы их можно было зажигать |
| `Radar_Mast` | мачта с двумя тарелками. На рендерах она стоит вертикально в обеих позах, можно удалить |

**Если тягач уже в Roblox**, заново загружать его не нужно. Отличается один меш, `Tractor_3`: седло поднято на 8 см, потому что прицеп радара стоит выше пусковой.

Что известно не до конца:

- Вид и пропорции сняты с рендеров, которые дал владелец репозитория. По открытым фото настоящего радара проверены общая форма и надписи.
- Мачта с двумя тарелками есть на этих рендерах, а на найденных фото настоящего радара её нет.
- Надписи на рендерах псевдояпонские, здесь они заменены английскими. Мелкий текст табличек не читается и нарисован условно, номерной знак тоже условный.
- Колёса прицепа взяты от пусковой установки: рисунок протектора немного другой, чем на рендерах.

## Анимации радара / Radar animations

![Radar](anim/radar/stills/radar_day_1080.jpg)

Всё лежит в папке `anim/radar/`. Начинайте с общего ролика: [`presentation_MPQ53.mp4`](anim/radar/video/presentation_MPQ53.mp4), 1 мин 24 с, со звуком и подписями. Радар и тягач во всех клипах сцеплены.

| Папка или файл | Что это |
|---|---|
| `anim/radar/glb/` | движение для игры, одна анимация на файл: езда, повороты, торможение со стоп-сигналами, развёртывание, сворачивание, поворот кунга с антенной, слежение за целью |
| `anim/radar/sounds/` | звуки к клипам, OGG |
| `anim/radar/video/`, `anim/radar/storyboards/` | ролики и раскадровки |
| `anim/radar/Radar_Anim.blend` | риг и все движения для Blender 5.3 |
| `anim/radar/TIMELINE.md`, `anim/radar/timeline.json` | время событий, скорости, точки вращения, когда включать огни |
| `anim/radar/REPORT.md` | что подтверждено видео, что допущение, проверки |

Файлы `glb/` без текстур: имена деталей и материалов те же, что в `models/Radar_MPQ53_*.glb`. В Roblox Studio файлы **ещё не проверялись**.

## С-300ПС: пусковая 5П85С на МАЗ-543М / S-300PS launcher (5P85S)

![5П85С](renders/s300ps_01_hero.jpg)

Ранняя С-300 с четырьмя трубами под ракету 5В55Р, советская и российская тёмно-зелёная машина без номеров и эмблем. Форма сверена с семью настоящими фото, для шести подобрана камера и модель накладывалась поверх снимка. Источники и что с какого фото взято: [`docs/S300_REFERENCES.md`](docs/S300_REFERENCES.md).

| Файл | Что это | Размер |
|---|---|---|
| `models/S300PS_deployed_2K.glb` | трубы подняты, опоры опущены, текстуры 2K. **Начинайте с него** | 31 МБ |
| `models/S300PS_deployed_4K.glb` | то же, текстуры 4K | 87 МБ |
| `models/S300PS_travel_2K.glb` | трубы уложены, текстуры 2K | 31 МБ |
| `models/S300PS.blend` | Blender 5.3, сцены `Deployed` и `Travel`, текстуры внутри файла | 84 МБ |
| `models/S300PS_iPad.usdz` | просмотр на iPad / iPhone | 33 МБ |
| `textures/s300ps_*` | карты 4K: Color, Normal (OpenGL), Roughness, Metalness | |
| `textures/s300ps_tube_parade_Color.jpg` | парадная окраска труб: серые целиком, крышки красные. Сетка и остальные карты те же | |
| `renders/s300ps_*` | рендеры | |
| `s300/scripts/` | как модель построена: форма, текстуры, выгрузка, проверки | |

- Метры, 1 единица = 1 м. Центр машины в начале координат, колёса на нулевой высоте.
- 234 тыс. треугольников с учётом копий, 44 деталей, 30 разных сеток. **Не больше 16 029 треугольников на сетку**, один материал на сетку, UV у всех, вырожденных граней нет.
- Трубы (4) и колёса (8) это копии одной сетки: переиспользуйте их.

| Материал | Детали | Текстуры |
|---|---|---|
| `M_cab` | `Cab`, `Hood`, `Grille`, `Bumper`, `Antenna` | `s300ps_cab_*` |
| `M_f3s` | `F3S`, `F3S_Gear` | `s300ps_f3s_*` |
| `M_chassis` | `Frame`, `Deck`, `Deck_Gear`, `Jack_*` | `s300ps_chassis_*` |
| `M_boom` | `Boom`, `Boom_Rig`, `Lift_Cyl`, `Lift_Rod` | `s300ps_boom_*` |
| `M_tube` | `Tube_1` … `Tube_4` и крышки `Tube_*_Cap` | `s300ps_tube_*` |
| `M_wheel` | `Wheel_01` … `Wheel_08`, `Hub_*` | `s300ps_wheel_*` |
| `M_glass`, `M_lens` | `Cab_Glass`, `Lamp_Glass` | без текстур, только цвет и прозрачность |

Готово к анимации: стрела вращается вокруг своего центра вместе с трубами, крышки, опоры, колёса и ступицы сделаны отдельными деталями. Самих анимаций пока нет.

### Лёгкая 5П85С для Roblox / Roblox version

![Лёгкая 5П85С](renders/s300ps_roblox_01_hero.jpg)

Та же машина на **110 тысяч треугольников вместо 234 тысяч**, мелкий рельеф запечён в карты с подробной модели. Контейнеры серые целиком, с отблеском металла и чёрными трафаретами, крышки красные: так они стоят на пусковых в парке «Патриот» и на параде.

| Надписи | Крышки | Поход, вид сверху | Поход |
|---|---|---|---|
| ![Надписи](renders/s300ps_roblox_05_marks.jpg) | ![Крышки](renders/s300ps_roblox_06_caps.jpg) | ![Вид сверху](renders/s300ps_roblox_09_top_travel.jpg) | ![Поход](renders/s300ps_roblox_02_travel.jpg) |

| Файл | Что это | Размер |
|---|---|---|
| `models/S300PS_Roblox_deployed_2K.glb` | трубы подняты, опоры опущены, текстуры 2K. **Начинайте с него** | 18 МБ |
| `models/S300PS_Roblox_deployed_1K.glb` | то же, текстуры 1K | 8 МБ |
| `models/S300PS_Roblox_travel_2K.glb` | трубы уложены, текстуры 2K | 18 МБ |
| `models/S300PS_Roblox.blend` | Blender 5.3, сцены `Deployed` и `Travel`, текстуры внутри файла | 17 МБ |
| `textures/s300ps_roblox/2K`, `/1K` | отдельные карты `5p85s_*`: Color, Normal (OpenGL), Roughness, Metalness | |
| `renders/s300ps_roblox_*` | рендеры лёгкой модели | |

- 110 324 треугольника с учётом копий, 36 деталей, 29 разных сеток. **Не больше 8 921 треугольника на сетку**, один материал на сетку, UV у всех, вырожденных граней нет.
- Детали и их центры те же, что у подробной: `Boom` поворачивается на 90° вместе с трубами, `Tube_*_Cap`, `Jack_*`, `Lift_*` и колёса отдельно. На всём подъёме трубы и крышки не задевают кабину, отсек и шасси.
- Материалы: `M_5P85S_cab`, `_f3s`, `_chassis`, `_boom`, `_tube`, `_wheel`. Колёса общие со станцией 5Н63С, текстура `5n63s_wheel_*` и `5p85s_wheel_*` одна и та же: в игре хватит одной.
- Все четыре трубы делят одну текстуру, поэтому номер на них одинаковый.

### Анимации С-300ПС и 5Н63С / Animations

Начинайте с роликов: [`presentation_S300PS.mp4`](s300/anim/video/presentation_S300PS.mp4) (пуск и движение пусковой) и [`presentation_5N63S.mp4`](s300/anim/video/presentation_5N63S.mp4) (станция).

| Папка | Что внутри |
|---|---|
| `s300/anim/glb/` | пусковая: пуск из каждой трубы, залп, езда, повороты, торможение, опоры и подъём контейнеров |
| `s300/anim/glb63/` | станция: езда, развёртывание, поворот антенны, поиск |
| `s300/anim/roblox/` | ракета 5В55Р, куски крышки, открытая труба, чёрный выброс, путь ракеты. Белый дым, огонь и пыль общие с Patriot, `anim/roblox/` |
| `s300/anim/sounds/` | звуки, OGG |
| `s300/anim/video/`, `storyboards/` | ролики и раскадровки |
| `s300/anim/TIMELINE.md` | время событий и числа для игры |
| `s300/anim/REPORT.md` | что подтверждено видео, а что принято на глаз |

## 5Н63С: станция подсвета и наведения / Flap Lid B radar

![5Н63С](renders/5n63s_01_hero.jpg)

Машина, которая наводит ракеты С-300ПС: поворотная кабина с плоской антенной 30Н6 на том же МАЗ-543М, за ней кабина управления, за кабиной водителя энергоблок и раздвижная мачта. Модель лёгкая, сразу под Roblox: **около 100 тысяч треугольников на всю машину**, мелкий рельеф запечён в карты. Больше всего деталей у антенны, у неё отдельная текстура. Источники: [`docs/S300_REFERENCES.md`](docs/S300_REFERENCES.md).

| Лицо антенны | Тыльная сторона | Вид сверху | Поход |
|---|---|---|---|
| ![Лицо антенны](renders/5n63s_09_face.jpg) | ![Тыльная сторона](renders/5n63s_05_array.jpg) | ![Вид сверху](renders/5n63s_07_top.jpg) | ![Поход](renders/5n63s_02_travel.jpg) |

| Файл | Что это | Размер |
|---|---|---|
| `models/5N63S_Roblox_deployed_2K.glb` | антенна и мачта подняты, опоры опущены, текстуры 2K. **Начинайте с него** | 18 МБ |
| `models/5N63S_Roblox_deployed_1K.glb` | то же, текстуры 1K | 8 МБ |
| `models/5N63S_Roblox_travel_2K.glb` | походное положение, текстуры 2K | 18 МБ |
| `models/5N63S_Roblox.blend` | Blender 5.3, сцены `Deployed` и `Travel`, текстуры внутри файла | 17 МБ |
| `textures/5n63s_roblox/2K`, `/1K` | отдельные карты: Color, Normal (OpenGL), Roughness, Metalness | |
| `renders/5n63s_*` | рендеры лёгкой модели | |

- Метры, 1 единица = 1 м. Центр машины в начале координат, колёса на нулевой высоте.
- 98 820 треугольников с учётом копий, 45 деталей, 38 разных сеток. **Не больше 8 914 треугольников на сетку**, один материал на сетку, UV у всех, вырожденных граней нет. Восемь колёс это копии одной сетки.
- Каждый GLB меньше 20 МБ, то есть проходит и через Open Cloud.

| Материал | Детали | Текстуры |
|---|---|---|
| `M_5N63S_array` | `Radar_Array`, `Strut_*`, `Stay_*` | `5n63s_array_*` |
| `M_5N63S_radar` | `Radar_Cabin`, `Feed` | `5n63s_radar_*` |
| `M_5N63S_control` | `Control_Cabin`, `Whip_*` | `5n63s_control_*` |
| `M_5N63S_cab` | `Cab`, `Hood`, `Grille`, `Bumper`, `Antenna`, `Power`, `Lid_*`, `Mast_*` | `5n63s_cab_*` |
| `M_5N63S_chassis` | `Frame`, `Chassis_Gear`, `Jack_*` | `5n63s_chassis_*` |
| `M_5N63S_wheel` | `Wheel_01` … `Wheel_08` | `5n63s_wheel_*` |
| `M_glass`, `M_lens` | `Cab_Glass`, `Lamp_Glass` | без текстур, только цвет и прозрачность |

Что двигается, у каждой детали центр стоит в её шарнире:

| Деталь | Движение |
|---|---|
| `Radar_Cabin` | поворот вокруг вертикальной оси на полный круг, вместе с ней едут антенна, подкосы, тяги и облучатель |
| `Radar_Array` | подъём на 58° вокруг переднего края |
| `Strut_*`, `Stay_*` | подкосы и тяги, следуют за антенной. Точные положения в обеих позах есть в файлах |
| `Feed` | облучатель на крыше, в походе уходит вниз на 0,8 м |
| `Mast_1` … `Mast_4` | колена мачты выдвигаются вверх |
| `Lid_1`, `Lid_2` | крышки энергоблока открываются на 118° |
| `Jack_*` | опоры опускаются на 0,5 м |

`Mast_Whip` (антенна на мачте) есть только в рабочем файле.

## С-400: пусковые 5П85Т2 и 51П6, станция 92Н6 / S-400 launchers and Grave Stone radar

![5П85Т2](renders/s400_5p85t2_01_travel.jpg)

Три лёгкие машины сразу под Roblox, до 104 тысяч треугольников каждая. Русские, без номеров и эмблем. Мелкий рельеф запечён в карты с подробных моделей.

| Машина | Что это | Треугольников | Деталей | Самая тяжёлая сетка |
|---|---|---|---|---|
| **5П85Т2** | пусковая на полуприцепе, тягач БАЗ-64022 | 103 820 | 40 | 9 803 |
| **51П6** | пусковая на шасси МЗКТ-7930 | 86 074 | 31 | 8 777 |
| **92Н6** | станция наведения на том же МЗКТ-7930 | 74 494 | 39 | 8 777 |

| 5П85Т2, контейнеры подняты | 51П6, поход | 92Н6, антенна поднята |
|---|---|---|
| ![5П85Т2](renders/s400_5p85t2_02_deployed.jpg) | ![51П6](renders/s400_51p6_01_travel.jpg) | ![92Н6](renders/s400_92n6_01_deployed.jpg) |

| Файл | Что это |
|---|---|
| `models/S400_*_Roblox_deployed_2K.glb` | боевое положение, текстуры 2K. **Начинайте с него** |
| `models/S400_*_Roblox_deployed_1K.glb` | то же, текстуры 1K |
| `models/S400_*_Roblox_travel_2K.glb` | походное положение, текстуры 2K |
| `models/S400_*_Roblox.blend` | Blender 5.3, сцены `Deployed` и `Travel`, текстуры внутри файла |
| `textures/s400_roblox/2K`, `/1K` | отдельные карты: Color, Normal (OpenGL), Roughness, Metalness |
| `renders/s400_*` | рендеры |
| `s400/scripts/` | как модели построены |

- Метры, 1 единица = 1 м, вперёд по X. Один материал на сетку, UV у всех, вырожденных граней нет.
- Контейнеры серые. Вариант целиком зелёный: замените цвет контейнеров на `s400_tube_Color_green.jpg`, остальные карты те же.
- У 51П6 и 92Н6 общие кабина и колёса, у обеих пусковых общие контейнеры: в игре хватит одного набора текстур.
- Каждый GLB меньше 20 МБ, проходит и через Open Cloud.

### Анимации С-400 / Animations

Начинайте с ролика [`presentation_S400.mp4`](s400/anim/video/presentation_S400.mp4).

| Папка | Что внутри |
|---|---|
| `s400/anim/glb/5P85T2/`, `glb/51P6/` | пуск из каждого контейнера, залп, езда, повороты, торможение, опоры и подъём контейнеров |
| `s400/anim/glb/92N6/` | станция: езда, развёртывание, поворот антенны, поиск |
| `s400/anim/roblox/` | ракета, куски крышки, открытый контейнер, путь ракеты. Дым, огонь и пыль общие с Patriot, `anim/roblox/` |
| `s400/anim/sounds/` | звуки из настоящих записей С-400, OGG |
| `s400/anim/video/` | ролик |
| `s400/anim/TIMELINE.md` | время событий и числа для игры |
| `s400/anim/REPORT.md` | что подтверждено видео, а что принято на глаз |

## Искандер-М и Искандер-К / Iskander-M and Iskander-K launchers

![Искандер-М](renders/iskander_m_01_deployed.jpg)

Две лёгкие машины сразу под Roblox, до 78 тысяч треугольников каждая. Русские, без номеров и эмблем. Мелкий рельеф запечён в карты с подробных моделей.

| Машина | Что это | Треугольников | Деталей | Самая тяжёлая сетка |
|---|---|---|---|---|
| **Искандер-М**, 9П78-1 | две баллистические ракеты 9М723 открыто на стрелах | 73 607 | 45 | 9 816 |
| **Искандер-К**, 9П701 | две крылатые ракеты в контейнерах с крышкой | 77 802 | 40 | 9 816 |

| Искандер-М, поход | Искандер-К, боевое положение | Искандер-К, поход |
|---|---|---|
| ![Искандер-М](renders/iskander_m_02_travel.jpg) | ![Искандер-К](renders/iskander_k_01_deployed.jpg) | ![Искандер-К](renders/iskander_k_02_travel.jpg) |

| Файл | Что это |
|---|---|
| `models/Iskander_*_Roblox_deployed_2K.glb` | боевое положение, текстуры 2K. **Начинайте с него** |
| `models/Iskander_*_Roblox_deployed_1K.glb` | то же, текстуры 1K |
| `models/Iskander_*_Roblox_travel_2K.glb` | походное положение, текстуры 2K |
| `models/Iskander_*_Roblox.blend` | Blender 5.3, сцены `Deployed` и `Travel`, текстуры внутри файла |
| `textures/iskander_roblox/2K`, `/1K` | отдельные карты: Color, Normal (OpenGL), Roughness, Metalness |
| `renders/iskander_*` | рендеры |
| `iskander/scripts/` | как модели построены |

- Метры, 1 единица = 1 м, вперёд по X. Один материал на сетку, UV у всех.
- Корпус, крыша, кабина и колёса у обеих общие, а кабина и колёса те же, что у 51П6 и 92Н6: в игре хватит одного набора текстур.
- Створки крыши, двери, стрелы, опоры, а у К ещё и крышки контейнеров стоят отдельными деталями с осями на своих петлях.

### Анимации «Искандера» / Animations

Начинайте с ролика [`presentation_Iskander.mp4`](iskander/anim/video/presentation_Iskander.mp4).

| Папка | Что внутри |
|---|---|
| `iskander/anim/glb/9P78/` | Искандер-М: пуск левой и правой ракеты, два пуска подряд, езда, повороты, торможение, развёртывание, сворачивание после пуска |
| `iskander/anim/glb/9P701/` | Искандер-К: то же и крышка контейнера |
| `iskander/anim/roblox/` | ракеты, половины хомутов, камни, путь ракеты. Дым, огонь и пыль общие с Patriot, `anim/roblox/` |
| `iskander/anim/sounds/` | звуки из настоящих записей «Искандера», OGG |
| `iskander/anim/video/` | ролик |
| `iskander/anim/TIMELINE.md` | время событий и числа для игры |
| `iskander/anim/REPORT.md` | что подтверждено видео, а что принято на глаз |

## M-SHORAD на «Страйкере» / M-SHORAD Stryker

![M-SHORAD](renders/mshorad_01_combat.jpg)

Лёгкая машина сразу под Roblox: корпус Stryker A1 8×8, башня с пушкой 30 мм, контейнер на четыре «Стингера» справа, две ракеты «Хеллфайр» слева, четыре радара. Без номеров частей и эмблем. Мелкий рельеф запечён в карты с подробной модели.

88 815 треугольников, 33 детали, самая тяжёлая 15 377. Пять материалов.

| Поход | Корма | Камера сверху |
|---|---|---|
| ![M-SHORAD](renders/mshorad_02_travel.jpg) | ![M-SHORAD](renders/mshorad_03_rear.jpg) | ![M-SHORAD](renders/mshorad_04_top.jpg) |

| Файл | Что это |
|---|---|
| `models/MSHORAD_Roblox_deployed_2K.glb` | башня поднята к стрельбе, текстуры 2K. **Начинайте с него** |
| `models/MSHORAD_Roblox_deployed_1K.glb` | то же, текстуры 1K |
| `models/MSHORAD_Roblox_travel_2K.glb` | походное положение, текстуры 2K |
| `models/MSHORAD_Roblox.blend` | Blender 5.3, сцены `Deployed` и `Travel`, текстуры внутри файла |
| `textures/mshorad_roblox/2K`, `/1K` | отдельные карты: Color, Normal (OpenGL), Roughness, Metalness |
| `renders/mshorad_*` | рендеры |
| `mshorad/scripts/` | как модель построена |
| `docs/MSHORAD_REFERENCES.md` | фото и видео, по которым сделано |

- Метры, 1 единица = 1 м, вперёд по X. Один материал на сетку, UV у всех.
- Башня, пушка, ствол, контейнер, левая пусковая, прицел, люки, аппарель и колёса стоят отдельными деталями с осями на своих шарнирах.
- `StingerFins` в покое скрыта внутри трубы, показывать её не нужно.

### Анимации M-SHORAD / Animations

Пуска ракет в этом наборе нет. Начинайте с ролика [`presentation_MSHORAD.mp4`](mshorad/anim/video/presentation_MSHORAD.mp4).

| Папка | Что внутри |
|---|---|
| `mshorad/anim/glb/MSHORAD/` | езда, повороты, торможение, холостой ход, башня, обзор, подъём пушки и пусковых, очередь, люки и аппарель |
| `mshorad/anim/sounds/` | звуки из настоящих записей, OGG |
| `mshorad/anim/TIMELINE.md` | время событий и числа для игры |
| `mshorad/anim/REPORT.md` | что подтверждено видео, а что принято на глаз |

## ADATS на «Брэдли» / ADATS Bradley

![ADATS](renders/adats_01_combat.jpg)

Опытная американская машина конца 1980-х: шасси M3 Bradley, два пакета по четыре трубы, прицельная головка, 25-мм пушка и вращающаяся антенна. Лёгкая, сразу под Roblox. Без номеров частей и эмблем. Мелкий рельеф запечён в карты с подробной модели.

108 297 треугольников, 29 деталей, 4 материала, самая большая сетка 19 270.

| Поход | Корма | Камера сверху |
|---|---|---|
| ![ADATS](renders/adats_02_travel.jpg) | ![ADATS](renders/adats_03_rear.jpg) | ![ADATS](renders/adats_04_top.jpg) |

| Файл | Что это |
|---|---|
| `models/ADATS_Roblox_deployed_2K.glb` | башня повёрнута, пакеты подняты, текстуры 2K. **Начинайте с него** |
| `models/ADATS_Roblox_deployed_1K.glb` | то же, текстуры 1K |
| `models/ADATS_Roblox_travel_2K.glb` | походное положение, текстуры 2K |
| `models/ADATS_track_phases.glb` | гусеницы в четырёх положениях, чтобы звенья бежали в игре |
| `models/ADATS_Roblox.blend` | Blender 5.3, сцены `Deployed` и `Travel`, текстуры внутри файла |
| `textures/adats_roblox/2K`, `/1K` | отдельные карты: Color, Normal (OpenGL), Roughness, Metalness |
| `renders/adats_*` | рендеры |
| `adats/scripts/` | как модель построена |
| `docs/ADATS_REFERENCES.md` | фото и видео, по которым сделано |

- Метры, 1 единица = 1 м, вперёд по X. Один материал на сетку, UV у всех.
- Башня, пакеты, пушка, ствол, прицельная головка, антенна, люк водителя, аппарель, катки, звёздочки и ленивцы стоят отдельными деталями с осями на своих шарнирах.
- Снимка этой машины сзади не нашлось: корма сделана по обычным «Брэдли».

### Анимации ADATS / Animations

Начинайте с ролика [`presentation_ADATS.mp4`](adats/anim/video/presentation_ADATS.mp4). Пуска ракет в этом наборе нет.

| Папка | Что внутри |
|---|---|
| `adats/anim/glb/ADATS/` | езда, повороты, разворот на месте, торможение, холостой ход, антенна, башня, обзор, подъём пакетов, очередь пушки, люк и аппарель |
| `adats/anim/sounds/` | звуки из настоящих записей «Брэдли», OGG |
| `adats/anim/TIMELINE.md` | время событий, числа для игры и как крутить гусеницы |
| `adats/anim/REPORT.md` | что подтверждено видео, а что принято на глаз |

## B-1B Lancer

![B-1B](renders/b1b_01_flight.jpg)

Американский бомбардировщик с поворотным крылом и тремя отсеками под крылатые ракеты. Лёгкий, сразу под Roblox. Без номеров, эмблем и рисунков на борту.

98 253 треугольника, 75 деталей, 7 материалов, самая большая сетка 11 612. Отдельная крылатая ракета: 10 316 треугольников, 4 детали, своя карта; киль и крылья раскрываются.

| Закрылки и воздушный тормоз | Крылатая ракета |
|---|---|
| ![B-1B](renders/b1b_06_flaps.jpg) | ![B-1B](renders/b1b_07_missile.jpg) |

| Стоянка | Открытые отсеки | Камера сверху |
|---|---|---|
| ![B-1B](renders/b1b_02_ground.jpg) | ![B-1B](renders/b1b_03_bays.jpg) | ![B-1B](renders/b1b_04_top.jpg) |

| Ракета после сброса | Хвост и рули | Обшивка вблизи |
|---|---|---|
| ![B-1B](renders/b1b_05_launch.jpg) | ![B-1B](renders/b1b_09_tail.jpg) | ![B-1B](renders/b1b_10_skin.jpg) |

| Файл | Что это |
|---|---|
| `models/B1B_Roblox_ground_2K.glb` | на стоянке, шасси выпущено, текстуры 2K. **Начинайте с него** |
| `models/B1B_Roblox_ground_1K.glb` | то же, текстуры 1K |
| `models/B1B_Roblox_flight_2K.glb` | в полёте, отсеки открыты, текстуры 2K |
| `models/B1B_Missile_2K.glb`, `_1K` | отдельная подробная ракета, киль и крылья раскрыты |
| `models/B1B_Roblox.blend` | Blender 5.3, сцены `Travel` (стоянка) и `Deployed` (полёт), текстуры внутри файла |
| `textures/b1b_roblox/2K`, `/1K` | отдельные карты: Color, Normal (OpenGL), Roughness, Metalness |
| `renders/b1b_*` | картинки |
| `b1b/scripts/` | как модель построена |
| `docs/B1B_REFERENCES.md` | фото и видео, по которым сделано |

- Метры, 1 единица = 1 м, вперёд по X. Длина 44,5 м, это около 159 studs.
- Крылья, предкрылки, закрылки, интерцепторы, стабилизатор, руль, шасси, створки, барабаны, сопла и 24 ракеты стоят отдельными деталями с осями на своих шарнирах.
- На барабанах стоят 24 облегчённые ракеты по 704 треугольника с той же окраской, чтобы самолёт укладывался в 100 тысяч. После сброса игра показывает вместо них подробную.
- Чёткого снимка внутри отсеков не нашлось: стенки и барабан сделаны просто.

### Анимации B-1B / Animations

Начинайте с ролика [`presentation_B1B.mp4`](b1b/anim/video/presentation_B1B.mp4). В нём ещё прежняя модель: закрылки, ракета и окраска с тех пор переделаны, движения те же.

| Папка | Что внутри |
|---|---|
| `b1b/anim/glb/B1B/` | руление, проверка рулей, взлёт, полёт, виражи, поворот крыла, сброс одной, трёх и всех 24 ракет, заход, посадка |
| `b1b/anim/sounds/` | звуки, OGG; двигатели и форсаж с настоящих роликов B-1B |
| `b1b/anim/roblox/B1BFlight.lua` | путь самолёта на взлёте и посадке, моменты сброса, дуга ракеты, форсаж |
| `b1b/anim/textures/b1_flame.png` | факел форсажа |
| `b1b/anim/TIMELINE.md` | время событий и числа для игры |
| `b1b/anim/REPORT.md` | что подтверждено видео, а что принято на глаз |

## Тягач отдельно

![Tractor](renders/09_tractor.jpg)

Длина 9 м, около 265 тыс. треугольников с учётом копий, 17 уникальных мешей. Центр модели в начале координат, колёса на нулевой высоте. Номера и таблички лежат в отдельных мешах `Cab_Decals` и `Tractor_Decals`: для другой машины их можно скрыть или заменить.

## Технические данные / Specs

- Метры, 1 единица = 1 м. Длина 17,7 м. В GLB ось Y вверх, в Blender ось Z вверх.
- PAC-2: около 510 тыс. треугольников в сцене с учётом копий, 44 уникальных меша. PAC-3 CRI: около 544 тыс., тоже 44 меша. Радар с тягачом: около 537 тыс., 52 меша, длина 18 м. **Не больше 19 461 треугольника на меш.**
- Один материал на меш, у всех мешей есть UV.
- Блоки, колёса, ступицы и опоры повторяются: это копии одного меша. Переиспользуйте их, не дублируйте геометрию.

| Материал | Меши | Текстуры |
|---|---|---|
| `M_cab` | `Cab_1`, `Cab_2` | `cab_*` 4K |
| `M_tractor` | `Tractor_1` … `Tractor_4` | `tractor_*` 4K |
| `M_trailer_a` | `Trailer_1`, `Trailer_2` | `trailer_a_*` 4K |
| `M_trailer_b` | `Trailer_Rear_1`, `Trailer_Rear_2` | `trailer_b_*` 4K |
| `M_launch` | `Launcher`, `Turntable`, `Mast`, `Genset`, `Cyl_*`, `Hoses_*` | `launch_*` 4K |
| `M_canister` (PAC-2) | `Canister` ×4 | `canister_*` 4K |
| `M_canister_pac3` (PAC-3) | `Canister_PAC3` ×4, `Launcher_PAC3` | `canister_pac3_*` 4K |
| `M_wheel` | `Wheel` ×14, `Hub_*` | `wheel_*` 2K |
| `M_outrig` | `Out_*` (по 4 копии) | `outrig_*` 2K |
| `M_radar_trl_a` | `Radar_Trailer_1`, `Radar_Trailer_2` | `radar_trl_a_*` 4K |
| `M_radar_trl_b` | `Radar_Trailer_Rear_*`, `Radar_Trailer_Stoplights`, `_Markers`, `_Reflectors` | `radar_trl_b_*` 4K |
| `M_radar_shl_a` | `Shelter_1`, `Shelter_2` | `radar_shl_a_*` 4K |
| `M_radar_shl_b` | `Shelter_Rear_1`, `Shelter_Rear_2` | `radar_shl_b_*` 4K |
| `M_radar_antenna` | `Antenna_1`, `Antenna_2` | `radar_antenna_*` 4K |
| `M_radar_array` | `Antenna_Array` | `radar_array_*` 4K |
| `M_radar_parts` | `Radar_Mast`, `Lift_*`, `RadarOut_*` (по 4 копии) | `radar_parts_*` 4K |
| `M_decals_radar` | `Shelter_Decals`, `Radar_Trailer_Decals` | `decals_radar_Color.png`, с альфа-каналом |
| `M_decals` | `*_Decals` | `decals_Color.png`, с альфа-каналом |
| `M_grating` | `Tractor_Mesh`, `Trailer_Mesh` | `grating_Color.png`, с альфа-каналом |
| `M_glass`, `M_lamp_*` | `Cab_Glass`, `*_Lamps*` | без текстур, только цвет и прозрачность |

## Roblox Studio

В самой Roblox Studio модель **ещё не проверялась**.

1. Импортировать `models/Patriot_deployed_2K.glb`, `models/Patriot_PAC3_CRI_deployed_2K.glb`, `models/Radar_MPQ53_deployed_2K.glb` или `models/5N63S_Roblox_deployed_2K.glb` через **Import 3D**. Не объединять меши (Merge Meshes выключен): иначе будет превышен лимит 20 000 треугольников на меш.
2. Масштаб: при импорте выбрать метры (Scale Unit). При 1 stud ≈ 0,28 м длина машины около 63 studs.
3. Если текстуры не подхватились, добавить `SurfaceAppearance` и назначить карты из `textures/` по таблице выше.
4. Для `*_Decals` и `*_Mesh` поставить `SurfaceAppearance.AlphaMode = Transparency`. Для `Cab_Glass` задать `Transparency` ≈ 0,8.
5. Для сеток `*_Mesh` включить `DoubleSided`. Для всей модели: `Anchored = true`, `RenderFidelity = Precise`.
6. Через Open Cloud Assets API один файл не может быть больше 20 МБ, поэтому GLB нужно делить по материалам. API публикации места не обновляет `SurfaceAppearance`.

Не упрощать геометрию, не менять UV и текстуры.

## Известные недостатки / Known issues

- 8 вырожденных треугольников на всю модель, на вид не влияют.
- Рисунок ячеек в фарах упрощён, передние колёса стоят прямо.
- USDZ не проверялся на настоящем iPad.
- С-300ПС, подробная и лёгкая, в Roblox Studio не проверялась. На бортах машины нет мелких белых трафаретов: на фото они неразборчивы.
- С-400, все три машины, в Roblox Studio не проверялись. Что сделано по родственным машинам, а не по фото, перечислено в `s400/anim/REPORT.md`.
- «Искандер», обе машины, в Roblox Studio не проверялся. Что принято на глаз, перечислено в `iskander/anim/REPORT.md`.
- M-SHORAD и ADATS в Roblox Studio не проверялись. Что принято на глаз, перечислено в `mshorad/anim/REPORT.md` и `adats/anim/REPORT.md`.
- B-1B в Roblox Studio не проверялся. Что принято на глаз, перечислено в `b1b/anim/REPORT.md`.
- 5Н63С в Roblox Studio не проверялась. Подробной версии с текстурами 4K пока нет.
- У радара в 4K-файлах карты Roughness, Metalness и AO уменьшены до 2K, чтобы файл прошёл по лимиту GitHub 100 МБ. Полные карты лежат в `textures/`.
