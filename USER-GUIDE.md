# Daily Dutch user guide

Daily Dutch teaches you English→Dutch vocabulary and phrases from a fixed curriculum. It decides what to practise each day and when each card comes back.

For installing and running the app, see the [README](README.md).

## How to practise

1. **Home** shows today's focus unit, how many cards are due, the new cards learned today and the minutes practised against your daily goal. Press **Enter** (or click **Practice**) to start.
2. A **new card** shows the English, the Dutch, the forms and an example. Press **Enter** when you've got it. You are tested on it a minute or so later, in both directions.
3. For a **review**, type the answer and press **Enter**. The app ignores case and punctuation, accents are optional, and small typos count as *almost correct*. A diff shows what was missing (green) and what was extra (red).
4. **Rate** the card with **1** Again, **2** Hard, **3** Good or **4** Easy. **Enter** takes the highlighted suggestion. Each button shows when the card comes back.
5. Press **Esc** to stop at any time. Every answer is saved straight away.

## What the app doesn't do

The curriculum is fixed. You can't add, edit or import cards, or choose the daily unit. There is no sync between devices, no accounts, no streaks or badges, no reminders and no grammar lessons. Use **Export** and **Import** to move your progress to another computer.

## Keyboard shortcuts

Outside a session: **Ctrl+1** Home, **Ctrl+2** Curriculum, **Ctrl+,** Settings (Cmd on macOS).

In a session: **Enter** continue or accept, **1–4** rate, **Esc** stop.

## How it works

| Topic | Behaviour |
|---|---|
| Directions | Each card is scheduled separately for EN→NL and NL→EN. |
| Scheduling | *Again* brings the card back in a minute. The first successful intervals are 1 day and then 6 days (Hard is shorter, Easy longer). After that the interval grows with each success. |
| Daily focus unit | One unit per day, rotating in curriculum order (level, then unit). It always differs from yesterday's unit and skips units with nothing left to introduce. If today's unit runs out, the next unit takes over. You can't pick the unit. |
| Session mix | After each new card you get up to 2 due reviews (configurable). New cards never wait for a backlog. |
| Daily limit | 15 new cards per day by default (configurable, or off). When the limit is reached and nothing is due, the app offers **extra practice** on the cards due soonest. A success there doesn't change the schedule, and a miss brings the card back. |
| Timer | Counts active time only and pauses after 30 seconds without a key press or click. The daily goal (30 minutes by default, or off) only fills a progress bar. |
| Answer checking | `a / b` lists alternatives, and `(…)` marks optional words or hints. A leading English *to*, *the* or *a* is optional. A missing or wrong Dutch *de* or *het* makes the answer almost correct. |
| Learned | A card counts as learned when both directions have an interval of at least 21 days. The Curriculum screen shows this per unit. |
| Themes | Light, dark or follow the system. |

## Settings

Open **Settings** with **Ctrl+,** (Cmd+, on macOS).

- **Active levels:** which levels to learn from. By default, every level that has a dataset.
- **Daily time goal:** target practice time in minutes, or off.
- **New cards per day:** how many new cards to introduce per day, or off.
- **After each new card, up to:** how many due reviews come after each new card.
- **Typing strictness:** *lenient*, *normal* or *strict*. Strict means no typos, and accents must be right.
- **Theme:** light, dark or system.

## Your data

Progress is saved in a local database after every review:

| System | Location |
|---|---|
| macOS | `~/Library/Application Support/Daily Dutch/` |
| Windows | `%APPDATA%\Daily Dutch\` |
| Linux | `~/.local/share/daily-dutch/` |

**Back up or move your progress:** use **Settings → Export to JSON…** (or **File → Export data…**) to write your progress, history and settings to a JSON file. **Import from JSON…** restores it and *replaces* your current progress.

## Troubleshooting

- **My answer was marked wrong because of a typo.** Lower **Typing strictness** in Settings.
- **I want to start over.** Close the app and delete the data folder listed above. The next start creates a fresh database.
