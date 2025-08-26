import mido
import pygame
import pygame_gui
import sys
from array import array
from math import sqrt, log2
from collections import defaultdict
from datetime import datetime

from pygame_gui.windows.ui_file_dialog import UIFileDialog
from pygame_gui.elements.ui_text_entry_line import UITextEntryLine
from pygame_gui.elements.ui_button import UIButton

from time import monotonic_ns
#from timeit import timeit



import time


# TODO:


# Reduce time for: 


# Show latest chord as soon as it is confirmed

# Add sub-part for velocities/durations per 12 notes

# target mode: color text green if it's within limits, red if not
# add statistic for % of hits (within limits)



# Pause and resume playback, arrow keys to go back and forth (will be useful for chord annotation)
# show note names when navigating. Up and down to move the note


# Note: I had to pip install python-rtmidi to make mido work.
# Apparently it interferes with rtmidi, and whichever one is installed last will be used.


############### Helpers

# Globals dictionary.
# I wanted to try this way of avoiding the "global" keyword.
# And an experiment: a recursive definition allowing "convenient" nested namespaces.
# Disadvantage is that this never gives a KeyError, only an empty dictionary.
# And is probably time-inefficient.
def nesteddefaultdict():
    return defaultdict(lambda : nesteddefaultdict())


#g = nesteddefaultdict()
g = defaultdict(lambda : None)

def timeit(f):
    if not g["profiled-funcs"]:
        g["profiled-funcs"] = {}
    if f.__name__ not in g["profiled-funcs"]:
        g["profiled-funcs"][f.__name__] = [0, 0]

    #g["profiling." + f.__name__ + ".time"] = 0
    #g["profiling." + f.__name__ + ".count"] = 0
    def timed(*args, **kw):
        ts = monotonic_ns()
        result = f(*args, **kw)
        te = monotonic_ns() 
        t, c = g["profiled-funcs"][f.__name__]
        g["profiled-funcs"][f.__name__][0] += te - ts
        g["profiled-funcs"][f.__name__][1] += 1

        #print 'func:%r args:[%r, %r] took: %2.4f sec' % \
        #  (f.__name__, args, kw, te-ts)
        return result
    return timed




previous_commands = []

@timeit 
def breakpoint(where=""):
    print("Reached breakpoint", where)
    s = ""
    while True:
        print("Previous searches:")
        for i in range(len(previous_commands)):
            print(i, previous_commands[i])
        s = input("Substring of global variable names, 'prof', or number (Enter to quit):")
        if s == "":
            break
        if s.isdigit():
            s = previous_commands[int(s)]
        elif s not in previous_commands:
            previous_commands.append(s)
        
        if s == "prof":
            ratio = lambda p: (0 if p[1][1] == 0 else p[1][0] / p[1][1])
            pairs = list(g["profiled-funcs"].items())
            total = sum([ p[1][0] for p in pairs ])
            #waiting = [ p[1][0] for p in pairs if p[0] == "wait" ] # Yeah I know
            pairs = [p + (round(p[1][0] * 100 / total, 1),) for p in pairs]
            pairs.sort(key=lambda p : p[2])
            for p in pairs:
                print(f"{p[0]: <25}Percent:{p[2]: <6}Time: {int(p[1][0] / 1000000): <6}\tTime/call: {int(ratio(p) / 1000000): <6}\tCalls: {p[1][1]: <6}")
        else:
            for key in g:
                if s in key:
                    print(key + ": " + str(g[key]))

        #print("Value of", s)
        #x = g
        #for k in p:
        #    x = x[k]
        #print(x)
        print()
        



@timeit
def remove_gui_element(name, rect=None):    
        if rect:
            pygame.draw.rect(g["ui.screen.surface"], (0, 0, 0), rect)   
        else:            
            pygame.draw.rect(g["ui.screen.surface"], (0, 0, 0), g["ui." + name].get_relative_rect())
        g["ui." + name].kill()
        g["ui." + name] = None
        g["ui.manager"].update(0) # No idea how it works but only way I could remove from screen
        init_screen() # Easiest just to redraw everything until top-level GUI elements have a home

@timeit
def text(surface, text, x, y, size=20, color=(255, 255, 255)):
        return 
        #font = pygame.font.Font('freesansbold.ttf', 32)
        font = pygame.font.SysFont(None, size)
        textobj = font.render(text, True, color)
        rect = textobj.get_rect()
        rect.center = (x, y)
        surface.blit(textobj, rect)

@timeit
def wireframe(surface, rect=None, color=(255, 255, 255), border=1):
        border = int(border)
        if rect == None:
            rect = [border,
                    border,
                    surface.get_width() - border * 2, 
                    surface.get_height() - border * 2]
        x, y, width, height = map(int, rect)
        #print(x, y, width, height)
        pygame.draw.lines(surface, color, True, [(x, y), (x + width, y), (x + width, y + height), (x, y + height)], width=border)

@timeit
def update_surface_dimensions(name, subtree, horizontals, rect):
    if len(subtree) == 0:
        g["ui." + name + ".surface"] = g["ui.screen.surface"].subsurface(rect)
        g["ui." + name + ".needs-redraw"] = True
    else:
        space = 0
        offset = 0
        for (n, s, r) in subtree: # Subtree name and proportion of space
            if horizontals:
                space = r * rect[3]
                update_surface_dimensions(n, s, False, [rect[0], offset, rect[2], space])
            else:
                space = r * rect[2]
                update_surface_dimensions(n, s, True, [offset, rect[0], space, rect[3]])
            offset += space


