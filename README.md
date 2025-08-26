Piano plot (Personal project)

 ![alt text](piano-plot.png)

This is an experimental MIDI visualiser written using the Pygame and Mido libraries.

The display consists of several windows, for displaying note velocities and durations, and a piano roll. 

When notes are played on a MIDI input device connected via USB, the note velocities and time elapsed since the last note are displayed in labelled vertical bars, whose color corresponds to the note played.

There is also a piano roll showing the full length of the piano keyboard, and coloured bars for each note played. (I started implementing a feature to group nearby notes into vertically-aligned chords, but this proved tricky and I abandoned it.)

As more notes are played, these visualisations will wrap around the screen horizontally, and old notes will fade. Also, the piano roll notes always have the same width, regardless of duration. I found this to be an interesting static variation on the usual scrolling style.

It has the ability to record, replay and save MIDI performances. However I discovered the timing is noticeably inaccurate. Profiling revealed that the issue lay in Pygame's text rendering, which introduces an enormous bottleneck.
The only workarounds would be to use a different library for text, to abandon text displays altogether when recording... or to move to a different language like C++. :-)

You can see it in action (including dodgy timing - facepalm -) in this recording on YouTube.
https://www.youtube.com/watch?v=W6evgJpXndI
