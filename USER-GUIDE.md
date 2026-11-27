# Daily Dutch user guide

Daily Dutch teaches you English→Dutch vocabulary and phrases from a fixed curriculum. It decides what to practise each day and when each card comes back.

For installing and running the app, see the [README](README.md).

## How to practise

1. **Home** shows today's focus unit, how many cards are due, the new cards introduced today and the minutes practised against your daily goal. Press **Enter** (or click **Practice**) to start.
2. **Learn:** a new card shows the English, the Dutch, the forms and an example. Press **Enter** when you've got it.
   **Recall:** you are asked straight away for the Dutch word, then to **translate the English example sentence into Dutch**, typing the whole sentence. You don't have to remember the example. These two don't affect the schedule. A missed word is asked once more, but a missed sentence is not. Then the next new word comes. A minute or two later the word is tested for real, in both directions, between the following new words.
3. For a **recall** or **review**, type the answer and press **Enter**. The app ignores case and punctuation, accents are optional, and small typos count as *almost correct*. A diff shows what was missing (green) and what was extra (red).
4. The app **rates the answer itself** and schedules the next review. Press **Enter** to continue.
5. Press **Esc** to stop at any time. Every answer is saved straight away.

## What the app doesn't do

The curriculum is fixed. You can't add, edit or import cards, or choose the daily unit. There is no sync between devices, no accounts, no streaks or badges, no reminders and no grammar lessons. Use **Export** and **Import** to move your progress to another computer.

## Keyboard shortcuts

Outside a session: **Ctrl+1** Home, **Ctrl+2** Curriculum, **Ctrl+,** Settings (Cmd on macOS).

In a session: **Enter** continue, **Esc** stop.

## How it works

| Topic | Behaviour |
|---|---|
| Directions | Each card is scheduled separately for EN→NL and NL→EN. |
| Rating | You never rate yourself. A correct answer counts as Good, an almost correct one (typo, missing *de*/*het*) as Hard, and a wrong one as Again. |
| Scheduling | The app uses FSRS, which learns how fast you forget each word and brings it back when you have about a 90% chance of still knowing it. A new word is tested a minute after you see it. A correct answer first brings it back in about 3 days, then at longer and longer gaps. A wrong answer brings it back in a minute and shortens the next gap. |
| Hard words | A word you have forgotten 8 times is flagged with a tip: try a mnemonic or say it in a sentence. |
| Daily focus unit | One unit per day, rotating in curriculum order (level, then unit). It always differs from yesterday's unit and skips units with nothing left to introduce. If today's unit runs out, the next unit takes over. You can't pick the unit. |
| New-card batches | New cards come in a fixed batch of 5. The same 5 stay until each one is verified, which means you answered it right in both directions. Then the next 5 start automatically. A card you get wrong again holds the batch back until you get it right. Quitting, or coming back another day, continues the same batch exactly where you stopped, including recalls you hadn't finished. |
| Session mix | The app decides. Reviews that are due come between new words, a few at a time, so a backlog never blocks new words and new words never starve your reviews. |
| Extra practice | When nothing is due and no new cards are left, the app offers **extra practice** on the cards due soonest. A success there doesn't change the schedule, and a miss brings the card back. |
| Timer | Counts active time only and pauses after 30 seconds without a key press or click. The minutes are saved every few seconds and per day, so they are still there when you close and reopen the app (Home and the practice screen show them). The daily goal (30 minutes by default) only fills a progress bar. |
| Answer checking | `a / b` lists alternatives, and `(…)` marks optional words or hints. A leading English *to*, *the* or *a* is optional. A missing or wrong Dutch *de* or *het* makes the answer almost correct. |
| Sentence checking | A translated sentence also ignores extra spaces, curly versus straight quotes, dashes, apostrophes and hyphens versus spaces (*zonne-energie*, *zonne energie*), and allows about one typo per ten characters. Missing words and word order still count. Only the dataset's translation is accepted, so another correct translation shows as *not quite*: compare it with the one shown. |
| Learned | A card counts as learned when both directions have an interval of at least 21 days. The Curriculum screen shows this per unit. |
| Themes | Light, dark or follow the system. |

## Settings

Open **Settings** with **Ctrl+,** (Cmd+, on macOS).

- **Active levels:** which levels to learn from. By default, every level that has a dataset.
- **Daily time goal:** target practice time, 30 minutes by default. It can't be turned off and changes in steps of 5 minutes (5 to 600).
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

- **My answer was marked wrong because of a typo.** A small typo counts as *almost correct*, which the schedule treats as Hard rather than a miss. Anything further off, such as a different word, counts as wrong. Typing strictness is fixed and can't be changed.
- **I want to start over.** Close the app and delete the data folder listed above. The next start creates a fresh database.