@timeit
def redraw_surfaces(tree):
    for name, subtree, _ in tree:
        if g["ui." + name + ".needs-redraw"]:
            redraw(name)
            redraw_surfaces(subtree)
            g["ui." + name + ".needs-redraw"] = False


@timeit
def margins(name):

    surface = g["ui." + name + ".surface"]
    width=surface.get_width()
    height=surface.get_height()
    if isinstance(g["ui." + name + ".margin_left"], int):
        margin_left = g["ui." + name + ".margin_left"]
    else:
        margin_left = 15
    if isinstance(g["ui." + name + ".margin_top"], int):
        margin_top = g["ui." + name + ".margin_top"]
    else:
        margin_top = 35
    if isinstance(g["ui." + name + ".margin_right"], int):
        margin_right = g["ui." + name + ".margin_right"]
    else:
        margin_right = 15
    if isinstance(g["ui." + name + ".margin_bottom"], int):
        margin_bottom = g["ui." + name + ".margin_bottom"]
    else:
        margin_bottom = 15

    return [margin_left, margin_top, margin_right, margin_bottom, width - margin_left - margin_right, height - margin_top - margin_bottom]

@timeit
def frame(name):
    surface = g["ui." + name + ".surface"]
    title = g["ui." + name + ".title"]
    wireframe(surface, border=3)
    width=surface.get_width()
    height=surface.get_height()
    wireframe(surface, border=3)
    
    margin_left, margin_top, margin_right, margin_bottom, width, height = margins(name)
    text(surface, title, margin_left + width / 2, 20, size=30)
    #wireframe(surface, [margin_left, margin_top, width, height], border=1)


@timeit
def reset_stats(name):
    g["stats." + name + ".values"] = array('I', [0] * g["stats." + name + ".buffer-size"])
    g["stats." + name + ".buffer-index"] = -1
    g["stats." + name + ".buffer-full"] = False # Easy way to manage ring buffer 
    for stat in ["min", "max", "std-dev", "mad"]:
        g["stats." + name + "." + stat] = None
    for stat in ["sum", "sum-mad", "sum-std-dev", "count"]:
        g["stats." + name + "." + stat] = 0
    g["ui." + name + ".needs-redraw"] = True


@timeit
def recalculate_stats(name, new_value):
    # Update the ring buffer
    new_value = int(new_value)
    
    # Move the index along, noting if the buffer now needs to wrap
    i = g["stats." + name + ".buffer-index"] + 1
    #breakpoint("1")
    if i == g["stats." + name + ".buffer-size"]:
        g["stats." + name + ".buffer-full"] = True
        i = 0
    else:
        g["stats." + name + ".count"] += not g["stats." + name + ".buffer-full"]
    g["stats." + name + ".buffer-index"] = i
    #breakpoint("2")

    recalc_min = False
    recalc_max = False
    if g["stats." + name + ".buffer-full"]:
        oldest_value = g["stats." + name + ".values"][i]
        g["stats." + name + ".sum"] += new_value - oldest_value
        g["stats." + name + ".sum-mad"] += abs(new_value - g["stats." + name + ".target"]) - abs(oldest_value - g["stats." + name + ".target"])
        g["stats." + name + ".sum-std-dev"] += (new_value - g["stats." + name + ".target"]) ** 2 - (oldest_value - g["stats." + name + ".target"]) ** 2
        if g["stats." + name + ".min"] > new_value:
            g["stats." + name + ".min"] = new_value
        elif oldest_value == g["stats." + name + ".min"]:
            recalc_min = True

        if g["stats." + name + ".max"] < new_value:
            g["stats." + name + ".max"] = new_value
        elif oldest_value == g["stats." + name + ".max"]:
            recalc_max = True
    else:
        g["stats." + name + ".sum"] += new_value
        g["stats." + name + ".sum-mad"] += abs(new_value - g["stats." + name + ".target"])
        g["stats." + name + ".sum-std-dev"] += (new_value - g["stats." + name + ".target"]) ** 2
        if g["stats." + name + ".min"] is None or g["stats." + name + ".min"] > new_value:
            g["stats." + name + ".min"] = new_value
        if g["stats." + name + ".max"] is None or g["stats." + name + ".max"] < new_value:
            g["stats." + name + ".max"] = new_value

    g["stats." + name + ".values"][i] = new_value

    if recalc_min:
        g["stats." + name + ".min"] = min(g["stats." + name + ".values"]) # Shikata ga nai
    if recalc_max:
        g["stats." + name + ".max"] = max(g["stats." + name + ".values"]) # Nigata ga Shai

    g["stats." + name + ".std-dev"] = int(sqrt(g["stats." + name + ".sum-std-dev"] / g["stats." + name + ".count"]))
    g["stats." + name + ".mad"] = int(g["stats." + name + ".sum-mad"] / g["stats." + name + ".count"])

indent_level = 0
prefix = ""
@timeit
def display_globals(g):
    global prefix
    if isinstance(g, defaultdict):
        for key, value in g.items():
            prefix += key + "."
            display_globals(value)
            prefix = prefix.rsplit(".", 2)[0] + "."
    elif isinstance(g, list):
        if len(g) < 7:
            print(prefix + str(g))
        else:
            print(prefix + str(g[0:2]) + "..." + str(g[-3:]))
    else:
        print(prefix + str(g))

################## Code



