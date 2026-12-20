"""Device fingerprint risk."""
from collections import defaultdict
from .utils import fingerprint

class DeviceRegistry:
    def __init__(self):
        self.device_users = defaultdict(set)
        self.user_devices = defaultdict(set)
        self.blocked = set()
    def register(self, user_id, device_id):
        if not device_id: return
        self.device_users[device_id].add(user_id)
        self.user_devices[user_id].add(device_id)
    def is_known(self, user_id, device_id):
        return device_id in self.user_devices.get(user_id, set())
    def shared_user_count(self, device_id):
        return len(self.device_users.get(device_id, set()))
    def block(self, device_id): self.blocked.add(device_id)
    def unblock(self, device_id): self.blocked.discard(device_id)
    def risk_score(self, user_id, device_id):
        if not device_id:
            return 35.0, "missing device fingerprint"
        if device_id in self.blocked:
            return 100.0, "blocked device"
        shared = self.shared_user_count(device_id)
        if shared >= 5:
            return 85.0, f"device shared by {shared} users"
        if shared >= 3:
            return 60.0, f"device shared by {shared} users"
        if not self.is_known(user_id, device_id) and self.user_devices.get(user_id):
            return 45.0, "new device for user"
        if not self.is_known(user_id, device_id):
            return 25.0, "first device seen for user"
        return 0.0, "known device"

def make_fingerprint(user_agent="", ip="", device_id=""):
    return fingerprint(user_agent, ip, device_id)
