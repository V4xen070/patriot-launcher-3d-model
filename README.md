# Patriot launcher 3D model: PAC-2 and PAC-3 CRI (MIM-104 / HEMTT tractor + trailer)

Статичная декоративная 3D-модель тягача с прицепом-пусковой установкой, PBR-текстуры до 4K.
Static decorative game asset with PBR textures: GLB, USDZ, Blender. Outer shell only: no weapon internals, no functional simulation, not prepared for 3D printing.

Два варианта на одном шасси: **PAC-2** (4 одиночных контейнера) и **PAC-3 CRI** (4 блока по 4 ракеты, всего 16). К обоим готовы анимации, см. ниже.

| PAC-2 | PAC-3 CRI |
|---|---|
| ![PAC-2](renders/01_hero_deployed.jpg) | ![PAC-3 CRI](renders/pac3_01_hero.jpg) |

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

## Тягач отдельно

![Tractor](renders/09_tractor.jpg)

Длина 9 м, около 265 тыс. треугольников с учётом копий, 17 уникальных мешей. Центр модели в начале координат, колёса на нулевой высоте. Номера и таблички лежат в отдельных мешах `Cab_Decals` и `Tractor_Decals`: для другой машины их можно скрыть или заменить.

## Технические данные / Specs

- Метры, 1 единица = 1 м. Длина 17,7 м. В GLB ось Y вверх, в Blender ось Z вверх.
- PAC-2: около 510 тыс. треугольников в сцене с учётом копий, 44 уникальных меша. PAC-3 CRI: около 544 тыс., тоже 44 меша. **Не больше 19 461 треугольника на меш.**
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
| `M_decals` | `*_Decals` | `decals_Color.png`, с альфа-каналом |
| `M_grating` | `Tractor_Mesh`, `Trailer_Mesh` | `grating_Color.png`, с альфа-каналом |
| `M_glass`, `M_lamp_*` | `Cab_Glass`, `*_Lamps*` | без текстур, только цвет и прозрачность |

## Roblox Studio

В самой Roblox Studio модель **ещё не проверялась**.

1. Импортировать `models/Patriot_deployed_2K.glb` или `models/Patriot_PAC3_CRI_deployed_2K.glb` через **Import 3D**. Не объединять меши (Merge Meshes выключен): иначе будет превышен лимит 20 000 треугольников на меш.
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