@timeit
def init_settings():
    g["screen.width"] = 1020
    g["screen.height"] = 1020
    g["time.bpm"] = 120
    g["time.ticks_per_beat"] = 480  # Resolution of the MIDI file
    g["time.ticks_per_ms"] = g["time.bpm"] * g["time.ticks_per_beat"] / 60000
    g["time.ms_before_save"] = 10000
    g["time.frame_rate"] = 600
    g["gfx.n_bars"] = 40
    g["gfx.ms_elapsed_max"] = 1.25 * 60000 / g["time.bpm"] # 1.25 for "padding"
    g["ui.piano_map"] = ["A", "W", "S", "E", "D", "F", "T", "G", "Y", "H", "U", "J"]
    g["stats.velocities.buffer-size"] = 10
    g["stats.durations.buffer-size"] = 10
    g["ui.velocities.exclusion_prop"] = 0.3
    g["ui.durations.exclusion_prop"] = 0.3
    g["ui.controls"] = {
        "P": "playback", 
        "R": "rename-file",
        "L": "load", 
        " ": "clear-screen", 
        "Z": "octave+", 
        "X": "octave-", 
        "C": "velocity+", 
        "V": "velocity-", 
        "B": "sustain+", 
        "N": "sustain-", 
        "O" : "debug",
        "M" : "metronome",
        "Q": "quit",
        "B": "toggle-sharp-flat",
        }
    g["ui.note-names-flat"] = ["A", "Bb", "B", "C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab"]
    g["ui.note-names-sharp"] = ["A", "A#", "B", "C", "C#", "D", "D#", "E", "F", "F#", "G", "A#"]
    g["ui.display-notes-sharp"] = True
    g["ui.durations.chord-delta"] = 100

@timeit
def init_global_objects():
    g["gfx.current_bar"] = -1 # Ugly way to ensure we "arrive" on bar 0
    
    g["time.clock"] = pygame.time.Clock()
    #g["time.previous"] = monotonic_ns() * 1000000

    g["metronome.ms-until-tick"] = 0
    g["metronome.tick-sound"] = pygame.mixer.Sound("tick.wav")
    g["metronome.tick-sound"].set_volume(0.5)

    g["midi.existing_devices"] = set()
    g["midi.input_ports"] = {}

    g["ui.octave"] = 4
    g["ui.velocity"] = 32
    g["ui.metronome-speed"] = 100

    g["ui.file-prefix"] = "Recording"

    # Pane-specific initialisation
    g["ui.velocities.values"] = [[] for i in range(g["gfx.n_bars"])]
    g["ui.durations.values"] = [None] * g["gfx.n_bars"]
    # Has no visible surface in the UI; used to provide colours to other parts
    g["ui.notes.values"] = [[]] * g["gfx.n_bars"]

    g["ui.velocities.title"] = "Velocities (0-127)"
    g["ui.durations.title"] = "Durations (ms)"
    g["ui.piano-roll.title"] = "Piano roll and chords"
    #g["ui.piano-roll.margin_top"] = 30
    g["ui.velocities.margin_bottom"] = 25
    g["ui.durations.margin_bottom"] = 25

    reset_stats("velocities")
    reset_stats("durations")
    
    g["stats.velocities.target"] = 0
    g["stats.durations.target"] = 0
    g["stats.durations.target-subdivisions"] = 1
    g["stats.durations.subdivision"] = 1
    #g["stats.durations.target-beats-per-bar"] = 1
    g["midi.delta_since_last_note_on"] = 0

@timeit
def init_recording():
    g["midi.new_messages"] = [] # All kinds
    g["midi.new_notes_on"] = [] # Just notes down
    g["midi.messages_to_save"] = []
    # This is complicated. There are two notions of time: the MIDI delta, and the time
    # elapsed since the last note down (used in the graphics).
    g["midi.delta_since_last_message"] = 0
    g["midi.delta_since_last_note_on"] = g["gfx.ms_elapsed_max"]
    g["time.ms_since_last_note_on"] = 0
    # I don't think "length_of_previous_note" is needed ?
    # g["time.length_of_previous_note"] = None
    g["midi.playback_iterator"] = None
    g["time.playback_delta"] = 0
    g["midi.playback_next"] = None
    g["time.playing_back"] = False

@timeit
def init_screen():
    g["ui.manager"] = pygame_gui.UIManager((g["screen.width"], g["screen.height"]))
    g["ui.screen.surface"] = pygame.display.set_mode(
        (g["screen.width"], g["screen.height"]), 
        pygame.RESIZABLE | pygame.SRCALPHA)
    
    # tree = vertical = [ horizontals with ratios ]    horizontal = [  verticals with ratios ]
    # Single horizontal or vertical: leave out the ratio (it has to be 1 = 100% anyway)
    
    #g["ui.structure"] = [("velocities", [], 0.25), ("piano-roll", [], 0.5), ("durations", [], 0.25)]
    #g["ui.structure"] = [("velocities", [], 0.15), ("piano-roll", [], 0.7), ("durations", [], 0.15)]
    g["ui.structure"] = [("velocities", [], 0.3), ("durations", [], 0.3), ("piano-roll", [], 0.4)]


    update_surface_dimensions("screen", g["ui.structure"], True, g["ui.screen.surface"].get_rect())
    g["ui.screen.surface"].fill((0,0,0))

    for name in ["velocities", "durations"]:
        g["ui." + name + ".side-prop"] = 0.12
        root_x, root_y = g["ui." + name + ".surface"].get_offset()
        w = 100
        h = 30
        x = root_x + g["ui." + name + ".surface"].get_width() * g["ui." + name + ".side-prop"] * 0.5 - w * 0.5
        y = root_y + g["ui." + name + ".surface"].get_height() * 0.8
        
        if isinstance(g["stats." + name + ".clear"], UIButton):
            g["stats." + name + ".clear"].set_position((x, y))
            g["stats." + name + ".clear"].set_dimensions((w, h))
        #else:
            #g["stats." + name + ".clear"] = UIButton(
            #relative_rect=pygame.Rect(x, y, w, h), manager=g["ui.manager"], text="Clear")
    
        w = 100
        h = 25
        x = root_x + g["ui." + name + ".surface"].get_width() * g["ui." + name + ".side-prop"] * 0.5 - w * 0.5
        y = root_y + g["ui." + name + ".surface"].get_height() * 0.15
    
        if isinstance(g["stats." + name + ".target-textbox"], UITextEntryLine):
            g["stats." + name + ".target-textbox"].set_position((x, y))
            g["stats." + name + ".target-textbox"].set_dimensions((w, h))
        #else:
            #g["stats." + name + ".target-textbox"] = UITextEntryLine(
            #relative_rect=pygame.Rect(x, y, w, h), manager=g["ui.manager"], initial_text="")
            #g["stats." + name + ".target-textbox"].set_allowed_characters("numbers")

    # Explicitly set to None whenever they don't exist
    g["ui.rename-file"] = None
    g["ui.load"] = None
    redraw_surfaces(g["ui.structure"])

