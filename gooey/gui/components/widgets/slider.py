import wx

from gooey.gui import formatters
from gooey.gui.components.widgets.bases import TextContainer


class Slider(TextContainer):
    """
    An integer input field
    """
    widget_class = wx.Slider

    def getWidget(self, *args, **options):
        increment = self._options.get('increment', 1)
        if increment is None:
            increment = 1
        if (
            isinstance(increment, bool)
            or not isinstance(increment, int)
            or increment <= 0
        ):
            raise ValueError('increment must be a positive integer')
        self._increment = increment

        widget = self.widget_class(self,
                                   minValue=self._options.get('min', 0),
                                   maxValue=self._options.get('max', 100),
                                   style=wx.SL_MIN_MAX_LABELS | wx.SL_VALUE_LABEL)
        if self._increment > 1:
            widget.SetLineSize(self._increment)
            page_size = max(
                self._increment,
                (widget.GetPageSize() // self._increment) * self._increment,
            )
            widget.SetPageSize(page_size)
            widget.Bind(wx.EVT_SLIDER, self._onSliderChange)
        return widget

    def _snapValue(self, value):
        min_val = self.widget.GetMin()
        max_val = self.widget.GetMax()
        clamped = max(min_val, min(max_val, int(value)))
        if self._increment <= 1:
            return clamped
        max_steps = (max_val - min_val) // self._increment
        steps = round((clamped - min_val) / self._increment)
        steps = max(0, min(max_steps, steps))
        return min_val + steps * self._increment

    def _onSliderChange(self, event):
        raw = self.widget.GetValue()
        snapped = self._snapValue(raw)
        if snapped != raw:
            self.widget.SetValue(snapped)
        event.Skip()

    def getWidgetValue(self):
        return self.widget.GetValue()

    def setValue(self, value):
        self.widget.SetValue(self._snapValue(value))

    def formatOutput(self, metatdata, value):
        return formatters.general(metatdata, str(value))


