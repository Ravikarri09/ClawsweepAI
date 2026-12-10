"""Real native toasts. Buttons use a registered URI, including after restarts."""
import logging
import os
from notifications.activation_handler import action_uri

AUMID = 'ClawSweep.AI.Background'


class WindowsToast:
    def __init__(self):
        self.toaster = None

    def send(self, title, message, request=None, actions=()):
        if os.name != 'nt':
            return False
        try:
            from windows_toasts import InteractableWindowsToaster, Toast, ToastButton
            if self.toaster is None:
                self.toaster = InteractableWindowsToaster('ClawSweep AI', AUMID)
            toast = Toast([title, message])
            if request:
                # Stable native identity replaces the same request's Notification Center entry.
                toast.tag = request['id'][:16]
                toast.group = 'ClawSweepCleanup'
                toast.launch_action = action_uri(request['id'], 'open', request['token'])
                for label, action in actions:
                    toast.AddAction(ToastButton(label, launch=action_uri(request['id'], action, request['token'])))
            self.toaster.show_toast(toast)
            return True
        except Exception as error:
            logging.getLogger('clawsweep.notifications').warning('Native toast submission failed (%s, code=%s); no consent inferred', type(error).__name__, getattr(error, 'winerror', None))
            return False


def open_garbage(config):
    from utils.file_utils import safe_path
    path = safe_path(config.garbage, config.root)
    if os.name == 'nt' and path.is_dir():
        os.startfile(str(path))