@timeit
def prepare_for_input():
    if g["midi.new_notes_on"]:
        g["midi.new_notes_on"] = []
        # I don't think "length_of_previous_note" is needed ?
        #g["time.length_of_previous_note"] = g["time.ms_since_last_note_on"]
        g["time.ms_since_last_note_on"] = 0 # Updated just before next batch of
                            # new notes, so it can be picked up by graphics before being lost.
    g["midi.new_messages"] = []


@timeit
def check_for_keyboard_input():
    events = pygame.event.get()
    for event in events:
        
        if event.type == pygame.VIDEORESIZE:
            g["ui.screen.surface"] = pygame.display.set_mode((event.w, event.h), pygame.RESIZABLE)
            g["ui.screen.needs-redraw"] = True
            init_screen()
        # Escape key takes you out of GUI sub-menus
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if g["ui.rename-file"] is not None and g["ui.rename-file"].is_focused:
                remove_gui_element("rename-file", pygame.Rect(g["screen.width"] / 2 - 2 * 70, 200 + 0, g["screen.width"] / 4 + 2 * 70, 30))
            elif g["ui.load"] is not None:# and g["ui.load"].is_focused:
                remove_gui_element("load")
                
        if event.type == pygame_gui.UI_TEXT_ENTRY_FINISHED:
            if event.ui_element == g["ui.rename-file"]:
                g["ui.file-prefix"] = g["ui.rename-file"].text
                remove_gui_element("rename-file", pygame.Rect(g["screen.width"] / 2 - 2 * 70, 200 + 0, g["screen.width"] / 4 + 2 * 70, 30))
            elif event.ui_element == g["stats.velocities.target-textbox"]:
                if g["stats.velocities.target-textbox"].text == "":
                    g["stats.velocities.target-textbox"].text = "0"
                target = int(g["stats.velocities.target-textbox"].text)
                g["stats.velocities.target"] = target
                g["stats.velocities.target-textbox"].unfocus()
                g["ui.velocities.needs-redraw"] = True
            elif event.ui_element == g["stats.durations.target-textbox"]:
                if g["stats.durations.target-textbox"].text == "":
                    g["stats.durations.target-textbox"].text = "0"
                target = int(g["stats.durations.target-textbox"].text)
                """
                target_bpm = int(g["stats.durations.target-textbox"].text)
                if target_bpm > 0:
                    # Convert to ms
                    target = int(60000 / target_bpm)
                    if target < 30 or target > 10000:
                        target = 0
                """ #removed indent below
                g["stats.durations.target"] = target
                g["stats.durations.target-textbox"].unfocus()
                g["ui.durations.needs-redraw"] = True
        elif event.type == pygame_gui.UI_BUTTON_PRESSED:
            print("Pressed button: ", event.ui_element)
            if g["ui.load"] is not None:
                if event.ui_element == g["ui.load"].ok_button:
                    path = g["ui.load"].current_file_path
                    print("Attempting to load:", path, "...")
                    mid = mido.MidiFile(path)
                    g["midi.messages_to_playback"] = mid.tracks[0]
                    g["midi.playback_iterator"] = iter(g["midi.messages_to_playback"])
                    g["midi.playback_next"] = next(g["midi.playback_iterator"])
                    print("File loaded.")
                    #print(g["midi.messages_to_playback"])
                    remove_gui_element("load")
                elif event.ui_element == g["ui.load"].cancel_button:
                    print("File loading cancelled.")
                    remove_gui_element("load")
            elif event.ui_element == g["stats.velocities.clear"]:
                print("Clearing velocity stats.")
                reset_stats("velocities")

            elif event.ui_element == g["stats.durations.clear"]:
                print("Clearing duration stats.")
                reset_stats("durations")
                

        elif event.type == pygame.KEYDOWN and event.key < 0x10FFFF and (g["ui.rename-file"] is None or not g["ui.rename-file"].is_focused):
            key = chr(event.key).upper()
            if key in g["ui.controls"]: 
                cmd = g["ui.controls"][chr(event.key).upper()]
                print(f"Received {cmd} command")
                if cmd == "debug":
                    breakpoint("debug-command")
                if cmd == "toggle-sharp-flat":
                    g["ui.display-notes-sharp"] = not g["ui.display-notes-sharp"]
                    g["ui.velocities.needs-redraw"] = True
                    g["ui.durations.needs-redraw"] = True
                if cmd == "quit":
                    g["running"] = False
                elif cmd == "rename-file":
                    g["ui.manager"].update(0)
                    text(g["ui.screen.surface"], "File name:", g["screen.width"] / 2 - 70, 200 + 15, size=25, color=(196,196,196))
                    g["ui.rename-file"] = UITextEntryLine(
                        relative_rect=pygame.Rect(g["screen.width"] / 2, 200, g["screen.width"] / 4, 30), manager=g["ui.manager"], initial_text="Recording")
                    g["ui.rename-file"].focus()
                    #g["ui.rename-file"].select_range = [0, len(g["ui.rename-file"].text)]
                elif cmd == "playback":
                    if ["recording"] == True:
                        print("Please wait for existing MIDI data to be saved.")
                    else:
                        g["time.playing_back"] = True
                elif cmd == "load":
                    if ["recording"] == True:
                        print("Please wait for existing MIDI data to be saved.")
                    else:
                        g["ui.load"] = UIFileDialog(rect=pygame.Rect(g["screen.width"] * 0.25, g["screen.height"] * 0.25, g["screen.width"] * 0.5, g["screen.height"] * 0.5), manager=g["ui.manager"], initial_file_path='.')                        
                        #if event.ui_element == load.ok_button:
                        #    print(load.current_file_path)
                elif cmd == "debug":
                    print(g)
                elif cmd == "clear-screen":
                    g["ui.screen.surface"].fill((0,0,0))
                    pygame.display.flip()
                elif "octave" in cmd:
                    g["ui.octave"] += 1 if cmd[-1] == "+" else -1
                    g["ui.octave"] = min(max(g["ui.octave"], 0), 7)
                elif "velocity" in cmd:
                    g["ui.velocity"] += 32 if cmd[-1] == "+" else -32
                    g["ui.velocity"] = min(max(g["ui.velocity"], 0), 127)
                elif "sustain" in cmd:
                    g["midi.new_messages"].append(
                        mido.Message('control_change', channel=0, control=64, value=127 if cmd[-1] == "+" else 0, 
                            time=int(g["midi.delta_since_last_message"] * g["time.ticks_per_ms"])))
                    g["midi.delta_since_last_message"] = 0
            elif key in g["ui.piano_map"]:
                print(f"Received piano key {key}")
                g["midi.new_messages"].append(
                    (mido.Message('note_on', channel=0, 
                            note=12 * g["ui.octave"] + 3 + g["ui.piano_map"].index(key), 
                            velocity=g["ui.velocity"],
                            time=int(g["midi.delta_since_last_message"])), "user"))

        elif event.type == pygame.KEYUP and event.key < 0x10FFFF:
            key = chr(event.key).upper()
            if key in g["ui.piano_map"]:
                g["midi.new_messages"].append(
                    (mido.Message('note_off', channel=0, 
                            note=12 * g["ui.octave"] + g["ui.piano_map"].index(key), 
                            velocity=g["ui.velocity"],
                            time=int(g["midi.delta_since_last_message"])), "user"))

        g["ui.manager"].process_events(event)


