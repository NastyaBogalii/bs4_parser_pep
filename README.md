# Проект парсинга PEP
[![Python](https://img.shields.io/badge/-Python-464646?style=flat&logo=Python&logoColor=ffffff&color=043A6B)](https://www.python.org/)
[![BeautifulSoup4](https://img.shields.io/badge/-BeautifulSoup4-464646?style=flat&logo=BeautifulSoup4&logoColor=ffffff&color=043A6B)](https://www.crummy.com/software/BeautifulSoup/)
[![Prettytable](https://img.shields.io/badge/-Prettytable-464646?style=flat&logo=Prettytable&logoColor=ffffff&color=043A6B)](https://github.com/jazzband/prettytable)
[![Logging](https://img.shields.io/badge/-Logging-464646?style=flat&logo=Logging&logoColor=ffffff&color=043A6B)](https://docs.python.org/3/library/logging.html)

## Парсинг документов PEP

> Парсер собирает данные обо всех PEP документах, сравнивает статусы и записывает их в файл,
также реализованы сбор информации о статусе версий, скачивание архива с документацией и сбор ссылок о новостях в Python,
> логирует свою работу и ошибки в командную строку и файл логов.
## Технологии проекта

- Python — высокоуровневый язык программирования.
- BeautifulSoup4 - библиотека для парсинга.
- Prettytable - библиотека для удобного отображения табличных данных.
- Logging - Логирование работы и отслеживания ошибок

### Установка и запуск

1. Клонируйте репозиторий и перейдите в директорию:
```
git@github.com:NastyaBogalii/bs4_parser_pep.git
cd bs4_parser_pep
```

- В дальнейшем вариации Python:
   ```python
   python (Windows)
   python3 (linux, macOS)
   ```

2. Создайте и активируйте виртуальное окружение
```
python -m venv venv
source venv/bin/activate          # Linux / macOS
venv\Scripts\activate             # Windows
```

3. Установите зависимости
```
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Примеры команд

- Выведет справку по использованию
```
python main.py pep -h
```

- Создаст csv файл с таблицей из двух колонок: «Статус» и «Количество»:
```
python main.py pep -o file
```

- Выводит таблицу prettytable с тремя колонками: "Ссылка на документацию", "Версия", "Статус":
```
python main.py latest-versions -o pretty 
```

- Выводит ссылки в консоль на нововведения в python:
```
python main.py whats-new
```

## Автор

* **ФИО:** Богалий Анастасия Валентиновна
* **Email:** [djessika1213@gmail.com](mailto:djessika1213@gmail.com)
* **GitHub:** [Анастасия Богалий](https://github.com/NastyaBogalii)
