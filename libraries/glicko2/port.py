"""glicko2 in Blood: `Player` with the Glicko-2 update."""
import array
import math

import mor_ffi

_lib = mor_ffi.Library("glicko2")
_update = _lib.scalar("glicko2_update", "mut[f64] f64 [f64] [f64] [f64]")
_view = mor_ffi.view


class Player:
    _tau = 0.5

    def __init__(self, rating=1500, rd=350, vol=0.06):
        self.setRating(rating)
        self.setRd(rd)
        self.vol = vol

    def getRating(self):
        return self.__rating * 173.7178 + 1500

    def setRating(self, rating):
        self.__rating = (rating - 1500) / 173.7178

    rating = property(getRating, setRating)

    def getRd(self):
        return self.__rd * 173.7178

    def setRd(self, rd):
        self.__rd = rd / 173.7178

    rd = property(getRd, setRd)

    def update_player(self, rating_list, RD_list, outcome_list):
        state = array.array("d", (self.__rating, self.__rd, self.vol))
        lists = [array.array("d", v) for v in (rating_list, RD_list, outcome_list)]
        if not all(math.isfinite(v) for v in state) or not all(math.isfinite(v) for x in lists for v in x):
            raise mor_ffi.Unsupported("numbers that are not finite")
        if _update(*_view(state), self._tau, *_view(lists[0]), *_view(lists[1]), *_view(lists[2])) < 0:
            raise ValueError("no games, lists of different length, or numbers out of range")
        self.__rating, self.__rd, self.vol = state

    def did_not_compete(self):
        self.__rd = math.sqrt(math.pow(self.__rd, 2) + math.pow(self.vol, 2))