@timeit
def handle_midi_messages():
    # Update device list
    available_devices = mido.get_input_names()
    new_devices = set(available_devices) - set(g["midi.existing_devices"])
    if new_devices:
        print("New MIDI device(s) connected:")
        for device in new_devices:
            print("Device Name:", device)
        g["midi.existing_devices"].update(new_devices)
        for device in new_devices:
            input_port = mido.open_input(device)
            g["midi.input_ports"][device] = input_port

    # Collect incoming messages from MIDI devices (in addition to those from keyboard etc.)
    g["midi.new_messages"] += [(m, "user") for _, p in g["midi.input_ports"].items() for m in p.iter_pending()]

    # Add any messages resulting from playback
    if g["time.playing_back"] and g["time.playback_delta"] >= g["midi.playback_next"].time:
        g["midi.new_messages"].append((g["midi.playback_next"], "playback"))
        g["time.playback_delta"] -= g["midi.playback_next"].time
        try:
            g["midi.playback_next"] = next(g["midi.playback_iterator"])
            #print("Next playback:", g["midi.playback_next"])
        except StopIteration:
            print("Finished playback.")
            g["time.playing_back"] = False

    # Process all new messages
    #if g["midi.new_messages"]:
    #    print(g["midi.new_messages"])
    for message, source in g["midi.new_messages"]:
        #print("Received ", message)
        if message.type == "note_on":
            
            g["ui.velocities.needs-redraw"] = True
            g["ui.durations.needs-redraw"] = True
            g["ui.piano-roll.needs-redraw"] = True
            #g["ui.piano-roll.redrawn-while-waiting"] = False

            if not g["recording"] and source == "user":
                print("Note entered by user -- recording started.")
                g["recording"] = True

            note_type = message.note
            note_vel = message.velocity

            if g["midi.delta_since_last_note_on"] > 0:
                g["gfx.current_bar"] = (g["gfx.current_bar"] + 1) % g["gfx.n_bars"]
                g["ui.velocities.values"][g["gfx.current_bar"]] = []
                g["ui.durations.values"][g["gfx.current_bar"]] = g["midi.delta_since_last_note_on"]
                if g["stats.durations.target"] > 0 and g["midi.delta_since_last_note_on"] <= 2 * g["stats.durations.target"]:
                    recalculate_stats("durations", g["midi.delta_since_last_note_on"])
                g["ui.notes.values"][g["gfx.current_bar"]] = []

            if g["stats.velocities.target"] > 0 and note_vel <= 2 * g["stats.velocities.target"]:
                recalculate_stats("velocities", note_vel)
            g["ui.velocities.values"][g["gfx.current_bar"]].append(note_vel)

            g["ui.notes.values"][g["gfx.current_bar"]].append(note_type)
            
            g["midi.new_notes_on"].append((note_type, note_vel, 
                int(g["midi.delta_since_last_note_on"])))
            g["midi.delta_since_last_note_on"] = 0
            
        g["midi.messages_to_save"].append(message.copy(
            time=int(g["midi.delta_since_last_message"]
                    * g["time.ticks_per_ms"])))
        g["midi.delta_since_last_message"] = 0

            
