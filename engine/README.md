# profile engine

Маленький движок на Python, который рисует анимированные SVG для README профиля.

```
uv sync                                       # Python 3.12 + зависимости из uv.lock
uv run python -m engine build                 # все карточки + обновить README
uv run python -m engine build --only nvim     # только одна карточка, README обновится только для неё
uv run python -m engine build --no-readme     # всё, но README не трогать
uv run python -m engine build --offline       # без GitHub API: цифры проектов из assets/stats.json
```

Зависимости — в `pyproject.toml`, точные версии — в `uv.lock` (коммитится).
Новая зависимость: `uv add <pkg>`. Playwright для проверки кадров — в dev-группе:
`uv run playwright install chromium`.

## Как устроено

* `config/profile.toml` — весь текст: имя, грейд, стек, фразы для `now`, клавиши,
  репозитории проектов. Обновить профиль = поправить этот файл.
* `engine/stats.py` — живые данные проектов из GitHub API (звёзды, число решённых
  задач по сложности и источникам, код решений из `showcase`). Последний удачный снимок
  кладётся в `assets/stats.json`; если API недоступен — сборка берёт его.
* `engine/kit.py` — палитра `INK`, отступы и радиусы, встраивание шрифтов, помощники для
  анимации, `still()` (копия SVG без движения).
* `engine/brand.py` — знаки DavoDev: вордмарк, контурные линии, клавиша D (объёмная и ASCII).
* `engine/cards/hero.py` — обложка: имя, роль, клавиша D, которая нажимается раз в 10 с.
* `engine/cards/nvim.py` — Neovim, который бесконечно редактирует `profile.py`
  (переход к строке через `j` / `/now` / `17G`, `ci"`, ввод, `:w`, `:!python %`),
  вывод профиля в терминале справа и ряд клавиш: командные нажимаются синхронно с редактором.
* `engine/cards/keyboard.py` — сама клавиша `keycap()`; ею же нарисован Submit в Algorithms.
* `engine/cards/divider.py` — разделитель `02 · PROJECTS`: линейка с тиками и контурные линии.
  Фон прозрачный, цвета читаются на светлой и тёмной странице.
* `engine/cards/slob_boy.py` — `Slob Boy`: окно студии с разделителем «до / после», три стиля по кругу, маскот
  Слобби. Картинки в `engine/art/slob_boy/` — настоящие рендеры программы; если они изменятся в репо slob-boy,
  перерезать: `uv run --with pillow python engine/art/make_slob_boy.py <папка slob-boy>`.
* `engine/cards/algorithms.py` — `Algorithms` в духе LeetCode: слева кольцо, полосы сложности и чипы источников, справа редактор с Run / Submit, где по очереди «сабмитятся»
  задачи из `showcase` (Pending → Judging → Accepted + сложность из комментария `# O(...)`).
* `engine/cards/aura.py` — тема Aura Dark: окно Logseq в настоящих цветах темы (`AU`, не бренд),
  TODO↔DONE, последний блок печатается и стирается (фразы `aura.typing`).

Каждая карточка собирается в четырёх файлах: `name.svg`, `name.mobile.svg` (своя вёрстка для
узкого экрана) и `.still`-копии для `prefers-reduced-motion`. Нужный выбирает `<picture>` в README.
Анимация — это SMIL (`<animate calcMode="discrete">`) с одним общим периодом,
поэтому все элементы идут синхронно и цикл бесшовный. Начальное значение каждого
элемента записано и как обычный атрибут: без анимации видно полный красивый кадр.
JavaScript не используется (GitHub его вырезает).

Шрифты JetBrains Mono (`fonts/OFL.txt`) и Inter (`fonts/Inter-OFL.txt`), оба под OFL, встраиваются
в каждый SVG, урезанные только до использованных символов, — поэтому он выглядит одинаково везде.

## Новая карточка

1. Создай `engine/cards/<name>.py` с функциями `render(cfg)` и `render_mobile(cfg)`, обе возвращают SVG.
2. Добавь её в `CARDS` в `engine/__main__.py`.
3. Поставь в `README.md` метки `<!-- ENGINE:<NAME>:START -->` и `<!-- ENGINE:<NAME>:END -->`.

## Автосборка

`.github/workflows/profile.yml` пересобирает карточки при каждом пуше в `config/` или
`engine/` и раз в день (живая статистика), коммитит результат. Сборка детерминирована
(шрифт без метки времени), так что коммит появляется только при реальных изменениях.
Можно запустить и вручную: Actions → profile engine → Run.
