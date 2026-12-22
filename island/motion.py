from PyQt6.QtCore import QVariantAnimation, QEasingCurve


class Motion(QVariantAnimation):
    def __init__(self, parent, apply):
        super().__init__(parent)
        self.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.valueChanged.connect(apply)
        self.apply = apply

    def move(self, start, end, duration):
        self.stop()
        if not duration or start == end:
            self.apply(end)
            return
        self.setStartValue(float(start))
        self.setEndValue(float(end))
        self.setDuration(duration)
        self.start()
