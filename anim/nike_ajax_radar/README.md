# Анимации радара Nike Ajax: прочитать до переноса в Roblox

> **Коротко**
>
> 1. `NikeAjaxRadar_Yoke` поворачивается вокруг вертикали без ограничений.
> 2. `NikeAjaxRadar_Antenna` висит на ней и наклоняется от −5° до 85°. Крутить её вокруг вертикали отдельно нельзя.
> 3. Клипы `slew_*`, `search_scan` и `track_target` начинаются с антенны, поднятой на 15°. Перед ними играть `antenna_up`.
>
> *For Roblox: the yoke turns freely, the antenna tilts from −5° to 85°. Play `antenna_up` before the slew, scan and track clips.*

## Порядок клипов

`antenna_up` → `search_scan` по кругу → `slew_left`, `slew_right` или `slew_180` → `track_target` → `antenna_down`

Для слежения за настоящей целью в игре клипы не нужны: поворачивайте `NikeAjaxRadar_Yoke` по азимуту не быстрее 39° в секунду, а `NikeAjaxRadar_Antenna` по высоте не быстрее 16° в секунду.

## Подвижные детали

| Деталь | Как движется |
|---|---|
| `NikeAjaxRadar_Yoke` | вилка, поворот вокруг вертикали |
| `NikeAjaxRadar_Antenna` | антенна, наклон |
| `NikeAjaxRadar_Lens` | решётка спереди, прикреплена к антенне |

Проверено по всему кругу через каждые 10° при подъёме −5, 15, 45 и 85°: площадку, перила и лестницу антенна не задевает. Раструб антенны чуть заходит во внутренний край вилки, снаружи этого не видно.

Остальное: [REPORT.md](REPORT.md), [TIMELINE.md](TIMELINE.md), [sounds/SOUNDS.md](sounds/SOUNDS.md). Пусковая: [../nike_ajax/README.md](../nike_ajax/README.md).
