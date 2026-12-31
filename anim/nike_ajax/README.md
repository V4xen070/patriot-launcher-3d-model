# Анимации пусковой Nike Ajax: прочитать до переноса в Roblox

> ⚠️ **Четыре правила**
>
> 1. **Пускать только из поднятого положения.** Сначала `raise_game` или `raise_real`, потом `fire` или `fire_game`.
> 2. **После пуска скрыть `NikeAjax_Missile` и `NikeAjax_Booster`,** потом играть `lower_game`. Перед новым пуском вернуть их на место и показать.
> 3. **Цилиндр и шток под балкой отдельно не крутить.** Они идут за балкой, в клипах это уже посчитано.
> 4. **`fire` уносит ракету далеко,** за 5 секунд больше чем на 2 км. Для камеры сверху брать `fire_game` или передать ракету своему скрипту, когда она сойдёт с направляющей.
>
> *IMPORTANT for Roblox: fire only from the raised position; hide the missile and booster before lowering the beam; do not rotate the cylinder and rod on their own; use `fire_game` for a top-down camera.*

## Порядок клипов

`raise_game` → `fire_game` → скрыть ракету и ускоритель → `lower_game`

## Подвижные детали

| Деталь | Как движется |
|---|---|
| `NikeAjax_Beam` | балка, поднимается на 87,5°. На ней висят направляющая, ракета и ускоритель |
| `NikeAjax_Cylinder`, `NikeAjax_Rod` | цилиндр подъёма и его шток, идут за балкой |
| `NikeAjax_Rail` | направляющая, висит на балке |
| `NikeAjax_Missile` | ракета, сходит вдоль направляющей |
| `NikeAjax_Booster` | ускоритель, летит вместе с ракетой, потом отделяется и кувыркается |

Дым и огонь на роликах нарисованы поверх модели, в файле их нет. В игре их делают частицами: струя вниз из сопла ускорителя 3 секунды и облако, которое расходится по земле.

Остальное: [REPORT.md](REPORT.md) (что в папке, что подтверждено), [TIMELINE.md](TIMELINE.md) (время событий), [sounds/SOUNDS.md](sounds/SOUNDS.md) (звуки и как их включать). Радар этой ракеты: [../nike_ajax_radar/README.md](../nike_ajax_radar/README.md).
