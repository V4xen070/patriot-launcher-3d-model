# Patriot launcher 3D model (MIM-104 / HEMTT tractor + trailer)

Статичная декоративная 3D-модель тягача с прицепом-пусковой установкой, PBR-текстуры до 4K.
Static decorative game asset with PBR textures: GLB, USDZ, Blender. No weapon internals, no functional simulation.

![Hero](renders/01_hero_deployed.jpg)

## Файлы / Files

| Файл | Что это | Размер |
|---|---|---|
| `models/Patriot_deployed_2K.glb` | боевое положение, текстуры 2K. **Начинайте с него** | 31 МБ |
| `models/Patriot_deployed_4K.glb` | боевое положение, текстуры 4K | 74 МБ |
| `models/Patriot_travel_2K.glb` | походное положение, текстуры 2K | 31 МБ |
| `models/Patriot_AAA.blend` | Blender 5.3, обе позы (сцены `Deployed` и `Travel`), текстуры внутри файла | 69 МБ |
| `models/Patriot_iPad.usdz` | просмотр на iPad / iPhone | 23 МБ |
| `models/Tractor_HEMTT.blend` | **только тягач**, основа для других машин, текстуры внутри файла | 29 МБ |
| `models/Tractor_HEMTT_2K.glb`, `models/Tractor_HEMTT_4K.glb` | только тягач для игры | 13 и 31 МБ |
| `textures/` | отдельные карты Color, Normal (OpenGL), Roughness, Metalness | 64 МБ |
| `renders/` | 9 рендеров: так модель должна выглядеть | 3 МБ |
| `docs/ANIMATION_PROMPT.md` | задание на анимации в Blender | |

### Прямые ссылки на скачивание / Direct downloads

- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Patriot_deployed_2K.glb
- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Patriot_deployed_4K.glb
- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Patriot_travel_2K.glb
- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Patriot_AAA.blend
- https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/models/Patriot_iPad.usdz
- Текстуры: `https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/textures/<имя файла>`, например https://raw.githubusercontent.com/V4xen070/patriot-launcher-3d-model/main/textures/cab_Color.jpg

## Тягач отдельно

![Tractor](renders/09_tractor.jpg)

Длина 9 м, около 265 тыс. треугольников с учётом копий, 17 уникальных мешей. Центр модели в начале координат, колёса на нулевой высоте. Номера и таблички лежат в отдельных мешах `Cab_Decals` и `Tractor_Decals`: для другой машины их можно скрыть или заменить.

## Технические данные / Specs

- Метры, 1 единица = 1 м. Длина 17,7 м. В GLB ось Y вверх, в Blender ось Z вверх.
- Около 510 тыс. треугольников в сцене с учётом копий, 44 уникальных меша, **не больше 19 461 треугольника на меш**.
- Один материал на меш, у всех мешей есть UV.
- Блоки, колёса, ступицы и опоры повторяются: это копии одного меша. Переиспользуйте их, не дублируйте геометрию.

| Материал | Меши | Текстуры |
|---|---|---|
| `M_cab` | `Cab_1`, `Cab_2` | `cab_*` 4K |
| `M_tractor` | `Tractor_1` … `Tractor_4` | `tractor_*` 4K |
| `M_trailer_a` | `Trailer_1`, `Trailer_2` | `trailer_a_*` 4K |
| `M_trailer_b` | `Trailer_Rear_1`, `Trailer_Rear_2` | `trailer_b_*` 4K |
| `M_launch` | `Launcher`, `Turntable`, `Mast`, `Genset`, `Cyl_*`, `Hoses_*` | `launch_*` 4K |
| `M_canister` | `Canister` ×4 | `canister_*` 4K |
| `M_wheel` | `Wheel` ×14, `Hub_*` | `wheel_*` 2K |
| `M_outrig` | `Out_*` (по 4 копии) | `outrig_*` 2K |
| `M_decals` | `*_Decals` | `decals_Color.png`, с альфа-каналом |
| `M_grating` | `Tractor_Mesh`, `Trailer_Mesh` | `grating_Color.png`, с альфа-каналом |
| `M_glass`, `M_lamp_*` | `Cab_Glass`, `*_Lamps*` | без текстур, только цвет и прозрачность |

## Roblox Studio

В самой Roblox Studio модель **ещё не проверялась**.

1. Импортировать `models/Patriot_deployed_2K.glb` через **Import 3D**. Не объединять меши (Merge Meshes выключен): иначе будет превышен лимит 20 000 треугольников на меш.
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