@timeit
def redraw(name):
    white = (255, 255, 255)

    g["ui." + name + ".surface"].fill((0, 0, 0))

    margin_left, margin_top, margin_right, margin_bottom, width, height = margins(name)
    
    transparent_layer = None
    
    @timeit
    def stats_side_bar(name):
        return
        nonlocal width, height, margin_left
        side_prop = g["ui." + name + ".side-prop"]
        side_width = side_prop * width
        text(g["ui." + name + ".surface"], f"Target: {g['stats'][name]['target']}", side_width * 0.5, height * 0.5)
        text(g["ui." + name + ".surface"], f"Min: {g['stats'][name]['min']}", side_width * 0.5, height * 0.6)
        text(g["ui." + name + ".surface"], f"Max: {g['stats'][name]['max']}", side_width * 0.5, height * 0.7)
        text(g["ui." + name + ".surface"], f"Std.dev: {g['stats'][name]['std-dev']}", side_width * 0.5, height * 0.8)
        text(g["ui." + name + ".surface"], f"MAD: {g['stats'][name]['mad']}", side_width * 0.5, height * 0.9)
        margin_left += side_width
        width *= 1 - side_prop

    @timeit
    def barchart(name, intensity_no_target, intensity_with_target, target_condition, mode):
        
        nonlocal height
        calc_intensity = None
        bar_width = None
        bar_margin_x = None
        #fade = None
        #fade_inc = None
        x = None

        @timeit
        def calc_general():
            nonlocal bar_width, bar_margin_x, x #fade, fade_inc
            bar_width = (width - 10) / g["gfx.n_bars"] # 10 for an extra 5px pad for first and last bars
            bar_margin_x = bar_width * 0.1 # Internal to a bar
            
            #fade = 1 - g["gfx.current_bar"] / g["gfx.n_bars"]
            #fade_inc = 1 / g["gfx.n_bars"]
            x = bar_margin_x + 5

        @timeit
        def drawlines():
            if target_condition:
                lowy = height * (0.5 - g["ui." + name + ".exclusion_prop"]) + 10
                midy = height * 0.5 + 10
                highy = height * (0.5 + g["ui." + name + ".exclusion_prop"]) + 10                
                pygame.draw.line(g["ui." + name + ".surface"], (128, 96, 96), (margin_left, margin_top + highy), (margin_left + width, margin_top + highy))
                pygame.draw.line(g["ui." + name + ".surface"], (112, 112, 128), (margin_left, margin_top + midy), (margin_left + width, margin_top + midy))
                pygame.draw.line(g["ui." + name + ".surface"], (96, 128, 128), (margin_left, margin_top + lowy), (margin_left + width, margin_top + lowy))
        
        @timeit
        def drawbars():
            nonlocal x, height, calc_intensity, bar_width, bar_margin_x
            i = None
            v = 0
            vs = None
            @timeit
            def calc_v_or_vs():
                nonlocal v, vs
                if mode=="multi":
                    vs = g["ui." + name + ".values"][i] # Each "bar" can have several values
                    if vs:
                        v = max(vs)
                    else:
                        v = None
                elif mode=="single":
                    v = g["ui." + name + ".values"][i]

            intensity = None
            bar_height = None
            y = None
            note_value = None
            note_names = None
            @timeit
            def calc_for_bar():
                nonlocal intensity, bar_height, y, note_value, note_names
                intensity = calc_intensity(v)
                bar_height = (height - 20) * intensity
                y = height - bar_height
                
                # Always have text for value/maximum  and note name
                note_value = g["ui.notes.values"][i][-1]
                note_value = (note_value + 3) % 12
                note_names = g["ui.note-names-sharp"] if g["ui.display-notes-sharp"] else g["ui.note-names-flat"]
            
            fade = None
            white_faded = None
            try_faded = None
            c = None

            @timeit
            def get_colors():
                nonlocal fade, white_faded, try_faded, c
                fade = ((i - 1 - g["gfx.current_bar"]) % g["gfx.n_bars"]) / (g["gfx.n_bars"] - 1)
                white_faded = (255 * fade, 255 * fade, 255 * fade)
                try_faded = ((255 - 96 * intensity) * fade, (159 + 96 * intensity) * fade, 159 * fade)
                c = pygame.Color(white_faded)
                c.hsla = (int(g["ui.notes.values"][i][-1] * 30) % 360, 20 + int(intensity * intensity * 7), int(fade * (60 + intensity * 10)), 100)
                
            @timeit
            def draw_bar_and_text():    
                pygame.draw.rect(g["ui." + name + ".surface"], c, [margin_left + x, margin_top + y, bar_width - 2 * bar_margin_x, bar_height])            
                text(g["ui." + name + ".surface"], note_names[note_value], margin_left + x + bar_width / 2, margin_top + height + 10, color=white_faded)
                text(g["ui." + name + ".surface"], str(int(v)), margin_left + x + bar_width / 2, margin_top + y - 10, color=try_faded)

            @timeit
            def draw_level_lines():
                nonlocal y, intensity
                # White level lines and minimum text
                if mode == "single":
                    pygame.draw.rect(g["ui." + name + ".surface"], white_faded, [margin_left + x, margin_top + y, bar_width - 2 * bar_margin_x, 2])
                elif mode == "multi":
                    for w in g["ui." + name + ".values"][i]:
                        y = height - (height - 20) * calc_intensity(w)
                        pygame.draw.rect(g["ui." + name + ".surface"], white_faded, [margin_left + x, margin_top + y, bar_width - 2 * bar_margin_x, 2])
                    vmin = min(vs)
                    if vmin != v:
                        intensity = calc_intensity(vmin)
                        y = height - (height - 20) * intensity
                        text(g["ui." + name + ".surface"], str(vmin), margin_left + x + bar_width / 2, margin_top + y, color=try_faded)
                         
            # Bars are actually drawn here:   
            for i in range(g["gfx.n_bars"]):             
                calc_v_or_vs()
                if vs == [] or v == None:
                    break
                calc_for_bar()
                get_colors()
                draw_bar_and_text()
                draw_level_lines()
                x += bar_width
        
        # Bar chart is drawn here:
        calc_intensity = intensity_with_target if target_condition else intensity_no_target
        stats_side_bar(name)        
        calc_general()
        drawlines()
        drawbars()

    @timeit
    def piano_roll():
        # Todo: Simplify it if the screen was not resized
        #print("Redrawing piano roll")
        #print(g["midi.delta_since_last_note_on"], g["ui.durations.chord-delta"])
        #print(g["midi.delta_since_last_note_on"] > g["ui.durations.chord-delta"])
        nonlocal transparent_layer
        transparent_layer = g["ui.piano-roll.surface"]
        #transparent_layer = pygame.Surface(g["ui.piano-roll.surface"].get_size(), pygame.SRCALPHA)
        bar_width = width / g["gfx.n_bars"]
        bar_margin_x = bar_width * 0.1 # Internal to a bar
        
        bar_height = height / 88 # piano keys

        
        @timeit
        def draw_background():
            #black_keys = [1, 4, 6, 9, 11]
            white_keys = [0, 2, 3, 5, 7, 8, 10]
            @timeit
            def draw_white_key(i):
                pygame.draw.rect(g["ui.piano-roll.surface"], 
                        (48, 48, 48), 
                        [margin_left, 
                        margin_top + height - bar_height * i - bar_height,
                        width,
                        bar_height])

            for octave in range(7):
                for j in white_keys:
                    draw_white_key(12 * octave + j)
            draw_white_key(84)
            draw_white_key(86)
            draw_white_key(87)
        #draw_background()


        fade = 1 - g["gfx.current_bar"] / g["gfx.n_bars"]
        fade_inc = 1 / g["gfx.n_bars"]
        x = bar_margin_x
        chord_bars = 0
        chord_min_note = None
        chord_max_note = None
        reached_first_chord_after_current = False
        white_faded = (255, 255, 255, int(100 * fade))
        c = pygame.Color(white_faded)
        
        for i in range(g["gfx.n_bars"]):
            
            #if i >= g["gfx.current_bar"]:
            #    first_chord_after_current = True # Don't draw otherwise it will dirty earlier notes
            
            notes = g["ui.notes.values"][i]
            notes = list(map(lambda x : x - 21, notes)) # don't know why they are coming out in a funny octaveasd
            
            if notes:
                intensity = max(g["ui.velocities.values"][i]) / 127
                fade = ((i - 1 - g["gfx.current_bar"]) % g["gfx.n_bars"]) / (g["gfx.n_bars"] - 1)
                c.hsla = (int(notes[-1] * 30) % 360, 20 + int(intensity * intensity * 7), int(50 + intensity * 10), int(100 * fade))

            @timeit 
            def frame_chord(start_bar, nbars, col):
                wireframe(transparent_layer,
                        [margin_left + start_bar * bar_width, 
                        margin_top + height - chord_max_note * bar_height - bar_height,
                        nbars * bar_width - 2 * bar_margin_x,
                        (chord_max_note - chord_min_note) * bar_height + 4],
                        color=col,
                        border=2)
            #print(i, g["gfx.current_bar"])
            this_duration = g["ui.durations.values"][i] if notes else -1

            #redrawing_after_wait = (i == g["gfx.current_bar"] + 1 and g["midi.delta_since_last_note_on"] > g["ui.durations.chord-delta"])
            if (chord_bars == 0 or this_duration > g["ui.durations.chord-delta"]):
                    #or redrawing_after_wait):
                
                #if (i == g["gfx.current_bar"]): 
                #    # Need to include current notes in the min and max before drawing
                #    chord_min_note = min([chord_min_note] + notes)
                #    chord_max_note = max([chord_max_note] + notes)

                if chord_bars > 1: # or (redrawing_after_wait and i > 0):
                    
                    # TODO: Wrapped chords -- needs to have saved chords separately
                    # if False and chord_bars > i - 1:
                    #     # May need to update the min and max which were only calculated left to right
                    #     print("wrapped chord", i, chord_bars)
                    #     wrap_bars = chord_bars - i + 1
                    #     chord_min_note = min([chord_min_note] + map(min, g["ui.notes.values"][g["gfx.n_bars"] - wrap_bars:]))
                    #     chord_max_note = max([chord_max_note] + map(min, g["ui.notes.values"][g["gfx.n_bars"] - wrap_bars:]))
                    #     frame_chord(g["gfx.n_bars"] - wrap_bars, wrap_bars)
                    #if not reached_first_chord_after_current and i > g["gfx.current_bar"]:
                    #    reached_first_chord_after_current = True
                    
                    chord_bars_to_zero = min(chord_bars, i) #+ (i == g["gfx.current_bar"] and g["midi.delta_since_last_note_on"] > g["ui.durations.chord-delta"])
                    if i > g["gfx.current_bar"]:
                        chord_bars_to_zero = min(chord_bars, i - g["gfx.current_bar"] - 1)
                    c.hsla = (int(g["ui.notes.values"][i - 1][-1] * 30) % 360, 20 + int(intensity * intensity * 7), int(50 + intensity * 10), int(100 * fade))
                    frame_chord(max(0, i - chord_bars_to_zero), chord_bars_to_zero, c)
                    
                chord_bars = 1 # Sounds like a chocolate bar. Yum
                if notes:
                    chord_min_note = min(notes)
                    chord_max_note = max(notes)
            else:
                chord_bars += 1
                chord_min_note = min([chord_min_note] + notes)
                chord_max_note = max([chord_max_note] + notes)

            for n in notes:
                y = height - n * bar_height - bar_height
                #c = pygame.Color(white_faded)
                c.hsla = (int(n * 30) % 360, 20 + int(intensity * intensity * 7), int(50 + intensity * 10), int(100 * fade))
                pygame.draw.rect(transparent_layer, c, [margin_left + x, margin_top + y, bar_width - 2 * bar_margin_x, bar_height])
            
            #text(g["ui.durations.surface"], str(d), x + bar_width / 2, y - 10, color=white_faded)
            #pygame.draw.rect(g["ui.durations.surface"], white_faded, [x, y, bar_width - 2 * bar_margin_x, 2])
            
            x += bar_width
    
    if name == "velocities":
        barchart("velocities",
                lambda v : v / 127,
                lambda v : max(0, min(1, 0.5 * v / g["stats.velocities.target"])),
                isinstance(g["stats.velocities.target"], int) and g["stats.velocities.target"] > 0,
                "multi")

    elif name == "durations":
        barchart("durations",
                lambda d : min(d, g["gfx.ms_elapsed_max"]) / g["gfx.ms_elapsed_max"],
                lambda d : max(0, min(1, 0.5 * d / g["stats.durations.target"])),
                isinstance(g["stats.durations.target"], int) and g["stats.durations.target"] > 0,
                "single")

    elif name=="piano-roll":
        piano_roll()

    @timeit
    def tidy_up():
        #if transparent_layer:
        #    g["ui." + name + ".surface"].blit(transparent_layer, (0, 0))
        #frame(name)  # TODO: This takes ages. Why?
        wireframe(g["ui." + name + ".surface"], [margin_left, margin_top, width, height], border=1)
    
    tidy_up()

