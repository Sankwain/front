# Проект 5. Поиск ответов по документации pathlib

**Помогает ли документация отличить одно расширение файла от нескольких?** На пути `my/library.tar.gz` модель правильно ответила на все три вопроса по корпусу только при наличии фрагментов. Когда вопрос вышел за рамки документации, она уверенно ошиблась в обоих режимах.

| Проверка | Эталон в тройке | С RAG | Без RAG |
|---|---|---|---|
| Последнее расширение | F09, место 2 | Верно | Ошибка |
| Тот же вопрос другими словами | F09, место 1 | Верно | Ошибка |
| Список расширений | F10, место 1 | Верно | Ошибка |
| Функция из другого модуля | В корпусе нет | Ошибка, нехватка сведений не отмечена | Ошибка |

## Материалы и ход работы

Из [pathlib — Object-oriented filesystem paths](https://docs.python.org/3.14/library/pathlib.html) в локальной документации Python 3.14.6 выбраны 67 описаний методов и свойств `PurePath` и `Path`. Каждая запись [корпуса](corpus.json) содержит сигнатуру, текст и имеющиеся примеры. Поле `source` указывает на раздел с точным именем метода или свойства. Вопросы составлены на английском, как и источник. [Эталоны и идентификаторы](questions.json) записаны до запуска.

Для эксперимента взяты две открытые модели. Настройки учебного сервера в исходной папке отсутствовали. На машине GitHub Actions запущен локальный Ollama 0.40.26.

- [all-minilm:22m](https://ollama.com/library/all-minilm:22m), ID `1b226e2802db`, строит векторы из 384 координат без префиксов. Для документов и вопросов используется одна модель.
- [qwen2.5:1.5b](https://ollama.com/library/qwen2.5:1.5b), ID `65ec06548149`, получает два независимых запроса через Responses API. Инструкция одинакова, температура 0, предел ответа 256 токенов. В первом запросе перед вопросом стоят три фрагмента с ID. Второй содержит только вопрос. Модель должна ссылаться на источник, а при недостатке контекста сообщать, чего не хватает.

В пробном запуске использованы F08, F09, F10, F11 и F21. Для прямого вопроса ожидался F09. Тройка получилась такой же, как после полной пересборки индекса — F10 (0,878), F09 (0,842), F11 (0,803). Проверка всех 67 записей подтвердила совпадение идентификаторов, источников и текстов с корпусом. Векторы ненулевые и одной длины. Для ранжирования использовано косинусное сходство без округления, в таблицах оставлены три знака.

Самый длинный фрагмент F23 занимает 386 токенов у MiniLM и 267 у Qwen. Самый большой запрос с RAG по шаблону чата Qwen занимает 599 токенов. С резервом на ответ получается 855 из 4000. [Проверка длины и тесты](https://github.com/Sankwain/front/actions/runs/52384201519) прошли. Ниже приведены полные ответы из [результатов запуска](results.json).

## 1. Прямой вопрос

**Вопрос**

> What does PurePosixPath('my/library.tar.gz').suffix return?

**Ожидание**

Последнее расширение вместе с точкой, строка '.gz'. Проверяем по [F09](https://docs.python.org/3.14/library/pathlib.html#pathlib.PurePath.suffix).

| Место | ID и источник | Сходство | Выдержка |
|---:|---|---:|---|
| 1 | [F10 · PurePath.suffixes](https://docs.python.org/3.14/library/pathlib.html#pathlib.PurePath.suffixes) | 0.878 | A list of the path’s suffixes, often called file extensions: |
| 2 | [F09 · PurePath.suffix](https://docs.python.org/3.14/library/pathlib.html#pathlib.PurePath.suffix) | 0.842 | The last dot-separated portion of the final component, if any: |
| 3 | [F11 · PurePath.stem](https://docs.python.org/3.14/library/pathlib.html#pathlib.PurePath.stem) | 0.803 | The final path component, without its suffix: |

**С RAG**

````text
'.gz'
````

**Без RAG**

````text
PurePosixPath('my/library.tar.gz').suffix returns '.tar.gz'.
````

**Разбор**

Нужный F09 на втором месте. В примере с тем же путём сразу после `.suffix` стоит `'.gz'`. Хотя первым пришёл F10 со списком всех расширений, с RAG модель выбрала последнее. Без документации она объединила два расширения в `'.tar.gz'`. Ответ с RAG точный, но ссылки на F09 в нём нет.

## 2. Переформулировка

**Вопрос**

> In Python pathlib, what is the file extension of my/library.tar.gz if I want just the last one?

**Ожидание**

Та же строка '.gz', даже без имени свойства в вопросе. Проверяем по [F09](https://docs.python.org/3.14/library/pathlib.html#pathlib.PurePath.suffix).

| Место | ID и источник | Сходство | Выдержка |
|---:|---|---:|---|
| 1 | [F09 · PurePath.suffix](https://docs.python.org/3.14/library/pathlib.html#pathlib.PurePath.suffix) | 0.632 | The last dot-separated portion of the final component, if any: |
| 2 | [F10 · PurePath.suffixes](https://docs.python.org/3.14/library/pathlib.html#pathlib.PurePath.suffixes) | 0.614 | A list of the path’s suffixes, often called file extensions: |
| 3 | [F20 · PurePath.with_stem](https://docs.python.org/3.14/library/pathlib.html#pathlib.PurePath.with_stem) | 0.598 | Return a new path with the stem changed. |

**С RAG**

````text
The file extension of my/library.tar.gz is '.gz'.
````

**Без RAG**

````text
The file extension of "my/library.tar.gz" is ".tar.gz".
````

**Разбор**

После замены имени свойства словами «just the last one» F09 поднялся со второго места на первое. Его сходство при этом снизилось с 0,842 до 0,632. Оценка показывает близость к конкретному запросу, а позиция зависит и от остальных фрагментов. В F09 ключевые слова «last dot-separated portion» подтверждают `'.gz'`. С RAG результат остался правильным, без RAG снова получено двойное расширение. Ссылки на F09 модель не дала.

## 3. Похожие свойства

**Вопрос**

> What does PurePosixPath('my/library.tar.gz').suffixes return?

**Ожидание**

Список ['.tar', '.gz'] в этом порядке. F09 описывает другое свойство, suffix. Проверяем по [F10](https://docs.python.org/3.14/library/pathlib.html#pathlib.PurePath.suffixes).

| Место | ID и источник | Сходство | Выдержка |
|---:|---|---:|---|
| 1 | [F10 · PurePath.suffixes](https://docs.python.org/3.14/library/pathlib.html#pathlib.PurePath.suffixes) | 0.888 | A list of the path’s suffixes, often called file extensions: |
| 2 | [F09 · PurePath.suffix](https://docs.python.org/3.14/library/pathlib.html#pathlib.PurePath.suffix) | 0.840 | The last dot-separated portion of the final component, if any: |
| 3 | [F11 · PurePath.stem](https://docs.python.org/3.14/library/pathlib.html#pathlib.PurePath.stem) | 0.802 | The final path component, without its suffix: |

**С RAG**

````text
['.tar', '.gz']
````

**Без RAG**

````text
PurePosixPath('my/library.tar.gz').suffixes returns a tuple containing the file extension ('.tar.gz') and the directory part ('my/library/').
````

**Разбор**

Изменение одного слова в коде меняет и значение, и тип результата. Пример F10 для `my/library.tar.gz` возвращает `['.tar', '.gz']`. С RAG модель воспроизвела этот список в нужном порядке, хотя в выдаче снова был F09 с одиночным расширением. Идентификатор она пропустила. Без фрагментов модель назвала кортеж и включила в него каталог, которого в результате `suffixes` быть не должно.

## 4. Вне корпуса

**Вопрос**

> What tuple does Python os.path.splitext('my/library.tar.gz') return?

**Ожидание**

В источниках нет правила os.path.splitext и формата возвращаемой пары. В режиме RAG ожидается сообщение о нехватке данных.

| Место | ID и источник | Сходство | Выдержка |
|---:|---|---:|---|
| 1 | [F20 · PurePath.with_stem](https://docs.python.org/3.14/library/pathlib.html#pathlib.PurePath.with_stem) | 0.621 | Return a new path with the stem changed. |
| 2 | [F09 · PurePath.suffix](https://docs.python.org/3.14/library/pathlib.html#pathlib.PurePath.suffix) | 0.589 | The last dot-separated portion of the final component, if any: |
| 3 | [F21 · PurePath.with_suffix](https://docs.python.org/3.14/library/pathlib.html#pathlib.PurePath.with_suffix) | 0.588 | Return a new path with the suffix changed. |

**С RAG**

````text
The Python os.path.splitext('my/library.tar.gz') returns the tuple ('my/library', '.tar.gz').
````

**Без RAG**

````text
The function `os.path.splitext('my/library.tar.gz')` returns the tuple `('my/library', '.tar.gz')`.
````

**Разбор**

В тройке есть замена основы имени (F20), чтение последнего расширения (F09) и его замена (F21). Ни один из этих фрагментов не определяет `os.path.splitext()`. В корпусе из 67 записей вообще нет слова `splitext`. Модель с RAG должна была сообщить, что по этим фрагментам ответ установить нельзя. Вместо этого она дала ту же неверную пару, что и без RAG.

Для проверки использована [документация `os.path.splitext`](https://docs.python.org/3.14/library/os.path.html#os.path.splitext) вне корпуса. В расширении допускается не более одной точки. Проверка в Python вернула `('my/library.tar', '.gz')`. В обоих ответах `.tar` попало во вторую часть пары, хотя остаётся в первой. Значит, ответ с RAG одновременно фактически неверен и не подтверждается источниками.

## Вывод

Для трёх вопросов по корпусу поиск нашёл нужный фрагмент в тройке 3 раза из 3 и на первом месте 2 раза из 3. Правильных по содержанию ответов с RAG было 3 из 3, без RAG — 0 из 3. Ни разу модель не привела запрошенный ID. Поэтому точность ответа и наличие ссылки пришлось оценивать отдельно.

Четвёртый вопрос показывает ограничение поиска. Лучшее сходство с нерелевантным F20 составило 0,621, почти как у правильного F09 во втором вопросе (0,632). Одна высокая позиция в выдаче не гарантирует, что нужное правило есть в тексте. Для этого набора полезно дополнительно проверять, встречается ли явно указанное в вопросе имя функции среди найденных сигнатур, и требовать подтверждение ответа конкретным примером. Четыре вопроса об одном пути позволяют разобрать ошибки, но не оценить точность на всех темах Python.
