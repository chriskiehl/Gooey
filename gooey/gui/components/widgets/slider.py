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
            raise ValueError(
                f"Invalid Slider 'increment' option: expected a positive "
                f"integer, got {increment!r}. Set 'increment' in "
                f"gooey_options to an integer greater than or equal to 1 "
                f"(for example, gooey_options={{'increment': 5}})."
            )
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
            widget.Bind(wx.EVT_KEY_DOWN, self._onKeyDown)
        return widget

    def _snapValue(self, value):
        min_val = self.widget.GetMin()
        max_val = self.widget.GetMax()
        clamped = max(min_val, min(max_val, int(value)))
        if self._increment <= 1:
            return clamped
        last_grid = (
            min_val
            + ((max_val - min_val) // self._increment) * self._increment
        )
        if clamped >= last_grid:
            if (max_val - clamped) <= (clamped - last_grid):
                return max_val
            return last_grid
        steps = (clamped - min_val + self._increment // 2) // self._increment
        return min_val + steps * self._increment

    def _stepValue(self, current, direction, step_count=1):
        min_val = self.widget.GetMin()
        max_val = self.widget.GetMax()
        max_steps = (max_val - min_val) // self._increment
        last_grid = min_val + max_steps * self._increment
        has_max_stop = last_grid < max_val
        num_stops = max_steps + (2 if has_max_stop else 1)

        snapped = self._snapValue(current)
        if has_max_stop and snapped == max_val:
            idx = max_steps + 1
        else:
            idx = (snapped - min_val) // self._increment

        new_idx = max(0, min(num_stops - 1, idx + direction * step_count))
        if new_idx > max_steps:
            return max_val
        return min_val + new_idx * self._increment

    def _onSliderChange(self, event):
        raw = self.widget.GetValue()
        snapped = self._snapValue(raw)
        if snapped != raw:
            self.widget.SetValue(snapped)
        event.Skip()

    def _onKeyDown(self, event):
        key = event.GetKeyCode()
        page_steps = max(1, self.widget.GetPageSize() // self._increment)
        if key in (wx.WXK_RIGHT, wx.WXK_UP):
            target = self._stepValue(self.widget.GetValue(), 1, 1)
        elif key in (wx.WXK_LEFT, wx.WXK_DOWN):
            target = self._stepValue(self.widget.GetValue(), -1, 1)
        elif key == wx.WXK_PAGEUP:
            target = self._stepValue(self.widget.GetValue(), 1, page_steps)
        elif key == wx.WXK_PAGEDOWN:
            target = self._stepValue(self.widget.GetValue(), -1, page_steps)
        elif key == wx.WXK_HOME:
            target = self.widget.GetMin()
        elif key == wx.WXK_END:
            target = self.widget.GetMax()
        else:
            event.Skip()
            return

        if target != self.widget.GetValue():
            self.widget.SetValue(target)
            slider_event = wx.CommandEvent(wx.wxEVT_SLIDER, self.widget.GetId())
            slider_event.SetInt(target)
            slider_event.SetEventObject(self.widget)
            self.widget.ProcessEvent(slider_event)

    def getWidgetValue(self):
        return self.widget.GetValue()

    def setValue(self, value):
        self.widget.SetValue(self._snapValue(value))

    def formatOutput(self, metatdata, value):
        return formatters.general(metatdata, str(value))


