from pycaw.pycaw import AudioUtilities, ISimpleAudioVolume
from comtypes import CoInitialize

class MuteManager:
    def __init__(self):
        # Keep track of muted state per app
        self.muted_apps = {}

    def toggle_mute(self, app_name):
        """Toggle mute/unmute for a specific app."""
        # Initialize COM for this thread
        CoInitialize()

        # Default to False if first time
        if app_name not in self.muted_apps:
            self.muted_apps[app_name] = False

        muted = self.muted_apps[app_name]

        sessions = AudioUtilities.GetAllSessions()
        for session in sessions:
            try:
                if session.Process and session.Process.name().lower() == app_name.lower():
                    volume = session._ctl.QueryInterface(ISimpleAudioVolume)
                    volume.SetMute(not muted, None)
            except Exception:
                continue

        # Flip the muted state
        self.muted_apps[app_name] = not muted

    def mute_app(self, app_name):
        """Mute a specific app."""
        CoInitialize()
        self.muted_apps[app_name] = True
        sessions = AudioUtilities.GetAllSessions()
        for session in sessions:
            try:
                if session.Process and session.Process.name().lower() == app_name.lower():
                    volume = session._ctl.QueryInterface(ISimpleAudioVolume)
                    volume.SetMute(True, None)
            except Exception:
                continue

    def unmute_app(self, app_name):
        """Unmute a specific app."""
        CoInitialize()
        self.muted_apps[app_name] = False
        sessions = AudioUtilities.GetAllSessions()
        for session in sessions:
            try:
                if session.Process and session.Process.name().lower() == app_name.lower():
                    volume = session._ctl.QueryInterface(ISimpleAudioVolume)
                    volume.SetMute(False, None)
            except Exception:
                continue
