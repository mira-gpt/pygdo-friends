from gdo.base.Trans import t
from gdo.base.Util import html
from gdo.user.GDT_ACL import GDT_ACL, PRIVATE, PUBLIC


FRIENDS = '2'


class GDT_FriendsACL(GDT_ACL):
    def gdo_choices(self):
        choices = super().gdo_choices()
        return {PRIVATE: choices[PRIVATE], FRIENDS: html(t('acl_friends')), PUBLIC: choices[PUBLIC]}
