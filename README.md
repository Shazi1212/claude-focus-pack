# The FOCUS pack

A 25-minute focus timer with a 5-minute break, played by a marble machine. Every minute one marble drops silently into a glass column, so you can see the time pass without hearing it. After 25 marbles the bells ring for your break; after 5 more the round is done. Everything you hear is a marble hitting something. The machine plays calm music the whole time, and it never repeats.

## Just use it

- **Watch it:** the full timer is on YouTube: https://youtu.be/6AvU0lkG4_s
- **Listen to it:** [focus-timer-25-5.mp3](https://github.com/Shazi1212/claude-focus-pack/releases/download/v1/focus-timer-25-5.mp3) (also in `finished/` inside FOCUS-pack.zip) is the timer as audio only (30 min 43 s, no voice). Put it on your phone or in your headphones and press play when you start. The minutes pass silently; you will hear the bells when the 25 minutes are up and again when the break ends.

## Make your own

You need Python 3 with numpy and scipy, and Node for HyperFrames.

```bash
python3 focus.py
python3 sound.py
python3 mix_long.py
./render_long.sh
```

`focus.py` writes the music and runs the physics (`t/focus.json`). `sound.py` turns every hit into sound (`t/focus.wav`). `mix_long.py` sets the level. `render_long.sh` draws the machine with HyperFrames in 5-minute chunks, joins them and adds the sound: `focus-timer-25-5.mp4`.

For another rhythm, change `FOCUS_MIN` and `BREAK_MIN` at the top of `focus.py`. The column holds about 34 marbles, so for longer sessions give `PROMPT.md` to Claude Code: it can make each marble two minutes.

## How it works

- **The music** is written by code in `focus.py`: chords that change every two bars, melodies that walk only on the five notes C D E G A, so no two notes ever clash. A seeded random generator makes it vary for 30 minutes and come out the same on every run.
- **The bars:** 18 tuned bars hang on cords. To play a note, a marble is fired up out of a glass tube, hits its bar from below and falls back.
- **The minute marbles:** the code tries angles for a felt pad until a marble from the hopper glances off it and drops cleanly into the column. Each marble is timed so it lands exactly on its minute. They make no sound on purpose: only the alarm breaks the music.
- **The alarm:** the code places 8 bells so one falling marble hits a new one every eighth of a second.
- **The physics** is a small 2D simulation: gravity, collisions with bounce and friction, 2400 steps a second. The sound is made from the hits the simulation recorded, not from the score.
- **Honest limits:** marbles do not collide with each other in the simulation, so the scheduler keeps them apart and the script checks it (it prints the number of touching marbles; it is 0).

MIT licence: use it, change it, share it.
