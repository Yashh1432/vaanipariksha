"""
Timer Controller — manages exam timer with alerts at 75%, 90%, 95%.
"""


class TimerController:
    """Controls exam timer and generates time alerts."""

    ALERT_THRESHOLDS = [0.75, 0.90, 0.95]

    def __init__(self, total_seconds):
        self.total_seconds = total_seconds
        self.remaining_seconds = total_seconds
        self.alerts_fired = set()
        self.is_paused = False

    def tick(self, elapsed_seconds=1):
        """Advance timer by elapsed seconds. Returns alert message if threshold crossed."""
        if self.is_paused:
            return None

        self.remaining_seconds = max(0, self.remaining_seconds - elapsed_seconds)
        elapsed_fraction = 1 - (self.remaining_seconds / self.total_seconds) if self.total_seconds > 0 else 1

        # Check alert thresholds
        for threshold in self.ALERT_THRESHOLDS:
            if elapsed_fraction >= threshold and threshold not in self.alerts_fired:
                self.alerts_fired.add(threshold)
                pct = int(threshold * 100)
                minutes_left = self.remaining_seconds // 60
                return {
                    'type': 'time_alert',
                    'threshold': pct,
                    'message': f'Alert: {pct}% of exam time used. {minutes_left} minutes remaining.',
                    'remaining_seconds': self.remaining_seconds,
                }

        # Check time expired
        if self.remaining_seconds <= 0:
            return {
                'type': 'time_expired',
                'threshold': 100,
                'message': 'Time is up. Your exam is being submitted automatically.',
                'remaining_seconds': 0,
            }

        return None

    def pause(self):
        self.is_paused = True

    def resume(self):
        self.is_paused = False

    def get_status(self):
        minutes = self.remaining_seconds // 60
        seconds = self.remaining_seconds % 60
        return {
            'remaining_seconds': self.remaining_seconds,
            'remaining_formatted': f'{minutes}:{seconds:02d}',
            'is_paused': self.is_paused,
            'elapsed_fraction': 1 - (self.remaining_seconds / self.total_seconds) if self.total_seconds > 0 else 1,
        }
