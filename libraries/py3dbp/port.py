"""py3dbp in Blood: `Packer`, `Bin` and `Item`."""
import array
from decimal import Decimal

import mor_ffi

_lib = mor_ffi.Library("py3dbp")
_pack = _lib.scalar("py3dbp_pack", "mut[i64] [i64] mut[u32] mut[u32] [u32] [u32] u64 bool bool mut[u32]")
_view = mor_ffi.view

DEFAULT_NUMBER_OF_DECIMALS = 3
START_POSITION = [0, 0, 0]
_TURNS = ((0, 1, 2), (1, 0, 2), (1, 2, 0), (2, 1, 0), (2, 0, 1), (0, 2, 1))


def _quantum(number_of_decimals):
    return Decimal("1." + "0" * number_of_decimals)


def _volume(box):
    return Decimal(box.width * box.height * box.depth).quantize(_quantum(box.number_of_decimals))


class RotationType:
    RT_WHD, RT_HWD, RT_HDW, RT_DHW, RT_DWH, RT_WDH = ALL = [0, 1, 2, 3, 4, 5]


class Axis:
    WIDTH, HEIGHT, DEPTH = ALL = [0, 1, 2]


class Item:
    def __init__(self, name, width, height, depth, weight):
        self.name = name
        self.width = width
        self.height = height
        self.depth = depth
        self.weight = weight
        self.rotation_type = 0
        self.position = START_POSITION
        self.number_of_decimals = DEFAULT_NUMBER_OF_DECIMALS

    def string(self):
        return (f"{self.name}({self.width}x{self.height}x{self.depth}, weight: {self.weight}) pos({self.position}) "
                f"rt({self.rotation_type}) vol({self.get_volume()})")

    def get_volume(self):
        return _volume(self)

    def get_dimension(self):
        size = self.width, self.height, self.depth
        return [size[i] for i in _TURNS[self.rotation_type]]


class Bin:
    def __init__(self, name, width, height, depth, max_weight):
        self.name = name
        self.width = width
        self.height = height
        self.depth = depth
        self.max_weight = max_weight
        self.items = []
        self.unfitted_items = []
        self.number_of_decimals = DEFAULT_NUMBER_OF_DECIMALS

    def string(self):
        return (f"{self.name}({self.width}x{self.height}x{self.depth}, max_weight:{self.max_weight}) "
                f"vol({self.get_volume()})")

    def get_volume(self):
        return _volume(self)

    def get_total_weight(self):
        return Decimal(sum(i.weight for i in self.items)).quantize(_quantum(self.number_of_decimals))


class _Units:
    """Decimal numbers with a fixed number of decimals as whole numbers, and back."""

    def __init__(self, decimals):
        if not isinstance(decimals, int) or decimals > 9:
            raise mor_ffi.Unsupported("more than 9 decimals")
        self.decimals = decimals
        self.quantum = _quantum(decimals)
        self.shift = max(decimals, 0)

    def set(self, box, *names):
        """Rounds the attributes of a bin or box, and returns them as whole numbers."""
        numbers = []
        for name in names:
            value = Decimal(getattr(box, name)).quantize(self.quantum)
            setattr(box, name, value)
            numbers.append(self.whole(value))
        box.number_of_decimals = self.decimals
        if max(map(abs, numbers[:3])) >= 1 << 31 or abs(numbers[3]) >= 1 << 53:
            raise mor_ffi.Unsupported("sizes of 2**31 units or more")
        return numbers

    def whole(self, value):
        if not value.is_finite():
            raise mor_ffi.Unsupported("numbers that are not finite")
        return int(value.scaleb(self.shift))

    def known(self, value):
        """The whole number of a value from an earlier `pack`."""
        if type(value) is int and value == 0:
            return 0
        if type(value) is Decimal and value.is_finite() and value.as_tuple().exponent == -self.shift:
            return self.whole(value)
        raise mor_ffi.Unsupported("boxes in the bin that were not packed with the same number of decimals")


class Packer:
    def __init__(self):
        self.bins = []
        self.items = []
        self.unfit_items = []
        self.total_items = 0

    def add_bin(self, bin):
        return self.bins.append(bin)

    def add_item(self, item):
        self.total_items = len(self.items) + 1
        return self.items.append(item)

    def pack(self, bigger_first=False, distribute_items=False, number_of_decimals=DEFAULT_NUMBER_OF_DECIMALS):
        units = _Units(number_of_decimals)
        bins = {id(b): b for b in self.bins}
        bin_rows = array.array("q")
        for b in bins.values():
            bin_rows.extend(units.set(b, "width", "height", "depth", "max_weight"))
        items = {id(i): i for i in self.items}
        rows = array.array("q")
        held = [i for b in bins.values() for i in b.items]
        inside = {id(i) for i in held}
        for key, i in items.items():
            rows.extend(units.set(i, "width", "height", "depth", "weight"))
            rows.extend(self._place(i, units) if key in inside else (0, 8, 0, 0, 0))
        for i in held:
            if id(i) not in items:
                items[id(i)] = i
                rows.extend(map(units.known, (i.width, i.height, i.depth, i.weight)))
                rows.extend(self._place(i, units))
        if not self.items and not bins:
            return
        number = {key: n for n, key in enumerate(items)}
        order = array.array("I", [number[id(i)] for i in self.items])
        number_of_bin = {key: n for n, key in enumerate(bins)}
        bin_order = array.array("I", [number_of_bin[id(b)] for b in self.bins])
        held_at = array.array("I", [number[id(i)] for i in held])
        held_len = array.array("I", [len(b.items) for b in bins.values()])
        log = array.array("I", bytes(4 * len(bin_order) * (len(order) + 1)))
        left = _pack(*_view(rows), *_view(bin_rows), *_view(order), *_view(bin_order), *_view(held_at),
                     *_view(held_len), 10 ** units.shift, bool(bigger_first), bool(distribute_items), *_view(log))
        if left < 0:
            raise ValueError("list.remove(x): x not in list")
        items, bins = list(items.values()), list(bins.values())
        self.bins[:] = [bins[n] for n in bin_order]
        self.items[:] = [items[n] for n in order[:left]]
        at = 0
        for b in self.bins:
            end = at + 1 + log[at]
            for n in log[at + 1:end]:
                (b.items if n & 1 else b.unfitted_items).append(items[n >> 1])
            at = end
        shift = -units.shift
        for n, i in enumerate(items):
            i.rotation_type, whole, *position = rows[9 * n + 4:9 * n + 9]
            if whole < 8:
                i.position = [Decimal(p).scaleb(shift) if whole >> a & 1 else 0 for a, p in enumerate(position)]

    @staticmethod
    def _place(item, units):
        position = [units.known(p) for p in item.position]
        whole = sum(1 << a for a, p in enumerate(item.position) if type(p) is Decimal)
        return item.rotation_type, whole, *position
