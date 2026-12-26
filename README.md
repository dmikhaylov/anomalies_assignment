Для запуска на Linux нужен системный Python 3.10 или новее с модулями
`venv` и `sqlite3`. jQuery и DataTables загружаются с CDN.

```sh
/usr/bin/python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py runserver
```

Откройте http://127.0.0.1:8000/. Логин и пароль - `demo`.
Готовая база `db.sqlite3` уже есть в репозитории.

Запуск тестов - `python manage.py test`.

Для доступа к сводке у пользователя должна быть одна группа Django.
Имя группы задаёт код филиала. В задании нет отдельной модели филиала,
поэтому код хранится в строковом поле `branch`.

Позволил себе небольшое отступление от описания таска. В целом, в БД все еще будет поле building_id, но решил реализовать через FK.
