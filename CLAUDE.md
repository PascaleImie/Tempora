# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Présentation du projet

Tempora est une application personnelle de suivi du temps de travail. Elle enregistre les heures journalières, calcule les récapitulatifs hebdomadaires et mensuels, suit les soldes de congés (CP, RTT) et applique les règles spécifiques aux Horaires Variables (plafond mensuel, quotas de récupération, pause méridienne minimale, etc.).

## Architecture

**Full-stack Django + Vue 3 SPA**, déployé dans un seul conteneur Docker :

- Django sert l'API REST sur `/api/` et le frontend buildé sur `/`
- Le frontend Vue 3 est buildé avec Vite et servi en statique depuis `frontend/dist/`
- Base de données SQLite (application mono-utilisateur, pas d'authentification)

**Backend (`api/`) :**
- `models.py` — Quatre modèles : `Contract` (ligne unique, paramètres contractuels), `WorkDay` (une ligne par journée), `WeeklySummary` (calculé, une ligne par semaine), `ReportInitial` (override manuel du report d'un mois donné)
- `services.py` — Toute la logique métier. Fonctions clés : `compute_weekly_summary`, `recompute_from_week`, `get_compteur_mensuel`, `get_quota_recup_hv`, `get_monthly_report`
- `views.py` — ViewSets DRF pour le CRUD + endpoints calculés : `dashboard` (semaine en cours), `week_view` (semaine quelconque), `monthly_report`

**Règles métier importantes (`services.py`) :**
- Le report mensuel est plafonné à 8 h (`PLAFOND_MENSUEL`)
- La pause méridienne est imposée à 45 min minimum — si elle est inférieure, l'écart est déduit du temps travaillé
- Les récupérations HV ont des quotas : 5,5 j/an, 1,5 j/trimestre, 1 j/bimestre, max 1 par mois calendaire ; le bimestre juillet/août est exclu
- `recompute_from_week(monday)` doit être appelé après toute création/modification/suppression d'un `WorkDay` pour maintenir la chaîne des `WeeklySummary` cohérente

**Frontend (`frontend/src/`) :**
- Vue 3 + Pinia + Vue Router + Bootstrap 5
- `api.js` — wrapper fetch unique, tous les appels passent par `/api/`
- Vues : `DashboardView`, `WeekView`, `MonthView`, `SettingsView`
- Bus d'événements via `mitt` (`bus.js`) pour la communication inter-composants

## Commandes

### Backend (Django)

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver          # serveur de dev sur :8000
python manage.py test api           # lancer les tests
python manage.py test api.tests.SomeTestClass.test_method  # test unique
```

### Frontend (Vue/Vite)

```bash
cd frontend
npm install
npm run dev       # serveur Vite sur :5173 (proxy /api vers Django)
npm run build     # build vers frontend/dist/
```

### Docker (production)

```bash
docker compose up --build   # build frontend + exposition sur :8000
```

Le build Docker exécute `collectstatic` à la construction de l'image et `migrate` au démarrage du conteneur via `entrypoint.sh`.

## Environnement de développement

En local, lancer Django (`runserver :8000`) et Vite (`npm run dev :5173`) séparément. Vite proxifie les requêtes `/api` vers Django (voir `frontend/vite.config.js`). En production, tout est servi par Django sur `:8000`.

La base SQLite (`db.sqlite3` à la racine) est créée automatiquement. Une ligne `Contract` est créée automatiquement à la première requête si elle n'existe pas.
