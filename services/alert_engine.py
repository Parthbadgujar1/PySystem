"""Emit each threshold transition once per monitoring session."""


class AlertEngine:
    def __init__(self, logger):
        self.logger = logger
        self.previous = {}

    def update(self, health):
        active = {}
        events = []
        for alert in health["alerts"]:
            key, level = alert["resource"], alert["level"]
            active[key] = level
            if self.previous.get(key) != level:
                message = f"{key} {level} at {alert['percent']:.1f}% (limit {alert['threshold']}%)"
                events.append(message)
                self.logger.warning(message)
        for key in self.previous.keys() - active.keys():
            lost = key.startswith("Disk ") and key[5:] in health["unreadable_volumes"]
            message = f"{key} unavailable" if lost else f"{key} alert cleared"
            events.append(message)
            self.logger.info(message)
        self.previous = active
        return events
