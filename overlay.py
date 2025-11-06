import tkinter as tk
from queue import Queue, Empty

class MuteOverlay:
    def __init__(self):
        self.root = tk.Tk()
        self.root.attributes('-topmost', True)
        self.root.overrideredirect(True)
        self.root.attributes('-alpha', 0.7)

        self.label = tk.Label(
            self.root,
            text="MUTE",
            fg="red",
            bg="black",
            font=("Arial", 18, "bold")
        )
        self.label.pack()

        screen_width = self.root.winfo_screenwidth()
        self.root.geometry(f"100x40+{screen_width - 110}+10")
        self.root.withdraw()  # Start hidden

        # Thread-safe queue for commands from other threads
        self.queue = Queue()

        # Start polling queue
        self._poll_queue()

    def _poll_queue(self):
        try:
            while True:
                cmd = self.queue.get_nowait()
                if cmd == "show":
                    self.root.deiconify()
                elif cmd == "hide":
                    self.root.withdraw()
        except Empty:
            pass
        # Continue polling
        self.root.after(50, self._poll_queue)

    def show(self):
        self.queue.put("show")

    def hide(self):
        self.queue.put("hide")
