# subtitle-kit

Fix subtitle timing and pair two languages in one track. The [sample SRT](examples/zh.srt) has four cues, a 250 ms overlap and a repeated line. The [bilingual result](examples/bilingual.srt) has three cues.

![Chinese and English subtitles on the same frame](docs/bilingual.png)

## Clean, shift and merge

Use Python 3.10 or newer.

~~~sh
python -m pip install -r requirements.txt
python subkit.py check examples/zh.srt
~~~

The checker exits with 1 when it finds a problem. Here, cue 2 starts before cue 1 ends, and cue 3 repeats cue 2.

~~~sh
python subkit.py clean examples/zh.srt --trim -o clean.srt
python subkit.py shift clean.srt --ms -350 -o early.srt
python subkit.py merge early.srt examples/en.srt -o bilingual.srt
python subkit.py check bilingual.srt
~~~

Skip `--trim` if two speakers are meant to overlap. Negative shifts move cues earlier.

### Why the nearest start time can be wrong

Suppose the Chinese cues start at 1.0 and 1.3 seconds, and the English cues at 0.8 and 1.1. Pairing 1.0 with its nearest neighbor, 1.1, leaves the second line stranded.

The merger keeps both tracks in order, matches as many lines as it can and breaks ties by minimizing total time difference. The default tolerance is 350 ms. Set `--tolerance` to change it. Unmatched cues stay in the output.

## Correct drift

If the first line needs another 150 ms and the last needs 550 ms, use [timing anchors](examples/anchors.csv). Both columns must increase. Each value can be an integer in milliseconds or a timestamp.

~~~sh
python retime.py examples/bilingual.srt examples/anchors.csv
python retime.py examples/bilingual.srt examples/anchors.csv -o mapped.srt
python review.py examples/bilingual.srt --pause 500 --json timing.json
~~~

Without `-o`, `retime.py` prints a preview. Between anchors it interpolates linearly. Outside them it keeps the nearest offset unless you pass `--extend`. In the [retimed file](examples/mapped.srt) the first cue starts at 1.0 s and the last ends at 8.2 s.

The [timing report](examples/timing.json) leaves out the dialogue. Overlapping screen time counts once. Reading speed includes both lines of bilingual text.

## Convert or extract a track

~~~sh
python subkit.py convert bilingual.srt --to vtt
python subkit.py batch examples --to ass -o converted
python subkit.py extract movie.mkv --track 0 -o extracted.srt
~~~

Only extraction needs FFmpeg. Tracks start at zero and must contain text. SRT can't keep every ASS effect.

The reader handles UTF-8, GB18030 and BOM-marked UTF-16. Use `--encoding gbk` to override detection. Output is UTF-8 and existing files are left alone.

Tests run with `python -m pytest -q` after installing pytest.
