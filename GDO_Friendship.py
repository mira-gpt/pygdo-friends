from gdo.base.GDO import GDO
from gdo.core.GDT_Bool import GDT_Bool
from gdo.core.GDT_Index import GDT_Index
from gdo.core.GDT_User import GDT_User


class GDO_Friendship(GDO):
    """One unordered pair, with the original requester recorded."""

    def gdo_cached(self):
        return False

    def gdo_columns(self):
        return [
            GDT_User('friend_low').not_null().primary().cascade_delete(),
            GDT_User('friend_high').not_null().primary().cascade_delete(),
            GDT_Bool('friend_from_low').not_null(),
            GDT_Bool('friend_confirmed').not_null().initial('0'),
            GDT_Index('friendship_high').index_fields('friend_high'),
        ]

    def requester_id(self):
        field = 'friend_low' if self.gdo_val('friend_from_low') == '1' else 'friend_high'
        return int(self.gdo_val(field))
