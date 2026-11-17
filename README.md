# Keanu's Candy Store

The starter code for the CPS-5301 final project: the online store for Keanu's Candy, in
Python with Django. The starter has the catalog and the login; your team builds the rest.

```
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Then open http://127.0.0.1:8000/. The store owner's account is `admin`, password
`cps5301`; it also opens the Django admin at `/admin/`. The database is `db.sqlite3` in
the project folder, ignored by git, so every clone starts from the migrations.

## Files

| File | What it holds |
| --- | --- |
| `store/models.py` | `Candy`: name, description, price, stock, bundle-eligible flag |
| `store/views.py` | the home page that lists every candy, and the detail page |
| `store/migrations/0002_seed_candies.py` | the eight candies the catalog starts with |
| `accounts/views.py` | login, logout, and a registration form that validates and saves nothing |
| `accounts/migrations/0001_seed_admin.py` | the `admin` account |
| `templates/` | `base.html` with the navigation, and one template per page |
| `static/css/style.css` | the stylesheet |
| `tests/` | pytest tests for the catalog pages and the login |
| `.gitlab/` | the merge request template and the issue templates for stories and tasks |

## Checks

The pipeline in `.gitlab-ci.yml` runs two jobs on every push, and a merge request
cannot be merged until both pass. The `format` job runs `ruff format --check .`. The
`test` job runs `python manage.py check`, `python manage.py makemigrations --check
--dry-run` (fails when a model change has no migration) and `pytest`. To run the same
checks locally:

```
ruff format --check .                        # reports files the formatter would change
ruff format .                                # formats them
python manage.py makemigrations --check      # reports model changes without a migration
pytest                                       # runs every test under tests/
```

Python 3.10 or newer. Packages are pinned in `requirements.txt`.
