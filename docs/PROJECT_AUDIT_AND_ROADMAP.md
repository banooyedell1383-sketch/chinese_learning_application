# 中文学习乐园 — Project Audit & Phased Roadmap

_Last audited: 2026-12-03_

## 1. Stack and architecture

| Area | Current state |
| --- | --- |
| Framework | Django 6.1.3, server-rendered templates + small vanilla-JS islands |
| API | Django REST Framework 3.18.3 (`/api/words/`) |
| Database | SQLite (`db.sqlite3`); models are migration-driven |
| UI | Persian RTL shell, Simplified Chinese content, Noto Sans SC, Vazirmatn |
| Design system | `static/css/theme.css` (tokens/base), `portal.css` (shell/dashboard), `learn.css` (adventure map), `account.css` (added in Phase 2) |
| JS | `portal.js` (nav, audio, favorites, character canvas, recorder, quiz), `flashcards.js`, `learn.js`, `onboarding.js` |
| Auth | Session auth; Phase 2 adds email-or-username login, password reset, profile, onboarding |
| Email | Django 6 `MAILERS` console backend (safe for local password-reset testing) |
| Tests | `vocabularies/tests.py` is being filled in Phase 2 |

## 2. What exists today

### Pages / routes

- `/` dashboard: welcome, continue card, 8 learning tiles, daily word, recommended lessons, side rails.
- `/learn/` immersive learning center: six-region map, quests, continue panel, HSK track, achievements, garden, daily word.
- `/words/` filterable word book with HSK filters, search, favorites.
- `/study/` flashcard deck (12 cards, flip, known/learning, favorites, audio).
- `/characters/` first 40 words, radical hint, audio, free-draw writing canvas, favorite.
- `/grammar/` 6 structured grammar points, examples, audio, reveal/translation.
- `/listening/` 5-question audio quiz.
- `/speaking/` microphone recorder + 8 model phrases.
- `/reading/` 5 short texts with revealable translations.
- `/quiz/` 5-question meaning quiz.
- `/hsk/` six HSK level cards with real learned-word progress.
- `/games/` links to real quiz/listening/flashcard/writing activities.
- `/my-learning/` review history + saved words.
- `/admin/` Django admin for words, reviews, favorites, events, quests.
- `/api/words/` public GET, authenticated POST; `/api/reviews/`, `/api/events/`, `/api/favorites/`.

### Data and content inventory

- 109 `VocabularyItem` rows: HSK 1 = 50, HSK 2 = 13, HSK 3 = 13, HSK 4 = 13, HSK 5 = 10, HSK 6 = 10.
- 109 rows have English, 98 have example sentences.
- 61 radical mappings, 6 grammar points, 8 speaking phrases, 5 reading texts, 6 recommended lessons.
- Real user data models: `Review`, `Favorite`, `LearningEvent`, `QuestCompletion`.
- Gamification engine: server-validated XP, levels, daily quests, streak, achievements, garden, region progress, idempotent quest awards.

### Verified behaviour

- All 16 page/API routes return 200 for authenticated users; anonymous pages redirect to login where required.
- Anonymous `POST /api/words/` returns 403; public GET remains available.
- `/learn/` works at 390px and 1280px, keyboard navigation and locked HSK nodes behave correctly.
- `manage.py check` is clean.

## 3. Gaps against the master brief

| Requirement | Status | Notes |
| --- | --- | --- |
| Email signup/login | **Missing** | Signup/login currently use username only. Phase 2 adds both. |
| Password reset | **Missing** | No reset routes/templates. Phase 2 adds console-email flow. |
| Onboarding | **Missing** | No prior-study, level, goal, daily-time, target-HSK capture. Phase 2 adds it. |
| Profile/settings | **Missing** | No editable display name, avatar, bio, learning preferences. Phase 2 adds it. |
| Rich vocabulary fields | Partial | Has hanzi, pinyin, translation, English, example, HSK. Missing part-of-speech, audio, topics/tags, character breakdown. |
| Flashcards / SRS | Partial | Deck selection + known/learning state; no interval/ease/next-due SM-2 scheduling. |
| Stroke order | Partial | Writing grid/canvas exists; no stroke-order animation or stroke validation library. |
| Grammar exercises | Partial | Reading/reveal + audio only; no scored grammar exercises. |
| Real listening audio | Partial | Uses browser speech synthesis; no recorded native audio files. |
| Speaking feedback | Partial | Recording + playback, no pronunciation scoring. |
| Reading interactions | Partial | Reveal translation + audio; no clickable word lookup or comprehension questions. |
| Writing feedback | Partial | Free drawing on canvas, no shape/stroke feedback. |
| HSK centers | Partial | Level cards + progress; no per-level lessons, stage tests, mock tests or reports. |
| Quiz engine | Partial | 5 meaning/listening questions, 4 choices; no timer, 10 types, review screen or retry UI. |
| Analytics | Partial | Basic stats/history; no charts, accuracy trend, per-skill breakdown. |
| Admin content tools | Partial | Admin CRUD for words/reviews/events; no bulk CSV/Excel import, grammar/lesson managers or content workflow. |
| Notifications | Missing | No notification model/panel. Avoid dead buttons until implemented. |
| Google sign-in | Missing | Optional in brief; not implemented. |
| Deployment hardening | Missing | `DEBUG=True`, dev secret, SQLite; no production settings/env split. |

## 4. Phased roadmap

| Phase | Scope | Status |
| --- | --- | --- |
| 1 | Design tokens, shell, responsive layout, kawaii retro identity, `/learn/` experience | **Done** |
| 2 | UserProfile, onboarding, profile/settings, email-or-username login, password reset, email signup | **In progress (this phase)** |
| 3 | Vocabulary model extension (topics/POS/audio), richer word book, SM-2 scheduling, flashcard modes | Next |
| 4 | Character center (stroke data/animation/validation), structured grammar lessons + exercises | Planned |
| 5 | Listening with real audio, speaking recording + feedback, reading comprehension, writing feedback | Planned |
| 6 | HSK 1–6 centers, stage/mock tests, unified 10-type quiz engine with timer/review/retry | Planned |
| 7 | XP/levels/streak/achievements/garden polish, daily quest reset, analytics charts | Partial → planned |
| 8 | Admin content management, CSV/Excel import, notification center | Planned |
| 9 | Automated tests, performance/accessibility pass, production settings and deployment | Planned |

## 5. Phase 2 implementation notes

- Add `UserProfile` one-to-one with the auth user: display name, avatar, bio, prior study, current level, goal, daily minutes, target HSK, onboarding flag.
- Auto-create profiles via `post_save`; a data migration marks existing users as onboarded so they are not interrupted.
- Add middleware to send only new/incomplete accounts to `/onboarding/`.
- Onboarding is a five-step, no-JS-safe form with progress, skip, and edit support.
- Add `/profile/` for account + learning preferences and Django password change.
- Add `EmailOrUsernameBackend`, email field on signup, Persian reset templates, and a reset link on login.
- Keep all new UI inside the existing tokens, card, field, button and RTL conventions.
- Preserve every existing route, model and piece of user data.
