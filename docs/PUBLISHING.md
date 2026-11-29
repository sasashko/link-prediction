# Публікація проєкту в GitHub / GitLab

Репозиторій **ще не створено**. Нижче – кроки, які виконує власник проєкту. Посилання на репозиторій і історію комітів буде створено лише після цих дій.

## 1. Створення репозиторію
1. Увійдіть у GitHub (або GitLab) → **New repository**.
2. Назва, наприклад, `indz-link-prediction`; видимість – за вимогою викладача (public або private із доступом для викладача).
3. Не додавайте автоматично README, `.gitignore` чи ліцензію (вони вже є в проєкті; ліцензію оберіть самостійно, якщо потрібно).

## 2. Перший запуск локально
```
unzip INDZ_PROJECT_FINAL.zip && cd INDZ_PROJECT_FINAL
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m unittest discover -s tests -t . -v             # очікується: 35 тестів, OK
python demo.py
```

## 3. Ініціалізація Git і публікація
```
git init
git branch -M main
git add .gitignore README.md requirements.txt env_versions.txt docs
git commit -m "Додати README, залежності та документацію"
git add predictors.py evaluate.py graphs.py
git commit -m "Додати індекси CN, JC, AA, RA, PA і протокол оцінювання"
git add tests demo.py
git commit -m "Додати модульні тести та демонстрацію"
git add run_experiments.py runall.sh timing_experiment.py get_data.py real_graphs.py summarize.py make_figures.py verify.py verify_decomp.py deg_check.py check_claims.py
git commit -m "Додати скрипти експериментів і перевірок"
git add *.csv fig verify_output.txt document_build
git commit -m "Додати результати експериментів, рисунки та збірку записки"
git remote add origin <URL вашого репозиторію>
git push -u origin main
```
Методичка (п. 6.2) вимагає історію комітів, що відображає **поступову роботу**. Наведені коміти – лише приклад розбиття вмісту; реальну історію слід формувати в міру фактичної роботи над кодом (наприклад, виправлення, нові тести, оновлення результатів).

## 4. Після публікації
1. Скопіюйте URL репозиторію.
2. Додайте його на слайд 14 презентації й (за потреби) у записку та README.
3. Надішліть викладачеві посилання на репозиторій разом із запискою (п. 1.6 методички).
