"""A read-only crop bound to one live window, in source-image pixels."""
from dataclasses import dataclass


@dataclass(frozen=True)
class LookRegion:
    hwnd: int
    pid: int
    size: tuple
    rect: tuple

    @classmethod
    def bind(cls, target, size, rect):
        def integers(values, count):
            return (isinstance(values, (tuple, list)) and len(values) == count
                    and all(type(n) is int for n in values))

        if not isinstance(target, dict) or any(type(target.get(k)) is not int or target[k] <= 0
                                               for k in ("hwnd", "pid")):
            raise ValueError("无法绑定所选窗口。")
        if not integers(size, 2) or min(size) <= 0 or not integers(rect, 4):
            raise ValueError("请输入有效的原图尺寸和像素选区。")
        x, y, w, h = rect
        if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > size[0] or y + h > size[1]:
            raise ValueError("选区超出窗口画面，请重新框选。")
        return cls(target["hwnd"], target["pid"], tuple(size), tuple(rect))

    def check_target(self, target):
        if target.get("hwnd") != self.hwnd or target.get("pid") != self.pid:
            raise ValueError("已切换工具窗口，请重新框选；本轮未发送。")

    def crop(self, image, target):
        self.check_target(target)
        if image.size != self.size:
            raise ValueError("窗口画面尺寸已变化，请重新框选；本轮未发送。")
        x, y, w, h = self.rect
        return image.crop((x, y, x + w, y + h))

    def describe(self):
        return {"source": list(self.size), "rect": list(self.rect)}