@timeit
def wait():
    g["time.clock"].tick(g["time.frame_rate"])
    add = g["time.clock"].get_time()

    #g["time.now"] = monotonic_ns() / 1000000
    #add = g["time.now"] - g["time.previous"]
    #g["time.previous"] = g["time.now"]#

    if add > 30:
        print(add)

    if g["recording"] or g["time.playing_back"]:
        g["time.ms_since_last_note_on"] += add
        g["midi.delta_since_last_message"] += add
        g["midi.delta_since_last_note_on"] += add

    #if (g["midi.delta_since_last_note_on"] > g["ui.durations.chord-delta"]
    #    and not g["ui.piano-roll.redrawn-while-waiting"]):
    #    print("We are done waiting")
    #    g["ui.piano-roll.needs-redraw"] = True
    #    g["ui.piano-roll.redrawn-while-waiting"] = True

    g["ui.manager"].update(add)

    if g["time.playing_back"]:
        g["time.playback_delta"] += add

    if g["stats.durations.target"] is not None and g["stats.durations.target"] > 0:
        g["metronome.ms-until-tick"] -= add
        if g["metronome.ms-until-tick"] <= 0:
            if g["stats.durations.subdivision"] == 1:
                g["metronome.tick-sound"].set_volume(0.5)
            else:
                g["metronome.tick-sound"].set_volume(0.1)
            g["stats.durations.subdivision"] = (g["stats.durations.subdivision"] + 1) % g["stats.durations.target-subdivisions"]

            pygame.mixer.Sound.play(g["metronome.tick-sound"])
            g["metronome.ms-until-tick"] += g["stats.durations.target"] / g["stats.durations.target-subdivisions"]

