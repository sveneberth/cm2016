# python_live_plot.py

import random
from itertools import count
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import sys
from pathlib import Path

LOGGER_SCRIPT = "readCM2016.py"


def logger_running() -> bool:
    """Check whether a Python process is running :data:`LOGGER_SCRIPT`.

    :return: ``True`` if such a process is listed in ``/proc``
    """
    for cmdline in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            args = [Path(arg.decode(errors="replace")).name for arg in cmdline.read_bytes().split(b"\0") if arg]
        except OSError:  # process vanished while scanning
            continue
        if args and args[0].startswith("python") and LOGGER_SCRIPT in args[1:]:
            return True
    return False


if len(sys.argv) < 2:
    script = Path(sys.argv[0]).name
    newest_per_slot: dict[str, Path] = {}
    # Log file names end with a sortable start timestamp, so the last one per slot is the newest.
    for csv in sorted(Path.cwd().glob("CM2016_log_S*_*.csv")):
        newest_per_slot[csv.name.split("_")[2]] = csv
    hint = "\n".join(f"  python {script} {csv.name}" for csv in newest_per_slot.values())
    sys.exit(f"Missing CSV file. Usage: python {script} <csv file>\n"
             f"Newest log per slot in {Path.cwd()}:\n"
             f"{hint or '  (no CM2016_log_*.csv found)'}")

# The plot only re-reads the CSV; without the logger it would silently stay frozen.
# The check relies on /proc and is skipped on systems without it (e.g. macOS).
if Path("/proc").is_dir() and not logger_running():
    sys.exit(f"{LOGGER_SCRIPT} is not running, so the CSV file will not be updated.\n"
             f"Start it first in a second terminal: python {LOGGER_SCRIPT}")

color1 = 'tab:red'
color2 = 'tab:blue'

# Create the axes once; animate() only clears and redraws them, otherwise every frame stacks new axes.
ax1 = plt.subplot(211)
ax2 = ax1.twinx()  # instantiate a second axes that shares the same x-axis
ax3 = plt.subplot(212, sharex=ax1)

def animate(i):
    data = pd.read_csv(sys.argv[1], parse_dates=['Timestamp (ISO 8601)'])
    t = data['Timestamp (ISO 8601)'].values
    U = data['Voltage / V'].values
    I = [i if m=="Charge" else -i for (m,i) in zip(data['Mode'].values,data['Current / A'].values)]
    CCAP = data['CCAP / mAh'].values
    DCAP = data['DCAP / mAh'].values
    CAP = [c if m=="Charge" else c-d for (m, c, d) in zip(data['Mode'].values,data['CCAP / mAh'].values,data['DCAP / mAh'].values)]
    slot = data['Slot'].values
    
    ax1.cla()
    ax1.plot(t, U, color=color1)
    ax1.set_ylabel('U / V', color=color1)
    ax1.tick_params(axis='y', labelcolor=color1)
    plt.gcf().canvas.manager.set_window_title(slot[-1]);
    plt.gcf().suptitle("Chemistry: "+data['Chemistry'].values[-1]+"; Program: "+data['Program'].values[-1]+"; Status: "+data['Status'].values[-1]+"; Mode: "+data['Mode'].values[-1]);
    
    ax2.cla()
    ax2.yaxis.set_label_position('right')  # cla() moves the twin axis label back to the left
    ax2.set_ylabel('I / A', color=color2)
    ax2.plot(t, I, color=color2)
    ax2.tick_params(axis='y', labelcolor=color2)

    ax3.cla()
    ax3.plot(t, CAP)
    ax3.set_ylabel('Q / mAh')
    ax3.tick_params(axis='y')
    ax3.set_xlabel('Timestamp')

    plt.gcf().autofmt_xdate()
    plt.tight_layout()
    
ani = FuncAnimation(plt.gcf(), animate, 5000)

plt.show()