@timeit
def save_data():
    if not g["midi.messages_to_save"]:
        return
    filename = g["ui.file-prefix"] + " " + datetime.now().strftime("%d-%m-%Y %H%M%S") + ".mid"
    print(f"Saving {filename}...", end="")
    mid = mido.MidiFile()
    track = mido.MidiTrack()
    mid.tracks.append(track)
    track.append(mido.MetaMessage('set_tempo', tempo=int(60000000/g["time.bpm"]), time=0))
    track.extend(g["midi.messages_to_save"])
    mid.save(filename)
    print("done.")

@timeit
def init():

    pygame.init()
    g_lock = True # End of global definitions, no more globals can be created now
    pygame.display.set_caption('My Music Program')
    pygame.key.set_repeat()
    init_settings()
    init_global_objects()
    init_screen()

@timeit
def loop():
    g["running"] = True
    while g["running"]:
        init_recording()
        g["recording"] = False    # Set to True when a message arrives
        while g["running"] and (
            g["time.ms_since_last_note_on"] < g["time.ms_before_save"] 
                or g["ui.rename-file"] is not None):
            prepare_for_input()
            check_for_keyboard_input()
            handle_midi_messages()
            redraw_surfaces(g["ui.structure"])
            g["ui.manager"].draw_ui(g["ui.screen.surface"])
            pygame.display.flip()
            #update_screen()
            wait()
        save_data()
        

@timeit
def quit():
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    try:
        init()
        loop()
        quit()
    except Exception as e:
        print("*************************************************")
        display_globals(g)
        print("*************************************************")
        raise e